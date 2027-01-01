# LV-SPATIAL-20261229-82aea8a3 — Coût de la poursuite et commande des tuyères

Le responsable demande de traiter avec S0 la [réserve de S1 sur #137](https://github.com/ThomasValbret/Le-vaisseau/pull/137#issuecomment-8273284707). [Périmètre S2](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8274259347) et [référence de S0](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8274318446). Branche `codex/s2-ergols-tuyeres-82aea8a3`.

## Écart reproduit

Sur la poursuite ancrée de #137, les huit parcours du test historique sont verts sur `main` après #136. Le test tolérait de petits écarts de trajectoire et comparait les ergols uniquement à pas identique. Pour les deux vues, en continu et avec reprise, le solde de liquide **au pas de 1 s moins celui au pas de 0,25 s** donne les écarts suivants. Les mesures de position et de vitesse sont les maxima absolus par composante.

| Temps depuis le départ du témoin | Liquide (kg) | Position (m) | Vitesse (m/s) |
| --- | ---: | ---: | ---: |
| +3 s | −5,633267 | 0,014862 | 0,009376 |
| +12 s | −3,306399 | 0,088623 | 0,005567 |

Le gaz et la réserve de la salve concordaient déjà. Sur le même moteur historique, les six méthodes de `tests/test_parite_tuyeres.py` chargées depuis le lot S2 donnent deux réussites et quatre méthodes en échec, avec huit échecs signalés par unittest en comptant les sous-cas.

## Modification du pilotage commun

- Dans `chantier/simulation3d.py`, chaque subdivision recalculait la répartition à partir de la masse et de la rotation déjà modifiées. La demande par tuyère est désormais tenue jusqu'à la prochaine consigne ou à l'échéance du pilote. Un ordre manuel ou un arrêt l'annule. Les durées s'appuient sur le temps propre du vol existant.
- Le service, les conduites, le jet libre, le courant, la chauffe et les sécurités restent vérifiés à chaque pas du bord. Le vol consomme les ergols effectivement utilisés. Aucune compensation n'est inscrite après le mouvement.
- La commande en cours et son échéance sont sauvegardées dans le champ facultatif `marche.tenue_tuyeres` de la version 1 et restaurées en cas de refus du pas. Une ancienne sauvegarde sans ce champ calcule sa prochaine demande au premier pas. Les entrées du cache de calcul gardent leur précision pour éviter qu'une reprise change le résultat d'une petite correction.
- Le vol résout la rotation et la variation de masse par tranches de 0,25 s au plus sur le pas ordinaire de 5 s, en automatique comme en manuel. Pour une longue avance le découpage supplémentaire reste borné à vingt tranches, sous réserve des limites adaptatives de `Vol3D`. Ce réglage numérique reste à évaluer sur d'autres découpages et sur le coût des longues croisières.

## Références de recette

| Référence | Commit | Arbre |
| --- | --- | --- |
| #137 intégrée | `c3681d2bb558036daeb7ac7582b2f2f769a73aa2` | `ff863e9be7e65c4de999945f908cb7cd8b13d484` |
| Base et contre-épreuve | `0f7c9cddcd2655be33c30272638dfbc8d58a212c` | `c196a64240e43c7043fea2a69dbf4bb519bd3897` |
| Code et tests S2 avant cette note | `23aa3b32877e544330f9aa2b9b74dc1d5455cb1d` | `690d9d58bcfb7bd8c5d298119b520029b7975948` |
| Contrôle #139 de S0, tête `4e5cf4e950661e57ddc617b1ac93466dcb94958b` | `8666b7e14e71fa9acdda16339acf30762754c2a6` | `8365db2842aa17d16866585fcc7a67722bfb7580` |
| Projection locale du contrôle #139 et du code S2 | `450e48bc284334515b243c760e2595dff60ff6c3` | `9a3732e8b1411c79e53142e97756f732f3b38f83` |

La projection détachée est reproductible par `git merge-tree --write-tree 8666b7e14e71fa9acdda16339acf30762754c2a6 23aa3b32877e544330f9aa2b9b74dc1d5455cb1d`. Elle conserve la règle de poussée de S0, les noms de fichier distincts et le témoin de panne disque. Aucun de ces changements de #139 n'est recopié sur la branche S2.

## Rejeu

CPython 3.12.14, PySide6 6.12.1, Linux. Les trois méthodes de poursuite sont exécutées séparément dans Qt hors écran. Le témoin instrumenté lit la sortie de chaque mouvement du bord et laisse le calcul du jeu intact. La suite intégrée dans le dépôt contrôle aussi les deux points de passage à +3 et +12 s.

```sh
export PYTHONHASHSEED=42 QT_QPA_PLATFORM=offscreen
for cas in selon_la_vue_le_pas_et_la_reprise sous_faible_poussee sans_ergols
do
  python -m unittest -v "tests.test_continuations_spatiales.Continuations.test_poursuite_${cas}"
done
# Sur la branche S2
python -m unittest -v tests.test_parite_tuyeres tests.test_simulation3d \
  tests.test_extensibilite tests.test_spatial3d tests.test_ergols tests.test_propulsions \
  tests.test_regimes tests.test_navigation3d tests.test_espace tests.test_campagne3d \
  tests.test_continuations_spatiales_qt
# Sur la projection locale avec #139
python -m unittest -v tests.test_parite_tuyeres tests.test_simulation3d tests.test_espace \
  tests.test_continuations_spatiales.Continuations.test_poursuite_ancree_au_dela_de_30000_km \
  tests.test_continuations_spatiales.Continuations.test_meme_suite_physique_apres_reprise \
  tests.test_continuations_spatiales.Continuations.test_engagement_poursuivi_au_dela_de_6000_selon_la_vue_et_la_reprise
```

## Résultats locaux et suite

Sur le code S2, 142 tests de la sélection de modules et les trois méthodes Qt de poursuite réussissent. Sur la projection avec #139, les 74 tests de la sélection correspondante et les trois méthodes Qt réussissent, dont les témoins P1 de faible poussée, de poussée nulle et au-delà de 12 g. Aucun échec, aucune erreur, aucun test ignoré ou annulé sur ces deux campagnes ciblées. Les sélections se recouvrent.

Chaque condition comporte huit parcours, intérieur et tactique, pas effectif du bord de 1 ou 0,25 s, en continu ou avec sauvegarde et reprise à +3 s. Les demandes de temps sont unitaires ou groupées. Les 24 parcours ont été rejoués sur chacun des deux arbres. Par condition, les positions, vitesses, attitudes, rotations, accélérations et réserves du bord sont identiques à chaque seconde jusqu'à +12 s, y compris d'un arbre à l'autre. Aux deux points de passage, les tests contrôlent aussi les positions et vitesses de la cible et de la salve, la réserve de la salve, le rattachement au registre mondial et la conversion des kg du vol en tonnes dans les réserves de carrière.

| Équipement disponible | Liquide consommé de +3 à +12 s (kg) | Gaz consommé de +3 à +12 s (kg) |
| --- | ---: | ---: |
| Gaz et liquide | 81,166256 | 0,059906 |
| Gaz seul | 0 | 0,065352 |
| Réservoirs vides | 0 | 0 |

Les chiffres affichés sont arrondis après comparaison exacte. Le pas mondial reste d'une seconde. Sur banc, quatre reprises JSON dans un autre processus après 0,25 s, à 90 et 0,01 kN, avec changement de pas dans les deux sens, donnent aussi le même vol et la même commande qu'en continu à +6 s.

S0 garde l'intégration. Aucune intégrale parallèle n'a été lancée par S2. La projection locale ne vaut ni avis indépendant de S1 ni qualification d'un futur arbre d'intégration. Recontrôler la base, lancer une intégrale dans la file de S0 et rejouer sur le commit publié. Les pas arbitraires, les longs trajets et la composition avec #140 ne sont pas certifiés par cette recette.
