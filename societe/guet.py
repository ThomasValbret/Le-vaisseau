"""Voir de loin, entre deux ports : ce qu'un vaisseau remarque autour de lui, et ce qu'il montre.

Les mêmes fonctions servent à tous, à la Parole comme à un vaisseau abrégé de coques.py. Personne n'est dessiné ici : quelques nombres suffisent.
Quatre choses différentes, dans l'ordre :
- la zone passive : jusqu'où ses capteurs écoutent. Elle dépend de ce que l'autre montre ;
- la zone active : jusqu'où son radar éclaire. Elle voit aussi ce qui se cache, mais elle se fait entendre de bien plus loin ;
- la finesse : ses chances, par jour, de remarquer ce qui passe dans ses zones ;
- le discernement : ses chances, par jour, de comprendre à qui il a affaire. Un écho n'est pas un nom.
Distances en ua. Les signatures viennent de objets/detection.py, comme en bataille.
"""
from math import sqrt

from objets import detection as D

from . import coques as Q

OEIL, CAPTEUR = 0.02, 0.06    # ce que l'on voit sans rien, et par capteur, d'un vaisseau ordinaire qui pousse
RADAR = 0.012                 # par capteur, quand on éclaire
CROISIERE = 60                # % de poussée d'un vaisseau en route


def zones(capteurs, eclaire=False):
    """{passive, active} : portées contre un vaisseau ordinaire."""
    return {"passive": round(OEIL + CAPTEUR * capteurs, 3), "active": round(RADAR * capteurs, 3) if eclaire else 0.0}


def montre(pousse=True, eclaire=False, cache=False, modules=(), sues=(), taille=1.0):
    """Ce que voit de lui un capteur passif, puis un radar : deux facteurs sur les portées. cache : machines au ralenti et radiateurs tournés ailleurs."""
    s = D.signature({"poussee": CROISIERE if pousse else 0, "radiateurs": "orientes" if cache else "sortis", "actif": eclaire, "emet": 600 if eclaire else 0,
                     "taille": D.TAILLE * sqrt(taille), "modules": modules, "profil": cache}, sues=sues)
    return sqrt(max(s["thermique"], s["emissions"]) / D.REFERENCE), (s["radar"] / D.REFERENCE) ** .25


def porte(z, m):
    """La distance où ces zones atteignent ce que montre l'autre."""
    return max(z["passive"] * m[0], z["active"] * m[1])


# --- Un vaisseau abrégé ------------------------------------------------------------------------
def eclaire(coque):
    """Une patrouille balaie sa route au radar ; qui tient à passer inaperçu se contente d'écouter."""
    return coque["metier"] == "patrouille" and Q.axe(coque, "discretion") < 55


def zones_de(coque):
    return zones(Q.capteurs(coque), eclaire(coque))


def montre_de(coque):
    """Ce qu'il montre : son goût du secret le fait passer moteurs bas et radiateurs tournés."""
    return montre(eclaire=eclaire(coque), cache=Q.axe(coque, "discretion") >= 50, taille=coque["taille"])


def finesse(coque):
    return .3 + .6 * Q.axe(coque, "technique") / 100


def reconnaitre(part, savoir):
    """Chances, par jour, de mettre un nom sur un écho. part : sa distance rapportée à la zone, de 0 (tout contre) à 1 (au bord) ; savoir, de 0 à 1."""
    return max(0.05, 1 - part) * (.3 + .7 * savoir)


def discernement(coque, part):
    return reconnaitre(part, Q.axe(coque, "technique") / 100)
