"""Sommeil à deux processus (Borbély 2016, doi:10.1111/jsr.12371).
Restriction chronique : Van Dongen et al. 2003, PMID 12683469 (4, 6, 8 h).
Effets métaboliques/endocriniens : Spiegel et al. 1999, PMID 10543671.
Les constantes et les conséquences sont des paramètres de jeu, non un modèle clinique.
"""
from math import ceil, cos, exp, pi

def avancer(p, debut, minutes, dort, qualite=1.0, phase_cible=360, *, lumiere_reglee=False):
    s = p.setdefault("sommeil", {"pression": .30, "dette": 0.0, "phase": float(phase_cible),
                                  "veille": 0, "continu": 0, "inertie": 0.0, "dernier": debut})
    if minutes < 0:
        raise ValueError("Durée négative")
    qualite = max(0.0, min(1.0, qualite))
    maladies={m["type"]:m["gravite"]/1000 for m in p.get("maladies",()) if m.get("active")}
    if dort:
        qualite*=1-.6*maladies.get("apnee_sommeil",0.)
        qualite*=1-.5*maladies.get("insomnie",0.)
    if p.get("naissance_bord") and p.get("age_biologique",0)<18:
        s["besoin_heures"]=p.get("profil_sommeil",{}).get("besoin_heures",8.)
        besoin=max(7.,min(16.,float(s["besoin_heures"])))
    else:besoin = max(7., min(9., float(s.setdefault("besoin_heures", p.get("profil_sommeil",{}).get("besoin_heures",8.)))))
    # À chaque minute le besoin s’accumule, pendant le sommeil il est satisfait.
    # 8 h de sommeil de qualité de référence .9 équilibrent 24 h, pas 4,8 h.
    rendement = min(1., qualite/.9)
    accrual = besoin / (24*60)
    for minute in range(max(debut, s["dernier"]), debut + minutes):
        ecart = (phase_cible - s["phase"] + 720) % 1440 - 720
        s["phase"] = (s["phase"] + ecart / (4800 if lumiere_reglee else 7200)) % 1440
        if dort:
            s["pression"] *= exp(-qualite / (4.2 * 60))
            s["dette"] = min(72.0, max(0.0, s["dette"] + accrual - rendement / 60))
            s["veille"] = 0
            s["continu"] += 1
            # Architecture réduite : état statistique par phase, pas de fausse mesure EEG.
            cycle = (s["continu"]-1) % 90
            numero = (s["continu"]-1)//90
            profond = max(10, 35-5*numero)
            paradoxal = min(35, 15+4*numero)
            stade = "N3" if 15 <= cycle < 15+profond else "REM" if cycle >= 90-paradoxal else "N1_N2"
            s["stade"] = stade
            stades = s.setdefault("minutes_stades", {})
            stades[stade] = stades.get(stade,0) + qualite
            s["inertie"] = min(.3, s["pression"] * (.45 if stade == "N3" else .25))
        else:
            s["pression"] = 1 - (1 - s["pression"]) * exp(-1 / (18.2 * 60))
            s["dette"] = min(72.0, s["dette"] + accrual)
            s["veille"] += 1
            if s["continu"]:
                s["reveils"] = s.get("reveils",0)+1
            s["continu"] = 0
            s["stade"] = "veille"
            s["inertie"] *= exp(-1 / 20)
        # Indices lents de perturbation (0–1) : pas de concentrations hormonales fictives.
        cible=min(1.,max(0.,s["dette"]-8)/48.)
        for k,tau in (("charge_endocrine",3*1440),("charge_metabolique",7*1440),("charge_sympathique",1440)):
            ancien=s.get(k,0.)
            s[k]=cible+(ancien-cible)*exp(-1/tau)
        s["dernier"] = minute + 1
    return s

def charge(p):
    s = p.get("sommeil")
    if not s:
        return 0.0
    creux = (1 + cos(2 * pi * (s["dernier"] - s["phase"] + 120) / 1440)) / 2
    aigu = max(0.0, s["pression"] - .60) * 1.5
    chronique = min(.65, max(0.0, s["dette"] - 2) / 48)
    return min(.95, aigu * (.65 + .35 * creux) + chronique + s["inertie"])

def facteurs(p):
    x = charge(p)
    s=p.get("sommeil",{})
    chronique = min(1.0, max(0.0, s.get("dette", 0)-8) / 48)
    endocrine=max(chronique,s.get("charge_endocrine",0.))
    metabolique=max(chronique,s.get("charge_metabolique",0.))
    sympathique=max(chronique,s.get("charge_sympathique",0.))
    return {"cognition": 1-.65*x, "memoire": 1-.40*x,
            "motricite": 1-.20*x, "immunite": 1-.25*endocrine,
            "cicatrisation": 1-.20*metabolique, "circulation": 1-.08*sympathique}


def dort_en_repos(fait, horaire, alite=False, critique=False, douleur=0):
    """Repos n’est pas inconscience : sommeil si au lit, fenêtre horaire et état compatible."""
    if critique:
        return False
    return fait in ("dort", "somnole") or (alite and fait.startswith("guérit")
                    and horaire == "dormir" and douleur < 750)


def duree_planifiee(p, heures, *, libre=False):
    """Besoin individuel + récupération modérée quand le service le permet."""
    besoin=max(7.,min(9.,p.get("profil_sommeil",{}).get("besoin_heures",8.)))
    base=max(0.,heures+besoin-8.)
    if libre:base+=min(2.,p.get("sommeil",{}).get("dette",0.)/8.)
    return min(12.,base)


def rattraper(p, debut, fin, phase_cible=360, heures=8., qualite=.9):
    """Temps abstrait hors quarts joués : hypothèse déclarée de 8 h au lit avant le lever.
    Ne rejoue jamais une minute déjà comptée. Ne simule pas de tâches fictives.
    """
    debut = max(debut, p.get("sommeil", {}).get("dernier", debut))
    seuil = 1440 - ceil(60 * max(0., min(24., heures)) - 1e-9)
    while debut < fin:
        depuis_lever = (debut-phase_cible) % 1440
        dort = depuis_lever >= seuil
        dt = min(fin-debut, (1440 if dort else seuil)-depuis_lever)
        avancer(p, debut, dt, dort, qualite, phase_cible)
        debut += dt

def preparer_coucher(minute,pas,horaire):
    """Ne pas manquer le début de la nuit entre deux pas de service.
    Aucun sommeil attribué ici : le déplacement et l'action restent aux quarts.
    """
    return pas>1 and horaire(minute)=="libre" and horaire(minute+pas)=="dormir"
