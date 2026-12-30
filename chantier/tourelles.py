"""Supports des armes à vue et leurs échéances, indépendants d'une sélection.

Une monture peut occuper plusieurs emplacements. Chaque emplacement garde sa
propre date : une panne ne décale pas la liste des armes, et une réparation
ne réinitialise pas le délai. Les modèles et politiques de tir restent lus
par le fournisseur d'armement existant. Ce module ne choisit pas de cible.
"""
from . import capacites3d as CAP, echeances_armes as EA, horloge as H, munitions as MU
from .vaisseau import SEUIL_MARCHE

CLE = 'tourelle'


def _adresse(case):
    return 'tuile:' + ','.join(map(str, case))


def supports_bord(c):
    """Les emplacements réels, y compris ceux endommagés.

    La tuile correspondante est l'autorité des dates pour une machine issue
    du chantier ; le véritable objet 3D l'est pour une installation sans tuile.
    Les résultats contiennent des références transitoires, jamais sauvegardées
    dans un calcul tactique. Une machine convertie absente ne fonctionne pas.
    """
    v = c.vaisseau
    sim = getattr(c, 'bord3d', None)
    machines = list(sim.machines.values()) if sim is not None else []
    inverse = getattr(c, 'cases_chantier', {}) or {}
    directs = getattr(c, 'cases3d', {}) or {}
    r = {}
    for case, t in sorted(v.tuiles(), key=lambda x: (x[0], x[1]['type'])):
        if t['type'] == 'arme':
            r[_adresse(case)] = {'support': t, 'machine': None,
                                 'etat': t['etat'] if sim is None or case not in directs else 0}
    for m in sorted(machines, key=lambda x: x.uid):
        if not CAP.porte(m.fiche, 'arme', m.objet.type, ('arme',)):
            continue
        case = inverse.get(tuple(m.case))
        cle = _adresse(case) if case is not None and m.objet.type == 'arme' else None
        if cle in r and r[cle]['machine'] is None:
            x = r[cle]
            x['machine'] = m
            x['etat'] = min(x['support']['etat'], m.objet.etat) if m.capable else 0
        else:
            r['objet:' + m.uid] = {'support': m.objet, 'machine': m,
                                   'etat': m.objet.etat if m.capable else 0}
    return r


def repartir(modeles, supports):
    """Emplacements des armes selon leur encombrement réel dans le catalogue.

    Les groupes restent en place quand un support cesse de fonctionner.
    Un ancien modèle qui ne tient plus n'obtient pas de support inventé.
    """
    from vaisseau.arsenal import places
    cles = list(supports)
    r, i = [], 0
    for modele in modeles:
        n = places(modele)
        r.append(tuple(cles[i:i+n]) if i+n <= len(cles) else ())
        i += n
    return r


def _groupe(supports, cles):
    return [supports[k] for k in cles] if cles and all(k in supports for k in cles) else []


def lire(supports, cles):
    """(état minimal, date de disponibilité maximale), lecture sans mutation."""
    r = _groupe(supports, cles)
    if not r:
        return 0, 0
    return min(x['etat'] for x in r), max(EA._dates(x['support']).get(CLE, 0) for x in r)


def inscrire(supports, cles, fin):
    """Conserver la date de chaque support, y compris lors d'une migration."""
    for x in _groupe(supports, cles):
        d = EA._dates(x['support'], True)
        d[CLE] = max(d.get(CLE, 0), fin)


def engager(c, cles, duree):
    """Réserver réellement une monture prête, sans lire ni créer Bataille.

    L'appelant a vérifié la cible et l'autorisation de tir. Un refus ne modifie
    rien ; une absence de courant, une panne ou un délai empêchent le départ.
    """
    r = supports_bord(c)
    etat, pret = lire(r, cles)
    maintenant = H.instant_du_pas(c)
    sim = getattr(c, 'bord3d', None)
    pointage = (MU.valeur({m.objet.type for m in sim.machines.values() if m.capable}, 'poste_tir')
                if sim is not None else MU.pointage(t for _, t in c.vaisseau.tuiles()))
    if type(duree) is not int or duree < 1 or not pointage or etat < SEUIL_MARCHE or pret > maintenant:
        return False
    inscrire(r, cles, maintenant + duree)
    return True


def abimer(supports, cles, perte):
    """Le choc atteint le premier support de cette arme, pas une copie de points.

    Même convention déterministe que le calcul historique, sans double débit.
    Pour une arme multi-emplacements la panne d'un seul suffit à l'arrêter.
    """
    r = _groupe(supports, cles)
    if not r or perte <= 0:
        return
    x = r[0]
    t, m = x['support'], x['machine']
    ancien = t['etat'] if isinstance(t, dict) else t.etat
    if m is not None:
        ancien = min(ancien, m.objet.etat)
    neuf = max(0, int(ancien - perte))
    if isinstance(t, dict):
        t['etat'] = neuf
    else:
        t.etat = neuf
    if m is not None:
        m.objet.etat = neuf
        if neuf < SEUIL_MARCHE:
            m.service = 0.


def supports_tiers(v):
    """Même ordre de places sur une coque abrégée, sans effacer les pannes."""
    return {_adresse(k): t['etat'] for k, t in sorted(v.tuiles(), key=lambda x: (x[0], x[1]['type']))
            if t['type'] == 'arme'}


def _dates_tiers(coque):
    note = coque.get('echeances_tourelles') or {}
    return note.get('dates', {}) if note.get('refonte') == coque['refonte'] else {}


def date_tiers(coque, cles):
    return max((_dates_tiers(coque).get(k, 0) for k in cles), default=0)


def inscrire_tiers(coque, cles, fin):
    if not cles:
        return
    dates = dict(_dates_tiers(coque))
    for k in cles:
        dates[k] = max(dates.get(k, 0), fin)
    coque['echeances_tourelles'] = {'refonte': coque['refonte'], 'dates': dates}


def engager_tiers(c, coque, cles, duree):
    from . import chantier_naval as CN
    maintenant = H.instant_du_pas(c)
    if not cles or coque.get('fin') or date_tiers(coque, cles) > maintenant or type(duree) is not int or duree < 1:
        return False
    v = CN.dessiner(c.societe, c.bord.monde, coque)
    supports = supports_tiers(v)
    if not MU.pointage(t for _, t in v.tuiles()) or any(supports.get(k, 0) < SEUIL_MARCHE for k in cles):
        return False
    inscrire_tiers(coque, cles, maintenant + duree)
    return True
