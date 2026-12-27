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

## Le vol des missiles

Code : `Salve`, dans `vaisseau/espace.py`. Ce qui le guide, ce qui le trompe et ce que vaut son élan : [combat-spatial.md](combat-spatial.md).

- **Lois.** Un missile part avec l'élan du vaisseau et le garde. La même poussée porte une masse qui fond : plus il a brûlé, plus il accélère. Il ne pousse que là où pointe son nez, et met 24 secondes à se retourner sur ses jets de gaz froid. Passé au large, il revient s'il lui reste de quoi annuler son élan.
- **Étages.** Le missile de série pèse 1,8 t et part sur deux étages à poudre. Le premier brûle, se décroche, et l'autre termine : 6 km/s en tout, à ajouter à l'élan du vaisseau. Pour comparer, un SM-3 IIA de 2026 pèse 1,5 t et atteint 4,5 km/s.
- **Portée utile.** Il n'y en a pas de fixe : tout dépend de ce que la cible peut faire pendant le vol. Un gros vaisseau lent se tire à 45 000 km. Un petit engin qui pousse à 1 g s'écarte de 6 km/s en dix minutes : il faut attendre qu'il soit plus près. L'officier de tir et l'adversaire font le même calcul (`besoin` et `bon_moment`), et n'ordonnent un sprint que si la cible n'a plus le temps de s'écarter.
- **Dosage.** En croisière, le missile brûle la moitié de sa réserve au plus, et moins si la cible est vive : il garde de quoi la suivre.
- **Quatre départs.** Sprint et croisière sont largués, puis se tournent et s'allument. Le tir direct part tout de suite, chauffe davantage le bord, et demande que la cible soit à moins de 20 degrés de la proue, ou un **lanceur orientable** : posé au chantier, il pointe ses deux tubes où l'on veut, sans tourner le vaisseau. Il demande les tourelles à poursuite rapide. À froid, rien ne s'allume avant l'ordre.
- **Se poster.** Une salve éteinte peut s'écarter une fois, d'un souffle de gaz. Allumée loin du vaisseau, elle prend la défense adverse de côté ou à revers, jusqu'à la moitié en moins. L'autre peut la remarquer en deçà de 5 000 km, bien moins si elle est furtive.
- **Minuterie.** Un missile que plus personne ne guide se détruit 60 secondes après l'impact prévu ; le délai se règle de 10 à 900. Éteint, il attend dix minutes.

## Dessiner ses missiles

À quai, sous la soute à missiles, une table à dessin assemble un missile pièce par pièce : un corps, un moteur, une charge, au moins un nez, puis ce qui tient encore dans le corps. Les technologies disent quelles pièces existent et ce qu'elles valent. Sans « Missiles à tronçons », on n'a que les missiles de série.

- Chaque pièce pèse. La table donne tout de suite l'accélération, la réserve de vitesse, les dégâts et le prix, ou dit ce qui manque.
- Les **jets de gaz froid** doublent l'écart que prend un missile éteint, et il se retourne plus vite. Avec la **peau furtive** ou la **peinture absorbante**, plus légère et moins efficace, c'est le missile à déposer à froid.
- Un corps court pousse un **étage**, un corps long deux, un corps lourd trois. Un étage ne prend pas de place dedans : il s'accroche derrière, brûle, puis se décroche avec son enveloppe vide. À poudre, il pousse très fort un quart de minute ; à liquides, il pousse moins et va plus loin.
- Les moteurs chimiques, à poudre ou à liquides, sont la règle. L'étage à fusion a cinq fois plus de réserve, mais pousse à un centième de g : il ne sert qu'aux tirs très lointains.
- Un dessin gardé se charge en soute contre un supplément sur le missile de série. Débarqué, il est repris à moitié prix. L'armurier n'en charge jamais de lui-même.
- Un **cœur de veille** garde le missile en état pendant un an, au lieu de quatre jours : c'est la pièce des [tirs lointains](tirs-lointains.md).
- Ceux qui sont tirés sont perdus. Tant qu'il en reste à bord, leur dessin ne s'efface pas.
- Il s'accroche aussi à un drone, à l'atelier des drones.

Le code est dans `vaisseau/missiles.py`, les pièces dans `objets/donnees/08_armes.txt`.

## Les drones, pièce par pièce

Un drone se construit à l'atelier des drones sur le même principe : un châssis, puis moteurs, réservoirs, armes, détecteurs, liaison et cerveau, posés case par case. Une pièce touchée au combat cesse de servir. Si c'est le cerveau, son IA ne l'assiste plus.

## Quand la liaison est coupée

Code : `chantier/liaisons.py`, commande `liaison`.

Tant que la liaison tient, le capitaine commande et l'IA assiste. Elle se coupe si les transmissions tombent, si plus personne ne peut commander les drones, ou si l'intrusion adverse l'emporte. Chaque drone suit alors sa conduite : protéger, rentrer, poursuivre ou achever, avec ou sans retenue. Avec retenue, il vise les capteurs et les armes, pas les gens ni le réacteur.

L'ONU protège le vaisseau tant qu'il y reste des signes de vie, et se retient. Les autres camps suivent leurs doctrines « armes autonomes » et « droits de la personne » (`societe/doctrines.py`). Le capitaine peut en décider autrement. Un drone dont le noyau d'IA est détruit ne tire plus sans liaison, et tire moins bien avec elle.
