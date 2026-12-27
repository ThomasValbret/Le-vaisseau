# Tirer de très loin

Un missile peut mettre des jours ou des semaines à atteindre un vaisseau qui ne sait pas qu'on lui a tiré dessus. Code : `chantier/tirs.py`. Commande : `tirs`, ou un clic sur un vaisseau de la [carte](carte.md) pendant un voyage.

## Ce qui est calculé

- **L'élan du tireur.** Le missile part avec la vitesse du vaisseau, qui vaut souvent plus que ce que son moteur ajoute.
- **La route.** Le Soleil la courbe, comme toutes les autres (`chantier/transferts.py`).
- **La cible.** On vise l'endroit où elle sera, d'après la route qu'elle suit vraiment. Un tir qui arriverait après elle au port est refusé.
- **La réserve.** Celle du missile, étage par étage : voir [l'armurerie](armurerie.md#le-vol-des-missiles). Aucun chiffre n'est propre aux tirs lointains.

| Façon | Ce que cela veut dire |
|---|---|
| `vite` | le vol le plus court que sa réserve permet ; il ne reste presque rien pour l'arrivée |
| `sobre` | le départ le moins cher ; il garde de quoi corriger |
| `froid` | rien ne s'allume : les jets de gaz et l'élan du vaisseau suffisent, à certaines dates seulement. Personne ne le voit partir |

## Ce qui décide du coup

- **L'erreur grandit avec le temps.** Trois mètres par seconde de trop, et l'on passe à 5 000 km au bout de vingt jours. À l'arrivée, le missile ne rattrape que quelques centaines de kilomètres, et d'autant moins qu'il arrive vite.
- **Corriger remet l'erreur à presque rien**, pour très peu de carburant. C'est la dernière correction, la veille de l'impact, qui compte. Par radio, elle a 15 chances sur 100 d'être entendue ; par un faisceau étroit, une.
- **Être vu.** L'éclair d'un moteur se voit de loin et dit qui a tiré. Éteint, le missile ne se remarque guère qu'à la fin, moins encore avec une peau furtive. La cible prévenue s'écarte, et sa défense attend.
- **Attendre.** Les piles d'un missile ordinaire tiennent quatre jours. Un **cœur de veille** le garde un an.

Sur 40 tirs de trois missiles « Patient » à froid contre des cargos : 2 touchent sans correction, 26 avec une correction par radio, 28 avec un faisceau.

## Les pièces et les technologies

| Pour | Pièce | Technologies et gens |
|---|---|---|
| calculer | **table de tir lointain**, au poste de tir | navigateur, poste de tir, mécanique orbitale, trajectoires recalculées, IA de navigation |
| suivre la cible | capteurs | fusion de données, antennes à réseau, compteurs de photons |
| corriger sans bruit | **faisceau de salve**, aux transmissions | liaison laser |
| attendre | **cœur de veille**, dans le missile | piles à isotopes, ou démarrage à froid |
| se cacher | peau furtive, peinture absorbante, jets de gaz froid | celles de ces pièces |

Avec un faisceau, l'officier recale la salve chaque jour pendant les derniers jours. Avec la radio, il prévient et vous laisse décider.

## Ce qu'il en coûte

Un missile qui manque son but se détruit une minute après l'heure prévue, et `tirs detruire` le rappelle avant. Le vaisseau touché en garde la trace dans [son histoire](vaisseaux_du_monde.md) : il finit là, ou repart avec ce qu'il lui reste. Un tir au but est une faute, plus grave contre des passagers ou des réfugiés. Personne ne la connaît si rien n'a trahi la salve : elle peut se savoir plus tard, comme les autres. Si l'on a vu l'éclair ou entendu la liaison, elle se sait tout de suite.

## Ce qui manque

- Les autres ne tirent pas encore de si loin sur nous.
- Un adversaire échappé d'un combat n'a plus de place sur la carte : on ne peut pas encore le poursuivre ainsi.
