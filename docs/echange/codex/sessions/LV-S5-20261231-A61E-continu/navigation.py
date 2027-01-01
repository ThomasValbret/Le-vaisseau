"""Une route complémentaire par type avec Jeu et quarts, hors des cinq types déjà couverts.
L'offre est sélectionnée dans le générateur, dans un contexte préparé avant départ.
À partir du chargement, seules des commandes ordinaires de Jeu sont utilisées."""

import json
import os
import sys
import tempfile
import time
import traceback
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from vaisseau.jeu import Jeu

from issues import Carriere, H, O, T, coque, depot, etat


def preparer(k):
    t = T.TYPES[k]
    lieu = O.ORGS[t["client"]].lieu if "quete" in t else "Terre"

    def eligible(g):
        def h(tag):
            return H.tirage(g, "offre", lieu, 1, k, tag)

        return (
            not h("cadre") % 2
            and h("habitat") % 2
            and not h("rare") % t.get("rare", 1)
            and T.ECARTS[h("niveau") % len(T.ECARTS)] <= 0
        )

    g = next(str(i) for i in range(500) if eligible(str(i)))
    c = Carriere(g)
    c.rang, c.credits, c.lieu = 3, 50000, lieu
    if "quete" in t:
        c.contacts[t["client"]] = t["contact"]
    cl = T._clients(c, t)[0]
    modele = {
        "sommet": "casques",
        "assaut": "fregate",
        "ligne": "patrouilleur",
        "piraterie": "patrouilleur",
    }.get(k, "aviso")
    if k == "sommet" and os.getenv("S5_VEDETTE") == "1":
        modele = "vedette"
    coque(c, modele)
    ports = [v for v in T.A.ouverts(c) if v != c.lieu] if lieu != "Terre" else ["Lune"]
    permis = []
    for v in ports:
        m = T._offre(c, k, cl, ports=[v])
        if not T.obstacles(c, m):
            permis.append(m)
    assert permis, (lieu, ports, k, T.obstacles(c, m))
    c.choisie = min(permis, key=c.trajet)
    return c
