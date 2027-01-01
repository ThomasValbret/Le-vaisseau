"""Scénarios de playtest. Ils préparent un état réel du moteur, sans second simulateur."""

from chantier import infirmerie as INF
from chantier import medecine_bord as MB
from chantier import sante as SA
from chantier import objets_bord as OB
from chantier import quarts as Q
from chantier.missions import MISSIONS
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
        "texte": "Un feu se déclare dans la cuisine après le départ. Le temps est en pause. Ouvrez le dossier de quelqu'un, ou cliquez la case en feu, pour envoyer éteindre.",
        "graine": "parole",
    },
    "vide": {
        "nom": "Dépressurisation",
        "texte": "Une brèche ouvre la coque près de l'infirmerie.",
        "graine": "parole",
    },
    "medical": {
        "nom": "Gestion médicale",
        "texte": "Un membre d'équipage est blessé. Cet exercice commence après sa visite médicale : avec son consentement, le médecin vous a transmis un rapport. Ouvrez Équipage pour organiser la suite des soins.",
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
        "texte": "Après le départ, laissez passer une minute : un vaisseau coupe la trajectoire. Ce n'est pas le premier voyage canonique.",
        "graine": "parole",
    },
    "escorte": {
        "nom": "Qui est qui",
        "texte": "Laissez passer une minute. Un vaisseau coupe la trajectoire, un autre passait. Votre escorte est là ; les deux autres échos ne sont que des lettres : panneau Liaisons.",
        "graine": "parole",
    },
    "abordage": {
        "nom": "Abordage",
        "texte": "Laissez passer une minute. Un corsaire coupe la trajectoire ; s'il l'emporte, il peut revenir. Scénario d'essai, pas le premier voyage.",
        "graine": "parole",
    },
    "suite": {
        "nom": "Après le premier voyage",
        "texte": "La première mission est déjà rendue à la Lune. La carrière continue à quai.",
        "graine": "parole",
    },
    "monde": {
        "nom": "Monde connu et dépêches",
        "texte": "À quai sur Terre. Les nouvelles, le monde et les dépêches se lisent depuis l'onglet Monde connu.",
        "graine": "parole",
    },
}


def liste():
    premiere = MISSIONS[0]
    briefing = {cle: premiere[cle] for cle in ("titre", "de", "vers", "ordre")}
    return [{"id": k, **v, **({"briefing": briefing} if k == "commandement" else {})}
            for k, v in SCENARIOS.items()]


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
    if nom in ("commandement", "monde"):
        jeu.console.append(SCENARIOS[nom]["texte"])
        return
    if nom == "suite":
        _partir(c)
        Q.activer(c)
        for _ in range(24 * (c.mission["duree"] + 15)):   # la durée vient du vol, et la route apporte ses retards
            if c.etape():
                break
            Q.avancer(c, 60, Q.PAS_MAX)
        if not c.etape():
            raise Interdit("Le premier voyage n'a pas atteint sa décision.")
        c.choisir(1)
        while c.mission and c.etape():
            c.choisir(1)
        if c.mission:
            raise Interdit("La première mission n'est pas close.")
        jeu.console.append(SCENARIOS[nom]["texte"])
        return
    if nom in ("voyage", "repas", "panne", "incendie", "vide", "medical", "froid", "combat", "escorte", "abordage"):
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
        INF.marquer(c, nom_b, 3)
        INF.placer(c, Q.Plan(c))
        # État préparé de cet exercice seulement : une vraie visite précède
        # le rapport consenti. Les parties ordinaires ne reçoivent rien.
        medecin = next(n for n, f in c.equipage.items()
                       if f["specialite"] == "medecine" and n != nom_b)
        INF.soigner(c, medecin, nom_b, medicament=False)
        SA.consentir(c, nom_b, "commandement")
        rapport = MB.demander_rapport(c)
        c.noter(f"{rapport['source']} vous a transmis, avec son consentement, le rapport de {nom_b} après sa visite médicale.")
        c.noter(f"{nom_b} est blessé·e et doit être soigné·e.")
        jeu.evenements.append({"type": "blesse", "texte": f"{nom_b} est blessé·e ou malade.", "qui": nom_b, "case": None, "pause": True})
    elif nom in ("combat", "escorte", "abordage"):
        q = c.vie["quarts"]
        q["rencontre"] = ["corsaire" if nom == "abordage" else "chasseur", c.jour]
        if nom == "escorte":
            q["rencontre"].append({"allies": ("escorteur", "escorteur"), "neutres": ("marchand",), "su": "poursuivant"})
        jeu.evenements.append({"type": "combat", "texte": "Un vaisseau coupe notre trajectoire.", "qui": None, "case": None, "pause": True})
