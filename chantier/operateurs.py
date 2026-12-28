"""Lecture des capacités des personnes du monde, pour n'importe quel poste.

Aucun opérateur n'est créé par une interface ou un engagement. Le nom est la
clef du registre de carrière ; les capacités sont calculées à la demande.
"""
from . import personnes as PE, sante as SA, acceleration as AC
from . import personnel as P, vie as V, repas as RP

METIERS = {"signal": ("transmissions", "piratage", "armement"),
           "pilotage": ("navigation",), "soin": ("medecine",)}
PROFANE = 150


def vivants(c):
    return [n for n in (c.capitaine["nom"], *c.equipage)
            if not (SA.corps(c, n) or {}).get("decede")]


def competence(c, nom, geste):
    f = PE.de(c, nom)
    niveau = f.get("technique", PROFANE) if geste == "technique" else (
        f.get("competence", PROFANE) if f.get("specialite", "commandement") in METIERS.get(geste, ()) else PROFANE)
    return PE.au_combat(f, geste, niveau)


def capacite(c, nom):
    """Capacité fonctionnelle (pas un second indicateur de santé).
    La mobilité n'est pas exigée pour un opérateur assis ; la cognition et la
    manipulation le sont. Les effets de l'accélération sont ceux du corps réel.
    """
    if nom not in (c.capitaine["nom"], *c.equipage) or (SA.corps(c, nom) or {}).get("decede"):
        return 0
    x = SA.capacites(c, nom)
    return min(x["conscience"], x["cognition"], x["manipulation"],
               x["respiration"], x["circulation"], AC.capacite_bord(c, nom))


def efficacite(c, nom, geste):
    """Un même rendement de travail, quel que soit le système qui le demande."""
    if not (cap := capacite(c, nom)):
        return 0
    f = PE.de(c, nom)
    base = V.facteur_fatigue(c) * (0.6 + 0.8 * f.get("confiance", 550) / 1000) * P.rendement(f) * PE.ardeur(f)
    if "quarts" in c.vie:
        base *= RP.rendement(c, nom)
    return min(1000, max(0, round(competence(c, nom, geste) * cap / 1000 * base)))
