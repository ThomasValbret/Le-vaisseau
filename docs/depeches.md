# Dépêches et garants

Les réseaux sont saturés, piratés et politisés. Depuis l'Incident de Pallas, un acte de premier ordre ne vaut que s'il est porté et dit par un humain qui en répond. C'est la raison d'être de *La Parole*.

Ce que contient une dépêche, ceux qu'elle gêne et ce que change son arrivée sont décrits dans [L'information](information.md). Ici, on décrit le voyage.

## 1. Les actes

| Famille | Crédits | Influence | Exemple |
|---|---|---|---|
| Diplomatie | 900 | 6 | une offre de trêve, la reconnaissance d'une cité |
| Marché protégé | 1 500 | 3 | un ordre d'achat à prix secret |
| Armée | 1 300 | 5 | un ordre de repli, une mise en alerte |
| Technologie | 1 100 | 4 | les plans d'une technique que certains craignent |
| État civil | 700 | 5 | des décès, des naissances, des changements d'état civil |
| Justice | 900 | 6 | une peine, une amende |

Ces gains sont ceux du premier niveau, avant l'effet de la distance. L'écran `missions` montre deux dépêches au plus. Un acte peut mentir : ceux qui l'ont scellé ont leurs raisons.

## 2. Le garant

`garant` choisit qui répond des prochaines dépêches.

| Garant | Commande | Avantage | Limite |
|---|---|---|---|
| Vous | `garant capitaine` | libre de tout dire, et de mentir | un acte perdu ne se récite pas mot pour mot sans l'école du témoin |
| Une personne du bord | `garant NOM` | récite de mémoire | doit avoir suivi l'école du témoin ; peu confiante, elle peut se laisser acheter |
| Un cogitateur de l'ONU | `garant cogitateur` | connaît l'acte par cœur, remarque tout changement | occupe une cabine, prend 15 % de l'indemnité, ne récite que l'acte |

La parole d'un garant vaut de 0 à 100. Sous 80, l'indemnité baisse : une machine a pu toucher sa mémoire.

## 3. Ceux que l'acte gêne

Ce sont des organismes et des personnes de la partie, avec leur mobile. On sait en général ce que vous portez avant votre arrivée. Ils veulent que l'acte n'arrive jamais, qu'il arrive trop tard, ou qu'il dise autre chose. Un à trois d'entre eux agissent, selon l'enjeu et votre grade.

| Étape | Où | Ce qui se passe |
|---|---|---|
| Pression | au quai | on vous parle de vos proches |
| Corruption | au quai | une enveloppe pour vous, ou pour votre garant |
| Faux ordre | en route | la bonne voix, la bonne clé, et un autre bâtiment à qui remettre le pli |
| Substitution | en route | une inspectrice demande cinq minutes seule avec le sceau |
| Piratage | en route | quelque chose se rapproche du coffre par les réseaux |
| Interception | en route | une machine sur votre route, pour détruire le pli, le prendre ou monter à bord |

Une issue au moins ne demande ni équipement ni officier.

## 4. L'arrivée

**Relire.** Si l'acte a été changé, rien ne vous le signale. Vous pouvez entrer tout de suite, relire l'acte devant témoin en un jour, ou le confronter à l'archive en trois jours. L'archive dit aussi si l'acte lui-même ment.

**Dire.** Vous pouvez lire l'acte, le lire en disant que vous n'y croyez pas, lire la version d'un autre, ou le déclarer perdu. Douter à raison, preuve en main, est une action d'éclat. Une promesse faite au quai se tient ou se paie.

**Si le coffre est vide**, une mémoire formée récite l'acte. Sans elle, on raconte ce que l'on a retenu, pour la moitié du prix.

## 5. Conduire quelqu'un

Dans une escale sur trois environ, une personnalité de la partie demande à voyager. Vous garantissez que c'est bien elle qui arrive, et que ce vaisseau est bien *La Parole*.

- Au quai, une personne sur quatre est une contrefaçon. On peut le vérifier.
- En route, on peut remplacer votre passager dans sa cabine.
- Un faux vaisseau peut s'annoncer sous votre nom, avec deux jours d'avance.
- À l'arrivée, vous garantissez, vous refusez, ou vous demandez un examen de deux jours.

Garantir une contrefaçon coûte cher en confiance et en influence.

## 6. Dans le code

- `chantier/plis.py` écrit le voyage. Une étape qui porte `scene` est écrite au moment d'être jouée, selon ce qui est arrivé au pli.
- `societe/depeches.py` fournit les actes (`a_porter`), les opposants (`opposants`) et les suites (`livrer`).
- `c.mission["depeche"]` dit l'état du pli : `intacte`, `lue`, `changee`, `volee` ou `detruite`. Pour un passager, le même champ dit s'il a été enlevé ou remplacé.
- Un choix qui porte `combat` se joue en combat si `vaisseau/` sait le faire. L'étape donne alors `but`, `force` et `opposant` ou `cible`. Sinon, les effets écrits s'appliquent.
