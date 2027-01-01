"""Cartographie d'issues sur Carriere au jour. Ce banc ne qualifie ni la navigation en quarts ni une victoire tactique.
En mode port, on accepte une offre produite au port. En mode cible, on fixe un type, un cadre et une destination
dans le générateur réel. Les ajustements d'effectif et de grade précèdent la mission, jamais le choix.
Les embranchements de combat sont conservés comme dépendances, jamais remplacés par un choc forfaitaire."""

import itertools
import json
import sys
import time
import traceback
from concurrent.futures import ProcessPoolExecutor
from copy import deepcopy
from pathlib import Path

from chantier import contenu as C
from chantier import conversions as CV
from chantier import flotte as F
from chantier import histoire as H
from chantier import travaux as T
from chantier.carriere import Carriere
from societe import catalogue as O
from vaisseau.campagne import objectif

racine = Path(__file__).parent


def depot(mode):
    return racine / ("resultats-" + mode)


def versions():
    for k, t in T.TYPES.items():
        yield k, 0, t
        if k in CV.AUTRE:
            yield (
                k,
                1,
                CV.version(
                    k, t, "habitat" if CV.CADRE[k] == "vaisseau" else "vaisseau"
                ),
            )


def table(t):
    return [t["choix"], *(l for _, l in t.get("suites", ()))]


def chemins(t):
    return list(itertools.product(*[range(1, len(q) + 1) for q in table(t)]))


def reprendre(c):
    return Carriere.importer(json.loads(json.dumps(c.exporter())))


def etat(c, cl):
    return dict(
        jour=c.jour,
        lieu=c.lieu,
        credits=c.credits,
        dette=c.dette,
        service=c.service,
        acte=c.acte,
        courriers=c.courriers,
        contact=T.contact(c, cl),
        relations=c.relations.copy(),
        echelon=c.echelon,
        eclats=c.eclats,
        confiance={n: p["confiance"] for n, p in c.equipage.items()},
        quetes=list(c.quetes),
        drapeaux=list(c.drapeaux),
        flotte=[[q["modele"], q["lieu"], q["coque_bord"]] for q in c.quais],
        coque=sum(1000 - t["etat"] for _, t in c.vaisseau.tuiles()),
        journal=len(c.journal),
    )


def coque(c, m):
    F.ranger(c, m, F.composer(m), "attribue")
    F.embarquer(c, m)
    renforcer(c, F.equipage_minimal(c))


def renforcer(c, n):
    while c.personnes() < n:
        if c.places() == 0:
            c.recrues = 0
        assert c.places()
        c.recruter("machines", min(c.places(), n - c.personnes()))
