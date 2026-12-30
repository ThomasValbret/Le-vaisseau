"""Tirs directs du jeu, dans le registre spatial commun.

L'émission fixe un trajet selon la piste acquise, jamais un succès futur.
Rayons et obus utilisent le catalogue de jeu existant. L'enveloppe sphérique
reste le modèle réduit de collision tant que l'attitude des tiers est absente.
Pas de contrôleur de combat nécessaire pour faire vivre ou résoudre un tir.
"""
from copy import deepcopy
from math import isfinite
from . import horloge as H, registre_spatial as RS, impacts as I
from .histoire import tirage
from .spatial3d import C, add, sub, mul, dot, norme, unit

MODE = 'tir_direct'
# Enveloppe réduite de l'écho agrégé du jeu, pas les corps individuels.
RAYON_SALVE = 10.


def vers_salve(f):
    return f.get('nature_cible') == 'salve'



def coque(c, ident):
    n = RS.navire_cible(c, ident)
    q = c.societe.get('coques', {}).get(n.get('coque')) if n else None
    return q if q and not q.get('fin') else None


def materialiser(c, ident):
    from . import chantier_naval as CN
    q = coque(c, ident)
    if q is not None and (q.get("forme_physique") or {}).get("refonte") != q["refonte"]:
        CN.materialiser(c.societe, c.bord.monde, q)


def preparer(c, origine, cible, piste, arme, *, puissance=1., qualite_tir=1000, supports=(),
             nature_cible='coque', efficacite=1000, discrimination=0):
    """Prépare un événement sans mutation. L'opérateur et le matériel sont
    vérifiés par le fournisseur de tourelle AVANT son inscription.
    """
    t = H.instant_du_pas(c)
    if origine == cible or not piste or piste.get('v') is None or piste['instant'] != t:
        return None
    if origine != 'bord' and coque(c, origine) is None:
        return None
    if nature_cible == 'salve':
        salve = RS.projectiles(c).get(cible)
        if not salve or salve['mode'] != 'detail' or salve.get('terminal') or not (salve['etat']['vivants'] or salve['etat']['faux']):
            return None
    elif nature_cible != 'coque' or cible != 'bord' and coque(c, cible) is None:
        return None
    depart = RS.etat_cible(c, origine, t)
    if depart is None:
        return None
    p, v = depart
    vitesse = min(C, (arme['vitesse'] * 1000 if arme['vitesse'] else C))
    portee = arme['portee'] * 1000
    d = norme(sub(piste['p'], p))
    if not 0 < d <= portee or not 0 < vitesse <= C or not isfinite(puissance) or not 0 < puissance:
        return None
    # Extrapolation simple du jeu sur la durée de vol estimée. Ne consulte
    # jamais le futur réel de la cible. La piste peut donc être démentie.
    rayon = not arme['vitesse']
    elan = piste['v'] if rayon else sub(piste['v'], v)
    attendu = add(piste['p'], mul(elan, d / vitesse))
    # La conduite et les opérateurs modulent la dispersion de jeu, sans
    # choisir un coup au but à l'avance. La mesure elle-même reste bruitée.
    marge = max(0., piste.get('marge', 0.)) * (1 - max(0, min(1000, qualite_tir)) / 1000)
    attendu = add(attendu, tuple(marge * (tirage(c.graine, 'tir direct', origine, cible, t, i) % 2001 / 1000 - 1) for i in range(3)))
    axe = sub(attendu, p)
    if not norme(axe):
        return None
    direction = unit(axe)
    # Vitesse de propagation dans le repère du monde : le rayon ne reçoit
    # pas la vitesse de son émetteur ; l'obus hérite de l'élan du porteur.
    vol = mul(direction, vitesse) if rayon else add(v, mul(direction, vitesse))
    if norme(vol) > C:
        vol = mul(unit(vol), C)
    return {'mode': MODE, 'origine': origine, 'cible': cible, 'p': list(p), 'v': list(vol),
            'instant': t, 'naissance': t, 'restant': portee / vitesse, 'distance': 0.,
            'vitesse_propre': vitesse, 'rayon': rayon, 'arme': deepcopy(arme['fiche']), 'puissance': puissance,
            'piste': deepcopy(piste), 'supports': list(supports), 'nature_cible': nature_cible,
            'efficacite': max(0, min(1000, efficacite)), 'discrimination': max(0, min(1000, discrimination))}


def inscrire(c, f):
    """L'arme a été réservée : fixer les formes et publier le tir une fois."""
    if not f or f['instant'] != H.instant_du_pas(c) or 'id' in f:
        raise ValueError('Départ de tir invalide.')
    materialiser(c, f['origine'])
    if not vers_salve(f):
        materialiser(c, f['cible'])
    f['id'] = RS.identifiant(c, 'tir-direct-')
    return RS.enregistrer(c, f)


def _premier_contact(a, b, rayon):
    """Fraction du segment relative au premier contact de l'enveloppe."""
    from math import sqrt
    if dot(a, a) <= rayon * rayon:
        return 0.
    d = sub(b, a)
    aa, bb, cc = dot(d, d), dot(a, d), dot(a, a) - rayon * rayon
    discriminant = bb * bb - aa * cc
    if aa <= 0 or discriminant < 0:
        return None
    r = (-bb - sqrt(discriminant)) / aa
    return r if 0 <= r <= 1 else None


def candidats(c):
    """Corps déjà individualisés dans le monde, indépendamment des contacts vus.

    Les voyages non matérialisés restent dans leur abstraction historique.
    On ne crée pas une coque ni une piste pour effectuer une simple lecture.
    """
    ids = {'bord'}
    coques = c.societe.get('coques', {})
    for n in c.societe.get('navires', ()):
        q = coques.get(n.get('coque'))
        if q and not q.get('fin') and ((q.get('forme_physique') or {}).get('refonte') == q['refonte']
                                      or (n.get('deviation') or {}).get('origine') == 'engagement'):
            ids.add(n['id'])
    return ids


def avancer(c, f, fin, avant_corps):
    """Segment continu, y compris un rayon qui traverse en moins d'un pas.

    L'état réel de la cible n'est lu qu'ici, pour résoudre le contact.
    """
    if f.get('terminal') or f['instant'] >= fin:
        return
    dt = fin - f['instant']
    h = min(dt, f['restant'])
    p = tuple(f['p'])
    q, v = (add(p, mul(f['v'], h)), f['v']) if f['rayon'] else RS.pas(p, f['v'], (0., 0., 0.), h)
    # La cible commandée n'est pas un droit de traverser les autres corps.
    # Les positions physiques n'entrent jamais dans la décision de visée.
    contact = None
    for ident, avant in avant_corps.items():
        if not isinstance(ident, str) or ident == f['origine'] or avant is None:
            continue
        apres = RS.etat_cible(c, ident, fin)
        rayon = RS.rayon_cible(c, ident) if apres else None
        if rayon is None:
            continue
        a, b = avant[0], add(avant[0], mul(sub(apres[0], avant[0]), h / dt))
        fraction = _premier_contact(sub(p, a), sub(q, b), rayon)
        if fraction is not None:
            candidat = (fraction, ident)
            if contact is None or candidat < contact:
                contact = candidat
    # Le même tir peut rencontrer l'écho matériel qu'il visait. Les faux
    # échos ne deviennent pas des corps individuels inventés par ce modèle.
    salve = RS.projectiles(c).get(f['cible']) if vers_salve(f) else None
    avant = avant_corps.get(('projectile', f['cible'])) if salve else None
    if (avant is not None and salve and salve['mode'] == 'detail' and salve['instant'] == fin
            and (salve['etat']['vivants'] or salve['etat']['faux'])):
        a, b = avant[0], add(avant[0], mul(sub(salve['p'], avant[0]), h / dt))
        fraction = _premier_contact(sub(p, a), sub(q, b), RAYON_SALVE)
        if fraction is not None and (contact is None or fraction < contact[0]):
            from . import interceptions as IN
            IN._effet(c, f, salve, fin)
            f['p'] = list(add(p, mul(sub(q, p), fraction)))
            f['distance'] += f['vitesse_propre'] * h * fraction
            f['instant'] = fin
            f['terminal'] = {'instant': fin, 'cible': salve['id'], 'motif': 'contact projectile'}
            return
    if contact is not None:
        fraction, ident = contact
        f['p'] = list(add(p, mul(sub(q, p), fraction)))
        f['distance'] += f['vitesse_propre'] * h * fraction
        nav = RS.navire_cible(c, ident) if ident != 'bord' else None
        f['terminal'] = {'instant': fin, 'cible': ident, 'coque': nav.get('coque') if nav else None,
                         'motif': 'contact physique'}
    else:
        f['p'] = list(q)
        f['distance'] += f['vitesse_propre'] * h
    f['v'] = list(v)
    f['instant'] = fin
    f['restant'] = max(0., f['restant'] - h)
    if not f.get('terminal') and f['restant'] <= 0:
        RS.retirer(c, f)


def intercepter(c, salve, avant):
    """Les mêmes tirs du monde avant l'ancien lecteur d'impact actif."""
    echantillons = dict(H.echantillons_du_pas(c))
    echantillons['projectile', salve['id']] = avant
    for f in list(RS.projectiles(c).values()):
        if f['mode'] == MODE and vers_salve(f) and f['cible'] == salve['id']:
            avancer(c, f, H.instant_du_pas(c), echantillons)


def resoudre(c, f):
    """Applique une fois le dommage matériel de jeu, à la vraie coque.

    Le calcul local n'attribue ni impact ni victime ; les autres systèmes
    (climat, réparation, santé) relisent le bord après les dommages.
    """
    from . import chantier_naval as CN, bord3d as B3
    from objets import armes as A
    ev = f.get('terminal')
    if RS.projectiles(c).get(f['id']) is not f or not ev or ev['instant'] > H.instant(c):
        return False
    if ev['motif'] == 'contact projectile':
        RS.retirer(c, f)  # la neutralisation a déjà eu lieu au contact
        return True
    ident = ev['cible']
    q = None if ident == 'bord' else coque(c, ident)
    if ident != 'bord' and (q is None or ev.get('coque', q['id']) != q['id']):
        RS.retirer(c, f)
        return True
    v = c.vaisseau if q is None else CN.materialiser(c.societe, c.bord.monde, q)
    # Réutilise les familles et la chute de dégâts du catalogue. Le matériau
    # des tuiles absorbe ensuite le coup ; pas de deuxième blindage fictif.
    spec = f['arme']
    effets = A.degats(spec, f['distance'] / 1000)
    force = round(effets['coque'] * f['puissance'])
    touche = force > 0 and I.frapper_coque(v, f['id'], force=force) is not None
    # Les familles qui visent une machine n'infligent pas une seconde
    # blessure fictive à la coque. Sélection de tuile encore agrégée.
    for genre in ('modules', 'electronique'):
        force = round(effets[genre] * f['puissance'])
        if force <= 0:
            continue
        cibles = sorted(k for k, t in v.tuiles() if v.cases[k].get('equipement') is t
                        and (genre == 'modules' or t['type'] in ('capteur', 'transmissions', 'poste_tir', 'automate', 'baie_intrusion', 'pilotage')))
        if cibles:
            ou = cibles[tirage(f['id'], genre) % len(cibles)]
            v.frapper(ou, force)
            touche = True
    if touche:
        if q is None:
            B3.projeter_degats(c)
            c.noter('Un tir direct atteint la coque.')
            c.vie['alarme_salve'] = 'Un choc est perçu contre notre coque.'
            c.vie['preuve_alarme_salve'] = {'source': 'Notre coque', 'canal': 'choc perçu'}
        else:
            CN.rendre(c.societe, c.bord.monde, q, RS.date_mois(c), 'impact d’un tir direct', apres=v, type_='frappe', observe=False)
    RS.retirer(c, f)
    return True
