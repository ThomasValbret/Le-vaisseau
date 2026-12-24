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
| Chimique liquide | 2 500 kN | 4,4 km/s | 30 min | 6 s | méthane et oxygène |
| Nucléaire thermique | 800 kN | 8,8 km/s | 3 h | 20 min | hydrogène |
| Effet Hall | 3 kN | 60 km/s | sans limite | 2 min | gaz rares |
| Ionique | 1 kN | 200 km/s | sans limite | 5 min | gaz rares |
| Magnétoplasma | 8 kN | 300 km/s | sans limite | 5 min | gaz rares |
| Fragments de fission | 6 kN | 15 000 km/s | sans limite | 1 h | 2 t, dans la tuile |
| Voile solaire | 1 kN près de la Terre | | sans limite | 10 h | aucun ; faiblit loin du Soleil |
| Voile laser | 25 kN | | sans limite | 2 h | aucun ; un laser à Terre, Lune, Vénus ou Mars |
| Fusion pulsée | 130 kN | 5 000 km/s | sans limite | 45 min | deutérium |
| Antimatière | 900 kN | 20 000 km/s | sans limite | 1 h | deutérium |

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
- **Appoint** : poudre, chimique, nucléaire thermique ou explosions donnent un élan au départ. Cela compte peu entre deux planètes, où la fusion va cent fois plus vite. C'est en combat et près d'un port qu'une forte poussée sert.
- **Translation** : des tuyères à gaz froid (40 kN), liquides (110 kN) ou électriques (15 kN) font glisser le vaisseau de côté. En voyage, elles évitent jusqu'à 40 % de la force d'un choc.

## 4. Les allures

| Allure | Ce que l'on fait | Effet, comparé à la poussée continue |
|---|---|---|
| `continue` | accélérer la moitié du trajet, freiner l'autre | le plus rapide pour un moteur donné |
| `derive` | couper les moteurs la moitié du temps | 15 % plus long, 42 % de carburant en moins |
| `longue_derive` | un élan, un long silence, un freinage | 2,3 fois plus long, 77 % de carburant en moins |
| `reserves` | brûler 90 % du plein, dériver le reste | s'adapte aux réservoirs et à la durée du moteur |
| `voile_frein` | freiner sur le vent solaire | comme `derive`, avec moitié moins de carburant ; demande une voile magnétique |
| `relais` | un émetteur lance, les moteurs à fusion arrêtent | un seul émetteur suffit, au départ |
| `survol` | ne jamais freiner | sondes et drones seulement |

**Aux deux bouts**, il faut quitter l'orbite du port, puis se mettre en orbite à l'arrivée. Avec la fusion, cela prend une dizaine d'heures. Un moteur très faible sort en spirale pendant des semaines : l'ionique seul demande plus d'un mois pour quitter la Terre.

## 5. Ce que les corps supportent

Le vaisseau va au rythme de la personne la plus fragile. Un corps ordinaire, allongé, supporte 6 g quelques minutes, 3,5 g une heure, 1,4 g dix jours.

- **Moins** : avoir grandi sur la Lune, sur Mars ou dans la Ceinture, avoir plus de 45 ans, être blessé. Un passager compte aussi.
- **Plus** : l'implant d'endurance (+40 %), la combinaison anti-g (+25 %), et les cuves d'immersion (+60 % s'il y a une place pour chacun).

Au-delà, le moteur est bridé, et l'écran le dit. Partir à plus d'un g fatigue tout le bord. Sans équipage, seule la structure limite : 30 g.

La fusion de 2155 pousse à un centième de g. Cette limite ne compte donc qu'avec les moteurs puissants.

## 6. Limites actuelles

- Les moteurs connus suivent leurs vrais ordres de grandeur, sauf les électriques, plus généreux. Les théoriques sont des conventions de jeu.
- Les pleins sont toujours complets. On ne part pas encore avec des réservoirs à moitié vides pour alléger le vaisseau.
- Un voyage se vole d'une seule façon du début à la fin.
- Les quarante modèles sortent du chantier avec des moteurs à fusion ou à plasma. Les autres se montent.
- Les distances entre les ports sont des moyennes.

## 7. Pour développer

- `chantier/contenu.py` : les caractéristiques de chaque tuile. Un effet de technologie s'écrit `tuile.champ`, en pourcentage : `poussee`, `ejection`, `duree`, `allumage`, `lateral`, ou `tonnes` pour un réservoir.
- `chantier/propulsions.py` : `PROPULSIONS`, `ALLURES` et `REGLAGES`, une ligne chacune. `voler()` calcule un tronçon sans connaître la partie. `caracteristiques(c, moteur)` rend les valeurs du bord.
- `c.plan(mission)` rend le vol retenu, et `c.mission["plan"]` celui en cours. `phase(plan, f)` dit ce qui se passe à la fraction f d'un tronçon.
- `phases(plan)` découpe le voyage, orbites comprises : `[{nom, jours, acceleration}]`.
- `utile(c, heures, habite, delai)` rend l'accélération tenable pour une manœuvre, `translation(c)` celle de côté.
