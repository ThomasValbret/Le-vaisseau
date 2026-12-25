# Architecture

| Autorité | Tient |
|---|---|
| `Carriere`, `societe/`, `technologies/` | date, monde, missions, grades, argent, relations, savoir, dossiers |
| `quarts`, `besoins`, `repas`, `objets_bord` | ordres, tâches, faim, piles rangées, feux de carrière |
| `Simulation3D` | géométrie convertie, pression, composition de l'air, réseau, chaleur, portes, vol local |
| `chantier/sante.py` | anatomie, oxygénation, capacités, décès |
| `vie["solaire"]` | position et vitesse du rendez-vous, intégrées pendant le voyage |
| `vie["reserves"].ergols` | tonnes restantes ; le vol 3D les consomme, la synchronisation ne les remplit pas |
| `vie["drones"]` | identité, réserve, coups et statut de chaque appareil |
| `vie["munitions"]` | missiles, antimissiles et soute, migrés une fois puis consommés |

Une sauvegarde n'ouvre pas le bord d'une carrière encore en mode jour. Si le volume est déjà ouvert, l'export le recopie sans le synchroniser. Une sauvegarde physique illisible lève une erreur.

Les quarts avancent d'abord la physique, puis les gestes. Un pas physique refusé laisse la minute des quarts inchangée.

L'arrivée n'a plus lieu seulement parce que les jours du contrat sont écoulés. Il faut moins de 1 km et 2 m/s par rapport au port, à l'instant intégré du voyage. Sans moteur ou sans ergol, le vaisseau dérive et n'accoste pas.

`chantier/plan3d.py` convertit le vaisseau du chantier, étages compris. `Plan3D.historique()` n'est plus utilisé pour jouer : il aplatissait les tours à `z = 0`.

Quand la carrière est ouverte, `Simulation3D.besoins_externes` empêche un second compteur de faim et une seconde consommation de rations. L'index `sim.stocks` est recopié depuis les piles, il n'est pas une réserve.

Les positions des quarts sont reportées sur le plan 3D après chaque avance. Quand le volume est ouvert, un pas de marche suit `Simulation3D._pas_possible` : ouverture, porte, air, pesanteur. Le feu n'emprunte que les ouvertures de `plan.libre`. Le coût du pas reste celui des quarts. Sans volume, la grille du chantier décide encore.

Le temps du bord physique avance avec les minutes des quarts. Hors incendie et fuite, le pas 3D peut aller jusqu'à 300 s. Une trappe convertie ne reste ouverte que si un volume habitable est de l'autre côté : sinon le pas resterait celui d'une fuite, 5 s, et les avances de plusieurs jours deviendraient trop lentes. Au repos, sans rotation ni poussée, le vol avance d'un seul pas.

À la reconstruction du bord, les portes de coursive sont ouvertes : ce sont des passages. Les sas restent fermés tant qu'ils donnent sur le vide.

La conversion écrit l'axe de poussée sur chaque tuyère. Sans cette fiche, le moteur 3D prenait la face de pose, souvent le plancher, et la consigne de croisière partait de travers. En carrière, gaz et débattement sont répartis pour la force demandée et un couple presque nul. Les ergols restants vivent dans `vie["reserves"]`. La synchronisation ne les remplit pas depuis la capacité des réservoirs.

Les feux restent ceux de `objets_bord`. Ils sont reportés sur le volume pour l'affichage. Le moteur 3D ne les propage pas une seconde fois tant que `besoins_externes` est vrai. Quand le volume est ouvert, le feu de carrière ne gagne que par une ouverture 3D.

Un prélèvement 3D d'une pile de carrière retire cette pile. Colmater depuis la vue 3D consomme un composant de la carrière et remet la tuile.

La page `--jouer` montre le bord physique (temps propre, chaleur, zones, fuites, feux déjà vus, alertes) et lit `plan.etages`. La vue `--desktop` de carrière ne dessine une personne ou un feu que si le capitaine le voit. La vue `--desktop` ouvre la même carrière. Le client Qt 2D (`python3 -m vaisseau.desktop`) lit le même `Jeu` ; son bouton Atelier 3D ouvre cette carrière, pas un `Partie3D` à part. Depuis la vue 3D, technologies, repas, portes, marche, bottes, soins, réparations à quai, colmatage et combat `Combat3D` passent par la carrière. `Combat3D` migre une fois la soute de la carrière. Une soute vide reste vide. Une arme déjà présente dans le volume et détruite ne revient pas du catalogue. La clôture reporte les dégâts des tuiles sans reconstruire le vol, et écrit une seule lésion anatomique par blessé. Les compétences de combat lisent les savoirs détaillés et les capacités du corps. La page ouvre le même `Combat3D` quand le volume est ouvert. L'abordage historique ne change de compartiment que par un chemin du volume converti ; l'abordage 3D complet est reporté. Hors banc, la vue 3D ne propose plus les brèches, incendies et livraisons d'essai.

En apesanteur, une poignée `guide_fils` installée réduit le coût du pas. Une paroi nue peut servir d'appui de poussée, pas de prise. Les bottes magnétiques restent absentes tant que la technologie n'est pas sue. Ensuite, chaque personne les porte ou non. Les quarts lisent cette tenue et la préhension. Une réparation reporte les états des tuiles ; le volume n'est reconstruit que si les cases changent. Un drone encore au registre se répare et se recharge contre des composants ; un drone perdu ne revient pas.

Une sauvegarde de carrière reprend le `bord3d` enregistré ; une sauvegarde du seul banc 3D est refusée. Le champ `bord3d` est normalisé en JSON pour que tuples et listes restent relisibles.
