# L'information : la produire, la transmettre, la garantir

Complète [organisations et flux](organisations_et_flux.md) et [système et volontés](systeme_et_volontes.md). Version 1, 24 décembre 2026. Code : `societe/ondes.py`, `societe/depeches.py`.

## 1. L'idée

> Tout le monde parle, et les machines parlent pour tout le monde. Sur une planète, le réseau tient à peu près. Entre deux planètes, presque rien ne passe, et ce qui passe s'écoute, se trie ou se réécrit. On a donc décidé que les nouvelles de premier ordre ne valent que dites en personne, par un humain qui en répond.

Le garant répond de ce qui a été **scellé**, pas de ce qui est vrai : ceux qui scellent mentent parfois.

## 2. Qui remplit les réseaux

Chaque lieu a une **charge** : ce que l'on veut y transmettre, pour une capacité de 1.

| Source | D'où elle vient |
|---|---|
| Les gens | toujours présents ; la capacité suit la population |
| Les médias | leur influence sur place |
| Les machines de chacun | la part du travail que les organisations du lieu leur confient, qui suit l'époque |
| Les essaims politisés | payés par une organisation peu franche contre son pire ennemi |

Dans les essais, la charge d'un monde varie entre 0,7 et 1,6. Au-delà de 0,8, tout ce qui s'y dit perd un peu de fiabilité.

**Un essaim** use l'opinion et l'influence de sa cible pendant huit mois à deux ans. Une ONG, un laboratoire ou un média francs, sur place, peuvent finir par compter ses voix. Le maître perd alors en franchise et en opinion, et risque un jugement.

## 3. Entre deux mondes

- **La physique :** le débit baisse avec le carré de la distance, donc avec les orbites. Entre la Terre et Mars, la charge va d'environ 2 à plus de 20. Elle dépasse souvent 100 vers les Confins.
- **Les coupures :** quand le Soleil est sur la ligne, ou pendant une rare tempête, il ne reste qu'un cinquième du débit, par un troisième monde.
- **Le choix :** un message qui ne passe pas est perdu, ou renvoyé deux mois plus tard. Qui possède le relais passe devant les autres. Construire des relais aux deux bouts augmente le débit.
- **Le piratage :** un réseau clandestin, ou une organisation peu franche qui veut dominer, écoute une ligne. Il lit tout avant les destinataires, et réécrit parfois les messages de ceux qu'il n'aime pas.
- **Le détournement :** le maître du relais arrête une bonne partie des messages d'un ennemi.

Écoutes et détournements sont secrets. On les **soupçonne** d'abord, sans savoir qui. Ils sont parfois prouvés ensuite.

**Un voyageur ne passe pas par les ondes.** Rien de ce qui précède ne le ralentit : plus les lignes sont mauvaises, plus un témoin compte.

## 4. Les dépêches de premier ordre

| Famille | Exemples | Si elle arrive |
|---|---|---|
| Diplomatie | traité, trêve, rappel d'ambassade, reconnaissance d'une ville libre | l'hostilité change |
| Marché protégé | ordre d'achat à prix secret | le stock et la caisse changent |
| Ordre militaire | repli ou envoi de patrouilles | l'hostilité change |
| Technique réglementée | plans complets d'une technique | le destinataire sait la refaire |
| État civil | morts, naissances, changements d'état civil | aide, réputation, regard sur les corps modifiés |
| Décision de justice | amende, condamnation | caisse, réputation ; un dirigeant condamné perd sa place |

Il y a presque toujours au moins une dépêche dans chacun des cinq ports. Si La Parole ne la prend pas, un autre garant l'emporte au bout de quatre mois.

**Vraie ou fausse.** Moins l'émetteur est franc, plus il risque d'avoir scellé un mensonge. Un pli faux ou changé peut être découvert pendant cinq ans.

**Le secret tient rarement.** Le contenu s'ébruite chaque mois, plus vite si la ligne passe bien, et beaucoup plus vite si elle est écoutée.

**Qui s'y oppose.** Une organisation ou une personnalité ne gêne une dépêche que si elle en connaît le contenu et y perd quelque chose : sa condamnation, un marché, une technique qu'elle craint, une amitié, une haine. Selon son caractère, elle veut l'**arrêter**, la **changer** ou la **retarder**. Ses moyens : pression, corruption, faux ordre, substitution, piratage du bord, interception.

**L'arrivée.** La dépêche est remise exacte, changée, perdue, ou **mise en doute** par le garant. Douter démasque un mensonge, mais salit pour rien un émetteur honnête.

## 5. À l'écran

| Commande | Montre |
|---|---|
| `ondes [LIEU]` | qui sature chaque monde, l'état des lignes, les écoutes soupçonnées |
| `depeches [LIEU]` | ce qui attend un garant, et si le contenu a déjà fui |

Les deux commandes existent aussi sans vaisseau : `python3 -m societe 7 5 ondes`.

## 6. Pour le code

- `depeches` : `a_porter(s, m, lieu)`, `opposants(s, m, id)`, `confier`, `rendre`, `livrer(s, m, id, issue, par)`. Issues : `exacte`, `changee`, `perdue`, `doute`.
- `ondes.liaison(s, m, a, b)` : charge, passe, minutes, attente en jours, coupure, doute. `pirate` et `detour` donnent le coupable : à ne pas montrer au joueur.
- Le voyage du vaisseau et ses étapes sont écrits dans `chantier/`, à part.
