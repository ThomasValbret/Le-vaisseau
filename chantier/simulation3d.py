"""Simulation autonome du vaisseau 3D, sans dépendance graphique.

Un pas = temps propre commun aux services, aux corps, à l'air et au vol.
Le plan est relu à chaque pas : aucun équipement n'est identifié par son étage
ou par un nom d'instance codé en dur. Le moteur ne crée pas de ressources pour
résoudre un manque. Les conventions simplifiées sont documentées.
"""
from dataclasses import dataclass,asdict,field
from collections import defaultdict,deque
from contextlib import contextmanager
from copy import copy,deepcopy
from functools import lru_cache
from math import exp,isfinite,cos,sin,radians,sqrt
from heapq import heappop,heappush

from .spatial3d import (DEBOUT,G,C,PAS,ZERO,AXES,VARIANTES,PROTECTIONS,Plan3D,Vol3D,
    Propulseur,Effort,Objet,Surface,add,sub,mul,dot,cross,unit,norme,pesanteur,dans_cone,montage_compatible)
from fiches.fiche import facteur
from .capacites3d import fiche,priorite,passif,propulsion,effort,valider,facteur_regime,limites_regime,maintien
from . import nutrition3d as N
from . import parois as PA
from . import humidite as HU, calibration_sante as CAL

PAS_SIM=5.0
FOND=.1         # part de sa chaleur qu'un réacteur dégage encore quand rien ne lui est demandé
RENDEMENT=.85   # ce qui reste du courant prêté par la centrale des moteurs, ou passé par une batterie
PRIORITE_ROTATION=30.0  # dans l'écart à réduire, une rotation non voulue pèse plus qu'une poussée de travers
HORIZON=5.0  # secondes pour atteindre la rotation demandée
VOLUME=PAS**3
TEMP=293.15
GAZ=("azote","oxygene","co2")
R=(296.8,259.8,188.9)
P_NOM=101325.
P_MIN=60000.
O_MIN=10000.
P_PORTE=20000.   # convention de jeu, pas une valeur d'ingénierie
VOISINS=tuple((d,mul(d,-1)) for d in AXES)
AIR=tuple(P_NOM*VOLUME*f/(r*TEMP) for f,r in zip((.79,.21,0.),R))
M_AIR=sum(AIR)
O2_S=.84/86400
CO2_S=1.0/86400
JOUR=86400.


@lru_cache(4096)   # les cases d'une zone ont le même air, et chaque pas de marche le redemande
def pression(g):return sum(m*r for m,r in zip(g,R))*TEMP/VOLUME
def oxygene(g):return g[1]*R[1]*TEMP/VOLUME
@lru_cache(4096)
def _respirable(g):return pression(g)>=P_MIN and oxygene(g)>=O_MIN
def melange(m):return tuple(m*x/M_AIR for x in AIR)
def clamp(x,a=0.,b=1.):return max(a,min(b,x))


def _force_ideale(r,poids,b):
    """Force d'une tuyère qui réduit le mieux l'écart b (force pondérée, couple), sans borne.

    `r` est le bras de levier, déjà dans l'unité du couple. Résout (p² I + |r|² I − r rᵀ) f = p b_f + b_c × r.
    """
    s=mul(b[:3],poids);t=cross(b[3:],r)
    s=(s[0]+t[0],s[1]+t[1],s[2]+t[2])
    a=poids*poids+dot(r,r)
    # Sherman-Morrison : l'inverse de (a I − r rᵀ), où a − |r|² = p².
    return add(mul(s,1/a),mul(r,dot(r,s)/(a*poids*poids)))


def _inverse(m):
    """Inverse d'une petite matrice carrée, ou None si elle n'en a pas."""
    n=len(m);a=[list(l)+[float(i==j) for j in range(n)] for i,l in enumerate(m)]
    for i in range(n):
        k=max(range(i,n),key=lambda q:abs(a[q][i]))
        if abs(a[k][i])<1e-300:return None
        a[i],a[k]=a[k],a[i];d=a[i][i];a[i]=[x/d for x in a[i]]
        for q in range(n):
            if q!=i and a[q][i]:
                f=a[q][i];a[q]=[x-f*y for x,y in zip(a[q],a[i])]
    return [l[n:] for l in a]


def _dans_debattement(axe,angle,f):
    """Direction de f, ramenée au bord du cône de la tuyère si elle en sort."""
    n=norme(f)
    if n<1e-12:return axe
    d=mul(f,1/n);limite=radians(angle);c=dot(axe,d)
    if c>=cos(limite):return d
    travers=sub(d,mul(axe,c));n=norme(travers)
    if n<1e-12:return axe
    return add(mul(axe,cos(limite)),mul(travers,sin(limite)/n))


@dataclass
class Vie:
    faim: float=.05
    soif: float=.05
    fatigue: float=.05
    hygiene: float=.05
    isolement: float=.05
    sante: float=1.
    tache: str="attente"
    destination: tuple|None=None
    ordre: tuple|None=None
    avance: float=0.
    cible: str=""
    reserves: dict=field(default_factory=N.reserves_initiales)
    carences: dict=field(default_factory=N.carences_initiales)
    diagnostics: dict=field(default_factory=dict)
    traitements: dict=field(default_factory=dict)
    dernier_traitement: int=-1
    def __post_init__(self):
        if self.destination is not None:self.destination=tuple(self.destination)
        if self.ordre is not None:self.ordre=tuple(self.ordre)


@dataclass
class Machine:
    uid:str
    case:tuple
    objet:Objet
    fiche:dict
    service:float=0.
    motif:str="arrêt"

    def __post_init__(self):
        # La fiche ne change pas pendant la vie de la machine : ces lectures se font une fois.
        self.passif=passif(self.fiche)
        self.propulse=any(self.fiche.get(k) for k in ("poussee","jet","lateral"))

    @property
    def capable(self):return self.service>0.


class Simulation3D:
    def __init__(self,plan,vol,stocks=None,pressuriser=True):
        self.plan,self.vol=plan,vol
        self.stocks={k:float(v) for k,v in (stocks or {}).items()}
        self.effets_techno={}
        self.mode_radiateurs="sortis"
        self.priorite_reparation=""
        self.mode_repas="personnel"
        self.repas_fermes=[]
        # Quand la carrière tient déjà les gens, les repas et les stocks, le moteur
        # 3D ne tient plus qu'air, énergie, chaleur, feu, portes et vol.
        self.besoins_externes=False
        self.eteints=frozenset()   # propulseurs gardés froids en croisière : le moteur d'appoint attend un combat
        self.demande_moteurs=0.   # ce que les moteurs électriques demandaient au dernier pas
        self.part_reseau=1.   # part de leur courant que les moteurs électriques ont reçue au dernier pas
        self.zones_oxygene=None   # zones que les bouteilles atteignent ; None : toutes
        self.pas_max=PAS_SIM
        if not all(isfinite(v) and v>=0 for v in self.stocks.values()):raise ValueError("Stocks invalides")
        self.vies={}
        self.gaz={}
        self.vapeur={}
        self.temperature_air={}
        self.condensat=0.
        self.eau_latente=0.
        self.perte_vapeur=0.
        self.portes={}
        self.feux={}
        self.chaleur=0.
        self.chaleur_locale=0.   # ce que le circuit prend aux pièces, moins ce qu'elles gardent : voir climat.py
        self.regime=1.           # part de leur chaleur que dégagent les réacteurs, selon ce qu'on leur demande
        self.climat={}           # {uid: part du service que laisse la température de la pièce}
        self.en_tenue=frozenset()   # ceux qui respirent dans une tenue d'EVA : voir tenues.py
        self.charge=0.           # électricité gardée par les batteries, en unités·heures
        self.appoint=0.          # ce que les batteries donnent en ce moment
        self.reste=0.
        self.suite=1
        self.journal=[]
        self.alertes=[]
        self._dernieres=set()
        self.commandes={}
        self.mode="manuel"
        self.cible_acc=ZERO
        self.cible_rotation=ZERO
        self.horizon=HORIZON
        self._tenue_tuyeres=None
        self.preparation=True
        self.machines={}
        self.facteur_poussee=1.0
        self.brules={}
        self.masse_plan=plan.masse_ajoutee
        self._structure_vue=None
        self._alloc_cle=None
        self._alloc_cmds=None
        self._rendements={};self.debits={}
        self._alloc_erreur=0.
        self.gyroscopes=0.   # rad/s² que les gyroscopes savent donner ; 0 : il n'y en a pas
        self._gravite_cle=None
        self._gravite={}
        self._alim_cle=None
        self._fige=False
        self.zones=[]
        self.zone_case={}
        self.fuites={}
        self.reseau={"production":0.,"demande":0.,"servie":0.,"dediee":0.,"chaleur":0.,"sources":0.,"evacuation":0.}
        self.erreur_pilotage=0.
        self.reconcilier(initial=pressuriser)
        self.alimenter()

    def noter(self,texte):
        self.journal.append({"temps":round(self.vol.propre,3),"texte":str(texte)})
        self.journal=self.journal[-250:]

    def _alerter(self,alertes):
        self.alertes=list(dict.fromkeys(alertes))
        for a in self.alertes:
            if a not in self._dernieres:self.noter(a)
        self._dernieres=set(self.alertes)

    def stock(self,k):return self.stocks.get(k,0.)
    def prendre(self,k,n):
        hook=getattr(self,"prendre_carriere",None)
        if hook:
            return hook(k,n)
        n=min(self.stock(k),max(0.,n))
        self.stocks[k]=self.stock(k)-n
        return n

    def ravitailler(self,k,n):
        """Livraison explicite de scénario, jamais une production implicite."""
        if not isinstance(k,str) or not k or not isfinite(n) or n<0:raise ValueError("Livraison invalide")
        self.stocks[k]=self.stock(k)+n
        self.noter(f"Livraison d'essai : {k} +{n:g}")

    def capacite(self,k):
        return sum(m.fiche.get("stockage",{}).get(k,0) for m in self.machines.values() if m.objet.etat>=300)

    def p(self,c):return pression(self.gaz.get(c,ZERO))
    def o2(self,c):return oxygene(self.gaz.get(c,ZERO))
    def co2(self,c):return self.gaz.get(c,ZERO)[2]*R[2]*TEMP/VOLUME
    def humidite_relative(self,c,temperature=None):
        if c not in self.gaz or self.p(c)<1000:return None
        t=self.temperature_air.get(c,20.) if temperature is None else temperature
        return HU.relatif(self.vapeur.get(c,0.),t,VOLUME)
    def pression_totale(self,c):
        return self.p(c)+self.vapeur.get(c,0.)*HU.R_VAPEUR*(self.temperature_air.get(c,20.)+273.15)/VOLUME
    def respirable(self,c):return _respirable(self.gaz.get(c,ZERO))
    def _vivants(self):
        vivants = self.vivants_carriere() if hasattr(self, "vivants_carriere") else None
        return [(n,g,self.vies[n]) for n,g in sorted(self.plan.gens.items())
                if (n in vivants if vivants is not None else self.vies[n].sante>0)]

    def _uid(self):
        uid=f"eq-{self.suite}"
        self.suite+=1
        return uid

    def _empreinte_structure(self):
        """Ce qui oblige à reconstruire machines, propulseurs et topologie."""
        cases=[]
        for c,cell in sorted(self.plan.cases.items()):
            cases.append((c,cell.type,cell.etat,cell.accessible,
                tuple((tuple(s.normale),s.etat,s.ouverture,s.sorte,s.materiau) for s in cell.surfaces),
                tuple((o.uid,o.type,o.etat,o.actif,tuple(o.face),o.masse,
                    tuple(sorted((k,repr(v)) for k,v in (o.capacites or {}).items())),repr(o.modifs)) for o in cell.objets)))
        return (tuple(cases),tuple(sorted(self.portes.items())),
            tuple(sorted((self.effets_techno or {}).items())),
            tuple(sorted(self.plan.gens)),float(getattr(self,"facteur_poussee",1.0) or 1.0),
            self.plan.masse_ajoutee)

    def reconcilier(self,initial=False):
        """Découverte déterministe des instances, conservation de l'état des anciennes."""
        if not initial:
            empreinte=self._empreinte_structure()
            if empreinte==self._structure_vue and self.machines:
                self.vies={n:self.vies.get(n,Vie()) for n in self.plan.gens}
                delta=self.plan.masse_ajoutee-self.masse_plan
                if delta:
                    self.vol.masse_seche=max(1.,self.vol.masse_seche+delta)
                    x,y,z=[max(2.,(b-a+1)*PAS) for a,b in self.plan.bornes()]
                    self.vol.inertie=tuple(self.vol.masse*d/12 for d in (y*y+z*z,x*x+z*z,x*x+y*y))
                    self.masse_plan=self.plan.masse_ajoutee
                # Les listes de vol peuvent avoir été vidées sans changer le plan.
                self._propulseurs()
                self._efforts()
                return
        delta=self.plan.masse_ajoutee-self.masse_plan
        if delta:
            self.vol.masse_seche=max(1.,self.vol.masse_seche+delta)
            x,y,z=[max(2.,(b-a+1)*PAS) for a,b in self.plan.bornes()]
            self.vol.inertie=tuple(self.vol.masse*d/12 for d in (y*y+z*z,x*x+z*z,x*x+y*y))
            self.masse_plan=self.plan.masse_ajoutee
        accessibles={c for c,v in self.plan.cases.items() if v.accessible}
        self.gaz={c:self.gaz.get(c,AIR if initial else ZERO) for c in sorted(accessibles)}
        self.perte_vapeur+=sum(v for c,v in self.vapeur.items() if c not in accessibles)
        self.vapeur={c:self.vapeur.get(c,HU.masse_reference(20.,VOLUME) if initial else 0.) for c in sorted(accessibles)}
        self.temperature_air={c:self.temperature_air.get(c,20.) for c in sorted(accessibles)}
        self.vies={n:self.vies.get(n,Vie()) for n in self.plan.gens}
        self.portes={c:self.portes.get(c,False) for c in sorted(accessibles) if self.plan.cases[c].type in ("porte","sas")}
        self.feux={c:f for c,f in self.feux.items() if c in accessibles and f>1e-4}
        anciens=self.machines
        self.machines={}
        ids=set()
        # Les UID d'un projet chargé ne doivent pas être réattribués.
        existants={o.uid for cell in self.plan.cases.values() for o in cell.objets if o.uid}
        for c,cell in sorted(self.plan.cases.items()):
            for o in cell.objets:
                if not o.uid or o.uid in ids:
                    while True:
                        u=self._uid()
                        if u not in existants and u not in ids:break
                    o.uid=u
                ids.add(o.uid)
                f=fiche(o,self.effets_techno); m=Machine(o.uid,c,o,f)
                ancien=anciens.get(o.uid)
                if ancien:m.service,m.motif=ancien.service,ancien.motif
                self.machines[o.uid]=m
        self._propulseurs()
        self._efforts()
        self._topologie()
        # Un volume nouvellement construit est vide jusqu'à rétablissement de l'air.
        if initial:
            for i,z in enumerate(self.zones):
                if self.fuites[i]:
                    for c in z:
                        self.gaz[c]=ZERO;self.vapeur[c]=0.
        self._melanger()
        self._structure_vue=self._empreinte_structure()
        self._alloc_cle=None
        self._gravite_cle=None
        self._alim_cle=None

    def appliquer_technologies(self,effets):
        if not isinstance(effets,dict) or not all(isinstance(k,str) and isinstance(v,(int,float)) and isfinite(v) for k,v in effets.items()):
            raise ValueError("Effets technologiques invalides")
        # Remet aussi les caractéristiques nominales si un bonus disparaît.
        anciens=dict(self.effets_techno)
        self.effets_techno=dict(effets)
        if anciens and not effets:
            self.effets_techno={k:0. for k in anciens}
            self.reconcilier();self.effets_techno={}
        self.reconcilier();self.alimenter()

    def _propulseurs(self):
        anciens=list(self.vol.propulseurs)
        lies={p.source:p for p in anciens if p.source}
        libres=[p for p in anciens if not p.source]
        nouveaux=[]
        for m in self.machines.values():
            lu=propulsion(m.fiche)
            if lu is None:continue
            o=m.objet
            p=lies.get(m.uid)
            if p is None:
                p=next((p for p in libres if norme(sub(p.position,self.plan.position(m.case)))<1e-6 and p.nom.startswith(o.nom)),None)
                if p:libres.remove(p)
            if p is None:
                if not lu["complet"]:continue
                try:
                    p=Propulseur(o.nom+" "+str(m.case),self.plan.position(m.case),tuple(m.fiche.get("axe",o.face)),
                        lu["force"]*1000,lu["ejection"]*1000,lu["carburant"],min(90,lu["angle"]),source=m.uid)
                except ValueError:continue
            p.source=m.uid;p.position=self.plan.position(m.case)
            # L'axe vient de l'orientation posée ; le débattement borne la direction réelle.
            axe=m.fiche.get("axe",o.face)
            if axe:p.axe=unit(tuple(axe))
            p.angle=min(90,lu["angle"])
            try:p.regler(p.gaz,p.direction)
            except ValueError:p.regler(p.gaz,p.axe)
            if lu["complet"]:
                regime=facteur_regime(m.fiche,float(getattr(self,"facteur_poussee",1.0) or 1.0))
                debit,jet,*autre=self.debits.get(o.type,(1.,1.)) if float(self.facteur_poussee or 1.)<=1. else (1.,1.)   # en combat, le régime a sa propre règle
                p.poussee=lu["force"]*1000*regime*debit
                p.carburant=autre[0] if autre else lu["carburant"]
                p.ejection=min(C*.999,lu["ejection"]*1000*jet)
                limites=limites_regime(m.fiche,"combat" if regime>1.0 else "route")
                declare=float((limites or {}).get("consommation") or regime)
                p.consommation=declare/regime if regime else 1.
            nouveaux.append(p)
        # Anciennes tuyères d'essai libres, conservées mais explicitement signalées.
        for p in libres:
            p.source="libre-"+str(self.suite);self.suite+=1
            nouveaux.append(p)
        nouveaux.extend(p for p in anciens if p.source.startswith("libre-") and all(p is not q for q in nouveaux))
        self.vol.propulseurs=nouveaux
        self.commandes={p.source:self.commandes.get(p.source,(p.gaz,tuple(p.direction))) for p in nouveaux}

    def regler_debit(self,debits):
        """{type de moteur: (fois sa poussée, fois son éjection[, ergol])} : le régime que le plan de vol a choisi."""
        if debits!=self.debits:
            self.debits=dict(debits);self._propulseurs()

    def _efforts(self):
        """Les fiches d'effort suivent l'objet posé. Les efforts déclarés à la main restent."""
        anciens=list(self.vol.efforts)
        lies={e.source:e for e in anciens if e.source}
        nouveaux=[]
        for m in self.machines.values():
            lu=effort(m.fiche)
            if lu is None:continue
            e=lies.get(m.uid)
            axe=m.fiche.get("axe",m.objet.face) or (1,0,0)
            poussee=mul(unit(tuple(axe)),lu["force"]*1000)
            if e is None:
                e=Effort(m.objet.nom+" "+str(m.case),self.plan.position(m.case),poussee,m.uid,1.,lu["carburant"])
            e.source=m.uid;e.nom=m.objet.nom+" "+str(m.case)
            e.position=self.plan.position(m.case);e.poussee=poussee;e.carburant=lu["carburant"]
            nouveaux.append(e)
        connus=set(self.machines)
        manuels=[e for e in anciens if not e.source or (e.source not in connus and not str(e.source).startswith("eq-"))]
        self.vol.efforts=nouveaux+manuels
        self._suivre_efforts()

    def _suivre_efforts(self):
        for e in self.vol.efforts:
            m=self.machines.get(e.source)
            if m:e.gaz=m.service if m.objet.etat>=300 and m.objet.actif else 0.

    def poser_effort(self,effort):
        """Ajoute une force déclarée. Le vol l'additionne sans connaître son origine."""
        self.vol.efforts.append(effort)
        return effort

    def _air_lie(self,a,b):
        return self.plan.libre(a,b) and not any(c in self.portes and not self.portes[c] for c in (a,b))

    def _ouverture_vide(self,c,d,ignorer_porte=False):
        q=add(c,d);v=self.plan.cases.get(q);s=self.plan.cases[c].surface(mul(d,-1))
        if s and s.ferme:return False
        if not ignorer_porte and c in self.portes and not self.portes[c]:return False
        if v is None or v.type=="exterieur":return True
        return v.type in ("coque","chassis") and v.etat<300

    def _topologie(self):
        restant=set(self.gaz);self.zones=[];self.zone_case={};self.fuites={}
        while restant:
            a=min(restant);restant.remove(a);file=deque([a]);z=[]
            while file:
                c=file.popleft();z.append(c)
                for d in AXES:
                    q=add(c,d)
                    if q in restant and self._air_lie(c,q):
                        restant.remove(q);file.append(q)
            i=len(self.zones);self.zones.append(z)
            self.fuites[i]=sum(self._ouverture_vide(c,d) for c in z for d in AXES)
            self.zone_case.update({c:i for c in z})

    def _melanger(self):
        for z in self.zones:
            g=tuple(sum(self.gaz[c][i] for c in z)/len(z) for i in range(3))
            vapeur=sum(self.vapeur.get(c,0.) for c in z)/len(z)
            for c in z:self.gaz[c]=g;self.vapeur[c]=vapeur

    def _verifier_ouverture(self,c):
        """Même verrou physique pour chercher un chemin et pour ouvrir sur place."""
        voisins=[add(c,d) for d in AXES if add(c,d) in self.gaz and self.plan.libre(c,add(c,d))]
        ps=[self.p(x) for x in [c,*voisins]]
        if any(self._ouverture_vide(c,d,True) for d in AXES) or max(ps)-min(ps)>P_PORTE:
            raise ValueError("Sas/porte verrouillé par écart de pression")
        # Refus également si l'ouverture d'un sas expose directement le vide.
        for d in AXES:
            q=add(c,d);s=self.plan.cases[c].surface(mul(d,-1))
            if q not in self.plan.cases and not (s and s.ferme):raise ValueError("Porte vers le vide")

    def porte(self,c,ouvrir):
        if c not in self.portes:raise ValueError("Pas de porte")
        if ouvrir:self._verifier_ouverture(c)
        self.portes[c]=bool(ouvrir);self._topologie();self._melanger();self._structure_vue=None;self._alim_cle=None

    def breche(self,c,n):
        cell=self.plan.cases[c];n=tuple(n)
        if n not in AXES or not cell.accessible:raise ValueError("Face de volume invalide")
        q=add(c,mul(n,-1))
        if q in self.plan.cases and self.plan.cases[q].type not in ("coque","exterieur"):
            raise ValueError("La face ne donne pas sur l'extérieur")
        s=cell.surface(n)
        if s:PA.appliquer_etat_paroi(self.plan,c,n,etat=0)
        else:cell.surfaces.append(Surface(n,cell.materiau,etat=0,sorte="coque"))
        if q in self.plan.cases and self.plan.cases[q].type=="coque":self.plan.cases[q].etat=0
        self.noter(f"Brèche en {c}, face {n}");self.reconcilier()

    def poser(self,c,o):
        """Montage intérieur ou extérieur ; enregistre aussitôt la machine."""
        f=fiche(o)
        if f.get("lieu")!="exterieur":
            self.plan.poser(c,o);self.reconcilier();self.alimenter();return c
        from .spatial3d import Cellule
        cell=self.plan.cases[c]
        if cell.etat<300:raise ValueError("Support endommagé")
        q=add(c,mul(o.face,-1))
        if q in self.plan.cases:raise ValueError("Face extérieure occupée")
        if o.prix>self.plan.budget:raise ValueError("Crédits insuffisants")
        direction=f.get("axe",o.face)
        if (f.get("poussee") or f.get("jet") or f.get("lateral")) and not self.plan.jet_libre(self.plan.position(q),direction):
            raise ValueError("Le jet traverse la coque")
        if cell.accessible:
            surface=cell.surface(o.face)
            if not surface or not surface.ferme:raise ValueError("Monter la machine sur une paroi intacte")
        self.plan.cases[q]=Cellule("exterieur",o.materiau,o.nom,1000,objets=[o])
        self.plan.budget-=o.prix;self.plan.masse_ajoutee+=o.masse
        PA.oublier_masse(self.plan)
        self.reconcilier();self.alimenter()
        return q

    def colmater(self,c,n,*,prelever=None):
        """Le banc prélève son stock ; les quarts apportent un composant réel."""
        n=tuple(n);cell=self.plan.cases[c];surface=cell.surface(n)
        if not surface or surface.etat>=300:raise ValueError("Aucune brèche sur cette face")
        if prelever is None and self.stock("composants")<1:raise ValueError("Il faut un composant")
        eu = prelever() if prelever is not None else self.prendre("composants",1)
        if eu < 1:raise ValueError("Il faut un composant accessible")
        q=add(c,mul(n,-1))
        PA.appliquer_etat_paroi(self.plan,c,n,etat=1000,ouverture=False)
        if q in self.plan.cases and self.plan.cases[q].type=="coque":
            self.plan.cases[q].etat=1000
        apres=getattr(self,"apres_colmater",None)
        if apres:apres(c,n)
        self.reconcilier();self.noter("Colmatage : "+str(c))

    def fermer_enveloppe(self):
        """Ajoute uniquement les faces manquantes ; ne répare pas les brèches."""
        lot=[]
        for c,cell in self.plan.cases.items():
            if not cell.accessible:continue
            for d in AXES:
                n=mul(d,-1);q=add(c,d)
                if (q not in self.plan.cases or self.plan.cases[q].type=="exterieur") and not cell.surface(n):
                    lot.append((cell,n))
        cout=sum(PA.fiche("coque",cell.materiau)["cout"] for cell,_ in lot)
        if cout>self.plan.budget:raise ValueError("Devis insuffisant : "+str(cout)+" crédits")
        PA.oublier_masse(self.plan)
        avant=PA.masse_structure_kg(self.plan)
        for cell,n in lot:cell.surfaces.append(Surface(n,cell.materiau,sorte="coque"))
        PA.oublier_masse(self.plan)
        self.plan.budget-=cout;self.plan.masse_ajoutee+=PA.masse_structure_kg(self.plan)-avant
        self.reconcilier();self.noter(f"Enveloppe : {len(lot)} faces ajoutées")
        return len(lot)

    def allumer(self,c):
        if not self.respirable(c):raise ValueError("Atmosphère insuffisante")
        self.feux[c]=max(.2,self.feux.get(c,0))
        self.noter(f"Incendie en {c}")

    def _compatible(self,m,vol=None):
        o=m.objet;f=m.fiche;cell=self.plan.cases[m.case]
        if not o.actif:return "désactivé"
        if o.etat<300 or cell.etat<300:return "endommagé"
        if not cell.accessible and f.get("lieu","interieur")=="interieur" and not f.get("vide"):
            return "volume inaccessible"
        if not f.get("vide") and f.get("lieu","interieur")=="interieur" and not self.respirable(m.case):
            # Un recycleur doit pouvoir remettre en pression une pièce vide.
            if not f.get("air"):return "atmosphère"
        if cell.accessible and f.get("lieu","interieur")=="interieur":
            s=cell.surface(o.face)
            if not s or not s.ferme:return "support absent"
            g=self._pesanteur(m.case,vol)
            if not montage_compatible(o,g,bool(self.plan.tambour and self.plan.tambour.contient(self.plan.position(m.case)))):
                return "orientation / tenue"
        return ""

    def _pesanteur(self,case,vol=None):
        vol=vol or self.vol
        lieu=None if vol.loin else (vol.position,vol.attitude,id(vol))
        cle=(lieu,vol.omega,vol.alpha,vol.acceleration,vol.centre_masse,id(self.plan.tambour))
        if cle!=self._gravite_cle:
            self._gravite_cle=cle
            self._gravite={}
        connu=self._gravite.get(tuple(case))
        if connu is None:
            connu=pesanteur(vol,self.plan.position(case),self.plan.tambour)
            self._gravite[tuple(case)]=connu
        return connu

    @contextmanager
    def fige(self):
        """Pendant que le pilote réfléchit, rien ne change à bord : le courant se répartit une fois, pas à chaque question."""
        deja=self._fige
        self.alimenter();self._fige=True
        try:yield
        finally:self._fige=deja

    def _cle_alimentation(self):
        """Ce qui change le service : montage, air, état, radiateurs. Pas le pas de temps."""
        reseaux=getattr(self.plan,"reseaux",None)
        empreinte_reseau=None if reseaux is None else (reseaux.suite,tuple(sorted((s["id"],s["ouvert"],s["etat"]) for s in reseaux.segments.values())))
        vol=self.vol
        # Loin de tout astre, ni la position ni l'attitude ne changent la pesanteur à bord.
        lieu=None if vol.loin else (vol.position,vol.attitude)
        return (lieu,vol.omega,vol.alpha,vol.acceleration,vol.centre_masse,
            self.mode_radiateurs,self.facteur_poussee,empreinte_reseau,self.appoint,tuple(sorted(self.climat.items())),
            tuple((m.uid,m.objet.etat,m.objet.actif,tuple(m.objet.face),m.case,self.plan.cases[m.case].etat,
                   self.respirable(m.case) if m.case in self.gaz else False) for m in self.machines.values()))

    def alimenter(self):
        """Bus commun + production dédiée aux moteurs ; délestage déterministe."""
        if self._fige:return
        cle=self._cle_alimentation()
        if cle==self._alim_cle:
            return
        disponibles=[]
        for m in self.machines.values():
            m.service=0.;m.motif=self._compatible(m)
            if not m.motif and not self._alimente(m):
                m.motif="reseau coupe"
            if not m.motif:disponibles.append(m)
        tient=lambda m:m.objet.etat/1000*self.climat.get(m.uid,1.)   # une machine gelée ou brûlante rend moins
        prod=sum(max(0,m.fiche.get("energie",0))*tient(m) for m in disponibles)
        dediee=sum(m.fiche.get("energie_moteurs",0)*tient(m) for m in disponibles)
        demande=servie=0.;reste=prod
        sources={p.source for p in self.vol.propulseurs}
        # La centrale des moteurs dépanne le bord, avec des pertes ; puis viennent les batteries.
        voulu=sum(max(0,-m.fiche.get("energie",0)) for m in disponibles if m.uid not in sources)
        prete=min(dediee,max(0.,voulu-reste)/RENDEMENT)
        dediee-=prete;reste+=prete*RENDEMENT+self.appoint
        for m in sorted(disponibles,key=lambda x:(priorite(x.fiche),x.uid)):
            f=m.fiche;besoin=max(0,-f.get("energie",0))
            if m.uid in sources:
                m.service=m.objet.etat/1000;m.motif="disponible";continue
            demande+=besoin
            fraction=min(1.,reste/besoin) if besoin else 1.
            tire=besoin*fraction;reste-=tire;servie+=tire
            m.service=fraction*tient(m)
            m.motif="température" if not self.climat.get(m.uid,1.) else "en service" if fraction>=.999 else "délestage" if fraction==0 else "puissance réduite"
        chaleur=sum(m.service*m.fiche.get("chaleur",0) for m in disponibles if m.uid not in sources)
        chaudes=sum(m.service*m.fiche.get("chaleur",0) for m in disponibles if m.uid not in sources and (m.fiche.get("energie",0)>0 or m.fiche.get("energie_moteurs")))
        froid=sum(m.service*m.fiche.get("evacue",0) for m in disponibles)*{"sortis":1.,"orientes":.7,"rentres":.2}.get(self.mode_radiateurs,1.)
        self.reseau={"production":prod,"demande":demande,"servie":servie,"dediee":dediee,
                     "chaleur":chaleur,"sources":chaudes,"evacuation":froid,"reste":reste,"prete":prete*RENDEMENT,"appoint":self.appoint}
        self._alim_cle=cle
        self._suivre_efforts()

    def capacite_electrique(self):
        """Ce que les batteries et les condensateurs en état peuvent garder, en unités·heures."""
        return sum(m.fiche.get("accumule",0)*m.objet.etat/1000 for m in self.machines.values() if m.objet.etat>=300)

    def _accumuler(self,dt):
        """Les batteries comblent ce qui manque au bord, puis se rechargent de ce que rien n'emploie."""
        capacite=self.capacite_electrique()
        if not capacite and not self.appoint:return
        self.charge=min(self.charge,capacite);h=dt/3600
        manque=self.reseau["demande"]-(self.reseau["servie"]-self.appoint)
        appoint=round(min(manque,self.charge/h),6) if manque>1e-6 and self.charge>1e-9 else 0.
        if appoint!=self.appoint:
            self.appoint=appoint;self.alimenter()
        if appoint:self.charge=max(0.,self.charge-appoint*h)
        elif self.part_reseau>=1.:   # les moteurs électriques passent avant la recharge
            self.charge=min(capacite,self.charge+max(0.,self.reseau["reste"]+self.reseau["dediee"]-self.demande_moteurs)*h*RENDEMENT)

    def _air(self,dt):
        vivants=defaultdict(int)
        for n,g,_ in self._vivants():
            if n not in self.en_tenue and n not in getattr(self,"dependants",{}):vivants[self.zone_case.get(g.case,-1)]+=1
        for case,poids in getattr(self,"dependants",{}).values():
            vivants[self.zone_case.get(case,-1)]+=poids
        total=sum(vivants[i] for i in range(len(self.zones)))
        latent=min(self.eau_latente,total*(CAL.EAU_LATENTE_JOUR-CAL.EAU_METABOLIQUE_JOUR)*dt/86400.)
        self.eau_latente-=latent
        for i,z in enumerate(self.zones):
            n=len(z);gas=[sum(self.gaz[c][j] for c in z) for j in range(3)]
            if self.fuites[i]:
                facteur=exp(-self.fuites[i]*dt/(4*n))
                gas=[m*facteur for m in gas]
            occupants=vivants[i]
            cons=min(gas[1],O2_S*occupants*dt)
            gas[1]-=cons;gas[2]+=cons*CO2_S/O2_S
            recycle=sum(m.service*m.fiche.get("air",0) for m in self.machines.values() if self.zone_case.get(m.case)==i)
            co2=min(gas[2],recycle*CO2_S*dt)
            gas[2]-=co2
            gas[1]+=co2*(32/44)   # le recyclage du gaz carbonique perd un sixième de l'oxygène respiré
            # En carrière, une réserve d'oxygène comble ce qui manque, tant qu'il en reste. Elle ne retire pas le gaz carbonique.
            if self.besoins_externes and not self.fuites[i] and gas[1]<AIR[1]*n and (self.zones_oxygene is None or i in self.zones_oxygene):
                gas[1]+=self.prendre("oxygene",AIR[1]*n-gas[1])
            self.stocks["carbone"]=self.stock("carbone")+co2*(12/44)
            # Une réserve d'air en kg est nécessaire pour remplacer les fuites.
            if recycle and not self.fuites[i] and not self.besoins_externes:
                manque=max(0.,M_AIR*n-sum(gas))
                x=self.prendre("air",min(manque,recycle*.005*dt))
                gas=list(add(gas,melange(x)))
            air=tuple(x/n for x in gas)
            for c in z:self.gaz[c]=air
            HU.zone(self,z,dt,cons,occupants,recycle,latent*occupants/max(1,total),VOLUME)

    def _produire(self,dt):
        for m in self.machines.values():
            f=m.fiche;fraction=m.service*dt/3600
            if not f.get("production") or not fraction:continue
            for k,v in f.get("consommation",{}).items():
                if v:fraction=min(fraction,self.stock(k)/v)
            for k,v in f["production"].items():
                if v:
                    capacite=self.capacite(k)
                    if capacite:fraction=min(fraction,max(0.,capacite-self.stock(k))/v)
            for k,v in f.get("consommation",{}).items():self.prendre(k,v*fraction)
            for k,v in f["production"].items():self.stocks[k]=self.stock(k)+v*fraction

    def _pas_possible(self,a,b,urgence=False):
        if not self.plan.libre(a,b):return False
        return self._porte_franchissable(a,b) and self._case_praticable(b,urgence)

    def _porte_franchissable(self,a,b):
        """Une porte fermée ne s'ouvre pas contre une trop forte différence de pression."""
        if self.portes.get(a,True) and self.portes.get(b,True):
            return True
        try:
            for case in (a,b):
                if not self.portes.get(case,True):
                    self._verifier_ouverture(case)
        except ValueError:
            return False
        return True

    def ouvrir_au_passage(self,a,b):
        """Seulement pour un marcheur qui a déjà payé son pas, jamais en projection."""
        for case in (a,b):
            if not self.portes.get(case,True):
                self.porte(case,True)

    def _case_praticable(self,b,urgence=False):
        """On y respire, on n'y est pas écrasé, et l'on y tient debout s'il y a de la pesanteur."""
        if not urgence and not self.respirable(b):return False
        g=self._pesanteur(b)
        if norme(g)>DEBOUT*G:return False
        if norme(g)>.3*G and not any(self.plan.appui_naturel(b,s.normale,g) for s in self.plan.cases[b].surfaces):
            return False
        return True

    def _prise(self,q):
        return any(maintien(o) for o in self.plan.cases[q].objets)

    def _cout_prise(self,q,bottes=False,prehension=1000):
        """En apesanteur, une poignée installée aide. Une paroi nue ne vaut pas une prise."""
        grav=self._pesanteur(q)
        if norme(grav)>.3*G:return 0
        if any(self.plan.appui_naturel(q,s.normale,grav) for s in self.plan.cases[q].surfaces):return 0
        if bottes and any(s.magnetique for s in self.plan.cases[q].surfaces):return 0
        if self._prise(q):
            return 1 if prehension>=500 else 4
        if any(s.ferme for s in self.plan.cases[q].surfaces):
            return 4
        return 8

    def chemin(self,a,b,urgence=False,bottes=False,prehension=1000):
        """Dijkstra : voies pressurisées, portes verrouillées, gravité, appuis et bottes."""
        if a not in self.gaz or b not in self.gaz:return None
        file=[(0.,a)];cout={a:0.};prev={a:None}
        # Ce que coûte une case ne dépend pas de celle d'où l'on vient : on ne le calcule qu'une fois par trajet.
        prix={};closes={}
        def entrer(q):
            if not self._case_praticable(q,urgence):return None
            return 2+(0 if self.respirable(q) else 12)+(2 if q in self.portes and not self.portes[q] else 0)+self._cout_prise(q,bottes,prehension)
        def murs(q):
            cell=self.plan.cases.get(q);faces={}
            if cell is None or not cell.accessible:return AXES
            for s in cell.surfaces:faces.setdefault(s.normale,s)
            return {n for n,s in faces.items() if s.ferme}
        closes[a]=murs(a)
        while file:
            t,c=heappop(file)
            if t!=cout[c]:continue
            if c==b:
                r=[]
                while c is not None:r.append(c);c=prev[c]
                return r[::-1]
            for d,envers in VOISINS:
                q=(c[0]+d[0],c[1]+d[1],c[2]+d[2])
                if q not in self.gaz:continue
                if q not in closes:closes[q]=murs(q)
                if envers in closes[c] or d in closes[q]:continue
                if not self._porte_franchissable(c,q):continue
                if q not in prix:prix[q]=entrer(q)
                if prix[q] is None:continue
                nouveau=t+prix[q]
                if nouveau<cout.get(q,float("inf")):
                    cout[q]=nouveau;prev[q]=c;heappush(file,(nouveau,q))
        return None

    def ordonner(self,n,c):
        if n not in self.vies or c not in self.gaz:raise ValueError("Ordre spatial invalide")
        self.vies[n].ordre=tuple(c)

    def _marcher(self,g,v,chemin,dt):
        if len(chemin)<2:v.avance=0.;return True
        if g.protection:
            if norme(pesanteur(self.vol,self.plan.position(g.case),self.plan.tambour))>DEBOUT*G:return False
            g.protection=""
        v.avance+=dt
        while len(chemin)>1:
            q=chemin[1]
            duree=2+(0 if self.respirable(q) else 12)+(2 if q in self.portes and not self.portes[q] else 0)
            if v.avance<duree:break
            if not self._pas_possible(g.case,q,not self.respirable(g.case)):v.avance=0;break
            self.ouvrir_au_passage(g.case,q)
            v.avance-=duree;g.case=q;chemin=chemin[1:]
            grav=pesanteur(self.vol,self.plan.position(q),self.plan.tambour)
            faces=[s.normale for s in self.plan.cases[q].surfaces if self.plan.appui_naturel(q,s.normale,grav)]
            if faces:g.face=faces[0]
            elif g.bottes and norme(grav)<=.3*G:
                faces=[s.normale for s in self.plan.cases[q].surfaces if s.magnetique]
                if faces:g.face=faces[0]
        if len(chemin)==1:v.avance=0.;return True
        return False

    def regler_repas(self,mode):
        if mode not in ("collectif","personnel"):raise ValueError("Mode de repas inconnu")
        self.mode_repas=mode

    def ouvrir_repas(self,creneau,ouvrir):
        if creneau not in N.HORAIRES:raise ValueError("Créneau inconnu")
        fermes=set(self.repas_fermes)
        if ouvrir:fermes.discard(creneau)
        else:fermes.add(creneau)
        self.repas_fermes=sorted(fermes)

    def repas_autorise(self):
        return self.mode_repas=="personnel" or (N.creneau(self.vol.propre) is not None and N.creneau(self.vol.propre) not in self.repas_fermes)

    def carences_connues(self,nom):
        v=self.vies[nom]
        return {k:{"nom":N.NUTRIMENTS[k]["nom"],"gravite":round(v.carences[k])} for k in v.diagnostics if v.carences.get(k,0)>0}

    def diagnostiquer(self,nom):
        g=self.plan.gens[nom];v=self.vies[nom]
        if not any(m.case==g.case and m.capable and m.fiche.get("services",{}).get("soins") for m in self.machines.values()):
            raise ValueError("Amenez la personne dans un local médical opérationnel")
        for k,n in v.carences.items():
            if n>=10:v.diagnostics[k]=round(n)
        return self.carences_connues(nom)

    def prescrire(self,nom,k,jours=7):
        if k not in self.vies[nom].diagnostics:raise ValueError("Carence non diagnostiquée")
        if not isinstance(jours,int) or not 1<=jours<=180:raise ValueError("Durée invalide")
        self.vies[nom].traitements[k]=jours

    def _nutrition(self,nom,g,v,dt):
        N.bilan(v,dt)
        jour=int(self.vol.propre//86400)
        if v.dernier_traitement==jour or not v.traitements:return
        if not any(m.case==g.case and m.capable and m.fiche.get("services",{}).get("soins") for m in self.machines.values()):return
        v.dernier_traitement=jour
        for k in list(v.traitements):
            cle="supplement:"+k
            if self.stock(cle)>=1:
                self.prendre(cle,1);N.dose(v,k,1)
                v.traitements[k]-=1
                if v.traitements[k]<=0:del v.traitements[k]

    def _besoins(self,dt):
        for nom,g,v in self._vivants():
            self._nutrition(nom,g,v,dt)
            # Une carence énergétique ou protéique ralentit le rétablissement,
            # sans ajouter de second système de blessures.
            v.fatigue=clamp(v.fatigue+max(v.carences["energie"],v.carences["proteines"])/100*dt/JOUR,0.,2.)
            for k,duree in (("faim",JOUR),("soif",JOUR/3),("fatigue",JOUR*2/3),("hygiene",JOUR),("isolement",2*JOUR)):
                setattr(v,k,clamp(getattr(v,k)+dt/duree,0.,2.))
            if not self.respirable(g.case):v.sante=max(0.,v.sante-dt/180)
            if max(v.faim,v.soif,v.fatigue)>1.5:v.sante=max(0.,v.sante-dt/JOUR)
            if g.case in self.feux:v.sante=max(0.,v.sante-self.feux[g.case]*dt/600)
            grav=pesanteur(self.vol,self.plan.position(g.case),self.plan.tambour)
            if norme(grav)>DEBOUT*G and not self._protege(g,grav):
                v.sante=max(0.,v.sante-(norme(grav)/G-DEBOUT)*dt/300)
            if v.sante<=0:v.tache="décédé";g.protection=""

    def _protege(self,g,grav):
        for o in self.plan.cases[g.case].objets:
            if o.type==g.protection and o.face==g.face and o.actif and o.etat>=300 and self.plan.cases[g.case].surface(o.face) and self.plan.cases[g.case].surface(o.face).ferme and min(o.retenue,VARIANTES[o.variante]["charge"])>=norme(grav)/G:
                return dot(grav,mul(g.face,-1))>=.8*norme(grav)
        return False

    def _sur(self,g,vol):
        a=pesanteur(vol,self.plan.position(g.case),self.plan.tambour);charge=norme(a)/G
        return charge<=.3 or self._protege(g,a) or (charge<=DEBOUT and self.plan.appui_naturel(g.case,g.face,a))

    def _securiser(self,prevu,dt,occupes):
        # Réserver les sièges et chercher un trajet réellement praticable sous le champ actuel.
        for nom,g,v in self._vivants():
            # Le contrôleur de carrière conserve l’autorité du trajet pédiatrique.
            if nom in getattr(self,"dependants",{}):continue
            if self._sur(g,prevu):continue
            a=pesanteur(prevu,self.plan.position(g.case),self.plan.tambour)
            if norme(a)<=DEBOUT*G:
                faces=[s.normale for s in self.plan.cases[g.case].surfaces if self.plan.appui_naturel(g.case,s.normale,a)]
                if faces and norme(pesanteur(self.vol,self.plan.position(g.case),self.plan.tambour))<=.3*G:
                    g.face=faces[0];v.tache="préparation : appui";continue
            candidats=[]
            for m in self.machines.values():
                o=m.objet
                if not o.retenue or not o.actif or o.etat<300 or (m.case,o.face) in occupes or not self.respirable(m.case):continue
                s=self.plan.cases[m.case].surface(o.face)
                if not s or not s.ferme:continue
                grav=pesanteur(prevu,self.plan.position(m.case),self.plan.tambour)
                if min(o.retenue,VARIANTES[o.variante]["charge"])<norme(grav)/G or dot(grav,mul(o.face,-1))<.8*norme(grav):continue
                chemin=self.chemin(g.case,m.case)
                if chemin:candidats.append((len(chemin),m.uid,m,chemin))
            if candidats:
                _,_,m,chemin=min(candidats);occupes.add((m.case,m.objet.face))
                v.tache="mise en sécurité";v.destination=m.case;v.cible=m.uid
                if self._marcher(g,v,chemin,dt):
                    g.face=m.objet.face;g.protection=m.objet.type;v.tache="attaché : prêt"
            else:v.tache="sécurité : aucune protection accessible"

    def _services(self,dt,preparation,engages=(),prevu=None):
        occupes=defaultdict(int)
        for nom,g,v in self._vivants():
            if nom in engages:continue
            if preparation and self.respirable(g.case):continue
            if g.protection:
                if norme(pesanteur(self.vol,self.plan.position(g.case),self.plan.tambour))>DEBOUT*G:continue
                if prevu and self._protege(g,pesanteur(prevu,self.plan.position(g.case),self.plan.tambour)) and norme(pesanteur(prevu,self.plan.position(g.case),self.plan.tambour))>.3*G:continue
                g.protection=""
            if norme(pesanteur(self.vol,self.plan.position(g.case),self.plan.tambour))>DEBOUT*G:
                v.tache="immobile : accélération";continue
            if not self.respirable(g.case):
                # Recherche du refuge le plus proche, même à travers une zone dépressurisée.
                routes=[(len(ch),c,ch) for c in self.gaz if self.respirable(c) and (ch:=self.chemin(g.case,c,True))]
                if routes:
                    _,c,ch=min(routes);v.tache="évacuation";v.destination=c;self._marcher(g,v,ch,dt)
                else:v.tache="urgence : aucun refuge"
                continue
            if v.ordre is not None:
                ch=self.chemin(g.case,v.ordre)
                if not ch:v.tache="ordre inaccessible";continue
                v.tache="ordre de déplacement";v.destination=v.ordre
                if self._marcher(g,v,ch,dt):v.ordre=None;v.tache="ordre accompli"
                continue
            # Besoins personnels et soin. Les services sont choisis selon leurs
            # capacités, leur alimentation et leur accessibilité, pas le type de tuile.
            besoins={k:getattr(v,k) for k in ("faim","soif","fatigue","hygiene","isolement")}
            besoins["soins"]=1-v.sante
            choix=[]
            for m in self.machines.values():
                if not m.capable or not self.respirable(m.case):continue
                for service,places in m.fiche.get("services",{}).items():
                    if occupes[m.uid,service]>=max(1,int(places)) or places<=0:continue
                    score=besoins.get(service,0)
                    if service=="faim" and (self.stock("rations")<=0 or not self.repas_autorise()):continue
                    if service in ("soif","hygiene") and self.stock("eau")<=0:continue
                    if service=="soins" and self.stock("medicaments")<=0:continue
                    if score<(.12 if service=="soins" else .25):continue
                    ch=self.chemin(g.case,m.case)
                    if ch:choix.append((-(score+(0.4 if service=="soins" else 0)),len(ch),m.uid,service,m,ch))
            if choix:
                _,_,_,service,m,ch=min(choix);occupes[m.uid,service]+=1
                v.tache=service;v.destination=m.case;v.cible=m.uid
                if self._marcher(g,v,ch,dt):self._servir(v,m,service,dt)
            else:
                v.tache="veille";v.destination=None;v.cible="";v.avance=0.

    def _servir(self,v,m,service,dt):
        # Taux par heure ; eau en L, rations/soins en unités de jeu.
        debit={"faim":1.,"soif":1.5,"hygiene":3.,"soins":.25}
        soulagement={"faim":1.,"soif":.9,"fatigue":.15,"hygiene":.8,"isolement":.4,"soins":.12}[service]
        temps=dt/3600*m.service
        k={"faim":"rations","soif":"eau","hygiene":"eau","soins":"medicaments"}.get(service)
        if k:temps=self.prendre(k,temps*debit[service])/debit[service]
        if service=="soins":v.sante=min(1.,v.sante+soulagement*temps)
        else:setattr(v,service,max(0.,getattr(v,service)-soulagement*temps))
        if service=="faim":N.bilan(v,0.,temps*debit["faim"])

    def _incendies(self,dt):
        for c,feu in list(sorted(self.feux.items())):
            if feu<=1e-4:
                self.feux.pop(c,None);continue
            if c not in self.gaz or self.o2(c)<8000:
                self.feux[c]=feu*exp(-dt/15);continue
            a=list(self.gaz[c]);brule=min(a[1],feu*.0005*dt)
            a[1]-=brule;a[2]+=brule;self.gaz[c]=tuple(a)
            cell=self.plan.cases[c]
            cell.etat=max(0,cell.etat-feu*dt*.2)
            for o in cell.objets:o.etat=max(0,o.etat-feu*dt*.4)
            self.feux[c]=min(1.,feu+dt*.0005)
            if feu>.5:
                for d in AXES:
                    q=add(c,d)
                    if q in self.gaz and self._air_lie(c,q) and self.o2(q)>12000 and q not in self.feux:
                        self.feux[q]=min(.2,feu*dt/300)
        self.feux={c:f for c,f in self.feux.items() if f>1e-4}

    def _interventions(self,dt):
        """Interventions prioritaires, stock limité. Réparation locale, pas de téléportation."""
        reserves=set();engages=set()
        for nom,g,v in self._vivants():
            if g.protection or v.ordre is not None or not self.respirable(g.case):continue
            options=[]
            if self.stock("extincteur")>0:
                for c,feu in self.feux.items():
                    if c in reserves:continue
                    ch=self.chemin(g.case,c)
                    if ch:options.append((0,len(ch),str(c),c,ch,"feu",None))
            if self.stock("composants")>0 and any(m.capable and m.fiche.get("services",{}).get("reparation") for m in self.machines.values()):
                for m in self.machines.values():
                    if m.objet.etat>=950 or m.uid in reserves:continue
                    ch=self.chemin(g.case,m.case)
                    if ch:options.append((1 if m.objet.type==self.priorite_reparation else 2,len(ch),m.uid,m.case,ch,"machine",m))
                for c,cell in self.plan.cases.items():
                    if c in reserves or not cell.accessible:continue
                    s=next((s for s in cell.surfaces if s.etat<950),None)
                    if s:
                        ch=self.chemin(g.case,c)
                        if ch:options.append((1,len(ch),str(c),c,ch,"paroi",s))
            if not options:continue
            _,_,cle,c,ch,genre,obj=min(options,key=lambda x:x[:3]);engages.add(nom)
            reserves.add(obj.uid if genre=="machine" else c)
            v.tache="éteindre" if genre=="feu" else "réparer";v.destination=c;v.cible=str(cle)
            if not self._marcher(g,v,ch,dt):continue
            if genre=="feu":
                quantite=self.prendre("extincteur",dt/120)
                self.feux[c]=max(0.,self.feux[c]-quantite*2)
            else:
                n=self.prendre("composants",dt/1800)
                cible=obj.objet if genre=="machine" else obj
                cible.etat=min(1000,cible.etat+n*1000)
        return engages

    def manuel(self,source,gaz,direction):
        p=next(p for p in self.vol.propulseurs if p.source==source)
        if not 0<=gaz<=1:raise ValueError("Gaz invalide")
        d=dans_cone(p.axe,direction,p.angle)
        self._tenue_tuyeres=None
        self.mode="manuel";self.commandes[source]=(gaz,d)

    def tenir(self,acc,omega=ZERO,pas=0.):
        """Consigne automatique répartie entre les propulseurs disponibles.

        `pas` est la durée pendant laquelle la commande sera tenue sans être relue.
        """
        if not all(isfinite(x) for x in (*acc,*omega)) or len(acc)!=3 or len(omega)!=3:raise ValueError("Consigne invalide")
        if not isfinite(norme(acc)*self.vol.masse):raise ValueError("Consigne invalide")
        if norme(omega)>.2:raise ValueError("Consigne hors domaine du banc")
        self.cible_acc=tuple(acc);self.cible_rotation=tuple(omega);self.mode="auto"
        self.horizon=max(HORIZON,float(pas))
        self._tenue_tuyeres=None

    def maintien_restant(self,acc,omega=ZERO):
        """Temps propre restant sur une consigne déjà engagée et identique."""
        if (self.mode!="auto" or self._tenue_tuyeres is None
                or self.cible_acc!=tuple(acc) or self.cible_rotation!=tuple(omega)):
            return 0.
        return max(0.,self._tenue_tuyeres[0]-self.vol.propre)

    def arreter(self):
        self._tenue_tuyeres=None
        self.mode="manuel";self.commandes={p.source:(0.,p.axe) for p in self.vol.propulseurs};self.vol.volants=ZERO
        for p in self.vol.propulseurs:p.regler(0,p.axe)

    def _candidats(self,p):
        ref=(0,0,1) if abs(p.axe[2])<.9 else (0,1,0)
        a=unit(cross(p.axe,ref));b=cross(p.axe,a);ang=radians(p.angle)
        r=[p.axe,p.direction]
        for x in (a,mul(a,-1),b,mul(b,-1)):
            if ang:r.append(add(mul(p.axe,cos(ang)),mul(x,sin(ang))))
        return [d for d in r if self.plan.jet_libre(p.position,d)]

    def _ports_domaine(self,domaine):
        reseaux=getattr(self.plan,"reseaux",None)
        if reseaux is None or not reseaux.present():
            return []
        return [p for p in reseaux.ports.values() if p["domaine"]==domaine]

    def _alimente(self,machine):
        """Sans câble enregistré, le bus simple reste le modèle déclaré."""
        ports=self._ports_domaine("electricite")
        if not ports:
            return True
        miens=[p["id"] for p in ports if p["proprietaire"]==machine.uid]
        if not miens:
            return True
        sources=[p["id"] for p in ports if p["proprietaire"]!=machine.uid]
        reseaux=self.plan.reseaux
        return any(reseaux.relies(a,b) for a in miens for b in sources)

    def _ergol_accessible(self,propulseur):
        """Sans conduite enregistrée, la réserve agrégée reste le modèle simple."""
        ports=self._ports_domaine("liquide")
        if not ports:
            return True
        miens=[p["id"] for p in ports if p["proprietaire"]==propulseur.source]
        if not miens:
            return True
        sources=[p["id"] for p in ports if str(p["proprietaire"]).startswith("reservoir")]
        if not sources:
            return True
        reseaux=self.plan.reseaux
        return any(reseaux.relies(a,b) for a in miens for b in sources)

    def _plafond(self,p):
        if p.source in self.eteints:return 0.
        m=self.machines.get(p.source)
        if self.vol.ergols.get(p.carburant,0)<=0:return 0.
        if not self._ergol_accessible(p):return 0.
        return m.service if m else 1.

    def _cle_allocation(self):
        # Après reprise, le cache est vide. En continu il doit donner la même
        # solution, même si la masse n'a varié que de quelques milligrammes.
        return (self.mode,self.horizon,self.gyroscopes,tuple(self.cible_acc),tuple(self.cible_rotation),
            tuple(self.vol.omega),tuple(self.vol.inertie),self.vol.masse,tuple(self.vol.centre_masse),
            tuple((p.source,p.poussee,self._plafond(p),p.gaz,tuple(p.direction),
                   tuple(p.position),tuple(p.axe),p.angle) for p in self.vol.propulseurs),
            tuple((e.source,tuple(e.position),tuple(self.vol._poussee(e))) for e in self.vol.efforts),
            self._structure_vue)

    def _repartir_ensemble(self,actives,cible,poids,sortie,total,effet):
        """Départ commun pour un grand nombre de petites tuyères.

        Les régler une à une n'en finit pas : chaque retouche fait tourner le vaisseau, et la suivante la défait.
        Ici toutes bougent à la fois vers la solution de moindre effort, puis chacune revient dans ses bornes.
        """
        libres=[(k,p,r,pl) for k,p,r,pl,_,libre in actives if libre]
        if len(libres)<=6:return total
        S=[[0.]*6 for _ in range(6)];colonnes=[]
        for k,p,r,pl in libres:
            cs=[effet(p,r,e) for e in ((1.,0.,0.),(0.,1.,0.),(0.,0.,1.))]
            colonnes.append(cs)
            for c in cs:
                for a in range(6):
                    if c[a]:
                        for b in range(6):S[a][b]+=c[a]*c[b]
        eps=1e-9*sum(S[a][a] for a in range(6)) or 1.
        for a in range(6):S[a][a]+=eps
        inverse=_inverse(S)
        if inverse is None:return total
        ecart=lambda t:sum((x-y)**2 for x,y in zip(cible,t))
        autres=tuple(t-sum(sortie[k][2][i] for k,*_ in libres) for i,t in enumerate(total))
        forces=[mul(sortie[k][1],sortie[k][0]) for k,*_ in libres]
        meilleur=(ecart(total),None,total);seuil=1e-8*max(1.,sum(x*x for x in cible))
        courant=total
        for _ in range(30):
            e=[x-y for x,y in zip(cible,courant)]
            y=[sum(m*x for m,x in zip(ligne,e)) for ligne in inverse]
            reglages=[]
            somme=list(autres)
            for n,(k,p,r,pl) in enumerate(libres):
                c=colonnes[n];f=forces[n]
                u=(f[0]+sum(a*b for a,b in zip(c[0],y)),f[1]+sum(a*b for a,b in zip(c[1],y)),f[2]+sum(a*b for a,b in zip(c[2],y)))
                d=_dans_debattement(p.axe,p.angle,u) if dot(u,p.axe)>0. else p.axe
                g=clamp(dot(u,d),0.,pl);forces[n]=u=mul(d,g)
                v=tuple(c[0][i]*u[0]+c[1][i]*u[1]+c[2][i]*u[2] for i in range(6))
                reglages.append((k,g,d,v))
                for i in range(6):somme[i]+=v[i]
            courant=tuple(somme);reste=ecart(courant)
            if reste<meilleur[0]:
                gain=meilleur[0]-reste;meilleur=(reste,reglages,courant)
                if reste<=seuil or gain<=1e-4*reste:break
            elif _>8:break
        if meilleur[1]:
            for k,g,d,v in meilleur[1]:sortie[k]=(g,d,v)
        return meilleur[2]

    def _allouer(self):
        """Allocation 6D bornée. Descente tuyère par tuyère, sans poussée négative.
        Une seule direction dans le cône de chaque tuyère et un gaz [0,1].
        """
        ps=self.vol.propulseurs
        if not ps:
            self.erreur_pilotage=float(bool(norme(self.cible_acc) or norme(self.cible_rotation)))
            return {}
        cle=self._cle_allocation()
        if cle==self._alloc_cle and self._alloc_cmds is not None:
            self.erreur_pilotage=self._alloc_erreur
            return dict(self._alloc_cmds)
        masse=self.vol.masse
        # Les efforts déjà présents font partie de la résultante : les tuyères visent le reste.
        f_ext,m_ext=ZERO,ZERO
        for source in self.vol.efforts:
            fp=self.vol._poussee(source)
            f_ext=add(f_ext,fp); m_ext=add(m_ext,cross(sub(source.position,self.vol.centre_masse),fp))
        force=sub(mul(self.cible_acc,masse),f_ext)
        alpha=tuple(clamp((a-b)/self.horizon,-.05,.05) for a,b in zip(self.cible_rotation,self.vol.omega))
        couple=sub(add(tuple(i*a for i,a in zip(self.vol.inertie,alpha)),
                   cross(self.vol.omega,tuple(i*w for i,w in zip(self.vol.inertie,self.vol.omega)))),m_ext)
        # Le terme gyroscopique peut dépasser le couple des tuyères. Viser l'impossible
        # fait basculer toutes les tuyères du même côté et perd la poussée.
        autorite=0.
        for p in ps:
            bras=norme(sub(p.position,self.vol.centre_masse))
            autorite+=p.poussee*bras*max(sin(radians(p.angle)),0.08)
        demande=norme(couple)
        if autorite>0. and demande>autorite:
            couple=mul(couple,autorite/demande)
        longueur=max(1.,max(norme(sub(p.position,self.vol.centre_masse)) for p in ps))
        # Sans poussée demandée, les tuyères ne savent que pousser dans le même sens.
        # Garder le poids de la force empêcherait tout couple : la rotation passerait avant.
        poids=0.05 if norme(force)<0.05*sum(p.poussee for p in ps) else 1.
        # Chaque tuyère à son tour prend la force qui réduit le mieux l'écart, dans son
        # débattement. On s'arrête dès qu'un tour complet ne change plus rien.
        tuyeres=[]
        for p in ps:
            r=mul(sub(p.position,self.vol.centre_masse),PRIORITE_ROTATION/longueur)
            candidats=self._candidats(p)
            tuyeres.append((p.source,p,r,self._plafond(p),candidats,len(candidats)==(6 if p.angle else 2)))
        cible=(*mul(force,poids),*mul(couple,PRIORITE_ROTATION/longueur))
        def effet(p,r,d):
            dx,dy,dz=d;F=p.poussee
            return (dx*F*poids,dy*F*poids,dz*F*poids,(r[1]*dz-r[2]*dy)*F,(r[2]*dx-r[0]*dz)*F,(r[0]*dy-r[1]*dx)*F)
        # On repart des commandes en cours : en croisière, elles sont déjà presque justes.
        sortie={};total=(0.,)*6;actives=[]
        for k,p,r,plafond,candidats,libre in tuyeres:
            g=min(p.gaz,plafond) if p.direction in candidats else 0.
            vise=tuple(x*g for x in effet(p,r,p.direction));sortie[k]=(g,p.direction,vise)
            total=tuple(t+x for t,x in zip(total,vise))
            if plafond<=0. or p.poussee<=0.:   # une tuyère éteinte ne change rien à la répartition
                sortie[k]=(0.,p.axe,(0.,)*6);continue
            fixes=[]
            for d in candidats:   # l'effet d'une direction fixe ne change pas d'un tour à l'autre
                c=effet(p,r,d);fixes.append((d,c,max(1e-12,sum(x*x for x in c))))
            actives.append((k,p,r,plafond,fixes,libre))
        if len(actives)>6:
            total=self._repartir_ensemble(actives,cible,poids,sortie,total,effet)
        seuil=1e-5*max(1.,norme(cible))
        for _ in range(24):
            change=0.
            for k,p,r,plafond,fixes,libre in actives:
                avant=sortie[k][2]
                a0,a1,a2,a3,a4,a5=avant;t0,t1,t2,t3,t4,t5=total
                b=b0,b1,b2,b3,b4,b5=(cible[0]-t0+a0,cible[1]-t1+a1,cible[2]-t2+a2,cible[3]-t3+a3,cible[4]-t4+a4,cible[5]-t5+a5)
                essais=fixes
                if libre:
                    d=_dans_debattement(p.axe,p.angle,_force_ideale(r,poids,b));c=effet(p,r,d)
                    essais=[*fixes,(d,c,max(1e-12,c[0]*c[0]+c[1]*c[1]+c[2]*c[2]+c[3]*c[3]+c[4]*c[4]+c[5]*c[5]))]
                # L'écart au carré baisse de 2 g (b·c) − g² |c|² : pas besoin de le recalculer en entier.
                gain,g,d,c=1e-9,0.,p.axe,None
                for d_,c_,n in essais:
                    bc=b0*c_[0]+b1*c_[1]+b2*c_[2]+b3*c_[3]+b4*c_[4]+b5*c_[5]
                    if bc<=0.:continue
                    g_=bc/n
                    if g_>plafond:g_=plafond
                    mieux=g_*(2.*bc-g_*n)
                    if mieux>gain:gain,g,d,c=mieux+1e-9,g_,d_,c_
                vise=(c[0]*g,c[1]*g,c[2]*g,c[3]*g,c[4]*g,c[5]*g) if c else (0.,)*6
                sortie[k]=(g,d,vise)
                e0,e1,e2,e3,e4,e5=vise[0]-a0,vise[1]-a1,vise[2]-a2,vise[3]-a3,vise[4]-a4,vise[5]-a5
                total=(t0+e0,t1+e1,t2+e2,t3+e3,t4+e4,t5+e5)
                change=max(change,abs(e0),abs(e1),abs(e2),abs(e3),abs(e4),abs(e5))
            if change<=seuil:break
        if self.gyroscopes:   # ce que les tuyères ne savent pas tourner, les gyroscopes le tournent, plus lentement
            bras=PRIORITE_ROTATION/longueur
            manque=tuple(clamp((x-y)/bras,-i*self.gyroscopes,i*self.gyroscopes) for x,y,i in zip(cible[3:],total[3:],self.vol.inertie))
            self.vol.volants=manque
            total=(*total[:3],*(y+x*bras for y,x in zip(total[3:],manque)))
        self._mesurer(force,poids,total)
        self.erreur_pilotage=norme(sub(cible,total))/max(1.,norme(cible))
        cmds={k:(g,d) for k,(g,d,_) in sortie.items()}
        self._alloc_cle=cle
        self._alloc_cmds=cmds
        self._alloc_erreur=self.erreur_pilotage
        return dict(cmds)

    def _mesurer(self,force,poids,total):
        """Des moteurs inégaux se brident pour garder le cap : on retient la part de leur poussée qu'ils donnent vraiment ensemble."""
        voulue=norme(force)
        if poids<1. or not voulue or norme(self.vol.omega)>1e-3:return
        plein=ZERO
        for p in self.vol.propulseurs:plein=add(plein,mul(unit(p.axe),p.poussee*self._plafond(p)))
        if dot(plein,force)<.99*norme(plein)*voulue:return   # on vire encore
        plein=norme(plein)
        if plein<1e-9:return
        donnee=dot(total[:3],force)/voulue
        ancien=self.rendement()
        if donnee<.995*min(voulue,plein):self._rendements[self._cle_moteurs()]=max(donnee/plein,ancien*.98)   # peu à peu : un pas raté ne change pas la route
        elif ancien<1.:   # le centre de masse bouge avec les pleins : on remonte peu à peu tant que tout est donné
            self._rendements[self._cle_moteurs()]=min(1.,max(ancien*1.005,donnee/plein))

    def _cle_moteurs(self,sans=()):
        return tuple(0. if p.source in sans else round(self._plafond(p),2) for p in self.vol.propulseurs)

    def rendement(self,sans=()):
        """Voir _mesurer. Tant que rien n'est mesuré, ou dès qu'un moteur change d'état, la géométrie donne la première estimation."""
        cle=self._cle_moteurs(sans)
        if cle not in self._rendements:
            while len(self._rendements)>3:self._rendements.pop(next(iter(self._rendements)))
            self._rendements[cle]=self._part_centree(sans)
        return self._rendements[cle]

    def _part_centree(self,sans=()):
        from .machines import JEU,part_tenue
        moteurs=[(p,p.poussee*self._plafond(p)) for p in self.vol.propulseurs if p.source not in sans]
        plein=ZERO
        for p,n in moteurs:plein=add(plein,mul(unit(p.axe),n))
        if norme(plein)<1.:return 1.
        axe=unit(plein);moteurs=[(p,n) for p,n in moteurs if n>0 and dot(unit(p.axe),axe)>.5]
        centre=self.vol.centre_masse
        debattement=min(abs(dot(sub(p.position,centre),axe))*sin(radians(p.angle)) for p,_ in moteurs)
        u,w=(t for t in AXES[::2] if abs(dot(t,axe))<.5)
        return part_tenue(tuple((round(dot(sub(p.position,centre),u),2),round(dot(sub(p.position,centre),w),2),round(n)) for p,n in moteurs),round(debattement,2),JEU*PAS)

    def part_prevue(self):
        """Part du courant qu'auraient les moteurs électriques s'ils poussaient tous à fond maintenant, moteurs coupés compris."""
        self.alimenter()
        voulu=0.
        for p in self.vol.propulseurs:
            m=self.machines.get(p.source)
            if m and m.fiche.get("source")=="reseau":
                voulu+=max(0,-m.fiche.get("energie",0))*self._plafond(p)
        return min(1.,(self.reseau["reste"]+self.reseau["dediee"])/voulu) if voulu else 1.

    def _consignes(self,*,engager=False):
        # Le pilote répartit l'effort au début de la manœuvre ou au terme de
        # son horizon. Ni une prévision ni un sous-pas du bord ne valent ordre.
        self._suivre_efforts()
        if self.mode=="manuel":
            cmds=self.commandes
            self.erreur_pilotage=0.
        elif self._tenue_tuyeres is not None:
            cmds=self._tenue_tuyeres[1]
        else:
            cmds=self._allouer()
            if engager:
                self._tenue_tuyeres=(self.vol.propre+self.horizon,cmds)
        # Seule la demande est tenue. Chaque pas vérifie le service, le jet,
        # les ergols, la chauffe et le courant réellement disponibles.
        reste=self.reseau["reste"];dediee=self.reseau["dediee"]
        demandes={}
        voulu=0.   # le courant manquant se partage : tous les moteurs électriques baissent ensemble, sans faire tourner le vaisseau
        for p in self.vol.propulseurs:
            m=self.machines.get(p.source)
            if m and m.fiche.get("source")=="reseau":
                f,regime=m.fiche,self._regime_actuel(p);limites=limites_regime(f,"combat" if regime>1.0 else "route")
                voulu+=max(0,-(limites["energie"] if limites else f.get("energie",0)))*min(cmds.get(p.source,(0.,p.axe))[0],self._plafond(p))*max(1.,regime)
        self.demande_moteurs=voulu
        self.part_reseau=min(1.,(reste+dediee)/voulu) if voulu else 1.
        for p in self.vol.propulseurs:
            gaz,d=cmds.get(p.source,(0.,p.axe));gaz=min(gaz,self._plafond(p))
            if gaz and not self.plan.jet_libre(p.position,d):gaz=0.
            m=self.machines.get(p.source);f=m.fiche if m else {}
            regime=self._regime_actuel(p)
            limites=limites_regime(f,"combat" if regime>1.0 else "route")
            energie=limites["energie"] if limites else f.get("energie",0)
            besoin=max(0,-energie)*gaz*max(1.,regime)
            source=f.get("source","propre")
            duree=float((limites or {}).get("duree") or f.get("duree") or 0)
            if 0<duree<10000 and self._chauffe(p) and self.brules.get(p.source,0.)>=duree*3600:
                gaz=0.
            if source=="reseau" and besoin:
                gaz*=self.part_reseau
            elif source=="chambre" and not any(x.capable and x.objet.type==f.get("chambre") for x in self.machines.values()):
                # Chambre spécifique non décrite dans le contrat 3D : refus prudent.
                gaz=0.
            demandes[p.source]=(gaz,d)
        return demandes

    def prevision(self,cmds=None):
        # Seuls les ergols, les tuyères et les efforts changent : le reste est immuable.
        v=copy(self.vol);v.ergols=dict(v.ergols)
        v.propulseurs=[copy(p) for p in v.propulseurs];v.efforts=[copy(e) for e in v.efforts]
        if cmds is not None:
            for p in v.propulseurs:p.regler(*cmds.get(p.source,(0.,p.axe)))
        f,m=v.resultante();v.acceleration=mul(f,1/v.masse)
        iw=tuple(i*w for i,w in zip(v.inertie,v.omega))
        v.alpha=tuple(x/i for x,i in zip(sub(m,cross(v.omega,iw)),v.inertie))
        return v

    def _integrer_vol(self,vol,dt):
        # Une consigne longue ne réduit pas la précision d'une manœuvre courte.
        # Résolution de 0,25 s sur le pas ordinaire, au plus vingt tranches
        # en croisière. Vol3D conserve ses bornes adaptatives dans chaque tranche.
        limite=max(PAS_SIM,dt)/20
        while dt>1e-9:
            h=min(dt,limite)
            vol.avancer(h)
            dt-=h

    def _vol(self,dt,cmds,prevu,alertes):
        feu=any(f>.3 for f in self.feux.values())
        dangereux=[n for n,g,v in self._vivants() if not self._sur(g,prevu)]
        atmos=any(not self.respirable(g.case) and n not in self.en_tenue for n,g,v in self._vivants())
        if dangereux or feu or atmos or self.chaleur>100:
            if any(g>0 for g,d in cmds.values()):
                alertes.append("Poussée suspendue : "+("incendie" if feu else "atmosphère dangereuse" if atmos else "surchauffe" if self.chaleur>100 else "équipage non prêt ("+", ".join(dangereux)+")"))
            cmds={p.source:(0.,p.axe) for p in self.vol.propulseurs}
        essai=self.prevision(cmds)
        self._integrer_vol(essai,dt)
        if any(g>0 for g,d in cmds.values()) and any(not self._sur(g,essai) for n,g,v in self._vivants()):
            alertes.append("Poussée suspendue : protection insuffisante pendant le pas")
            essai=self.prevision({p.source:(0.,p.axe) for p in self.vol.propulseurs})
            self._integrer_vol(essai,dt)
        self.vol=essai
        for p in self.vol.propulseurs:
            if p.gaz and self._chauffe(p):
                self.brules[p.source]=self.brules.get(p.source,0.)+dt*p.gaz
            elif self.brules.get(p.source):   # la durée est celle d'une poussée d'affilée : éteint, le moteur refroidit aussi longtemps qu'il a brûlé
                self.brules[p.source]=max(0.,self.brules[p.source]-dt)

    def _chauffe(self,p):
        """Faux quand le moteur est au ralenti, sur un régime dix fois plus faible que sa fiche au moins : il refroidit alors comme éteint."""
        m=self.machines.get(p.source)
        return m is None or self.debits.get(m.objet.type,(1.,))[0]>=.1

    def _regime_actuel(self,p):
        """Poussée obtenue, rapportée à la fiche au même débit. 1 en croisière."""
        m=self.machines.get(p.source)
        if m is None:return 1.
        lu=propulsion(m.fiche)
        base=lu["force"]*1000 if lu and lu["force"] else 0.
        # Le débit ne demande rien de plus au moteur : la puissance ne change pas.
        debit=self.debits.get(m.objet.type,(1.,1.))[0] if float(self.facteur_poussee or 1.)<=1. else 1.
        return round(p.poussee/base/debit,9) if base else 1.

    def _pas(self,dt):
        self.reconcilier();self.alimenter()
        self._accumuler(dt)
        self._air(dt);self.alimenter()
        self._produire(dt)
        if not self.besoins_externes:
            self._besoins(dt)
        cmds=self._consignes(engager=True);prevu=self.prevision(cmds)
        preparation=any(g>0 for g,d in cmds.values()) and any(not self._sur(g,prevu) for n,g,v in self._vivants())
        if preparation and self.preparation:
            self._securiser(prevu,dt,{(g.case,g.face) for n,g,v in self._vivants() if g.protection})
        if not self.besoins_externes:
            engages=self._interventions(dt) if not preparation else set()
            # Les interventions et la préparation réservent les personnes pour ce pas.
            self._services(dt,preparation,engages,prevu)
        if not self.besoins_externes:
            self._incendies(dt)
        alertes=[]
        if any(self.fuites.values()):alertes.append(f"Dépressurisation : {sum(bool(x) for x in self.fuites.values())} zone(s)")
        if any(not self.respirable(g.case) and n not in self.en_tenue for n,g,v in self._vivants()):alertes.append("Équipage en atmosphère dangereuse")
        if self.feux:alertes.append("Incendie(s) à bord")
        if self.reseau["servie"]+1e-6<self.reseau["demande"]:alertes.append("Délestage du réseau")
        if self.mode=="auto" and self.erreur_pilotage>.1:alertes.append("Consigne de vol hors capacité de l'agencement")
        if not self.besoins_externes:
            for k in ("rations","eau"):
                if self.stock(k)<=1e-6:alertes.append("Stock épuisé : "+k)
        self.alimenter()
        cmds=self._consignes();prevu=self.prevision(cmds)
        self._vol(dt,cmds,prevu,alertes)
        for p in self.vol.propulseurs:
            if not p.gaz or p.source not in self.machines:continue
            m=self.machines[p.source]
            limites=limites_regime(m.fiche,"combat" if self._regime_actuel(p)>1.0 else "route")
            usure=float((limites or {}).get("usure") or 1.0)
            # La croisière déclarée à 1 conserve l'usure historique. Au-delà, le régime use.
            if usure>1.0:
                m.objet.etat=max(0,m.objet.etat-(usure-1.0)*p.gaz*dt/3600)
        # Bilan thermique de jeu, sans prétendre modéliser les watts de chaque local.
        # Un réacteur chauffe selon ce qu'on lui demande, avec un fond qui ne s'arrête pas.
        fourni=self.reseau["production"]+self.reseau["dediee"]
        demande=self.reseau["servie"]-self.reseau["appoint"]+self.demande_moteurs*self.part_reseau
        self.regime=FOND+(1-FOND)*clamp(demande/fourni) if fourni else FOND
        h=self.reseau["chaleur"]-self.reseau["sources"]*(1-self.regime)+self.chaleur_locale
        for p in self.vol.propulseurs:
            if p.source not in self.machines:continue
            m=self.machines[p.source]
            regime=self._regime_actuel(p)
            limites=limites_regime(m.fiche,"combat" if regime>1.0 else "route")
            chaleur=limites["chaleur"] if limites else m.fiche.get("chaleur",0)*regime
            h+=chaleur*p.gaz
        h+=sum(self.feux.values())*30
        self.chaleur=max(0.,self.chaleur+(h-self.reseau["evacuation"])*dt/3600)
        if self.chaleur>100:
            alertes.append("Surchauffe")
            for m in self.machines.values():
                if m.capable and m.fiche.get("chaleur"):m.objet.etat=max(0,m.objet.etat-min(20.,self.chaleur-100)*dt/3600*facteur(m.objet.modifs,"usure"))
        for m in self.machines.values():
            if m.passif:continue
            if not m.capable and m.fiche.get("air"):alertes.append("Recycleur indisponible")
        for m in self.machines.values():
            if m.passif:alertes.append("Équipement sans service simulé : "+m.objet.nom)
            elif m.propulse and not any(p.source==m.uid for p in self.vol.propulseurs):alertes.append("Propulseur sans fiche de jet complète : "+m.objet.nom)
            elif m.fiche.get("effort") and not any(e.source==m.uid for e in self.vol.efforts):alertes.append("Effort sans fiche lisible : "+m.objet.nom)
        self._alerter(alertes)
        if self._tenue_tuyeres and self._tenue_tuyeres[0]<=self.vol.propre+1e-9:
            self._tenue_tuyeres=None

    def avancer(self,dt,tableau=True):
        if not isfinite(dt) or not 0<dt<=3600:raise ValueError("Durée : 0 à 3600 s propres")
        restant=dt
        while restant>1e-9:
            calme=not self.feux and not any(self.fuites.values())
            h=min(self.pas_max if calme else PAS_SIM,restant)
            if self.mode=="auto":
                if not isfinite(self.horizon):raise ValueError("Horizon de pilotage invalide")
                h=min(h,self._tenue_tuyeres[0]-self.vol.propre if self._tenue_tuyeres else self.horizon)
            if h<=1e-9:raise ValueError("Pas de simulation invalide")
            # Le vol peut refuser une collision ou un domaine physique invalide.
            # Un pas atomique : restaurer la simulation et ses ressources.
            avant=self._instantane()
            try:self._pas(h)
            except Exception:
                self._reprendre(avant);raise
            restant-=h
        return self.tableau() if tableau else None

    def _instantane(self):
        """Copie l'état mutable d'un pas, sans sérialiser tout le plan."""
        objets=[];surfaces=[];cases=[]
        for c,cell in self.plan.cases.items():
            cases.append((cell,cell.etat))
            for o in cell.objets:
                objets.append((o,o.uid,o.etat,o.actif,tuple(o.face)))
            for s in cell.surfaces:
                surfaces.append((s,s.etat,s.ouverture,s.materiau,s.sorte))
        return {"vol":self.vol.exporter(),"stocks":dict(self.stocks),"gaz":dict(self.gaz),
            "vapeur":dict(self.vapeur),"temperature_air":dict(self.temperature_air),"condensat":self.condensat,"eau_latente":self.eau_latente,"perte_vapeur":self.perte_vapeur,
            "portes":dict(self.portes),"feux":dict(self.feux),
            "vies":{n:asdict(v) for n,v in self.vies.items()},
            "cases":cases,"objets":objets,"surfaces":surfaces,
            "chaleur":self.chaleur,"charge":self.charge,"appoint":self.appoint,"suite":self.suite,"journal":list(self.journal),
            "alertes":list(self.alertes),"dernieres":set(self._dernieres),
            "commandes":{k:(v[0],tuple(v[1])) for k,v in self.commandes.items()},
            "tenue_tuyeres":self._tenue_tuyeres,
            "mode":self.mode,"cible_acc":self.cible_acc,"cible_rotation":self.cible_rotation,"horizon":self.horizon,
            "preparation":self.preparation,"brules":dict(self.brules),"reseau":dict(self.reseau),
            "zones":[list(z) for z in self.zones],"fuites":dict(self.fuites),"zone_case":dict(self.zone_case),
            "masse_plan":self.masse_plan,"erreur_pilotage":self.erreur_pilotage,
            "masse_ajoutee":self.plan.masse_ajoutee,
            "machines":{u:(m.service,m.motif) for u,m in self.machines.items()}}

    def _reprendre(self,d):
        for cell,etat in d["cases"]:
            cell.etat=etat
        for o,uid,etat,actif,face in d["objets"]:
            o.uid=uid;o.etat=etat;o.actif=actif;o.face=face
        for s,etat,ouverture,materiau,sorte in d["surfaces"]:
            s.etat=etat;s.ouverture=ouverture;s.materiau=materiau;s.sorte=sorte
        self.plan.masse_ajoutee=d["masse_ajoutee"]
        self.vol=Vol3D.importer(d["vol"])
        self.stocks=dict(d["stocks"]);self.gaz=dict(d["gaz"]);self.portes=dict(d["portes"]);self.feux=dict(d["feux"])
        self.vapeur=dict(d["vapeur"]);self.temperature_air=dict(d["temperature_air"]);self.condensat=d["condensat"];self.eau_latente=d["eau_latente"];self.perte_vapeur=d["perte_vapeur"]
        self.vies={n:Vie(**v) for n,v in d["vies"].items()}
        self.chaleur=d["chaleur"];self.charge=d["charge"];self.appoint=d["appoint"];self.suite=d["suite"];self.journal=list(d["journal"])
        self.alertes=list(d["alertes"]);self._dernieres=set(d["dernieres"])
        self.commandes=dict(d["commandes"]);self.mode=d["mode"]
        self._tenue_tuyeres=d["tenue_tuyeres"]
        self.cible_acc=d["cible_acc"];self.cible_rotation=d["cible_rotation"];self.horizon=d["horizon"];self.preparation=d["preparation"]
        self.brules=dict(d["brules"]);self.reseau=dict(d["reseau"])
        self.zones=[list(z) for z in d["zones"]];self.fuites=dict(d["fuites"]);self.zone_case=dict(d["zone_case"])
        self.masse_plan=d["masse_plan"];self.erreur_pilotage=d["erreur_pilotage"]
        self._structure_vue=None;self._alloc_cle=None;self._gravite_cle=None;self._alim_cle=None
        self.reconcilier()
        for u,(service,motif) in d["machines"].items():
            if u in self.machines:self.machines[u].service,self.machines[u].motif=service,motif

    def tableau(self):
        return {"temps":self.vol.propre,"zones":len(self.zones),"fuites":sum(self.fuites.values()),
            "energie":dict(self.reseau),"chaleur":self.chaleur,"stocks":dict(self.stocks),
            "equipage":{n:{**{k:x for k,x in asdict(v).items() if k not in ("reserves","carences")},"carences_connues":self.carences_connues(n),"case":self.plan.gens[n].case} for n,v in self.vies.items()},
            "machines":{k:{"nom":m.objet.nom,"case":m.case,"etat":m.objet.etat,"service":m.service,"motif":m.motif,
                "passif":m.passif,"capacites":m.fiche} for k,m in self.machines.items()},
            "alertes":list(self.alertes),"journal":list(self.journal),"mode":self.mode}

    def exporter(self):
        marche={"eteints":sorted(self.eteints),"demande":self.demande_moteurs,"chaleur":self.chaleur_locale,
                "regime":self.regime,"rendements":[[list(k),v] for k,v in self._rendements.items()]}
        if self._tenue_tuyeres and self._tenue_tuyeres[0]>self.vol.propre:
            fin,cmds=self._tenue_tuyeres
            marche["tenue_tuyeres"]={"fin":fin,"demandes":deepcopy(cmds),"erreur":self.erreur_pilotage}
        return {"version":1,"plan":self.plan.exporter(avec_echeances=True),"vol":self.vol.exporter(),"stocks":dict(self.stocks),
            "gaz":[[c,list(g)] for c,g in sorted(self.gaz.items())],
            "humidite":{"vapeur":[[c,v] for c,v in sorted(self.vapeur.items())],"temperature":[[c,v] for c,v in sorted(self.temperature_air.items())],"condensat":self.condensat,"eau_latente":self.eau_latente,"perte":self.perte_vapeur},"portes":[[c,v] for c,v in sorted(self.portes.items())],
            "feux":[[c,f] for c,f in sorted(self.feux.items())],"vies":{n:asdict(v) for n,v in self.vies.items()},
            "chaleur":self.chaleur,"charge":self.charge,"suite":self.suite,"journal":deepcopy(self.journal),"alertes":list(self.alertes),
            "commandes":deepcopy(self.commandes),"mode":self.mode,"cible_acc":self.cible_acc,
            "cible_rotation":self.cible_rotation,"horizon":self.horizon,"preparation":self.preparation,
            "mode_repas":self.mode_repas,"repas_fermes":list(self.repas_fermes),"effets_techno":dict(self.effets_techno),"mode_radiateurs":self.mode_radiateurs,"priorite_reparation":self.priorite_reparation,
            "besoins_externes":self.besoins_externes,"pas_max":self.pas_max,
            "facteur_poussee":self.facteur_poussee,"debits":dict(self.debits),"brules":dict(self.brules),
            "marche":marche}

    @classmethod
    def importer(cls,d):
        if d.get("version")!=1:raise ValueError("Version de simulation 3D inconnue")
        s=cls(Plan3D.importer(d["plan"]),Vol3D.importer(d["vol"]),d.get("stocks"),False)
        s.gaz={tuple(c):tuple(g) for c,g in d.get("gaz",[])}
        h=d.get("humidite")
        if h is None:
            # Migration unique, air initial d’une ancienne sauvegarde pressurisée.
            s.vapeur={c:HU.masse_reference(20.,VOLUME)*min(1.,s.p(c)/P_NOM) for c in s.gaz}
        else:
            s.vapeur={tuple(c):float(v) for c,v in h["vapeur"]}
            s.temperature_air={tuple(c):float(v) for c,v in h.get("temperature",[])}
            s.condensat=float(h["condensat"]);s.eau_latente=float(h["eau_latente"]);s.perte_vapeur=float(h["perte"])
            if not all(isfinite(x) and x>=0 for x in (*s.vapeur.values(),s.condensat,s.eau_latente,s.perte_vapeur)) or not all(isfinite(x) for x in s.temperature_air.values()):raise ValueError("Humidité illisible")
        s.portes={tuple(c):bool(v) for c,v in d.get("portes",[])}
        s.feux={tuple(c):float(f) for c,f in d.get("feux",[])}
        s.vies={n:Vie(**v) for n,v in d.get("vies",{}).items()}
        s.chaleur=d.get("chaleur",0.);s.charge=float(d.get("charge",0.));s.suite=max(s.suite,d.get("suite",1))
        s.journal=deepcopy(d.get("journal",[]));s.alertes=list(d.get("alertes",[]));s._dernieres=set(s.alertes)
        s.commandes={k:(v[0],tuple(v[1])) for k,v in d.get("commandes",{}).items()}
        s.mode=d.get("mode","manuel");s.cible_acc=tuple(d.get("cible_acc",ZERO));s.cible_rotation=tuple(d.get("cible_rotation",ZERO));s.horizon=float(d.get("horizon",HORIZON))
        if not isfinite(s.horizon) or s.horizon<HORIZON:raise ValueError("Horizon de pilotage invalide")
        s.preparation=d.get("preparation",True)
        s.mode_repas=d.get("mode_repas","personnel");s.repas_fermes=list(d.get("repas_fermes",[]))
        s.effets_techno=dict(d.get("effets_techno",{}))
        s.mode_radiateurs=d.get("mode_radiateurs","sortis");s.priorite_reparation=d.get("priorite_reparation","")
        s.besoins_externes=bool(d.get("besoins_externes",False));s.pas_max=float(d.get("pas_max",PAS_SIM))
        s.facteur_poussee=float(d.get("facteur_poussee",1.0) or 1.0)
        s.debits={t:tuple(x) if isinstance(x,(list,tuple)) else (x,1/x) for t,x in (d.get("debits") or {}).items()}   # anciennes sauvegardes : un seul nombre
        s.brules={k:float(v) for k,v in (d.get("brules") or {}).items()}
        s.reconcilier();s.alimenter()
        m=d.get("marche") or {}   # ce que le dernier pas a laissé au suivant : sans lui, une partie reprise ne suit plus la même route
        s.eteints=frozenset(m.get("eteints",()));s.demande_moteurs=float(m.get("demande",0.));s.chaleur_locale=float(m.get("chaleur",0.));s.regime=float(m.get("regime",1.))
        s._rendements={tuple(k):v for k,v in m.get("rendements",[])}
        tenue=m.get("tenue_tuyeres")
        if s.mode=="auto" and tenue and tenue["fin"]>s.vol.propre:
            if tenue["fin"]>s.vol.propre+s.horizon:raise ValueError("Échéance des tuyères invalide")
            cmds={k:(g,tuple(direction)) for k,(g,direction) in tenue["demandes"].items()}
            s._tenue_tuyeres=(tenue["fin"],cmds)
            s.erreur_pilotage=tenue["erreur"]
        return s

    def _restaurer(self,d):
        s=self.importer(d);self.__dict__.update(s.__dict__)
