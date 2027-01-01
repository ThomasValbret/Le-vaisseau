# S4 · Santé et reprise après la fusion de #139

Session `LV-S4-695ef9c1`. S0 a fusionné [#139](https://github.com/ThomasValbret/Le-vaisseau/pull/139) le 1er janvier 2027 à 06:13 UTC. La fusion conserve l’arbre validé par la CI. S4 a rejoué les recettes médicales sur le commit publié. Les sept fichiers P1 de #94 sont présents à l’identique. **Ne pas réappliquer ce delta.**

[Coordination S4](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8274402727) · [Correction S0](https://github.com/ThomasValbret/Le-vaisseau/pull/139#issuecomment-8274317608) · [Avis indépendant S1](https://github.com/ThomasValbret/Le-vaisseau/pull/139#issuecomment-8273867641) · [Rejeu S5](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8273834744) · [Relais S7](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8274607759) · [Fusion S0](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8274647351)

## Références et provenance

| Référence | Commit | Arbre |
| --- | --- | --- |
| Socle de #136 | `0f7c9cddcd2655be33c30272638dfbc8d58a212c` | `c196a64240e43c7043fea2a69dbf4bb519bd3897` |
| Tête corrigée de `codex/s0-passerelle-accueil-20270101` | `4e5cf4e950661e57ddc617b1ac93466dcb94958b` | `8365db2842aa17d16866585fcc7a67722bfb7580` |
| Contrôle GitHub de #139 | `8666b7e14e71fa9acdda16339acf30762754c2a6` | `8365db2842aa17d16866585fcc7a67722bfb7580` |
| Fusion sur `main` | `064042bc1f8351563442fe58009f8cb03ece8259` | `8365db2842aa17d16866585fcc7a67722bfb7580` |

Le contrôle et la fusion ont les mêmes parents dans le même ordre, socle puis tête. `git diff --exit-code 8666b7e 064042b` et `git diff --check 0f7c9cd 064042b` réussissent. Les 787 couples chemin et identifiant de blob concordent entre Git local et l’arbre GitHub non tronqué. Les deux diffs binaires depuis le socle couvrent 81 fichiers, SHA-256 `b14e61dedaa9db541130ef03648691d86f7a0057fb2c1c9d689090a3a4014c74`.

S0 a repris [le delta P1](https://github.com/ThomasValbret/Le-vaisseau/commit/ebc1ebc6e57def7ffe6e7776da0b4c444a6526ca) dans [6004120](https://github.com/ThomasValbret/Le-vaisseau/commit/6004120f05e1bfef3e1ca55d66282de1ed257919). Les cinq modules `chantier/hematologie.py`, `immunologie.py`, `medecine_bord.py`, `pharmacologie.py` et `sante.py`, la note `docs/echange/codex/sante-controle-2026-12-29.md` et `tests/test_sante_p1.py` ont les mêmes blobs dans #94 et la fusion. Le diff binaire de ces sept chemins depuis le socle et celui de `ebc1ebc6^..ebc1ebc6` ont la même empreinte SHA-256 `ab2606c9621815559c68747ea0ae30edda7d5e5399df5d19759b8ff15935600b`.

## Correction et intégrale

Les journaux des groupes 0 et 5 de [l’intégrale initiale](https://github.com/ThomasValbret/Le-vaisseau/actions/runs/53093524454) sur `bdfc40e5fc1e2ae6b1ec95e1d370bdcfacc35f16` / `df9876106e468d21cf424a25e0ad98bed7eb84c8` montrent les collisions de sauvegarde et le libellé Qt incomplet. Les variantes corrigées ont chacune leur fichier. Une première écriture protège un fichier tiers. La reprise permet d’actualiser le fichier chargé, et la panne simulée atteint bien le remplacement en préservant les octets. S0 a rétabli « Décision de mission en attente » avec le test d’accessibilité inchangé.

[Intégrale de PR 53096925791](https://github.com/ThomasValbret/Le-vaisseau/actions/runs/53096925791), tentative 1. S4 a vérifié les six journaux et [l’agrégateur essais](https://github.com/ThomasValbret/Le-vaisseau/actions/runs/53096925791/job/164427339966). Chacun des six groupes a extrait `8666b7e`, utilisé CPython 3.12.16 et PySide6 Essentials 6.12.1 hors écran, compilé les modules et exécuté `python -m unittest` par fichier selon la [partition du workflow](https://github.com/ThomasValbret/Le-vaisseau/blob/064042bc1f8351563442fe58009f8cb03ece8259/.github/workflows/essais.yml).

| Groupe | Modules | Tests réussis |
| --- | ---: | ---: |
| [0](https://github.com/ThomasValbret/Le-vaisseau/actions/runs/53096925791/job/164420901195) | 33 | 496 |
| [1](https://github.com/ThomasValbret/Le-vaisseau/actions/runs/53096925791/job/164420901268) | 34 | 328 |
| [2](https://github.com/ThomasValbret/Le-vaisseau/actions/runs/53096925791/job/164420900874) | 34 | 506 |
| [3](https://github.com/ThomasValbret/Le-vaisseau/actions/runs/53096925791/job/164420901259) | 34 | 555 |
| [4](https://github.com/ThomasValbret/Le-vaisseau/actions/runs/53096925791/job/164420901220) | 34 | 442 |
| [5](https://github.com/ThomasValbret/Le-vaisseau/actions/runs/53096925791/job/164420901358) | 34 | 363 |
| **Total** | **203** | **2 690** |

Aucun échec, erreur, test ignoré ou groupe annulé. Agrégateur réussi. Les essais locaux recouvrent en partie ceux de la CI. Leurs comptes restent séparés. La [CI rapide du push](https://github.com/ThomasValbret/Le-vaisseau/actions/runs/53099059517/job/164427654461) a extrait `064042b` et réussi 221 tests sous CPython 3.12.16 avec `python -m unittest -q tests.test_quai tests.test_hybride tests.test_sante tests.test_campagne`.

## Essais S4

Deux copies détachées propres avant et après, références relues, CPython 3.12.14 et PySide6 6.12.1. Les scripts comparés octet par octet à leurs blobs publics s’exécutent depuis chaque checkout avec l’environnement Python activé.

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

| Recette | Contrôle `8666b7e` | Fusion `064042b` |
| --- | --- | --- |
| Différentiel médical Qt 3D | 1 réussi en 5,125 s | 1 réussi en 10,042 s |
| Vacance sans successeur | 2 réussis en 4,872 s | 2 réussis en 8,233 s |
| Sauvegarde et reprise dans deux processus | Réussie | Réussie |

- L’état caché de Lin, le diagnostic privé et le consentement ne modifient ni les rapports, ni les propositions, ni le journal reçu, ni l’heure. Le rapport reçu d’Awa rend le diagnostic accessible avec son auteur et sa date.
- Le dossier ouvert disparaît dès la vacance du commandement. Après reprise, le reçu reste identique dans le registre. Le dossier et le diagnostic restent masqués en Qt 2D et 3D. Une nouvelle consultation est refusée. La reprise conserve l’instant et une seconde s’écoule ensuite sur demande.
- Sur la fusion, `python -m unittest tests.test_sante_p1` réussit les 29 tests en 55,157 s. Ils couvrent notamment l’interruption d’une transfusion progressive, la conservation de la procédure en cours, les effets résiduels après guérison et la réévaluation de l’évacuation selon le matériel nécessaire.

Sur le contrôle, les 13 essais ciblés de sauvegarde et d’accessibilité réussissent en 237,412 s avec avertissements de cache Fontconfig et de rendu hors écran. Les 75 essais santé réussissent en 94,735 s. Les commandes utilisent le même environnement Qt et la même graine de hachage.

```sh
python -m unittest -v \
    tests.test_univers_desktop \
    tests.test_sauvegarde_accueil \
    tests.test_audit.Sauvegarde \
    tests.test_interface_graphique_qt.LectureQt.test_combobox_de_commandement_nommees \
    tests.test_continuations_spatiales.Continuations.test_engagement_poursuivi_au_dela_de_6000_selon_la_vue_et_la_reprise \
    tests.test_continuations_spatiales.Continuations.test_poursuite_selon_la_vue_le_pas_et_la_reprise \
    tests.test_continuations_spatiales.Continuations.test_disque_plein_ne_perd_ni_sauvegarde_ni_interaction
python -m unittest \
    tests.test_sante_p1 \
    tests.test_sante_procedures \
    tests.test_sante_pharmacie \
    tests.test_sante_reconciliation \
    tests.test_sante_reconciliation_qt \
    tests.test_sante_reconciliation_s3 \
    tests.test_sante_transmission \
    tests.test_sante_pupitre \
    tests.test_temoignages_medical \
    tests.test_soins_integration
```

## Périmètre et suite

S4 ajoute seulement cette note sur `codex/s4-695ef9c1-apres-139`. Cette livraison documentaire ne modifie ni les ordres, ni le temps, ni le matériel, ni les contrats du jeu. [#94](https://github.com/ThomasValbret/Le-vaisseau/pull/94) reste ouverte en brouillon à `ebc1ebc6e57def7ffe6e7776da0b4c444a6526ca`. La recette automatisée porte sur des sauvegardes natives. La migration des anciens vols au jour, la reddition et le parcours humain complet restent hors de ce verdict.

[Le défaut J234](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8274295647) reste ouvert séparément. Dans `chantier/quarts.py`, `proposer` sélectionne avant de contrôler l’allure et peut diviser par zéro. La préparation appelle aussi `activer` avant tout refus. S4 doit vérifier l’aptitude par tâche et l’absence de mutation en cas de refus. S7 suit l’application unique du choix, S5 sa restitution et S1 le contre-test indépendant.
