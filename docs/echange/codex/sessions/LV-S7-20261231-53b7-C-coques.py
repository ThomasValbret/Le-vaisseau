"""Témoin S7 pour comparer deux générations. CPython 3.12, PYTHONPATH=. PYTHONHASHSEED=42
Lancer avec un chemin de fichier neuf sur le socle, puis --verifier et le même chemin
sur H1. L'original de référence doit être créé par ce témoin, jamais une sauvegarde de jeu.
"""
from pathlib import Path
import argparse
import json
from unittest.mock import patch
from chantier.carriere import Carriere
from societe import ondes, arsenal, coques
from chantier import histoire

p = argparse.ArgumentParser(description=__doc__)
p.add_argument('fichier', type=Path)
p.add_argument('--verifier', action='store_true')
p.add_argument('--migration-k', action='store_true',
               help="Exiger à la première reprise du témoin #146 l'ajout des seules personnalités K.")
args = p.parse_args()
if args.migration_k and not args.verifier:
    p.error("--migration-k accompagne --verifier")
graine = "parole"
ids = ["v13", "v136", "v140"]


def trace(cible=None, emprunter=None):
    """Les substitutions de diagnostic sont limitées à l'appel indiqué."""
    captures = {}
    appels = []
    choisir = ondes._ennemi
    depart = arsenal.nouveau
    construire = coques._armes_interdites

    def ennemi(s, o, *a, **k):
        if 'depart' in captures:
            return choisir(s, o, *a, **k)
        if 'ententes' not in captures:
            captures['ententes'] = s['ententes'].copy()
        if cible == 'ondes':
            s = dict(s, ententes=emprunter['ententes'])
        e = choisir(s, o, *a, **k)
        minimum = min((s['ententes'][histoire.paire(o, x)], x) for x in s['orgs'] if x != o)
        appels.append([o, e, *minimum])
        return e

    def au_depart(s, m, r):
        captures["depart"] = list(r.getstate()[1])
        depart(s, m, r)
        captures['titres'] = json.loads(json.dumps(s['armes']['detenteurs']))

    def tirage(s, o, axes, r):
        if cible == 'titres':
            s = dict(s, armes=dict(s['armes'], detenteurs=emprunter['titres']))
        return construire(s, o, axes, r)

    with patch.object(ondes, '_ennemi', ennemi), patch.object(arsenal, 'nouveau', au_depart), patch.object(coques, '_armes_interdites', tirage):
        c = Carriere(graine)
    captures['appels'] = appels
    captures['carriere'] = c.exporter()
    return captures, c


def relire(d, migration_k=False):
    copie = Carriere.importer(json.loads(json.dumps(d)))
    rendu = copie.exporter()
    if migration_k:
        # Contrôler chaque ajout par identifiant et comparer tout le reste
        # à l'original. La deuxième lecture doit être exacte, ajouts compris.
        original = json.loads(json.dumps(rendu))
        fiches = [original["capitaine"], *original["equipage"].values()]
        for fiche in fiches:
            assert fiche.pop("personnalite")["personne_id"] == fiche["personne_id"]
        assert original == d
        assert Carriere.importer(json.loads(json.dumps(rendu))).exporter() == rendu
        print("Première reprise, personnalités ajoutées", len(fiches), "puis export stable")
    else:
        assert rendu == d
    return copie.societe


def ecart(a, b):
    assert a.keys() == b.keys()
    return [k for k in a if a[k] != b[k]]


temoin, c = trace()
assert temoin['carriere'] == Carriere(graine).exporter()
s = relire(temoin['carriere'])
print("Coques", len(s["coques"]), "navires", len(s["navires"]))
if not args.verifier:
    with args.fichier.open("x", encoding="utf-8") as f:
        json.dump(temoin, f)
    print("Référence neuve relue à l'identique")
else:
    initial = json.loads(args.fichier.read_text(encoding="utf-8"))
    ancien = relire(initial['carriere'], args.migration_k)
    assert ancien["navires"] == s["navires"]
    differences = ecart(ancien['coques'], s['coques'])
    print("Écarts à la création", differences, "aucun à la reprise")
    for v in ids:
        a, b = ancien["coques"][v], s["coques"][v]
        print(v, a['proprio'], [n['id'] for n in s["navires"] if n.get('coque') == v])
        print({k: (a[k], b[k]) for k in ecart(a, b)})
        print("Titres", arsenal.titres(ancien, a['proprio']), arsenal.titres(s, b['proprio']))
    for i, (a, b) in enumerate(zip(initial['appels'], temoin['appels']), 1):
        if a[:2] != b[:2]:
            print("Première cible différente", i, a, b)
            break
    print("Tirage d'arsenal identique", temoin['depart'] == initial['depart'])
    for variante in ['ondes', 'titres']:
        test, partie = trace(variante, initial)
        print(variante, "même tirage arsenal", test["depart"] == initial['depart'],
              "mêmes titres", test['titres'] == initial["titres"],
              "coques différentes", ecart(ancien['coques'], partie.societe['coques']))
    print("Reprise et lecture vérifiées")
