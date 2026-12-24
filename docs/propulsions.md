# Propulsions et façons de voler

Avant chaque départ, `vol` montre toutes les façons de faire le voyage, avec leur durée et leurs ergols. `vol MOTEUR ALLURE` en choisit une, qui reste choisie. `vol auto` laisse faire le pilote : poussée continue si possible, sinon la plus rapide qui passe.

## 1. Les allures

| Allure | Ce que l'on fait | Effet, comparé à la poussée continue |
|---|---|---|
| `continue` | accélérer la moitié du trajet, freiner l'autre | le plus rapide pour un moteur donné |
| `derive` | couper les moteurs la moitié du temps | 15 % plus long, 42 % d'ergols en moins |
| `longue_derive` | un élan, un long silence, un freinage | 2,3 fois plus long, 77 % d'ergols en moins |
| `reserves` | brûler 90 % des ergols, dériver le reste | s'adapte aux réservoirs |
| `voile_frein` | freiner sur le vent solaire | comme `derive`, avec moitié moins d'ergols ; demande une voile magnétique |
| `relais` | un émetteur lance, les moteurs à fusion arrêtent | un seul émetteur suffit, au départ |
| `survol` | ne jamais freiner | sondes et drones seulement |

## 2. Les propulsions

Chaque moteur est une tuile, posée contre la coque quand sa technologie est à bord.

| Propulsion | Poussée d'une tuile | Ergols | Pour quoi faire |
|---|---|---|---|
| Fusion continue | 20 à 34 kN | référence | tous les voyages ordinaires |
| Chimique | 2 500 kN | 20 000 fois plus | un coup de rein, Terre-Lune |
| Nucléaire thermique | 800 kN | 2 500 fois plus | un coup de rein ; le port n'aime pas le sillage |
| Ionique | 1 kN | 20 fois moins | aller lentement avec presque rien |
| Fragments de fission | 6 kN | 10 fois moins | loin, sans hâte ; sillage radioactif |
| Voile solaire | 1 kN près de la Terre | aucun | plus faible en s'éloignant du Soleil |
| Voile laser | 25 kN | aucun | demande un laser : Terre, Lune, Vénus ou Mars |
| Fusion pulsée | 130 kN | 8 fois plus | aller vite, avec de grands réservoirs |
| Antimatière | 900 kN | 40 fois plus | aller très vite |

D'autres moteurs, plus théoriques, n'arrivent qu'avec des technologies tardives. Tous ne sont pas découverts dans chaque partie.

| Propulsion | Poussée d'une tuile | Ergols | Contrainte |
|---|---|---|---|
| Eau salée nucléaire | 160 kN | 6 fois plus | sillage très radioactif |
| Explosions extérieures | 200 kN | 4 fois plus | un titre pour détenir des charges nucléaires |
| Voile à fragments de fission | 2 kN | 20 fois moins | poussée très faible |
| Laser à photons recyclés | 40 kN | aucun | un émetteur aux deux bouts, ou freiner à la fusion |
| Voile magnétique poussée par faisceau | 30 kN | aucun | un émetteur au départ ; se freine elle-même |
| Chapelet de projectiles | 40 kN | aucun | un départ de la Lune ou de Mars ; se freine lui-même |
| Piste d'ergols | 20 kN | 5 fois moins | seulement entre la Terre et Mars |
| Fusée photonique | 20 kN | 50 fois moins | sillage de rayons gamma |

Trois autres ne se montent pas sur votre vaisseau : la **voile à micro-ondes**, pour des sondes sans personne à des centaines de g ; le **collecteur interstellaire**, qui ne prend qu'au-delà de 3 % de la vitesse de la lumière ; le **moteur à trou noir**, qui ne s'éteint jamais et qu'aucun port n'accueille.

« Ergols » compare la consommation par jour de pleine poussée. Les poussées de deux moteurs différents ne s'ajoutent pas : on en choisit un par voyage.

**Rien ne dépasse la lumière.** Pousser plus longtemps en rapproche sans l'atteindre. À très grande vitesse, le temps passe moins vite à bord : l'écran donne alors les deux durées, et seule celle du bord use les vivres.

## 3. Ce que les corps supportent

Le vaisseau va au rythme de la personne la plus fragile. Un corps ordinaire, allongé, supporte 6 g quelques minutes, 3,5 g une heure, 1,4 g dix jours.

- **Moins** : avoir grandi sur la Lune, sur Mars ou dans la Ceinture, avoir plus de 45 ans, être blessé. Un passager compte aussi.
- **Plus** : l'implant d'endurance (+40 %), la combinaison anti-g (+25 %), et les cuves d'immersion (+60 % s'il y a une place pour chacun).

Au-delà, le moteur est bridé, et l'écran le dit. Partir à plus d'un g fatigue tout le bord. Sans équipage, seule la structure limite : 30 g.

La fusion de 2155 pousse à un centième de g. Cette limite ne compte donc qu'avec les moteurs puissants.

## 4. Limites actuelles

- Les valeurs sont des conventions de jeu. Les ergols se comptent en jours de poussée d'un moteur à fusion, quelle que soit la masse du vaisseau.
- Un voyage se vole d'une seule façon du début à la fin. On ne change pas d'allure en route.
- Les quarante modèles sortent du chantier avec des moteurs à fusion ou à plasma. Les autres se montent.
- Les distances entre les ports sont des moyennes.

## 5. Pour développer

- `chantier/propulsions.py` : `PROPULSIONS` et `ALLURES`, une ligne chacune. `voler()` calcule un tronçon sans connaître la partie.
- `c.plan(mission)` rend le vol retenu, et `c.mission["plan"]` celui en cours. `phase(plan, f)` dit ce qui se passe à la fraction f d'un tronçon.
- `utile(c, heures, habite)` rend l'accélération tenable pour une manœuvre, en combat par exemple.
