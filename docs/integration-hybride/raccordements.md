# Raccordements actifs

Inventaire du code réellement appelé par la carrière hybride. Point de reprise `7fdac0c`. Branche de construction `cursor/construction-materielle-ec88`. La présence d'un fichier historique ne prouve pas le raccord.

## Carrière et bord

| Système | Commandes envoyées | États lus | Événements reçus | Unités et horloges | Conséquences | Sauvegarde |
|---|---|---|---|---|---|---|
| `Carriere` | `executer`, `partir`, `arriver`, quarts | monde, mission, stocks, grades | journal, alertes | `jour`, minutes des quarts | crédits, mission, succession | `Carriere.exporter` |
| `bord3d` | `ouvrir`, `avancer`, `synchroniser`, pose d'infrastructure | plan, vol, ergols, prises, réseaux | alertes 3D, arrivée | secondes propres, `PAS_CALME`, ou `PAS_LARGE` quand rien ne presse | position solaire, oxygène, masse | `bord3d` dans la carrière |
| `Simulation3D` | `avancer`, `tenir`, portes, pose | machines, air, réseau, chaleur | journal de bord | `vol.propre` | usure, fuites, délestage | export version 1 |
| `Vol3D` | forces, couples, ergols | masse, inertie, attitude | pas refusé | SI, temps propre | position locale et solaire | dans `bord3d` |
| `espace` | migration de grille à l'ouverture | `pas`, `region_m` | aucune à la lecture | m, adresses | positions métriques inchangées | `migration_grille` |
| `parois` | migration matérielle | tuiles, surfaces, prises | aucune à la lecture | kg, t | masse sèche et chargée | `vie["migration_materielle"]` |
| `capacites3d` | aucune | fiches, régimes | aucune | kN, kW | poussée, maintien, détection | fiches dans les objets |
| `reseaux` | pose, vanne, liaison | ports, segments | coupure, fuite | kg, kW, m | alimentation, débit | `plan.reseaux`, `vie["reseaux"]` |
| `quarts` | ordres d'officier | cases, outils, santé | tâches finies | minutes, `PAS` de marche = 25 cases | réparation, soin, marche | `vie["quarts"]` |
| `sante` | expositions, soins | anatomie, oxygène | incapacité, décès | minutes | tâches, déplacement | `vie["sante"]` |
| `objets_bord` | prélèvement, rangement | piles | feu, conservation | unités de pile | stocks de carrière | piles |
| `Combat3D` | ordres tactiques | mêmes machines et stocks | impacts, clôture | pas de combat | dégâts, drones, suites | carrière après clôture |
| `repas` / `besoins` | créneaux, portions | rations | faim | jour, trois repas | fatigue alimentaire | `vie["repas"]` |

## Autorités

- Ergols restants : `vie["reserves"]["ergols"]`. Le vol les consomme. La synchronisation ne les remplit pas.
- Masse : `parois`, lecture sans écriture. Les segments posés s'ajoutent à cette masse.
- Santé : `chantier/sante.py` seulement.
- Faim : `besoins` et `repas`. Le volume 3D ne mange pas à part.
- Position en voyage : `Vol3D`, recopiée dans `vie["solaire"]`.
- Placement : `plan.pas` = 0,5 m après ouverture. Régions : `plan.region_m` = 2 m. `spatial3d.PAS` reste 2,0.

## Réseaux

- Sans segment, le bus électrique et la réserve d'ergols restent le modèle simple.
- Dès qu'un segment existe, un consommateur dont le port est enregistré n'est alimenté que s'il est relié.
- Deux objets proches ne sont pas raccordés d'office.
- Une ancienne sauvegarde sans conduite reste sans conduite.

## Sauvegardes de recette

- Carrière neuve : `Carriere()` puis `bord3d.ouvrir`.
- Sauvegarde : `Carriere.exporter` / `importer`. Une sauvegarde n'ouvre pas le volume d'une carrière encore en jours. Un `bord3d` illisible est refusé.
- Une paroi créée par la conversion, sans tuile du chantier, est une peau et non un blindage : coque 25 mm, cloison 10 mm, pont 7,5 mm. Une tuile posée garde toute sa masse. Les plaques de blindage restent à faire.
- Masses de départ : 921,775 t à sec, 981,775 t chargée.
