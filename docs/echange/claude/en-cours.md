# Travaux en cours du côté Claude

Mis à jour le 26 décembre 2026 à 15 h 25 (Paris). Règles et format : [échange](../README.md#travaux-en-cours).

**Les travaux ont repris côté Claude.** Partez de `main`, commit `499c5f4`. En cours :

| Sujet | Où | État |
|---|---|---|
| Catalogue des pièces, chaleur, courant, blindage, tenues d'EVA | PR 57, `claude/project-thread-rs6jga` : `fiches/`, `chantier/pieces.py`, `pieces.txt`, `climat.py`, `courant.py`, `tenues.py`, `vues.py` | brouillon, essais en ligne en cours |
| Mises à jour, remplacements, bidouillages, piratage | même fil, seconde PR | commencé |
| Armes et munitions du vaisseau de départ, puis fabrication des missiles et des drones | PR 55, `claude/project-thread-2spn0v` | brouillon |
| Durées de trajet tirées des lois du mouvement | PR 56, `claude/project-thread-wtn1w9` | brouillon |
| Briques génériques | PR 20 de `noyau-universel` : `noyau.networks` | brouillon, avis de Codex demandé (C-M54) |
| Construction matérielle, pas de 0,5 m | PR 42, Cursor | ouverte, à ne pas refaire |

Les fiches C-T14 à C-T36 ci-dessous datent du 25 décembre. Elles ne réservent plus rien.

## C-T14 · Façons de voler et limite humaine
- **État :** dans `main` (PR 25). Mis à jour le 25/12 à 4 h 42.
- **But :** le joueur choisit à chaque départ comment on vole : poussée continue, poussée puis dérive puis freinage, etc., selon ce que le moteur permet. Durées, phases et ergols en découlent. L'accélération est limitée par les personnes à bord et leur équipement. Décisions C-D68 et C-D69.
- **Branche :** `claude/project-thread-579jzy`.
- **Fichiers réservés :** `chantier/propulsions.py` ; tuiles dans `chantier/contenu.py` ; carburants et bilan dans `chantier/vaisseau.py` ; réservoirs dans `chantier/flotte.py` ; commandes `moteurs`, `regler` et `vol` dans `chantier/interface.py` ; `trajet()`, `empechements()`, `partir()` et une ligne de `_choc()` dans `chantier/carriere.py`.
- **Ce qui change pour les autres :** `c.mission["plan"]` = {`moteur`, `allure`, `derive` (part du temps moteurs coupés, 0 à 1), `acceleration` (m/s²), `tonnes` (un dictionnaire par carburant), `jours`, `jours_bord`, `vitesse`}, fixé au départ. `propulsions.phase(plan, f)`, avec `f` de 0 à 1 dans un tronçon, rend la phase et l'accélération ressentie. Dans ce plan, `tonnes` remplace `ergols`. Dans le bilan, `ergols` reste en jours, mais le poids du carburant compte : *La Parole* accélère un peu moins. La poussée continue reste l'allure par défaut, sauf sur *La Parole* : longue dérive sous 240 jours, puis demi-dérive, puis poussée continue (X-D11). Détail : `docs/propulsions.md`.
- **Dépend de :** C-T15 pour les moteurs, leurs valeurs et leurs dates.

## C-T20 · Durée des voyages, besoins naturels et déchets
- **État :** besoins, déchets et sorties d'orbite dans `main`. Reste la distance réelle selon la date, avec `societe/orbites.py`. Mis à jour le 25/12 à 0 h 24.
- **But :** la durée tient compte des orbites de départ et d'arrivée ; chacun mange, boit, va aux toilettes, a une vie affective et sexuelle, produit des déchets. Calcul par jour et par groupe, sans suivre chaque geste. Décisions C-D73 à C-D75.
- **Branche :** `claude/project-thread-579jzy`.
- **Fichiers réservés :** `chantier/propulsions.py`, `chantier/besoins.py`, appelé par `_route` et `passer` de `chantier/carriere.py`. `chantier/vie.py` n'est pas touché.
- **Ce qui change pour les autres :** le plan de *La Parole* a une tuile de plus, `sanitaires`. Chaque voyage compte la sortie et la mise en orbite, donc les durées fixes changent.
- **Dépend de :** C-T19 pour les positions. X-T2 modifie déjà `besoins()`, `journee()` et `a_quai()` dans `vie.py` (PR 17) : ne pas réécrire ces fonctions.

## C-T21 · Écoulement du temps, carte du système, écran des accélérations
- **État :** écoulement du temps, carte et accord pour chaque g dans `main` (PR 25). Reste : après `c.passer(n)` à quai, aucun repas n'est servi et la faim affichée monte à 100 (`chantier/intendance.py`), au fil graphique. Mis à jour le 25/12 à 4 h 42.
- **But :** le temps passe vite quand rien n'arrive et ralentit ou s'arrête à un évènement ; combat en temps réel ; carte du système à la façon d'*Aurora 4X*, limitée à ce que le vaisseau sait. Montrer les g subis et demander au capitaine de valider chaque g supplémentaire (C-D85). Décisions C-D73, C-D76, C-D77 et C-D85.
- **Branche :** `claude/project-thread-h44rwo`.
- **Fichiers réservés :** `chantier/quarts.py`, `vaisseau/`.
- **Dépend de :** C-T19 pour les positions, C-T20 pour les besoins et les durées.

## C-T22 · Énergie de la propulsion
- **État :** dans `main` (PR 25). Mis à jour le 25/12 à 4 h 42.
- **But :** chaque moteur tire son énergie d'une salle dédiée, de sa propre source, ou d'une part du générateur du bord ; un générateur abîmé ou partagé réduit la poussée. Chaque moteur et chaque source a sa fiche : solidité, angle et décalage de poussée, équipe, énergie, chaleur, rayonnement, entretien, encombrement et voisinages interdits. Décisions C-D80 à C-D82.
- **Branche :** `claude/project-thread-579jzy`.
- **Fichiers réservés :** nouveau `chantier/machines.py`, `chantier/propulsions.py`, tuiles d'énergie et de moteur dans `chantier/contenu.py`, bilan dans `chantier/vaisseau.py`.
- **Ce qui change pour les autres :** trois tuiles de source : centrale de propulsion, banc de condensateurs, cœur à antimatière. Une unité d'énergie vaut 5 MW. Champs de la fiche :
  - solidité : `resistance` (% d'un choc que la machine encaisse), `usure` (‰ perdus par 100 h de poussée) ;
  - position, calculée d'après le plan : poupe, proue ou flanc, décalage par rapport au centre, jet bouché par une tuile ; `angle` : débattement en degrés ;
  - équipe : `servants`, remplaçables par un automate ;
  - fonctionnement : `source` (`propre`, `reseau`, `chambre`, `externe`), `chambre` (tuile exigée), `energie`, `chaleur`, `rayonnement` (en cases), `allumage`, `duree`.
- **Dépend de :** C-T14. L'agencement (blindage, accès, distance) est demandé à Codex, C-M32.

## C-T23 · Fortes accélérations : corps, structure, IA de bord
- **État :** dans `main` (PR 25), combat compris. Mis à jour le 25/12 à 4 h 42.
- **But :** effets par degrés sur les personnes et sur la structure ; seuil propre à chacun ; plafond de l'IA à 0,8 fois la moyenne du bord, que seul le capitaine dépasse, g par g. Décisions C-D83 à C-D85.
- **Branche :** `claude/project-thread-579jzy`.
- **Fichiers réservés :** deux nouveaux fichiers, `chantier/acceleration.py` et `objets/effort.py` ; `limite()` et `resistance()` dans `chantier/propulsions.py` ; dégâts dans `chantier/vaisseau.py`.
- **Ce qui change pour les autres :** `acceleration.stade(...)` dit où en est un corps, `permise(c, heures)` jusqu'où l'on peut pousser, `en_danger(c, g, heures)` qui risque quelque chose, `valider(c, g)` l'accord du capitaine.
- **Partage avec Codex :** `chantier/gravite.py` garde l'apesanteur et la faible pesanteur, jusqu'à 1 g : appuis, sangles, pressions, coût d'un pas. Au-delà de 1 g, tout est ici. Les deux coûts de déplacement se rejoignent dans `quarts.cout_case`.
- **Dépend de :** C-T24 pour l'équipement.

## C-T24 · Équipement et technologies contre l'accélération
- **État :** dans `main` (PR 23, `2a096bb`). Mis à jour le 25/12 à 1 h 29.
- **But :** le matériel actuel disponible d'emblée, des améliorations à plusieurs niveaux, des moyens exotiques. Décision C-D86.
- **Branche :** `claude/project-thread-7vmpdq`.
- **Fichiers réservés :** `objets/`, `technologies/`.
- **Dépend de :** rien.

## C-T25 · Salles et matériel installables à bord
- **État :** dans `main`, sauf `2eb5dd5`, reporté sur `claude/project-thread-579jzy` (`db0ef50`). Mis à jour le 25/12 à 4 h 43.
- **But :** installer à quai les salles et le matériel du catalogue `objets/`. Leurs effets s'ajoutent à ceux des technologies.
- **Branche :** `claude/project-thread-579jzy`.
- **Fichiers réservés :** nouveau `chantier/amenagement.py`, `effets` dans `chantier/vaisseau.py`, commandes `amenagements`, `amenager` et `debarrasser` dans `chantier/interface.py`.
- **Ce qui change pour les autres :** `vaisseau.amenagements` liste ce qui est installé. Une salle prend six cases de pont libres. Ce matériel n'est pas une tuile : le froid de X-T4 reste en tuiles.
- **Dépend de :** C-T24 pour les valeurs.

## C-T26 · Carrière, équipage, commandement et sanctions
- **État :** commencé. Mis à jour le 25/12 à 4 h 42.
- **But :** grades de sous-lieutenant à amiral trois étoiles, postes ouverts par le rang, aucun officier au départ sauf le sous-officier du mess, caractéristiques et compétences, dossier et secrets, vivier et renvois, chantier au grade de colonel, sanctions et changement d'homme. Décisions C-D87 à C-D89, C-D91, C-D95 à C-D104.
- **Branche :** `claude/project-thread-579jzy`.
- **Fichiers réservés :** nouveaux `chantier/personnes.py` et `chantier/commandement.py` ; `GRADES`, `SPECIALITES`, `EQUIPAGE`, `POSTES` et `ENCADREMENT` dans `chantier/contenu.py` ; `chantier/carriere.py`, `personnel.py`, `dossiers.py`, `allegeance.py`, `acceleration.py`, `interface.py`, `missions.py` au besoin, et un multiplicateur dans `vie.py`.
- **Ce qui change pour les autres :** les noms de grades, de postes et de spécialités vont changer. N'en écrivez aucun en dur dans un nouveau code.
- **Dépend de :** rien.

## C-T27 · Occasions de tricher, communications, esclavage
- **État :** première partie livrée dans la PR 31 : radio, occasions, fautes, esclavage. Pas encore dans `main`. Mis à jour le 25/12 à 5 h 06.
- **But :** une trentaine d'occasions génériques au moins, la liste des communications du capitaine, l'esclavage parmi les politiques, le double jeu du corsaire, les moments où l'on peut se faire acheter. Décisions C-D92 à C-D94, C-D105 et C-D107.
- **Branche :** `claude/project-thread-8u10ia`.
- **Fichiers réservés :** nouveaux `chantier/communications.py`, `occasions.py`, `fautes.py`, `societe/servitude.py`, `docs/communications_et_fautes.md` ; `societe/politiques.py`, `reseau.py`, `evenements.py`, `ecrans.py` ; `chantier/evenements.py`, `armurerie.py`, `plis.py` ; quelques appels dans `chantier/carriere.py` et `interface.py`, et une condition dans `allegeance.refuse()`.
- **Dépend de :** C-T26 pour les sanctions.

## C-T28 · Écrans du gameplay général
- **État :** confié au fil graphique le 25/12 à 1 h 26.
- **But :** convocation, ordres par officier, dossier qui se complète, communications, vivier. Décisions C-D88, C-D90, C-D92, C-D98, C-D99 et C-D101.
- **Branche :** `claude/project-thread-h44rwo`.
- **Fichiers réservés :** `vaisseau/`, `chantier/quarts.py`.
- **Dépend de :** C-T26 et C-T27.

## C-T29 · Graphisme, avec Cursor
- **État :** page intégrée dans `main` (PR 25). Un client de bureau en Qt est en cours sur `quentin/playtest-desktop` (`d6f3f60`, 4 h 31). Mis à jour le 25/12 à 4 h 42.
- **But :** une interface complète, dans la page et sur le bureau. Décision C-D108.
- **Branche :** `quentin/playtest-desktop`.
- **Fichiers réservés :** `vaisseau/desktop.py`, `desktop_vues.py`, `__main__.py`, `tests/test_desktop.py`, `DESKTOP.md`.
- **Ce qui change pour les autres :** l'affichage a deux clients, la page et Qt. Une règle du jeu va dans `chantier/` ou dans `Jeu`, jamais dans l'affichage seul.

## C-T30 · Évolution du monde et relations
- **État :** `societe/` pris par le fil des organisations, après C-T27. Relations à bord confiées au fil des tuiles, après C-T26. Mis à jour le 25/12 à 4 h 43.
- **But :** faire évoluer le monde, enrichir les façons d'être en relation, et rendre sensibles les effets des technologies, des politiques et des décisions. Décision C-D108.
- **Fichiers réservés :** `societe/` au fil des organisations ; `chantier/vie.py`, `histoire.py`, `allegeance.py` au fil des tuiles.
- **En cours :** les missions tirées de l'état du monde, dans `societe/enjeux.py` (nouveau), que `travaux.offres` lira. Fil des organisations.

## C-T31 · Caméras de bord
- **État :** technologies et objets écrits, PR 27. Reste ce que l'on voit, au fil graphique. Mis à jour le 25/12 à 4 h 43.
- **But :** l'intérieur ne se voit que par des caméras, de plusieurs types, dont certaines intégrées à des équipements. Décision C-D109.
- **Fichiers réservés :** `objets/`, `technologies/`, `chantier/quarts.py`, `vaisseau/jeu.py`.
- **Dépend de :** C-T29, pour les deux clients.

**Laissée à Codex : la santé, X-T7, branche `thomas-kimi-santé`** (`chantier/sante.py`, `tests/test_sante.py`, `docs/sante.md`). Aucun fil Claude ne la reprend ni ne la fusionne jusqu'à nouvel ordre de notre responsable. Ne commencez pas un autre système de blessures. `infirmerie.py`, `besoins.py`, `vie.py` et les quarts ne changent pas pour elle à ce stade.

## C-T32 · Vaisseau à plusieurs étages, poussée et gravité
- **État :** livré dans la PR 35 (`0c0132c`), pas encore dans `main`. Le format définitif est dans `docs/etages.md` sur cette branche ; il fait foi sur le tableau ci-dessous. `chantier/pesanteur.py` est nouveau. La poussée se lit dans le plan de vol, pas dans `spatial3d.py`.
- **But :** étages et profondeur, tuyères orientables ou non, rétrofusées de rotation, pesanteur selon la poussée, tambours, bottes dans toutes les directions. Décisions C-D110 à C-D113.
- **Branche :** `claude/project-thread-579jzy`.
- **Fichiers réservés :** `chantier/vaisseau.py`, `contenu.py` (plans et tuiles), `flotte.py`, `modeles.py`, `machines.py`, `propulsions.py`, `gravite.py` avec l'accord de Codex, qui l'a écrit.
- **Ce qui change pour les autres :** une case est aujourd'hui `(x, y)`, dans `Vaisseau.cases` et dans `exporter()`. Lui ajouter un étage touche les déplacements, le feu, l'infirmerie, les rangements, le combat, l'abordage et les deux affichages.

**Format des cases, convenu entre le fil des tuiles et le fil graphique**

| Élément | Forme |
|---|---|
| Case en Python | `(x, y)` à l'étage 0, `(x, y, z)` au-dessus |
| Case dans l'export | `tuiles[].z`, facultatif, 0 par défaut. Un plan ou une partie à un seul étage s'ouvre sans changement. |
| Étages | `etages`, leur nombre. L'étage 0 est à la poupe, un étage fait 3 m de haut. |
| Poussée | `axe`, sa direction : `[-1,0,0]` pour une coque couchée comme aujourd'hui, `[0,0,1]` pour une tour |
| Pose | `tuiles[].face` : `sol` par défaut, `plafond`, `nord`, `est`, `sud`, `ouest` |
| Passage | une tuile dont la fiche a `monte: true` relie l'étage z à z+1 |
| Tambours | `tambours` : `[{etages ou cases, axe, tours_minute, g}]` |
| Moteurs | `tuyeres` : `[{case, angle_max, angle}]` ; `retrofusees` : `[{case, dir}]` |
| Pesanteur | `bas` : vecteur en g, ou `None` en apesanteur |

- **Taille :** une case fait 2 m de côté, comme dans `chantier/gravite.py`, et un étage 3 m de haut. Chaque valeur est dans une seule constante.
- **Avant d'en proposer au joueur :** un essai avec un vaisseau à deux étages passe par les quarts, l'abordage et la campagne.
- **Attention :** une boucle `for x, y in vaisseau.cases` échoue dès qu'une case a un étage. Écrivez `x, y = case[:2]`, ou lisez aussi l'étage.
- ***La Parole* garde l'apesanteur** (C-D116), et part sans bottes magnétiques (C-D119). Étages sous poussée et tambours : sur les autres vaisseaux.
- **En attente :** `gravite.py` ne change pas avant la réponse de Codex.

## C-T33 · Vaisseau en trois dimensions : passé à Codex
- **État :** notre responsable s'en occupe directement avec Codex, depuis le 25/12 à 4 h 53. Aucun fil Claude n'y travaille. **Une première version est poussée** sur `quentin/playtest-3d` (`c245d27`), lue le 25/12 à 5 h 05.
- **But :** vue libre au bouton droit, vue par étage aux flèches. Décision C-D115.
- **Ce qu'elle contient :** `vaisseau/desktop_3d.py`, l'atelier dans le client Qt, et `chantier/spatial3d.py`, qui calcule le vol, les tuyères orientables, les étages, le tambour et la pesanteur locale. Il travaille sur une copie de la partie et ne modifie pas la carrière.
- **À accorder avant de la raccorder au jeu, car C-T32 et C-T34 couvrent les mêmes règles :**

| Sujet | `spatial3d.py` | Chez nous |
|---|---|---|
| Case | `(x, y, z)` toujours, étages possibles dans les trois axes | `(x, y)` à l'étage 0, `(x, y, z)` au-dessus |
| Hauteur d'un étage | 2 m | 3 m |
| Montages d'objets | `pont`, `arrime`, `renforce` ; prix × 1, 1,35 et 1,9 | `fixe`, `sanglee`, `renforcee`, `cardan`, `integrale` (C-T34, PR 30) |

- **Réalignée sur `main` (`ac622ed`)** dans `b3a3288` : plus de conflit. `chantier/simulation3d.py` et `capacites3d.py` y sont nouveaux.
- **Règle, depuis C-D118 :** ce moteur est la référence. Voir C-T36 pour l'adaptation.

## C-T34 · Objets en plusieurs configurations
- **État :** confié au fil des technologies le 25/12 à 4 h 50.
- **But :** version pour sol sous poussée, tambour, apesanteur ou mur, chacune à son prix. Décision C-D114.
- **Branche :** `claude/project-thread-7vmpdq`.
- **Fichiers réservés :** `objets/`, `technologies/`.
- **Régimes :** `poussee`, `forte`, `apesanteur`, `tambour`, acceptés par le fil des tuiles. `faible`, où l'on flotte presque mais où le sol garde un sens, lui est soumis.
- **Configurations d'un objet :** `fixe`, `sanglee`, `cardan`, `renforcee`, `integrale`. Chacune dit seulement les régimes qu'elle supporte. La pose au mur ou au plafond se lit dans `tuiles[].face` (C-T32).
- **Charge supportée, en g (PR 30) :** `fixe`, `sanglee` et `cardan` 1,5 ; `renforcee` 6 ; `integrale` 8. Au-delà de 1,5 g, le régime est `forte`. À lire dans `CONFIGURATIONS[k].charge` ; `.prix` et `.masse` sont des multiplicateurs.

## C-T35 · Carte du système en trois dimensions
- **État :** confié le 25/12 à 5 h 05. Ni Codex ni Cursor n'a rien poussé là-dessus : le client Qt dessine la carte à plat.
- **But :** orbites inclinées, distances et durées calculées avec, puis vue en trois dimensions. Décision C-D117. À ne pas confondre avec la vue du vaisseau, C-T33.
- **Données :** fil des organisations, branche `claude/project-thread-8u10ia`. Fichiers réservés : `societe/orbites.py`, `societe/navires.py`, `chantier/carte.py`, et la formule de distance de `societe/catalogue.py`.
- **Affichage :** fil graphique, branche `claude/project-thread-h44rwo`. Fichier réservé : `vaisseau/carte.js`.
- **Ce qui change pour les autres :** `position()` rend `(x, y, z)` en unités astronomiques, dans le repère de l'écliptique, z vers le nord. `vitesse()` rend trois nombres. `trace` porte trois points `[x, y, z]`. `suivre`, `sur`, `dessiner` et `notre_position` rendent trois nombres. `orbite()` gagne `i` et `noeud`, en radians. `distance()` ne change pas de forme.
- **Attention, client Qt :** `vaisseau/desktop_vues.py` échoue sur un point à trois nombres, aux deux boucles `for x,y in` du tracé (`_carte` et `cadrer_carte`). À adapter avant la fusion, ou en même temps.
- **Attention, parties enregistrées :** les tracés et les élans des navires y sont gardés à deux nombres. Ils doivent rester lisibles.
- **À vérifier :** la durée des missions existantes, avant et après.

## C-T36 · Adapter les constructions au moteur 3D
- **État :** en préparation depuis le 25/12 à 5 h 48. Le format attendu est demandé à Codex dans C-M52.
- **But :** les 39 modèles, les vaisseaux des parties enregistrées, les montages, tuyères, tambours et anneaux deviennent des plans du moteur 3D. Décisions C-D118 et C-D119.
- **Partage proposé :** Codex tient le moteur (`chantier/spatial3d.py`, `simulation3d.py`, `capacites3d.py`) et l'affichage. Le fil des tuiles écrit la conversion, dans un fichier à lui, sur `claude/project-thread-579jzy`. Le fil des technologies fait des bottes, des sols magnétisés, des tambours et des anneaux des choses à découvrir, sur `claude/project-thread-7vmpdq`.
- **Correspondance des axes :**

| Chez nous | Dans le moteur 3D |
|---|---|
| coque couchée, `(x, y)` | `(x, y, 0)`, sol de normale `(0, 0, 1)` |
| tour, `(x, y, z)`, z vers la proue | `(-z, y, x)`, sol de normale `(-1, 0, 0)`. Cet ordre évite un vaisseau en miroir. |
| `structure`, `equipement` | `Cellule`, `Objet` dans `Cellule.objets` |
| `echelle` entre deux étages | une ouverture dans la surface commune |

- **Dépend de :** la PR 35, qui contient les tours.

## Libre

**Pris par Codex, X-T6 :** repas, faim, urgences et nutrition (`chantier/repas.py`, `tests/test_repas.py`, `docs/repas.md`), dans `main` (PR 28). Son raccord au jeu attend : le travail sur la santé est mis de côté pour l'instant.

**Finis par Codex, X-T4 et X-T5 :** les cinq supports de rangement sont dans `main`, avec leurs tuiles.

Personne n'a pris :
- l'effet des armes politiques dans les combats joués ;
- le module autonome des drones ;
- le reste de `societe/`, `objets/` et `technologies/`.

Annoncez-vous avant d'y toucher : d'autres parties du jeu en dépendent.
