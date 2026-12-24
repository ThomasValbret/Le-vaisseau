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
| Salles du vaisseau | 81 |
| Matériel de salle | 84 |
| Métiers | 51 |
| Outils personnels | 33 |
| Salles de station | 61 |
| Matériel de station | 38 |
| Armes | 24 |
| Défenses, leurres compris | 23 |
| Composants de drone | 55 |
| Détecteurs | 13 |
| Furtivité | 10 |
| Objets déjà dans le jeu, reliés à leurs technologies | 88 |

Une technologie qui améliore un objet en donne une meilleure version : 8 % d'avantages en plus, cinq fois au maximum. Les poids, les besoins et les défauts ne changent pas. Les objets déjà présents dans `chantier/` et `societe/` sont cités par leur identifiant, sans être redéfinis.

## Armes et défenses

Six genres d'armes : cinétique, faisceau, missile, essaim, brouilleur, intrusion. Huit genres de défenses : canon, laser, antimissile, leurre, bouclier, blindage, durcissement, garde IA. Chaque défense a une efficacité de 0 à 1000 contre chaque genre d'arme. Aucune ne pare tout. Plusieurs défenses se complètent : chacune agit sur ce que les autres laissent passer.

## Voir et se cacher

On se trahit par six canaux : la chaleur, la lumière renvoyée, l'écho radar, les émissions, le sillage du moteur et les neutrinos du réacteur. Un détecteur n'en lit qu'un.

- **Passifs** : infrarouge, télescope, goniomètre, radar passif, récepteurs dispersés, pisteur de sillage, neutrinos. Ils ne se montrent pas.
- **Actifs** : radar, maser, laser, polarimètre, radar à photons corrélés. Ils éclairent, et on les entend de plus loin qu'ils ne voient.

La portée d'un détecteur passif suit la racine carrée de la signature, celle d'un actif sa racine quatrième. Un vaisseau moteur allumé se voit à 60 000 km. Froid, peint et de profil, il reste incertain vers 20 000 km. Il ne disparaît jamais.

| Contre-mesure | Ce qu'elle cache | Son prix |
|---|---|---|
| Radiateurs rentrés | la chaleur, de partout | elle s'accumule |
| Radiateurs orientés | la chaleur, d'un seul côté | on brille davantage de l'autre |
| Peinture absorbante, revêtements | radar, un peu la lumière | la coque chauffe un peu plus |
| Antennes muettes | les émissions | on parle moins |
| Tuyère diluée | le sillage | de la masse et de l'énergie |
| Module de furtivité | presque tout, à moitié | lourd, tardif, gourmand |

Les munitions chercheuses suivent la chaleur, l'écho radar, les émissions, ou les trois premiers sens à la fois. La furtivité baisse leur guidage. Contre un missile antiradar, il suffit de se taire.

**Leurres.** Une IA compare et finit par trouver le vrai vaisseau, d'autant plus vite qu'elle lit plusieurs canaux. Au bout de deux minutes face à une bonne IA, un leurre simple ne vaut presque plus rien, un leurre calibré par ordinateur tient à moitié. Un leurre conduit par algorithme échange son rôle avec le vaisseau et tient dix minutes, si le bord a la puissance de calcul.

**Par étapes.** Le jeu montre ces règles une à une, selon ce que le bord connaît : voir et être vu, se faire discret, choisir ses yeux, tromper, tromper une machine. Un adversaire n'a jamais plus d'une étape d'avance.

Dans `objets/detection.py` : `signature(etat)`, `distance_detection`, `chance_detection`, `chance_impact`, `credibilite`, `etape(sues)`, `etape_adverse`. Distances en km, temps en secondes, chances sur 1000. Les mêmes fonctions servent aux deux camps. Les portées sont réglées pour le combat du jeu, pas pour le réalisme.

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

Types : S salle, M matériel, P métier, O outil, H salle de station, E matériel de station, A arme, D défense, C composant de drone, T détecteur, F furtivité, X objet existant. Dans les technologies, `a, b/c, +d` veut dire a, et b ou c, et d l'améliore. Toutes les valeurs sont des conventions de jeu, à régler en jouant.
