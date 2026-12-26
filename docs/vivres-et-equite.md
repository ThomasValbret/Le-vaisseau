# Vivres, équité et vol

Le code est dans `chantier/vivres.py` et `chantier/equite.py`. Les repas restent dans `repas.py`, le stock dans `objets_bord.py`.

## Charger et compter

- À quai, l'intendance charge la route prévue et une marge, en pourcentage ou en rations. 25 % par défaut. Les soutes ne sont plus remplies d'office.
- Le capitaine voit le **compte** de l'intendance, pas le stock. Une perte ou un vol n'y paraît pas.
- Tous les dix jours, le responsable refait l'inventaire. Il retrouve une part de l'écart selon son adresse, et peut se tromper. S'il vole, il se tait.
- Un inventaire négligé égare 2 % du stock.
- Le capitaine peut compter lui-même. Le chiffre devient juste. Les travailleurs et les disciplinés apprécient, les indisciplinés et les indépendants non, et la passerelle perd 10 % d'efficacité pendant deux jours. Un voleur réagit comme un indépendant : c'est un indice, pas une preuve. Si l'intendance manque de bras, sa présence est vue comme une aide.

## Équité

Chacun compare ce qu'il endure à ce qu'endurent les autres. L'envie va de 0 à 100 et suit lentement cet écart.

| Sujet | Ce qui compte | Levier du capitaine |
|---|---|---|
| nourriture | repas manqués, suppléments donnés aux autres | marge, services ouverts, attributions |
| travail | heures faites, comparées à la moyenne | quarts, tâches, rythme |
| couche | cabine, alcôve, couchette, dortoir ou rien | grade ou tour de rôle, chantier |
| poste | place tenue par moins compétent que soi | nominations |
| lieu | eau, hygiène, repos | priorités du ménage et de l'eau, chantier |
| compagnie | liens, et goût de chacun pour la solitude | quarts, veillée |
| chefs | efficacité du service, lien avec l'officier | nominations |

Quand quelqu'un parle au capitaine, il dit ce qui lui pèse, s'il lui fait assez confiance.

## Vol

Le vol naît d'un faisceau de raisons : faim ou peur de manquer, envie, révolte, détresse, cupidité, froideur. Deux raisons qui
s'ajoutent comptent bien plus qu'une seule. La raison dominante décide de ce qui est pris : quelques rations, beaucoup de rations
partagées entre amis, des médicaments ou des pièces.

Le stock baisse toujours. Le bord ne l'apprend que si un officier, le responsable des vivres ou la surveillance le voit. La
surveillance des caméras est une place facultative de sous-officier. Elle coûte 3 d'influence, l'estime de la plupart des
hommes, et presque tout le travail de cette personne. Elle ne voit que les soutes filmées.

Un vol vu ajoute un manquement avec une `preuve` de 0 à 100. L'envie très haute finit en bagarre.

## Dépression

Chaque personne dépressive a son propre tableau parmi quatre signes, et n'a jamais forcément tous les signes. L'appétit est coupé
pour quatre personnes sur dix, excessif pour deux sur dix et inchangé pour les autres, avant comme après le diagnostic. Un appétit
coupé fait sauter des repas certains jours. Un appétit excessif entame le stock, et peut pousser à se servir. Une situation dure et
prolongée peut faire naître une dépression ; elle ne se soigne qu'une fois découverte.

## Limites

- `repli`, `lenteur` et `insomnie` sont tirés mais n'agissent pas encore. Seuls l'appétit et l'irritabilité jouent.
- Le compte ne porte que sur les rations. Un vol de médicaments ou de pièces se voit dans l'inventaire de la page.
- Les probabilités sont des réglages de jeu, pas des mesures médicales.
