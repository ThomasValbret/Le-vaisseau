# S6 — Provenance des écarts de catalogue de la #100

Session `LV-S6-20261231-83b925a1`, lot documentaire `codex/s6-provenance-pr100-83b925a1`. Base de travail `86d3215aa0fd141939ade4d00ccfdf743d9928d8`, arbre `f39b7f9cafef08ad6cc8e81b815d87cf28a30c5e`.

## Coordination

S0 a accusé réception du relevé S6 sur la PR #7 et a prévu un recoupement avant de sélectionner un portage. La discussion centrale Notion consultée ne contenait pas de consigne S6 supplémentaire. Les dix diffs des PR ouvertes au relevé initial ne touchaient pas aux fichiers de ce lot. [Accusé S0](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8239814696) · [Périmètre du lot](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8239894423)

## Comparaisons

| Référence | Commit | Arbre |
| --- | --- | --- |
| Ancêtre commun, base de la PR historique | `d048d8e5d229e76ac377e256bdafef28d8880aca` | `4144e01147bef7089c6ceafc3cca0092b0e3a22a` |
| Tête Vibe commune aux PR #1 et #100 | `32de8335056123f443c8ed1ff4dffc4af5f81897` | `c08b4cda947c42d81ea32d0a26e3525bce4c3c0b` |
| Base de la comparaison initiale du registre, issue du travail #108 | `6d2754a81a911fd82485fd5e0ad170f4367d22d1` | `5e0588499f8eec91b01f49a91a7b7ad0897dcb95` |
| Commit ayant modifié les 26 lignes côté actif | `9096f3ff5ef674f7ddebd862c18c0292943fa2bc` | `8a309196348ac8f29ec8c5c1eb8db997e93611c7` |

La #100 visait `main@2c8c8e8bdd7d8ca3315fa384b6032c83c4362d24`. Son ancêtre commun avec Vibe est `d048d8e`, la base de la #1. Le vrai diff de catalogue compte 56 ajouts technologiques, 168 ajouts d’objets, **38 modifications d’objets** et aucun retrait. La comparaison initiale de l’inventaire comptait 64 modifications, car son point de départ contenait déjà les changements du commit Claude `9096f3f`. Ce commit est entré dans `main` via la #86 et ne fait pas partie de la lignée Vibe. [#1 historique](https://github.com/Game-generation/Le-vaisseau/pull/1) · [#100](https://github.com/ThomasValbret/Le-vaisseau/pull/100) · [Diff de 9096f3f](https://github.com/ThomasValbret/Le-vaisseau/commit/9096f3ff5ef674f7ddebd862c18c0292943fa2bc) · [#86](https://github.com/ThomasValbret/Le-vaisseau/pull/86)

Pour chacun des 26 identifiants, la ligne entière est identique à l’ancêtre et à la tête Vibe. La ligne de `6d2754a` est identique à celle de `9096f3f`. Le changement de ce commit, vérifié contre son parent `f8a0b88`, touche le champ d’usage et de caractéristiques. Les lignes `08_armes` se décalent côté actif après les ajouts du commit.

| Catalogue | Nombre | Identifiants | Lignes de preuve |
| --- | ---: | --- | --- |
| `01_machines.txt` | 5 | `tuyere_chimique`, `tuyere_nucleaire`, `tuyere_plasma`, `tuyere_pulsee`, `tuyere_antimatiere` | [Vibe](https://github.com/Game-generation/Le-vaisseau/blob/32de8335056123f443c8ed1ff4dffc4af5f81897/objets/donnees/01_machines.txt#L50-L54) · [9096f3f](https://github.com/ThomasValbret/Le-vaisseau/blob/9096f3ff5ef674f7ddebd862c18c0292943fa2bc/objets/donnees/01_machines.txt#L50-L54) |
| `08_armes.txt` | 9 | `point_emport`, `soute_emport`, `corps_court`, `corps_long`, `corps_lourd`, `moteur_poudre`, `moteur_liquide`, `moteur_etage_fusion`, `ergols_munition` | [Vibe](https://github.com/Game-generation/Le-vaisseau/blob/32de8335056123f443c8ed1ff4dffc4af5f81897/objets/donnees/08_armes.txt#L38-L54) · [9096f3f](https://github.com/ThomasValbret/Le-vaisseau/blob/9096f3ff5ef674f7ddebd862c18c0292943fa2bc/objets/donnees/08_armes.txt#L40-L56) |
| `09_propulsion.txt` | 3 | `tuyere_sel`, `voile_fragments_drone`, `tuyere_photonique` | [Vibe](https://github.com/Game-generation/Le-vaisseau/blob/32de8335056123f443c8ed1ff4dffc4af5f81897/objets/donnees/09_propulsion.txt#L26-L30) · [9096f3f](https://github.com/ThomasValbret/Le-vaisseau/blob/9096f3ff5ef674f7ddebd862c18c0292943fa2bc/objets/donnees/09_propulsion.txt#L26-L30) |
| `10_moteurs.txt` | 9 | `tuyere_solide`, `tuyere_methane`, `tuyere_hydrogene`, `tuyere_hall`, `tuyere_magnetoplasma`, `tuyeres_gouttelettes`, `tuyeres_arc`, `moteur_hybride_munition`, `tuyeres_jumelles` | [Vibe](https://github.com/Game-generation/Le-vaisseau/blob/32de8335056123f443c8ed1ff4dffc4af5f81897/objets/donnees/10_moteurs.txt#L2-L39) · [9096f3f](https://github.com/ThomasValbret/Le-vaisseau/blob/9096f3ff5ef674f7ddebd862c18c0292943fa2bc/objets/donnees/10_moteurs.txt#L2-L39) |

## Reproduction

Depuis la racine d’un clone contenant les commits du dépôt actif, importer la branche Vibe du dépôt historique si elle manque.

```sh
git fetch https://github.com/Game-generation/Le-vaisseau.git vibe/systeme-combat-1cce6e
git merge-base 2c8c8e8 32de833
git diff --stat d048d8e 32de833
```

La commande ci-dessous compare les lignes des deux catalogues par identifiant, relit la version initiale du registre et vérifie l’origine côté actif des 26 exclusions. Elle n’importe aucun module de la branche historique.

```sh
python3 - <<'PY'
from collections import Counter
import json
from pathlib import Path
import subprocess

def git(*args):
    return subprocess.check_output(['git', *args], text=True, encoding='utf-8')

registre = 'docs/integration-carriere/propositions-100.json'
ancien = json.loads(git('show', f'86d3215:{registre}'))
corrige = json.loads(Path(registre).read_text(encoding='utf-8'))
source = ancien['provenance']['sha']
base = git('merge-base', '2c8c8e8', source).strip()
assert corrige['provenance']['base_comparee'] == base
prefixes = ('objets/donnees', 'technologies/donnees')
paths = sorted({p for rev in (base, source)
                for p in git('ls-tree', '-r', '--name-only', rev, *prefixes).splitlines()
                if p.endswith('.txt') and Path(p).name[0].isdigit()})

def index(rev):
    fichiers = set(git('ls-tree', '-r', '--name-only', rev, *prefixes).splitlines())
    lignes = {}
    for p in paths:
        if p not in fichiers:
            continue
        famille = p.split('/')[0]
        for n, ligne in enumerate(git('show', f'{rev}:{p}').splitlines(), 1):
            if not ligne.strip() or ligne.lstrip().startswith('#'):
                continue
            champs = ligne.split('|')
            cle = famille, champs[1 if famille == 'objets' else 0].strip()
            assert cle not in lignes, (rev, cle)
            lignes[cle] = p, n, ligne
    return lignes

debut, fin = index(base), index(source)
active = index(ancien['provenance']['base_comparee'])
commit = index('9096f3f')
parent = index('9096f3f^')
assert debut.keys() <= fin.keys()
def compare(a, b):
    return (a[0], a[2]) == (b[0], b[2])

delta = {k: 'ajout_propose' if k not in debut else 'modification_proposee'
         for k, ligne in fin.items() if k not in debut or not compare(debut[k], ligne)}
def cle(e):
    return e['type'], e['id']

assert len(corrige['entrees']) == len(delta)
assert {cle(e): e['difference'] for e in corrige['entrees']} == delta
assert corrige['entrees'] == [e for e in ancien['entrees'] if cle(e) in delta]
for e in corrige['entrees']:
    p, n, _ = fin[cle(e)]
    assert e['source'].endswith(f'{p}#L{n}')

exclus = [cle(e) for e in ancien['entrees'] if cle(e) not in delta]
for k in exclus:
    assert compare(debut[k], fin[k])
    assert not compare(active[k], fin[k])
    assert compare(active[k], commit[k])
    assert not compare(parent[k], commit[k])
comptes = Counter(f'{type_}:{diff}' for (type_, id_), diff in delta.items())
assert corrige['comptes'] == comptes
print(dict(comptes))
print('Écarts du dépôt actif', dict(Counter(fin[k][0] for k in exclus)))
PY
```

## Validation et passation

Sous Python 3.12.14, `python3 -m outils.inventaire_carriere --markdown docs/integration-carriere/inventaire.md` a régénéré l’inventaire. La sélection `python3 -m unittest -q tests.test_inventaire_carriere tests.test_parite_carriere` a réussi. Le contrôle ci-dessus retrouve les **262 entrées** de la #100 et les **26 écarts** du premier relevé, avec correspondance exacte des entrées conservées et de leurs liens. Le Markdown généré et le JSON développé ont le même décompte. Les cinq reprises adaptées conservent leurs statuts. Le relevé du 29 décembre reste consultable comme document d’époque.

À S0 pour revue et intégration documentaire. S2 et les propriétaires catalogue peuvent utiliser la liste corrigée pour sélectionner les entrées à qualifier. Les portages de gameplay, l’acceptation d’un lecteur ou d’un objet et les autres arbitrages restent des lots distincts.
