"""Catalogue déclaratif pour la simulation spatiale autonome.

Les fiches historiques sont adaptées ici. Les extensions peuvent fournir les
mêmes champs dans Objet.capacites ; aucun code Python provenant d'une fiche
n'est exécuté. Les services non connus ne sont jamais simulés par magie.
"""
from math import isfinite
from . import contenu as CT, machines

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
           "poussee","jet","ejection","angle","lateral","tonnes","priorite","retenue_g","maintien"}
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


def fiche(o,effets=None):
    f=CT.TUILES.get(o.type,{})
    r={k:v for k,v in f.items() if k in NOMBRES|SCALAIRES}
    r.update(ROLES.get(o.type,{}))
    services=dict(r.get("services",{}))
    if f.get("couchages") or f.get("passagers"):services["fatigue"]=f.get("couchages",0)+f.get("passagers",0)
    if f.get("reunit") or f.get("intimite"):services["isolement"]=max(f.get("reunit",0),f.get("intimite",0))
    if services:r["services"]=services
    if f.get("nourrit"):r["production"]={"rations":f["nourrit"]/24}
    if f.get("rations"):r["stockage"]={"rations":f["rations"]}
    # Les fiches personnalisées priment, y compris lorsqu'une capacité vaut 0.
    r.update(valider(o.capacites))
    if effets:
        for k in ("energie","energie_moteurs","chaleur","evacue","air","commande","poussee","jet","lateral","ejection","tonnes"):
            if k not in r:continue
            cles=(k,o.type+"."+k)
            if k=="tonnes":cles=("autonomie_ergols",o.type+".tonnes")+(("reservoir.poussee_jours",) if o.type=="reservoir" else ())
            r[k]*=max(.05,1+sum(effets.get(c,0) for c in cles)/100)
        for k,champ in (("rations","rations"),):
            if k in r.get("stockage",{}):
                r["stockage"]=dict(r["stockage"])
                r["stockage"][k]*=max(.05,1+(effets.get(champ,0)+effets.get(o.type+"."+champ,0))/100)
        if "rations" in r.get("production",{}):
            r["production"]=dict(r["production"])
            r["production"]["rations"]*=max(.05,1+(effets.get("nourrit",0)+effets.get(o.type+".nourrit",0))/100)
    return r


def priorite(f):
    return f.get("priorite",0 if f.get("air") else 1 if f.get("commande") else
                 2 if "soins" in f.get("services",{}) else 3 if f.get("services") else 4)


def passif(f):
    return not any(f.get(k) for k in ("energie","energie_moteurs","air","commande","protection",
        "services","production","stockage","evacue","poussee","jet","lateral","tonnes","retenue_g"))
