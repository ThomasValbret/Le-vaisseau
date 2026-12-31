"""Politiques et échéances des pupitres du commandement du bord."""
from copy import deepcopy
from . import horloge as H, identifiants as IDS

CLE = 'decisions_pupitres'


def rattacher(c, modes, force, reflexion):
    """Les dictionnaires retournés sont les états du monde, pas des copies.

    La première installation ou une ancienne sauvegarde fournit les états
    connus. Un changement de commandant rend l'ancienne délégation caduque.
    Les décisions déjà exécutées dans le monde ne sont pas annulées.
    """
    nom = c.capitaine['nom']
    identifiant = IDS.personne(c)
    precedent = c.vie.get(CLE)
    if precedent is not None and identifiant is not None and precedent.get('capitaine_id') == identifiant:
        return precedent, False
    succession = precedent is not None
    if succession:
        c.vie.setdefault('archives_decisions_pupitres', []).append(deepcopy(precedent))
        modes = dict.fromkeys(modes, 'valider')
        force = {}
        reflexion = dict.fromkeys(modes, H.instant_du_pas(c))
    note = {'capitaine': nom, 'capitaine_id': identifiant, 'modes': dict(modes),
            'force': dict(force), 'reflexion': dict(reflexion), 'delegues': {}}
    c.vie[CLE] = note
    return note, succession
