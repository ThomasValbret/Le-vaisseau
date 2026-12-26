# Moteurs et façons de voler

Trois commandes suffisent :

- `moteurs` : ce que valent les moteurs montés, et le poids du carburant ;
- `vol` : toutes les façons de faire le voyage, avec leur durée et ce qu'elles brûlent ;
- `vol MOTEUR ALLURE [APPOINT]` : en choisir une, qui reste choisie. `vol auto` laisse faire le pilote.

Sans choix de votre part, La Parole essaie la longue dérive, puis la demi-dérive, puis la poussée continue. Elle garde la première que permettent les vivres et le carburant, sans dépasser 240 jours : souvent la longue dérive vers la Lune, la demi-dérive vers Mars. Les autres vaisseaux volent en poussée continue. Si une allure est impossible, le pilote prend la plus rapide qui passe.

## 1. Cinq caractéristiques

| Caractéristique | Ce qu'elle change |
|---|---|
| **Poussée** (kN) | l'accélération, donc la durée du voyage |
| **Vitesse d'éjection** (km/s) | la sobriété : deux fois plus vite, deux fois moins de carburant |
| **Durée** | combien de temps il pousse d'affilée avant de devoir s'arrêter |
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
| Fusion continue | 20 kN | 10 000 km/s | sans limite | 30 min | deutérium |
| Plasma dense | 34 kN | 8 000 km/s | sans limite | 20 min | deutérium |
| Poudre | 1 000 kN | 2,9 km/s | 3 min, une fois | 1 s | 14 t, dans la tuile |
| Chimique liquide | 2 500 kN | 3,7 km/s | 30 min | 6 s | méthane et oxygène |
| Nucléaire thermique | 250 kN | 8,5 km/s | 1 h | 20 min | hydrogène |
| Effet Hall | 6,4 kN | 28 km/s | sans limite | 2 min | gaz rares |
| Ionique | 1 kN | 200 km/s | sans limite | 5 min | gaz rares |
| Magnétoplasma | 3 kN | 300 km/s | sans limite | 5 min | gaz rares |
| Fragments de fission | 6 kN | 15 000 km/s | sans limite | 1 h | 2 t, dans la tuile |
| Voile solaire | 1 kN près de la Terre | | sans limite | 10 h | aucun ; faiblit loin du Soleil |
| Voile laser | 25 kN | | sans limite | 2 h | aucun ; un laser à Terre, Lune, Vénus ou Mars |
| Fusion pulsée | 130 kN | 5 000 km/s | sans limite | 45 min | deutérium |
| Antimatière | 900 kN | 20 000 km/s | sans limite | 1 h | deutérium |

**D'où viennent ces chiffres.** Les moteurs qui existent ont leur vraie vitesse d'éjection, donc leur vraie consommation : [Raptor à vide](https://en.wikipedia.org/wiki/SpaceX_Raptor) (380 s) pour le chimique, [NERVA](https://en.wikipedia.org/wiki/NERVA) (841 s, essayé au sol) pour le nucléaire thermique, les propulseurs AEPS (2 900 s) pour l'effet Hall, l'[essai DS4G](https://phys.org/news9786.html) (210 km/s, en laboratoire) pour l'ionique. Une tuile électrique vaut un groupe entier de propulseurs. La puissance des réacteurs du jeu reste une supposition : à masse égale, ils donnent bien plus que ce que l'on sait faire.

D'autres, plus théoriques, n'arrivent qu'avec des technologies tardives. Tous ne sont pas découverts dans chaque partie.

| Moteur | Poussée | Éjection | Contrainte |
|---|---|---|---|
| Eau salée nucléaire | 160 kN | 1 500 km/s | sillage très radioactif, dix jours au plus |
| Explosions extérieures | 200 kN | 2 000 km/s | un titre pour détenir des charges nucléaires |
| Voile à fragments de fission | 2 kN | 9 000 km/s | poussée très faible |
| Laser à photons recyclés | 40 kN | | un émetteur aux deux bouts, ou freiner à la fusion |
| Voile magnétique poussée par faisceau | 30 kN | | un émetteur au départ ; se freine elle-même |
| Chapelet de projectiles | 40 kN | | un départ de la Lune ou de Mars ; se freine lui-même |
| Piste d'ergols | 20 kN | | ramasse son carburant, seulement entre la Terre et Mars |
| Fusée photonique | 20 kN | celle de la lumière | sillage de rayons gamma |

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
| `rapide` | à puissance égale, jeter plus d'ergols moins vite | Terre-Mars en 12 jours au lieu de 21 pour un aviso, réservoirs presque vides |
| `derive` | couper les moteurs la moitié du temps | 15 % plus long, 42 % de carburant en moins |
| `longue_derive` | un élan, un long silence, un freinage | 2,3 fois plus long, 77 % de carburant en moins |
| `reserves` | brûler 90 % du plein, dériver le reste | s'adapte aux réservoirs et à la durée du moteur |
| `voile_frein` | freiner sur le vent solaire | comme `derive`, avec moitié moins de carburant ; demande une voile magnétique |
| `relais` | un émetteur lance, les moteurs à fusion arrêtent | un seul émetteur suffit, au départ |
| `survol` | ne jamais freiner | sondes et drones seulement |

**Le plein débit.** La puissance d'un jet vaut poussée × éjection / 2. À puissance égale, un moteur électrique ou à fusion peut donc pousser k fois plus fort en éjectant k fois moins vite, et brûle alors k² fois plus par seconde. Le pilote cherche le débit le plus fort que paient les réservoirs. Champ `debit` de la fiche : le plus grand k permis.

**Aux deux bouts**, il faut quitter l'orbite du port, puis se mettre en orbite à l'arrivée. Avec la fusion, cela prend une dizaine d'heures. Un moteur très faible sort en spirale pendant des semaines : l'ionique seul demande plus d'un mois pour quitter la Terre.

**La date du départ compte.** Les astres tournent vraiment. La Terre et Mars sont à 0,5 ua au plus près, à 2,5 ua au plus loin. `vol` donne la distance du jour et le prochain bon moment, quand attendre raccourcit nettement la route.

**Aucune mission ne fixe la durée d'un trajet entre deux ports.** Elle sort du calcul de vol (`chantier/transferts.py`), le même pour tous les moteurs :

- l'élan se garde. Une poussée de force x pendant un temps t donne une vitesse x × t, et seule une poussée inverse la retire ;
- on part avec la vitesse du port que l'on quitte, et il faut prendre celle du port où l'on va ;
- les ports tournent. On vise la place où sera le port à l'arrivée, et la distance en dépend ;
- le Soleil courbe la route de tout le monde ;
- le moteur ne donne jamais plus que sa poussée, divisée par la masse du moment.

La plupart des voyages ont donc trois temps : une poussée au départ, une route sur l'erre, une poussée pour arriver. La date change alors tout. Pour La Parole, de la Lune à Mars : 194 jours et 668 t de gaz en partant au jour 18, 165 jours et 190 t au jour 600. Le port facture le gaz réellement brûlé, donc attendre une bonne date se paie en temps mais économise des crédits.

Dans la partie minute par minute, le pilote vole ce même trajet et le corrige. S'il n'a plus assez d'ergols pour la route prévue, il arrive plus tard, pour garder de quoi freiner. La carte et l'onglet Mission montrent ce vol réel : la place du vaisseau, la distance du port, la vitesse par rapport à lui, l'heure d'arrivée et le gaz restant (`detours.position`).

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

- Les moteurs connus suivent leurs vrais ordres de grandeur, sauf les électriques, plus généreux. Les théoriques sont des conventions de jeu.
- Les pleins sont toujours complets. On ne part pas encore avec des réservoirs à moitié vides pour alléger le vaisseau.
- La distance d'un trajet est celle des deux ports à mi-parcours, car le vaisseau garde la vitesse du monde qu'il quitte et prend celle du monde qu'il rejoint. Cela ne sert plus qu'aux voiles, aux lanceurs restés au port et aux voyages en plusieurs parties. Les autres suivent la partie 4.
- Un voyage à étape et une escorte ont encore une distance fixée par la mission, et leur durée en sort. Le vaisseau ne s'arrête pas vraiment à l'étape.
- Quitter l'orbite d'un port et s'y remettre est un temps ajouté au plan, pas un vol calculé autour de la planète.
- Une escale en route tombe à un moment du voyage, pas à un endroit.
- Les gyroscopes ne saturent jamais et leur courant n'est pas compté.
- En texte, on ne change de vol qu'aux arrêts du récit. Le jeu en tuiles pourra le faire à tout moment.
- Les quarante modèles sortent du chantier avec des moteurs à fusion ou à plasma. Les autres se montent.
- Les indemnités suivent encore une distance moyenne, quelle que soit la date.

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
