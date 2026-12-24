# Le monde autour du vaisseau

Complète les [règles du jeu](regles.md). Version 0.6, 24 décembre 2026. La section 3 décrit ce qui est jouable ; le reste guide la suite.

La partie suit **un seul équipage**. Le monde extérieur reste donc volontairement simple : il sert à créer des trajets, des besoins, des pressions et des nouvelles. Seules les personnes à bord sont simulées en détail.

## 1. Les lieux

| Lieu | Vend | Manque de | Couleur politique de départ | Message depuis la Terre | Trajet depuis la Terre |
|---|---|---|---|---|---|
| **Terre** | vivres, médicaments, culture | métaux, énergie propre | États nombreux, méfiants entre eux | immédiat | |
| **Lune** | chantiers, carburant, ports | eau, azote | carrefour, vit des passages | 1,3 seconde | 1 à 2 jours |
| **Vénus** | chimie, recherche, habitats dans les nuages | métaux, pièces | petite, savante, dépendante | 2 à 14 minutes | 2 à 5 semaines |
| **Mars** | industrie, serres, main-d'œuvre | azote, pièces fines | veut décider seule | 3 à 22 minutes | 2 à 7 semaines |
| **Ceinture** | métaux, glace | vivres, soins, équipages | stations dispersées, peu de lois | 13 à 33 minutes | 5 à 8 semaines |
| **Alpha du Centaure** | rien avant 2200 | tout | la première colonie d'une autre étoile | 4,4 ans | environ 45 ans |

Les délais de message viennent de la vitesse de la lumière. Les trajets supposent une poussée continue d'un centième de la pesanteur terrestre, ce qui demande des moteurs à fusion bien meilleurs que tout ce que l'on sait faire. Ils varient avec la position des planètes : partir au bon moment est une décision.

Ces semaines de route sont le cœur du jeu. C'est là que l'équipage vit.

**Vers les étoiles.** La civilisation ensemence les étoiles. Le premier vaisseau interstellaire, *L'Aurore*, part vers 2155. La Parole peut l'escorter jusqu'à l'orbite de Neptune : c'est la cinquième mission écrite.

| Étape | Vitesse, après la poussée | Durée du voyage | Date possible |
|---|---|---|---|
| L'Aurore, vers Alpha du Centaure | au moins 10 % de la lumière | 44 ans, plus l'élan et le freinage | départ vers 2155, arrivée vers 2200 |
| Premières exoplanètes, jusqu'à 10 années-lumière d'Alpha | 50 % | 20 ans au plus | à partir de 2220 environ |
| Fin des technologies | jusqu'à 99 % | 10 ans pour 10 années-lumière, mais un an et demi à bord | selon les technologies |

Les technologies tirées au départ peuvent rendre L'Aurore plus rapide. [L'arbre](technologies.md) fixe la filière, la vitesse et la date d'arrivée de chaque partie. L'Aurore attend son escorte pour partir.

Une nouvelle d'Alpha a plus de quatre ans quand elle arrive. L'arrivée de 2200 ne sera donc connue sur Terre que vers 2204, et personne n'ira vérifier. C'est le problème de l'Incident, à l'échelle des étoiles.

## 2. Les factions

Chaque lieu abrite une à trois factions, créées au début de la partie à partir de la graine. Six éléments suffisent à les décrire :

| Élément | Question |
|---|---|
| **Doctrine** | que veut-elle ? (ordre, profit, autonomie, foi, savoir, départ vers les étoiles) |
| **Soutien** | ses habitants la suivent-ils ? |
| **Caisse** | peut-elle payer ? |
| **Dépendances** | de quoi manque-t-elle, et qui le lui vend ? |
| **Moyens de contrainte** | peut-elle imposer sa loi ? |
| **Crédibilité** | croit-on ce qu'elle annonce ? |

Chaque faction a un **dirigeant nommé** et un **contact** que l'équipage peut connaître. Un membre du bord peut avoir de la famille chez elle.

## 3. L'histoire se crée seule

Aucun événement n'est tiré d'une liste. Chaque mois, chaque faction regarde sa situation et agit. Son acte change la situation des autres, qui agissent à leur tour.

**Ce que le jeu suit** : pour chaque faction, le soutien, le crédit (la confiance qu'on lui accorde) et les réserves de ce qui lui manque ; entre deux factions, l'hostilité ; et tous les embargos.

| Situation | Acte |
|---|---|
| les réserves s'épuisent | pénurie, puis départ de familles vers un voisin |
| le vendeur est en crise | la pénurie se propage à ses clients |
| le soutien baisse | accuser un ennemi, souvent sans preuve |
| l'hostilité monte | embargo |
| l'hostilité devient extrême | **faux message meurtrier**, comme à Pallas |
| le soutien s'effondre | chute du gouvernement |
| un embargo fait trop mal | traité |
| un voisin apprécié souffre | secours |
| un secret vieillit | il peut être révélé |

**Tout a une cause.** Chaque fait retient ceux qui l'ont rendu possible. Seuls les accidents viennent du hasard. La commande `pourquoi N` remonte la chaîne, sauf si l'auteur d'un faux est encore caché.

**L'Incident lui-même.** Chaque partie simule dix ans d'histoire, de 2145 à 2155. L'Incident de Pallas a toujours lieu en janvier 2151, avec 1 312 morts. Son auteur et ses causes changent d'une partie à l'autre. On peut le découvrir.

**Les missions naissent des faits.** Après les missions écrites, ou entre elles, l'ONU vous confie la nouvelle la plus lourde du moment. Vous pouvez :

- **vérifier** le dossier, et découvrir qu'une accusation est fabriquée ;
- **dire vrai, adoucir ou négocier** à l'arrivée ;
- **prévenir ou non** la personne du bord que la nouvelle concerne.

**Vos choix entrent dans l'histoire.** Une vérité ou un mensonge devient un fait, avec ses suites. Un mensonge peut être découvert des mois plus tard : il faut alors aller s'expliquer. Un silence envers quelqu'un du bord revient aussi, et la confiance change la qualité de son travail.

**L'époque pèse sur tout.** Les technologies découvertes par le monde changent les niveaux vers lesquels il tend. La prospérité remplit les réserves, les inégalités et la surveillance usent le soutien, les conflits et le goût de l'autonomie nourrissent l'hostilité, et les coûts font varier le prix des pièces. La commande `monde` montre ces tendances et le camp politique que l'époque favorise.

*Limites actuelles :* onze sortes de faits, un texte par sorte. Les nouvelles arrivent à bord sans délai. Les liens nés du travail à bord ne pèsent pas encore sur les factions.

## 4. Le monde entre à bord

- Un embargo contre Mars sépare une mécanicienne martienne de sa paie, puis de ses amis terriens.
- Une succession transforme un passager ordinaire en héritier recherché.
- Une fausse annonce de famine pousse un père à demander un détour.
- Un contrat avec une faction vaut à un membre d'équipage la haine d'une autre.

L'inverse est vrai, à petite échelle : un témoignage livré au bon endroit peut faire tomber un dirigeant. Un vaisseau seul ne gagne pas une guerre.

## 5. Grandir plus tard

Le monde s'enrichira une couche à la fois, et seulement si elle change une décision du joueur : d'abord les prix, puis les successions, puis les traités, puis les guerres, et enfin les autres étoiles.
