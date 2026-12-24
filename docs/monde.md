# Le monde autour du vaisseau

Complète les [règles du jeu](regles.md). Version 0.4, 24 décembre 2026. Propositions à discuter ; rien n'est encore codé.

La partie suit **un seul équipage**. Le monde extérieur reste donc volontairement simple : il sert à créer des trajets, des besoins, des pressions et des nouvelles. Seules les personnes à bord sont simulées en détail.

## 1. Les lieux

| Lieu | Vend | Manque de | Couleur politique de départ | Message depuis la Terre | Trajet depuis la Terre |
|---|---|---|---|---|---|
| **Terre** | vivres, médicaments, culture | métaux, énergie propre | États nombreux, méfiants entre eux | immédiat | |
| **Lune** | chantiers, carburant, ports | eau, azote | carrefour, vit des passages | 1,3 seconde | 1 à 2 jours |
| **Vénus** | chimie, recherche, habitats dans les nuages | métaux, pièces | petite, savante, dépendante | 2 à 14 minutes | 2 à 5 semaines |
| **Mars** | industrie, serres, main-d'œuvre | azote, pièces fines | veut décider seule | 3 à 22 minutes | 3 à 7 semaines |
| **Ceinture** | métaux, glace | vivres, soins, équipages | stations dispersées, peu de lois | 13 à 33 minutes | 6 à 8 semaines |
| **Proxima du Centaure** | rien encore | tout | l'horizon | 4,2 ans | hors de portée |

Les délais de message viennent de la vitesse de la lumière. Les trajets supposent une poussée continue d'un centième de la pesanteur terrestre, ce qui demande des moteurs à fusion bien meilleurs que tout ce que l'on sait faire. Ils varient avec la position des planètes : partir au bon moment est une décision.

Ces semaines de route sont le cœur du jeu. C'est là que l'équipage vit.

**Proxima à l'horizon.** Personne ne l'atteint dans cette version. Même à un dixième de la vitesse de la lumière, il faudrait plus de quarante ans. Elle existe comme promesse : une expédition se prépare, des factions s'en disputent la place, des membres de l'équipage en rêvent ou s'en moquent. Une nouvelle venue de Proxima a au moins quatre ans, et personne ne peut la vérifier.

## 2. Les factions

Chaque lieu abrite une à trois factions, créées au début de la partie à partir de la graine. Six éléments suffisent à les décrire :

| Élément | Question |
|---|---|
| **Doctrine** | que veut-elle ? (ordre, profit, autonomie, foi, savoir, départ vers Proxima) |
| **Soutien** | ses habitants la suivent-ils ? |
| **Caisse** | peut-elle payer ? |
| **Dépendances** | de quoi manque-t-elle, et qui le lui vend ? |
| **Moyens de contrainte** | peut-elle imposer sa loi ? |
| **Crédibilité** | croit-on ce qu'elle annonce ? |

Chaque faction a un **dirigeant nommé** et un **contact** que l'équipage peut connaître. Un membre du bord peut avoir de la famille chez elle.

## 3. La politique procédurale

Une fois par mois, chaque faction regarde sa situation et choisit une action. Elle suit la même logique qu'une personne : ce qu'elle veut, ce qu'elle craint, ce que cela coûte.

| Situation | Actions possibles | Effet pour le vaisseau |
|---|---|---|
| Une ressource vitale manque | acheter, rationner, saisir | prix en hausse, cargaison réquisitionnée |
| Le soutien baisse | réformer, réprimer, accuser un ennemi | contrôles, propagande, réfugiés à bord |
| Le dirigeant meurt ou tombe | succession, coup de force, scission | contrat annulé, nouveaux papiers |
| Une dette arrive à terme | payer, renégocier, faire défaut | monnaie refusée, mission de recouvrement |
| Un voisin inquiète | traité, embargo, blocus | route fermée, contrebande rentable |
| Une nouvelle choque | vérifier, démentir, exploiter | votre témoin vaut une fortune |

Trois règles évitent l'arbitraire :

1. **Toute action a une cause** que l'on peut découvrir.
2. **Une crise ne clignote pas** : elle s'ouvre à un seuil et se ferme à un autre, plus bas.
3. **La loi n'est pas son application.** Un embargo voté sur Terre peut être ignoré dans la Ceinture.

**Le retard compte.** Un ordre met du temps à arriver. On peut accoster dans un port dont le gouvernement est tombé pendant le trajet, avec un contrat signé par l'ancien.

## 4. Le monde entre à bord

- Un embargo contre Mars sépare une mécanicienne martienne de sa paie, puis de ses amis terriens.
- Une succession transforme un passager ordinaire en héritier recherché.
- Une fausse annonce de famine pousse un père à demander un détour.
- Un contrat avec une faction vaut à un membre d'équipage la haine d'une autre.

L'inverse est vrai, à petite échelle : un témoignage livré au bon endroit peut faire tomber un dirigeant. Un vaisseau seul ne gagne pas une guerre.

## 5. Ce qui vient de nimGen_pyGen

| | Éléments |
|---|---|
| **Repris** | une institution avec caisse, règles modifiables, légitimité et dirigeant ; succession selon la confiance reçue, le sens du devoir et la compétence ; seuils d'entrée et de sortie ; délais de message |
| **À adapter** | il n'existe qu'une institution, un village ; il en faut plusieurs, qui négocient entre elles |
| **À créer** | lieux, trajets, factions, marchés, traités, Proxima |

Le catalogue du dépôt décrit déjà un monde bien plus vaste : 71 variables pour les colonies et 76 pour l'espèce. **Ce sont des noms, sans règles de calcul.** Ils donnent un plan pour plus tard. Cette version n'en retient que l'utile :

- traités actifs, dettes, tarifs douaniers ;
- âge des ordres reçus, écart entre loi et application ;
- soutien à la succession, dépendances extérieures ;
- fenêtres de transfert, carburant embarqué.

## 6. Grandir plus tard

Le monde s'enrichira une couche à la fois, et seulement si elle change une décision du joueur : d'abord les prix, puis les successions, puis les traités, puis les guerres, et enfin Proxima.
