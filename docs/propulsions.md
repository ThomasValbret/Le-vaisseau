# Moteurs et façons de voler

Trois commandes suffisent :

- `moteurs` : ce que valent les moteurs montés, et le poids du carburant ;
- `vol` : toutes les façons de faire le voyage, avec leur durée et ce qu'elles brûlent ;
- `vol MOTEUR ALLURE [APPOINT]` : en choisir une, qui reste choisie. `vol auto` laisse faire le pilote.

Sans choix de votre part, La Parole essaie la longue dérive, puis la demi-dérive. Elle garde la première que permettent les vivres et le carburant, sans dépasser la moitié de l'autonomie en vivres, ni une fois et demie le trajet le plus court. Si le trajet est plus long, elle passe au plein débit. Les autres vaisseaux volent en poussée continue. Si une allure est impossible, le pilote prend la plus rapide qui passe.

## 1. Cinq caractéristiques

| Caractéristique | Ce qu'elle change |
|---|---|
| **Poussée** (kN) | l'accélération, donc la durée du voyage |
| **Vitesse d'éjection** (km/s) | la sobriété : deux fois plus vite, deux fois moins de carburant |
| **Durée** | combien de temps il pousse d'affilée avant de devoir s'arrêter. Éteint, il refroidit aussi longtemps qu'il a brûlé |
| **Allumage** | le temps pour l'allumer ou le couper, ce qui compte en combat |
| **Carburant** | sa sorte, et les tonnes que contiennent les réservoirs |

**Le carburant pèse.** Les pleins sont faits au départ, et le vaisseau les traîne. Trop de réservoirs le ralentissent.

**Les améliorer.** Il y a trois voies :

- **les technologies**, qui agissent chacune sur une caractéristique d'un moteur. Chaque moteur a plusieurs mécanismes, en plusieurs générations : pour l'ionique, les réflecteurs ioniques, puis les réflecteurs ioniques améliorés, mais aussi les grilles en carbone ou les faisceaux jumelés ;
- **le réglage**, `regler MOTEUR RÉGLAGE`, deux jours à quai avec un bon mécanicien. Il prend d'un côté ce qu'il donne de l'autre : `poussee`, `economie`, `endurance`, `nerveux` ou `standard` ;
- **le chantier** : plus de moteurs, d'autres réservoirs, une coque plus légère.

## 2. Les moteurs

| Moteur | Poussée | Éjection | Durée | Allumage | Carburant |
|---|---|---|---|---|---|
| Fusion continue | 0,66 kN | 350 km/s | sans limite | 30 min | deutérium |
| Plasma dense | 1,1 kN | 280 km/s | sans limite | 20 min | deutérium |
| Poudre | 1 000 kN | 2,9 km/s | 3 min, une fois | 1 s | 14 t, dans la tuile |
| Chimique liquide | 2 500 kN | 3,7 km/s | 30 min | 6 s | méthane et oxygène |
| Nucléaire thermique | 257 kN | 8,5 km/s | 1 h | 20 min | hydrogène |
| Effet Hall | 0,039 kN | 28 km/s | sans limite | 2 min | gaz rares |
| Ionique | 0,024 kN | 50 km/s | sans limite | 5 min | gaz rares |
| Magnétoplasma | 0,053 kN | 100 km/s | sans limite | 5 min | gaz rares |
| Fragments de fission | 0,006 kN, trois pièces au moins | 5 170 km/s | sans limite | 1 h | 2 t, dans la tuile |
| Voile solaire | 0,005 kN près de la Terre | | sans limite | 10 h | aucun ; faiblit loin du Soleil |
| Voile laser | 0,67 kN | | sans limite | 2 h | aucun ; un laser à Terre, Lune, Vénus ou Mars |
| Fusion pulsée | 4,3 kN | 175 km/s | sans limite | 45 min | deutérium |
| Antimatière | 5,4 kN | 1 000 km/s | sans limite | 1 h | deutérium |

**Chaque moteur a plusieurs façons de pousser**, des régimes et parfois une taille minimale : voir [comment pousse chaque moteur](moteurs.md). Les poussées en sortent, par le calcul.

**D'où viennent ces chiffres.** Les moteurs qui existent ont leur vraie vitesse d'éjection, donc leur vraie consommation : [Raptor à vide](https://en.wikipedia.org/wiki/SpaceX_Raptor) (380 s) pour le chimique, [NERVA](https://en.wikipedia.org/wiki/NERVA) (841 s, essayé au sol) pour le nucléaire thermique, les propulseurs AEPS (2 900 s) pour l'effet Hall, un peu mieux que le NEXT-C de la NASA (41 km/s) pour l'ionique. Une tuile électrique vaut un groupe entier de propulseurs.

**La puissance par kilo** décide de tout le reste : un moteur économe qui en manque accélère à peine.

- Fusion : aucun moteur n'existe. La fusion continue suit l'[étude de la NASA pour un voyage vers Jupiter](https://ntrs.nasa.gov/citations/20205007513), 8,62 kW par kilo, le plus favorable des chiffres publiés. Le [Direct Fusion Drive](https://arxiv.org/abs/2009.12621) en annonce autour de 1. Le plasma dense et la fusion pulsée gardent leur écart avec elle : ce sont des conventions de jeu.
- Fission électrique : environ 50 W par kilo, réacteur, radiateurs et propulseurs compris, soit les [20 kg par kilowatt visés](https://www.nationalacademies.org/read/25977/chapter/5) pour un voyage vers Mars. Une unité d'énergie du bord vaut 50 kW, et 60 % de celle d'un moteur électrique finit dans son jet.

D'autres, plus théoriques, n'arrivent qu'avec des technologies tardives. Tous ne sont pas découverts dans chaque partie.

| Moteur | Poussée | Éjection | Contrainte |
|---|---|---|---|
| Eau salée nucléaire | 5 600 kN | 66 km/s | sillage très radioactif, une heure au plus |
| Explosions extérieures | 910 kN par pièce à quatre, deux au moins | 18 km/s | une charge toutes les 0,86 s ; un titre pour détenir des charges nucléaires ; de 0,3 à 124 000 km/s selon la version, voir [la famille Orion](moteurs.md#la-famille-orion) |
| Voile à fragments de fission | 0,18 kN | 73 km/s | poussée très faible |
| Laser à photons recyclés | 40 kN | | un émetteur aux deux bouts, ou freiner à la fusion |
| Voile magnétique poussée par faisceau | 30 kN | | un émetteur au départ ; se freine elle-même |
| Chapelet de projectiles | 40 kN | | un départ de la Lune ou de Mars ; se freine lui-même |
| Piste d'ergols | 20 kN | | ramasse son carburant, seulement entre la Terre et Mars |
| Fusée photonique | 0,12 kN | celle de la lumière | sillage de rayons gamma |

Trois autres ne se montent pas sur votre vaisseau : la **voile à micro-ondes**, pour des sondes sans personne à des centaines de g ; le **collecteur interstellaire**, qui ne prend qu'au-delà de 3 % de la vitesse de la lumière ; le **moteur à trou noir**, qui ne s'éteint jamais et qu'aucun port n'accueille.

**Rien ne dépasse la lumière.** Pousser plus longtemps en rapproche sans l'atteindre. À très grande vitesse, le temps passe moins vite à bord : l'écran donne alors les deux durées, et seule celle du bord use les vivres.

## 3. Principal, appoint, translation

- **Principal** : celui qui fait le voyage. Les poussées de deux moteurs différents ne s'ajoutent pas.
- **Appoint** : poudre, chimique, nucléaire thermique ou explosions donnent un élan au départ. L'appoint brûle d'abord, puis le moteur de route prend la suite. Le chimique ne donne que quelques centaines de m/s : cela économise du carburant de route plus que du temps. C'est en combat et près d'un port qu'une forte poussée sert.
- **Translation** : des tuyères à gaz froid (40 kN), liquides (110 kN) ou électriques (15 kN) font glisser le vaisseau de côté. En voyage, elles évitent jusqu'à 40 % de la force d'un choc.

## 4. Les allures

| Allure | Ce que l'on fait | Effet, comparé à la poussée continue |
|---|---|---|
| `continue` | accélérer la moitié du trajet, freiner l'autre | le plus rapide pour un moteur donné |
| `rapide` | à puissance égale, jeter plus d'ergols moins vite | Terre-Lune en 9 jours au lieu de 21 pour La Parole, avec trois fois plus de gaz |
| `derive` | couper les moteurs la moitié du temps | 15 % plus long, 42 % de carburant en moins |
| `longue_derive` | un élan, un long silence, un freinage | 2,3 fois plus long, 77 % de carburant en moins |
| `reserves` | brûler 90 % du plein, dériver le reste | s'adapte aux réservoirs et à la durée du moteur |
| `voile_frein` | freiner sur le vent solaire | comme `derive`, avec moitié moins de carburant ; demande une voile magnétique |
| `relais` | un émetteur lance, les moteurs à fusion arrêtent | un seul émetteur suffit, au départ |
| `survol` | ne jamais freiner | sondes et drones seulement |

**Le plein débit.** La puissance d'un jet vaut poussée × éjection / 2. Un moteur électrique ou à fusion peut donc pousser plus fort en éjectant moins vite, et brûle alors plus d'ergols par seconde. Ce qu'il sait vraiment donner vient de ses régimes ([comment pousse chaque moteur](moteurs.md)) : un moteur ionique ne pousse que 1,5 fois plus fort en jetant deux fois moins vite. Entre deux régimes de même ergol, le pilote passe sans à-coup, et cherche le plus fort que paient les réservoirs (`propulsions.gamme`).

**Changer d'ergol.** Un même moteur peut accepter deux ergols et pousser très différemment avec chacun. Les éclats de fission seuls sortent à une vitesse énorme, mais poussent trop peu pour déplacer La Parole. Si l'on souffle de l'hydrogène dedans, ils poussent cent fois plus, et Mars passe à quatre à six mois de la Lune, selon la date. Le plan essaie chaque ergol et garde, pour chaque allure, celui qui permet le voyage, puis le plus rapide (`propulsions.usages`). L'écran `vol` nomme le régime choisi. La chaleur compte aussi : tous les moteurs que l'on peut poser ne peuvent pas être refroidis.

**Fort aux deux bouts, sobre en route.** Le cœur à deux usages chauffe son hydrogène pour donner un grand coup, puis fait du courant au ralenti : des arcs jettent alors le même hydrogène près de deux fois plus vite, avec une poussée trente mille fois plus faible. Le plan cherche combien laisser à la route, et compare avec le régime fort seul (`deux_temps.py`). Le pilote donne le premier coup, passe aux arcs pendant que le cœur refroidit, garde l'hydrogène du dernier coup, puis repasse au régime fort pour s'arrêter. Si les arcs ne suffisent plus, le régime fort finit seul.

Ce que l'on y gagne dépend de la date et du poids des moteurs. Près d'une planète, un coup fort rapporte plus qu'il ne coûte, et les arcs n'en profitent pas. Avec environ 400 t de cœurs, de la Terre à Mars, on épargne 1 à 4 % d'hydrogène à certaines dates, et rien à d'autres : le plan garde alors le régime fort. C'est parfois assez pour ouvrir une route que les réservoirs fermaient : 309 jours en partant au jour 30, avec 1 940 t d'hydrogène. Avec quelques cœurs seulement, les arcs ne comptent pas.

**Aux deux bouts**, le port est une station haute, loin de la planète : il faut encore quitter son attraction (plus bas), mais l'accostage lui-même ne prend que quatre heures. Un moteur trop faible pour décoller, ou même pour monter d'une orbite basse, peut donc voyager. Les voiles et les vaisseaux lancés par un émetteur comptent encore des jours de sortie d'orbite.

**La date du départ compte.** Les astres tournent vraiment. La Terre et Mars sont à 0,37 ua au plus près, à 2,68 ua au plus loin. `vol` donne la distance du jour et le prochain bon moment, quand attendre raccourcit nettement la route.

**Aucune mission ne fixe la durée d'un trajet entre deux ports.** Elle sort du calcul de vol (`chantier/transferts.py`), le même pour tous les moteurs :

- l'élan se garde. Une poussée de force x pendant un temps t donne une vitesse x × t, et seule une poussée inverse la retire ;
- on part avec la vitesse du port que l'on quitte, et il faut prendre celle du port où l'on va ;
- les ports tournent. On vise la place où sera le port à l'arrivée, et la distance en dépend ;
- le Soleil courbe la route de tout le monde ;
- le moteur ne donne jamais plus que sa poussée, divisée par la masse du moment.

La plupart des voyages ont donc trois temps : une poussée au départ, une route sur l'erre, une poussée pour arriver. La date change alors tout. Pour La Parole, de la Lune à Mars, au plus vite :

| Départ | Durée | Gaz brûlé, sur 650 t |
|---|---|---|
| jour 12 | 292 jours | 558 t |
| jour 50 | 275 jours | 444 t |
| jour 90 | 245 jours | 393 t |
| jour 130 | 218 jours | 408 t |
| jour 190 | 328 jours | 577 t |
| jour 240 | 419 jours | 520 t |
| jours 280 à 480 | hors d'atteinte | |
| jour 600 | 371 jours | 578 t |
| jour 730 | 328 jours | 489 t |

Un trajet plus lent épargne beaucoup de gaz : 347 jours et 154 t en partant au jour 50. Ce sont des prévisions. Volé en entier après la première mission, équipage au travail, un départ au jour 12 arrive au bout de 318 jours pour 292 prévus. Il reste alors environ 45 jours de vivres : les soutes en tenaient 448 pour l'équipage au complet, moins ce que les inventaires négligés ont égaré.

**De la Terre à la Lune, on monte.** On ne quitte pas la Terre pour aller à la Lune. Un moteur plus faible que l'attraction tourne autour de la Terre en élargissant son orbite : chaque mètre par seconde donné le fait passer à une orbite plus haute et plus lente. Le port de la Terre est à 100 000 km de son centre : il faut 0,98 km/s pour rejoindre la Lune (`puits.spirale`). L'élan compté est celui que les moteurs donnent vraiment dans le vol. Moteurs coupés, on tourne sans monter, et l'on arrive d'autant plus tard. Un détour se paie d'avance. Au-delà d'un centième de m/s², le moteur l'emporte et le vol est presque droit : le calcul autour du Soleil suffit.

**Près d'une planète, un moteur fort plonge.** Une poussée rapporte d'autant plus que le vaisseau va vite. Un moteur assez fort freine donc un peu au port, tombe vers la planète, pousse au plus bas, là où il va le plus vite, puis s'en va. À l'arrivée, il fait le même geste à l'envers. Le port de la Terre est assez haut pour que la chute dure un jour ou deux. Une longue poussée se partage entre plusieurs passages, et la durée du moteur ne compte que pour la plus longue. Le vaisseau garde un seul cap pendant tout le geste : freiner en haut et accélérer en bas, c'est pousser du même côté. Le plan choisit entre cette route et la route droite, selon ce qu'elles brûlent.

Personne n'a décidé quels moteurs y gagnent : c'est le calcul qui le dit. Une Parole où l'on monte six cœurs chauffés et 1 100 t d'hydrogène atteint Mars depuis la Terre en 275 jours en plongeant aux deux bouts, alors que ses réservoirs n'y suffisent pas en route droite, aux mêmes dates. Un moteur ionique ou à fusion pousse trop peu : le vaisseau aurait fait plusieurs tours avant qu'il ait fini. On plonge près de la Terre, de Vénus et de Mars. Pas près de la Lune, dont le port tourne avec elle, ni près d'un astéroïde, trop léger. Tout près de la planète, on ne peut ni couper les moteurs, ni se détourner, ni changer d'allure.

**Un moteur faible s'éloigne en tournant.** Trop faible pour plonger, il pousse vers l'avant sans relâche (`chantier/evasion.py`). Le vaisseau tourne de plus en plus au large, puis file droit. À l'arrivée, il fait la même route à l'envers. Ce que cela coûte dépend d'un seul rapport : la poussée comparée à l'attraction de la planète au port. La route est calculée pas à pas, attraction et poussée comprises. Pour un vaisseau qui accélère à 0,4 mm/s², trois fois moins que La Parole à plein débit :

| Port | De trop, par rapport à un vol sans planète | Durée de la manœuvre |
|---|---|---|
| Lune | rien : elle garde un peu de la vitesse de la Lune | 1 mois |
| Terre | 0,95 km/s | 2 mois |
| Vénus | 0,8 km/s | 1 mois et demi |
| Mars | 0,45 km/s | 1 mois |

De la Lune, c'est la Terre que l'on quitte. La Lune peut être n'importe où sur son orbite : le vaisseau tourne jusqu'à partir du bon côté, et il n'y a plus de mauvais jours du mois. Ces manœuvres font partie du voyage et de sa durée. Pendant la sortie, on peut couper les moteurs, changer d'allure ou se détourner : on s'éloigne d'autant plus tard, et un détour se paie d'avance. Pendant la descente, il est trop tard pour changer d'allure.

Mars se rapproche tous les 780 jours environ. La première mission, vers la Lune, dure neuf jours : elle laisse près de huit mois pour partir. Vénus, elle, se rapproche ensuite : c'est la destination de la seconde année. Mars revient à portée vers le jour 520, par une route longue. De Mars, on ne rentre pas avant le jour 600 environ. La Ceinture reste hors d'atteinte presque toujours : 438 jours de vol en partant vers le jour 60, pour 448 jours de vivres. Mieux vaut ajouter des soutes. Quand aucun départ n'est possible, le refus dit dans combien de jours les planètes seront au mieux (`meilleur_depart`), et l'écran `vol` cherche le prochain jour où l'on peut vraiment partir (`prochain_depart`). Le port facture le gaz réellement brûlé, donc attendre une bonne date se paie en temps mais économise des crédits.

**Une route longue pousse presque tout le long.** Deux poussées, au départ et à l'arrivée, laissent trop peu de temps à un moteur faible quand la planète visée est mal placée. Il peut alors pousser un peu chaque jour, pendant tout le voyage : la route se resserre vers Vénus, ou s'élargit vers Mars, en faisant jusqu'à plus d'un tour du Soleil (`chantier/longues.py`). Le calcul coupe le voyage en tronçons de deux à quatre semaines. Dans chacun, le moteur garde une poussée et un cap. On cherche les plus petites poussées qui mènent à la bonne place, à la bonne vitesse, à la bonne heure, sans jamais dépasser ce que le moteur donne. Le plan n'essaie cette route que si deux poussées ne suffisent pas. Pour La Parole, partie de la Lune :

| Départ | Route la plus courte | Route la plus sobre |
|---|---|---|
| jour 121 | Vénus en 307 jours, 561 t | 419 jours, 194 t |
| jour 240 | Vénus en 231 jours, 574 t | 275 jours, 211 t |
| jour 360 | Vénus en 129 jours, 563 t | 194 jours, 373 t |

Vénus reste ouverte toute la première année, jusque vers le jour 470, puis se rouvre vers le jour 550. Mars y gagne aussi : la route reste ouverte un mois et demi de plus, et s'ouvre cinq mois plus tôt la fois suivante. Dans le vol joué, le pilote refait le compte à chaque tronçon, de l'endroit où il est vraiment. Avec l'ancien moteur, à fission, parti au jour 300, un vol de 245 jours prévus est arrivé en 235.

**L'inclinaison.** L'orbite de Mars penche de 1,85°. Quand l'arrivée est presque à l'opposé du départ, viser droit dessus obligerait à passer par-dessus le Soleil, pour 6 km/s de plus. Le pilote part donc dans le plan de son orbite et corrige l'inclinaison en chemin, là où elle coûte peu (`transferts._dans_le_plan`).

Dans la partie minute par minute, le pilote vole ce même trajet et le corrige. S'il n'a plus assez d'ergols pour la route prévue, il arrive plus tard, pour garder de quoi freiner. S'il manque de peu son arrivée à la Lune, il finit sur place en quelques heures ou quelques jours, au lieu d'attendre un tour complet. La carte et l'onglet Mission montrent ce vol réel : la place du vaisseau, la distance du port, la vitesse par rapport à lui, l'heure d'arrivée et le gaz restant (`detours.position`).

**Prendre du temps en route**, c'est couper les moteurs (`detours.retarder`). Le récit dit combien de temps ils se taisent, le vol dit ce que cela coûte. Sur l'erre, rien : on garde son élan. Pendant une poussée, à peu près le temps perdu. Pendant le freinage, on ne coupe pas, car on manquerait le port : le travail se finit à quai, le vaisseau amarré. Le prix est écrit à côté du choix.

**Tourner.** Les tuyères orientables tournent le vaisseau. Quand elles manquent, des gyroscopes le font, un demi-tour en dix minutes environ, sans rien jeter.

**Se détourner** (`chantier/detours.py`) : `chiffrer(c, jours=…)` ou `chiffrer(c, ecart_km=…)` dit le retard et le gaz que coûterait un détour, ou pourquoi il est impossible, sans rien changer. `inscrire(c, devis, "l'épave")` change la route : le vaisseau va s'arrêter à côté du point visé, puis repart. Sans le volume du bord, les ergols sont brûlés d'avance et les jours ajoutés.

## 5. Changer en route

Pendant le voyage, `vol` montre où l'on en est : phase, vitesse, carburant restant, et toutes les façons de finir. `vol MOTEUR ALLURE` en change.

- **La vitesse acquise reste.** Accélérer de nouveau part de là. Couper les moteurs laisse filer.
- **Il faut pouvoir s'arrêter.** Si la distance qui reste est trop courte pour freiner, le choix est refusé, et l'écran donne les deux distances.
- **Allumer prend du temps.** Le vaisseau file pendant qu'un autre moteur chauffe.
- **Le carburant brûlé ne revient pas**, et un laser ne porte plus au-delà d'une unité astronomique.

**Quand un moteur faiblit**, l'équipage recalcule tout seul la meilleure façon de finir et vous prévient. S'il est trop tard pour freiner, on dépasse la destination et l'on revient. Sans aucun moteur, on attend un remorqueur.

## 6. Ce qu'il faut autour d'un moteur

`moteurs` donne la fiche de chacun, et une ligne « À revoir » pour chaque défaut.

**L'énergie.** La puissance d'un jet vaut la poussée multipliée par la vitesse d'éjection, divisée par deux.

| Source | Moteurs | Ce que cela change |
|---|---|---|
| Son propre réacteur, ou son carburant | fusion, chimiques, poudre, nucléaires | le réacteur du bord n'alimente que les aimants |
| Le réacteur du bord | Hall, ionique, magnétoplasma | ils prennent ce que le reste ne consomme pas ; en combat, les armes passent avant |
| Une chambre dédiée | fusion pulsée (banc de condensateurs), antimatière et fusée photonique (cœur à antimatière) | sans elle, ils ne poussent pas |
| Une force du dehors | voiles, faisceaux | rien à bord |

Une **centrale de propulsion** ne sert qu'aux moteurs. Un **banc de condensateurs** les allume deux fois plus vite.

**L'équipe.** La plupart demandent des gens des machines, moins pour chaque moteur de plus. Un automate en vaut un. Un poste mal tenu pousse moins, brûle plus et s'allume plus lentement. Les moteurs chimiques et à poudre se commandent à distance, sans personne.

**L'agencement.**

- À la **poupe**, un moteur pousse. À la **proue**, il freine sans que l'on se retourne. Sur un **flanc**, sa tuyère est rabattue vers l'arrière.
- Une tuile juste derrière la tuyère la bouche.
- Des moteurs décentrés feraient tourner le vaisseau : les plus écartés du centre de masse se brident. Leur débattement rattrape une partie de l'écart. Le plan compte la même perte que le vol (`machines.part_centree`).
- On ne dort pas à côté d'une source de rayonnement.
- Un réservoir d'ergols liquides, d'hydrogène ou de poudre explose s'il est crevé. Mettez-le hors des zones de vie, sur un châssis sans air.

**L'usure.** Chaque moteur perd un peu de son état en poussant, et sa poussée baisse avec lui. Il encaisse aussi une part des chocs.

**À quoi servent encore le liquide et la poudre ?** À partir fort, à esquiver, à s'éloigner d'un port quand le réacteur est mort. La poudre brûle jusqu'au bout ; le liquide s'éteint et se rallume.

## 7. Les fortes accélérations

**Chaque corps a son seuil**, de 4 à 6 g sans équipement. Il dépend d'abord de la formation : 2 g de plus pour un pilote de chasse, 3 g pour qui est entraîné au vol spatial. Tous ont au moins la première. Il dépend aussi de la constitution, du monde d'enfance, de l'âge, du métier et de l'entraînement, qui se perd en quatre semaines. Une blessure l'abaisse. Le siège couché, le pantalon anti-g et le masque de 2155 ajoutent 20 % à tout l'équipage.

**Le temps compte autant que la force.** Au seuil, on tient environ huit minutes. À 1,2 fois le seuil, douze secondes. Pendant dix jours, on ne supporte guère plus de 1,5 g.

| Stade | Effet |
|---|---|
| Se déplace avec peine | la personne travaille moins vite |
| Respire difficilement | idem, et elle s'épuise |
| Ne peut plus bouger | elle ne fait plus rien |
| Perd connaissance | se réveille en quelques secondes si la poussée cesse, un jour de repos |
| Embolie pulmonaire | vingt jours de repos |
| Embolie cérébrale | soixante jours de repos |
| Mort | |

Un médecin de bord divise ces repos par deux.

**L'IA de bord s'arrête à 0,8 fois la moyenne du bord**, passagers compris. Les plus fragiles peuvent donc souffrir avant : l'écran `vol` les nomme. `depasser 2` autorise deux g de plus, jusqu'à la prochaine arrivée. Les personnes blessées par cet ordre vous font moins confiance.

**Le vaisseau souffre aussi**, du moins fixé au plus fixé : meubles (8 g), équipements extérieurs (10 g), machines (12 g), moteurs (18 g), ponts, portes, cloisons, puis coque (30 g). Ces valeurs valent pour l'acier. Rien ne casse d'un coup : une tuile fatigue d'abord (vingt secondes à 1,1 fois sa limite, deux au double), puis elle se fissure, s'abîme et s'arrache avec ce qu'elle porte. Quand un tiers de la structure est parti, tout se disloque.

**Les drones n'ont pas de corps à ménager.** Leur IA s'arrête à 0,9 fois la limite de leur pièce la plus fragile. On peut la forcer : le drone pousse alors à fond, et ses pièces cèdent après le même délai, la plus fragile d'abord.

**S'équiper** : combinaison anti-g, implant d'endurance, cuves d'immersion (+60 % s'il y a une place pour chacun). Les technologies améliorent chaque point : endurance, conscience, souffle, vaisseaux sanguins, mouvements, fixations.

**Se déplacer et travailler pendant une poussée.** Jusqu'à 1 g, rien ne change.

| Poussée | Se déplacer | Travailler |
|---|---|---|
| de 1 à 2 g | de plus en plus lentement, jusqu'à l'arrêt entre 2 et 3 g selon le corps | debout, d'autant moins ; assis à la passerelle, normalement |
| de 2 à 3 g | presque personne, chacun rejoint un siège | à la passerelle seulement, de moins en moins |
| plus de 3 g | personne | rien : tout le monde est allongé et sanglé |

L'écran `vol` le dit pour chaque façon de voler, et le bord le signale quand un palier est franchi. Aller vite se paie donc en travail perdu. Entre la Terre et Mars, 1 g tenu tout du long donnerait 2,2 jours et 3 g 1,2 jour : au-delà de 1 g, on gagne peu.

À plein débit, un aviso à fusion pousse à 0,06 g, un moteur en régime de combat bien davantage. Les fortes pesanteurs viennent donc du combat, du coup de départ et des moteurs tardifs.

### Avancées théoriques des moteurs

Certaines technologies permettent ce que la science actuelle ne sait pas faire :

- **relais direct** : passer d'un moteur à l'autre sans attendre l'allumage ;
- **jet inversé** : freiner sans se retourner ;
- **jet orientable** : pousser de côté avec le moteur principal, et ignorer un moteur mal centré ;
- **moteurs accordés** : deux propulsions ensemble pour une manœuvre, si l'énergie et l'équipe suffisent ;
- **voile vive** : passer au freinage à la voile en plein vol, même sans l'avoir prévu au départ ;
- **appui interstellaire** : freiner sans voile, au-delà de 3 % de la vitesse de la lumière.

## 8. Limites actuelles

- En route, l'accélération arrache des éléments, mais seule une bataille peut disloquer tout le vaisseau.

- Les moteurs connus suivent leurs vrais ordres de grandeur, électriques compris. Ceux à fusion suivent des études, jamais essayées. Pour les théoriques, [une colonne](moteurs.md) dit lesquels reposent sur une étude et lesquels sur une hypothèse.
- Les pleins sont toujours complets. On ne part pas encore avec des réservoirs à moitié vides pour alléger le vaisseau.
- La distance d'un trajet est celle des deux ports à mi-parcours, car le vaisseau garde la vitesse du monde qu'il quitte et prend celle du monde qu'il rejoint. Cela ne sert plus qu'aux voiles, aux lanceurs restés au port et aux voyages en plusieurs parties. Les autres suivent la partie 4.
- Un voyage à étape et une escorte ont encore une distance fixée par la mission, et leur durée en sort. Le vaisseau ne s'arrête pas vraiment à l'étape.
- L'attraction d'une planète agit sur la montée de la Terre à la Lune, sur les plongées et sur les sorties en tournant. Un moteur trop fort pour tourner et parti de la Lune ne la compte pas encore. Pendant une plongée ou une sortie, la place du vaisseau suit la route calculée d'avance : seul l'élan donné vient des moteurs, et une poussée manquée retarde sans dévier.
- Une route longue ne se partage pas entre deux régimes, et son départ ne profite pas d'un appoint.
- Un moteur qui accepte deux ergols n'en brûle qu'un pendant tout un trajet.
- Un moteur à deux régimes ne les partage que sur un vol choisi à quai, et seulement s'ils brûlent le même ergol. En route, changer d'allure le ramène au régime fort jusqu'à l'arrivée, et ses détours se comptent au régime du moment, donc très courts sous les arcs.
- Une escale du récit tombe à un moment du voyage, pas à un endroit. Les étapes que vous ordonnez, elles, ont une vraie place : voir [Tracer sa route](navigation.md).
- Les gyroscopes ne saturent jamais et leur courant n'est pas compté.
- En texte, on ne change de vol qu'aux arrêts du récit. Le jeu en tuiles pourra le faire à tout moment.
- Les quarante modèles sortent du chantier avec des moteurs à fusion ou à plasma, trop faibles pour esquiver un tir : ceux qui sont armés reçoivent aussi deux moteurs chimiques. Les autres se montent.
- Les indemnités suivent encore une distance moyenne, quelle que soit la date.

- Une technologie qui allège une pièce ne donne aucune poussée. Elle retire des tonnes, et l'accélération monte d'autant dans le calcul du vol. La coque fait plus de la moitié du poids des tuiles : c'est là que l'on gagne le plus.
- D'où vient chaque moteur, et ce que l'on en a vraiment vu : [la filière de propulsion](filiere-propulsion.md).

## 9. Pour développer

- `chantier/contenu.py` : les caractéristiques de chaque tuile. Un effet de technologie s'écrit `tuile.champ`, en pourcentage : `poussee`, `ejection`, `duree`, `allumage`, `lateral`, ou `tonnes` pour un réservoir.
- `chantier/propulsions.py` : `PROPULSIONS`, `ALLURES` et `REGLAGES`, une ligne chacune. `voler()` calcule un tronçon sans connaître la partie. `caracteristiques(c, moteur)` rend les valeurs du bord.
- `c.plan(mission)` rend le vol retenu, et `c.mission["plan"]` celui en cours. `phase(plan, f)` dit ce qui se passe à la fraction f d'un tronçon.
- `phases(plan)` découpe le voyage, orbites comprises : `[{nom, jours, acceleration, de, a, troncon}]`, vitesses en km/s. `situer(plan, jours)` dit où l'on en est : phase, vitesse, part du tronçon faite.
- `suites(c)` liste les façons de finir, `virer(c, moteur, allure)` en applique une, `surveiller(c)` passe chaque jour.
- `chantier/machines.py` : la fiche de chaque machine, l'énergie, l'équipe, l'agencement et l'usure.
- `chantier/acceleration.py` : `profils(c)` une fois, puis `subir(profil, etat, g, secondes)` et `stade(profil, etat, g)`. `contraindre(c, g, secondes, essai)` pour la coque, `limite_ia`, `permise` et `en_danger` pour la limite. Champs lus chez les personnes et dans les technologies : `endurance_g`, `conscience_g`, `souffle_g`, `vaisseaux_g`, `mobilite_g` ; pour la coque, `tenue_g`. Les avancées théoriques s'écrivent `agencement.NOM`.
- `objets/effort.py` : la même règle pour une pièce de drone. `limite(tenues)`, `permise(tenues, moteur, force)`, `subir(tenues, efforts, g, secondes)`, `menacees(tenues, g)`.
- `utile(c, heures, habite, delai)` rend l'accélération tenable pour une manœuvre, `translation(c)` celle de côté.
