"""Caractéristiques réalisées d'une munition, séparées de son dessin modifiable.

Un modèle de catalogue peut évoluer. Une munition déjà partie ne change pas
à distance : sa fiche sérialisable tient les caractéristiques de cet exemplaire.
Les dictionnaires de modèle ne servent qu'à la construction (ou aux anciennes
sauvegardes dépourvues de ces caractéristiques).
"""
from copy import deepcopy
from dataclasses import asdict


def figer(cle):
    from vaisseau.arsenal import MISSILES
    from objets.catalogue import OBJETS
    try:
        m = MISSILES[cle]
    except KeyError:
        raise ValueError(f"Caractéristiques absentes pour la munition en vol {cle} ; impossible de les reconstituer.") from None
    f = deepcopy({k: v for k, v in m.items() if k != "objet"})
    o = m.get("objet") or OBJETS.get(cle)
    if o is not None:
        f["capteur"] = asdict(getattr(o, "objet", o))
    return f


def caracteristiques(etat, cle):
    # Compatibilité explicite des anciennes salves : pas de création d'objet,
    # pas d'inscription dans un catalogue global à la lecture.
    if "modeles" not in etat:
        return figer(cle)
    try:
        return etat["modeles"][cle]
    except KeyError:
        raise ValueError(f"Fiche de munition incomplète : {cle}.") from None


def capteur(fiche):
    from objets.catalogue import Objet
    return Objet(**fiche["capteur"]) if "capteur" in fiche else None
