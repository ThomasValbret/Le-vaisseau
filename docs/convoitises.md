# Transporter ce que tout le monde veut

Des armes stratégiques changent de dépôt, ou partent se faire démonter. Le traité n'admet ni drone ni machine pour les garder : il faut des gens. Et ce sont les gens que l'on tente.

Code : `chantier/convoitises.py`. Les régimes d'armes sont ceux de `societe/arsenal.py` : toute famille ajoutée là peut être transportée.

## 1. La mission

Une escale sur trois environ la propose, dès le deuxième grade, là où quelqu'un détient de telles armes : ogives de missiles intercontinentaux et ogives chimiques ou biologiques au début de la partie, puis charges à antimatière, projectiles relativistes ou cerveaux d'armes autonomes si le monde en fabrique.

- **Huit personnes à bord** au moins, davantage si la mission dépasse votre grade.
- **Deux clés.** La première est au commandant. Il confie la seconde à la sécurité, au second, à la personne qui a le plus confiance en lui, ou garde les deux malgré le traité.
- Un client qui n'avoue pas ces armes paie 60 % de plus. Le transport est alors de la contrebande, et donc une faute cachée.

## 2. Qui la veut

| D'où | Qui | Ce qui peut arriver |
|---|---|---|
| Dehors | un ennemi du client, un réseau, une compagnie | un vaisseau vient la prendre en route, à force ouverte |
| Notre camp | celui que l'on sert, un ami du client, ou quelqu'un chez le client dans le dos de ses chefs | on vous demande d'en « perdre » une |
| À bord, avec la clé | celui à qui vous l'avez confiée | une caisse disparaît : vendue, donnée à son pays, ou jetée par conscience |
| À bord, sans clé | n'importe qui | la route est vendue : l'attaque est plus forte, ou elle a lieu alors que personne ne serait venu |
| Le commandant | vous | en garder une, en vendre une, ou mettre le cap ailleurs avec toutes |

Rien de cela n'est certain. **Mesuré** sur 708 transports d'armes tirés de 150 mondes : 48 % sont attaqués, 24 % reçoivent un appel de leur propre camp, presque une fois sur deux dans le dos de ses chefs, et 13 % voient quelqu'un ouvrir une caisse ou se faire surprendre avant.

### Alliés, ennemis, autres cargaisons : une seule règle

Un ennemi, un allié et celui que l'on sert passent par les mêmes deux questions : combien cette cargaison vaut pour lui (`_veut`), et ose-t-il (`ose`) ? La seconde est celle de tous les [interdits du jeu](interdits_et_entorses.md) : ses valeurs, ce qu'il y gagne, le risque, la loyauté. L'équipage y répond aussi (`cede`). Seule son entente avec le client change la suite : on demande à un ami, on prend à un autre.

La cargaison elle-même n'est qu'une fiche, dans la table `QUOI` : son nom, ce qui retient d'y toucher, l'envie qu'elle éveille à bord, la gravité d'un vol et son prix sans facture. Le **fret** et les **remèdes** y sont déjà. Une seule clé, tenue par l'intendance ; une caisse volée baisse la paie à l'arrivée ; toutes les caisses se vendent si l'on ne revient pas. Quelqu'un du bord y passe à l'acte dans 3 % des voyages environ.

## 3. Ce que l'on sait

`cargaison` montre le registre, pas la soute. Une caisse volée sans témoin n'y paraît pas. `cargaison compter` donne le vrai chiffre, et vexe celui qui porte la clé. S'il en manque, il est le premier soupçonné, avec une preuve faible, même quand il n'y est pour rien. La punition et le tribunal suivent les règles ordinaires.

À l'arrivée, compter avec le client coûte ce qui manque. Signer sans ouvrir rapporte la paie entière, et devient un mensonge caché si le compte n'y était pas.

## 4. Où vont les caisses

Celui qui en reçoit une détient désormais cette arme en secret, avec tout ce que cela permet dans le monde : menacer, être découvert, frapper. Une caisse gardée par le commandant rejoint l'[armurerie](armurerie.md) avec les mêmes risques. Si tout arrive et que l'on devait démonter, le propriétaire n'a plus ces armes.
