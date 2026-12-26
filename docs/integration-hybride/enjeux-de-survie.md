# Ce qui peut manquer à bord

| Réserve | Ce qui la vide | Avant la mort | Ce que l'on peut faire |
|---|---|---|---|
| Oxygène | 200 kg de bouteilles par recycleur. Le recyclage perd un sixième de l'oxygène respiré ; les bouteilles le comblent. | sous 16 kPa, on faiblit | réparer le recycleur, refaire le plein au port |
| Air sans gaz carbonique | un recycleur arrêté, usé ou sans courant | au-delà de 4 kPa, on faiblit ; à 12 kPa, on meurt | réparer le recycleur ou le réacteur |
| Vivres | les repas servis | on maigrit, on perd des forces ; environ 42 jours sans rien | un vol plus court, une escale |
| Ergols | la poussée | le pilote cesse d'accélérer quand il reste 1,15 fois le freinage | accepter un trajet plus long, et vérifier les vivres |

Le jeu s'arrête une fois quand il reste moins de 30, 10 puis 3 jours d'air ou de vivres et que la route est plus longue,
quand le courant manque, quand le recyclage s'arrête et quand les ergols ne suffisent plus à freiner.

En route, une réparation rend 60 % à une machine, et 85 % au recycleur d'air (`FORTUNE_AIR`), au prix d'une pièce tous
les dix pour cent. À 60 %, il ne suffirait pas aux dix personnes de *La Parole*.

L'autonomie en air s'affiche avec les vivres, dans l'onglet Cale.

## Limites connues

- Lune-Mars réussit avec la marge de 25 % proposée par défaut. Sans marge, il reste environ 25 rations au 37e jour, alors que le trajet en dure 41 : on finit le ventre vide.
- Le manque de vivres mène au vol et aux bagarres : voir `docs/vivres-et-equite.md`.
- Un vaisseau qui n'a plus de quoi freiner est averti, mais aucun secours ne vient le chercher.
