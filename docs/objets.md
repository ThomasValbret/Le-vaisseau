# Objets et drones

Chaque technologie propre au-delà du palier 0 débouche sur au moins deux objets : elle en ouvre certains, elle en améliore d'autres. Le code est dans [`objets/`](../objets), sans dépendance.

```
python3 -m objets                       # combien d'objets de chaque type
python3 -m objets techno fusion_pulsee  # ce sur quoi débouche une technologie
python3 -m objets fiche laser_leger     # un objet
python3 -m objets modeles               # les drones courants
python3 -m objets drone chassis_leger tuyere_chimique reservoir_drone pile_drone cerveau_simple canon_court
```

| Type | Nombre |
|---|---|
| Salles du vaisseau | 78 |
| Matériel de salle | 80 |
| Métiers | 48 |
| Outils personnels | 31 |
| Salles de station | 59 |
| Matériel de station | 37 |
| Armes | 20 |
| Défenses | 19 |
| Composants de drone | 55 |
| Objets déjà dans le jeu, reliés à leurs technologies | 88 |

Une technologie qui améliore un objet en donne une meilleure version : 8 % d'avantages en plus, cinq fois au maximum. Les poids, les besoins et les défauts ne changent pas. Les objets déjà présents dans `chantier/` et `societe/` sont cités par leur identifiant, sans être redéfinis.

## Armes et défenses

Six genres d'armes : cinétique, faisceau, missile, essaim, brouilleur, intrusion. Huit genres de défenses : canon, laser, antimissile, leurre, bouclier, blindage, durcissement, garde IA. Chaque défense a une efficacité de 0 à 1000 contre chaque genre d'arme. Aucune ne pare tout. Plusieurs défenses se complètent : chacune agit sur ce que les autres laissent passer.

## Un drone

Un châssis, puis ce que l'on y attache : moteur, réservoir, énergie, radiateur, roues d'inertie, capteurs, IA, liaison, armes, défenses. Les masses, les poussées, les puissances et les couples s'additionnent. Le reste s'en déduit :

- **accélération** : poussée divisée par la masse, limitée à 9 g s'il y a un pilote ;
- **réserve de vitesse** : équation de Tsiolkovski ;
- **demi-tour** : l'inertie, qui croît avec la masse et la longueur, contre le couple ;
- **chaleur** : ce qui n'est pas évacué s'accumule, et le drone doit cesser le feu après quelques pas ;
- **signature** : la chaleur, la taille et les émissions.

Un drone est refusé, avec la raison, s'il manque d'attaches, de charge utile, d'énergie, de moteur, d'ergols, ou de quelqu'un pour le conduire.

Les adversaires sont faits des mêmes composants. La guerre électronique marche donc dans les deux sens : on y résiste en se protégeant, ou avec une IA capable de finir seule.

## Pour les autres parties du jeu

| Appel | Rend |
|---|---|
| `objets.catalogue.de_techno(id)` | objets ouverts, objets améliorés |
| `objets.catalogue.accessibles(bord)` | `{objet: "fabriquer" ou "acheter"}` |
| `objets.catalogue.fabricables(monde, lieu)` | ce qu'un lieu sait faire aujourd'hui |
| `objets.catalogue.arme(id, sues)`, `defense(id, sues)` | valeurs de combat |
| `objets.catalogue.parade(genre, defenses)` | part arrêtée, sur 1000 |
| `objets.drones.assembler(composants, sues)`, `modele(id, sues)` | un drone ; `.profil()` pour le combat |
| `objets.drones.groupe(drones)` | profil d'une escadrille |
| `objets.drones.gene(profil_a, profil_b)` | ce que A retire à B par brouillage |

`sues` est l'ensemble des technologies connues, donné par `objets.catalogue.sues(bord)`.

Les salles, le matériel, les métiers et les outils ne sont pas encore posés dans `chantier/` ni dans `societe/`. Les noms des salles du vaisseau peuvent changer avec le travail de Codex sur les locaux.

## Ajouter un objet

Une ligne dans `objets/donnees/` :

```
type | identifiant | nom | technologies | usage [valeurs]
```

Types : S salle, M matériel, P métier, O outil, H salle de station, E matériel de station, A arme, D défense, C composant de drone, X objet existant. Dans les technologies, `a, b/c, +d` veut dire a, et b ou c, et d l'améliore. Toutes les valeurs sont des conventions de jeu, à régler en jouant.
