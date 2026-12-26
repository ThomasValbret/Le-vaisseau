"""Catalogue déclaratif pour la simulation spatiale autonome.

Les fiches historiques sont adaptées ici. Les extensions peuvent fournir les
mêmes champs dans Objet.capacites ; aucun code Python provenant d'une fiche
n'est exécuté. Les services non connus ne sont jamais simulés par magie.
"""
from math import isfinite

from objets.catalogue import OBJETS
from objets.physique import physique

from . import contenu as CT, machines
from . import pieces as PI

# Services : capacité simultanée, réduction du besoin par heure.
SERVICES = {
    "faim": .7, "soif": .9, "fatigue": .15, "hygiene": .8,
    "isolement": .4, "soins": .12, "reparation": 120., "incendie": 1.,
}
# Unités de jeu historiques pour le réseau d'énergie et la chaleur.
# La gravité et les gaz restent en unités SI dans le noyau.
ROLES = {
    "cuisine": {"services":{"faim":2}},
    "sanitaires": {"services":{"hygiene":1,"soif":1}},
    "medical": {"services":{"soins":1}},
    "atelier": {"services":{"reparation":1}},
    "pilotage": {"commande":1},
    "fauteuil": {"protection":1},
    "caisson": {"protection":1},
    "propulseur_essai": {"vide":True,"lieu":"exterieur"},
    "prise_eau_3d": {"services":{"soif":1}},
    "extincteur_3d": {"services":{"incendie":1}},
}
# Vitesses de jet de substitution NON inventées pour les jets historiques
# incomplets : une fiche doit les fournir explicitement.
NOMBRES = {"energie","energie_moteurs","chaleur","evacue","air","commande","protection",
           "poussee","jet","ejection","angle","lateral","effort","tonnes","priorite","retenue_g","maintien",
           "detection","arme","missiles","antimissile","bouclier","drones","pilote","regime",
           "duree","allumage","accumule"}
DICTIONNAIRES = {"services","production","consommation","stockage"}
SCALAIRES = {"vide","lieu","carburant","source","axe","chambre"}
INCONNUS = set()


def _positif(x):
    return isinstance(x,(int,float)) and not isinstance(x,bool) and isfinite(x) and x>=0


def valider(d):
    """Contrat public des capacités personnalisées (JSON, sans exécution)."""
    if not isinstance(d,dict):raise ValueError("Capacités : objet JSON attendu")
    for k,v in d.items():
        if k in NOMBRES:
            if k=="energie":
                if not isinstance(v,(int,float)) or not isfinite(v):raise ValueError("Énergie invalide")
            elif not _positif(v):raise ValueError("Capacité invalide : "+k)
        elif k in DICTIONNAIRES:
            if not isinstance(v,dict) or not all(isinstance(a,str) and a and _positif(b) for a,b in v.items()):
                raise ValueError("Déclaration invalide : "+k)
            if k=="services" and not set(v)<=set(SERVICES):raise ValueError("Service non enregistré")
        elif k not in SCALAIRES:raise ValueError("Capacité inconnue : "+k)
    if "axe" in d:
        a=d["axe"]
        if not isinstance(a,(list,tuple)) or len(a)!=3 or not all(isinstance(x,(int,float)) and isfinite(x) for x in a) or not any(a):
            raise ValueError("Axe de poussée invalide")
    if "angle" in d and d["angle"]>90:raise ValueError("Débattement maximal : 90°")
    for k in ("lieu","carburant","source","chambre"):
        if k in d and not isinstance(d[k],str):raise ValueError("Champ invalide : "+k)
    if "vide" in d and not isinstance(d["vide"],bool):raise ValueError("vide doit être booléen")
    return d


def definition(type_):
    """Fiche lue par la simulation. Une tuile du chantier, sinon l'objet du catalogue."""
    if type_ in CT.TUILES:
        return CT.TUILES[type_]
    objet = OBJETS.get(type_)
    if objet is None:
        return {}
    phys = physique(type_)
    fiche_ = {"nom": objet.nom, "prix": objet.prix, "composants": objet.composants, "heures": objet.heures}
    if phys is not None:
        fiche_["masse"] = phys.masse
        fiche_["litres"] = phys.litres
        fiche_["usure"] = phys.usure
    maintien_ = (objet.valeurs or {}).get("maintien")
    if maintien_:
        fiche_["maintien"] = maintien_
    return fiche_


def fiche(o,effets=None):
    f=definition(o.type)
    r={k:v for k,v in f.items() if k in NOMBRES|SCALAIRES}
    if o.type in CT.TUILES and PI.fiche(o.type).accumule:r["accumule"]=PI.fiche(o.type).accumule
    r.update(ROLES.get(o.type,{}))
    services=dict(r.get("services",{}))
    if f.get("couchages") or f.get("passagers"):services["fatigue"]=f.get("couchages",0)+f.get("passagers",0)
    if f.get("reunit") or f.get("intimite"):services["isolement"]=max(f.get("reunit",0),f.get("intimite",0))
    if services:r["services"]=services
    if f.get("nourrit"):r["production"]={"rations":f["nourrit"]/24}
    if f.get("rations"):r["stockage"]={"rations":f["rations"]}
    if f.get("regimes"):r["regimes"]=f["regimes"]
    # Les fiches personnalisées priment, y compris lorsqu'une capacité vaut 0.
    # `payee` est un état d'instance, pas une capacité.
    r.update(valider({k: v for k, v in o.capacites.items() if k != "payee"}))
    if effets:
        for k in ("energie","energie_moteurs","chaleur","evacue","air","commande","poussee","jet","lateral","ejection","effort","tonnes"):
            if k not in r:continue
            cles=(k,o.type+"."+k)
            if k=="tonnes":
                cles=("autonomie_ergols",o.type+".tonnes")
                if r.get("carburant") and r.get("tonnes"):
                    cles += ("reservoir.poussee_jours",)
            r[k]*=max(.05,1+sum(effets.get(c,0) for c in cles)/100)
        for k,champ in (("rations","rations"),):
            if k in r.get("stockage",{}):
                r["stockage"]=dict(r["stockage"])
                r["stockage"][k]*=max(.05,1+(effets.get(champ,0)+effets.get(o.type+"."+champ,0))/100)
        if "rations" in r.get("production",{}):
            r["production"]=dict(r["production"])
            r["production"]["rations"]*=max(.05,1+(effets.get("nourrit",0)+effets.get(o.type+".nourrit",0))/100)
    return r


def propulsion(f, facteur=None):
    """Lit une fiche de propulseur. None si ce n'est pas un jet.

    La force vient de `poussee`, sinon `jet`, sinon `lateral`. Un jet sans
    `ejection` ou sans `carburant` est incomplet : le moteur ne l'invente pas.
    `facteur(champ)` applique, s'il est fourni, l'effet des technologies.
    """
    champ = "poussee" if f.get("poussee") else "jet" if f.get("jet") else "lateral" if f.get("lateral") else None
    if champ is None:
        return None
    force = float(f[champ])
    if facteur is not None:
        force *= float(facteur(champ))
    ejection = f.get("ejection")
    carburant = f.get("carburant")
    complet = bool(ejection) and bool(carburant)
    if complet and facteur is not None:
        ejection = float(ejection) * float(facteur("ejection"))
    return {
        "champ": champ,
        "force": force,
        "ejection": float(ejection) if ejection else 0.0,
        "carburant": carburant,
        "angle": float(f.get("angle") or 0.0),
        "complet": complet,
    }


def facteur_regime(f, demande):
    """Régime demandé, borné par le type de moteur.

    Seule une fiche qui déclare `regime` peut dépasser la croisière. Le
    facteur demandé est borné par ce plafond. Un `jet` ou un propulseur
    latéral sans ce champ garde sa fiche. Une fiche incomplète ne reçoit
    aucun régime inventé.
    """
    demande = float(demande or 1.0)
    if demande <= 1.0:
        return 1.0
    lu = propulsion(f)
    if lu is None or not lu["complet"]:
        return 1.0
    combat = (f.get("regimes") or {}).get("combat") or {}
    plafond = combat.get("facteur", f.get("regime"))
    if not plafond:
        return 1.0
    return min(demande, float(plafond))


def limites_regime(f, nom="combat"):
    """Limites et conséquences du régime déclaré. None si la fiche ne le porte pas."""
    if not f:
        return None
    declare = (f.get("regimes") or {}).get(nom)
    if not declare and nom == "combat" and f.get("regime"):
        declare = {"facteur": f["regime"]}
    if not declare:
        return None
    facteur = float(declare.get("facteur") or 1.0)
    return {
        "regime": facteur,
        "duree": float(declare.get("duree", f.get("duree") or 0.0)),
        "chaleur": float(declare.get("chaleur", f.get("chaleur") or 0.0)) * facteur,
        "energie": float(declare.get("energie", f.get("energie") or 0.0)),
        "consommation": float(declare.get("consommation") or facteur),
        "usure": float(declare.get("usure") or facteur),
        "carburant": f.get("carburant") or "",
        "ejection": float(f.get("ejection") or 0.0),
    }


def effort(f, facteur=None):
    """Lit une fiche d'effort hors jet. None si la fiche n'en porte pas.

    Un jet, même incomplet, reste un propulseur : on n'en fait pas un effort.
    `effort` est une force en kN le long de l'axe posé. Le moteur n'invente
    ni axe, ni grandeur absente.
    """
    if propulsion(f) is not None:
        return None
    if not f.get("effort"):
        return None
    force = float(f["effort"])
    if facteur is not None:
        force *= float(facteur("effort"))
    return {"force": force, "angle": float(f.get("angle") or 0.0), "carburant": f.get("carburant") or ""}


def priorite(f):
    return f.get("priorite",0 if f.get("air") else 1 if f.get("commande") else
                 2 if "soins" in f.get("services",{}) else 3 if f.get("services") else 4)


def passif(f):
    return not any(f.get(k) for k in ("energie","energie_moteurs","air","commande","protection",
        "services","production","stockage","accumule","evacue","poussee","jet","lateral","effort","tonnes","retenue_g",
        "maintien","detection","arme","missiles","antimissile","bouclier","drones","pilote"))


def maintien(o, f=None):
    """Un objet aide le pas s'il déclare un maintien encore utilisable."""
    if getattr(o, "etat", 1000) < 300:
        return False
    caps = getattr(o, "capacites", None) or {}
    if "maintien" in caps:
        return bool(caps["maintien"])
    if isinstance(f, dict) and "maintien" in f:
        return bool(f["maintien"])
    # Une sauvegarde sans fiche ni capacités peut encore être reconnue par le type.
    if f is None and not caps:
        return getattr(o, "type", "") == "guide_fils"
    return False


def porte(fiche_, champ, type_=None, repli=()):
    """Lit une capacité déclarée. Le nom ne sert qu'à migrer une sauvegarde sans fiche."""
    if isinstance(fiche_, dict) and fiche_:
        return bool(fiche_.get(champ))
    return type_ in repli
