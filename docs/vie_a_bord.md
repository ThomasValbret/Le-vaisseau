# La vie à bord

Complète [Équipage et histoires](equipage_et_histoires.md). Cette page décrit ce qui est **déjà jouable** dans `chantier/vie.py`.

Pendant un voyage, il y a toujours quelque chose à faire. Chaque tâche demande des heures, selon le vaisseau et le nombre de personnes. À quai, la station prend le relais et l'équipage récupère.

## 1. Les tâches

Il y en a 36. Une tâche apparaît le jour où elle a un sens : 24 au départ, les autres quand le vaisseau grandit.

| Service | Au départ | Plus tard |
|---|---|---|
| **Machines** | réacteur, moteurs, radiateurs, filtres à air, eau, ronde de coque, joints, ergols, pièces | automates, drones, navette |
| **Navigation** | quart de passerelle, calcul de route, capteurs | |
| **Transmissions** | veille radio, contrôle des sceaux | |
| **Médecine** | visites, exercice physique, infirmerie | |
| **Intendance** | cuisine, nettoyage, inventaire, veillée | cultures, banque de semences, école de bord |
| **Sécurité** | rondes, exercices d'alerte | entraînement à l'abordage |
| **Armement** | | entretien des armes, simulation de tir |
| **Science** | | relevés scientifiques |
| **Piratage** | | audit des réseaux, leurres |
| **Tous** | formation | |

## 2. Négliger ou soigner

Une tâche mal couverte prend du retard. Au-delà d'un seuil, la négligence se paie sur quelque chose de réel : un réacteur s'use, quelqu'un tombe malade, la route s'allonge, le moral baisse.

Une tâche bien tenue compte ses jours sans faute. À 30, 100 et 300 jours, l'équipage le fête.

## 3. Diriger sans tout ordonner

- **Le rythme** : calme, normal ou forcé. Le rythme normal suffit tout juste au départ. Le calme repose, mais des tâches prennent du retard. Le rythme forcé fatigue et fâche les gens.
- **Les priorités** : haute, normale, basse ou arrêt, pour une tâche ou pour tout un service.
- **Les officiers** : un service dirigé traite d'abord ses retards, sans que vous ayez à le demander. C'est ainsi que l'on dirige 200 personnes.
- **Votre quart** : vous choisissez une tâche et vous y prenez votre part.

## 4. Travailler ensemble

Chaque jour, des paires partagent une tâche, souvent les mêmes. Selon les caractères, la fatigue et les retards, elles se rapprochent ou s'usent. Une amitié ou une dispute devient un choix du capitaine au voyage suivant : entendre, séparer, donner raison.

La formation se fait à deux : le plus habile d'un service montre, l'autre progresse, et un lien naît.

## 5. Les besoins de chacun

`besoins` dit comment va le bord. Sept besoins montent ou baissent un peu chaque jour, service par service.

| Besoin | Ce qui le comble | S'il manque |
|---|---|---|
| **Repas** | des cuisines, un cuisinier, une serre pour le frais | le moral baisse |
| **Eau** | le recyclage de l'eau tenu à jour | quelqu'un tombe malade |
| **Toilettes et lavage** | des sanitaires (12 personnes chacun), le nettoyage, peu de déchets | une infection |
| **Sommeil** | un rythme qui laisse dormir | on s'endort pendant son quart |
| **Loisirs** | du temps à soi, un carré, une serre, de bons voisins ([détail](service_et_loisirs.md)) | la lassitude |
| **Compagnie** | la veillée, un carré commun au-delà d'une petite équipe | les gens se heurtent |
| **Intimité** | des couchettes à deux plutôt qu'un dortoir, des alcôves fermées | les gens se heurtent |

Le métier compte : les machines salissent, les quarts de nuit fatiguent, les rondes isolent. Les longs voyages usent tout le monde. À quai, on se refait en quelques jours.

**Les couples.** Deux personnes très proches peuvent se mettre ensemble. Personne ne le décide pour elles. Elles se séparent si leur lien se défait.

**Les déchets.** Chacun en laisse un kilo et demi par jour. Un bord propre en recycle ou en compacte plus des deux tiers. Les soutes gardent le reste jusqu'au port, qui le reprend. En route, `larguer` les jette dans l'espace, ce qui déplaît à l'ONU.

**Le temps accéléré.** Les conséquences se calculent par jour et par service, même pour 200 personnes pendant un an. Les envies de chacun, d'heure en heure, disent seulement où il marche à l'écran. Regarder le bord ou accélérer donne donc la même partie.

## 6. Limites actuelles

- Un lien n'a qu'une dimension, de fâché à proche. Les clans, les secrets et les projets personnels restent à faire.
- Les réglages se font avant un voyage ou lors d'un évènement. On ne joue pas encore chaque geste un par un.
- L'équilibre vient de voyages automatiques, pas de vraies parties.
