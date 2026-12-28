"""Sommeil à deux processus (Borbély 2016, doi:10.1111/jsr.12371).
Paramètres de simulation non cliniquement calibrés.
"""
from math import cos, exp, pi

def avancer(p, debut, minutes, dort, qualite=1.0, phase_cible=360):
    s = p.setdefault("sommeil", {"pression": .30, "dette": 0.0, "phase": float(phase_cible),
                                  "veille": 0, "continu": 0, "inertie": 0.0, "dernier": debut})
    if minutes < 0:
        raise ValueError("Durée négative")
    qualite = max(0.0, min(1.0, qualite))
    for minute in range(max(debut, s["dernier"]), debut + minutes):
        ecart = (phase_cible - s["phase"] + 720) % 1440 - 720
        s["phase"] = (s["phase"] + ecart / 7200) % 1440
        if dort:
            s["pression"] *= exp(-qualite / (4.2 * 60))
            s["dette"] = max(0.0, s["dette"] - 2 * qualite / 60)
            s["veille"] = 0
            s["continu"] += 1
            s["inertie"] = min(.3, s["pression"] * .3)
        else:
            s["pression"] = 1 - (1 - s["pression"]) * exp(-1 / (18.2 * 60))
            s["dette"] = min(72.0, s["dette"] + 1 / 120)
            s["veille"] += 1
            s["continu"] = 0
            s["inertie"] *= exp(-1 / 20)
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
    chronique = min(1.0, max(0.0, p.get("sommeil", {}).get("dette", 0)-8) / 48)
    return {"cognition": 1-.65*x, "memoire": 1-.40*x,
            "motricite": 1-.20*x, "immunite": 1-.25*chronique,
            "cicatrisation": 1-.20*chronique}


def rattraper(p, debut, fin, phase_cible=360):
    """Temps abstrait hors quarts joués : hypothèse déclarée de 8 h au lit avant le lever.
    Ne rejoue jamais une minute déjà comptée. Ne simule pas de tâches fictives.
    """
    debut = max(debut, p.get("sommeil", {}).get("dernier", debut))
    while debut < fin:
        depuis_lever = (debut-phase_cible) % 1440
        dort = depuis_lever >= 960
        dt = min(fin-debut, (1440 if dort else 960)-depuis_lever)
        avancer(p, debut, dt, dort, .9, phase_cible)
        debut += dt
