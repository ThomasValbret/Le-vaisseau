# La carte du système

`carte` dit, en mots, où sont les ports et les vaisseaux connus. Pour un affichage, `chantier/carte.py` donne tout en un appel : `carte(c, dans=0)`, « dans » en jours à partir de minuit, fractions comprises. L'appel ne change rien à la partie.

Distances en unités astronomiques (ua), Soleil en (0, 0, 0). `x` et `y` sont dans le plan de l'orbite terrestre, l'écliptique ; `z` compte vers le nord. Chaque point d'une `trace` a ses trois nombres. Dates en jours de la partie.

| Clé | Contenu |
|---|---|
| `date`, `jour` | la date en clair, et le jour de la partie |
| `astres` | `id`, `nom`, `genre`, `region`, `rayon` (km), `x`, `y`, `z`, `parent` pour une lune, `orbite` {`a`, `e`, `angle`, `i`, `noeud`, `periode` en années}, `sonde`, `gisements` annoncés |
| `habitats` | `id`, `nom`, `corps`, `nature`, `population` (milliers), `proprio`, `nom_proprio`, `x`, `y`, `z` |
| `ports` | `nom`, `corps`, `x`, `y`, `z`, `ferme` |
| `navires` | `id`, `nom`, `genre`, `nom_genre`, `proprio`, `nom_proprio`, `charge`, `de`, `vers`, `x`, `y`, `z`, `vitesse` (km/s), `distance`, `delai` (minutes de lumière), `trace`, `depart`, `arrivee`, `vu`, `fiabilite`, `douteux` |
| `bord` | `x`, `y`, `z`, `vitesse`, `port` ou bien `de`, `vers`, `etape`, `trace`, `depart`, `arrivee`, et `portee` des capteurs. Quand le pilote mène le vaisseau, tout vient du vol réel, avec `vol` {`distance` (km), `vitesse` (km/s par rapport au port), `phase`, `vers`, `ergols` (tonnes)} |
| `etapes` | `nom`, `x`, `y`, `z` des étapes ordonnées qui restent, là où l'on y passera : voir [Tracer sa route](navigation.md) |

## Les orbites

`societe/orbites.py` calcule tout à partir d'une date. Les tailles, les formes, les inclinaisons et les durées des orbites sont les vraies : Mercure, Pluton ou la comète de Halley suivent de vraies ellipses, chaque lune tourne autour de sa planète. Les planètes, les grands astéroïdes, les comètes et la Lune sont à leur vraie place, le jour où l'on joue, d'après les [éléments d'orbite publiés par la NASA](https://ssd.jpl.nasa.gov/planets/approx_pos.html) (`societe/ephemerides.py`) ; `tests/test_carte.py` retrouve ainsi le passage de Vénus devant le Soleil en 2012 et l'éclipse de 2017. Restent tirés au sort la place des autres lunes sur leur orbite et les petits astres inventés. Le monde compte des mois de 30 jours, mais les astres suivent leurs vrais jours.

La partie commence en octobre 2156 : Mars s'atteint alors après la première mission. La date s'écrit à un seul endroit, `DEPART` dans `technologies/calendrier.py` ; l'histoire du monde, les places des planètes et les textes en découlent. Une partie enregistrée avant ce changement garde janvier 2155 (`chantier/anciennes_places.py`).

Écrire une orbite : le point à la distance `r` et à l'angle `v` du point le plus proche est à Rz(`noeud`) · Rx(`i`) · Rz(`angle` - `noeud`) · (r cos v, r sin v, 0), angles en radians, autour du Soleil, ou de la planète pour une lune. Mars s'écarte peu du plan (1,85°), Cérès davantage (10,6°), Pallas beaucoup (34,8°), et les lunes d'Uranus tournent presque debout (97,7°). Les distances, les délais radio, la portée des capteurs et les routes comptent les trois axes. Entre les ports, cela change peu : au plus 1 % sur la distance.

- `position(s, x, mois)` : un port, un astre ou un habitat, à une date en mois ; `mois_du_jour(s, jour)` convertit un jour de partie.
- `distance(s, a, b, mois)` : de la Terre à Mars, elle va de 0,37 à 2,68 ua selon l'année.
- `rendez_vous(s, a, b, mois, duree)` : la route vers l'endroit où la cible sera à l'arrivée. `duree` transforme des ua en jours. La route contourne le Soleil.
- `suivre(route, mois)` : où l'on en est. On accélère, on dérive peut-être, on freine ; on part et l'on arrive à la vitesse des astres.

## Ce que le vaisseau sait

- **Transpondeur.** Cargos, paquebots et convois de réfugiés déclarent leur nom, leur charge et leur port. La fiabilité dépend de la franchise du propriétaire et de l'époque.
- **Contrebande.** Elle déclare un faux port, sans que rien ne le signale. Vue de près, elle est marquée `douteux`.
- **Patrouilles et vaisseaux de course.** Ils n'ont pas de transpondeur. De près, on n'en voit qu'un écho sans nom, jusqu'à ce que nos officiers le reconnaissent. On les connaît d'emblée si leur propriétaire vous fait confiance (25).
- **Capteurs.** Ils portent à 0,02 ua, plus 0,06 par capteur, plus 0,05 à quai.
- **Habitats secrets.** Ils n'y sont pas. Les gisements sont ceux que l'on annonce, pas les vrais.

## Les navires du monde

`societe/navires.py` met en route les cargaisons, les voyageurs et les patrouilles du mois. Une cargaison compte dans les stocks dès son départ : le trajet la montre, il ne la retarde pas encore. Un vaisseau qui vient sur nous s'y voit, relié à nous par un trait, dès que nos capteurs le tiennent : voir [Avant un combat](approches.md). Nous pouvons ouvrir le feu sur ceux qui passent assez près (voir [Autour de nous](alentours.md)), pas encore en poursuivre un. Les livraisons aux lieux habités, les lignes courtes et les escortes : [Le trafic](trafic.md).

Le vaisseau de chaque voyage, son histoire et ce que montre `navire NOM` : [Les vaisseaux du monde](vaisseaux_du_monde.md).
