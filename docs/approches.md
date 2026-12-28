# Avant un combat : qui nous voit, pourquoi il vient, comment

Il n'y a qu'un espace. Un combat a lieu quand un vaisseau tire sur un autre, là où ils sont tous les deux ; l'écran de combat n'en est qu'une vue rapprochée. Rien n'apparaît pour l'occasion.

Code : `societe/guet.py` (voir et être vu), `chantier/motifs.py` (pourquoi), `chantier/approches.py` (comment). Commande : `approches`, ou la fiche de notre vaisseau et la sienne sur la carte.

## 1. Voir n'est pas reconnaître

Chaque vaisseau du monde, encore abrégé, a deux zones de détection, calculées de la même façon que les nôtres :

- **passive** : 0,02 ua à l'œil, plus 0,06 par capteur, pour une cible de signature moyenne ;
- **active** : 0,012 ua par capteur, s'il a allumé son radar. Un radar allumé se voit aussi de plus loin.

La portée dépend de ce que la cible montre : poussée, transpondeur, radar, taille, radiateurs, technologies furtives. Remarquer un écho n'est pas savoir qui c'est. Il faut s'approcher davantage, ou l'entendre s'annoncer.

## 2. Il lui faut une raison

Celui qui nous a reconnus ne nous attaque que si l'état du monde l'explique. Le jeu dit cette raison dès que l'on voit l'assaillant, et la note au journal.

| Raison | Fait dont elle part |
|---|---|
| représailles | une faute connue contre son propriétaire, depuis moins de deux ans ; elle est citée |
| guerre | son camp nous tient pour ennemis, ou se bat contre celui que nous servons ; le dernier affront public est cité |
| course | son propriétaire arme des vaisseaux contre notre camp |
| proie | il veut notre cargaison ou notre passager, ou la caisse de son propriétaire est vide |
| client | son propriétaire est au plus mal avec celui pour qui nous voyageons |

Sans raison, un vaisseau armé passe son chemin. Un fait secret ou une cargaison secrète ne donnent pas de raison, et ne sont jamais dévoilés ainsi.

## 3. Son vaisseau décide du reste

Le vaisseau n'est dessiné en entier qu'une fois la décision prise. Ses tubes, ses missiles, ses moteurs et ses réservoirs disent alors ce qu'il peut faire :

1. tirer de très loin, s'il a les missiles pour cela : voir [Tirs lointains](tirs-lointains.md) ;
2. couper notre route, s'il le peut avec un quart de ses ergols au plus. Il quitte vraiment sa route sur la carte, puis la reprend ;
3. renoncer, et refaire le calcul douze jours plus tard.

S'il ne nous voit plus pendant six jours, il abandonne. S'il nous rejoint, le combat commence à la distance et à la vitesse réelles. Si nous ne l'avons pas vu venir, il ouvre le feu de plus près.

## 4. Ce que peut un bon commandant

| Commande | Effet |
|---|---|
| `approches annonce` | transpondeur ouvert, comme la loi le veut : chacun sait qui nous sommes |
| `approches silence` | transpondeur coupé, radiateurs tournés. On nous voit de bien moins loin, mais une patrouille qui nous trouve se méfie, et son camp aussi |
| `approches eclaire` | radar allumé : nous voyons plus loin, et on nous voit de plus loin |
| `approches fuir NAVIRE` | un élan qui met la rencontre hors de sa portée, au prix d'ergols |

Ajouter des capteurs élargit aussi notre zone. On peut encore être touché sans avoir rien vu, surtout par une salve lointaine ; c'est voulu.

## 5. À quelle fréquence

Mesuré sur 20 à 40 voyages de 90 jours par cas : une rencontre en 20 voyages avec des relations neutres, cinq à six en 20 quand tous nous haïssent et que le monde est en guerre, aucune en 40 dans ce même cas transpondeur coupé. Aucune attaque surprise de près n'est survenue dans ces mesures : nos capteurs ont toujours vu venir le poursuivant. Le premier voyage est épargné, ainsi que les missions dont l'histoire contient déjà un combat.

## Ce qui manque

- Les vaisseaux du monde ne s'interceptent pas encore entre eux ainsi : leurs combats sont tirés au sort, puis racontés.
- Les adversaires écrits dans l'histoire d'une mission y sont toujours, où que l'on soit.
