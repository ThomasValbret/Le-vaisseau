"""Voir, se cacher, se faire passer pour un autre.

On se trahit par six canaux : sa chaleur, la lumière que l'on renvoie, son écho radar, ce que l'on émet, le jet
de son moteur, les neutrinos de son réacteur. Un détecteur n'en lit qu'un. Un détecteur passif écoute ; un actif
éclaire, voit donc moins loin qu'on ne l'entend, et se montre en regardant.

Dans l'espace on ne disparaît pas : on se montre moins, d'un seul côté, ou pour un temps. Le reste est affaire de
leurres, et une IA apprend vite à les trier. Distances en km, temps en secondes, chances sur 1000. Rien n'est à
nous ou à eux ici : les mêmes fonctions servent aux vaisseaux, aux drones et aux munitions des deux camps.
"""

from math import exp, sqrt

from .catalogue import CANAUX, OBJETS

REFERENCE = 500        # signature pour laquelle la portée d'un détecteur est donnée
TAILLE = 60            # mètres, un vaisseau ordinaire
# Part de la chaleur des radiateurs que voit celui qui est (devant, ailleurs).
RADIATEURS = {"sortis": (1.0, 1.0), "orientes": (0.25, 1.3), "rentres": (0.1, 0.1)}
TRANCHE = 0.5          # ce qui reste de l'écho et du reflet quand on n'offre que sa tranche
# credit : ce que vaut un leurre au premier regard ; fuite : ce qu'une IA parfaite en apprend par tranche de deux minutes, sur un seul canal.
NIVEAUX = {
    "simple": {"nom": "leurres simples", "credit": 500, "fuite": 1.5},
    "calibre": {"nom": "leurres calibrés", "credit": 850, "fuite": 0.6},
    "algorithme": {"nom": "leurres conduits par algorithme", "credit": 850, "fuite": 0.15},
    "mouvant": {"nom": "leurres et vaisseau changeants", "credit": 920, "fuite": 0.06},
}
PISTAGE = 900          # guidage d'une munition qui voit parfaitement une cible seule

# Les règles n'arrivent pas toutes à la fois. Une étape s'ouvre quand le bord connaît l'une de ces technologies, et la précédente.
ETAPES = (
    {"nom": "Voir et être vu", "technos": (), "texte": "une distance de détection : un moteur allumé se voit de loin"},
    {"nom": "Se faire discret", "technos": ("radiateurs_deployables", "peinture_absorbante", "alerte_illumination", "emission_furtive"), "texte": "rentrer les radiateurs, se taire, se peindre"},
    {"nom": "Choisir ses yeux", "technos": ("infrarouge_froid", "ecoute_emissions", "radar_balayage", "fusion_donnees", "maser_poursuite"), "texte": "chaque détecteur lit un canal ; regarder peut trahir"},
    {"nom": "Tromper", "technos": ("leurres_actifs", "leurres_calibres", "contre_autodirecteur", "radiateurs_orientables"), "texte": "leurres, radiateurs orientés, munitions chercheuses"},
    {"nom": "Tromper une machine", "technos": ("discrimination_ia", "leurres_algorithmes", "module_furtif", "signature_mouvante"), "texte": "l'IA d'en face trie les leurres : il faut des algorithmes"},
)


def etape(sues):
    """De 0 à 4 : les règles de détection à montrer à ce bord."""
    n = 0
    while n + 1 < len(ETAPES) and any(t in sues for t in ETAPES[n + 1]["technos"]):
        n += 1
    return n


def etape_adverse(sues_du_monde, bord):
    """Un adversaire n'emploie jamais ce qui a plus d'une étape d'avance sur le bord."""
    return min(etape(sues_du_monde), bord + 1)


# --- Se montrer -------------------------------------------------------------------------------------------
def signature(d, de_face=True, sues=()):
    """{canal: force} d'un vaisseau, d'un drone ou d'une munition. Toutes les clés sont facultatives.

    poussee : 0 à 120 % ; chaleur : 0 à 1000 ; radiateurs : voir RADIATEURS ; actif : il éclaire ou il parle ; brouille ;
    profil : vrai s'il n'offre que sa tranche ; taille en mètres ; reacteur ; peinture : vrai ou un identifiant ;
    modules : objets de furtivité ; emet : force des détecteurs actifs allumés. de_face : l'observateur est du côté qu'il a choisi de tromper."""
    taille = d.get("taille", TAILLE)
    echelle = sqrt(taille / TAILLE)
    face, dos = RADIATEURS[d.get("radiateurs", "sortis")]
    tranche = TRANCHE if d.get("profil") else 1
    s = {
        "thermique": echelle * (30 + 0.6 * d.get("chaleur", 300) * (face if de_face else dos) + 5 * d.get("poussee", 0)),
        "optique": 8 * taille * tranche, "radar": 8 * taille * tranche,
        "emissions": (400 if d.get("actif") else 0) + (500 if d.get("brouille") else 0) + d.get("emet", 0),
        "sillage": echelle * 6 * d.get("poussee", 0), "neutrinos": echelle * 400 if d.get("reacteur", True) else 0,
    }
    peinture = d.get("peinture")
    modules = list(d.get("modules", ())) + ([] if not peinture else ["coque_peinte" if peinture is True else peinture])
    for id_ in dict.fromkeys(modules):   # deux couches de la même peinture n'en font qu'une
        v = OBJETS[id_].ameliorees(sues)
        for c in CANAUX:
            s[c] *= 1 + v.get(c, 0) / 100
    return {c: round(x) for c, x in s.items()}


# --- Voir -------------------------------------------------------------------------------------------------
def distance_detection(detecteur, sig, sues=(), gene=0):
    """Distance, en km, où ce détecteur a une chance sur deux de voir cette signature. gene : brouillage subi, sur 1000.

    La lumière reçue baisse avec le carré de la distance ; celle qui fait l'aller et le retour, avec sa puissance quatrième."""
    o = OBJETS[detecteur]
    v, canal, actif = o.ameliorees(sues), o.details["canal"], o.details["mode"] == "actif"
    force = max(0, sig[canal]) / REFERENCE
    if v.get("perce"):     # des récepteurs dispersés rattrapent une part de l'écho dévié
        force = max(force, v["perce"] / 1000 * min(1, force * 4))
    portee = v["portee"] * force ** (0.25 if actif else 0.5)
    return round(portee * (1 - 0.6 * gene / 1000 if canal in ("radar", "emissions") else 1))


def chance_detection(detecteurs, sig, distance, sues=(), gene=0):
    """Chance de voir la cible, sur 1000, avec tous ces détecteurs ensemble."""
    rate = 1.0
    for x in detecteurs:
        portee = distance_detection(x, sig, sues, gene)
        rate *= 1 - (1 / (1 + (distance / portee) ** 4) if portee else 0)
    return round(1000 * (1 - rate))


def canaux(detecteurs):
    """Les canaux que lit cet ensemble : plus il y en a, plus vite un leurre se trahit."""
    return {OBJETS[x].details["canal"] for x in detecteurs}


def emission(detecteurs):
    """Ce que ces détecteurs ajoutent à nos émissions quand ils sont allumés ; à passer à signature dans « emet »."""
    return sum(OBJETS[x].valeurs.get("emet", 0) for x in detecteurs)


# --- Tromper ----------------------------------------------------------------------------------------------
def leurres(id_, sues=()):
    """Un lot de leurres, tel que le lisent les fonctions suivantes."""
    o = OBJETS[id_]
    return {"nom": o.nom, "niveau": o.details["niveau"], "nombre": o.valeurs["nombre"]}


def credibilite(lot, secondes, ia, lus=1, calcul=500, tri=0):
    """Ce que vaut encore un leurre, sur 1000, après ce temps sous le regard d'une IA (compétence 0 à 1000).

    lus : nombre de canaux qu'elle compare. calcul : puissance de notre bord, qui ne sert qu'aux algorithmes. tri : aide de ses détecteurs.
    Un leurre simple a toujours le même visage ; un algorithme change de rôle avant que l'IA ait compris."""
    n = NIVEAUX[lot["niveau"]]
    fuite = n["fuite"]
    if lot["niveau"] in ("algorithme", "mouvant"):
        fuite = min(NIVEAUX["calibre"]["fuite"], fuite * 1000 / (max(0, calcul) + 500))
    regard = ia / 1000 * (1 + 0.4 * (max(1, lus) - 1)) * (1 + tri / 1000)
    return round(n["credit"] * exp(-fuite * regard * secondes / 120))


def part_sur_le_vrai(lot, credit):
    """Chance, sur 1000, que l'on vise le vaisseau plutôt qu'un de ses leurres."""
    return round(1000 / (1 + lot["nombre"] * credit / 1000)) if lot else 1000


def chance_impact(munition, sig, distance=300, lot=None, secondes=0, ia=0, gene=0, calcul=500, sues=()):
    """Chance de guidage d'une munition chercheuse, sur 1000. Ni l'esquive, ni les ergols, ni les tirs de défense ne comptent ici.

    distance : là où elle ouvre les yeux. ia : celle du tireur, qui trie les leurres. gene : brouillage visant l'autodirecteur. munition : identifiant du catalogue ou munition assemblée."""
    o = OBJETS[munition] if isinstance(munition, str) else getattr(munition, "objet", munition)
    v, sens = o.ameliorees(sues), o.details["chercheur"].split("+")
    rate = 1.0
    for c in sens:
        portee = v["vue"] * (max(0, sig[c]) / REFERENCE) ** (0.25 if c == "radar" else 0.5) * (1 - 0.6 * gene / 1000)
        rate *= 1 - (1 / (1 + (distance / portee) ** 4) if portee else 0)
    vrai = part_sur_le_vrai(lot, credibilite(lot, secondes, ia, len(sens), calcul, v.get("tri", 0))) if lot else 1000
    une = min(0.95, PISTAGE / 1000 * (1 + v.get("pointage", 0) / 100)) * (1 - rate) * vrai / 1000
    # Une munition à seconde chance revient, mais la cible l'a vue : le second passage vaut la moitié du premier.
    return round(1000 * (1 - (1 - une) * (1 - une / 2) ** (v.get("passes", 1) - 1)))
