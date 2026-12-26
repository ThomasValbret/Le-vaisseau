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

## Lot `afd3134`

Les essais ci-dessous ont été faits sur le code de `afd3134`. Les commits suivants de registre ne changent pas ce code.

- `tests.test_quai.Chantier.test_un_rectangle_se_pose_se_voit_et_se_defait` : succès. L'estimation de chantier ne change plus la partie.
- `tests.test_quai.Chantier`, `tests.test_hybride.Pesanteur`, lancement sans option : 45 essais, succès.
- Le premier voyage Terre–Lune atteint l'enveloppe, la décision d'arrivée, puis la Lune.
- La vue de carrière ne montre une personne ou un feu que s'ils sont connus. Le banc `Partie3D` montre encore tout le volume. Un trajet sans prises dure plus longtemps.
- Un drone abîmé en combat revient à l'atelier avec ses dégâts et son identité.
- Essais ciblés : chantier, voyage, modes de navigation, brouillard, durée des prises, `tests.test_jeu`, `tests.test_desktop_3d` : 28 essais, succès.

La suite complète n'a pas été relancée sur cette révision. La CI de `bd6025c` avait échoué sur l'estimation de chantier ; ce défaut est corrigé dans `afd3134`.

## Lot `0c2d4e0`

Sur la révision `0c2d4e0` :

- Hors de vue, la page garde le dernier repos connu. Un repos qui change ensuite n'apparaît pas.
- Une reprise ne repose pas les prises `guide_fils` retirées après la première pose.
- Essais : `tests.test_cameras`, chantier du quai, `tests.test_jeu.Bord`, brouillard Qt, sauvegarde avec volume, rectangle de chantier : succès.

La suite complète n'a pas été relancée. Le résultat CI de `0c2d4e0` n'est pas encore repris dans ce registre.

## Lot `586a018`

Sur la révision `586a018`, la pesée suit la poussée obtenue du volume. `tests.test_campagne.Accelerations`, le combat de page, la manœuvre de combat et `tests.test_espace` : succès. La suite complète n'a pas été relancée.

## Lot `cabb6f0`

Essais ciblés sur le code de `cabb6f0` :

- le premier voyage Terre–Lune atteint l'enveloppe ;
- la position solaire est celle de `Vol3D` ;
- en combat, la poussée obtenue dépasse la croisière, puis les tuyères reviennent au régime de croisière ;
- `tests.test_campagne.Accelerations`, le combat de page, l'axe de poussée, les modes de navigation et `tests.test_interface` : succès.

La suite complète n'a pas été relancée.

## Lot `a0e9be5`

Sur `a0e9be5`, la validation rapide a réussi. La validation complète `essais` a été annulée. Ce n'est pas une suite complète réussie. La suite locale n'a pas été relancée sur cette révision.

## Passe de fin de session

Révision de départ de l'audit : `e2194fe`. Les essais ci-dessous ont été lancés sur le code local non encore publié, après les corrections de masse, d'ergols et de vol.

Faits vérifiés :

- `tests.test_extensibilite`, `tests.test_plan3d.Parois`, `tests.test_simulation3d` : 34 essais, succès, 3,9 s ;
- `tests.test_extensibilite`, `tests.test_simulation3d`, `tests.test_spatial3d`, `tests.test_effort` : succès après le réglage de l'allocateur ;
- masse à sec de *La Parole* : 1 981,525 t ; chargée : 2 041,525 t ; ergols vides restent vides ; une liste de prises vide ne recrée pas la masse ;
- 30 minutes de voyage après départ : 14,5 s de calcul, cap tenu.

Relevé local du voyage Terre–Lune, graine `trace`, même code : jour 4, 1 091,9 s de calcul, 993,5 m, 1,578 m/s, 191 058 pas, 58,427 t d'ergols, `arrivee: True`.

Avant publication, sur ce même code local : `tests.test_extensibilite`, `tests.test_plan3d.Parois`, `tests.test_simulation3d`, `tests.test_spatial3d`, `tests.test_effort` : 54 essais, succès, 4,3 s. Les essais `test_le_freinage_commence_avant_la_distance_optimiste` et `test_l_approche_terminale_entre_dans_l_enveloppe` : succès. L'essai officiel du premier voyage n'est pas cité ici tant qu'il n'a pas rendu son verdict.

La suite complète n'a pas été relancée. Les anciennes lignes « suite complète OK » ne valident pas cette révision.

## Construction matérielle, branche fille

Sur le code local de `cursor/construction-materielle-ec88`, après le point de reprise `7fdac0c` :

- `tests.test_construction`, `tests.test_extensibilite`, `tests.test_spatial3d`, `tests.test_plan3d.Parois`, `tests.test_simulation3d`, `tests.test_effort` : 71 essais, succès ;
- `tests.test_construction` plus sauvegarde et vue : 21 essais, succès ;
- masse chargée inchangée à l'ouverture : 2 041,525 t ;
- `tests.test_hybride` hors voyage long : 95 essais, 1 échec préexistant `test_un_pas_trop_cher_finit_par_passer`.

La suite complète n'a pas été relancée. Le voyage long n'a pas été relancé : le vol n'a pas changé de loi.

Après emprises, pose payée et traversées, sur le code local suivant `3d7c871` :

- `tests.test_construction` : 21 essais, succès ;
- construction, extensibilité, spatial, parois, simulation, effort, deux sauvegardes hybrides : 77 essais, succès.

La CI de la PR 42 n'est pas encore un verdict. La suite complète n'a pas été relancée.

## Non vérifié

- Playtest humain.
- Voyage de carrière minute par minute sur plusieurs années.
- Un même combat sur la page et dans `--desktop`.
- Suite complète sur la révision candidate.
- Retrait de `--texte` et du banc `Partie3D` : le lancement normal ouvre déjà la carrière ; ces exercices restent joignables.
- Verdict de `test_le_premier_voyage_atteint_l_enveloppe` s'il n'a pas encore fini.
- Superposition d'un effort déclaré, y compris une fiche `effort`, sans reconstruire le vol.

## Reprise de la masse, du guidage et de l'air

Les masses des sections précédentes datent d'avant cette reprise. *La Parole* pèse maintenant 921,775 t à sec et 981,775 t chargée : les parois créées par la conversion sont des peaux, plus des blindages.
