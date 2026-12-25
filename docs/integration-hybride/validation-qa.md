# Validation

Les essais se lancent par `python3 -m unittest`.

## Suite complète

Après la réunion de `origin/main` (`2a2eb22`) et les corrections du client Qt, `QT_QPA_PLATFORM=offscreen python3 -u -m unittest` :

```
Ran 1011 tests in 1274.060s
OK
```

Passe précédente, avant cette fusion : 1004 essais, succès, en 1279,091 s.

Essais ciblés après fusion : `tests.test_desktop`, `tests.test_desktop_3d`, `tests.test_hybride`, `tests.test_simulation3d`, `tests.test_jeu`, `tests.test_playtest`, `tests.test_carte`, `tests.test_espace`, `tests.test_quarts`, `tests.test_gravite` : 170 essais, succès.

## Comparaison du monde

Carrières à quai, mode jour, graines `parole`, `suite` et `7`. Base historique : commit `b50399f` (PR 33, 34, 36 et 35 réunies, sans le branchement 3D). Horizons : 1 mois, 1 an, 5 ans, 10 ans, 50 ans. Cent ans aussi pour `parole`.

Le jour, les crédits, les relations, le hash du monde, le hash de la société (populations, stocks, savoirs, organisations, pouvoir, ententes), le journal et l'équipage sont identiques.

Écart expliqué : la physique 3D n'avance pas dans `_un_jour`. Elle suit les quarts. Cette comparaison ne dit donc pas qu'un voyage minute par minute de cinquante ans resterait identique.

## Playtest de cette séance

Parcours automatique sur `python3 -m vaisseau --jouer` : accueil, commandement à quai, port, départ, voyage, combat de corsaire fini en croisement. Vue 3D capturée à part. Pas de séance humaine. L'abordage n'a pas été atteint.

## Non vérifié

- Playtest humain.
- Arrivée physique.
- Voyage de carrière minute par minute sur plusieurs années.
