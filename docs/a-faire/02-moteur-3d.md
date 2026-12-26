# 02 · Le moteur 3D, moteur de référence

**Demandé (C-D118).** Toutes les constructions s'adaptent au moteur 3D. Il comprend les tuyères, les couloirs magnétisés, plusieurs tambours et des habitacles en anneaux. Code sur `quentin/playtest-3d` : `chantier/spatial3d.py` (physique, plan), `simulation3d.py` (air, énergie, gens, incendies), `capacites3d.py`, `vaisseau/partie3d.py` (partie), `desktop_3d.py` (affichage). `SPATIAL3D.md` décrit les conventions physiques.

## 1. Raccorder la carrière

**Proposé.** Ne réécrivez pas la carrière dans `partie3d.py`. Partagez les rôles :

| Autorité | Tient | Reçoit de l'autre |
|---|---|---|
| `Carriere` et `societe/` | date, monde, missions, grades, argent, relations, technologies, caractère et histoire de chacun | dégâts, consommation, position, arrivée, morts |
| `Simulation3D` | plan, masse, poussée, trajectoire, air, énergie, chaleur, feu, place de chacun | ordres, consignes de vol, technologies acquises, profils |

Une classe de liaison unique traduit dans les deux sens. Un stock ou un état n'a qu'un propriétaire : deux compteurs d'eau finiront par se contredire. `Partie3D` garde aujourd'hui ses propres `relations`, `acte`, `echelon`, `service` et `budget` : remplacez-les par ceux de `Carriere`.

**Tableau de portage.** Une ligne est faite quand le joueur peut s'en servir dans la vue 3D, pas quand son essai passe.

| Système | Source | Particularité en 3D |
|---|---|---|
| Date et monde | `carriere.passer`, `societe/reseau.py` | le mois du monde avance avec le temps inertiel, pas le temps propre |
| Missions et étapes | `missions.py`, `plis.py`, `travaux.py`, `evenements.py` | `Partie3D.choisir()` refuse tout effet autre que `rel`, `service`, `credits`, `drapeau` : passez par les effets de `Carriere` |
| Trajet | `propulsions.py`, `orbites.py`, `carte.py` | aujourd'hui, distance moyenne fixe et départ droit devant ; il faut viser la position future du port |
| Quarts, tâches, ordres | `quarts.py`, `vie.py`, `commandement.py` | trajets en trois dimensions, échelles, moyeux, sas |
| Besoins et repas | `besoins.py`, `repas.py`, `intendance.py` | `Simulation3D._besoins` compte déjà faim et soif : **ne gardez qu'un compteur** |
| Pesanteur | `gravite.py`, `acceleration.py`, `pesanteur.py` (PR 35) | lire le champ local au point où se trouve la personne |
| Infirmerie, objets, rangements | `infirmerie.py`, `objets_bord.py`, `rangements/` | face de pose, volume, accès, tenue en g |
| Feu, air, portes | `quarts.py` et `simulation3d.py` | garder la version 3D, reprendre les évènements et alertes de l'autre |
| Dossiers, vivier, sanctions | `dossiers.py`, `personnes.py`, `carriere.py` | écrans seulement |
| Radio, occasions, fautes | `communications.py`, `occasions.py`, `fautes.py` | délai selon la distance du moment |
| Caméras | `cameras.py` | cône de vue, murs et planchers |
| Combat, drones | `espace.py`, `escadrille.py`, `regards.py`, `arsenal.py` | voir [04](04-bord-et-carriere.md#7-combat-spatial) |
| Abordage, assaut | `abordage.py`, `assaut.py`, `section.py`, `approche.py` | plans adverses à plusieurs étages, attaque par toutes les faces |
| Chantier, achats | `quai.py`, `amenagement.py`, `flotte.py` | la caisse unique est celle de la carrière |
| Technologies | `technologies/bord.py` | un propulseur ou un montage non acquis n'apparaît pas à l'achat |
| Pavillon, mutinerie, succession | `allegeance.py` | écrans et conséquences |
| Sauvegarde | `sauvegarde.py` | un seul fichier, une version, les deux états ensemble |

**Fait quand :** une carrière de cinq ans se joue entièrement dans la vue 3D, sans commande texte, avec les mêmes missions et les mêmes finances que l'ancienne pour une même graine, aux différences voulues près.

## 2. Un seul format de vaisseau

**Manque.** Trois formats coexistent : `(x, y)` dans `main`, `(x, y, z)` dans la PR 35, `Plan3D` dans la branche 3D. `Plan3D.historique()` place tout à `z = 0` : 79 % des cases des 31 tours y disparaissent derrière une autre.

**La conversion est écrite** dans la PR 35 (`1c42066`), avec ses essais : `chantier/plan3d.py` produit ce que lit `Plan3D.importer()`, version 1. Elle n'a pas encore été ouverte dans le client 3D par une personne.

```sh
python3 -m chantier.plan3d DOSSIER                  # les modèles
python3 -m chantier.plan3d PARTIE.json SORTIE.json  # le vaisseau d'une partie
```

**À faire :** l'appeler à la place de `Plan3D.historique()` dans `Partie3D.importer()`, regarder chaque modèle dans le client, puis abandonner le double format. Correspondance suivie :

| Chez nous | Dans le moteur 3D |
|---|---|
| coque couchée `(x, y)` | `(x, y, 0)`, sol de normale `(0, 0, 1)` |
| tour `(x, y, z)`, z vers la proue | `(zmax−z, xmax−x, ymax−y)`, sol de normale `(-1, 0, 0)` : cet ordre évite un vaisseau en miroir |
| couche `structure` | `Cellule` et ses `surfaces` |
| couche `equipement` | `Objet` dans `Cellule.objets` |
| `face` | normale de la face portante |
| `echelle` entre deux étages | ouverture dans **les deux** surfaces communes |
| `tuyeres`, `retrofusees`, `debattement` | `capacites` de l'objet : `axe`, `angle`, `poussee`, `ejection` |

Montages, d'après `objets/configurations.py`, qui a le dernier mot sur les noms :

| Moteur 3D | Catalogue | Charge au catalogue |
|---|---|---|
| `pont` | `fixe` | 1,5 g |
| `arrime` | `sanglee` | 1,5 g (3 g dans le moteur, à accorder) |
| `renforce` | `renforcee` | 6 g |
| `haute_g` | `integrale` | 8 g (12 g dans le moteur, à accorder) |
| absent | `cardan` | 1,5 g ; s'oriente seul selon le bas |

Dans `main`, le jeu ne lit pas encore ces montages. La PR 35 les branche : prix, masse, tenue et régime.

- **Hauteur d'un étage :** 2 m partout depuis `1c42066`. Une salle haute peut prendre deux cases (proposé).
- **Version 2 du format, proposée :** numéro de version, liste d'`ensembles` mobiles ([tambours et anneaux](#4-tambours-et-anneaux)), traitement magnétique des surfaces, identifiant stable de chaque pièce pour garder son histoire. Lire la version 1 reste possible.
- Convertir aussi les variantes volées, pirates et rebelles, les épaves et les vaisseaux des parties enregistrées à quai.

**Fait quand :** pour les 39 modèles et leurs variantes, un essai compare le plan et sa conversion : nombre de pièces, masse, étanchéité, moteurs, couchettes ; tout compartiment habité est accessible ; aucun plan n'est en miroir ; aucun jet ne frappe la coque.

### La Parole, trois ponts

**Remplacé le 26 décembre :** le responsable la voulait bien plus grande. Elle a cinq niveaux, décrits dans [Les étages](../etages.md#la-parole-niveau-par-niveau). Ce qui suit reste pour mémoire.

**Décidé par le responsable le 25 décembre :** elle prend les trois ponts s'ils correspondent à un début de partie, sinon on les réduit. **Vérifié : ils conviennent.** Le plan est `la_parole()` dans `vaisseau/partie3d.py`.

| | Plan à un étage (`main`) | Trois ponts (`5571b59`) |
|---|---|---|
| cases habitables | 70 | 72 |
| équipage, sans officier | 10 avec le capitaine | 10 avec le capitaine |
| couchettes, moteurs, réacteurs | 5, 4, 2 | 5, 4, 2 |
| masse chargée | 841 t | 314 t |
| poussée à pleine charge | 0,010 g | 0,026 g |

C'est la même taille, pliée en trois. Elle reste donc un petit vaisseau où l'on flotte presque : ni tambour, ni bottes au départ.

**À corriger dans ce plan :**
- **remettre la cabine du passager** : sans elle, pas de personnalité à escorter, alors que c'est le métier de ce vaisseau ;
- remettre le capteur ; il y a aussi trois soutes au lieu de quatre ;
- accorder la masse avec celle du catalogue : à 314 t, elle accélère 2,7 fois plus et fausse durées et carburant ;
- `Personne.bottes` à `False` ;
- vérifier que la règle « un étage au premier grade » (PR 35) laisse réparer et aménager ses trois ponts, sans permettre d'en bâtir un quatrième.

Si, à l'essai, un débutant s'y perd, réduire à deux ponts : commandement et vie en haut, machines en bas.

**Fait quand :** la première mission se joue avec un passager logé dans sa cabine, et les durées de voyage restent celles de `main`.

## 3. Vol, tuyères et rétrofusées

**Demandé (C-D111).** L'angle des tuyères se manœuvre ou non selon le vaisseau. Des rétrofusées font tourner. Physique newtonienne et relativiste. Le noyau sait déjà calculer force, couple, débattement et consommation.

- **Pilotage par intention.** Le capitaine dit « face à la proue », « freiner », « 0,8 g », « tenir la distance » ; l'IA répartit la poussée. Le réglage tuyère par tuyère reste possible.
- **Manœuvre montrée avant l'ordre :** durée, carburant, g à chaque étage, gens en danger, objets mal fixés, direction du jet.
- **Tuyères fixes :** le vaisseau tourne en entier, il faut du temps. **Orientables :** correction rapide, mais une articulation à entretenir, qui peut se bloquer à un angle.
- **Panne d'un moteur :** la poussée se décentre. L'IA réduit le moteur opposé, incline les autres ou renonce. Un vaisseau mal chargé dérive de la même façon.
- **Masse répartie.** Cargaison, carburant et équipage déplacent le centre de masse. **Proposé :** transférer du carburant entre réservoirs pour équilibrer, tâche d'un mécanicien.
- **Réservoirs partiels.** Aujourd'hui les pleins sont toujours complets. Partir léger accélère mieux et ferme des options de secours.
- **Demi-tour** au milieu du trajet : poussée coupée, objets libres, moment dangereux et bel instant de vie à bord. Annonce, sangles, exceptions pour un blessé ou une opération.
- **Retour des jets** sur une station, une coque voisine ou une personne en sortie : zone interdite, dégâts, faute.
- **Collision** en trois dimensions avec débris, port, épave ; accostage à vitesse lente, avec contact, rebond et capture.
- **Relativité :** l'horloge du bord et celle du monde s'écartent. Négligeable dans le système, sensible pour l'escorte ou une nef. Paies, âges, contrats et deuils suivent chacun leur horloge.
- **Carburant de rotation** distinct : à sec, on ne peut plus viser, freiner droit ni accoster seul.
- Relier énergie, chaleur, rayonnement et `machines.py` (équipe, usure, allumage) aux propulseurs du moteur, dont certains ne sont que des fiches d'essai.

**Fait quand :** la mission Terre-Mars part, dérive, se retourne, freine et s'amarre à la position calculée du port ; perdre un moteur en route change le plan et le joueur choisit la suite.

## 4. Tambours et anneaux

**Demandé (C-D113, C-D118).** Plusieurs tambours, des habitacles en anneaux. **Manque :** `Plan3D.tambour` n'en accepte qu'un, décrit comme un volume autour d'un axe, dans une grille cubique. La conversion actuelle écrit un anneau de quatre modules au plus par couronne, reliés au moyeu par des rayons : une étape, pas encore un vrai anneau.

**Proposé : des ensembles mobiles.** Chacun a sa grille et son repère.

```json
{"id": "anneau-1", "type": "anneau", "axe": [1,0,0], "centre": [12,0,0],
 "rayon": 17, "largeur": 6, "tours_minute": 4, "sens": 1,
 "etat": "tourne", "moyeu": [6,0,0], "cases": []}
```

- `type` : `tambour` (cylindre plein), `anneau` (couronne et rayons), `bras` (étages repliables de la PR 35).
- **Cases d'un anneau :** indice d'angle, de largeur et de niveau, donc une grille déroulée. Le dessin la courbe. Le dernier secteur touche le premier. Avec des secteurs de 2 m, un rayon de 17 m en demande environ 53.
- **Bas :** vers l'extérieur, calculé au point exact. Poussée et rotation s'ajoutent : le sol paraît penché dès que le vaisseau accélère.
- **Passage :** par le moyeu, où l'on flotte, puis par un rayon, où l'on pèse de plus en plus. Prévoir temps de trajet, capacité et fermeture d'urgence.
- **Deux ensembles en sens inverse** annulent leur moment de rotation. Un seul résiste aux changements de cap et fait tourner la coque quand il accélère ou freine.

| Pesanteur voulue | Rayon à 2 tours/min | Rayon à 4 tours/min |
|---|---|---|
| 0,3 g | 67 m | 17 m |
| 1 g | 224 m | 56 m |

Ces valeurs viennent de g = ω²r. À 17 m, les pieds pèsent environ un dixième de plus que la tête, et marcher à 1 m/s à 4 tours/min ajoute environ 0,09 g de côté ou de poids. D'où les nausées, l'adaptation de quelques jours et les gestes ratés au début.

**Ce que cela donne à jouer :**
- arrêter l'anneau avant une forte poussée ou un combat : eau, malades et cuisine à préparer ;
- usure des roulements et des joints, vibration, balourd quand tout le monde va dîner du même côté ;
- le repli avant un combat comme moment de tension : qui est encore dehors ? Une brèche peut emporter un module entier ;
- impact sur un anneau en rotation : débris projetés, freinage d'urgence, gens bloqués dans un rayon ;
- place rare en pesanteur : qui y dort, les officiers ou les malades ? Une injustice, donc une histoire ;
- sommeil, os, grossesse, plantes et animaux mieux portants dans l'anneau ; ateliers et télescopes mieux dans la partie fixe ;
- les vaisseaux de guerre s'en passent, les longs-courriers et les colons en dépendent.

**Fait quand :** un vaisseau à deux anneaux opposés se construit, se sauvegarde et se parcourt ; quelqu'un va du lit à la passerelle en passant par le moyeu ; le poids affiché dans l'anneau suit la formule à 1 % près.

## 5. Bottes et couloirs magnétisés

**Demandé (C-D119 et message du 25 décembre).** On vit d'abord en apesanteur, avec sangles et mains courantes. Bottes et sols se découvrent. Les bottes tiennent aussi sur les **métaux magnétiques et les portes en général** ; un **sol dédié est plus efficace**.

- **Technologies :** `bottes_magnetiques` (palier 3, inconnue au départ) et `sols_magnetiques` (palier 3, après les bottes). Les deux sont dans la PR 36, avec `bottes_asservies` au palier 4. Les `semelles_adhesives` (palier 2) n'en dépendent plus et tiennent sur le composite et le verre : une voie plus ancienne, plus lente, à jouer avant les bottes.
- **Code :** `Personne.bottes` vaut `True` par défaut : passer à `False`, et lire l'équipement acquis. `Surface.magnetique` n'accepte que l'acier. La remplacer par une tenue graduée.

La PR 35 (`1c42066`) crée le matériau `magnetique`, qui tient entièrement, l'acier et les portes aux trois quarts, et fait suivre aux bottes ce que le bord connaît. Restent *La Parole*, dont `gravite.py` ne connaît que l'acier, la pose en jeu et le moteur 3D.

| Surface | Tenue | Effet |
|---|---|---|
| sol magnétisé en service | 1 | marche normale, travail à deux mains |
| porte, plaque d'acier ou métal magnétique | 0,75 | marche lente, prise à vérifier |
| surface magnétique abîmée ou encombrée | 0,3 (proposé) | on glisse sous l'effort |
| aluminium, titane, composite, verre, ouverture | 0 | mains courantes, longe ou dérive |

- **Le sens :** les six faces peuvent servir de sol. On choisit sa face en y posant les pieds ; changer prend un moment.
- **Un couloir magnétisé** se trace en faisant glisser la souris, face par face. Il coûte de la masse, de l'argent et, s'il est alimenté, de l'énergie. **Proposé :** version permanente, lourde ; version alimentée, coupée par une panne.
- **Ce que les bottes ne font pas :** elles ne donnent aucun poids. Les os et muscles s'usent, les liquides flottent, et elles ne protègent pas d'une forte poussée.
- **Risques :** outils et copeaux attirés, capteurs et implants gênés, bruit, fatigue des hanches, pied resté collé pendant un départ d'urgence.
- **À bord :** les pas magnétiques s'entendent et trahissent une approche ; un adversaire coupe le sol pendant un abordage ; un blessé se tire plus vite sans bottes ; marcher au plafond d'une coursive pour prendre quelqu'un à revers.
- **`chantier/gravite.py` suppose des bottes d'office :** exiger la technologie et l'équipement. Sans bottes, il double le temps d'un pas : vérifier que le premier voyage reste agréable.
- **Niveaux à prévoir, proposés :** sol passif, sol alimenté, sol asservi qui suit le pied. Plus il tient, plus il consomme et brouille l'électronique proche ; cartes et sondes s'y abîment, et les objets ferreux y volent.

**Fait quand :** une nouvelle partie commence sans bottes ; après découverte et achat, une personne équipée marche sur une porte, plus vite sur un sol dédié, et flotte devant une cloison en composite.

## 6. Pesanteur, objets et gens

**Demandé (C-D112 à C-D114).** Autour de 1 g on marche ; bien au-delà on rejoint fauteuil ou caisson ; au-dessous le sol garde un sens ; sans poussée, tambour ou apesanteur.

- **Avant une manœuvre :** chacun gagne une place protégée. Le tableau donne qui est prêt, en route, sans place, et le temps manquant. Le capitaine attend, réduit la poussée ou part quand même.
- **Forte poussée :** effets par degrés de `acceleration.py`, plafond de l'IA à 0,8 fois la limite moyenne, accord du capitaine pour chaque g de plus.
- **Objets mal fixés :** le moteur les signale mais ne les fait pas bouger. À faire : glissement, chute vers la paroi basse, casse, blessure, porte bloquée, du moins fixé au plus fixé.
- **Meubles selon le régime :** lit sanglé, cuisine fermée, douche à aspiration, table à deux faces, plantes sur cardan. Une salle affiche les régimes où elle marche.
- **Changer de poids fatigue :** nausée au passage du moyeu, corps habitué à un seul régime, équipage né sans poids, caissons et rêves étranges après une longue poussée.
- **Déchets et piles** dérivent aussi ; une réserve mal fermée se répand dans la coursive.
- **Fluides :** en apesanteur, pas de convection : chaleur, fumée et CO2 stagnent sans ventilation. L'eau forme des boules. Un feu y est lent et sournois ; il change dès que la poussée revient.
- **Corps :** perte musculaire et osseuse, vertiges au retour, exercice obligatoire, tolérance aux g qui baisse après des mois sans poids.
- **Échelles :** faciles sans poids, pénibles à 1 g, dangereuses à 2 g. Un ascenseur, une perche ou un filet de sécurité aident.

## 7. Air, énergie, chaleur

Le moteur simule déjà gaz par case, portes, brèches, incendies et délestage. À relier ou à enrichir :

- compartiments nommés, pressions différentes, sas, combinaisons et réserves d'oxygène des gens ;
- ventilateurs et filtres comme objets : une panne crée une poche de CO2 près des couchettes ;
- réseaux dessinés (courant, eau, air, données, chaleur) : couper un câble a un effet local ; un second chemin coûte de la masse ;
- **chaleur :** radiateurs selon leur surface, leur orientation au Soleil et leur état ; les replier pour se cacher ou combattre, et compter les minutes avant la surchauffe ;
- **rayonnement :** source, distance, blindage, dose cumulée ; abri pendant une éruption solaire, eau et cargaison comme protection ;
- **bruit et vibrations :** couchettes près des machines, mauvais sommeil.

## 8. Voir et construire

**Demandé (C-D115, C-D109, C-D6).** Bouton droit : regarder librement. Vue par étage : gauche et droite changent l'angle, haut et bas l'étage. Les quatre murs peuvent être équipés. On ne voit l'intérieur que par les caméras et par les yeux du capitaine. Style « léché ».

- Rendu actuel : orthographique, faces triées, sans tampon de profondeur. À faire : occlusion juste, matériaux, lumière, meubles reconnaissables, personnages animés, zoom fluide sur un vaisseau de 200 personnes.
- **Lecture :** coupe, transparence de la coque, isolement d'un compartiment, repère « bas ici » et valeur en g, couleurs par air, chaleur, courant, accès ou dégâts, avec motifs pour qui distingue mal les couleurs.
- **Repères entre étages :** personne visible ailleurs signalée sur le plan, suivi de quelqu'un quand il change d'étage, alarme avec l'étage en feu, clic pour y aller.
- **Vérité de l'image :** flammes seulement quand la poussée agit ; hors caméra, dernière image connue avec son heure, jamais l'état réel.
- **Chantier :** pose par glisser, copie d'étage, symétrie, annulation, modèle enregistré, prix et influence avant validation, raison de chaque refus. Il s'ouvre au grade de colonel (C-D103).
- **Contrôles du plan en direct :** fuite, impasse, jet obstrué, compartiment sans secours, centre de masse, couchettes trop près des moteurs, trop peu de fauteuils.
- **Carte du système en 3D** dans Qt : les données sont prêtes (`orbites.py`, trois nombres), seul le dessin manque.
- **Plans différents.** Les 39 modèles viennent d'une règle commune et se ressemblent. Donner un style à chaque origine : ONU compact et redondant, Mars industriel, Ceinture bricolée, culte organisé autour d'un lieu commun, drone sans air.

## 9. Le temps

**Demandé (C-D73, C-D76).** Le vol passe comme dans *Dwarf Fortress*, avec pause active ; un long voyage se joue en un temps raisonnable ; le combat reste en temps réel.

**Mesuré le 25 décembre** sur la machine de travail de Claude, avec *La Parole* 3D et 10 personnes : en vol guidé, 1 560 secondes de jeu en 12 secondes, soit environ 130 fois le temps réel. À ce rythme, le premier trajet Terre-Lune demande une dizaine de minutes de calcul, et une unité astronomique à la vitesse maximale du guidage (150 km/s) plus de deux heures. **Aucun long voyage n'est donc jouable en l'état.**

**Proposé : trois échelles, mêmes règles.**

| Échelle | Quand | Calcul |
|---|---|---|
| fine, 5 s ou moins | combat, accostage, incendie, manœuvre, abordage | moteur actuel |
| de service, 1 à 10 min | vie à bord observée | déplacements par trajets, air et énergie par bilans |
| de croisière, 1 h à 1 jour | rien d'urgent | trajectoire calculée par phase, besoins par créneau, usure et évènements par tirage daté |

- Un évènement est daté à l'avance par la graine : accélérer ne le fait pas sauter. Le jeu ralentit puis s'arrête avant lui.
- On ne passe en croisière que si l'état est stable : pas de fuite, feu, personne en danger ou manœuvre.
- Mettre en mémoire les chemins, la topologie de l'air et la répartition des poussées ; ne les recalculer qu'après un changement.
- Mesurer d'abord où part le temps, avec `cProfile`.

**Fait quand :** un mois de croisière à 10 personnes passe en moins de 30 secondes, une année à 200 en quelques minutes, et une même période jouée aux trois échelles donne les mêmes stocks à 1 % près.
