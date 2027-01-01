# L'arbre des technologies

L’arbre répartit les technologies nommées et génériques en 35 branches et 6 paliers. Certaines génériques améliorent les moteurs et les réservoirs. La taille du catalogue n’a pas de maximum. Le code est dans [`technologies/`](../technologies), sans dépendance.

```
python3 -m technologies 7                 # résumé de la partie n° 7
python3 -m technologies 7 fiche titane    # une technologie en détail
python3 -m technologies 7 depart          # ce qui existe au départ et ce qui reste à découvrir
python3 -m technologies 7 siecle          # la chronique du monde, de 2156 à 2256
python3 -m technologies page dossier      # la page pour parcourir l'arbre
python3 -m unittest                       # les tests
```

« File de technologie » a été compris dans les deux sens : un arbre où certaines choses ne se découvrent pas avant d'autres, et une file d'attente de recherche à bord.

## La recherche par domaines

Les 35 branches sont les domaines que l'on finance. Elles se rangent en sept filières (`catalogue.FILIERES`) : énergie et propulsion, matière et industrie, vivant, vie dans l'espace, information et machines, guerre, société. Ce qu'une technologie heurte en éthique est donné par `principes.heurts`. Qui finance, et avec quels scrupules, est décidé par `societe/`.

## Les découvertes sous conditions

48 technologies ne se découvrent que là où l'on a certaines ressources, des lois assez permissives en bioéthique, en technoéthique ou sur l'IA, ou plusieurs de ces choses à la fois : il y en a trois ou davantage pour chacune des quinze combinaisons. Elles sont dans [`conditions.cfg`](../technologies/conditions.cfg). Une technologie déjà inventée n'exige plus rien. Les cadres de chaque lieu sont dans [`conditions.py`](../technologies/conditions.py) ; la société peut y mettre les siens avec `Monde.cadre(lieu)`.

## Ce qui est fixe, ce qui est tiré

Les prérequis écrits ne bougent jamais. La graine de la partie décide du reste :

- laquelle des voies possibles mène à une technologie, et parfois un détour en plus ;
- ce qui aide la recherche, et combien d'heures elle demande ;
- les **impasses** (19 à 31 pistes selon la partie), que l'on ne reconnaît qu'en ayant payé 40 % de l'étude ; l'échec éclaire une piste voisine ;
- les technologies **fermées**, qu'aucun chemin n'atteint dans ce monde ;
- ce que le monde sait déjà au départ, soit environ 620 technologies (tout ce qui est acquis ou courant, et 40 % du récent ; rien au-delà), avec des trous différents dans l'armement, la défense, la guerre électronique et les drones ;
- où chacune est née : surtout sur Terre (50 %), puis Mars (25 %), la Lune et la Ceinture (10 % chacune) et Vénus (5 %). Ce qui est acquis ou courant s'est répandu partout, le récent n'est encore que dans son port d'origine ;
- la filière de la première nef interstellaire ;
- la façon dont les branches cachées se révèlent.

La même graine redonne toujours la même partie.

## Découverte progressive

Treize branches sont ouvertes à la prise de commandement : énergie, propulsion, chaleur, matériaux, structure, fabrication, survie, médecine, équipage, capteurs, transmissions, calcul, commerce. Dans ces branches, le bord ne connaît de nom que huit nouveautés au départ.

Les vingt-deux autres sont cachées. Chacune se révèle de deux façons : en comprenant l'une des deux technologies tirées pour elle, ou par un fait de jeu.

| Fait de jeu | Branches révélées |
|---|---|
| `sortie` | sorties dans le vide |
| `message_douteux` | cryptographie, témoignage |
| `chantier` | robotique |
| `ia_rencontree` | intelligence artificielle |
| `escale_mars` | agronomie |
| `escale_ceinture` | extraction, géologie |
| `personnalite` | diplomatie |
| `crise_politique` | sciences sociales |
| `epave` | appontage et abordage |
| `attaque` | défense, armement, guerre électronique |
| `laboratoire` | physique |
| `epidemie` | génétique |
| `amputation` | corps modifiés |
| `colons` | colonies |
| `drone_croise` | drones |
| `piratage_subi` | équipe rouge |
| `escorte_nef` | voie interstellaire |

On apprend ensuite de nouveaux noms en comprenant une technologie (ses suites) et à chaque escale.

## À bord

Une technologie est inconnue, **utilisée** (achetée, on ne sait pas la réparer), **comprise** ou **maîtrisée** (on peut l'enseigner). Utilisée seulement, elle donne la moitié de ses avantages et tous ses défauts. Si la seule personne qui la comprenait s'en va, elle redevient utilisée.

Chercher ce que le monde ignore encore coûte cinq fois plus cher.

Aucun effet à bord sans installation :

| Type | Ce que c'est | En voyage |
|---|---|---|
| `logiciel` | mise à jour informatique | oui |
| `reglage` | petite intervention physique | oui |
| `equipage` | formation ou acte médical | oui |
| `equipement` | arme, réacteur, système à poser ou à remplacer | au chantier |
| `reseau` | circuit qui traverse le vaisseau | au chantier |
| `carlingue` | refonte de la carlingue | au chantier |
| `monde` | rien à poser, l'effet vient des ports | sans objet |

Les technologies qui remplacent des humains par des machines retirent de l'autorité, du témoignage ou de la résistance au piratage : c'est la raison d'être d'un vaisseau habité.

Ce que chaque technologie permet de poser, de fabriquer ou d'engager est dans [Objets et drones](objets.md).

## Dans le monde

Le monde cherche de son côté. Une découverte se vend d'abord là où elle est née, puis se diffuse, et met trois ans à produire tous ses effets sur les six tensions, la colonisation, la démographie, les coûts, la santé, les inégalités, la surveillance, les conflits et l'écologie. Huit camps politiques en sont renforcés ou affaiblis.

La politique, les finances, l'éducation et les idées pressent ou freinent chaque recherche par `Monde.elan(id)`, et décident du lieu où elle aboutit par `Monde.berceau(id, hasard)`. `societe/` remplit ces deux crochets. Rien ne remplace un prérequis.

## Les technologies qui divisent

`technologies/principes.py` décrit dix-sept principes, comme la non-violence, le refus du sang reçu ou « ni maître ni capitale ». Une technologie peut heurter plusieurs d'entre eux, avec une force de 1 (gêne), 2 (opposition) ou 3 (conflit presque à chaque fois). Une communauté tient à une liste de principes, et n'emploie pas ce qui les heurte à 2 ou plus.

| Appel | Rend |
|---|---|
| `heurts(id)` | `{principe: force}` |
| `conflictuelles()` | les technologies de force 3 |
| `chance_conflit(id, principes)` | chances sur cent d'un conflit : 5, 35 ou 95 |
| `accepte(principes, id)` | la communauté l'emploierait-elle ? |
| `objets_refuses(principes)` | les objets qu'elle n'aura pas |

La liste est dans `donnees/principes.cfg`. Les forces sont des choix de jeu.

## Les nefs

Sur les 30 parties vérifiées, la première nef part en 2157 à 10 % de la lumière au moins, plus vite si le tirage de départ l'aide, et arrive à Alpha du Centaure entre 2193 et 2204. Le système solaire l'apprend 4,3 ans plus tard. Les nefs à 50 % partent seulement ensuite, vers des étoiles à 6,5 à 10,4 années-lumière d'Alpha du Centaure. Viennent 80, 90, puis 99 % en fin d'arbre. Selon la partie, les 99 % viennent d'une annihilation dirigée, d'un faisceau de particules, d'un chapelet de projectiles ou d'une fusée photonique.

Sur ces 30 parties, les premières nefs à 50 % partent entre 2206 et 2231. En un siècle, le monde trouve seul les 99 % dans 27 parties sur 30 ; dans les autres, il faut que quelqu'un l'aide.

## Ajouter une technologie

Une ligne dans `technologies/donnees/`, dans le fichier de sa branche :

```
identifiant | nom | palier | prérequis | vaisseau [effets] | civilisation [effets]
```

- palier de 0 à 5, suivi de `?` si la piste peut être une impasse ;
- prérequis `a, b/c, !d` : a, et b ou c selon la partie, et jamais à bord avec d ;
- effets `[poussee+30 discretion-15]`, dont la liste est dans `catalogue.py`.

L'installation vient de `installations.cfg`. Le [générateur](../technologies/generiques.py) crée chaque rang déclaré par une série, avec son identifiant et ses prérequis. Les génériques ajoutées après le catalogue historique ont leur propre tirage par graine et par identifiant. Elles sont à découvrir en jeu, y compris dans une partie reprise. Ainsi, l’ajout de rangs préserve les pistes, les durées de recherche et les connaissances initiales reconstruites pour les génériques historiques.

**Améliorer un objet.** Le nombre d’améliorations applicables à un objet n’a pas de plafond. Chaque amélioration agit sur les propriétés concernées. Par exemple, une technologie qui renforce un matériau améliore aussi la résistance des objets fabriqués dans ce matériau. Le [calcul actuel des versions](../objets/catalogue.py) compte au plus cinq aides connues par objet, y compris les technologies nommées. La suppression de ce plafond technique relève aussi d’OW-010.

**Améliorer un moteur.** Les mécanismes propres à chaque propulsion sont dans `mecanismes.cfg` : réflecteurs ioniques, puis réflecteurs ioniques améliorés, puis de troisième génération. Chaque moteur en a plusieurs, sur des caractéristiques différentes, et chaque rang demande une technologie liée, souvent d'une autre branche. Des technologies écrites une par une agissent sur les mêmes caractéristiques, par exemple `[moteur_ionique.duree+16]` : il y a donc toujours plus d'une façon de progresser.

| Caractéristique | Sens |
|---|---|
| `poussee` | force |
| `ejection` | vitesse du jet, donc moins de carburant pour le même élan |
| `duree` | temps de poussée sans arrêt |
| `allumage` | temps pour allumer ou couper, à réduire |
| `lateral` | poussée de côté, pour les tuyères de translation |
| `tonnes` | carburant contenu dans un réservoir |
| `masse` | poids de la pièce, quelle qu'elle soit : `coque.masse`, `radiateur.masse`… |

**De quel moteur vient chaque moteur**, et d'où viennent les chiffres : [la filière de propulsion](filiere-propulsion.md).

Quand une propulsion est une impasse dans la partie, ses améliorations le sont aussi.

## Sources et conventions

- Idées reprises de nimGen_pyGen, y compris non retenues là-bas : la page « 35i, Arbre technologique 2026-2226 » (prérequis stricts ou souples, accélérateurs, opposants, impasses, savoir perdu avec son porteur, diffusion) et la génération procédurale de nœuds, qui y avait été écartée.
- Étoiles proches et planètes connues : [List of nearest exoplanets](https://en.wikipedia.org/wiki/List_of_nearest_exoplanets). Les distances depuis Alpha du Centaure sont calculées à partir des positions des étoiles.
- Tous les pourcentages, durées et chances de découverte sont des conventions de jeu, à régler en jouant.
