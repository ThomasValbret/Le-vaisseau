# Le catalogue des pièces

Une **pièce**, ici, est tout ce qui se pose : machines et meubles, mais aussi coque, cloisons, ponts, portes et plaques de blindage. Le plafond d'une salle est le pont de l'étage du dessus. Une salle n'a pas de fiche : elle vaut ce qui la compose.

`fiche X,Y,ÉTAGE` montre la fiche d'une pièce du bord. Au chantier, la palette la montre avant l'achat.

## La fiche

| Champ | Ce qu'il dit |
|---|---|
| fonction | à quoi elle sert, en une phrase |
| masse, volume | en tonnes et en m³ |
| contenance | eau, oxygène, rations, ergols, missiles, tenues… |
| consommation, production | par heure, à plein service |
| électricité | produite ou consommée ; ce qu'une batterie garde |
| chaleur | dégagée, dont la part laissée dans la salle ; jetée au-dehors par un radiateur |
| résistances | aux chocs, aux températures, aux surtensions ; ce qu'une paroi laisse passer de chaleur |
| technologies | celles qu'elle exige, celles qui peuvent l'améliorer |

`TUILES` (`chantier/contenu.py`) garde les grandeurs du jeu. `chantier/pieces.txt` ajoute le reste, une ligne par pièce. Un essai refuse une tuile sans ligne. Le paquet `fiches/` contient les règles générales et n'importe rien du jeu.

**Modèle et exemplaire.** Le catalogue décrit un modèle. La pièce à bord est un exemplaire : son état, son blindage, et la liste de ses modifications, qui font sa version. Une modification passe par une mise à jour, un remplacement ou un bidouillage. La structure est là ; les actions qui créent ces modifications viendront ensuite.

## La chaleur

Une unité de chaleur ou d'électricité vaut un kilowatt pour les machines du bord.

- Machines, personnes et feux chauffent leur salle. La chaleur passe par les portes ouvertes, les trappes et les parois. La coque rayonne vers le vide et reçoit le soleil, selon la distance.
- Un circuit d'eau garde les salles à 21 °C. Il porte la chaleur aux radiateurs, et chauffe avec ce que perdent les réacteurs. Il lui faut du courant.
- Un réacteur chauffe selon ce qu'on lui demande, avec un fond de 10 %.
- Sans assez de radiateurs, le circuit chauffe, puis ne prend plus rien. Au-delà de 100, les machines qui chauffent s'usent, de 20 points sur 1000 par heure au plus.
- Hors de sa plage, une machine rend moins, jusqu'à s'arrêter à vingt degrés d'écart. L'équipage dort mal, puis tombe malade.

En route, aucun chiffre : quelqu'un vient dire où l'on gèle et où l'on étouffe, s'il y a quelqu'un dans la salle. Les vues **thermique** et **électrique** n'existent qu'au chantier (`plan thermique [ÉTAGE]`, `plan electrique [ÉTAGE]`).

## Le courant

- Les réacteurs alimentent le bord et les moteurs électriques. La centrale des moteurs dépanne le bord s'il en manque, avec 15 % de pertes.
- Batteries et condensateurs se chargent de ce qui reste, et comblent un manque.
- Une source qui lâche d'un coup envoie une surtension dans les machines de sa salle. Celles qui la supportent mal s'abîment.

## Parois et blindage

L'épaisseur compte autant que le matériau. Une coque sans plaque encaisse comme avant ; une cloison, un pont ou une porte protègent moins. Les plaques s'ajoutent à la paroi, de 10 à 200 mm, et pèsent dans la masse et l'équilibre du vaisseau. `blinder X,Y,ÉTAGE [X,Y,ÉTAGE] [matériau] [mm]` les commande ; `0` les démonte.

## Les tenues d'EVA

La Parole en a quatre. Quand l'air tue, ceux qui peuvent en atteindre une l'enfilent d'eux-mêmes, et respirent huit heures. Si le recyclage est arrêté, les mécaniciens passent d'abord. Dans une salle qui se vide, il faut une tenue à six cases au plus. Le vestiaire les recharge en deux heures, avec l'oxygène du bord.

`tenues` les montre. `tenues abord NOM` dit qui passe en premier. `tenues mettre NOM` permet d'entrer dans une salle vidée.

## Limites

- Les moteurs sont bien plus puissants, pour la même électricité, que ce que permet la physique : le kilowatt ne vaut que pour l'intérieur du vaisseau.
- L'air garde sa pression quand il change de température, et l'eau ne gèle pas.
- Les rayonnements ne sont pas comptés.
