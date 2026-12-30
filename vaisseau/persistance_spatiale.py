"""Instantané versionné d'un calcul spatial de carrière, jamais d'un fil Python.

Étape de migration : le solveur historique reste un calculateur. Les données
physiques déjà dans la carrière sont référencées, non copiées dans l'instantané.
Aucun constructeur de rencontre, ordonnanceur, tir ou effet n'est rejoué au
chargement. Le format est JSON, sans pickle, import dynamique ni code exécutable.
"""
from copy import deepcopy
from math import isfinite

from chantier import horloge as H
from chantier.vaisseau import Interdit

VERSION = 1
MAX_NOEUDS = 50000
MAX_PROFONDEUR = 128
INDEX_PLANS = frozenset(('_numeros', '_ids_drones', '_tenues', '_accelerations', '_armes', '_groupe_de'))
INDEX_ARMES = frozenset(('_prets_drones', '_coups'))


def _types():
    # Liste close : une sauvegarde ne choisit jamais un module à importer.
    from chantier.mobile import Mobile
    from chantier.salves import Salve
    from chantier.registre_spatial import Repere, Projection, MobileRegistre
    from chantier.acceleration import VueAcceleration
    from objets.atelier import Plan
    from .combat3d import Combat3D
    from .partie_hybride import PartieHybride
    from .registre_bord import RegistreBord
    from .batiments import Batiment
    from .bord import Bord
    from .melee import Piste
    from .regards import Fantome, Sosie
    from .escadrille import Groupe
    from .ancrage import Ancrage
    from .projectiles_registre import SalvesRegistre, SalveRegistre
    from .contres_registre import ContresRegistre
    from .leurres_registre import SosiesRegistre, SosieRegistre
    classes = (Mobile, Salve, Repere, Projection, MobileRegistre, VueAcceleration,
               Plan, Combat3D, PartieHybride, RegistreBord, Batiment, Bord, Piste,
               Fantome, Sosie, Groupe, Ancrage, SalvesRegistre, SalveRegistre,
               ContresRegistre, SosiesRegistre, SosieRegistre)
    return {t.__name__: t for t in classes}


def _racines(c):
    return {'carriere': c, 'vie': c.vie, 'societe': c.societe,
            'equipage': c.equipage, 'capitaine': c.capitaine, 'stock': c.stock,
            'mission': c.mission}


def _references(c):
    """Adresses des dictionnaires/listes qui font déjà autorité dans le monde."""
    trouve = {id(c): ['carriere']}
    def visiter(v, chemin):
        if type(v) not in (dict, list) or id(v) in trouve:
            return
        trouve[id(v)] = chemin
        if len(chemin) > MAX_PROFONDEUR:
            raise Interdit('État de carrière trop profondément imbriqué.')
        items = v.items() if isinstance(v, dict) else enumerate(v)
        for k, x in items:
            # Les racines de carrière sont exportées en JSON : pas d'adresse
            # mémoire, de clé d'objet ou d'accès arbitraire à un attribut.
            if type(k) in (str, int):
                visiter(x, [*chemin, k])
    for k, v in _racines(c).items():
        if k != 'carriere':
            visiter(v, [k])
    return trouve


def exporter(c, activite):
    from .continuations import verifier_suite
    try:
        verifier_suite(activite['suite'])
    except (TypeError, ValueError) as e:
        raise Interdit(f'Continuation spatiale invalide : {e}.') from e
    b = activite['calcul']
    if type(b).__name__ != 'Combat3D' or b.carriere.c is not c:
        raise Interdit('Ce calcul ne relève pas du bord de cette carrière.')
    if b._pile:
        raise Interdit('Le calcul doit être sauvegardé entre deux pas physiques.')
    types = _types()
    noms = {v: k for k, v in types.items()}
    references, vus, noeuds = _references(c), {}, []
    plans = {id(p): p for p in (*b.flotte, *b._drones_init)}

    def coder(v, profondeur=0):
        if profondeur > MAX_PROFONDEUR:
            raise Interdit('Instantané spatial trop profondément imbriqué.')
        if v is None or type(v) in (str, bool, int):
            return v
        if type(v) is float:
            if not isfinite(v):
                raise Interdit('Valeur spatiale non finie : sauvegarde refusée.')
            return v
        if id(v) in references:
            return {'monde': references[id(v)]}
        if type(v) in (tuple, set, frozenset):
            nom = {tuple: 'tuple', set: 'ensemble', frozenset: 'fige'}[type(v)]
            return {nom: [coder(x, profondeur + 1) for x in v]}
        if id(v) in vus:
            return {'ref': vus[id(v)]}
        n = len(noeuds)
        if n >= MAX_NOEUDS:
            raise Interdit('Instantané spatial trop grand.')
        vus[id(v)] = n
        d = {}
        noeuds.append(d)
        if type(v) is list:
            d.update(type='liste', valeurs=[coder(x, profondeur + 1) for x in v])
        elif type(v) is dict:
            d.update(type='dictionnaire', valeurs=[[coder(k, profondeur + 1), coder(x, profondeur + 1)] for k, x in v.items()])
        elif type(v) in noms:
            attrs = dict(vars(v))
            if v is b:
                attrs.pop('_horloge', None)
                attrs.pop('_t_banc', None)
                # Les anciens index id(plan) sont des caches du processus.
                # Les enregistrer par référence au plan, puis les reconstruire.
                index = {}
                for cle in INDEX_PLANS:
                    if cle in attrs:
                        index[cle] = [(plans[k], x) for k, x in attrs.pop(cle).items()]
                for cle in INDEX_ARMES:
                    if cle in attrs:
                        index[cle] = [(plans[k[0]], k[1], x) for k, x in attrs.pop(cle).items()]
                index['lances'] = [plans[k] for k in attrs.pop('lances', ())]
                d['index_plans'] = coder(index, profondeur + 1)
            if isinstance(v, types['Projection']):
                attrs.pop('_lire', None)
            if isinstance(v, types['RegistreBord']):
                attrs.pop('_module', None)
            d.update(type=noms[type(v)], attributs={k: coder(x, profondeur + 1) for k, x in attrs.items()})
        else:
            raise Interdit(f'État spatial non sérialisable : {type(v).__name__}.')
        return {'ref': n}

    return {'version': VERSION, 'instant': H.instant(c), 'suite': deepcopy(activite['suite']),
            'racine': coder(b), 'noeuds': noeuds}


def importer(c, d):
    """Relie l'instantané à la carrière chargée, sans refaire une rencontre."""
    from .continuations import verifier_suite, contexte
    try:
        if d['version'] != VERSION or d['instant'] != H.instant(c):
            raise ValueError('version ou date incompatible')
        verifier_suite(d['suite'])
        contexte(c, d['suite'])
        types, racines = _types(), _racines(c)
        ns = d['noeuds']
        if not isinstance(ns, list) or not 1 <= len(ns) <= MAX_NOEUDS:
            raise ValueError('taille incorrecte')
        objets = []
        for x in ns:
            t = x['type']
            if t == 'liste': objets.append([])
            elif t == 'dictionnaire': objets.append({})
            elif t in types: objets.append(object.__new__(types[t]))
            else: raise ValueError('type inconnu')
        remplis = set()

        def lire(v, profondeur=0):
            if profondeur > MAX_PROFONDEUR:
                raise ValueError('profondeur excessive')
            if v is None or type(v) in (str, int, bool): return v
            if type(v) is float and isfinite(v): return v
            if not isinstance(v, dict) or len(v) != 1:
                raise ValueError('référence incorrecte')
            cle, valeur = next(iter(v.items()))
            if cle == 'monde':
                if not isinstance(valeur, list) or not valeur or len(valeur) > MAX_PROFONDEUR:
                    raise ValueError('adresse incorrecte')
                x = racines[valeur[0]]
                if valeur[0] == 'carriere' and len(valeur) != 1:
                    raise ValueError('accès aux attributs interdit')
                for k in valeur[1:]:
                    if type(x) not in (dict, list) or type(k) not in (str, int):
                        raise ValueError('adresse non matérielle')
                    x = x[k]
                return x
            if cle in ('tuple', 'ensemble', 'fige'):
                return {'tuple': tuple, 'ensemble': set, 'fige': frozenset}[cle](lire(x, profondeur + 1) for x in valeur)
            if cle != 'ref' or type(valeur) is not int or not 0 <= valeur < len(ns):
                raise ValueError('index incorrect')
            obj = objets[valeur]
            if valeur in remplis: return obj
            remplis.add(valeur)
            etat = ns[valeur]
            if type(obj) is list:
                obj.extend(lire(x, profondeur + 1) for x in etat['valeurs'])
            elif type(obj) is dict:
                for k, x in etat['valeurs']:
                    obj[lire(k, profondeur + 1)] = lire(x, profondeur + 1)
            else:
                attrs = etat['attributs']
                if not isinstance(attrs, dict) or any(not isinstance(k, str) or k.startswith('__') or k in ('_horloge', '_lire', '_module') for k in attrs):
                    raise ValueError('attribut interdit')
                obj.__dict__.update({k: lire(x, profondeur + 1) for k, x in attrs.items()})
            return obj

        b = lire(d['racine'])
        if type(b) is not types['Combat3D'] or b.carriere.c is not c or b._pile:
            raise ValueError('racine incompatible')
        b._horloge = lambda: H.instant_du_pas(c)
        index = lire(ns[d['racine']['ref']]['index_plans'])
        for k, valeurs in index.items():
            if k in INDEX_PLANS:
                setattr(b, k, {id(p): x for p, x in valeurs})
            elif k in INDEX_ARMES:
                setattr(b, k, {(id(p), arme): x for p, arme, x in valeurs})
            elif k == 'lances': b.lances = {id(p) for p in valeurs}
            else: raise ValueError('index de plan inconnu')
        for obj in objets:
            if isinstance(obj, types['RegistreBord']):
                obj._module = b._module
            elif isinstance(obj, types['MobileRegistre']):
                obj._lire = lambda m=obj: (m.etat['p'], m.etat['v'])
            elif type(obj) is types['Projection']:
                if obj is not b.nous:
                    raise ValueError('projection non reconnue')
                obj._lire = lambda: (c.bord3d.vol.position, c.bord3d.vol.vitesse)
        # Les modèles assemblés sont reconstruits depuis les dessins de la carrière,
        # même dans un processus neuf dont le catalogue ne les connaît pas encore.
        b.__dict__.pop('_charges_bord', None)
        b._actualiser_munitions()
        if not getattr(b, "_echeances_communes", False):
            from chantier import echeances_armes as EA
            EA.reprendre_ancien(c, b.ids_tubes, b.tubes)
            b._echeances_communes = True
        b._actualiser_echeances()
        b._reprendre_montures()
        b._reprendre_defense()
        b._reprendre_leurres()
        b._reprendre_coques_monde()
        b._reprendre_decisions_pupitres()
        return {'calcul': b, 'suite': deepcopy(d['suite'])}
    except (KeyError, TypeError, ValueError, AttributeError, IndexError, RecursionError) as e:
        raise Interdit(f'Sauvegarde spatiale invalide : {e}.') from e
