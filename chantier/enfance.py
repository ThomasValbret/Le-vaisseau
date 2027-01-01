"""Comportements des personnes à charge sur le volume canonique.
Le registre familles possède leurs positions ; le Plan3D est la projection
physique utilisée pour les passages, l'air, les appuis et les masses.
Aucun enfant n'entre dans les tâches, ordres professionnels ou postes.
"""
from . import familles as F, identifiants as IDS, sante as SA, parcours_familiaux as PF
from .histoire import tirage
from .spatial3d import G,norme

# âges indicatifs et continus, pas de diagnostic pédiatrique.
MATURATION={
 "mobilite":((0,.02),(.5,.12),(1,.30),(2,.58),(5,.82),(12,.95),(18,1.)),
 "manipulation":((0,.05),(1,.28),(5,.70),(12,.95),(18,1.)),
 "equilibre":((0,.02),(1,.25),(5,.65),(12,.94),(18,1.)),
 "communication":((0,.02),(1,.15),(3,.45),(6,.75),(12,.94),(18,1.)),
 "cognition":((0,.15),(2,.30),(6,.55),(12,.82),(18,1.)),
 "memoire":((0,.20),(2,.35),(6,.62),(12,.90),(18,1.)),
}
TYPES={
 "repos":("cabine","couchette","dortoir","alcove","medical"),
 "repas":("cuisine","mess","refectoire","salle_commune"),
 "jeu":("salle_commune","serre","alcove","cabine","dortoir"),
 "etude":("bibliotheque","salle_commune","cabine","alcove","dortoir"),
 "hygiene":("sanitaires","cabine"),
 "social":("salle_commune","mess","serre","alcove","dortoir"),
 "lecture":("bibliotheque","cabine","alcove","salle_commune"),
}
INTERDITS={"sas","armurerie","reacteur","machines","atelier","moteur","magasin_munitions","pilotage","transmissions"}
def maturation(a):
    return {k:F.interpole(a,v) for k,v in MATURATION.items()} if a<18 else {}
def profil_age(a):
    if a<1:return "nourrisson"
    if a<3:return "tout-petit"
    if a<6:return "petite_enfance"
    if a<12:return "enfance"
    if a<18:return "adolescence"
    return "adulte"
def besoin_soins(a):
    return 360 if a<1 else 240 if a<5 else 180 if a<12 else 90 if a<18 else 30
def sommeil(c,n,e,minute):
    """Nourrisson : cycles courts et sommeil réparti. En grandissant, nuit + sieste."""
    a=F.age(c,e);heure=minute%1440
    if a<1:
        periode=180 if a<.25 else 240
        return heure%periode<periode*F.sommeil_heures(c,n)/24
    if a<3:return heure<360 or heure>=1200 or 750<=heure<900
    if a<6:return heure<420 or heure>=1200 or 780<=heure<840
    h=F.sommeil_heures(c,n)
    return heure<420 or heure>=1440-max(0,int(h*60)-420)
def _q(c):return (c.vie.get("quarts") or {}).get("gens",{})
def _volume(c,case):
    from . import bord3d as B3
    return B3.case_volume(c,tuple(case)) if case is not None else None
def _type(c,k):
    d=c.vaisseau.cases.get(tuple(k),{})
    return (d.get("equipement") or d.get("structure") or {}).get("type")
def _safe(sim,k):
    return k in sim.gaz and sim.respirable(k) and k not in sim.feux
def _route(c,n,de,but,*,urgence=False,porteur=False):
    sim=c.bord3d;p=SA.corps(c,n);cap=SA.capacites(c,n)
    a=_volume(c,de);b=_volume(c,but)
    if a not in sim.gaz or not _safe(sim,b):return None
    h=min(cap["prehension_gauche"],cap["prehension_droite"],cap["manipulation"])
    ch=sim.chemin(a,b,urgence,False,h if not porteur else 1000)
    if ch is None:return None
    inv=getattr(c,"cases_chantier",{})
    # La route doit réellement exister dans le volume, aucun saut ni ouverture
    # de sas par un enfant ; les portes intérieures ouvertes sont traversables.
    if any(not _safe(sim,k) or k in sim.portes and not sim.portes[k] for k in ch[1:]):return None
    if not urgence and not porteur and any(_type(c,inv[k]) in INTERDITS for k in ch[1:] if k in inv):return None
    return ch
def _buts(c,plan,e,activite):
    if activite=="repos" and e.get("couche") is not None:
        k=tuple(e["couche"])
        if k in plan.sol:return [k]
    types=TYPES.get(activite,TYPES["repos"])
    return sorted({k for t in types if t in plan.tuiles for case,_ in plan.tuiles[t] for k in plan.pres(case) if k in plan.sol})
def _choisir(c,plan,n,e,activite,urgence):
    de=e.get("case")
    if de is None:return None
    buts=_buts(c,plan,e,activite)
    if urgence:buts=sorted(plan.sol,key=lambda k:(sum(abs(x-y) for x,y in zip(k,de)),k))
    # Priorité aux objectifs proches et au trajet réellement franchissable.
    for k in sorted(buts,key=lambda k:(sum(abs(x-y) for x,y in zip(k,de)),k))[:24]:
        ch=_route(c,n,de,k,urgence=urgence)
        if ch:return k
    return None

def _parents(c,e):
    parents=[n for n in PF.parents(c,e) if n in _q(c) and F.apte(c,n)]
    if parents:return parents
    volontaires = sorted(n for n in _q(c) if n!=c.capitaine["nom"] and F.apte(c,n) and F._u(c,n,e["id"],"aidant",c.jour//30)<.25)
    return PF.relais(c, e, volontaires)
def _soins_du_jour(c,e):
    if e.get("jour_soins_reels")!=c.jour:
        e["jour_soins_reels"]=c.jour;e["soins_reels"]={};e["etude_reelle"]=0
    return e["soins_reels"]
def occuper_aidant(c,plan,nom,g,quand):
    """Une visite consomme des minutes réellement disponibles, pas un double
    budget d'apprentissage. Le soignant rejoint la personne par le moteur Q.
    """
    from . import quarts as Q, aptitudes as AP, infirmerie as INF
    from . import medecine_bord as MB
    if not F.presents(c) or nom==c.capitaine["nom"] or not F.apte(c,nom):return False
    med=c.equipage.get(nom,{}).get("specialite")=="medecine"
    candidats=[]
    for n,e in F.presents(c).items():
        if e.get("case") is None:continue
        corps=SA.corps(c,n)
        if not corps or corps["decede"]:continue
        urgent=AP.urgent(c,n)
        # Pédiatrie : surveillance par symptômes et examen, pas par génotype.
        due=corps["minute"]-e.get("minute_visite",-100000)>=7*1440
        medical=med and (urgent or due and quand=="travailler")
        if not medical and (quand!="libre" or nom not in _parents(c,e) and nom not in e.get("aidants",())):continue
        s=_soins_du_jour(c,e)
        if not medical and sum(s.values())>=besoin_soins(F.age(c,e)):continue
        if not medical and F.temps_libre(c,nom)<plan.dt/60:continue
        candidats.append((not urgent,not medical,sum(s.values()),n,e,medical))
    if not candidats:return False
    _,_,_,n,e,medical=min(candidats,key=lambda x:x[:4])
    cible=tuple(e["case"])
    if not Q._aller(plan,g,{cible}):
        g["fait"]="rejoint "+n
        if not medical:F.prendre_temps(c,nom,plan.dt/60)
        return bool(g.get("chemin"))
    if medical:
        # Une adresse réattribuée ne certifie pas les minutes d'un autre médecin.
        # Les anciennes entrées nominatives restent conservées sans être créditées.
        soignant = IDS.personne(c, nom)
        if not soignant:
            return False
        g["fait"] = "examine " + n
        visites = e.setdefault("visites_en_cours", {})
        cle = "soignant:" + soignant
        visites[cle] = visites.get(cle, 0) + plan.dt
        if visites[cle] >= 10:
            MB.premiers_secours(c,n,c.equipage[nom]["competence"])
            INF.examiner(c,nom,n)
            PF._accompagner(c, e, nom, "examen")
            e["minute_visite"] = SA.corps(c, n)["minute"]
            visites.pop(cle)
        return True
    F.prendre_temps(c,nom,plan.dt/60)
    s=_soins_du_jour(c,e);s[nom]=s.get(nom,0)+plan.dt
    a=F.age(c,e)
    g["fait"]="s'occupe de "+n
    etude = (a >= 3 and e.get("enseignement", True) and e.get("activite") == "etude"
             and SA.capacites(c, n)["conscience"] >= 600)
    if etude:
        e["etude_reelle"] += plan.dt
    PF._accompagner(c, e, nom, "etude" if etude else "accompagnement")
    # Le portage est un geste volontaire du parent pendant cette visite, non
    # un transfert à distance. Le parent rejoint une vraie couche accessible.
    if a<1.5 and not e.get("couche"):
        e["couche"]=list(cible)
    if a<1.5 and e.get("couche") and tuple(e["couche"])!=cible:
        e["porteur"]=nom;g["fait"]="porte enfant "+n
        Q._aller(plan,g,{tuple(e["couche"])},allure=Q.CHARGE)
    return True

def soins_reels(c,e):
    if e.get("jour_soins_reels")==c.jour-1:
        d=e.get("soins_reels",{})
        return list(sorted(d)),sum(d.values())/60,e.get("etude_reelle",0)/60
    return [],0.,0.

def pas(c,plan,minute,*,alerte=False):
    """Un pas d'une minute. Objectifs selon âge, état réel et alerte ; déplacement
    d'au plus une cellule par coût accumulé, sans traverser murs/feu/vide.
    Les nourrissons dépendent d'un adulte physiquement présent.
    """
    sim=getattr(c,"bord3d",None)
    if sim is None:return
    q=_q(c)
    for n,e in sorted(F.presents(c).items()):
        p=SA.corps(c,n)
        if not p or p["decede"]:continue
        e["jour_presence_quarts"]=c.jour
        a=F.age(c,e);e["stade"]=profil_age(a)
        if e.get("case") is None:continue
        ici=tuple(e["case"]);vol=_volume(c,ici)
        if vol not in sim.gaz:
            e["activite"]="isolé : compartiment inaccessible";continue
        cap=SA.capacites(c,n)
        urgence=not _safe(sim,vol) or alerte
        if e.get("porteur"):
            porteur=e["porteur"];g=q.get(porteur)
            if g and g.get("fait")=="porte enfant "+n and F.apte(c,porteur):
                but=tuple(g["case"])
                if but==ici or _route(c,n,ici,but,urgence=urgence,porteur=True):
                    e["case"]=list(but);e["activite"]="porté";continue
            e.pop("porteur",None)
        if "couche" not in e:
            e["couche"]=list(ici)
        if cap["conscience"]<600:
            e["activite"]="attend des secours";continue
        if a<1.0 or cap["mobilite"]<180:
            e["activite"]="attend un adulte" if urgence else "dort" if sommeil(c,n,e,minute) else "éveillé, dépendant"
            continue
        if sommeil(c,n,e,minute) and not urgence:
            activite="repos"
        elif urgence:activite="repos"
        elif 420<=minute%1440<480 or 720<=minute%1440<780 or 1080<=minute%1440<1140:activite="repas"
        elif 480<=minute%1440<510:activite="hygiene"
        elif a>=5 and 540<=minute%1440<690:activite="etude"
        elif a>=12 and 900<=minute%1440<1080:activite="lecture"
        elif a>=6 and 780<=minute%1440<900:activite="social"
        else:activite="jeu"
        # Petite enfance : seulement si un adulte responsable est dans le
        # compartiment (le parent vient via occuper_aidant).
        if a<3 and not any(g["case"]==e["case"] for k,g in q.items() if k in _parents(c,e)):
            e["activite"]="attend un adulte";continue
        if a<3 and activite not in ("jeu","repos"):activite="repos"
        cible=e.get("destination")
        if e.get("objectif")!=activite or e.get("urgence")!=urgence or cible is None or minute%30==0:
            e["objectif"]=activite;e["urgence"]=urgence
            e["destination"]=_choisir(c,plan,n,e,activite,urgence)
        but=e.get("destination")
        if but is None:
            e["activite"]="sans refuge" if urgence else "reste sur place";continue
        if tuple(but)==ici:
            e["activite"]="à l'abri" if urgence else "dort" if activite=="repos" else activite
            continue
        chemin=_route(c,n,ici,but,urgence=urgence)
        if not chemin or len(chemin)<2:
            e["destination"]=None;e["activite"]="passage inaccessible";continue
        suivant=chemin[1]
        # Les très jeunes et les personnes sans préhension ne se propulsent pas
        # sans appui dans l'apesanteur. Le coût vient du moteur spatial.
        h=min(cap["prehension_gauche"],cap["prehension_droite"],cap["manipulation"])
        if norme(sim._pesanteur(suivant))<.3*G and (a<3 or h<250) and not sim._prise(suivant):
            e["activite"]="attend un appui";continue
        if a<3 and not any(_volume(c,q[k]["case"])==suivant for k in _parents(c,e)):
            e["activite"]="reste près de l'adulte";continue
        cout=2+sim._cout_prise(suivant,False,h)
        e["budget_marche"]=min(30.,e.get("budget_marche",0.)+max(0.,cap["mobilite"]/1000)*12)
        if e["budget_marche"]<cout:e["activite"]="se prépare";continue
        if not sim._pas_possible(vol,suivant,urgence) or suivant not in c.cases_chantier:
            e["destination"]=None;continue
        e["budget_marche"]-=cout
        e["case"]=list(c.cases_chantier[suivant]);e["activite"]="va "+activite
