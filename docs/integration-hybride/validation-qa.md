# Validation

Les essais se lancent par `python3 -m unittest`.

## Suite complète

Après les lots de marche, de feu, de stocks et de combat 3D sur la carrière, `QT_QPA_PLATFORM=offscreen python3 -u -m unittest` :

```
Ran 1019 tests in 1270.927s
OK
```

Après le pas `_pas_possible`, le passage d'abordage par le volume, et la soute de `Combat3D` :

```
Ran 1022 tests in 1274.413s
OK
```

Passe précédente, après la réunion de `origin/main` (`2a2eb22`) : 1011 essais, succès, en 1274,060 s.

Essais ciblés de ces lots : `tests.test_hybride`, `tests.test_simulation3d`, `tests.test_campagne`, `tests.test_abordage`, `tests.test_jeu`, `tests.test_desktop`, `tests.test_desktop_3d`, `tests.test_quarts`, `tests.test_objets_bord` : 137 essais, succès.

Essais ciblés suivants : `tests.test_hybride`, `tests.test_abordage`, `tests.test_jeu`, `tests.test_campagne`, `tests.test_quarts`, `tests.test_assaut` : 115 essais, succès.

Preuves nouvelles :

- un passage fermé dans le volume retire le voisin de la marche ;
- un feu entouré de parois fermées ne gagne aucune case ;
- colmater depuis la carrière retire un composant des piles ;
- `Combat3D` s'ouvre sur la carrière en route, une reddition s'écrit par `campagne.appliquer` ;
- un abordage expose le nombre de cases du volume converti ;
- un aviso déclare plus d'un étage, et la page lit `plan.etages` ;
- un pas depuis une case respirable refuse une case voisine sans air ;
- un abordage ne joint deux compartiments que s'il existe un chemin dans le volume ;
- `Combat3D` reprend la réserve de missiles de la carrière, et une reddition ne vide pas les composants.

## Comparaison du monde

Carrières à quai, mode jour, graines `parole`, `suite` et `7`. Base historique : commit `b50399f` (PR 33, 34, 36 et 35 réunies, sans le branchement 3D). Horizons : 1 mois, 1 an, 5 ans, 10 ans, 50 ans. Cent ans aussi pour `parole`.

Le jour, les crédits, les relations, le hash du monde, le hash de la société (populations, stocks, savoirs, organisations, pouvoir, ententes), le journal et l'équipage sont identiques.

Écart expliqué : la physique 3D n'avance pas dans `_un_jour`. Elle suit les quarts. Cette comparaison ne dit donc pas qu'un voyage minute par minute de cinquante ans resterait identique.

## Lot d'intégrité, santé et rectification

Sur l'arbre local encore non poussé, avant les poignées et la soute persistante :

```
QT_QPA_PLATFORM=offscreen python3 -u -m unittest -q
Ran 1127 tests in 1752.202s
OK
```

Ce résultat ne couvre pas les changements suivants. Après les poignées, la soute migrée une fois et la clôture sans reconstruction :

```
python3 -m unittest -q tests.test_hybride tests.test_campagne tests.test_simulation3d
Ran 87 tests in 30.244s
OK
```

`tests.test_hybride` seul : 55 essais, succès. `tests.test_sante` avait déjà passé 87 essais avant ce lot. La suite complète n'a pas été relancée après ces corrections.

## Playtest de cette séance

Parcours automatique sur `python3 -m vaisseau --jouer` : accueil, commandement à quai, port, départ, voyage, combat de corsaire fini en croisement. Vue 3D capturée à part. Pas de séance humaine. L'abordage n'a pas été atteint.

## Non vérifié

- Playtest humain.
- Arrivée physique.
- Voyage de carrière minute par minute sur plusieurs années.
- Un même combat sur la page et dans `--desktop`.
- Marche 3D par `Simulation3D.chemin`, et trajet qui dépend des bottes.
- `Combat3D` sous la même limite d'accélération que le combat de la page.
