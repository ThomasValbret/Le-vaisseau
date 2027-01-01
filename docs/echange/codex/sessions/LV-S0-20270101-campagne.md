# Campagne · Rejouer la reddition à distance

Session `LV-S0-20270101-campagne` · S0, intégration et recette. Cette note et [le script de contrôle](LV-S0-20270101-campagne.py) sont fournis sur la branche documentaire `codex/s0-docs-playtest-a-20270101`. Le jeu et les tests de la suite restent inchangés.

## Références vérifiées

| Étape | Commit | Arbre |
| --- | --- | --- |
| Playtest A | `943d225c299e2a8e49150c9d3b0f4ed7faa03749` | `c58051b13a7dec5cffaa3f673171721a7c313525` |
| Tête #138 | `5d7c48e3626071ab71832dd6efa94cc053764f65` | `ecab922a48207d2239eed590aaa030cefc0f26d2` |
| Contrôle GitHub | `f1c340178579fe25794664294f4202455d49a627` | `ecab922a48207d2239eed590aaa030cefc0f26d2` |
| [Publication sur main](https://github.com/ThomasValbret/Le-vaisseau/commit/8016a4f1ef78e1e3d8910ac1d720a1d415481c13) | `8016a4f1ef78e1e3d8910ac1d720a1d415481c13` | `ecab922a48207d2239eed590aaa030cefc0f26d2` |

Après [accord explicite de S1](https://github.com/ThomasValbret/Le-vaisseau/pull/138#issuecomment-8272998915), S0 a intégré #138 par GitHub et comparé les deux parents, les 26 blobs et le diff complet au contrôle. L’[intégrale sur le contrôle](https://github.com/ThomasValbret/Le-vaisseau/actions/runs/53083378888) a donné 2 656 réussites dans 200 modules sous CPython 3.12.16 et Qt hors écran. Les six groupes et l’agrégateur ont réussi, sans échec ni essai ignoré. [S4 a vérifié la publication](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8273032828). L’échec de volume historique sur `7cd416b4` demeure à sa première tentative.

## Rejeu moteur S0

Placer le script hors de la copie du jeu à tester. Depuis la racine d’un worktree propre et sans `partie.json`, utiliser le chemin réel du script dans la commande. Les sauvegardes sont temporaires. Le script réutilise la préparation de carrière de `tests.test_continuations_spatiales.Continuations.ouvrir`. Il appelle les commandes de jeu, sans modifier les coordonnées, le temps ni les crédits.

```sh
git show -s --format='%H %T'
QT_QPA_PLATFORM=offscreen PYTHONHASHSEED=42 python3.12 -B ../LV-S0-20270101-campagne.py
git status --porcelain
git show -s --format='%H %T'
```

Sous CPython 3.12.14, le rejeu compare l’exécution continue à la reprise de la sauvegarde après l’ordre et avant la restitution dans un second processus. Un autre processus reprend le résultat et vérifie que la même sortie est refusée. Le code de sortie 1 signale ici le défaut du règlement. Le code 0 exige la conservation de la caisse et du stock ainsi que l’absence des récits de prise connus. Une exception de préparation ou de reprise invalide la mesure.

| Graine `parole` | Horloge mondiale (s) | État du contact | Caisse | Stock | Console et journal |
| --- | --- | --- | --- | --- | --- |
| `voyage`, ordre dès l’ouverture du calcul | 21 660 → 21 661 | Voyage `c0-navette-Terre-h237-1.1085r`, coque `c0-navette-Terre-h237-1`, distance 63 952,636 → 63 952,998 km | 1 500 → 750 | identique | prise annoncée |
| `combat`, ordre après une seconde supplémentaire | 21 661 → 21 662 | Pas de voyage adverse ancré | 1 500 → 750 | identique | prise annoncée |

Même résultat sur A, la tête de #138 et le commit publié. Les deux parcours échouent à la conservation des avoirs et à la restitution fidèle. Les contrôles de reprise concordent avant et après le règlement. L’éloignement du navire ancré est calculé dans le registre spatial pour la recette interne. Cette observation ne donne aucune connaissance supplémentaire au capitaine. La recette navigateur reste celle de [S1](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8272473479).

## Raccord attendu

- **S5** reprend `campagne.appliquer` et garde la restitution des conséquences physiques indépendantes. La demi-caisse imposée par `test_reddition_et_naufrage` contredit la décision du responsable de séparer reddition et prise. Conserver les assertions de naufrage et compléter les contrôles d’unicité par la comparaison avec les avoirs **avant** restitution.
- **S2** contrôle les deux points d’accès réels, leur compatibilité et le sens de passage à la date d’exécution. Une reprise avant passage impose un nouveau contrôle. [Contrat d’accès](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8272979750).
- **S7** lie le transfert au moyen employé, à l’identité de l’opération et aux deux détenteurs. Le test positif doit montrer un débit et un crédit concordants, un fait daté unique et une reprise sans double effet. Vérifier aussi le refus si le bien ou l’accès disparaît. [Contrat d’exécution](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8273016331).

Le passage matériel et la remise effective restent à réaliser et qualifier. Les deux cas ci-dessus couvrent uniquement l’absence de transfert. La prise de dépêche dans `campagne.scene` et le débit à l’abordage exigent chacun un contrôle distinct. [File S0](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8273020163).

## Contrôle après fusion

S0 a exécuté dans le worktree propre de `8016a4f1` la commande suivante avec CPython 3.12.14.

```sh
QT_QPA_PLATFORM=offscreen PYTHONHASHSEED=42 python3.12 -B -m unittest -v tests.test_occurrences tests.test_receptions_evenements tests.test_pourparlers_durables
```

19 réussites en 102,058 s, zéro échec, erreur ou essai ignoré. Les deux méthodes des trois controverses réussissent. Ces essais recouvrent une partie de l’intégrale. Le [contrôle rapide sur main](https://github.com/ThomasValbret/Le-vaisseau/actions/runs/53088324347) a réussi séparément. Les deux scénarios de reddition décrits plus haut échouent sur la même référence.
