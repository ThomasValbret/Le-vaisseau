"""Un même équipement existe en plusieurs montages, à des prix différents, selon la pesanteur qu'il doit supporter.

Les règles du bord disent dans quel régime se trouve une pièce ; ce module dit quel montage y fonctionne et ce qu'il coûte.
La paroi où il est fixé est à part (tuiles[].face dans le plan).
"""

from dataclasses import dataclass

# poussee : un sol face aux moteurs, jusqu'à 1,5 g. faible : on flotte presque, mais le sol garde un sens. forte : au-delà de 1,5 g.
REGIMES = ("poussee", "faible", "forte", "apesanteur", "tambour")


@dataclass(frozen=True)
class Configuration:
    id: str
    nom: str
    regimes: tuple
    prix: float            # multiplicateur du prix de l'objet
    masse: float           # multiplicateur de sa masse
    techno: str | None     # ce qu'il faut savoir pour la faire
    charge: float          # g qu'il supporte sans dommage
    oriente: bool = False  # fonctionne dans toutes les directions : le bas peut changer


CONFIGURATIONS = {c.id: c for c in (
    Configuration("fixe", "Posé et vissé", ("poussee", "tambour"), 1.0, 1.0, None, 1.5),
    Configuration("sanglee", "Sanglé et fermé", ("poussee", "faible", "apesanteur", "tambour"), 1.25, 1.1, "sangles_poches", 1.5),
    Configuration("renforcee", "Renforcé pour les fortes poussées", ("poussee", "forte", "tambour"), 1.6, 1.5, "cadre_poussee", 6.0),
    Configuration("cardan", "Monté sur cardan", ("poussee", "faible", "apesanteur", "tambour"), 1.8, 1.3, "mobilier_cardan", 1.5, True),
    Configuration("integrale", "Pour toutes les pesanteurs", REGIMES, 2.8, 1.7, "mobilier_integral", 8.0, True),
)}


def fonctionne(config, regime, bas_change=False):
    """Cet équipement marche-t-il dans ce régime ? bas_change : le sol n'est plus du côté prévu."""
    c = CONFIGURATIONS[config]
    return regime in c.regimes and (not bas_change or c.oriente or regime == "apesanteur")


def disponibles(sues):
    """Les montages que ces technologies permettent, du moins cher au plus cher."""
    return sorted((k for k, c in CONFIGURATIONS.items() if c.techno is None or c.techno in sues), key=lambda k: CONFIGURATIONS[k].prix)


def moins_chere(regimes, sues):
    """Le montage le moins cher qui marche dans tous ces régimes, ou None."""
    return next((k for k in disponibles(sues) if all(r in CONFIGURATIONS[k].regimes for r in regimes)), None)


def prix(base, config):
    return round(base * CONFIGURATIONS[config].prix)


def masse(base, config):
    return base * CONFIGURATIONS[config].masse
