# Les étages et la pesanteur

Ce que lit un affichage, et ce que le jeu en fait. Code : `chantier/vaisseau.py`, `chantier/pesanteur.py`, `chantier/flotte.py`.

## 1. Le format des cases

| Élément | Forme |
|---|---|
| Case en Python | `(x, y)` à l'étage 0, `(x, y, z)` au-dessus |
| Case dans l'export | `tuiles[].x`, `.y`, et `.z` (absent à l'étage 0) |
| Taille | une case fait 2 m de côté (`COTE`), un étage 2 m de haut (`HAUTEUR`) |
| Étages | `etages` : combien le chantier en permet. L'étage 0 est à la poupe. |
| Poussée | `axe` : `[-1,0,0]` pour une coque couchée (la proue à gauche), `[0,0,1]` pour une tour |
| Pose | `tuiles[].face` : `plafond`, `nord`, `est`, `sud`, `ouest` (absent pour le sol) |
| Montage | `tuiles[].config` : `sanglee`, `renforcee`, `cardan`, `integrale` (absent pour `fixe`), voir `objets/configurations.py` |
| Passage | une tuile `echelle` (symbole `h`) relie son étage à celui du dessus. La case où elle débouche porte `trappe: true` dans l'export, et s'affiche comme une trappe jaune, avec le nom de l'étage où elle mène |
| Tambours | `tambours` : `[{etages: [bas, haut], axe, rayon, tours_minute, g}]` |
| Tuyères | `tuyeres` : `[{case, angle_max, sens}]`, `sens` étant la direction du jet |
| Rétrofusées | `retrofusees` : `[{case, dir}]`, `dir` allant vers le dehors |
| Débattement | `debattement` : 0 tuyères fixes, 1 ordinaire, 2 très orientables |

Le plancher de chaque étage est du côté de l'étage inférieur. La pesanteur du moment n'est pas dans le plan : `pesanteur.poussee(c)` donne la poussée en g, `pesanteur.bas(v, case, g)` le vecteur « bas » en g (ou `None` si l'on flotte), et `pesanteur.regime(v, case, g)` l'un de `poussee`, `faible`, `forte`, `apesanteur`, `tambour`.

## 2. Les coques

- **Une tour** : des étages empilés au-dessus des moteurs. Sous poussée, on marche comme sur Terre. C'est la forme de 31 modèles sur 39.
- **Une coque couchée** : tout sur un étage, moins chère. Sous poussée, le bas est la paroi de poupe. Cargos, citerne, remorqueur, coureurs.
- **La Parole**, le vaisseau de départ : cinq niveaux, décrits plus bas. Une partie commencée avant garde son ancien vaisseau d'un étage.

### La Parole, niveau par niveau

| Niveau | Ce qu'on y trouve |
|---|---|
| 0, moteurs | dehors : 32 moteurs ioniques, un moteur chimique d'appoint |
| 1, machines | 6 réacteurs à fission, 750 t de gaz rares, 120 t de méthane et d'oxygène, 2 ateliers, 12 radiateurs |
| 2, soute | 14 places de soute, armurerie, vestiaire des tenues, sas, 2 recycleurs d'air, réserve d'oxygène, 3 réserves d'eau, recycleur d'eau, soute à munitions, et un hangar pour 2 drones qui dépasse de la coque |
| 3, habitation | couchettes, mess, salle de repos, sanitaires, infirmerie, cabine de passager ; dehors : 2 blocs de 3 tubes lance-missiles |
| 4, passerelle | pilote, commandant, transmissions, chambre du commandant, archive, et un centre de tir : 2 postes de tir et le poste des drones ; dehors : une tourelle à canon et un lance-leurres |

Quelques chiffres, à vide de tout dégât : environ 3 300 t chargée, 720 d'énergie produite dont 137 pour le bord, 11 couchages, 224 jours de vivres.

- **Le moteur est le plus ancien qui tienne le trajet.** En chimique, il faudrait 7 600 à 10 500 t d'ergols pour Mars ; en nucléaire thermique, 1 900 à 2 400 t. Les moteurs ioniques, alimentés par les réacteurs, s'en sortent avec quelques centaines de tonnes et peuvent changer de cap. Ils prennent le courant que le bord laisse.
- **On flotte.** La poussée est d'environ un millième de g : trop peu pour marcher.
- **L'eau** (`chantier/eau.py`) : 18 000 L, 250 L demandés par jour à dix, 200 L recyclés par jour au plus, dont 92 % reviennent. Le recycleur seul ne suffit donc pas. La réserve tient environ 270 jours, ou 72 s'il tombe en panne. La commande `eau` montre l'état et règle la consigne.
- **Les conduites** (`chantier/conduites.py`) passent dans les murs, entre la paroi et le blindage. Une paroi rompue peut priver une pièce d'eau et d'oxygène, et perd de l'oxygène chaque jour.
- **L'équipage de départ suffit tout juste.** C'est le même réglage qu'avant : une grande tournée se fait plus vite, case pour case, qu'une petite. L'intendance est la première à manquer de bras.

## 3. La pesanteur

Rien ne tire vers le sol : c'est le sol qui pousse. On pèse sous poussée, ou dans un tambour, et pas autrement.

- **Tambours.** Douze modèles ont des étages d'habitation au bout de bras repliables. `pesanteur TOURS` règle la rotation, 0 la coupe. Au-delà de 4 tours par minute, tout le monde a la nausée ; on ne dépasse jamais 1 g. Les bras se replient avant une vraie poussée.
- **Forte poussée** (plus de 1,5 g) : sièges et caissons, voir [Moteurs et façons de voler](propulsions.md).
- **Flotter** ralentit le travail, moins avec des bottes sur un pont d'acier. Ce qui n'est pas sanglé coûte aussi.
- **Des mois sans peser** font perdre jusqu'à 1 g de tolérance. Dormir dans un tambour l'évite, et l'escale répare.

## 4. Bâtir

`poser TUILE X,Y,ÉTAGE [MATÉRIAU] [MONTAGE] [PAROI]`. Le nombre d'étages permis vient du grade : 1, 4, 8 puis 16. `plan ÉTAGE` montre un étage.

## 5. Limites actuelles

- La page montre un étage à la fois.
- Les réacteurs du jeu sont bien plus légers que les vrais à puissance égale.
- Les tuyères et les rétrofusées changent le temps de retournement et le centrage, pas une simulation du vol en trois dimensions.
- Les bottes magnétiques n'ont pas de « sens » au choix : la direction dépend de l'affichage.

## 6. Vers le moteur 3D

`python3 -m chantier.plan3d DOSSIER` écrit les modèles au format de `Plan3D.importer` (version 1), `python3 -m chantier.plan3d PARTIE.json SORTIE.json` le vaisseau d'une partie. La case `(x, y, z)` d'une tour devient `(zmax−z, xmax−x, ymax−y)`, ce qui évite un vaisseau en miroir. Un tambour qui tourne est écrit comme un anneau de modules (quatre au plus par couronne) reliés au moyeu par des rayons.

Les bottes sont à découvrir. Elles tiennent entièrement sur le matériau « magnetique », aux trois quarts sur l'acier et les portes. `gravite.py`, qui règle La Parole, ne connaît encore que l'acier.
