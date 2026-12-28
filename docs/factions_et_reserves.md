# Les factions des lieux habités, et ce dont ils vivent

Complète [habitats et évènements](habitats_et_evenements.md) et [organisations et flux](organisations_et_flux.md). Code : `societe/factions.py`. Écrans : `factions [LIEU]`, `faction NOM`, et la fiche de chaque habitat.

## 1. À qui est un lieu

Chaque station, base ou cité a une faction. C'est l'organisation qui la possède, avec tous ses autres lieux, sur un ou plusieurs astres. Une faction peut aussi se réduire à un seul lieu : quand son autonomie atteint 55, un habitat parle en son nom, même si son propriétaire dit encore le posséder. Il rentre dans le rang au-dessous de 40. L'écart évite qu'il change d'avis tous les mois. Une cité indépendante forme déjà la faction de ses habitants : elle ne se sépare d'elle-même qu'à 90.

## 2. Ce qu'elle pense des autres

`attitude(s, m, a, b)` va de -100 à 100. Entre deux organisations, ce sont leurs ententes. Pour un lieu qui parle en son nom, on ajoute ses propres valeurs, le voisinage, la guerre entre régions, la rancune envers l'ancien maître et ce qu'on lui a fait. Elle n'est donc pas toujours réciproque. Elle se calcule quand on la demande ; seuls les souvenirs sont enregistrés, et ils s'effacent lentement.

`connait(s, a, b)` : un petit lieu lointain n'est connu que de ses voisins, des siens, de ses fournisseurs et de ceux qui ont l'oreille partout. Une cache n'est connue que des siens.

**Devant un inconnu**, chaque faction a une politique type, tirée de ses valeurs, de sa peur, de ses armes et de l'objectif de ses lieux : ouvrir, commercer, identifier, écarter, se taire, rançonner ou tirer. Elle change donc avec l'époque. `devant(s, m, f, b, navire)` rend l'attitude si le vaisseau est reconnu, la politique sinon. Elle pèse déjà quand nous demandons un quai à des gens qui ne nous connaissent pas.

## 3. Ce qu'elle veut

La survie vient toujours en premier, avec ce qui manquera d'abord. Suivent le but de l'organisation ou l'indépendance du lieu, l'objectif de l'habitat, le logement, et la guerre si elle menace.

## 4. Les réserves

Chaque lieu garde huit réserves, comptées en jours : vivres, eau, énergie, médicaments, pièces, métaux, azote, carburant. Les prudents et les places fortes entassent davantage.

**Ce que l'on produit sur place** dépend du sol, des techniques connues dans la région, des gens et des installations du même astre. Presque personne ne produit tout.

**Le reste vient d'ailleurs.** Pour chaque chose qui manque, le lieu compare ceux qui peuvent la donner, selon la distance, l'entente, l'argent et ses principes :

| Forme | D'où |
|---|---|
| soutien | son propriétaire paie, tant qu'il a une caisse |
| exploitation à distance | une installation de sa faction, sur un autre astre |
| commerce | un port, ou un lieu qui produit trop |
| entraide | un ami qui partage, sans rien demander |
| contrebande | la même chose, à travers un embargo ou vers une cache |
| rapine | les routes, pour qui est armé et sans scrupules |

Le choix est revu tous les ans, quand un fournisseur disparaît ou quand les réserves passent sous 45 jours.

## 5. Quand cela ne vient plus

Une grève, une région qui manque, un propriétaire ruiné ou une guerre réduisent ce qui arrive. Un raid emporte 60 jours de vivres et 40 d'énergie. Sous 25 jours, le lieu appelle : c'est une situation, `faim`, et une mission possible. Livrer remplit vraiment l'entrepôt, et les gens s'en souviennent. À zéro, on se rationne, la santé et l'espoir baissent, on en veut au propriétaire, et la nouvelle circule (`disette`).

Mesuré sur trois mondes pendant seize ans : d'une à six disettes selon la graine. L'ensemble tient en 15 ko environ dans la sauvegarde.

## 6. Ce qui reste

Le trafic qui porte tout cela d'un lieu à l'autre : navettes, taxis, yachts, cargos sans équipage, escortes.
