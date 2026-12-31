"""Vol individuel des drones construits après restitution du lecteur tactique.

La fiche existante de l'appareil est seule conservée. Le vol sans consigne de
retour reste balistique : il ne déclenche pas de mission offensive inventée.
"""
from math import sqrt
from . import horloge as H, registre_spatial as RS, capacites3d as CAP
from .spatial3d import add, sub, mul, norme, ZERO, C, G
from objets.atelier import Plan
from objets.catalogue import OBJETS, sues
from objets.drones import IA_SEULE
from objets import effort as E, tenue as T


def memoriser(c, d, p, v, mission, cible=None):
    """Échantillon SI de l'appareil réellement animé par le lecteur actif."""
    d.update(position=list(p), vitesse=list(v), instant_vol=H.instant_du_pas(c),
             mission=mission, cible=cible, coque_vol=c.vie.get('generation_coque', 0))
    if mission == 'bord':
        bord = RS.etat_cible(c, 'bord', H.instant_du_pas(c))
        if bord is not None:
            d['piste_retour'] = dict(p=list(bord[0]), v=list(bord[1]), instant=H.instant_du_pas(c))
    else:
        d.pop('piste_retour', None)


def ancre(d):
    return d.get('position') is not None and d.get('vitesse') is not None and 'instant_vol' in d


def detacher(d):
    """Aucun ordre de vol supplémentaire au seul retrait de la vue."""
    if d.get('statut') != 'déployé' or not ancre(d):
        return False
    d['vol_autonome'] = True
    return True


def position(c, d, instant=None):
    if not ancre(d):
        return None
    t = H.instant_du_pas(c) if instant is None else instant
    return RS.etat_a(c, {'p': d['position'], 'v': d['vitesse'], 'instant': d['instant_vol']}, t)


def actifs(c):
    return [d for d in c.vie.get('drones', {}).values() if d.get('vol_autonome') and d.get('statut') == 'déployé' and ancre(d)]


def retour_possible(c, d):
    return (d.get('mission') == 'bord' and d.get('piste_retour') is not None
            and d.get('coque_vol') == c.vie.get('generation_coque', 0))


def pas_detail(c):
    # Même sans poussée, un rendez-vous reste possible sur l'élan acquis.
    return any(d.get('rappel_radio') for d in c.vie.get('drones', {}).values()) or any(
               retour_possible(c, d) and (d.get('reserve', 0) > 0 or _hangar(c, d))
               for d in actifs(c))


def _hangar(c, d):
    sim = getattr(c, 'bord3d', None)
    if sim is None:
        return False
    return any(m.uid == d.get('hangar') and m.capable and CAP.porte(m.fiche, 'drones', m.objet.type, ('hangar',))
               for m in sim.machines.values())


def ordonner_retour(c, ident):
    """Émet un rappel. Le terminal ne connaît ni sa réception ni son résultat."""
    from . import branle_bas as BR, operateurs as OP, quarts as Q

    drone = c.vie.get('drones', {}).get(ident)
    if drone is None:
        raise ValueError('Cet appareil ne figure pas dans le registre du bord.')
    chef = c.capitaine['nom']
    operateur = BR.occupants(c).get('electronique')
    sim = getattr(c, 'bord3d', None)
    if not (sim and any(m.capable and m.objet.type == 'transmissions' for m in sim.machines.values())):
        raise ValueError('Le bord ne dispose pas de transmissions en service.')
    if not OP.capacite(c, chef) or not operateur or not OP.capacite(c, operateur) or Q.canal(c, operateur)[1] != 0:
        raise ValueError('Il faut joindre le veilleur effectivement en poste pour émettre.')
    if not drone.get('rappel_radio'):
        t = H.instant(c)
        p, v = RS.etat_cible(c, 'bord', t)
        portee = OBJETS['poste_radio'].ameliorees(sues(c.bord))['portee'] * 1000
        drone['rappel_radio'] = {'instant': t, 'p': list(p), 'v': list(v), 'portee': portee,
                                 'coque': c.vie.get('generation_coque', 0), 'auteur': chef,
                                 'emetteur': operateur}
    return f'Rappel radio de {ident}. La réception reste à confirmer.'


def _recevoir_rappel(d, t):
    message = d.get('rappel_radio')
    if not message or t <= message['instant']:
        return
    rayon = C * (t - message['instant'])
    if d.get('vol_autonome') and d.get('statut') == 'déployé' and ancre(d):
        if norme(sub(d['position'], message['p'])) <= min(rayon, message['portee']):
            d.pop('rappel_radio')
            try:
                plan = Plan.importer(d['plan'])
                radio = any(p['id'] == 'liaison_radio' for p in plan.actives) and plan.drone().total['energie'] > 0
            except (ValueError, KeyError, TypeError):
                return
            if message['coque'] == d.get('coque_vol') and radio:
                d.update(mission='bord', cible=None,
                         piste_retour={k: message[k] for k in ('instant', 'p', 'v')},
                         ordre_recu={'ordre': 'retour', 'instant': t, 'auteur': message['auteur'],
                                     'emetteur': message['emetteur'], 'emis': message['instant']})
            return
    if rayon >= message['portee']:
        d.pop('rappel_radio')


def _retour(c, d, t):
    """Le retour vise la dernière piste reçue, jamais la position cachée.

    Capture finale selon la convention de proximité du moteur historique.
    Les contraintes d'amarrage détaillées restent à raccorder.
    """
    if not retour_possible(c, d):
        return ZERO
    try:
        plan = Plan.importer(d['plan'])
        drone = plan.drone()
    except (ValueError, KeyError, TypeError):
        return ZERO
    if drone.ia < IA_SEULE:
        return ZERO
    a = max(0., E.permise(T.tenues(plan), drone.acceleration) * G)
    reserve = max(0., d['reserve'] * 1000.)
    p, v = RS.etat_a(c, d['piste_retour'], t)
    dx, dv = sub(p, d['position']), sub(v, d['vitesse'])
    loin = norme(dx)
    voulu = mul(dx, min(sqrt(a * loin), reserve / 2.) / loin) if loin else ZERO
    correction = add(voulu, dv)
    n = norme(correction)
    dv_ = min(a, reserve, n)
    return mul(correction, dv_ / n) if n else ZERO


def _capturer(c, d, t):
    # La vraie coque sert exclusivement à la vérification physique finale.
    # Un point sur la piste sans vaisseau réel ne permet pas de rentrer.
    if not retour_possible(c, d) or not _hangar(c, d):
        return
    p, v = RS.etat_a(c, d['piste_retour'], t)
    if norme(sub(p, d['position'])) >= 500 or norme(sub(v, d['vitesse'])) >= 50.:
        return
    bord = RS.etat_cible(c, 'bord', t)
    if bord and norme(sub(bord[0], d['position'])) < 500 and norme(sub(bord[1], d['vitesse'])) < 50.:
        d.update(statut='bord', vol_autonome=False, mission='bord', cible=None,
                 position=list(bord[0]), vitesse=list(bord[1]), instant_vol=t)


def avancer(c):
    """Seul le calendrier appelle ce service, même pendant une autre rencontre."""
    t = H.instant_du_pas(c)
    for d in actifs(c):
        dt = t - d['instant_vol']
        if dt <= 0:
            continue
        # Un ancien saut abstrait ne fabrique pas des ordres au passé.
        if dt == 1 and retour_possible(c, d) and d.get('reserve', 0) > 0:
            poussee = _retour(c, d, d['instant_vol'])
            p, v = RS.pas(d['position'], d['vitesse'], poussee, dt)
            d['reserve'] = max(0., d['reserve'] - norme(poussee) / 1000.)
        else:
            p, v = position(c, d, t)
        d.update(position=list(p), vitesse=list(v), instant_vol=t)
        if dt == 1:
            _capturer(c, d, t)
    for d in c.vie.get('drones', {}).values():
        _recevoir_rappel(d, t)
