# Portions, faim et nutrition

Chaque créneau de repas peut servir au plus une portion ordinaire à chaque personne. Les trois créneaux de bord sont à 6 h, 12 h et 19 h. Le capitaine peut retirer chacun de ces créneaux pour tout le bord. La commande prévue est `repas matin non`, `repas midi oui` ou `repas soir non`. Elle s’applique aux prochains services. Si un créneau est fermé, personne ne mange à ce service. Un personnage peut aussi sauter un repas ouvert si sa faim est inférieure à son seuil du moment.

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

La faim croît à une vitesse propre à la personne et redescend après une portion. Le seuil d’appétit varie à chaque repas. Trois portions couvrent les besoins journaliers, y compris celui du plus fort appétit. Les effets de la privation dépendent de ce que chacun a reçu sur l’ensemble de la journée et du déficit accumulé. Une réserve absorbe les écarts ponctuels. La fatigue réduit progressivement le rendement. La privation augmente aussi l’irritabilité et fait baisser la confiance des membres d’équipage concernés. Les valeurs sont des paramètres de jeu. Le confort des repas par service, qui tient compte des cuisines, de la variété et du travail d’intendance, garde son calcul.

La commande `repas` est préparée pour afficher les créneaux ouverts, les portions servies, les repas sautés, les manques et la faim par personne. Elle expose l’état observable du jour. Le menu du petit-déjeuner utilise pour ce premier lot les mêmes portions que les autres repas.

## Urgences et reprises

`declarer_urgence(c, code, personnes, debut, fin=None, nature="urgence")` mobilise explicitement les personnes données pendant l’intervalle de minutes absolues `[debut, fin)`. Le fil des évènements choisit les personnes réellement engagées : équipe d’avarie, équipiers combattant un incendie, combattants d’un abordage subi ou mené, etc. Le module ne déduit cette liste d’aucun grade, poste ou nom de spécialité. Une urgence sans fin connue reste ouverte ; `lever_urgence(c, code, fin)` la termine. Une urgence ne peut pas réécrire un intervalle déjà simulé.

Pendant la mobilisation, seules les personnes concernées ignorent les services collectifs : tous les autres convives sont servis normalement. Chaque service ouvert ainsi sauté est mémorisé dans l’urgence. À sa fin, au plus une portion de reprise est proposée par urgence et par personne ayant manqué un repas, selon sa faim et le stock disponible. Cette reprise suit les mêmes règles de prélèvement et de distribution que les autres repas. Si la fin coïncide avec un créneau collectif ouvert, le service ordinaire suffit et aucun second repas n’est servi à la même minute. Une fin hors créneau, une absence de faim ou un manque de stock peuvent donc laisser des repas effectivement manqués.

Les urgences actives, les mobilisations, les reports et les reprises sont enregistrés dans `c.vie["repas"]`. Ils restent sérialisables en JSON et donnent le même résultat quel que soit le découpage du temps.

## Nutriments, réserves et travail physique

Chaque personne présente, qu’elle soit capitaine, membre d’équipage ou passager, possède des réserves et une gravité de carence pour chacun des nutriments suivants :

| Nutriment | Réserve initiale, en jours de référence |
|---|---:|
| Énergie | 2 |
| Sodium | 3 |
| Protéines | 14 |
| Vitamine C | 30 |
| Vitamine D | 60 |
| Fer | 90 |
| Calcium | 120 |
| Vitamine B12 | 180 |

Ces durées sont des paramètres de jeu et non des constantes médicales. Les apports et les besoins utilisent la même unité. Une ration complète apporte une journée de référence de chaque nutriment ; chaque portion en apporte un tiers. La référence tient compte de la présence à bord et de l’appétit naturel de la personne, afin qu’un repas sauté sans faim ne devienne pas automatiquement une sous-nutrition.

`enregistrer_effort(c, nom, jour, minutes, intensite)` ajoute du travail réellement accompli avant la clôture du jour. L’intensité est `moderee` ou `intense`. Les durées sont cumulables. Le besoin de référence correspond à huit heures : l’effort augmente les besoins en énergie, en protéines et en sodium, davantage s’il est intense. Il ne majore pas artificiellement les besoins en vitamines. Aucun effort n’est déduit du nom d’un poste ou d’une spécialité : le moteur de tâches doit transmettre le travail effectivement effectué.

À la clôture du jour, les apports ordinaires et les portions de reprise couvrent d’abord les besoins. Un déficit puise dans la réserve du nutriment ; la carence ne s’aggrave que lorsque cette réserve ne suffit plus. Un excédent reconstitue la réserve et fait régresser la carence correspondante. Les réserves nutritionnelles sont initialisées aussi lors de la reprise d’une ancienne sauvegarde.

Les carences spécifiques ne rajoutent pas une seconde fatigue au déficit calorique. La fatigue, l’irritabilité et la perte de confiance conservent le calcul historique de la privation ; le suivi ciblé des carences sert au diagnostic et au traitement sans double peine.

## Diagnostic et traitement nutritionnel

`diagnostiquer(c, nom, jour, qualite)` réalise un examen dont la qualité est un entier de 0 à 1000, fournie par le système de soins. Le seuil de gravité détectable est `45 - 35 * qualite / 1000`. L’examen ne révèle que les carences atteignant ce seuil, sans faux positif et sans exposer les autres réserves. Une carence non diagnostiquée reste absente de `resume()`, de `commande()` et de `carences()`.

`prescrire(c, nom, nutriment, jour, doses=1, jours=1)` exige un diagnostic antérieur du nutriment concerné. Une dose représente un besoin quotidien de référence. Le traitement est administré à la clôture de chaque journée, à partir de son jour de début. `arreter_traitement(c, nom, nutriment)` interrompt la prescription en cours.

En vol, `prendre_supplements(nom, nutriment, nombre)` retire du stock ciblé ce qu’il peut réellement fournir et rend cette quantité. Une journée de traitement n’est décomptée que si toutes les doses prescrites ont été fournies ; un apport partiel est compté sans faire avancer la durée restante. À quai, les doses sont fournies par la station. Le journal public indique les doses demandées et réellement reçues. Les carences diagnostiquées encore actives et les traitements en cours sont visibles dans le résumé, mais aucune réserve ou carence cachée n’est divulguée.

## Raccord aux quarts et à la carrière

- `repas.avancer(c, debut, minutes, prendre_paquets, deposer_production=..., prendre_supplements=...)` traite l’intervalle de minutes absolues `[debut, debut + minutes)`. Les deux fournisseurs supplémentaires sont des arguments nommés et facultatifs. Les résultats ne dépendent pas du découpage de l’intervalle. Les minutes déjà traitées sont ignorées après reprise d’une sauvegarde ou passage simultané du moteur de carrière et des quarts.
- `repas.journee(c, jour, prendre_paquets, deposer_production=..., prendre_supplements=...)` traite la journée entière en utilisant ce même moteur. Le jour est celui qui commence à la minute `jour * 1440`. L’appelant découpe le temps aux changements d’escale, de vaisseau et d’effectif, et traite la dernière journée avant de fermer la mission.
- `prendre_paquets(nombre)` retire du stock le nombre de rations qu’il peut réellement fournir et rend cette quantité. `deposer_production(nombre)` ajoute au même stock la récolte de la serre et rend le nombre de paquets effectivement stockés. Sans dépôt, une récolte ne nourrit personne. Le module tient le compte des portions restant dans les paquets ouverts, en commun et par personne. Dans les prévisions, le besoin et la production s’affichent séparément. Le prélèvement net prévu sur les réserves conserve le calcul d’autonomie actuel.
- Les évènements transmettent les mobilisations et les activités physiques ; le système de soins transmet la qualité des examens et les prescriptions. Le fournisseur de suppléments est raccordé au stock choisi par le jeu, séparément des rations ordinaires. Ces entrées ne demandent aucune modification des règles de quarts, des soins ou des objets de bord dans ce module.
- Dans le mode animé, `service_en_cours(c, minute)` donne le résultat des trente minutes qui suivent chaque service. Le décor de repas et les déplacements peuvent s’appuyer sur lui. L’envie de manger doit lire `repas.faim(c, nom, minute)` lorsque le service par créneau est actif. Les autres envies et les tâches sociales gardent leur fonctionnement.
- L’ancien prélèvement quotidien et son malus de fatigue collectif cèdent la place au moteur par créneau lorsque celui-ci traite le jour. Le code des sacs, des pertes et du ravitaillement continue à tourner. `repas.rendement(c, nom)` donne le facteur individuel à employer dans les tâches.
- `repas.commande(c, args, minute)` peut être appelée par la console. L’indicateur de qualité existant peut afficher séparément `repas.resume(c, minute)`. Une partie ancienne commence avec une faim nulle, aucun paquet ouvert et des réserves nutritionnelles initiales dans `c.vie["repas"]`.

Lancer `python3 -m unittest tests.test_repas` pour comparer les états et les stocks après trois jours joués à la minute, d’un seul coup et jour par jour, y compris avec urgences, effort et traitement. Le raccord des appels dans le jeu suit le partage C-M40 et C-M41 avec le fil graphique.
