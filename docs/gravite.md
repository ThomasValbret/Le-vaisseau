# La pesanteur à bord de La Parole

> Les tableaux de durées et de sièges de cette page décrivent l'ancienne coque d'un étage, à fusion. Les parties déjà commencées la gardent. La nouvelle Parole flotte presque tout le temps : voir [Les étages](etages.md#la-parole-niveau-par-niveau).

Le garant initial reste habitable moteurs coupés. La coque ne tourne pas en continu. La proue est à gauche du plan et la poupe à droite. Une case mesure 2 m de côté. Le déplacement dans l’épaisseur du vaisseau reste à concevoir.

## Essayer à quai

Lancer `python3 -m chantier`. Les prévisions utilisent l’état réel du vaisseau et la mission choisie. Elles ne font pas avancer le temps.

| Commande | Ce que l’on peut vérifier |
|---|---|
| `gravite` | État actuel, accélération en m/s² et en g, sièges et fatigue liée à la faible pesanteur |
| `gravite vol 25`, `gravite vol 50`, `gravite vol 75` | Comparer les phases sur une liaison directe |
| `gravite vol 25 4,3` | Pression sur la passerelle et écart entre les cases extrêmes de ce compartiment |
| `gravite 7,4` | Écart de pression à la porte de la passerelle |
| `gravite sieges` | Emplacements et nombre de places avec sangles |
| `gravite chemin 4,3 8,7` | Temps d’accès du pilotage à l’infirmerie, avec les cases traversées |
| `gravite bottes non` puis `vie` | Observer le travail supplémentaire aux postes sans appui magnétique |
| `gravite bottes oui` | Réactiver les bottes là où elles adhèrent |
| `priorite exercice haute` | Protéger le temps consacré à l’entraînement |

### Une expérience de chantier

Sur le vaisseau initial, la cuisine, la cabine passager et le lit médical partagent leur atmosphère. Un impact qui perce la coque en (10, 8) interrompt les tâches de cuisine et de pharmacie. Le lit intact ne permet plus de soigner la passagère sans air. Les portes étanches protègent encore les quartiers. Le test `test_infirmerie_depressurisee_ferme_les_soins_et_la_cuisine` reproduit le cas et vérifie le retour des soins après réparation.

## Pourquoi le « bas » reste côté moteurs

À vitesse constante en chute libre, un objet lâché sans vitesse relative reste à portée de main, à la ventilation et aux petites perturbations près. La masse et l’inertie demeurent. Un outil qui pousse une pièce repousse aussi la personne qui le tient. Les bottes transmettent cet effort au pont, tandis qu’une longe retient l’outil et qu’un étrier permet de reprendre le couple.

Sous poussée, le vaisseau accélère vers sa proue. Par rapport à lui, les corps libres accélèrent vers la poupe. Pour ralentir, le vaisseau coupe ses moteurs, tourne de 180° puis rallume les mêmes moteurs. Le « bas » change de direction dans l’espace mais conserve le même sens sur le plan quand la poussée reprend.

Avec les quatre moteurs initiaux en état et le chargement du premier jour, on obtient les ordres de grandeur suivants.

| Grandeur | Calcul | Valeur |
|---|---|---:|
| Accélération axiale | poussée / masse chargée, carburant compris | celle du bilan actuel du vaisseau, de l’ordre de 0,0095 g au premier jour |
| Temps de chute depuis le repos, sur 2,4 m libres **le long de l’axe** | √(2 × 2,4 / a) | suit l’accélération du moment |
| Effort sur une masse de 80 kg retenue au siège | m × a | suit l’accélération du moment |
| Écart dans 2 m d’eau au repos | 1 000 × a × 2 | suit l’accélération du moment |
| Écart dans la passerelle entre les centres des cases (4, 3) et (6, 3) | environ 1,2 × a × 4 | suit l’accélération du moment |

Le temps de chute concerne l’axe de poussée, quelle que soit la hauteur sous plafond. Les 2,4 m sont une distance d’essai. À cette accélération un petit effort suffit à se déplacer, mais un objet lourd lancé trop vite est toujours difficile à arrêter.

### Chronologie et limites du modèle

Le calendrier partagé prévoit encore une poussée faible presque continue avec freinage à mi-parcours. Sur chaque tronçon, le modèle local réserve dix minutes pour le retournement moteurs coupés et cinq minutes de sécurité aux transitions. Les rotations transitoires et les jets d’attitude sont négligés dans le calcul axial. Pour les escales intermédiaires, les durées relatives suivent la racine carrée des distances. Une escorte a deux parcours. Les jours de retard ne rejouent pas le retournement.

La prévision lit la poussée disponible et la masse chargée. La perte d’un moteur modifie la pesanteur. Le calendrier déjà engagé ne recalcule pas la trajectoire après une panne. Les distances moyennes, l’arrondi au jour et le bonus de navigation restent ceux du jeu. À quai, on suppose une station sans rotation au point d’amarrage.

### Dérive longue demandée

Notre responsable souhaite une longue traversée en apesanteur. La modification du calendrier commun attend la coordination X-M8. Pour comparer à accélération constante et à distance D, on considère un départ et une arrivée au repos dans un même référentiel, en négligeant orbites, gravitation extérieure et variation de masse.

Si chaque poussée dure b et la dérive dure d, on parcourt D = a × b × (b + d). Pour une fraction de dérive f du temps total T, on obtient T = 2 √(D / (a × (1 − f²))). Une dérive de 50 % du temps multiplie la durée par 1,155 et le temps cumulé de poussée par 0,577. La dérive couvre alors les deux tiers de la distance. Il faut vérifier séparément les vivres sur la durée totale et les ergols pendant les phases propulsées. Une économie de temps moteur ne donne la même économie de masse éjectée qu’à débit constant.

Quelques repères pour la discussion, calculés sur la configuration initiale avant tout dégât. Les jours physiques supposent la même distance moyenne et la poussée nominale. Ils excluent l’arrondi au jour et le bonus de navigation du calendrier. Le rapport de 1,155 s’applique entre les deux colonnes physiques.

| Liaison | Calendrier actuel | Poussée continue idéale | Avec 50 % de dérive | Vivres disponibles |
|---|---:|---:|---:|---:|
| Terre → Lune | 1 j | 1,4 j | 1,7 j | 64 j |
| Lune → Mars avec la passagère | 32 j | 34,6 j | 40,0 j | 58 j |
| Mars → Ceinture | 36 j | 39,0 j | 45,0 j | 64 j |
| Ceinture → Terre avec le témoin | 42 j | 46,5 j | 53,7 j | 58 j |

Cette dernière liaison ne laisserait qu’environ quatre jours de vivres pour les retards, sans dégât ni recrutement supplémentaire. Pour le retour depuis Neptune avec l’extension du [test d’escorte](../tests/test_chantier.py#L855), on obtient 197,9 jours théoriques dont 99 jours de poussée, pour 336 jours de vivres et 200 jours d’ergols. Ces calculs ne changent aucune mission.

## Ce que le plan change

**Circulation.** Le pont en acier est supposé ferromagnétique. Les autres matériaux exigent des mains courantes, même sous une machine en acier. La recherche de chemin minimise les secondes sur quatre voisins, hors vide, sas et châssis. Une case avec prise magnétique coûte une seconde, une case sur mains courantes deux, une porte intérieure trois. Ce sont des paramètres de jeu. Le calcul du chemin donne une estimation, sans déplacer un personnage. Le jeu en pause active peut lire `cout_pas(vaisseau, case, bottes=True)`.

**Sièges.** Les deux postes de pilotage ont chacun un siège. Chaque couchage et chaque place en cabine peuvent se convertir en siège sanglé. Les treize places de départ sont intégrées aux équipements existants. Un équipement ou un pont hors service et un compartiment éventé rendent leurs sièges inutilisables. Le contrôle avant départ inclut les passagers. Les occupants des postes de conduite restent attachés sous poussée. Tout le monde s’attache pour l’allumage, le retournement et les transitoires. Au régime établi, on peut travailler sur appuis. Si des sièges ont été perdus en route, l’usage des longes de secours au retournement fatigue l’équipage.

**Pression.** Chaque volume étanche est régulé à une pression moyenne de 101 325 Pa. Dans le modèle isotherme à 20 °C, la pression de chaque case est proportionnelle à exp(a × x / (R × T)), avec x en mètres, R = 287,05 J/(kg·K) et T = 293,15 K. Le calcul conserve la moyenne dans chaque volume, en supposant un même volume d’air par case. La pression ne s’annule pas à la coupure des moteurs. Seul le gradient dû à la poussée disparaît.

Une brèche donne l’état après vidange. Une porte qui donne sur le vide ou dont l’écart dépasse 200 Pa est verrouillée pour la circulation ordinaire. Ce seuil de jeu correspond à 200 N sur 1 m². L’air est rétabli dès que le compartiment redevient étanche. La vidange, la remise en pression, le stock de gaz et les flux de ventilation ne sont pas simulés dans le temps.

**Travail et santé.** Sans prise magnétique, l’arrimage manuel majore de 25 % la charge de travail aux postes concernés, au prorata des équipements. Les automates sur châssis restent autonomes. La couverture des tâches en zone éventée est plafonnée par le nombre de postes utilisables. L’adaptation réduit le stress des manœuvres, l’entraînement contre résistance limite le déconditionnement, et ces deux effets influent sur la fatigue en régime normal. Ces indices collectifs sont des règles de jeu. Les bottes ne chargent ni les os ni le système cardiovasculaire comme une pesanteur terrestre.

## Conception des locaux

Les indications suivantes guident la conception. Les écrans locaux en rappellent une partie. La simulation détaillée des phénomènes reste à faire.

| Domaine | Conséquence physique et réponse architecturale |
|---|---|
| Cuisine et soins | Liquides confinés, raccords étanches, aspiration, instruments retenus et contention du patient. Prévoir des surfaces faciles à décontaminer. |
| Culture | Amener l’eau aux racines sans les noyer. Séparer liquide et gaz et assurer une circulation d’air même à poussée nulle. |
| Réservoirs | Sous poussée, placer la prise vers la poupe. À la coupure, la tension de surface et le mouillage déterminent la distribution. Prévoir un dispositif de rétention capillaire ou une mise en appui avant rallumage, ainsi que des cloisons anti-ballottement. |
| Incendie | La convection naturelle s’affaiblit en faible pesanteur. En apesanteur, le flux de ventilation commande largement le transport de fumée. Prévoir capteurs aux reprises d’air, isolation des conduits et arrêt local de la ventilation. Une flamme peut devenir arrondie en air calme. |
| Atelier et mobilité | Mains courantes, points d’ancrage, outils retenus, butées et surfaces dégagées pour arrêter un corps en mouvement. Prévoir deux points d’appui pour les efforts importants. |
| Orientation | Repères de couleur, sens proue-poupe et balisage des sorties visibles depuis plusieurs orientations. Une personne tête-bêche doit retrouver le sas. |

La compétition entre capillarité et pesanteur dépend de la taille. Pour l’eau dans l’air, la longueur caractéristique √(γ / (Δρ × a)) vaut environ 27 mm à 0,01 g. À l’échelle d’une goutte de quelques millimètres, la tension de surface domine encore. À l’échelle d’un réservoir métrique, la poussée finit par orienter le liquide. La pression d’alimentation du moteur dépend aussi de la pressurisation du réservoir et des pertes du circuit.

## Deux architectures à conserver pour la suite

1. **Tour sous poussée.** Des ponts perpendiculaires à l’axe avec la poupe sous les pieds. Il faut dimensionner les chemins de charge et la circulation verticale pour la poussée maximale, puis permettre l’usage en vol libre. Une caméra par coupe avec molette et une vue latérale de l’axe faciliterait la lecture.
2. **Anneau ou tambour.** Au repos dans le référentiel tournant, l’accélération apparente radiale vaut ω²r. L’effet de Coriolis intervient lors d’un déplacement relatif. Si l’axe de rotation coïncide avec l’axe de poussée, la pesanteur apparente vaut √(a² + (ω²r)²). Son angle avec l’axe dirigé vers la poupe vaut atan2(ω²r, a). Depuis la normale au plancher du tambour, l’angle est complémentaire. Si les deux accélérations sont nulles, il n’y a pas de verticale. Prévoir équilibrage, transfert entre parties mobiles et fixes et gestion du moment cinétique au retournement.

La forme de la coque dépend aussi de la ligne de poussée par rapport au centre de masse, du déplacement des ergols, des efforts dans la structure, du cône d’éjection, de la vue des radiateurs sur le ciel froid, du blindage contre rayonnements et débris, de la géométrie des volumes pressurisés, des voies de secours et des dégagements pour l’amarrage. Ces contraintes ne sont pas encore des critères géométriques du chantier.

## Vérification

Depuis la racine du dépôt, lancer `python3 -m unittest tests.test_gravite`. Le profil concerne uniquement `flotte.ORIGINE`. Les autres modèles, le plan version 1 et les numéros de compartiment recalculés restent indépendants de cet état.
