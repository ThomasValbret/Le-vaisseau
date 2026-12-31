"""Mesure de proximité des chercheurs réalisés dans une salve du monde."""
from math import sqrt

from objets import detection as D
from societe import coques, guet

from . import charges_vol as CV, pistes_spatiales as PS, registre_spatial as RS
from .histoire import tirage
from .spatial3d import norme, sub

SOURCE = 'chercheur embarqué'


def signature(c, ident):
    if ident == 'bord':
        from . import impacts as I
        vol = getattr(getattr(c, 'bord3d', None), 'vol', None)
        return D.signature({'taille': 2 * I.rayon(c.vaisseau),
                            'poussee': min(100, 10 * norme(vol.acceleration)) if vol else 0,
                            'reacteur': bool(c.vaisseau.nombre('reacteur'))})
    navire = RS.navire_cible(c, ident)
    coque = c.societe.get('coques', {}).get(navire.get('coque')) if navire else None
    if coque is None or coque.get('fin'):
        return None
    discret = coques.axe(coque, 'discretion') >= 50
    eclaire = guet.eclaire(coque)
    return D.signature({'taille': D.TAILLE * sqrt(coque['taille']), 'profil': discret,
                        'radiateurs': 'orientes' if discret else 'sortis',
                        'actif': eclaire, 'emet': 600 if eclaire else 0})


def chercher(c, fiche, s, etat_cible):
    """Deux retours instrumentaux avant de remplacer la vitesse embarquée.

    La salve agrégée suit un seul écho. Le modèle actuel échantillonne la
    signature associée au contact déjà désigné dans le programme de vol.
    """
    if not etat_cible or s.regime == 'froid' or s.reserve <= 0 or s._attente_allumage():
        return
    t = fiche['instant']
    piste = fiche.get('piste')
    if not piste or piste['instant'] > t:
        return
    mesure = piste if piste.get('source') == SOURCE else fiche.get('echo_chercheur')
    if mesure and mesure['instant'] >= t:
        return
    yeux = [o for k in dict.fromkeys(s.vivants) if (o := CV.capteur(s.munition(k))) is not None]
    if not yeux:
        return
    cible = RS.cible_projectile(fiche)
    sig = signature(c, cible)
    if sig is None:
        return
    position = etat_cible[0]
    dist = norme(sub(fiche['p'], position))
    chance = max(D.chance_impact(o, sig, distance=dist / 1000) for o in yeux)
    if tirage(c.graine, 'chercheur', s.id, t) % 1000 >= chance:
        return
    mesure = PS.mesurer(c.graine, s.id, cible, t, position, dist, chance, SOURCE, mesure)
    if mesure['v'] is None:
        fiche['echo_chercheur'] = mesure
        return
    fiche.pop('echo_chercheur', None)
    fiche['piste'] = mesure
    return True
