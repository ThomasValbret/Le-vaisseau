# Les armes politiques à bord

Une arme nucléaire ne s'obtient ni avec une technologie seule, ni avec un marchand seul. Il faut un titre. Les règles sont les mêmes pour le vaisseau et pour les autres forces (`societe/arsenal.py`) ; ce que vit le vaisseau est dans `chantier/armurerie.py`.

## Obtenir un titre

`armurerie` montre les quatre familles (`nucleaire`, `antimatiere`, `relativiste`, `autonome`), les voies ouvertes et ce qui manque. `viser FAMILLE` fait apparaître les démarches possibles dans `missions`. Rien n'apparaît sans cela.

| Voie | Condition | Mission | Ensuite |
|---|---|---|---|
| Autorisation | 70 de confiance de l'autorité | une audience, puis un cautionnement | connue de tous ; retirée si la confiance tombe sous 0 |
| Partage | 55 de confiance d'un État qui en détient | la garde d'une moitié de clé | connue de tous ; reprise sous 15 |
| Parrain | 25 de confiance d'un détenteur peu scrupuleux | un rendez-vous sans nom | secrète, avec une dette rappelée au bout de 8 mois |
| Vol | aucune | un dépôt, avec sa vraie défense | secrète |

La confiance est celle du contact, plus un peu de l'influence auprès de la faction que l'organisme gouverne. Une mission réussie donne le titre et deux charges. Chaque scène garde une issue sans équipement ni crédits, mais voler demande des armes, un hacker ou beaucoup d'argent.

## Acheter

`armer OBJET N` demande le titre, la technologie et de la place : deux charges, plus deux par tourelle. Un marchand ne vend qu'à un titre connu, dans un port de niveau 3. Celui qui se cache doit fabriquer, avec un atelier et une technologie comprise.

## Ce qu'il en coûte

- **Le secret s'use.** Chaque mois, il a 1 % de chances de tomber, et un demi de plus par charge à bord. On perd alors l'estime de chacun, et les signataires d'un traité ferment leurs ports. La Ceinture reste ouverte.
- **La dette.** Le parrain attend dix mois après son rappel, puis il parle.
- **Montrer.** Dans une mission où l'on se bat, montrer la charge évite le combat, mais tout le monde sait.
- **Tirer.** Il faut une tourelle. L'habitat visé est frappé pour de bon dans le monde, et presque plus personne ne vous fait confiance.
- **Renoncer.** `desarmer FAMILLE` vide la soute, rouvre les ports et rend un peu d'estime.

Le titre nucléaire ouvre aussi la propulsion par explosions. La famille `autonome` donne un module pour les drones ; il n'a pas encore d'effet dans les combats joués.

## Munitions et postes de commande

Code : `chantier/munitions.py`.

- **Réserve.** Missiles, antimissiles et leurres se comptent dans `vie["munitions"]`. Un combat les use pour de bon ; on n'en rachète qu'à quai, avec `munitions`, `munitions plein` ou `munitions missiles 6`. Un vaisseau que son camp ravitaille paie moitié prix.
- **Place.** Ce sont les tuiles qui la donnent : tubes lance-missiles (12), antimissiles (8), lance-leurres (4), soute à munitions (12 missiles, 12 antimissiles, 4 leurres). Un lanceur détruit emporte les siens. Un vaisseau bâti sans soute à munitions garde les caisses et les deux tubes d'avant.
- **Qui commande.** Avec un poste de tir en marche, les armes valent 1000. Sans lui, la passerelle prend le relais à 650 sur 1000 : missiles, antimissiles, tourelles. Sans passerelle non plus, plus rien ne tire. Le poste des drones suit la même règle pour les drones.
