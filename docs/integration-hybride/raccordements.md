# Raccordements actifs

Inventaire du code réellement appelé par la carrière hybride, au point de reprise `7fdac0c`. La présence d'un fichier historique ne prouve pas le raccord.

## Carrière et bord

| Système | Commandes envoyées | États lus | Événements reçus | Unités et horloges | Conséquences | Sauvegarde |
|---|---|---|---|---|---|---|
| `Carriere` | `executer`, `partir`, `arriver`, quarts | monde, mission, stocks, grades | journal, alertes | `jour`, minutes des quarts | crédits, mission, succession | `Carriere.exporter` |
| `bord3d` | `ouvrir`, `avancer`, `synchroniser` | plan, vol, ergols, prises | alertes 3D, arrivée | secondes propres, `PAS_CALME` | position solaire, oxygène | `bord3d` dans la carrière |
| `Simulation3D` | `avancer`, `tenir`, portes, pose | machines, air, réseau, chaleur | journal de bord | `vol.propre` | usure, fuites, délestage | export version 1 |
| `Vol3D` | forces, couples, ergols | masse, inertie, attitude | pas refusé | SI, temps propre | position locale et solaire | dans `bord3d` |
| `parois` | migration matérielle | tuiles, surfaces, prises | aucune à la lecture | kg, t | masse sèche et chargée | `vie["migration_materielle"]` |
| `capacites3d` | aucune | fiches, régimes | aucune | kN, kW | poussée, maintien, détection | fiches dans les objets |
| `quarts` | ordres d'officier | cases, outils, santé | tâches finies | minutes, `PAS` de marche = 25 cases | réparation, soin, marche | `vie["quarts"]` |
| `sante` | expositions, soins | anatomie, oxygène | incapacité, décès | minutes | tâches, déplacement | `vie["sante"]` |
| `objets_bord` | prélèvement, rangement | piles | feu, conservation | unités de pile | stocks de carrière | piles |
| `Combat3D` | ordres tactiques | mêmes machines et stocks | impacts, clôture | pas de combat | dégâts, drones, suites | carrière après clôture |
| `repas` / `besoins` | créneaux, portions | rations | faim | jour, trois repas | fatigue alimentaire | `vie["repas"]` |

## Autorités

- Ergols restants : `vie["reserves"]["ergols"]`. Le vol les consomme. La synchronisation ne les remplit pas.
- Masse : `parois`, lecture sans écriture.
- Santé : `chantier/sante.py` seulement.
- Faim : `besoins` et `repas`. Le volume 3D ne mange pas à part.
- Position en voyage : `Vol3D`, recopiée dans `vie["solaire"]`.

## Ce qui n'est pas encore un raccord matériel

- Grille de placement : encore 2 m (`spatial3d.PAS`).
- Conduites, câbles, vannes : absents. `guide_fils` est une poignée de maintien, pas un câble électrique.
- Le réseau électrique actuel est un bilan de bus, pas un graphe de câbles.
- Les réservoirs de carrière forment encore une réserve d'ergols agrégée.

## Sauvegardes de recette

- Carrière neuve : `Carriere()` puis `bord3d.ouvrir`.
- Sauvegarde : `Carriere.exporter` / `importer`. Une sauvegarde n'ouvre pas le volume d'une carrière encore en jours. Un `bord3d` illisible est refusé.
- Masses de départ : 1 981,525 t à sec, 2 041,525 t chargée.
