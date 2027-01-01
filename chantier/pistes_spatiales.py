"""Pistes acquises par un observateur, indépendantes de la vue tactique.

Les positions sont des mesures, non des références sur l'état physique.
Une première mesure ne fournit pas de vitesse. La qualité est celle de la
fusion des capteurs déjà calculée par le jeu, sur 1000. Les marges ci-dessous
sont des réglages de simulation, non des performances d'appareils réels.
"""
from copy import deepcopy
from math import isfinite, sqrt
from . import horloge as H
from .histoire import tirage
from .spatial3d import add, sub, mul, norme


def lire(c, observateur, cible):
    p = c.societe.get('pistes_spatiales', {}).get(observateur, {}).get(cible)
    return deepcopy(p) if p else None


def relever(c, observateur, cible, position, distance, qualite, source):
    """Le capteur a acquis un signal : produire une mesure datée et bornée.

    Le moteur fournit le signal physique ; seul le résultat bruité entre dans
    la piste. Plusieurs acquisitions à la même date ne fabriquent pas de dv.
    """
    t = H.instant_du_pas(c)
    ancienne = lire(c, observateur, cible)
    p = mesurer(c.graine, observateur, cible, t, position, distance, qualite, source, ancienne)
    c.societe.setdefault('pistes_spatiales', {}).setdefault(observateur, {})[cible] = p
    return deepcopy(p)


def mesurer(graine, observateur, cible, t, position, distance, qualite, source, ancienne=None):
    """Traitement d'un signal déjà acquis, utilisable par un instrument embarqué."""
    if observateur == cible or not observateur or not cible or not source:
        raise ValueError('Observation sans identité ni provenance.')
    if len(position) != 3 or not all(isfinite(x) for x in position) or not isfinite(distance) or distance < 0:
        raise ValueError('Observation spatiale invalide.')
    qualite = max(0, min(1000, int(qualite)))
    if ancienne and ancienne['instant'] >= t:
        return ancienne
    # Réglage volontairement grossier, exprimé en mètres dans ce jeu.
    marge = max(1., distance * (1000 - qualite) / 1000 * .0001)
    erreur = tuple(marge / sqrt(3) * (2 * (tirage(graine, 'piste', observateur, cible, t, i) % 10001) / 10000 - 1) for i in range(3))
    mesure = add(position, erreur)
    dt = t - ancienne['instant'] if ancienne else 0
    v = mul(sub(mesure, ancienne['p']), 1 / dt) if dt else None
    return {'p': list(mesure), 'v': list(v) if v is not None else None, 'instant': t,
            'marge': marge, 'marge_v': (marge + ancienne['marge']) / dt if dt else None,
            'qualite': qualite, 'source': source, 'mesures': ancienne['mesures'] + 1 if ancienne else 1}


def estimer(c, observateur, cible, instant=None):
    """Projection de la dernière mesure, avec son âge et une marge croissante."""
    p = lire(c, observateur, cible)
    if p is None:
        return None
    t = H.instant_du_pas(c) if instant is None else instant
    dt = max(0, t - p['instant'])
    p['age'] = dt
    p['mesure_instant'] = p['instant']
    if p['v'] is not None:
        p['p'] = list(add(p['p'], mul(p['v'], dt)))
        p['marge'] += p['marge_v'] * dt
    p['instant'] = t
    return p
