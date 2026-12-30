"""Noyau expérimental spatial 3D. Unités SI ; repère coque x proue -> poupe.

Un volume historique reste une région de 2 m. Le placement de construction
peut être plus fin : la résolution est un paramètre du plan, pas une constante
universelle. Le modèle historique reste inchangé.
Le vol est local, en espace plat : relativité restreinte pour la translation,
rotation de corps rigide newtonienne (petites vitesses périphériques).
"""
from dataclasses import dataclass, field, asdict
from collections import deque
from math import sqrt, hypot, sin, cos, sinh, cosh, acos, radians, pi, isfinite
from itertools import product

from .reseaux import Reseau

G = 9.80665
DEBOUT = 2.0   # g : au-delà, plus personne ne reste debout ; chacun rejoint un siège ou une couchette
C = 299_792_458.0
PAS = 2.0
ZERO = (0., 0., 0.)
AXES = ((1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1))
IDENTITE = (1., 0., 0., 0.)
NOMS_AXES = ("+X · vers poupe", "−X · vers proue", "+Y", "−Y", "+Z", "−Z")


# Écrites terme à terme : le vol les appelle des millions de fois par trajet.
def add(a,b): return (a[0]+b[0],a[1]+b[1],a[2]+b[2])
def sub(a,b): return (a[0]-b[0],a[1]-b[1],a[2]-b[2])
def mul(a,k): return (a[0]*k,a[1]*k,a[2]*k)
def dot(a,b): return a[0]*b[0]+a[1]*b[1]+a[2]*b[2]
def norme(a): return hypot(*a)
def cross(a,b): return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
def unit(a):
    n = norme(a)
    if not n: raise ValueError("Direction nulle")
    if abs(n-1)<1e-14: return a   # déjà normée : la refaire changerait le dernier chiffre, et la suite d'une sauvegarde
    k=1/n
    return tuple(x*k for x in a)   # sert aussi aux quaternions
def vec(a):
    if len(a)!=3 or not all(isfinite(x) for x in a): raise ValueError("Vecteur 3D invalide")
    return tuple(a)
def qmul(a,b):
    s,v=a[0],a[1:]; t,w=b[0],b[1:]
    return (s*t-dot(v,w),*add(add(mul(w,s),mul(v,t)),cross(v,w)))
def qrot(q,v):
    return qmul(qmul(q,(0.,*v)),(q[0],*mul(q[1:],-1)))[1:]
def qpas(q,w,dt):
    if not isfinite(dt) or not all(isfinite(x) for x in (*q,*w)):
        raise ValueError("Rotation non finie")
    angle=norme(w)*dt
    if not isfinite(angle):
        raise ValueError("Rotation non finie")
    if not angle: return q
    a=mul(unit(w),sin(angle/2))
    r=qmul(q,(cos(angle/2),*a))
    k=1/hypot(*r)
    return (r[0]*k,r[1]*k,r[2]*k,r[3]*k)


def dans_cone(axe,direction,limite):
    """Refuse une consigne hors débattement plutôt que tourner gratuitement."""
    a,d=unit(axe),unit(direction)
    angle=acos(max(-1.,min(1.,dot(a,d))))
    if angle>radians(limite)+1e-8: raise ValueError("Tuyère : angle hors débattement")
    return d


@dataclass
class Propulseur:
    nom: str
    position: tuple  # m, dans la coque, relativement au centre de masse
    axe: tuple       # direction de la FORCE, inverse du jet
    poussee: float   # N
    ejection: float  # m/s
    carburant: str
    angle: float = 0.
    gaz: float = 0.
    direction: tuple | None = None
    source: str = ""              # identifiant persistant de l'équipement
    consommation: float = 1.      # rapport entre la consommation déclarée et la poussée obtenue

    def __post_init__(self):
        self.position=vec(self.position)
        self.axe=unit(vec(self.axe))
        if not (isfinite(self.poussee) and self.poussee>=0 and 0<self.ejection<C and 0<=self.angle<=90):
            raise ValueError("Fiche de propulseur invalide")
        self.regler(self.gaz,self.direction or self.axe)

    def regler(self,gaz,direction=None):
        if not 0<=gaz<=1: raise ValueError("Poussée hors plage")
        d=dans_cone(self.axe,direction or self.axe,self.angle)
        self.gaz,self.direction=float(gaz),d

    def debit(self):
        # Débit de masse au repos de l'éjectat, dans le référentiel propre.
        gamma=1/sqrt(1-(self.ejection/C)**2)
        return self.poussee*self.gaz*self.consommation/(gamma*self.ejection)

    def force(self,vol=None):
        return mul(self.direction,self.poussee*self.gaz)


@dataclass
class Effort:
    """Force appliquée en un point de la coque, dans le repère du bord.

    Une voile, un câble ou un système encore absent se déclare ainsi.
    Le vol additionne ces efforts avec ceux des propulseurs ; il ne connaît pas leur origine.
    `force` peut ignorer le vol, ou le lire si la force dépend de l'attitude ou de la vitesse.
    """
    nom: str
    position: tuple
    poussee: tuple  # N
    source: str = ""
    gaz: float = 1.
    carburant: str = ""

    def __post_init__(self):
        self.position=vec(self.position)
        self.poussee=vec(self.poussee)
        if not all(isfinite(x) for x in self.poussee):
            raise ValueError("Effort invalide")
        if not 0<=self.gaz<=1: raise ValueError("Effort hors plage")

    def force(self,vol=None):
        return mul(self.poussee,self.gaz)


@dataclass
class ChampCentral:
    """Champ de gravitation newtonien d'un corps sphérique, en champ faible."""
    mu: float
    rayon: float
    centre: tuple = ZERO
    def __post_init__(self):
        self.centre=vec(self.centre)
        if not (isfinite(self.mu) and isfinite(self.rayon) and self.mu>0 and self.rayon>0):
            raise ValueError("Corps central invalide")
    def acceleration(self,p):
        d=sub(p,self.centre);r=norme(d)
        if r<=self.rayon: raise ValueError("Collision avec le corps central")
        if self.mu/(r*C*C)>1e-5: raise ValueError("Champ fort : modèle newtonien inapplicable")
        return mul(d,-self.mu/r**3)


@dataclass
class Vol3D:
    masse_seche: float
    ergols: dict = field(default_factory=dict)
    inertie: tuple = (1e8,1e8,1e8)  # moments principaux kg m² (approximation)
    propulseurs: list = field(default_factory=list)
    efforts: list = field(default_factory=list)  # forces hors propulseurs, superposées
    position: tuple = ZERO
    u: tuple = ZERO                 # vitesse propre spatiale gamma*v
    attitude: tuple = IDENTITE
    omega: tuple = ZERO              # rad/s, repère coque
    alpha: tuple = ZERO
    acceleration: tuple = ZERO       # accélération propre, repère coque
    temps: float = 0.
    propre: float = 0.
    centre_masse: tuple = ZERO
    champ: ChampCentral | None = None
    volants: tuple = ZERO            # couple des gyroscopes, N·m, repère coque : ils tournent le vaisseau sans rien jeter

    def __post_init__(self):
        if not isfinite(self.masse_seche) or self.masse_seche<=0: raise ValueError("Masse sèche invalide")
        if not all(isfinite(v) and v>=0 for v in self.ergols.values()): raise ValueError("Ergols invalides")
        self.centre_masse=vec(self.centre_masse)
        self.inertie=vec(self.inertie)
        if min(self.inertie)<=0: raise ValueError("Inertie invalide")

    @property
    def masse(self): return self.masse_seche+sum(self.ergols.values())
    @property
    def gamma(self): return hypot(1.,norme(self.u)/C)
    @property
    def vitesse(self): return mul(self.u,1/self.gamma)

    @property
    def loin(self):
        """Loin de tout astre : l'attraction ne change ni en une minute, ni d'un bout à l'autre de la coque (moins de 1e-8 m/s²)."""
        return self.champ is None or norme(sub(self.position,self.champ.centre))**3>1e10*self.champ.mu

    def _poussee(self,source):
        """Force d'une source. Un réservoir vide coupe la source qui le nomme ; les autres restent."""
        carburant=getattr(source,"carburant",None)
        if carburant and self.ergols.get(carburant,0)<=0:return ZERO
        force=source.force
        try:return force(self)
        except TypeError:return force()

    def resultante(self):
        """F = somme F_i, M = somme (r_i − centre) × F_i. Toute source déclarée s'ajoute."""
        f,m=ZERO,self.volants
        for source in (*self.propulseurs,*self.efforts):
            fp=self._poussee(source)
            f=add(f,fp); m=add(m,cross(sub(source.position,self.centre_masse),fp))
        return f,m

    def _vitesse(self,v):
        b=norme(v)/C
        if b>=1: raise ValueError("Vitesse supraluminique interdite")
        self.u=mul(v,1/sqrt(1-b*b))

    def orbite_circulaire(self,champ,rayon,normal=(0,0,1)):
        """Conditions initiales d'une orbite circulaire, sans changer l'attitude."""
        n=unit(normal)
        if not isfinite(rayon) or rayon<=champ.rayon: raise ValueError("Orbite à l'intérieur du corps")
        vitesse=sqrt(champ.mu/rayon)
        if vitesse>=.01*C: raise ValueError("Orbite trop rapide pour le champ newtonien")
        ref=(1,0,0) if abs(n[0])<.9 else (0,1,0)
        radial=unit(sub(ref,mul(n,dot(ref,n))))
        position=add(champ.centre,mul(radial,rayon))
        champ.acceleration(position)
        self.position=position; self._vitesse(mul(cross(n,radial),vitesse))
        self.champ=champ

    def _pas(self,dt):
        if self.champ:
            if norme(self.vitesse)>=.01*C: raise ValueError("Gravitation extérieure : domaine newtonien dépassé")
            self._vitesse(add(self.vitesse,mul(self.champ.acceleration(self.position),dt*self.gamma/2)))

        # Commande à poussée constante pendant un petit pas de temps propre.
        debits={}
        for p in self.propulseurs:
            debits[p.carburant]=debits.get(p.carburant,0.)+p.debit()
        fractions={k:min(1.,self.ergols.get(k,0)/(d*dt)) if d else 0. for k,d in debits.items()}
        f,m=ZERO,self.volants
        for p in self.propulseurs:
            fp=mul(p.force(),fractions[p.carburant])
            f=add(f,fp); m=add(m,cross(sub(p.position,self.centre_masse),fp))
        for effort in self.efforts:
            fp=self._poussee(effort)
            f=add(f,fp); m=add(m,cross(sub(effort.position,self.centre_masse),fp))
        masse_avant=self.masse
        for k,d in debits.items():
            self.ergols[k]=max(0.,self.ergols.get(k,0.)-d*dt*fractions[k])
        for effort in self.efforts:
            carburant=getattr(effort,"carburant",None)
            debit=effort.debit() if carburant and hasattr(effort,"debit") else 0.
            if carburant and debit:
                self.ergols[carburant]=max(0.,self.ergols.get(carburant,0.)-debit*dt)
        masse=(masse_avant+self.masse)/2
        a=mul(f,1/masse)
        # Euler dans les axes principaux de la coque : I*dω/dt = M − ω×Iω.
        iw=tuple(i*w for i,w in zip(self.inertie,self.omega))
        self.alpha=tuple(x/i for x,i in zip(sub(m,cross(self.omega,iw)),self.inertie))
        milieu=add(self.omega,mul(self.alpha,dt/2))
        q=qpas(self.attitude,milieu,dt/2)
        self.omega=add(self.omega,mul(self.alpha,dt))
        self.attitude=qpas(self.attitude,milieu,dt)
        self.acceleration=a
        # Boost de Lorentz du pas dans le référentiel comobile instantané.
        # La direction est donnée par l'attitude dans les axes inertiels.
        ai=qrot(q,a); an=norme(ai)
        gamma=self.gamma; v=self.vitesse
        if an:
            h=an*dt/C; n=unit(ai)
            du=mul(n,C*sinh(h))
            # cosh(h)-1 = 2*sinh(h/2)^2 évite l'annulation aux faibles g.
            dx=mul(n,2*C*C/an*sinh(h/2)**2)
            dtemps=C/an*sinh(h)
            u0=C*cosh(h)
        else:
            du=dx=ZERO; dtemps=dt; u0=C
        def boost(x,ct):
            # x + ((γ−1)/v²)(v·x)v + γ(ct/c)v.
            # Forme stable (γ−1)/v² = γ²/((γ+1)c²).
            return add(x,mul(v,gamma*gamma/(gamma+1)/C**2*dot(v,x)+gamma*ct/C))
        self.position=add(self.position,boost(dx,C*dtemps))
        self.u=boost(du,u0)
        self.temps+=gamma*(dtemps+dot(v,dx)/C**2)
        self.propre+=dt
        if self.champ:
            if norme(self.vitesse)>=.01*C: raise ValueError("Gravitation extérieure : domaine newtonien dépassé")
            self._vitesse(add(self.vitesse,mul(self.champ.acceleration(self.position),dt*self.gamma/2)))

    def avancer(self,dt):
        """dt en secondes propres ; sous-pas pour rotation et consommation."""
        if not isfinite(dt) or not 0<dt<=3600: raise ValueError("Pas propre : 0 à 3600 s")
        # Au repos, sans couple ni champ, les sous-pas de 2 s ne changent rien :
        # on avance les horloges et la dérive d'un seul coup.
        if not self.champ and norme(self.omega)<=1e-12 and all(p.gaz==0 for p in self.propulseurs) and all(norme(self._poussee(e))<=1e-12 for e in self.efforts):
            f,m=self.resultante()
            if norme(f)<=1e-12 and norme(m)<=1e-12:
                self.acceleration=ZERO; self.alpha=ZERO
                gamma=self.gamma; v=self.vitesse
                def boost(x,ct):
                    return add(x,mul(v,gamma*gamma/(gamma+1)/C**2*dot(v,x)+gamma*ct/C))
                self.position=add(self.position,boost(ZERO,C*dt))
                self.u=boost(ZERO,C)
                self.temps+=gamma*dt
                self.propre+=dt
                return
        restant=dt
        while restant>1e-9:
            f,m=self.resultante()
            a=norme(f)/self.masse
            alpha=norme(tuple(x/i for x,i in zip(m,self.inertie)))
            # Deux secondes par sous-pas en manœuvre, jusqu'à une minute quand le cap est tenu :
            # la coque ne tourne alors pas de plus de deux millièmes de radian par sous-pas.
            omega=max(norme(self.omega),1e-9);alpha=max(alpha,1e-9)
            # Loin d'un astre, son attraction ne change pas en une minute ; en orbite basse, si.
            tenu=60. if self.loin else 2.
            h=min(restant,max(2.,min(tenu,.002/omega,sqrt(.004/alpha))),.05/omega,sqrt(.05/alpha),.005*C/max(a,1e-9))
            if self.champ:
                r=norme(sub(self.position,self.champ.centre))
                h=min(h,.01*sqrt(r**3/self.champ.mu)/self.gamma)
            self._pas(h); restant-=h

    def exporter(self):
        efforts=self.efforts
        self.efforts=[e if isinstance(e,Effort) else Effort(getattr(e,"nom","effort"),e.position,self._poussee(e),getattr(e,"source","")) for e in efforts]
        try:return asdict(self)
        finally:self.efforts=efforts

    @classmethod
    def importer(cls,d):
        d=dict(d); d["propulseurs"]=[Propulseur(**p) for p in d.get("propulseurs",[])]
        d["efforts"]=[Effort(**e) for e in d.get("efforts",[])]
        if d.get("champ"): d["champ"]=ChampCentral(**d["champ"])
        for k in ("position","u","attitude","omega","alpha","acceleration","inertie","centre_masse","volants"):
            if k in d: d[k]=tuple(d[k])
        return cls(**d)


@dataclass
class Tambour:
    axe: tuple=(1,0,0)
    centre: tuple=ZERO
    tr_min: float=0.
    rayon_min: float=0.
    rayon_max: float=10.
    demi_longueur: float=6.
    def __post_init__(self):
        self.axe=unit(vec(self.axe)); self.centre=vec(self.centre)
        if not (0<=self.tr_min<=30 and 0<=self.rayon_min<self.rayon_max and self.demi_longueur>0):
            raise ValueError("Tambour invalide")
        if self.tr_min*2*pi/60*self.rayon_max>=.001*C: raise ValueError("Rotation hors domaine")
    @property
    def omega(self): return mul(self.axe,self.tr_min*2*pi/60)
    def contient(self,p):
        d=sub(p,self.centre); z=dot(d,self.axe)
        r=norme(sub(d,mul(self.axe,z)))
        return abs(z)<=self.demi_longueur and self.rayon_min<=r<=self.rayon_max
    def gravite(self,p):
        d=sub(p,self.centre)
        return mul(cross(self.omega,cross(self.omega,d)),-1) if self.contient(p) else ZERO


def pesanteur(vol,p,tambour=None,v_rel=ZERO):
    """Champ apparent : −a−ω×(ω×r)−α×r−2ω×v_rel ; tambour local séparé.
    v_rel est dans le référentiel local. Tambour stationnaire en rotation :
    contribution centrifuge + Coriolis et terme croisé avec la coque.
    Approximation de corps rigide à vitesses de rotation non relativistes.
    """
    w=vol.omega; a=vol.alpha; r=sub(p,vol.centre_masse)
    g=mul(add(add(vol.acceleration,cross(w,cross(w,r))),add(cross(a,r),mul(cross(w,v_rel),2))),-1)
    if not vol.loin:   # près d'un astre, il attire plus fort la face qui le regarde
        local=add(vol.position,qrot(vol.attitude,r))
        differentiel=sub(vol.champ.acceleration(local),vol.champ.acceleration(vol.position))
        g=add(g,qrot((vol.attitude[0],*mul(vol.attitude[1:],-1)),differentiel))
    if tambour and tambour.contient(p):
        d=sub(p,tambour.centre); wd=tambour.omega
        g=add(g,sub(tambour.gravite(p),mul(cross(wd,v_rel),2)))
        g=sub(g,mul(cross(w,cross(wd,d)),2))
    return g


# Les seuils suivants sont des paramètres de jeu, pas des limites médicales.
VARIANTES={
    "pont": {"nom":"Standard (pont)", "prix":1., "fixe":False, "charge":1.2},
    "arrime": {"nom":"Arrimé (6 faces)", "prix":1.35, "fixe":True, "charge":3.},
    "renforce": {"nom":"Renforcé (6 faces)", "prix":1.9, "fixe":True, "charge":6.},
    "haute_g": {"nom":"Haute accélération (6 faces)", "prix":2.8, "fixe":True, "charge":12.},
}
# Configurations de la PR #35. Les quatre identifiants du prototype restent
# lisibles dans les sauvegardes déjà créées.
from objets.configurations import CONFIGURATIONS as CONFIGS
VARIANTES.update({k:{"nom":v.nom,"prix":v.prix,"charge":v.charge,"fixe":v.oriente,
                       "masse":v.masse,"regimes":v.regimes,"techno":v.techno}
                  for k,v in CONFIGS.items()})
PROTECTIONS={"fauteuil":(300,3.),"caisson":(950,8.)}


FLOTTE=.002   # g en dessous duquel on considère que rien ne pèse


def montage_compatible(o,g,tambour=False):
    v=VARIANTES[o.variante];charge=norme(g)/G
    if charge>v["charge"]:return False
    support=dot(g,mul(o.face,-1))
    lateral=norme(sub(g,mul(o.face,-support)))
    if "regimes" not in v:
        return v["fixe"] or (support>=.05*G and lateral<=.2*G)
    regime="forte" if charge>1.5 else "tambour" if tambour and charge>=.1 else "apesanteur" if charge<FLOTTE else "faible" if charge<.1 else "poussee"
    # Un arrachement sous le seuil d'apesanteur ne compte pas : une poussée de côté laisse toujours un reste d'arrondi, d'un signe ou de l'autre.
    return regime in v["regimes"] and (v["fixe"] or regime=="apesanteur" or (support>-FLOTTE*G and lateral<=.2*G))


SORTES_PAROI=("coque","cloison","pont")


@dataclass
class Surface:
    normale: tuple
    materiau: str="acier"
    ouverture: bool=False
    etat: int=1000
    sorte: str="coque"
    paroi: str=""
    def __post_init__(self):
        self.normale=tuple(self.normale)
        if self.normale not in AXES: raise ValueError("Face invalide")
        if self.sorte not in SORTES_PAROI: raise ValueError("Sorte de paroi inconnue")
    @property
    def magnetique(self): return self.materiau=="acier" and not self.ouverture and self.etat>=300
    @property
    def ferme(self): return not self.ouverture and self.etat>=300


@dataclass
class Objet:
    nom: str
    face: tuple
    prix_base: float
    variante: str="pont"
    type: str="objet"
    masse: float=10.
    etat: int=1000
    actif: bool=True
    uid: str=""
    materiau: str="acier"
    capacites: dict=field(default_factory=dict)
    modifs: list=field(default_factory=list)   # l'histoire de l'exemplaire, voir pieces.py
    echeances_armes: dict=field(default_factory=dict)
    def __post_init__(self):
        self.face=tuple(self.face)
        if self.face not in AXES or self.variante not in VARIANTES or self.prix_base<0 or self.masse<0 or not 0<=self.etat<=1000: raise ValueError("Objet invalide")
    @property
    def prix(self): return round(self.prix_base*VARIANTES[self.variante]["prix"],2)
    @property
    def retenue(self): return self.capacites.get("retenue_g",PROTECTIONS.get(self.type,(0,0))[1])


@dataclass
class Cellule:
    type: str="pont"
    materiau: str="acier"
    nom: str="Volume habitable"
    etat: int=1000
    compartiment: str=""
    surfaces: list = field(default_factory=list)
    objets: list = field(default_factory=list)
    blindage_kg: float=0.   # plaques ajoutées à cette paroi

    @property
    def accessible(self): return self.type in ("pont","porte","sas") and self.etat>=300
    def surface(self,n): return next((s for s in self.surfaces if s.normale==tuple(n)),None)


@dataclass
class Personne:
    nom: str
    case: tuple
    face: tuple=(0,0,1)
    bottes: bool=True
    protection: str=""
    def __post_init__(self):
        self.case=tuple(self.case); self.face=tuple(self.face)
        if self.face not in AXES: raise ValueError("Orientation invalide")


class Plan3D:
    def __init__(self):
        self.cases={}
        self.gens={}
        self.tambour=None
        self.origine=ZERO
        self.budget=0.
        self.masse_ajoutee=0.
        self.axe=(-1,0,0)
        self.sol=(0,0,1)
        self.sols={}
        self.parois={}
        self.modele="garant_3d"
        self.region_m=PAS
        self.pas=PAS
        self.migration_grille=None
        self.regions_inconnues=set()
        self.reseaux=None

    @classmethod
    def historique(cls,plan,gens=(),budget=0):
        """Import non destructif : le dessin 2D est une coupe z=0, pas un vrai pont axial."""
        p=cls(); p.budget=budget
        p.axe=unit(tuple(plan.get("axe",(-1,0,0))))
        faces={"sol":(0,0,1),"plafond":(0,0,-1),"nord":(0,1,0),"sud":(0,-1,0),"est":(-1,0,0),"ouest":(1,0,0)}
        jets={tuple(t["case"])+(0,)*(3-len(t["case"])):t for t in plan.get("tuyeres",[])}
        tuiles=plan.get("tuiles",[]); noms={x["cle"]:x["nom"] for x in plan.get("compartiments",[])}
        for t in tuiles:
            if t["couche"]!="structure": continue
            c=(t["x"],t["y"],t.get("z",0))
            p.cases[c]=Cellule("pont" if t["type"]=="echelle" else t["type"],t["materiau"],t["nom"],t["etat"],noms.get(t.get("compartiment"),""),
                                [Surface((0,0,1),t["materiau"],sorte="pont")] if t["type"]=="pont" else [])
        for t in tuiles:
            if t["couche"]!="equipement": continue
            c=(t["x"],t["y"],t.get("z",0))
            cell=p.cases.setdefault(c,Cellule("exterieur",t["materiau"],t["nom"],t["etat"]))
            face=faces.get(t.get("face","sol"),(0,0,1));config=t.get("config","arrime")
            caps={}
            if c in jets:
                j=jets[c];caps={"axe":list(mul(j["sens"],-1)),"angle":j["angle_max"]}
            elif t["type"].startswith("moteur"):
                caps={"axe":list(p.axe)}
            if cell.accessible and not cell.surface(face):
                cell.surfaces.append(Surface(face,t["materiau"],sorte="cloison"))
            cell.objets.append(Objet(t["nom"],face,0,config,t["type"],0,t["etat"],materiau=t["materiau"],capacites=caps))
        # La coupe historique n\'avait aucune épaisseur : fermeture explicite
        # des faces vers le vide, sans refermer les passages dans le plan.
        for c,cell in p.cases.items():
            if not cell.accessible: continue
            for d in AXES:
                n=mul(d,-1)
                if (add(c,d) not in p.cases or p.cases[add(c,d)].type=="exterieur") and not cell.surface(n):
                    cell.surfaces.append(Surface(n,cell.materiau,sorte="coque"))
        if p.cases:
            p.origine=tuple((min(c[i] for c in p.cases)+max(c[i] for c in p.cases))*PAS/2 for i in range(3))
        for g in gens:
            if g.get("case") is None: continue
            c=tuple(g["case"])+(0,)*(3-len(g["case"]))
            if c in p.cases and p.cases[c].accessible: p.gens[g["nom"]]=Personne(g["nom"],c)
        # Les échelles du catalogue ouvrent réellement les deux tranches.
        for t in tuiles:
            if t["type"]!="echelle":continue
            c=(t["x"],t["y"],t.get("z",0));q=add(c,(0,0,1))
            for a,n in ((c,(0,0,-1)),(q,(0,0,1))):
                if a in p.cases:p.cases[a].surfaces=[s for s in p.cases[a].surfaces if s.normale!=n]
        # La sorte suit le voisinage et le sol du plan, pas l'axe Z.
        sol=tuple(p.sol)
        for c,cell in p.cases.items():
            if not cell.accessible: continue
            for s in cell.surfaces:
                voisin=p.cases.get(add(c,mul(s.normale,-1)))
                if voisin is None or voisin.type=="exterieur":
                    s.sorte="coque"
                elif s.normale==sol or s.normale==mul(sol,-1):
                    s.sorte="pont"
                else:
                    s.sorte="cloison"
        # Le rayon et les bras d'un ancien tambour ne sont pas assimilés
        # à un rayon réel si la géométrie importée ne le permet pas.
        return p

    def position(self,c):
        region=float(getattr(self,"region_m",PAS) or PAS)
        return sub(mul(c,region),self.origine)
    def _oublier_geometrie(self):
        self._bornes=None
        self._jets={}
        self._cases_n=len(self.cases)
        self._masse_structure=None
        self._masses_volume=None
        self._masses_volume_cle=None
    def bornes(self):
        n=len(self.cases)
        if getattr(self,"_bornes",None) is None or getattr(self,"_cases_n",-1)!=n:
            self._bornes=tuple((min((c[i] for c in self.cases),default=0),max((c[i] for c in self.cases),default=0)) for i in range(3))
            self._jets={}
            self._cases_n=n
        return self._bornes

    def ajouter_niveau(self,axe,source,sens=1):
        """Duplique les volumes et cloisons d'une tranche, jamais ses objets."""
        if axe not in (0,1,2) or sens not in (-1,1): raise ValueError("Axe invalide")
        niveau=source+sens
        if any(c[axe]==niveau for c in self.cases): raise ValueError("Niveau déjà occupé")
        lot={}
        for c,cell in self.cases.items():
            if c[axe]!=source or cell.type=="exterieur": continue
            q=list(c); q[axe]=niveau
            n=tuple(sens if i==axe else 0 for i in range(3))
            sol=tuple(getattr(self,"sol",(0,0,1)))
            sorte="pont" if n==sol or n==tuple(-x for x in sol) else "cloison"
            lot[tuple(q)]=Cellule(cell.type,cell.materiau,cell.nom,1000,cell.compartiment,
                                   [Surface(n,cell.materiau,sorte=sorte)] if cell.type=="pont" else [])
        if not lot: raise ValueError("Tranche vide")
        self.cases.update(lot)
        self._oublier_geometrie()
        return niveau

    def ajouter_surface(self,c,n,materiau="acier",ouverture=False,sorte=None):
        cell=self.cases[c]
        if not cell.accessible: raise ValueError("Volume non habitable")
        n=tuple(n)
        if any(o.face==n for o in cell.objets): raise ValueError("Face déjà équipée")
        if sorte is None:
            q=add(c,mul(n,-1)); voisin=self.cases.get(q)
            sol=tuple(getattr(self,"sols",{}).get(c, getattr(self,"sol",(0,0,1))))
            sorte="coque" if voisin is None or voisin.type=="exterieur" else ("pont" if n==sol or n==tuple(-x for x in sol) else "cloison")
        cell.surfaces=[s for s in cell.surfaces if s.normale!=n]+[Surface(n,materiau,ouverture,sorte=sorte)]
        self._masse_structure=None
        self._masses_volume=None
        self._masses_volume_cle=None

    def poser(self,c,o):
        cell=self.cases[c]
        s=cell.surface(o.face)
        if not cell.accessible or not s or not s.ferme: raise ValueError("Surface de montage absente")
        if any(x.face==o.face for x in cell.objets): raise ValueError("Face occupée")
        if o.prix>self.budget: raise ValueError("Crédits insuffisants dans le devis d'essai")
        self.budget-=o.prix; self.masse_ajoutee+=o.masse; cell.objets.append(o)
        self._masse_structure=None
        self._masses_volume=None
        self._masses_volume_cle=None

    def libre(self,a,b):
        if a not in self.cases or b not in self.cases: return False
        ca,cb=self.cases[a],self.cases[b]
        if not ca.accessible or not cb.accessible: return False
        d=sub(b,a)
        if d not in AXES: return False
        sa=ca.surface(mul(d,-1)); sb=cb.surface(d)
        return not any(s and s.ferme for s in (sa,sb))

    def chemin(self,a,b):
        if a not in self.cases or b not in self.cases or not self.cases[a].accessible or not self.cases[b].accessible:
            raise ValueError("Départ ou arrivée inaccessible")
        file=deque([a]); prev={a:None}
        while file:
            c=file.popleft()
            if c==b:
                r=[]
                while c is not None: r.append(c); c=prev[c]
                return r[::-1]
            for d in AXES:
                q=add(c,d)
                if q not in prev and self.libre(c,q): prev[q]=c; file.append(q)
        raise ValueError("Pas de passage entre les volumes : prévoir des ouvertures")

    def appui_naturel(self,case,face,grav):
        s=self.cases[case].surface(face)
        support=dot(grav,mul(face,-1))
        return bool(s and s.ferme and support>=.05*G
                    and norme(sub(grav,mul(face,-support)))<=.3*G)

    def appui(self,g,vol):
        if g.protection:return g.protection
        a=pesanteur(vol,self.position(g.case),self.tambour)
        s=self.cases[g.case].surface(g.face)
        if self.appui_naturel(g.case,g.face,a): return "sol naturel"
        if g.bottes and s and s.magnetique and norme(a)<=.3*G:return "bottes magnétiques"
        return "flotte" if norme(a)<=.3*G else "appui insuffisant"

    def déplacer(self,nom,c,vol=None):
        g=self.gens[nom]; chemin=self.chemin(g.case,c)
        if g.protection: raise ValueError("Détacher la personne avant déplacement")
        orientation=g.face
        if vol is not None:
            for q in chemin:
                a=pesanteur(vol,self.position(q),self.tambour)
                if norme(a)>1.2*G: raise ValueError("Déplacement interdit pendant la forte accélération")
                if norme(a)>.3*G:
                    surfaces=[s.normale for s in self.cases[q].surfaces if self.appui_naturel(q,s.normale,a)]
                    if not surfaces:raise ValueError(f"Aucun sol compatible sur le passage {q}")
                    if orientation not in surfaces:orientation=surfaces[0]
        g.case=c;g.face=orientation;return chemin

    def orienter(self,nom,n,vol):
        g=self.gens[nom]; n=tuple(n); s=self.cases[g.case].surface(n)
        if not s or not s.ferme: raise ValueError("Pas de surface à cet endroit")
        grav=pesanteur(vol,self.position(g.case),self.tambour)
        # Les bottes ne créent pas de g ; elles offrent une prise limitée.
        support=dot(grav,mul(n,-1))
        if not (support>=.05*G and norme(sub(grav,mul(n,-support)))<=.3*G) and not (g.bottes and s.magnetique and norme(grav)<=.3*G):
            raise ValueError("Appui impossible : sol mal orienté ou charge trop forte")
        g.face=n

    def attacher(self,nom,type_):
        g=self.gens[nom]
        if not type_: g.protection=""; return
        if type_ not in PROTECTIONS: raise ValueError("Protection inconnue")
        occupees={x.face for x in self.gens.values() if x is not g and x.case==g.case and x.protection}
        o=next((o for o in self.cases[g.case].objets if o.type==type_ and o.etat>=300 and o.face not in occupees),None)
        if not o: raise ValueError("Aucun emplacement libre de ce type")
        g.protection=type_;g.face=o.face

    def risques(self,vol):
        r=[]
        for g in self.gens.values():
            a=pesanteur(vol,self.position(g.case),self.tambour)
            charge=norme(a)/G
            if charge<=.3: continue
            o=next((o for o in self.cases[g.case].objets if o.type==g.protection and o.face==g.face and o.etat>=300),None)
            if charge<=1.2 and not o and self.appui_naturel(g.case,g.face,a):continue
            if not o or min(o.retenue,VARIANTES[o.variante]["charge"])<charge:
                detail="protection insuffisante" if charge>1.2 else "sol mal orienté ou absent"
                r.append(f"{g.nom} : {charge:.2f} g, {detail}")
            elif dot(a,mul(g.face,-1))<.8*norme(a):
                r.append(f"{g.nom} : protection mal orientée par rapport à la charge")
        return r

    def jet_libre(self,position,direction):
        """Le jet est opposé à la force ; pas de mise à feu à travers la coque."""
        cle=(tuple(position),tuple(direction),tuple(self.origine),len(self.cases))
        cache=getattr(self,"_jets",None)
        if cache is None or getattr(self,"_cases_n",-1)!=len(self.cases) or len(cache)>20000:   # les directions changent sans cesse en route
            self._jets={}
            cache=self._jets
            self._cases_n=len(self.cases)
        if cle in cache: return cache[cle]
        region=float(getattr(self,"region_m",PAS) or PAS)
        c=mul(add(position,self.origine),1/region)
        jet=mul(unit(direction),-1)
        source=tuple(round(x) for x in c)
        limites=self.bornes()
        distance=2+sum(b-a+1 for a,b in limites)
        libre=True
        for i in range(1,int(distance*8)):
            q=tuple(int(x+.5) if x>=-.5 else -int(-x+.5) for x in add(c,mul(jet,i/8)))
            if any((x>b and j>=0) or (x<a and j<=0) for x,j,(a,b) in zip(q,jet,limites)):
                break   # sorti de la coque, le jet n'y revient pas
            if q!=source and q in self.cases:
                libre=False
                break
        cache[cle]=libre
        return libre

    def objets_incompatibles(self,vol):
        r=[]
        for c,cell in self.cases.items():
            g=pesanteur(vol,self.position(c),self.tambour)
            for o in cell.objets:
                v=VARIANTES[o.variante]
                support=dot(g,mul(o.face,-1))
                if norme(g)/G>v["charge"] or (not v["fixe"] and (support<.05*G or norme(sub(g,mul(o.face,-support)))>.2*G)):
                    r.append((c,o.nom))
        return r

    def exporter(self, *, avec_echeances=False):
        reseaux=getattr(self,"reseaux",None)
        cases = [{"case": c, **asdict(t)} for c,t in sorted(self.cases.items())]
        for case in cases:
            for objet in case["objets"]:
                if not avec_echeances or not objet["echeances_armes"]:
                    objet.pop("echeances_armes")
        return {"version":1,"origine":self.origine,"budget":self.budget,"masse_ajoutee":self.masse_ajoutee,"axe":self.axe,"sol":getattr(self,"sol",(0,0,1)),"sols":{str(k):list(v) for k,v in getattr(self,"sols",{}).items()},"parois":dict(getattr(self,"parois",{})),"modele":self.modele,
                "pas":float(getattr(self,"pas",PAS) or PAS),"region_m":float(getattr(self,"region_m",PAS) or PAS),
                "migration_grille":getattr(self,"migration_grille",None),
                "reseaux":reseaux.exporter() if reseaux is not None else None,
                "cases":cases,
                "gens":[asdict(g) for g in self.gens.values()],
                "tambour":asdict(self.tambour) if self.tambour else None}

    @classmethod
    def importer(cls,d):
        if d.get("version")!=1: raise ValueError("Version 3D inconnue")
        p=cls(); p.origine=vec(d["origine"]); p.budget=float(d["budget"]); p.masse_ajoutee=float(d.get("masse_ajoutee",0))
        p.axe=unit(tuple(d.get("axe",(-1,0,0))));p.modele=d.get("modele","garant_3d")
        p.sol=tuple(d.get("sol",(0,0,1)))
        p.region_m=float(d.get("region_m",PAS) or PAS)
        p.pas=float(d.get("pas",p.region_m) or p.region_m)
        p.migration_grille=d.get("migration_grille")
        if d.get("reseaux"):
            p.reseaux=Reseau.importer(d["reseaux"])
        p.sols={}
        p.parois=dict(d.get("parois") or {})
        for cle, normale in (d.get("sols") or {}).items():
            if isinstance(cle,str):
                cle=tuple(int(x) for x in cle.strip("()").split(","))
            p.sols[tuple(cle)]=tuple(normale)
        for item in d["cases"]:
            item=dict(item); c=tuple(item.pop("case"))
            item["surfaces"]=[Surface(**{**s,"sorte":s.get("sorte","coque")}) for s in item["surfaces"]]
            item["objets"]=[Objet(**o) for o in item["objets"]]
            p.cases[c]=Cellule(**item)
        p.gens={g["nom"]:Personne(**g) for g in d["gens"]}
        p.tambour=Tambour(**d["tambour"]) if d.get("tambour") else None
        return p
