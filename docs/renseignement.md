# Le renseignement

Une note de renseignement est une affirmation datée, avec sa source. Elle peut être juste, dépassée, mal lue, ou écrite pour tromper. Le jeu ne montre jamais la vérité : on l'apprend en allant voir.

Le monde est dans `societe/renseignements.py` (de quoi l'on parle, et avec quelles erreurs), le bord dans `chantier/renseignement.py` (ce que l'on en garde et ce que l'on en fait).

## 1. De quoi l'on parle

| Domaine | Sujets |
|---|---|
| Militaire | les défenses d'un habitat, les armes interdites qu'une organisation cache |
| Stratégique | un programme d'armement secret, un habitat absent des cartes |
| Technologique | ce qu'une organisation sait faire |
| Politique | jusqu'où deux camps sont fâchés, les [entorses](interdits_et_entorses.md) que l'on cache |
| Civil | les réserves d'une région, la santé d'un habitat |

Les armes viennent de `REGIMES`, dans `societe/arsenal.py` : toute famille ajoutée là devient aussitôt un sujet de renseignement.

## 2. Ce que cela vaut

Chaque note porte une cote, par exemple `B3`.

- **La lettre note la source**, de A (sûre) à E (trompeuse). Elle part du métier : un laboratoire est bon sur les techniques, un réseau clandestin sur les secrets. Elle monte à chaque note vérifiée, et baisse bien plus vite à chaque faux.
- **Le chiffre note l'information**, de 1 (confirmée) à 5 (douteuse), tel que la source le donne. Celle qui ment se dit sûre d'elle.

Une note vieillit, et ne dit plus rien après trois ans. Deux sources différentes qui disent la même chose se renforcent, deux qui se contredisent s'affaiblissent. La même source entendue deux fois ne compte qu'une fois.

Une source ment surtout pour cacher ce qui la concerne, ou pour noircir un ennemi. Un officier de renseignement relit trois notes par mois et repère une partie des faux. Il se trompe aussi parfois.

## 3. Avant une mission

L'écran `missions` dit ce que l'on croit savoir du danger, et selon qui. `renseignement verifier N` demande un second avis : 3 d'influence sous les drapeaux, 300 crédits sinon. Un client privé peut annoncer moins que la réalité. À l'arrivée, on compare, et sa cote s'en ressent.

L'ONU n'envoie pas ses vaisseaux dans l'inconnu. Quand elle ne sait rien d'une mission dangereuse :

1. une fois sur huit, elle l'ordonne quand même, par une exception écrite dont l'ordre donne la raison ;
2. à partir du troisième grade, elle la confie à un vaisseau qui a tourelle et antimissiles, avec une escorte d'un à trois vaisseaux ;
3. sinon, elle demande d'abord d'aller voir, quand il y a un habitat à regarder, et ne propose rien quand il n'y en a pas.

L'escorte part du port avec nous (voir [Ceux qui font route avec nous](escortes.md)). En temps réel, elle est dans la bataille : de vrais vaisseaux, que nos capteurs voient comme les autres, et qu'il faut reconnaître (voir [Combat spatial](combat-spatial.md)). Par tableaux, elle retire des renforts à l'adversaire. Les autres clients ne suivent pas cette règle : ils peuvent vous envoyer sans rien savoir.

## 4. Le commerce

`renseignement` montre les notes du bord et cinq notes au plus à vendre dans ce port, les mêmes tout le mois. Avant de payer, on sait de quoi il s'agit, pas ce qui en est dit.

- L'ONU, les États, les cités et les partis se paient en influence, les autres en crédits.
- On revend à qui cela intéresse, et mieux à l'ennemi de celui dont on parle. Le port où l'on a acheté n'en donne presque rien : c'est le voyage qui paie.
- Chaque vente fait baisser le prix de la suivante.
- Ce que l'ONU ou un État vous a confié n'est pas à vous. Le vendre est une fuite, avec les suites décrites dans [Communications et fautes](communications_et_fautes.md).
- Un secret vrai, vendu à quelqu'un qui parle, éclate au grand jour. Un acheteur trompé s'en aperçoit deux mois plus tard.

## 5. Les missions

| Mission | Ce qu'elle change |
|---|---|
| Déposer un agent | il écrira, un mois sur trois environ, ce qu'il voit autour de lui |
| Ramener un agent | il raconte tout en route ; un agent en danger qu'on laisse est pris après huit mois |
| Aller voir de près | des notes vues de nos yeux, les plus sûres |
| Porter ce que l'on sait | rien, sauf si l'on ouvre l'enveloppe |

Les trois premières passent sous le pavillon le plus hostile au client. Une patrouille y demande des comptes. On peut mentir, se laisser contrôler, ou tenir le cap : c'est alors un combat, où il suffit de sortir, et où tirer se retourne contre le client. Quatre agents au plus sont en place à la fois.

## 6. Pour les autres systèmes

`renseignement.croit(c, sujet, *cle)` rend ce que le bord croit savoir, ou `None` : `{valeur, texte, surete, sources, age}`. Par exemple `croit(c, "arme", organisation, famille)`. Ce n'est pas la vérité, et rien d'affiché ne doit la remplacer.

Pour ajouter un sujet, on complète `SUJETS` : où lire la vérité, comment l'écrire, et de qui il parle.
