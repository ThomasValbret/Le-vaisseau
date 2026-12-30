"""Politiques et échéances des pupitres, appartenant au commandement du bord.

Les propositions qui portent encore des identifiants locaux de contact ne
sont pas migrées ici. Aucun ordre exécuté n'est rejoué lors d'un raccord.
"""
from copy import deepcopy

CLE = 'decisions_pupitres'


def rattacher(c, modes, force, reflexion):
    """Les dictionnaires retournés sont les états du monde, pas des copies.

    La première installation ou une ancienne sauvegarde fournit les états
    connus. Un changement de commandant rend l'ancienne délégation caduque.
    Les décisions déjà exécutées dans le monde ne sont pas annulées.
    """
    nom = c.capitaine['nom']
    precedent = c.vie.get(CLE)
    if precedent is not None and precedent['capitaine'] == nom:
        return precedent, False
    succession = precedent is not None
    if succession:
        c.vie.setdefault('archives_decisions_pupitres', []).append(deepcopy(precedent))
        modes = dict.fromkeys(modes, 'valider')
        force = {}
        from . import horloge as H
        reflexion = dict.fromkeys(modes, H.instant_du_pas(c))
    note = {'capitaine': nom, 'modes': dict(modes), 'force': dict(force), 'reflexion': dict(reflexion)}
    c.vie[CLE] = note
    return note, succession
