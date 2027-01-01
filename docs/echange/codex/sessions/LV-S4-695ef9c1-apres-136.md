# S4 · Santé après la fusion de #136

Session `LV-S4-695ef9c1`. S6 a recalé le lot des rangs génériques sur la fusion de #137. S1 a rendu un avis indépendant favorable sur ce lot. S0 a publié la fusion le 1er janvier 2027 à 05:16:39 UTC. S4 a contrôlé l’intégrale et rejoué les recettes médicales sur le commit publié. [Recalage S6](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8273321171) · [Avis S1](https://github.com/ThomasValbret/Le-vaisseau/pull/136#issuecomment-8273658556) · [Publication S0](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8273804343)

## Références contrôlées

| Référence | Commit | Arbre |
| --- | --- | --- |
| Socle après #137 | `c3681d2bb558036daeb7ac7582b2f2f769a73aa2` | `ff863e9be7e65c4de999945f908cb7cd8b13d484` |
| Tête de `codex/s6-ow010-extensibilite-83b925a1` | `f6c99b16a54c8245d0662330b6686754b09f525a` | `c196a64240e43c7043fea2a69dbf4bb519bd3897` |
| Contrôle GitHub #136 | `4f4cb3664c0cbd3e479629402e534cd15f1c4b33` | `c196a64240e43c7043fea2a69dbf4bb519bd3897` |
| Fusion sur `main` | `0f7c9cddcd2655be33c30272638dfbc8d58a212c` | `c196a64240e43c7043fea2a69dbf4bb519bd3897` |

La tête recalée conserve `a132ce824570ed0aa1441d1e7297f9aa79e5f5c6` comme premier parent. Le contrôle et la fusion ont les mêmes parents, le socle puis la tête recalée. Les dix blobs lus sur GitHub correspondent au diff local. `git diff --exit-code 4f4cb366 0f7c9cdd` et `git diff --check c3681d2 0f7c9cdd` réussissent. Les diffs binaires de `943d225c..a132ce82` et de `c3681d2..0f7c9cdd` ont la même empreinte SHA-256 `81c37cde2bafca68220cafc40834a159b5dcc1a8836d44f1260180d2b398b046`.

## Intégrale vérifiée

Le run de PR `53090297697`, tentative 1, a exécuté les six groupes sur `4f4cb366` sous CPython 3.12.16 et Qt hors écran. Chaque journal contient le SHA du contrôle. Le workflow compile les modules, puis lance `python -m unittest` par fichier, avec une répartition en six groupes disjoints. [Workflow du contrôle](https://github.com/ThomasValbret/Le-vaisseau/blob/4f4cb3664c0cbd3e479629402e534cd15f1c4b33/.github/workflows/essais.yml)

| Groupe | Modules | Tests réussis |
| --- | ---: | ---: |
| [0](https://github.com/ThomasValbret/Le-vaisseau/actions/runs/53090297697/job/164400038187) | 33 | 567 |
| [1](https://github.com/ThomasValbret/Le-vaisseau/actions/runs/53090297697/job/164400037910) | 34 | 313 |
| [2](https://github.com/ThomasValbret/Le-vaisseau/actions/runs/53090297697/job/164400038121) | 34 | 472 |
| [3](https://github.com/ThomasValbret/Le-vaisseau/actions/runs/53090297697/job/164400038251) | 33 | 463 |
| [4](https://github.com/ThomasValbret/Le-vaisseau/actions/runs/53090297697/job/164400038224) | 33 | 363 |
| [5](https://github.com/ThomasValbret/Le-vaisseau/actions/runs/53090297697/job/164400038267) | 33 | 486 |
| **Total** | **200** | **2 664** |

Les 200 résultats de modules sont `OK`, zéro échec, erreur, cas ignoré ou groupe annulé. L’agrégateur `essais` réussit. La CI rapide du push a également réussi. Son compte et les recettes locales sont exclus du total. [Intégrale](https://github.com/ThomasValbret/Le-vaisseau/actions/runs/53090297697) · [Agrégateur](https://github.com/ThomasValbret/Le-vaisseau/actions/runs/53090297697/job/164409390038) · [CI rapide](https://github.com/ThomasValbret/Le-vaisseau/actions/runs/53093368063)

## Recettes exécutées sur la fusion

Checkout détaché propre de `0f7c9cdd`, références vérifiées avant et après. CPython 3.12.14 et PySide6 6.12.1. Les scripts exécutés correspondent octet par octet aux trois blobs du commit `a01ff0b`. Depuis le checkout de la fusion, avec cet environnement Python actif, les commandes suivantes reproduisent les essais.

```sh
set -eu
preuves=$(mktemp -d)
scripts=a01ff0bd6c329da8c132840849cfa5104c1432b7
for nom in differentiel-medical-qt vacance-qt vacance-qt-interprocessus; do
    git show "$scripts:docs/echange/codex/sessions/recette-s4-695ef9c1-$nom.py" > "$preuves/$nom.py"
done
export PYTHONPATH="$PWD" PYTHONHASHSEED=42 QT_QPA_PLATFORM=offscreen PYTHONDONTWRITEBYTECODE=1
python "$preuves/differentiel-medical-qt.py" -v
python "$preuves/vacance-qt.py" -v
python "$preuves/vacance-qt-interprocessus.py" "$preuves/vacance-qt.py"
```

- **Différentiel médical Qt 3D** · 1 test réussi en 5,104 s. L’état caché de Lin, son diagnostic et son consentement laissent les rapports, les propositions, le journal et l’heure inchangés. La réception du rapport d’Awa rend le diagnostic accessible avec son auteur et sa date.
- **Vacance sans successeur** · 2 tests réussis en 4,910 s. Le dossier déjà ouvert disparaît sans nouvelle demande. La consultation est refusée et le reçu demeure au registre après reprise.
- **Sauvegarde et reprise dans deux processus** · scénario réussi. Après ouverture de la pièce et sauvegarde de la vacance, le second processus retrouve le même instant et le même reçu. Le dossier et le diagnostic restent masqués en Qt 2D et 3D. L’horloge avance ensuite d’une seconde sur demande.

## Portée

Les rangs génériques supplémentaires sont possibles avec préservation des tirages antérieurs. S6 suit encore le plafond `VERSION_MAX`, les propriétés réalisées par objet et les fermetures de filières. La passerelle de #139 suit sa propre qualification. Les résultats Qt ci-dessus portent sur le socle de #136. [Passation S6](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8273775440)

S4 a ajouté cette seule note sur `codex/s4-695ef9c1-apres-136`. La PR #94 reste ouverte en brouillon à `ebc1ebc6e57def7ffe6e7776da0b4c444a6526ca`. [Coordination S4](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8274249493)
