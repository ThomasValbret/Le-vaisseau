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
- **La Parole**, le vaisseau de départ : cinq niveaux, décrits plus bas. Une partie commencée avant garde le vaisseau qu'elle avait.

### La Parole, niveau par niveau

| Niveau | Ce qu'on y trouve |
|---|---|
| 0, moteurs | dehors : 22 moteurs à magnétoplasma, un moteur chimique d'appoint |
| 1, machines | 6 générateurs à fusion, 650 t de gaz rares, 60 t de méthane et d'oxygène, 2 ateliers, 14 radiateurs, 10 places de soute |
| 2, soute | 14 places de soute, armurerie, vestiaire des tenues, sas, 2 recycleurs d'air, réserve d'oxygène, 3 réserves d'eau, 2 recycleurs d'eau, soute à munitions, et un hangar pour 2 drones qui dépasse de la coque |
| 3, habitation | couchettes, mess, salle de repos, sanitaires, infirmerie, cabine de passager, 4 places de soute ; dehors : 2 blocs de 3 tubes lance-missiles |
| 4, passerelle | pilote, commandant, transmissions, chambre du commandant, archive, et un centre de tir : 2 postes de tir et le poste des drones ; dehors : une tourelle à canon et 2 lance-leurres |

Quelques chiffres, à vide de tout dégât : 2 095 t chargée, dont 710 t d'ergols, 2 201 d'énergie produite dont 144 pour le bord et le reste pour les moteurs, 11 couchages, 448 jours de vivres.

- **Une fusion du premier âge.** Le générateur brûle du deutérium et de l'hélium 3 et prend le courant directement aux particules, sans turbine : 1,22 kW par kilo, ce que [promettent les projets d'aujourd'hui](moteurs.md). Les moteurs chauffent un plasma, et reprennent la chaleur perdue pour préchauffer leur gaz. C'est la combinaison la plus simple qui abrège vraiment les voyages : le premier générateur à fusion, à la vapeur, ferait moins bien que la fission. Des dizaines de versions restent à découvrir au-dessus (`contenu.VERSIONS_DEPART`).

  Peu de neutrons veut aussi dire un métal peu irradié : on l'entretient sans attendre, et l'équipage de départ y suffit.

  Ergols qu'il faut pour aller de la Lune à Mars, en partant vers le jour 115 :

  | Usage de l'énergie | 180 jours | 210 jours | 260 jours |
  |---|---|---|---|
  | chimique, sans fission | 14 000 t | 6 900 t | 4 600 t |
  | nucléaire thermique : le réacteur chauffe de l'hydrogène | 2 640 t | 1 650 t | 1 250 t |
  | nucléaire électrique : il alimente des moteurs ioniques | poussée trop faible | poussée trop faible | poussée trop faible ; 496 t en 275 jours |
  | **fusion électrique : des moteurs à magnétoplasma** | poussée trop faible | poussée trop faible ; 369 t en 231 jours | 369 t en 231 jours |

  La fission thermique irait plus vite, mais demande deux à quatre fois le poids des ergols embarqués, en hydrogène, vingt fois plus encombrant. La fusion électrique tient dans la coque et peut corriger son cap tout du long. Un vaisseau plus gros ou plus pressé ferait l'autre choix : le moteur nucléaire thermique est au chantier.
- **Coque et ponts sont en aluminium** (`contenu.ACIER_DEPART` garde les exceptions). C'est plus de mille tonnes de moins à pousser. En échange, une paroi résiste deux fois moins qu'en acier, et des bottes magnétiques n'y tiendraient pas : changer un pont se fait au chantier.
- **On flotte.** La poussée va de six cent-millièmes à un peu plus d'un dix-millième de g : bien trop peu pour marcher.
- **L'oxygène.** Le recyclage perd un sixième de l'oxygène respiré. Les bouteilles seules tenaient 400 jours, moins qu'un voyage vers Mars avec son attente. Les recycleurs d'air en tirent donc de l'eau du bord, comme sur la Station spatiale internationale : 5,4 kg par jour et par recycleur au plus, pour 1,1 L d'eau par kilo. Ils laissent toujours dix jours de boisson dans les cuves (`bord3d.electrolyser`).
- **L'eau** (`chantier/eau.py`) : 18 000 L, 250 L demandés par jour à dix. Deux recycleurs en traitent 400 L par jour au plus, dont 92 % reviennent : la réserve tient environ 900 jours. Avec un seul en marche, elle baisse vite ; sans aucun, elle dure 72 jours. La commande `eau` montre l'état et règle la consigne.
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
