# Architecture

| Autorité | Tient |
|---|---|
| `Carriere`, `societe/`, `technologies/` | date, monde, missions, grades, argent, relations, savoir, dossiers |
| `quarts`, `besoins`, `repas`, `objets_bord` | ordres, tâches, faim, piles rangées, feux de carrière |
| `Simulation3D` | géométrie convertie, air, réseau, chaleur, portes, vol |

`chantier/plan3d.py` convertit le vaisseau du chantier, étages compris. `Plan3D.historique()` n'est plus utilisé pour jouer : il aplatissait les tours à `z = 0`.

Quand la carrière est ouverte, `Simulation3D.besoins_externes` empêche un second compteur de faim et une seconde consommation de rations. L'index `sim.stocks` est recopié depuis les piles, il n'est pas une réserve.

Les positions des quarts sont reportées sur le plan 3D après chaque avance. Les déplacements restent ceux des quarts, sur la grille à étages du chantier, qui est la même géométrie que la conversion.

Le temps du bord physique avance avec les minutes des quarts. Hors incendie et fuite, le pas 3D peut aller jusqu'à 300 s. Une trappe convertie ne reste ouverte que si un volume habitable est de l'autre côté : sinon le pas resterait celui d'une fuite, 5 s, et les avances de plusieurs jours deviendraient trop lentes. Au repos, sans rotation ni poussée, le vol avance d'un seul pas.

À la reconstruction du bord, les portes de coursive sont ouvertes : ce sont des passages. Les sas restent fermés tant qu'ils donnent sur le vide.

La conversion écrit l'axe de poussée sur chaque tuyère. Sans cette fiche, le moteur 3D prenait la face de pose, souvent le plancher, et la consigne de croisière partait de travers. En carrière, gaz et débattement sont répartis pour la force demandée et un couple presque nul. Les ergols du vol 3D sont relus sur la cale de la carrière : un seul réservoir.

Les feux restent ceux de `objets_bord`. Ils sont reportés sur le volume pour l'affichage. Le moteur 3D ne les propage pas une seconde fois tant que `besoins_externes` est vrai.

La page `--jouer` montre le bord physique (temps propre, chaleur, zones, fuites, feux, alertes). La vue `--desktop` ouvre la même carrière. Le client Qt 2D (`python3 -m vaisseau.desktop`) lit le même `Jeu` ; son bouton Atelier 3D ouvre cette carrière, pas un `Partie3D` à part. Depuis la vue 3D, technologies, repas, portes, marche et bottes passent par la carrière. Le chantier, le combat 3D, les brèches et les livraisons d'essai du banc sont refusés : ils ne sont pas le commandement.

Une sauvegarde de carrière reprend le `bord3d` enregistré ; une sauvegarde du seul banc 3D est refusée. Le champ `bord3d` est normalisé en JSON pour que tuples et listes restent relisibles.
