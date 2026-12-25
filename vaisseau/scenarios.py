"""Scénarios de playtest. Ils préparent un état réel du moteur, sans second simulateur."""

from chantier import objets_bord as OB
from chantier import quarts as Q
from chantier.vaisseau import Interdit


SCENARIOS = {
    "commandement": {
        "nom": "Prise de commandement",
        "texte": "La Parole est à quai sur Terre. La première mission attend.",
        "graine": "parole",
    },
    "voyage": {
        "nom": "Voyage calme",
        "texte": "Départ immédiat vers la Lune, sans incident préparé.",
        "graine": "parole",
    },
    "panne": {
        "nom": "Défaillance technique",
        "texte": "Un recycleur est déjà abîmé au départ.",
        "graine": "parole",
    },
    "incendie": {
        "nom": "Incendie",
        "texte": "Un feu se déclare dans la cuisine après le départ.",
        "graine": "parole",
    },
    "vide": {
        "nom": "Dépressurisation",
        "texte": "Une brèche ouvre la coque près de l'infirmerie.",
        "graine": "parole",
    },
    "medical": {
        "nom": "Gestion médicale",
        "texte": "Un membre d'équipage est blessé et doit être soigné.",
        "graine": "parole",
    },
    "repas": {
        "nom": "Service des repas",
        "texte": "Le voyage commence ; le capitaine peut fermer un créneau ou changer la distribution.",
        "graine": "parole",
    },
    "froid": {
        "nom": "Rangement froid",
        "texte": "Un congélateur est déjà posé ; des vivres congelés s'y rangent.",
        "graine": "parole",
    },
    "combat": {
        "nom": "Combat spatial",
        "texte": "Après le départ, un vaisseau coupe la trajectoire. Ce n'est pas le premier voyage canonique.",
        "graine": "parole",
    },
    "abordage": {
        "nom": "Abordage",
        "texte": "Un corsaire peut revenir après le combat. Scénario d'essai, pas le premier voyage.",
        "graine": "parole",
    },
}


def liste():
    return [{"id": k, **v} for k, v in SCENARIOS.items()]


def _partir(c):
    if not c.mission:
        c.partir()
        if c.etape():
            c.choisir(1)
            if not c.mission:
                c.partir()


def _tuile(c, type_):
    return next(k for k, t in c.vaisseau.tuiles() if t["type"] == type_)


def appliquer(jeu, nom):
    """Prépare la carrière déjà ouverte. Lève Interdit si le scénario est inconnu."""
    if nom not in SCENARIOS:
        raise Interdit("Scénario inconnu.")
    c = jeu.c
    if nom == "commandement":
        return
    if nom in ("voyage", "repas", "panne", "incendie", "vide", "medical", "froid", "combat", "abordage"):
        if nom == "panne":
            k = _tuile(c, "recycleur")
            c.vaisseau.frapper(k, 500)
            c.noter("Le recycleur a déjà souffert avant l'appareillage.")
        if nom == "froid":
            libres = Q.Plan(c).libres
            if not libres:
                raise Interdit("Aucune case libre pour le congélateur.")
            case = libres[0]
            c.vaisseau.placer(case, "congelateur", "acier")
            OB.poser(c, "viande", 2, case)
            c.noter("Un congélateur d'essai est en service, avec deux pièces de viande.")
        _partir(c)
        Q.activer(c)
        jeu.console.append(SCENARIOS[nom]["texte"])
    if nom == "incendie":
        OB.allumer(c, _tuile(c, "cuisine"))
        jeu.evenements.append({"type": "feu", "texte": "Au feu : cuisine.", "qui": None, "case": list(_tuile(c, "cuisine")), "pause": True})
    elif nom == "vide":
        c.vaisseau.frapper((10, 8), 1800)
        c.noter("La coque est percée près de l'infirmerie.")
        jeu.evenements.append({"type": "vide", "texte": "Dépressurisation près de l'infirmerie.", "qui": None, "case": [10, 8], "pause": True})
    elif nom == "medical":
        nom_b = next(iter(c.equipage))
        c.equipage[nom_b]["repos"] = c.jour + 3
        c.noter(f"{nom_b} est blessé·e et doit être soigné·e.")
        jeu.evenements.append({"type": "blesse", "texte": f"{nom_b} est blessé·e ou malade.", "qui": nom_b, "case": None, "pause": True})
    elif nom in ("combat", "abordage"):
        q = c.vie["quarts"]
        q["rencontre"] = ["corsaire" if nom == "abordage" else "chasseur", c.jour]
        jeu.evenements.append({"type": "combat", "texte": "Un vaisseau coupe notre trajectoire.", "qui": None, "case": None, "pause": True})
