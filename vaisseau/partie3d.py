"""Partie active de Le Vaisseau : le modèle 3D est la seule autorité physique.

Le contenu historique (noms, fiches, récit) reste utilisable comme donnée.
Aucun appel à Carriere, Jeu, quarts.avancer ou au moteur web.
"""
import json
from pathlib import Path
from hashlib import sha256
from copy import deepcopy
from math import sqrt,isfinite

from chantier import contenu as CT
from chantier.missions import MISSIONS
from chantier.spatial3d import (Plan3D,Vol3D,Objet,Cellule,Surface,Personne,AXES,
    G,ZERO,PAS,add,sub,mul,dot,cross,unit,norme,qrot)
from chantier.simulation3d import Simulation3D,M_AIR
from chantier.capacites3d import fiche

UA=149597870700.
FORMAT="le-vaisseau-3d"
VERSION=1


def masse_tuile(f,materiau):
    return (f.get("volume",0)*CT.MATERIAUX[materiau]["densite"]+f.get("composants",0)*.5)*1000


def objet(type_,face,capacites=None):
    f=CT.TUILES[type_];m=f["materiaux"][0]
    return Objet(f["nom"],face,0,"arrime",type_,masse_tuile(f,m),materiau=m,capacites=capacites or {})


def inertie(plan,masse):
    x,y,z=[max(2.,(b-a+1)*PAS) for a,b in plan.bornes()]
    return tuple(masse*d/12 for d in (y*y+z*z,x*x+z*z,x*x+y*y))


def la_parole(graine):
    """Refonte provisoire du garant : trois ponts axiaux, pas une extrusion 2D."""
    p=Plan3D();p.budget=1500
    for x in range(3):
        for y in range(6):
            for z in range(4):
                c=(x,y,z)
                p.cases[c]=Cellule(nom=("Commandement","Vie commune","Machines")[x],compartiment=str(x))
    for c,cell in p.cases.items():
        cell.surfaces=[Surface(mul(d,-1)) for d in AXES if add(c,d) not in p.cases]
        if not cell.surface((-1,0,0)):cell.surfaces.append(Surface((-1,0,0)))
    # Une cage d'échelle relie les trois ponts. Les deux côtés des trappes sont ouverts.
    for x in (0,1):
        p.cases[x,0,0].surfaces=[s for s in p.cases[x,0,0].surfaces if s.normale!=(-1,0,0)]
    p.cases[0,0,0].type="porte"
    p.cases[1,0,0].type="porte"
    montage={
        (0,1,1):"pilotage",(0,2,1):"pilotage",(0,3,1):"transmissions",(0,4,1):"archive",
        (0,1,2):"medical",(0,2,2):"sanitaires",(0,3,2):"recycleur",
        (1,1,1):"couchette",(1,2,1):"couchette",(1,3,1):"couchette",
        (1,4,1):"couchette",(1,5,1):"couchette",(1,1,2):"cuisine",
        (1,2,2):"carre",(1,3,2):"sanitaires",(1,4,2):"recycleur",
        (1,5,2):"soute",(1,5,3):"soute",(1,4,3):"soute",
        (2,1,1):"reacteur",(2,4,2):"reacteur",(2,2,1):"reservoir",
        (2,3,2):"reservoir",(2,1,2):"atelier",(2,4,1):"recycleur",
        (2,2,2):"reservoir_gaz",
    }
    for c,k in montage.items():p.cases[c].objets.append(objet(k,(-1,0,0)))
    for y in (1,4):
        for z in (0,3):
            c=(3,y,z);o=objet("moteur",(-1,0,0),{"axe":[-1,0,0]})
            p.cases[c]=Cellule("exterieur",o.materiau,o.nom,1000,objets=[o])
            c=(-1,y,z);o=objet("radiateur",(1,0,0))
            p.cases[c]=Cellule("exterieur",o.materiau,o.nom,1000,objets=[o])
    # Jets d'attitude de départ : paramètres de prototype déclarés explicitement.
    # Les axes opposés et bras de levier permettent couple et translation.
    for x in (0,2):
        for y in (-1,6):
            for z in (0,3):
                n=(0,1 if y==-1 else -1,0);c=(x,y,z)
                o=objet("tuyeres_froides",n,{"axe":list(n),"angle":75,"ejection":.65,"carburant":"gaz"})
                p.cases[c]=Cellule("exterieur",o.materiau,o.nom,1000,objets=[o])
    n=int.from_bytes(sha256(str(graine).encode()).digest()[:8],"big")
    capitaine=CT.PRENOMS[n%len(CT.PRENOMS)]+" "+CT.NOMS[n//100%len(CT.NOMS)]
    profils=deepcopy(CT.EQUIPAGE);profils[capitaine]={"grade":"sous-lieutenant","specialite":"navigation","competence":700,"technique":200}
    for i,nom in enumerate(profils):
        p.gens[nom]=Personne(nom,(1,1+i%5,1+i//5),(-1,0,0))
    p.gens[capitaine].case=(0,1,1)
    # Dix protections arrimées sur des faces distinctes, sans écraser les meubles.
    places=[(0,y,z) for y in range(1,6) for z in (0,3)]
    for c in places:
        cell=p.cases[c]
        if not cell.objets:
            cell.objets.append(Objet("Fauteuil à accélération",(-1,0,0),300,"renforce","fauteuil",120))
    poids=[];ergols={}
    for c,cell in p.cases.items():
        masse=(300 if cell.accessible else 0)+100*len(cell.surfaces)+sum(o.masse for o in cell.objets)
        poids.append((c,masse))
        for o in cell.objets:
            f=fiche(o)
            if f.get("carburant") and f.get("tonnes"):ergols[f["carburant"]]=ergols.get(f["carburant"],0)+1000*f["tonnes"]
    sec=sum(m for _,m in poids)+80*len(p.gens)+3000
    total=sum(m for _,m in poids)
    p.origine=tuple(sum(c[i]*PAS*m for c,m in poids)/total for i in range(3))
    v=Vol3D(sec,ergols,inertie(p,sec+sum(ergols.values())))
    sim=Simulation3D(p,v,{"rations":480,"eau":960,"air":M_AIR*12,"medicaments":20,"composants":30,"extincteur":4})
    sim.noter("Prise de commandement du garant La Parole. Trois ponts axiaux ; démarrage à quai.")
    return sim,capitaine,profils


class Partie3D:
    def __init__(self,sim,graine="parole",capitaine="",profils=None,lieu="Terre",relations=None,acte=0,echelon=0):
        self.sim=sim;self.graine=str(graine);self.capitaine=capitaine
        self.profils=deepcopy(profils or {});self.lieu=lieu
        self.relations=dict(relations or {"ONU":10,"Lune":0})
        self.acte=int(acte);self.echelon=int(echelon);self.service=0;self.drapeaux=[]
        self.mission=None;self.archive=None;self.fichier=None

    @classmethod
    def nouvelle(cls,graine="parole"):
        sim,cap,profils=la_parole(graine)
        return cls(sim,graine,cap,profils)

    @property
    def grade(self):
        return CT.CARRIERE[max(0,min(self.echelon,len(CT.CARRIERE)-1))]["nom"]

    def offre(self):
        # Premier récit canonique ; les autres actes restent à porter.
        m=MISSIONS[0]
        if self.acte==0 and self.lieu==m["de"]:
            return deepcopy(m)
        autres=[k for k in CT.LIEUX if k!=self.lieu and ((self.lieu,k) in CT.DISTANCES or (k,self.lieu) in CT.DISTANCES)]
        if not autres:return None
        vers=autres[self.acte%len(autres)]
        return {"id":"courrier_3d","titre":"Courrier de liaison","de":self.lieu,"vers":vers,
                "ordre":"Rejoindre le point de rendez-vous en contrôlant réellement le vol.","indemnite":600,"etapes":[]}

    def partir(self):
        if self.mission:raise ValueError("Mission déjà engagée")
        if norme(self.sim.vol.vitesse)>2:raise ValueError("Stabilisez le vaisseau avant le départ")
        m=self.offre()
        if not m:raise ValueError("Aucune liaison disponible")
        dist=CT.DISTANCES.get((m["de"],m["vers"]),CT.DISTANCES.get((m["vers"],m["de"])))
        if not dist:raise ValueError("Distance non définie")
        self.sim.vol.champ=None
        direction=qrot(self.sim.vol.attitude,self.sim.plan.axe)
        self.mission={"contenu":m,"depart":self.sim.vol.position,"cible":add(self.sim.vol.position,mul(direction,dist*UA)),
                      "phase":"route","auto":False,"etape":0}
        self.sim.noter(f"Ordre de mission : {m['titre']} vers {m['vers']}. Distance moyenne {dist:g} UA.")

    def navigation(self,actif=True):
        if not self.mission or self.mission["phase"]!="route":raise ValueError("Aucune route active")
        self.mission["auto"]=bool(actif)
        if not actif:self.sim.arreter()

    def distance(self):
        return norme(sub(self.mission["cible"],self.sim.vol.position)) if self.mission else 0.

    def _guidage(self):
        if not self.mission or not self.mission["auto"] or self.mission["phase"]!="route":return
        v=self.sim.vol;delta=sub(self.mission["cible"],v.position);d=norme(delta)
        if d<1000 and norme(v.vitesse)<2:
            self._arriver();return
        n=unit(delta) if d>1e-8 else (1,0,0)
        # Contrôle de rapprochement à freinage anticipé. La rotation est commandée
        # par les jets réels, jamais imposée gratuitement au quaternion.
        max_force=sum(p.poussee for p in v.propulseurs if p.carburant in v.ergols and v.ergols[p.carburant]>0 and dot(p.axe,self.sim.plan.axe)>.9)
        a=min(.2*G,max_force/max(1.,v.masse)*.6)
        if a<1e-8:
            self.sim.arreter();return
        # Marge d'inversion et de stabilisation de l'attitude.
        vitesse_cible=min(150000.,sqrt(max(0.,2*a*max(0.,d-300)))*.65)
        dv=sub(mul(n,vitesse_cible),v.vitesse)
        if norme(dv)<.05:
            self.sim.tenir(ZERO,ZERO);return
        inverse=(v.attitude[0],*mul(v.attitude[1:],-1))
        corps=unit(qrot(inverse,dv));avant=self.sim.plan.axe
        axe=cross(avant,corps)
        if dot(avant,corps)<-.99 and norme(axe)<.01:axe=unit(cross(avant,(0,0,1) if abs(avant[2])<.9 else (0,1,0)))
        omega=mul(axe,.035)
        accel=mul(avant,min(a,norme(dv)/10)) if dot(avant,corps)>.999 and norme(v.omega)<.01 else ZERO
        self.sim.tenir(accel,omega)

    def _arriver(self):
        self.sim.arreter();m=self.mission
        self.lieu=m["contenu"]["vers"];m["auto"]=False
        m["phase"]="decision"
        if not m["contenu"].get("etapes"):self._terminer()
        else:self.sim.noter("Arrivée : décision du capitaine attendue.")

    def _terminer(self):
        m=self.mission["contenu"];self.sim.plan.budget+=m["indemnite"];self.acte+=1
        if self.echelon==0:self.echelon=1
        self.sim.noter(f"Mission accomplie : {m['indemnite']} crédits.")
        self.mission=None

    def choisir(self,i):
        if not self.mission or self.mission["phase"]!="decision":raise ValueError("Aucune décision")
        e=self.mission["contenu"]["etapes"][self.mission["etape"]]
        if not 0<=i<len(e["choix"]):raise ValueError("Choix inexistant")
        o=e["choix"][i];eff=o["effets"]
        inconnus=set(eff)-{"rel","service","credits","drapeau"}
        if inconnus:raise ValueError("Effets non portés : "+", ".join(sorted(inconnus)))
        for k,v in eff.get("rel",{}).items():self.relations[k]=self.relations.get(k,0)+v
        self.service+=eff.get("service",0);self.sim.plan.budget+=eff.get("credits",0)
        if eff.get("drapeau"):self.drapeaux.append(eff["drapeau"])
        self.sim.noter(o["suite"]);self._terminer()

    def avancer(self,dt):
        if not isfinite(dt) or not 0<dt<=3600:raise ValueError("Pas de temps invalide")
        restant=dt
        while restant>1e-9:
            if self.mission and self.mission["phase"]=="decision":break
            h=min(5.,restant);self._guidage()
            if self.mission and self.mission["phase"]=="decision":break
            self.sim.avancer(h);restant-=h
            if self.mission and self.mission["phase"]=="route" and self.distance()<1000 and norme(self.sim.vol.vitesse)<2:
                self._arriver();break
        return self.sim.tableau()

    def exporter(self):
        return {"format":FORMAT,"version":VERSION,"simulation":self.sim.exporter(),"graine":self.graine,
                "capitaine":self.capitaine,"profils":self.profils,"lieu":self.lieu,"relations":self.relations,
                "acte":self.acte,"echelon":self.echelon,"service":self.service,"drapeaux":self.drapeaux,
                "mission":self.mission,"archive":self.archive}

    @classmethod
    def importer(cls,d):
        if d.get("format")==FORMAT:
            if d.get("version")!=VERSION:raise ValueError("Version de partie inconnue")
            p=cls(Simulation3D.importer(d["simulation"]),d["graine"],d["capitaine"],d["profils"],
                d["lieu"],d["relations"],d["acte"],d["echelon"])
            p.service=d["service"];p.drapeaux=d["drapeaux"];p.mission=d["mission"];p.archive=d.get("archive")
            return p
        if d.get("format")=="vaisseau-3d":
            sim=Simulation3D.importer(d["simulation"]) if "simulation" in d else Simulation3D(Plan3D.importer(d["plan"]),Vol3D.importer(d["vol"]))
            p=cls(sim,capitaine=next(iter(sim.plan.gens),""));p.sim.noter("Projet 3D antérieur importé.")
            return p
        if "vaisseau" not in d or "graine" not in d:raise ValueError("Sauvegarde inconnue")
        if d.get("mission"):raise ValueError("Migration 2D en vol non disponible : conserver l'archive et importer une escale.")
        plan=d["vaisseau"];q=d.get("vie",{}).get("quarts",{})
        profils=deepcopy(d.get("equipage",{}));cap=d.get("capitaine",{});nom=cap.get("nom","Capitaine");profils[nom]=cap
        gens=[{"nom":n,"case":q.get("gens",{}).get(n,{}).get("case")} for n in profils]
        p3=Plan3D.historique(plan,gens,d.get("credits",0))
        accessibles=[c for c,cell in p3.cases.items() if cell.accessible]
        if not accessibles:raise ValueError("Aucun volume habitable à importer")
        for i,n in enumerate(profils):
            if n not in p3.gens:p3.gens[n]=Personne(n,accessibles[i%len(accessibles)])
        sec=80*len(profils);ergols={}
        for t in plan["tuiles"]:
            f=CT.TUILES[t["type"]];sec+=masse_tuile(f,t["materiau"])
            if t["etat"]>=300 and f.get("tonnes") and f.get("carburant"):ergols[f["carburant"]]=ergols.get(f["carburant"],0)+f["tonnes"]*1000
            if t["couche"]=="equipement" and (f.get("poussee") or f.get("jet")):
                c=(t["x"],t["y"],0)
                for o in p3.cases[c].objets:
                    if o.type==t["type"]:o.capacites["axe"]=[-1,0,0]
        stocks={}
        for pile in q.get("objets",{}).get("piles",[]):
            k=pile["objet"];stocks[k]=stocks.get(k,0)+pile["nombre"]
        sim=Simulation3D(p3,Vol3D(max(1.,sec),ergols,inertie(p3,max(1.,sec)+sum(ergols.values()))),stocks)
        p=cls(sim,d["graine"],nom,profils,d.get("lieu","Terre"),d.get("relations"),d.get("acte",0),d.get("echelon",d.get("rang",0)))
        p.archive=deepcopy(d);p.service=d.get("service",0);p.drapeaux=d.get("drapeaux",[])
        sim.noter("Import 2D à quai : plan conservé comme tranche, états stratégiques d'origine archivés dans le fichier.")
        return p

    @classmethod
    def charger(cls,fichier):
        p=cls.importer(json.loads(Path(fichier).read_text(encoding="utf-8")));p.fichier=str(fichier);return p

    def sauver(self,fichier):
        f=Path(fichier);tmp=f.with_suffix(f.suffix+".tmp")
        tmp.write_text(json.dumps(self.exporter(),ensure_ascii=False,indent=2,allow_nan=False),encoding="utf-8")
        tmp.replace(f);self.fichier=str(f)
