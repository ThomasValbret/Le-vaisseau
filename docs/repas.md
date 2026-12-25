# Portions, faim et rationnement

Chaque créneau de repas peut servir au plus une portion à chaque personne. Les trois créneaux de bord sont à 6 h, 12 h et 19 h. Le capitaine peut retirer chacun de ces créneaux pour tout le bord. La commande prévue est `repas matin non`, `repas midi oui` ou `repas soir non`. Elle s’applique aux prochains services. Un personnage peut sauter un repas ouvert si sa faim est inférieure à son seuil du moment.

Les paquets du catalogue gardent leur quantité, leur masse et leur autonomie. Un paquet représente la ration journalière d’une personne et fournit trois portions. La serre propose une récolte quotidienne au stock avant le service du matin. En vol, on prélève ensuite les repas dans le stock réel. La nourriture produite que le stock refuse faute de place est perdue. À quai, les repas servis viennent de la station. En cas de manque, les personnes les plus affamées passent en premier, avec un départage déterministe. Le capitaine, les malades à bord et les passagers sont compris dans le service.

## Distribution choisie par le capitaine

| Commande prévue | Effet |
|---|---|
| `repas collectif` | On ouvre les paquets nécessaires et on partage leurs portions. |
| `repas personnel` | Quand il faut ouvrir un paquet, il est attribué au convive. Les portions ouvertes à son nom lui restent destinées. |
| `repas attribuer NOM 1` | Autorise jusqu’à une ration supplémentaire par jour pour cette personne, toujours prise dans le stock. Si sa faim reste élevée après une portion, elle peut en recevoir une de plus à ce créneau. |
| `repas attribuer NOM 0` | Retire cette autorisation. |

Une attribution augmente ce que la personne peut recevoir. Elle ne sert un supplément que si le créneau est ouvert, que la personne a encore faim et qu’il reste des portions. Les portions d’un paquet déjà ouvert sont conservées. Quand leur titulaire quitte le bord, ses portions reviennent à la réserve commune.

## Faim et effets

La faim croît à une vitesse propre à la personne et redescend après une portion. Le seuil d’appétit varie à chaque repas. Trois portions couvrent les besoins journaliers. Les effets de la privation dépendent de ce que chacun a reçu sur l’ensemble de la journée et du déficit accumulé. Une réserve absorbe les écarts ponctuels. La fatigue réduit progressivement le rendement. La privation augmente aussi l’irritabilité et fait baisser la confiance des membres d’équipage concernés. Les valeurs sont des paramètres de jeu. Le confort des repas par service, qui tient compte des cuisines, de la variété et du travail d’intendance, garde son calcul.

La commande `repas` est préparée pour afficher les créneaux ouverts, les portions servies, les repas sautés, les manques et la faim par personne. Elle expose l’état observable du jour. Le menu du petit-déjeuner utilise pour ce premier lot les mêmes portions que les autres repas.

## Raccord aux quarts et à la carrière

- `repas.avancer(c, debut, minutes, prendre_paquets, deposer_production=...)` traite l’intervalle de minutes absolues `[debut, debut + minutes)`. Les résultats ne dépendent pas du découpage de l’intervalle. Les minutes déjà traitées sont ignorées après reprise d’une sauvegarde ou passage simultané du moteur de carrière et des quarts.
- `repas.journee(c, jour, prendre_paquets)` traite la journée entière en utilisant ce même moteur. Le jour est celui qui commence à la minute `jour * 1440`. L’appelant découpe le temps aux changements d’escale, de vaisseau et d’effectif, et traite la dernière journée avant de fermer la mission.
- `prendre_paquets(nombre)` retire du stock le nombre qu’il peut réellement fournir et rend cette quantité. `deposer_production(nombre)` ajoute au même stock la récolte de la serre et rend le nombre de paquets effectivement stockés. Sans dépôt, une récolte ne nourrit personne. Le module tient le compte des portions restant dans les paquets ouverts, en commun et par personne. Dans les prévisions, le besoin et la production s’affichent séparément. Le prélèvement net prévu sur les réserves conserve le calcul d’autonomie actuel.
- Dans le mode animé, `service_en_cours(c, minute)` donne le résultat des trente minutes qui suivent chaque service. Le décor de repas et les déplacements peuvent s’appuyer sur lui. L’envie de manger doit lire `repas.faim(c, nom, minute)` lorsque le service par créneau est actif. Les autres envies et les tâches sociales gardent leur fonctionnement.
- L’ancien prélèvement quotidien et son malus de fatigue collectif cèdent la place au moteur par créneau lorsque celui-ci traite le jour. Le code des sacs, des pertes et du ravitaillement continue à tourner. `repas.rendement(c, nom)` donne le facteur individuel à employer dans les tâches.
- `repas.commande(c, args, minute)` peut être appelée par la console. L’indicateur de qualité existant peut afficher séparément `repas.resume(c, minute)`. Une partie ancienne commence avec une faim nulle et aucun paquet ouvert dans `c.vie["repas"]`.

Lancer `python3 -m unittest tests.test_repas` pour comparer les états et les stocks après trois jours joués à la minute, d’un seul coup et jour par jour. Le raccord des appels dans le jeu suit le partage C-M40 et C-M41 avec le fil graphique.
