"""Vol individuel des drones construits après restitution du lecteur tactique.

La fiche existante de l'appareil est seule conservée. Le vol sans consigne de
retour reste balistique : il ne déclenche pas de mission offensive inventée.
"""
from math import sqrt
from . import horloge as H, registre_spatial as RS, capacites3d as CAP
from .spatial3d import add, sub, mul, norme, ZERO, G
from objets.atelier import Plan
from .liaisons import etat_onde_radio, portee_radio
from objets.drones import IA_SEULE
from objets import effort as E, tenue as T


def hangars(c):
    """Les équipements conservés à bord. La capacité se vérifie au geste."""
    return [m for m in c.bord3d.machines.values() if m.objet.etat >= 300
            and CAP.porte(m.fiche, "drones", m.objet.type, ("hangar",))]


def _attribuer(c, brut, pris):
    # Une ancienne sauvegarde peut ne pas avoir conservé la séquence.
    n = int(c.vie.get("drone_seq") or 0) + 1
    while f"dr-{n}" in pris:
        n += 1
    c.vie["drone_seq"] = n
    brut["id"] = f"dr-{n}"


def preparer(c):
    """Raccorder les plans historiques au registre sans refaire un appareil connu."""
    atelier = c.vie["quarts"].setdefault("atelier", {"plans": {}, "drones": []})
    plans = atelier.get("drones", [])
    registre = c.vie.setdefault("drones", {})
    pris = set(registre) | {str(p["id"]) for p in plans if p.get("id")}
    logements = hangars(c) if plans else []
    for i, brut in enumerate(plans):
        if not brut.get("id"):
            _attribuer(c, brut, pris)
        uid = str(brut["id"])
        if uid in registre:
            fiche = registre[uid]
            if fiche.get("statut") == "bord":
                # JSON a séparé les deux références. Le registre fait foi.
                plan = fiche.get("plan", brut)
                if isinstance(plan, dict) and plan.get("id", uid) == uid:
                    plan["id"] = uid
                    fiche["plan"] = plans[i] = plan
            continue
        plan = Plan.importer(brut)
        try:
            reserve = float(plan.drone().reserve)
        except (ValueError, AttributeError):
            reserve = 0.0
        hangar = logements[i % len(logements)].uid if logements else None
        registre[uid] = dict(id=uid, plan=brut, hangar=hangar, statut="bord",
                             reserve=reserve, coups={}, travail=0.0,
                             position=None, vitesse=None, mission=None)


def a_bord(d, generation):
    return (d.get("statut") == "bord" and not d.get("vol_autonome")
            and d.get("coque_vol", generation) == generation)


def au_port(c, uid=None, n=None):
    """Résoudre une seule fiche sans modifier ni la commande ni les inventaires."""
    from . import commandement as COM, detours as DT
    from .vaisseau import Interdit

    if not COM.titulaire_peut_agir(c):
        raise Interdit("Le commandement est indisponible.")
    if DT.port_amarrage(c) is None:
        raise Interdit("Le vaisseau doit être amarré à un port.")
    plans = c.vie["quarts"].get("atelier", {}).get("drones", [])
    if n is not None:
        if type(n) is not int or not 0 <= n < len(plans):
            raise Interdit("Ce drone n'est pas au hangar.")
        if uid is None:
            uid = plans[n].get("id")
    if not isinstance(uid, str) or not uid:
        raise Interdit("Il faut désigner un appareil.")
    indices = [i for i, p in enumerate(plans) if p.get("id") == uid]
    if len(indices) != 1 or (n is not None and n != indices[0]):
        raise Interdit("L'appareil ne correspond plus à la place indiquée.")
    d = c.vie.get("drones", {}).get(uid)
    if not d or d.get("id") != uid or not a_bord(d, c.vie.get("generation_coque", 0)):
        raise Interdit("Ce drone n'est pas disponible à bord.")
    # L'atelier du port peut recevoir un appareil du bord historique sans
    # affectation 3D ni vol. Cela ne lui crée aucune capacité de lancement.
    if (d.get("hangar") is not None or "coque_vol" in d) and not _hangar(c, d):
        raise Interdit("Le hangar de ce drone est indisponible.")
    return d, indices[0], lire_plan(d.get("plan"), uid)


def lire_plan(brut, uid):
    """Même validation à l'affichage du devis et à l'exécution."""
    from .vaisseau import Interdit
    try:
        if brut.get("id", uid) != uid:
            raise ValueError
        plan = Plan.importer(brut)
        if any(not 0 <= p["etat"] <= 1000 for p in plan.pieces):
            raise ValueError
        plan.exporter()  # Vérifier aussi les références des pièces avant le devis.
    except (KeyError, TypeError, AttributeError, ValueError) as e:
        raise Interdit("Plan de l'appareil illisible.") from e
    return plan


def _reparer(plan):
    """Travailler sur le plan importé, jamais directement sur la fiche."""
    abime = any(p["etat"] != 1000 for p in plan.pieces)
    for piece in plan.pieces:
        piece["etat"] = 1000
    return abime


def _entretien(d, plan):
    abime = _reparer(plan)
    reserve = float(plan.drone().reserve)
    depenses = d.get("coups") or {}
    if any(type(n) is not int or n < 0 for n in depenses.values()):
        raise ValueError("Décompte des tirs invalide.")
    coups = sum(depenses.values())
    besoin = 1 + coups if abime or coups or d["reserve"] < reserve else 0
    return besoin, reserve


def devis_entretien(c, uid, n):
    """Coût en composants, zéro si prêt, aucun devis si l'intervention est impossible."""
    try:
        d, _, plan = au_port(c, uid, n)
        return _entretien(d, plan)[0]
    except (ValueError, KeyError, TypeError, AttributeError):
        return None


def remettre_en_etat(c, d, indice, plan, *, ravitailler=False):
    """Un plan réalisé, deux prestations. Préparer l'effet avant tout débit."""
    from . import objets_bord as OB
    from .vaisseau import Interdit

    if ravitailler:
        besoin, reserve = _entretien(d, plan)
        if not besoin:
            raise Interdit("Cet appareil est déjà en état et ravitaillé.")
        engages = c.vie["quarts"].get("prelevements3d", {}).get("composants", 0)
        if OB.nombre(c, "composants") - engages < besoin:
            raise Interdit("Il faut des composants pour entretenir ce drone.")
    else:
        _reparer(plan)
    brut = plan.exporter()
    brut["id"] = d["id"]
    if ravitailler:
        c.bord3d.prendre("composants", besoin)
        d.update(coups={}, reserve=reserve, travail=0.0)
    d["plan"] = c.vie["quarts"]["atelier"]["drones"][indice] = brut
    return d


def entretenir(c, uid, n=None):
    """Entretien complet payé en composants, sur l'appareil récupéré."""
    from .vaisseau import Interdit
    if not uid:
        raise Interdit("Il faut désigner un appareil.")
    return remettre_en_etat(c, *au_port(c, uid, n), ravitailler=True)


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
    # Après la capture, le dernier échantillon de vol reste daté. Le drone
    # embarqué suit la coque au lieu de poursuivre une trajectoire balistique.
    if t >= d['instant_vol'] and a_bord(d, c.vie.get('generation_coque', 0)):
        return RS.etat_cible(c, 'bord', t)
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
    portee = portee_radio(c)
    if not portee:
        raise ValueError('Le bord ne dispose pas de transmissions en service.')
    if not OP.capacite(c, chef) or not operateur or not OP.capacite(c, operateur) or Q.canal(c, operateur)[1] != 0:
        raise ValueError('Il faut joindre le veilleur effectivement en poste pour émettre.')
    if not drone.get('rappel_radio'):
        t = H.instant(c)
        p, v = RS.etat_cible(c, 'bord', t)
        drone['rappel_radio'] = {'instant': t, 'p': list(p), 'v': list(v), 'portee': portee,
                                 'coque': c.vie.get('generation_coque', 0), 'auteur': chef,
                                 'emetteur': operateur}
    return f'Rappel radio de {ident}. La réception reste à confirmer.'


def _recevoir_rappel(d, t):
    message = d.get('rappel_radio')
    if not message:
        return
    position = d['position'] if d.get('vol_autonome') and d.get('statut') == 'déployé' and ancre(d) else None
    reception = etat_onde_radio(message, position, t)
    if reception == 'en vol':
        return
    d.pop('rappel_radio')
    if reception != 'reçue' or message['coque'] != d.get('coque_vol'):
        return
    try:
        plan = Plan.importer(d['plan'])
        radio = any(p['id'] == 'liaison_radio' for p in plan.actives) and plan.drone().total['energie'] > 0
    except (ValueError, KeyError, TypeError):
        return
    if radio:
        d.update(mission='bord', cible=None,
                 piste_retour={k: message[k] for k in ('instant', 'p', 'v')},
                 ordre_recu={'ordre': 'retour', 'instant': t, 'auteur': message['auteur'],
                             'emetteur': message['emetteur'], 'emis': message['instant']})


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
