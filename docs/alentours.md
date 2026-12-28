# Autour de nous

L'espace est le même partout. La carte du système le montre en unités astronomiques, la vue tactique en kilomètres, et l'une comme l'autre s'ouvre à tout moment, en voyage comme en plein combat.

## La vue tactique hors combat

Le bouton « Vue tactique » (ou la commande `alentours`) montre les vaisseaux à moins de cinq millions de kilomètres, tels que nous les connaissons : notre escorte, les passants qui s'annoncent, les échos que nos capteurs tiennent sans savoir qui ils sont. Elle n'en dit jamais plus que la carte du système, car c'est la même connaissance (`chantier/alentours.py`). Chacun porte l'avis du bord : avec nous, neutre, hostile, sur nous, inconnu.

## Ouvrir le feu

« Ouvrir le feu », ou `attaquer NAVIRE`, engage n'importe quel vaisseau à moins de 200 000 km : un ennemi, un marchand, l'un des nôtres. Au-delà, un tir se prépare depuis la carte (voir [Combat spatial](combat-spatial.md)). On ne tire pas depuis un quai.

- Le combat commence à la distance et à la vitesse où l'on se trouve vraiment.
- Prennent sa défense ceux qui gardent son convoi, et ceux de notre escorte qui sont à la même organisation que lui.
- Notre escorte tire avec nous sur un ennemi. Sur un passant, elle refuse et nous quitte.
- Tirer sur quelqu'un qui ne nous est pas hostile est une faute, plus lourde s'il voyageait avec nous. Elle se sait plus ou moins vite, et elle donne à son propriétaire une raison de nous en vouloir.
- Un vaisseau que nous connaissions garde son nom dans la bataille. Un inconnu reste une lettre jusqu'à ce que nos capteurs en disent plus.

## La carte pendant un combat

La carte du système reste ouverte à tous pendant une bataille. Le combat continue pendant qu'on la regarde ; elle prévient quand les officiers attendent un accord et quand le combat s'achève. Les ordres de route et les tirs lointains, eux, attendent la fin.

## Ce qui reste

- On ne poursuit pas encore un vaisseau trop loin pour être engagé.
- Le client de bureau n'a pas encore ces deux vues.
