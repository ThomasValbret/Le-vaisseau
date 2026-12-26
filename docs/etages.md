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
| Passage | une tuile `echelle` (symbole `h`) relie son étage à celui du dessus |
| Tambours | `tambours` : `[{etages: [bas, haut], axe, rayon, tours_minute, g}]` |
| Tuyères | `tuyeres` : `[{case, angle_max, sens}]`, `sens` étant la direction du jet |
| Rétrofusées | `retrofusees` : `[{case, dir}]`, `dir` allant vers le dehors |
| Débattement | `debattement` : 0 tuyères fixes, 1 ordinaire, 2 très orientables |

Le plancher de chaque étage est du côté de l'étage inférieur. La pesanteur du moment n'est pas dans le plan : `pesanteur.poussee(c)` donne la poussée en g, `pesanteur.bas(v, case, g)` le vecteur « bas » en g (ou `None` si l'on flotte), et `pesanteur.regime(v, case, g)` l'un de `poussee`, `faible`, `forte`, `apesanteur`, `tambour`.

## 2. Les coques

- **Une tour** : des étages empilés au-dessus des moteurs. Sous poussée, on marche comme sur Terre. C'est la forme de 31 modèles sur 39.
- **Une coque couchée** : tout sur un étage, moins chère. Sous poussée, le bas est la paroi de poupe. Cargos, citerne, remorqueur, coureurs.
- **La Parole**, le vaisseau de départ, ne change pas : un étage, et l'apesanteur avec bottes et sangles (`chantier/gravite.py`).

## 3. La pesanteur

Rien ne tire vers le sol : c'est le sol qui pousse. On pèse sous poussée, ou dans un tambour, et pas autrement.

- **Tambours.** Douze modèles ont des étages d'habitation au bout de bras repliables. `pesanteur TOURS` règle la rotation, 0 la coupe. Au-delà de 4 tours par minute, tout le monde a la nausée ; on ne dépasse jamais 1 g. Les bras se replient avant une vraie poussée.
- **Forte poussée** (plus de 1,5 g) : sièges et caissons, voir [Moteurs et façons de voler](propulsions.md).
- **Flotter** ralentit le travail, moins avec des bottes sur un pont d'acier. Ce qui n'est pas sanglé coûte aussi.
- **Des mois sans peser** font perdre jusqu'à 1 g de tolérance. Dormir dans un tambour l'évite, et l'escale répare.

## 4. Bâtir

`poser TUILE X,Y,ÉTAGE [MATÉRIAU] [MONTAGE] [PAROI]`. Le nombre d'étages permis vient du grade : 1, 4, 8 puis 16. `plan ÉTAGE` montre un étage.

## 5. Limites actuelles

- La page web dessine encore tous les étages les uns sur les autres. Les tours se jouent au terminal en attendant l'affichage en trois dimensions.
- Les tuyères et les rétrofusées changent le temps de retournement et le centrage, pas une simulation du vol en trois dimensions.
- Les bottes magnétiques n'ont pas de « sens » au choix : la direction dépend de l'affichage.

## 6. Vers le moteur 3D

`python3 -m chantier.plan3d DOSSIER` écrit les modèles au format de `Plan3D.importer` (version 1), `python3 -m chantier.plan3d PARTIE.json SORTIE.json` le vaisseau d'une partie. La case `(x, y, z)` d'une tour devient `(zmax−z, xmax−x, ymax−y)`, ce qui évite un vaisseau en miroir. Un tambour qui tourne est écrit comme un anneau de modules (quatre au plus par couronne) reliés au moyeu par des rayons.

Les bottes sont à découvrir. Elles tiennent entièrement sur le matériau « magnetique », aux trois quarts sur l'acier et les portes. La Parole, réglée par `gravite.py`, ne connaît encore que l'acier.
