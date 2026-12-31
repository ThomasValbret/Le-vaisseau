"""Aptitude à une activité, distincte de la maladie et des compétences.

Les seuils sont des paramètres de jeu. Aucun état de santé parallèle.
"""
from . import sante as SA

# Minimum utile et capacité donnant le plein rendement.
BASE = {"conscience": (350, 850), "cognition": (250, 800)}
POSTES = {
    "radio": {"communication": (350, 850), "audition": (200, 750)},
    "pilotage": {"vision": (250, 800), "manipulation": (200, 700)},
    "trajectoire": {"cognition": (450, 900)},
    "mesures": {"cognition": (400, 900)},
    "ecole": {"communication": (250, 750)},
    "formation": {"communication": (250, 750)},
    "repos": {}, "parler": {"communication": (250, 750)},
    "aller": {"mobilite": (100, 800)},
    "porter": {"mobilite": (500, 900), "manipulation": (500, 900)},
    "soigner": {"mobilite": (150, 750), "manipulation": (350, 850)},
    "reparer": {"mobilite": (200, 750), "manipulation": (350, 850)},
    "eteindre": {"mobilite": (400, 900), "manipulation": (400, 900)},
}
PHYSIQUE = {"mobilite": (200, 800), "manipulation": (250, 850)}

def facteur(c, nom, tache):
    p = SA.corps(c, nom)
    if not p:
        return 1.0
    if p.get("decede"):
        return 0.0
    if tache == "repos":
        return 1.0
    cap = SA.capacites(c, nom)
    exigences = dict(BASE)
    exigences.update(POSTES.get(tache, PHYSIQUE))
    facteurs = []
    for k, (mini, plein) in exigences.items():
        v = cap[k]
        if v < mini:
            return 0.0
        facteurs.append(min(1.0, v / plein))
    base = min(facteurs, default=1.0)
    adaptation = p.get("compensation", {}).get("professionnel", 0)+p.get("compensation_professionnelle",{}).get(tache,0)
    return min(1.0, base + (1-base)*adaptation/1000)

def urgent(c, nom):
    p = SA.corps(c, nom)
    if not p or p.get("decede"):
        return False
    cap = SA.capacites(c, nom)
    return (cap["conscience"] < 600 or cap["circulation"] < 550
            or cap["respiration"] < 550 or p["oxygenation"] < 500
            or sum(SA.debit_sanguin(c, nom).values()) > 10)

def repos_necessaire(c, nom):
    """Une séquelle stable ne signifie pas un alitement permanent."""
    p = SA.corps(c, nom)
    if not p or p.get("decede"):
        return False
    return urgent(c, nom) or SA.vivant(p) >= 20
