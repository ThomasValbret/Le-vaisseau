# Le système solaire, ceux qui le veulent, et où l'on vit

Suite de [organisations et flux](organisations_et_flux.md). Version 1, 24 décembre 2026. Tout est jouable en texte, sauf la section 8.

## 1. L'idée

Le monde ne suit pas de scénario. Des gens veulent quelque chose, prennent la tête d'organismes, bâtissent, se trompent et meurent. À chaque nouvelle partie, les organismes, les gens, les petits astres, les gisements et les villes sont tirés au sort. Ensuite, le monde est permanent : rien n'est retiré.

## 2. Le système solaire

Une partie compte **96 astres**. Les 24 grands sont vrais (pesanteur, température, air, radiations, glace). Les 72 autres, astéroïdes et comètes, sont inventés.

- **Les gisements** ont une richesse réelle et une richesse **annoncée**. Personne ne connaît la première avant d'avoir creusé. Une annonce trop belle ruine celui qui y croit.
- **La plupart des astres restent déserts.** En 2255, quinze à vingt-deux sont habités. On n'ouvre un site que si quelqu'un le veut, peut le payer, et trouve comment y vivre. On n'habite ni Io ni la surface d'Europe : on y mourrait en un jour.

## 3. Les personnes

Environ 170 personnalités : politiques, capitaines d'industrie, scientifiques, militants, religieux, journalistes, figures de l'ombre.

| Ce qui les fait | Détail |
|---|---|
| **Huit valeurs**, de -100 à 100 | la vie, l'écologie, le temps long, la vérité, la liberté, le partage, le corps modifié, l'essor |
| **Cinq traits** | audace, empathie, orgueil, constance, méfiance |
| **Cinq besoins** qui se vident | reconnaissance, sécurité, pouvoir, sens, attaches |

Le besoin le plus vide, vu à travers les valeurs, donne une **direction**, parfois deux : s'enrichir, gouverner, découvrir, protéger les gens, bâtir ailleurs, préserver les mondes, émanciper les siens, révéler ce qu'on cache, transformer l'humain, garder l'humain tel quel, régler ses comptes, transmettre.

Elles agissent alors : fonder une ville, renverser un dirigeant, partir créer un organisme, bloquer un chantier, publier une preuve. Ce qu'elles vivent change leurs valeurs. Après un accident, l'un compte les morts et l'autre nie. À leur mort, les biens passent à un héritier.

## 4. Les organismes

Environ 66 modèles écrits à la main, dont une partie seulement existe dans chaque partie, plus des organismes inventés : 85 à 130 vivants à la fois.

- **La culture** reprend les huit valeurs, en plus lent. Elle vient de l'histoire de l'organisme, de son dirigeant, de ses alliés et de l'époque.
- **La conduite** est ce qu'il fait vraiment. Quand l'argent ou la paix manquent, il respecte moins la vie, l'écologie, le temps et la vérité. Mal vu, il se surveille.
- **La volonté** du moment : survivre, grandir, servir sa cause, se faire pardonner, se rassembler, dominer.

Un organisme peut naître, se diviser, en avaler un autre ou disparaître. Une ville trop différente de son propriétaire se déclare indépendante et devient un organisme.

## 5. Bâtir et posséder

Personnes et organismes possèdent mines, usines, serres, centrales, laboratoires, relais, hôpitaux, ports, chantiers navals, réserves intégrales et habitats. Ces lieux produisent les ressources des flux, s'usent, se vendent et se saisissent.

**Douze façons d'habiter**, selon l'astre : tunnel de lave, dômes, cratère polaire, cité des nuages, ville sous la glace, ville sous la brume de Titan, roche creusée, anneau tournant, station orbitale, et sur Terre plateforme marine, arcologie, ville souterraine. Les règles de vie découlent des valeurs du fondateur : l'air est gratuit ici, payant là.

## 6. Les pièces des habitats

Le catalogue est **propre aux habitats** (`societe/pieces.py`), distinct de celui du vaisseau. Une pièce sert un nombre donné d'habitants ; s'il en manque une vitale, tout s'use plus vite.

Elles contiennent des **équipements** de deux sortes :

| Sorte | Exemples | Effet |
|---|---|---|
| **Travail sur place** | haveuse à faible pesanteur, sonde de fonte, submersible stérile, nacelles de carène | les mines et les laboratoires de l'astre rendent mieux |
| **Long séjour** | grande centrifugeuse, registre des doses, ciel lumineux, cloisons sourdes, couveuses à pesanteur, lits de longue garde | la santé de ceux qui restent |

Rester use six choses : les os, la résistance aux radiations, le sommeil, le lien aux autres, l'enfance et la vieillesse. Un propriétaire riche achète toujours les outils du travail. Les équipements du long séjour demandent qu'il tienne à la vie et au temps long. Là où il n'y tient pas, on naît moins et l'on s'éloigne de lui.

## 7. Les machines

D'après *Les Germes de la Corpo*.

- **Le germe.** Une ville commence par des machines qui bâtissent sans air ni lumière, avant tout humain. Le propriétaire leur donne une consigne : décider seules (rapide, mais le site peut se taire pour toujours), s'arrêter au moindre doute, tout construire en double, ou improviser. Elles annoncent des pièces faites ; certaines sont ratées. Une équipe humaine vient ensuite réparer ce qu'elle peut. Le reste est **avoué**, ou signé conforme jusqu'à la première avarie.
- **Les sites automatiques.** Là où personne ne vit, une mine se passe d'humains. Elle a pourtant des pièces : front de taille, nid de drones, gaines, calculateurs. On y entre en scaphandre, par une trappe, ou pas du tout. Personne n'y meurt, mais une panne lente ne s'y voit pas : les rapports restent bons et plus rien n'arrive.
- **Les lieux mixtes.** Presque tous. La part confiée aux machines suit les valeurs du propriétaire et l'essor de l'IA.
- **Ceux qui refusent.** Les Humanistes, les cultes (sauf transhumanistes) et les personnes dont c'est le combat. Leurs pionniers bâtissent à la main : c'est plus lent, certains en meurent, et presque rien n'est raté.

## 8. Voir tout cela

| Commande | Montre |
|---|---|
| `astres [LIEU]`, `astre NOM` | gisements annoncés, habitats, installations et leurs pièces, sites en cours d'aménagement |
| `habitats [LIEU]`, `habitat NOM` | propriétaire, règles, santé, part des machines, pièces et équipements |
| `personnalites [LIEU]`, `personnalite NOM` | directions, idées, vécu, biens |
| `organisation NOM` | dirigeant, ce qui y est respecté ou non, volonté, biens |

Sans vaisseau : `python3 -m societe 7 40 habitats Mars`.

**Pas encore là :** accoster dans un habitat, y visiter les pièces, travailler pour une personnalité, et une carte graphique. Les fiches montrent l'état réel des lieux, alors que le bord ne devrait en connaître que ce qu'on lui en a dit.

## 9. Pour les développeurs

- `systeme.py` : astres, fixes pour une graine. `ames.py` : valeurs, directions, cultures. `volontes.py` : ce que chacun fait. `habitats.py` : bâtir, germes, vie des lieux. `pieces.py` : pièces et équipements.
- Des organismes naissent et disparaissent : lire `catalogue.org(s, id)` et `catalogue.au(s, lieu)`. `ORGS` est la liste écrite à la main, dont seuls ceux de `TOUJOURS` existent dans toutes les parties.
- Pour accoster : `habitats.escales(s)` et `habitats.trajet(s, a, b, mois)`.
- Le même numéro de partie donne le même monde à chaque lancement : ne jamais parcourir un `set` pour tirer au sort.
