"""La température de locaux voisins. Un local, une température ; watts, joules, mètres et degrés Celsius.

Chaque local s'approche de son équilibre selon une exponentielle : le calcul reste stable quel que soit le pas,
et coûte quelques opérations par paroi.
"""
from dataclasses import dataclass, field
from math import exp

STEFAN = 5.670374e-8
KELVIN = 273.15


@dataclass
class Local:
    capacite: float                 # J/K
    dehors: float = 0.0             # m² de paroi qui donne sur le vide
    voisins: dict = field(default_factory=dict)  # {clé du local voisin: W/K}


def perte(t, surface, emissivite, recu=0.0):
    """Watts rayonnés par une paroi extérieure. `recu` : flux moyen reçu du soleil, en W/m²."""
    return surface * emissivite * (STEFAN * max(1.0, t + KELVIN) ** 4 - recu)


def pas(locaux, temperatures, apports, dt, emissivite, recu=0.0, circuit=None):
    """(températures, chaleur prise par le circuit en J). `apports` : {local: W}.

    `circuit` : {"froid": °C du fluide, "consigne": °C, "debit": {local: W/K}, "reserve": W disponibles pour chauffer}.
    Il refroidit un local au-dessus de la consigne, et réchauffe les autres avec la chaleur dont il dispose.
    """
    consigne = circuit["consigne"] if circuit else 0.0
    libres = {}
    for k, l in locaux.items():
        t = temperatures[k]
        surface = 4 * l.dehors * emissivite * STEFAN * (t + KELVIN) ** 3   # la perte, linéarisée autour de t
        g = surface + sum(l.voisins.values())
        q = apports.get(k, 0.0) - perte(t, l.dehors, emissivite, recu) + sum(w * (temperatures[v] - t) for v, w in l.voisins.items())
        # Part du pas réellement parcourue vers l'équilibre.
        effet = (1 - exp(-g * dt / l.capacite)) / g if g > 0 else dt / l.capacite
        libres[k] = (t + q * effet, effet)
    if not circuit:
        return {k: t for k, (t, _) in libres.items()}, 0.0
    besoins = {}
    for k, (t, effet) in libres.items():
        debit = circuit["debit"].get(k, 0.0)
        if debit <= 0 or effet <= 0:
            continue
        voulu = (t - consigne) / effet                      # W à prendre pour finir le pas à la consigne
        if voulu > 0:
            besoins[k] = min(voulu, max(0.0, (t - circuit["froid"])) / (effet + 1 / debit))
        else:
            besoins[k] = max(voulu, -debit * 20.0)
    demande = -sum(w for w in besoins.values() if w < 0)
    part = min(1.0, max(0.0, circuit.get("reserve", 0.0)) / demande) if demande else 1.0
    r, pris = {}, 0.0
    for k, (t, effet) in libres.items():
        w = besoins.get(k, 0.0)
        w = w * part if w < 0 else w
        r[k] = t - w * effet
        pris += w * dt
    return r, pris


def regime(locaux, apports, emissivite, recu=0.0, circuit=None, depart=20.0, heures=24, dt=1800.0):
    """Températures après ce nombre d'heures, tout restant pareil."""
    t = dict.fromkeys(locaux, depart)
    for _ in range(int(heures * 3600 / dt)):
        t, _ = pas(locaux, t, apports, dt, emissivite, recu, circuit)
    return t
