"""Suites explicites des interactions spatiales, sans pile de fil à conserver.

La vue peut se fermer et la partie être sauvegardée pendant le calcul. La suite
ne rejoue ni le départ, ni le tir, ni la création des acteurs. Les abordages
historiques restent un chemin distinct, encore non sérialisable.
"""
from copy import deepcopy
from chantier.vaisseau import Interdit

TYPES = frozenset(('rencontre', 'attaque', 'objectif'))


def verifier_suite(suite):
    if not isinstance(suite, dict) or suite.get('type') not in TYPES:
        raise ValueError('continuation inconnue')
    if suite['type'] == 'rencontre':
        if not isinstance(suite.get('adversaire'), (str, dict)) or not isinstance(suite.get('lui'), dict):
            raise ValueError('rencontre invalide')
    elif suite['type'] == 'attaque':
        if (not isinstance(suite.get('coque'), str) or not isinstance(suite.get('contact'), dict)
                or any(type(suite.get(k)) is not bool for k in ('ami', 'connu', 'ennemi'))):
            raise ValueError('attaque invalide')
    elif (not isinstance(suite.get('ligne'), str) or type(suite.get('etape')) is not int
          or type(suite.get('choix')) is not int or not isinstance(suite.get('texte'), str)
          or not isinstance(suite.get('mission'), str)):
        raise ValueError('objectif invalide')


class LecteurContinu:
    """Adaptateur du contrôleur : suspendre signifie enregistrer une suite."""
    def __init__(self, jeu):
        self.jeu = jeu

    def bataille(self, b):
        raise Interdit('Cette interaction ne déclare pas encore sa continuation.')

    def __call__(self, invite=''):
        raise Interdit('Ce dialogue exige encore le lecteur historique.')

    def suspendre(self, b, suite):
        verifier_suite(suite)
        c = self.jeu.c
        if getattr(c, 'activite_spatiale', None):
            raise Interdit('Une interaction spatiale attend déjà sa continuation.')
        c.activite_spatiale = {'calcul': b, 'suite': deepcopy(suite)}
        self.jeu.b = b


def commande_directe(c, ligne):
    """Les chemins encore bloquants restent explicitement au lecteur ancien."""
    from .campagne import objectif, SCENES
    if ligne.split()[:1] == ['manoeuvres']:
        return False
    choix = objectif(c, ligne)
    return not choix or choix['combat'] not in (*SCENES, 'assaut')


def contexte(c, suite):
    """Retrouver la décision initiale, pas une nouvelle autorisation de tirer."""
    verifier_suite(suite)
    if suite['type'] != 'objectif':
        return None
    if not c.mission or c.mission['etape'] != suite['etape'] or c.mission['contenu']['id'] != suite['mission']:
        raise Interdit('La mission a changé ; le choix initial ne peut plus être appliqué.')
    etape = c.etape()
    if etape is None or not 0 <= suite['choix'] < len(etape['choix']):
        raise Interdit('L’étape initiale n’est plus disponible.')
    choix = etape['choix'][suite['choix']]
    if (choix['texte'] != suite['texte'] or 'combat' not in choix
            or choix.get('si') not in (None, *c.drapeaux)):
        raise Interdit('Le choix initial a déjà été traité ou remplacé.')
    # Une tourelle détruite ne rend pas rétroactivement impossible la décision
    # prise avec elle. Le coût et les conditions du départ ne sont pas rejoués.
    return choix


def reprendre(c, b, suite, lire, ecrire):
    from . import campagne as CP
    choix = contexte(c, suite)
    if not b.fin:
        raise Interdit('Le calcul spatial est encore actif.')
    ecrire('\nCE QUI RESTE\n  ' + '\n  '.join(CP.appliquer(c, b)) + '\n')
    if suite['type'] == 'rencontre':
        CP._suite_rencontre(c, b, suite['adversaire'], suite['lui'], lire, ecrire)
    elif suite['type'] == 'attaque':
        CP._suite_attaque(c, suite['coque'], suite['contact'], suite['ami'], suite['connu'], suite['ennemi'])
    else:
        CP.conclure(choix, b, c.mission['contenu']['niveau'])
        indice = next(i for i, (x, _) in enumerate(c.choix(), 1) if x is choix)
        _, texte, _ = CP.executer(c, str(indice))
        ecrire(texte)
