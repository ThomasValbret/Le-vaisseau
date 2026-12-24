# Organisations et flux

Complète [le monde autour du vaisseau](monde.md). Version 1, 24 décembre 2026. Tout ce qui suit est jouable, sauf la section 6.

Le système solaire est occupé par une centaine d'organisations inventées, surtout sur Terre. Elles changent à chaque partie et ont une volonté propre : voir [système et volontés](systeme_et_volontes.md). Entre elles circulent des ressources, des humains et des informations.

## 1. L'idée

> Les ressources font voyager des gens. Les gens servent de témoins. Les témoins rendent l'information fiable. Sans information fiable, il n'y a ni contrat, ni secours, ni technique.

La valeur de l'humain ne vient donc pas d'une règle à part : elle se voit dans ces flux.

## 2. Les organisations

Le tableau donne les 66 organisations écrites à la main. Chaque partie en garde une partie, et en invente d'autres.

| Lieu | Nombre | Qui |
|---|---|---|
| **Terre** | 37 | l'Union atlantique, la Fédération du golfe de Guinée, le Concert de l'Est, la Confédération de l'Indus au Gange, l'Alliance andine, la Ligue du Sahel, le Conseil arctique, les Nations insulaires, le Pacte du Levant, le Bureau des garants, l'Office mondial des vivres, l'Agence des épidémies, le Haut-Office des déplacés, Hélion, Semence et Fils, Asclépios, Miroir, Tessel, les Chantiers du Ponant, la Banque de compensation, la Mutuelle des équipages, Mains nues, Sources ouvertes, les Veilleurs, le Front des océans, Équipages sans pavillon, l'Institut de Nairobi, le Collège du Léman, l'Atelier de Kyoto, la Société Proxima, le Fil, la Gazette des témoins, le Canal du peuple, la Fraternité des ports, l'Église des Semblables, la Voie de l'Ascension, Écho |
| **Lune** | 7 | l'Autorité des orbites, la Régie de la Lune, Port-Libre, la Ligue des quais, les Fonderies de Régolithe, l'Observatoire de Copernic, les Marées |
| **Vénus** | 5 | l'Assemblée des nuages, Haut Ciel, l'École d'Ishtar, Azote et Acides, la Radio du vent |
| **Mars** | 8 | les Premiers-Nés, la Concorde martienne, la Compagnie de Tharsis, les Serres de Hellas, l'Université d'Arsia, Rouille, Sol 1, la Poussière |
| **Ceinture** | 6 | la Table des stations, l'Ordre de Cérès, les Mines de Cérès, la Coopérative des glaciers, les Familles de Pallas, la Dérive |
| **Confins** | 3 | la Station de Callisto, Titan Hydrocarbures, l'Ermitage du Silence |

Les Confins (Jupiter et Saturne) n'ont ni faction ni port : on ne peut pas encore y aller.

Chaque organisation a un **genre** (État, parti, corporation, banque, ONG, laboratoire, média, syndicat, culte, réseau clandestin, organisme de l'ONU), un **camp**, une **influence**, une **franchise** et une **caisse**. Deux organisations ont une **entente**, de -100 à 100. Elle vient de leurs idées, de leurs métiers et de l'hostilité entre leurs factions, puis de leurs actes.

**La politique.** Les camps sont les huit de l'[arbre des technologies](technologies.md). Une découverte qui donne raison à un camp renforce ses organisations.

- Sur Terre, les États se disputent la présidence du Conseil. Ailleurs, les partis se disputent la majorité, et la Régie concourt aussi sur la Lune.
- On vote tous les quatre ans, et aussitôt après la chute d'un gouvernement.
- Un changement de majorité modifie l'hostilité. Les Autonomistes s'éloignent de l'ONU, les Fédéralistes s'en rapprochent.

**Leurs actes.** Les ONG, les agences et les banques secourent. Les syndicats font grève quand le soutien s'effondre. Les organisations peu franches lancent des rumeurs contre leurs ennemis. Les plus honnêtes les démentent, si des gens font le voyage pour vérifier.

## 3. La fiabilité

Entre deux organisations, on multiplie :

| Facteur | Effet |
|---|---|
| **Relation** | de 0,25 entre ennemis à 1 entre alliés |
| **Distance** | 1 au même endroit, environ 0,8 entre la Terre et Mars, 0,55 vers les Confins. Elle suit les orbites. |
| **Témoins** | de 0,7 à 1, selon le nombre de gens qui voyagent entre les deux lieux |
| **Franchise** | de 0,6 à 1, selon celui qui parle |
| **Tension Vérité** | l'époque peut retirer jusqu'à un quart |
| **Saturation** | jusqu'à 18 % de moins quand les réseaux débordent : voir [l'information](information.md) |

Une nouvelle passe d'une organisation à l'autre pendant un an. À chaque relais, elle perd de la fiabilité et peut se **déformer** : grossie d'abord, niée ensuite. Elle peut se perdre, ou être **tue** par ceux qu'elle embarrasse. Parfois quelqu'un fait le voyage pour la porter : c'est plus lent et plus sûr. Deux sources concordantes se renforcent.

Dans les essais, environ une organisation sur cinq n'a toujours rien appris après onze mois. Un quart à un tiers des versions en circulation sont déformées.

## 4. Les trois flux

**Ressources.** Huit ressources : métaux, eau, pièces, azote, vivres, médicaments, énergie, carburant. Un acheteur commande peu à un vendeur qu'il ne croit pas. Un embargo arrête la livraison, sauf la contrebande. Une grève divise les chargements par deux. Une pénurie durable use les réserves de la faction.

**Humains.** On voyage pour le travail, les études, la foi ou l'exil. Un voyageur sur cinquante reste. Hors de la Terre, la population suit la place dans les habitats et leur santé.

**Informations.** Politiques, humanitaires, militaires, marchandes et techniques.

- **Les secours** ne partent que si l'appel arrive avec au moins 35 % de fiabilité. S'il est grossi, on envoie trop.
- **Les techniques** n'arrivent dans un port que si une organisation du lieu en a une description assez exacte : 29 % pour le premier palier, 65 % pour le cinquième. Les laboratoires partagent, les corporations gardent, les réseaux clandestins volent. Cela remplace l'ancien délai fixe, avec des durées moyennes proches mais beaucoup plus variables.

## 5. À bord

La Parole écoute comme les autres. À quai, elle apprend ce que sait le port ; en route, elle n'a que la radio. **Une nouvelle s'affiche avec sa fiabilité, jamais avec la mention « faux ».**

| Commande | Montre |
|---|---|
| `nouvelles` | ce que l'on a entendu, de qui, avec quelle fiabilité |
| `flux` | fiabilité, délai et témoins depuis chaque lieu ; cargaisons, pénuries, voyages |
| `organisations [LIEU]` | qui compte, et qui gouverne |
| `organisation NOM` | but, camp, alliés, ennemis |
| `monde`, `pourquoi N` | seulement les faits connus du bord ; les causes demandent une source assez sûre |

**La parole du capitaine.** Quand vous livrez une nouvelle, tout le port la croit à 95 %, qu'elle soit vraie ou non, et la répète. Un mensonge de La Parole voyage donc mieux que n'importe quelle rumeur.

Sans vaisseau, `python3 -m societe 7 5 chronique Mars` montre côte à côte ce qui s'est passé et ce que Mars en a entendu.

## 6. Limites et suite

- Les organisations ne proposent pas encore de contrats au capitaine et ne jugent pas ses actes une par une.
- Les pénuries ne changent pas encore les prix des ports ; `societe.reseau.tension` est prête pour cela.
- Le tableau de `monde` donne encore les chiffres exacts des factions.

## 7. Pour les développeurs

`chantier/histoire.py` garde seul l'état des cinq factions. `societe/` le lit, puis agit par `H.modifier` et `H.ajouter`. Son propre état est un dictionnaire, sauvegardé sous la clé `societe`. `technologies/monde.py` interroge `acces` quand il est branché, et garde l'ancien délai sinon.
