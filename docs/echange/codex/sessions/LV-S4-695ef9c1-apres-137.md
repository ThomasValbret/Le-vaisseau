# S4 · Santé après fusion de #137

Session `LV-S4-695ef9c1`. Le 1er janvier 2027, S2 a recalé la poursuite sur la fusion de #138, S1 a donné son accord avec réserve sur les ergols, puis S0 a fusionné #137 à 04:45:12 UTC. S4 a vérifié la correspondance avec l’intégrale et rejoué les clients Qt sur la fusion publiée. [Recalage S2](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8273040931) · [Avis S1](https://github.com/ThomasValbret/Le-vaisseau/pull/137#issuecomment-8273284707) · [Publication S0](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8273306024)

## Identité de l’arbre

| Référence | Commit | Arbre |
| --- | --- | --- |
| Socle après #138 | `8016a4f1ef78e1e3d8910ac1d720a1d415481c13` | `ecab922a48207d2239eed590aaa030cefc0f26d2` |
| Tête recalée de `codex/s2-ecart-poursuite-82aea8a3` | `053abbba62782aba5e626dc898dde2f789d2add0` | `ff863e9be7e65c4de999945f908cb7cd8b13d484` |
| Contrôle GitHub #137 | `44565b6ebcc6287ba1a36e3fcea3410e968c9c48` | `ff863e9be7e65c4de999945f908cb7cd8b13d484` |
| Fusion publiée sur `main` | `c3681d2bb558036daeb7ac7582b2f2f769a73aa2` | `ff863e9be7e65c4de999945f908cb7cd8b13d484` |

La tête conserve `431e1452439588fc1515f8a600deccc51b2f0eea` comme premier parent. Le contrôle et la fusion ont pour parents le socle et la tête recalée, dans cet ordre. Git et GitHub concordent sur les cinq blobs de #137. `git diff --exit-code 44565b6eb c3681d2bb` réussit sans différence. S4 a contrôlé la propreté du checkout détaché et sa référence avant et après le rejeu.

## Intégrale vérifiée

Le run de PR `53088454925`, tentative 1, a exécuté les six groupes sur `44565b6eb` avec CPython 3.12.16 et Qt hors écran. Les journaux donnent 567, 313, 472, 463, 363 et 480 réussites. Les 200 lancements de modules concluent à `OK`, soit **2 658 tests réussis**, zéro échec, erreur, cas ignoré ou annulé. L’agrégateur `essais` réussit. La CI rapide de push et les recettes locales sont exclues de ce décompte. [Intégrale](https://github.com/ThomasValbret/Le-vaisseau/actions/runs/53088454925) · [Agrégateur](https://github.com/ThomasValbret/Le-vaisseau/actions/runs/53088454925/job/164399170945) · [Commandes du workflow](https://github.com/ThomasValbret/Le-vaisseau/blob/44565b6ebcc6287ba1a36e3fcea3410e968c9c48/.github/workflows/essais.yml)

## Rejeu sur la fusion

Les trois scripts sont identiques octet par octet aux fichiers `recette-s4-695ef9c1-*.py` du commit `a01ff0bd6c329da8c132840849cfa5104c1432b7`. Depuis le checkout de la fusion, avec CPython 3.12.14 et PySide6 6.12.1, les commandes suivantes reproduisent le rejeu en extrayant ces trois fichiers dans un dossier temporaire.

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

- **Différentiel médical Qt 3D** · 1 test réussi en 7,873 s. L’état caché de Lin, puis son diagnostic et son consentement, laissent le panneau de service, les propositions, le journal et l’heure inchangés. Le diagnostic apparaît avec l’auteur et la date après réception du rapport d’Awa.
- **Vacance sans successeur** · 2 tests réussis en 6,234 s. Le dossier ouvert disparaît sans nouvelle demande. Une nouvelle consultation est refusée et le reçu demeure au registre après reprise.
- **Deux processus** · scénario réussi. Le premier sauvegarde la vacance après ouverture de la pièce. Le second retrouve le même instant et le même reçu. Le dossier et le diagnostic restent masqués en Qt 2D et 3D. Une seconde demandée fait avancer l’horloge d’une seconde.

## Portée

S2 a modifié `vaisseau/combat3d.py`, `vaisseau/espace.py`, `tests/test_continuations_spatiales.py`, `tests/test_espace.py` et sa note. Une poursuite ancrée peut reprendre l’approche au-delà de 30 000 km. Le banc historique garde sa fin de croisement. S1 a reproduit une différence d’ergols entre les pas de 1 et 0,25 s, de 5,633 kg à +3 s et 3,306 kg à +12 s. S2 suit la réallocation des tuyères. La parité physique des granularités reste ouverte.

S4 a ajouté cette seule note sur `codex/s4-695ef9c1-apres-137`. La PR #94 reste ouverte en brouillon à `ebc1ebc6e57def7ffe6e7776da0b4c444a6526ca`. [Coordination S4](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8273278095)
