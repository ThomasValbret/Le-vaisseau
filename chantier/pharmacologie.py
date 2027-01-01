"""Pharmacologie normalisée des kits existants : aucune posologie réelle.
La fiche du traitement est le seul état, avancée par la minute de sante.
"""
from math import exp

# Fraction initiale, absorption et élimination relatives au créneau de jeu.
PROFILS={"analgesie":(.75,.35,1.2,"hepatique"),
         "antibiotique":(.65,.50,1.3,"mixte"),
         "antiviral":(.60,.50,1.4,"mixte"),
         "antifongique":(.65,.45,1.2,"hepatique")}

def administrer(p,ancien,action,minute,duree,effet):
    """Un appel = une dose déjà autorisée par le moteur de soins.
    Une nouvelle dose peut s'ajouter à un résidu ; jamais de stock créé.
    """
    fraction,_,_,_=PROFILS[action]
    # Ajustement borné d'un kit fictif au volume de distribution du sujet.
    dose=effet/1000*max(.5,min(2.,70./max(1.,p["masse_kg"])))
    ancien=ancien or {}
    residu=ancien.get("concentration",0.) if ancien.get("type")==action else 0.
    reserve=ancien.get("reservoir",0.) if ancien.get("type")==action else 0.
    return {"type":action,"jusqua":minute+duree,"effet":effet,"duree":duree,
            "concentration":residu+dose*fraction,"reservoir":reserve+dose*(1-fraction)}

def avancer(t,rein,foie):
    if not t or "concentration" not in t:return
    _,absorption,elimination,voie=PROFILS[t["type"]]
    duree=max(1,t["duree"])
    d=t["reservoir"]*(1-exp(-absorption*12/duree))
    t["reservoir"]-=d
    clairance=rein if voie=="renale" else foie if voie=="hepatique" else .5*(rein+foie)
    t["concentration"]=(t["concentration"]+d)*exp(-elimination*max(.02,clairance)/duree)
    if t["reservoir"]<=1e-6:t["reservoir"]=0.
    if t["concentration"]<=1e-6:t["concentration"]=0.

def effet(t):
    if "concentration" not in t:return t.get("effet",0)/1000
    return min(1.,max(0.,t["concentration"]))

def actif_metabolique(t):
    return bool(t and (t.get("concentration",0)>1e-6 or t.get("reservoir",0)>1e-6))

def concentrations(p):
    """Exposition systémique cumulée des fiches de traitements existantes.
    Une même fiche référencée deux fois n'est jamais comptée deux fois.
    """
    total={}
    vus=set()
    for t in (p.get("analgesie"),*(i.get("traitement") for i in p.get("infections",()))):
        if not t or t.get("type") not in PROFILS or id(t) in vus:continue
        vus.add(id(t))
        action=t["type"]
        total[action]=total.get(action,0.)+max(0.,t.get("concentration",0.))
    return total

def effets(p):
    # Indices de jeu fictifs : retentissement d'une exposition excessive,
    # non interactions ou doses de médicaments réels.
    c=concentrations(p)
    exc=max(0.,c.get("analgesie",0.)-1.2)
    antimicrobiens=sum(c.get(k,0.) for k in ("antibiotique","antiviral","antifongique"))
    surcharge=max(0.,antimicrobiens-1.5)
    combine=max(0.,sum(c.values())-2.5)
    return {"conscience":max(.6,1-.10*exc-.03*combine),
            "digestion":max(.6,1-.08*exc-.08*surcharge),
            "clairance_renale":max(.7,1-.04*surcharge),
            "clairance_hepatique":max(.7,1-.04*combine)}
