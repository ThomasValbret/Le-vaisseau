"""Les moteurs des drones et des missiles : le même modèle que ceux des vaisseaux, à leur taille.

Une pièce qui dit « procede=propulseur_solide:poudre » ne porte ni poussée ni vitesse de jet écrites à la main : sa masse et
chantier/modeles_moteurs.py les donnent. « /ergols.hydrogene » fixe un composant de chantier/versions.py ; « @1 » prend un autre régime,
et « methane+trois_ergols » passe au second procédé dès que sa technologie est connue.
« vif=6 » : la même poudre taillée pour brûler six fois plus vite, donc pousser six fois plus fort, six fois moins longtemps.
Les technologies connues changent les composants, comme sur un vaisseau : le jet reste borné par l'énergie de la réaction.
"""
from functools import lru_cache
from itertools import product

from chantier import modeles_moteurs as MM
from chantier import versions as V

CRYOGENIQUES = ("hydrogene",)          # une option qui s'évapore : une pièce ne la prend que si elle la demande


def _lire(texte):
    texte, _, rang = texte.partition("@")
    texte, *fixes = texte.split("/")
    tuile, ids = texte.split(":")
    return tuile, ids.split("+"), dict(x.split(".") for x in fixes), int(rang or 0)


def besoins(texte):
    """Les technologies que les modèles de vaisseau demandent pour améliorer ce moteur."""
    tuile, ids, fixes, _ = _lire(texte)
    return {MM.PROCEDES[tuile][i].techno for i in ids[1:]} | {o.techno for i in ids for a, x in V.axes(tuile, i).items() if a not in fixes for k, o in x.items() if o.techno and k not in CRYOGENIQUES}


def regime(texte, tonnes, sues=(), vif=1):
    """{poussee (N), ejection (m/s), duree (s), kw} de cette pièce avec les meilleurs composants que ces technologies permettent."""
    return dict(_regime(texte, tonnes, frozenset(besoins(texte) & set(sues)), vif))


@lru_cache(maxsize=4096)
def _regime(texte, tonnes, sues, vif):
    tuile, ids, fixes, rang = _lire(texte)
    essais = []
    for i in ids:
        if i != ids[0] and MM.PROCEDES[tuile][i].techno not in sues:
            continue
        axes = V.axes(tuile, i)
        choix = [[fixes[a]] if a in fixes else [k for k, o in x.items() if (o.techno is None or o.techno in sues) and k not in CRYOGENIQUES] for a, x in axes.items()]
        essais += [r[min(rang, len(r) - 1)] for c in product(*choix) if (r := V.regimes(tuile, i, dict(zip(axes, c)), tonnes))]
    if not essais:
        raise ValueError(f"{texte} : à {tonnes:g} t, ce moteur ne marche pas.")
    # Un jet rapide d'abord ; la poussée départage. Un moteur électrique ou à fusion vaut par la puissance de son jet.
    r = max(essais, key=lambda x: (x.jet, x.ejection) if tuile not in ("propulseur_solide", "moteur_chimique") else (round(x.ejection, 3), x.poussee))
    return (("poussee", r.poussee * vif * 1000), ("ejection", r.ejection * 1000), ("duree", r.duree * 3600 / vif), ("kw", r.puissance * 1000 if r.source == "bord" else None))
