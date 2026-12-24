# Populations, politiques et communautés

Complète [habitats et évènements](habitats_et_evenements.md). Version 1, 24 décembre 2026. Code : `societe/populations.py`, `politiques.py`, `querelles.py`, `communautes.py`.

L'idée : une émeute n'est pas tirée au sort dans une liste. Elle vient d'une vie devenue trop dure, qui vient elle-même de ce que quelqu'un a décidé.

## 1. Comment vont les gens

Neuf mesures de 0 à 100, pour chaque région et chaque habitat : santé, confiance en l'avenir, bonheur, niveau de vie, accès aux techniques, accès à l'information, éducation, répression, inégalités. La **colère** s'en déduit.

Chaque mesure suit lentement ses causes :

- les politiques du propriétaire, de ceux qui gouvernent la région et des employeurs du lieu ;
- les stocks, l'argent, les hôpitaux et les laboratoires ;
- la saturation des réseaux, et la part des messages qui arrivent de la Terre ;
- la menace de guerre, un krach récent, l'époque ;
- pour un habitat : son état, son confort, la santé de ceux qui y restent.

| Quand | Il peut arriver |
|---|---|
| la colère monte | émeute, puis soulèvement si la répression est forte |
| la répression domine tout | arrestations en masse |
| la santé s'effondre | épidémie |
| plus personne n'espère | exode |
| on ne sait plus rien | panique et magasins vidés |
| les outils manquent | départ des ingénieurs |
| tout va bien | renouveau |

La colère se voit avant d'éclater, dans `evenements` : un vaisseau peut encore négocier, livrer ou protéger. Ce qu'il réussit change les mesures. La colère use aussi le soutien des gouvernements et pousse les villes à l'indépendance.

## 2. Les deux arbres de politiques

45 politiques publiques et 24 politiques d'entreprise. `politique` montre les deux arbres, `politique NOM` une fiche, `politiques LIEU` ce qui est en place.

- Une politique peut en supposer une autre : la police prédictive suppose l'identité vérifiée partout.
- Certaines s'excluent : on ne protège pas la presse en la censurant.
- On choisit selon ses valeurs, et selon ce que les gens réclament. Un gouvernement autoritaire répond à la colère par la répression.
- Cinq attendent une découverte : la notation des citoyens, l'économie planifiée par IA, le gouvernement par la prévision, les naissances sans grossesse et les savoirs implantés.
- On revient sur ce que l'on ne supporte plus. Qui perd le pouvoir perd ses lois.

Dans les essais, il s'en annonce deux à trois par an dans tout le système.

## 3. Les techniques qui divisent

`technologies/principes.py` dit ce que chaque technique heurte : le corps, la naissance, la non-violence, la propriété, etc. À la découverte d'une technique de conflit, un organisme qui tient au principe se dresse presque toujours contre elle. La querelle monte ou retombe. Elle peut finir en interdiction régionale (la technique n'est plus disponible dans ce port), en attentat, ou dans l'oubli. Huit querelles au plus durent en même temps.

## 4. Les communautés

28 communautés peuvent partir vivre entre elles : Témoins de Jéhovah, mormons, bouddhistes, jaïns, quakers, amish, catholiques, orthodoxes, évangéliques, musulmans, soufis, juifs, hindous, sikhs, taoïstes, shintoïstes, baha'is, peuples autochtones ; et anarcho-autonomes, libertariens radicaux, survivalistes, décroissants, pacifistes, ermites, etc.

- Au départ, chacune a 16 % de chances d'exister : quatre ou cinq par partie, jamais les mêmes.
- Ensuite, 7 % de chances par an qu'il s'en fonde une nouvelle. Davantage si un pays leur donne des terres, ou s'il les chasse.
- Leurs principes disent quelles techniques elles refusent. Celles qui tiennent à la non-violence n'ont que du blindage et des boucliers : ni armes, ni drones, ni gardes.
- Une foi compte des millions de croyants qui vivent autrement. Ici, ce sont quelques milliers de personnes qui ont choisi de partir.

## 5. Le reste du système solaire

Les quatre géantes, leurs lunes, les troyens, les centaures et les mondes au-delà de Neptune, jusqu'à Sedna. On ne se pose pas sur une géante : on tourne autour, et l'on y puise du carburant.

La chance de s'installer s'effondre avec la distance. Le besoin de solitude ou de discrétion la relève : presque nul pour une entreprise, fort pour un culte, une société secrète ou des ermites.

## 6. Les branches secrètes

Une branche cachée peut être un arsenal, un laboratoire interdit, une prison, un entrepôt ou un poste d'écoute. Elle cherche plus d'isolement que la maison dont elle dépend. Peuvent en avoir une :

- une société secrète ;
- un État ou l'ONU ;
- une entreprise qui possède aussi quelque chose de visible, ou qui agit sur commande d'un État.

Une entreprise qui perd sa façade et son protecteur voit ses livres s'ouvrir le mois même. La découverte fait un scandale, qui retombe aussi sur l'État qui a commandé.

## 7. Pour le code

- `s["peuples"][lieu]` et `habitat["peuple"]` : les neuf mesures et `colere`.
- `s["orgs"][o]["politiques"]` : les politiques en place. `politiques.bilan(s, o)` additionne leurs effets.
- `s["querelles"][technologie]` : pour, contre, principe, tension. `s["interdits"][lieu]` : techniques fermées.
- `habitat["communaute"]` : clé de `communautes.COMMUNAUTES`. `habitat["branche"]` : but et contrat.
- Nouveaux types de faits : loi, mesure, abrogation, interdiction, querelle, attentat, soulevement, emeute, purge, epidemie, exode, panique, fuite_cerveaux, renouveau, communaute, scandale. Nouvel évènement sans fait : colere.

## 8. Les armes politiques

Code : `societe/arsenal.py`. Quatre familles : nucléaires, à antimatière, relativistes, et autonomes (qui tuent sans demander). Une technique et un vendeur ne suffisent pas : il faut un **titre**. La règle est la même pour le vaisseau, un État ou une société secrète.

| Voie | Condition | Ce qu'elle laisse |
|---|---|---|
| autorisation | la confiance de l'ONU ou de son propre gouvernement | rien à cacher |
| partage | une alliance avec un État détenteur | l'allié la reprend si l'on se brouille |
| parrain | être utile à un détenteur peu regardant | un secret, et une dette |
| vol | réussir le coup | un secret, et un propriétaire qui cherche |
| programme | des années, de l'argent, la technique (États seulement) | un secret que l'on peut découvrir à temps |

- En 2155, quelques États de la Terre ont déjà des armes nucléaires.
- Des gouvernements signent des traités. Ceux qui en détenaient avant 2155 restent en règle ; les autres voient les ports des signataires se fermer et vendent moins.
- Un secret finit souvent par tomber. Chacun s'en méfie alors davantage, et le parrain perd sa réputation.
- Un détenteur connu est moins souvent pillé. Un voisin qui en a peur en veut aussi.
- La loi de désarmement les fait démonter. Une frappe reste très rare, et met son auteur au ban de tous.

Pour le code : `titres(s, qui)`, `voies(s, m, qui, regime, credit)`, `obtenir(...)`, `reveler`, `rendre`, `employer`, `ports_fermes(s, qui)`, `reactions(s, qui, regime)`. `qui` vaut `"Parole"` pour le vaisseau, et `credit` est alors la fonction qui donne sa relation à chaque organisme. L'écran `arsenaux` ne montre que ce qui est connu.
