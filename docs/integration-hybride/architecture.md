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

La conversion écrit l'axe de poussée sur chaque jet dont la fiche porte une force (`poussee`, `jet` ou `lateral`), une éjection et un carburant. Sans cette fiche, le moteur 3D prenait la face de pose. Un même lecteur, `capacites3d.propulsion`, crée le propulseur, quel que soit le type. Le vecteur de chaque propulseur suit son emplacement et son orientation : l'axe posé, ou la direction dans le débattement si la tuyère est orientable. La force et le couple viennent de `Vol3D.resultante`, qui additionne chaque effort déclaré. Un système nouveau se pose comme un effort : à la main, ou par une fiche qui porte `effort`. L'emplacement et l'orientation donnent le point et le vecteur. `tenir` vise l'accélération nette ; les tuyères compensent les efforts déjà présents. On ne reconstruit pas le vol. En carrière comme en combat, le bord demande une accélération et une rotation à `Simulation3D.tenir` ; l'allocateur règle les tuyères placées. La poussée obtenue vient de ces fiches et de la masse, pas d'un régime de catalogue. Les ergols restants vivent dans `vie["reserves"]`. La synchronisation ne les remplit pas depuis la capacité des réservoirs.

La pesanteur, le vol et le plan 3D sont des services génériques. On lit le champ local par `pesanteur(vol, point, tambour)`. Ils ne sont pas le socle de la carrière : sans volume, l'ancien calcul de trajet reste. Quand le volume est ouvert, marche, tenue et poussée lisent le même champ, sans script par usage.

Les feux restent ceux de `objets_bord`. Ils sont reportés sur le volume pour l'affichage. Le moteur 3D ne les propage pas une seconde fois tant que `besoins_externes` est vrai. Quand le volume est ouvert, le feu de carrière ne gagne que par une ouverture 3D.

Un prélèvement 3D d'une pile de carrière retire cette pile. Colmater depuis la vue 3D consomme un composant de la carrière et remet la tuile.

La page `--jouer` montre le bord physique (temps propre, chaleur, zones, fuites, feux déjà vus, alertes) et lit `plan.etages`. La vue `--desktop` de carrière ne dessine une personne ou un feu que si le capitaine le voit. La vue `--desktop` ouvre la même carrière. Le client Qt 2D (`python3 -m vaisseau.desktop`) lit le même `Jeu` ; son bouton Atelier 3D ouvre cette carrière, pas un `Partie3D` à part. Depuis la vue 3D, technologies, repas, portes, marche, bottes, soins, réparations à quai, colmatage et combat `Combat3D` passent par la carrière. `Combat3D` migre une fois la soute de la carrière. Une soute vide reste vide. Une arme déjà présente dans le volume et détruite ne revient pas du catalogue. La clôture reporte les dégâts des tuiles sans reconstruire le vol, et écrit une seule lésion anatomique par blessé. Les compétences de combat lisent les savoirs détaillés et les capacités du corps. La page ouvre le même `Combat3D` quand le volume est ouvert. L'abordage historique ne change de compartiment que par un chemin du volume converti ; l'abordage 3D complet est reporté. Hors banc, la vue 3D ne propose plus les brèches, incendies et livraisons d'essai.

Le profil de construction place au demi-mètre. Les volumes historiques restent des régions de 2 m. `spatial3d.PAS` reste 2 m : c'est la taille de région, pas la grille de placement. Une ancienne case devient 64 adresses, pas 64 copies de gaz ou de structure.

Les surfaces 3D portent `sorte` : `coque`, `cloison` ou `pont`. Une paroi se définit par sa surface, l'épaisseur déjà portée par la tuile, sa composition et sa masse surfacique. Une paroi partagée a un seul état. La migration matérielle est persistée dans la carrière : la masse ne dépend ni de l'ouverture du volume, ni du client. Les faces sans tuile pèsent une fois. Un plancher historique ne paie pas une coque extérieure. Sur *La Parole* convertie, ces parois créées pèsent 1 177,5 t. Le bilan historique des tuiles reste 860,9 t. La masse à sec de cette carrière est 1 981,525 t : tuiles, parois créées, 76 poignées de 30 kg, charge et 10 personnes de 80 kg. La masse chargée est 2 041,525 t, avec 60 t d'ergols de fusion encore présents. Une consultation de masse n'écrit pas la carrière. La capacité d'un réservoir et le reste dans `vie["reserves"]` restent distincts. Ouvrir le volume ne change pas ces masses. Le centre de masse suit la répartition. L'inertie reste celle d'un parallélépipède aux dimensions du plan. L'attitude de voyage reste une rotation à taux borné. La masse sèche et le centre sont mis en cache ; le cache est oublié quand une tuile, une paroi, une prise ou un plein change. Les ergols se relisent à part. `Vaisseau.facteur` calcule l'effet des technologies du chantier. `capacites3d.fiche` produit la propriété effective lue par le volume, après `appliquer_technologies` une seule fois. Le chantier commande une face par `paroi poser|retirer|changer`. En apesanteur, un objet qui déclare `maintien` réduit le coût du pas. Les poignées `guide_fils` lisent cette capacité et leur masse dans le catalogue d'objets. Le combat reconnaît radiateurs, capteurs, armes, tubes, hangars, bouclier et automate par les champs de fiche (`evacue`, `detection`, `arme`, `missiles`, `antimissile`, `drones`, `bouclier`, `pilote`). Une navigation historique lit `famille`, `poussee` ou `jet` sur la fiche. Le régime de combat n'appartient qu'aux moteurs qui déclarent `regime`. Une paroi nue peut servir d'appui de poussée, pas de prise. Les bottes magnétiques restent absentes tant que la technologie n'est pas sue. Ensuite, chaque personne les porte ou non. Les quarts lisent cette tenue et la préhension. Une réparation reporte les états des tuiles ; le volume n'est reconstruit que si les cases changent. Un drone encore au registre se répare et se recharge contre des composants ; un drone perdu ne revient pas.

Une sauvegarde de carrière reprend le `bord3d` enregistré ; une sauvegarde du seul banc 3D est refusée. Le champ `bord3d` est normalisé en JSON pour que tuples et listes restent relisibles.
