# Le vaisseau : règles du jeu

Version 0.5, 24 décembre 2026. Ce sont des propositions à discuter ; rien n'est encore codé.

En 2155, vous commandez un vaisseau et son équipage. La partie suit cet équipage, et lui seul. Les machines savent fabriquer n'importe quelle nouvelle, image ou voix. Ce qu'un humain a vu lui-même, et accepte de répéter devant vous, est donc devenu rare et cher. Vous gardez le vaisseau en état, vous gagnez de quoi le faire évoluer, et vous décidez qui croire.

**« Jeu double » veut dire deux jeux en un :**

- **le mode Vaisseau**, une gestion à la *Dwarf Fortress*, à l'heure ;
- **le mode Combat**, à la minute, avec le même vaisseau et le même équipage (section 5).

Le **double jeu**, au sens de mentir ou trahir, est permis sans être obligatoire. Une partie peut se dérouler sans aucun traître (section 6).

**Origine des règles.** Chaque section indique ce qui vient du moteur [nimGen_pyGen](https://github.com/ThomasValbret/nimGen_pyGen) :

- **Repris** : la règle existe et sert telle quelle.
- **À adapter** : la base existe, mais elle ne suffit pas.
- **À créer** : rien n'existe.

Les besoins, les soins et les choix viennent de `worldfit/game_core.py` ; les observations, déclarations et enquêtes de `worldfit/social_life.py`. Ces deux modes ne tournent pas encore ensemble : le second remplace le libre choix des actes par des routines et refuse les ordres. Les réunir est le premier travail technique.

## 1. Déroulement

En mode Vaisseau, le temps avance par heures. Le joueur donne des ordres et des priorités ; les membres d'équipage décident ensuite de leurs actes selon leurs besoins, leurs liens et leur devoir. Un ordre peut échouer si la personne n'est pas en état ou pas sur place.

La partie s'arrête quand plus personne ne peut piloter le vaisseau. Il n'y a pas de victoire imposée.

*Repris : pas d'une heure, ordres (`assign`), choix pondéré des actes, même graine et mêmes ordres donnant la même partie. À adapter : dans le moteur, un ordre faisable est toujours suivi ; le refus d'obéir est à créer.*

## 2. Modules

Le vaisseau est un ensemble de modules reliés par des portes et des réseaux (énergie, air, eau, données).

| Module | Sert à | S'il tombe |
|---|---|---|
| Passerelle | piloter, commander | ordres retardés |
| Réacteur | fournir l'énergie | il faut choisir quoi alimenter |
| Survie | air, eau, température | l'équipage s'affaiblit |
| Propulsion | manœuvrer, fuir | trajectoire subie |
| Radiateurs | évacuer la chaleur | armes et réacteur bridés |
| Capteurs et transmissions | voir, parler, brouiller | on décide sans savoir |
| IA de bord | conseiller, calculer (section 5) | tout repose sur l'équipage |
| Infirmerie | soigner | les blessures durent |
| Atelier | réparer, fabriquer | les dégâts s'accumulent |
| Quartiers | dormir, se retrouver | fatigue et tensions |
| Soute | cargaison, réserves | moins de commerce |

Chaque module a un **état** (0 à 1000), une **consommation**, une **chaleur** produite et des **postes** à tenir. Son rendement est celui de son facteur le plus faible : état, énergie reçue ou compétence de l'opérateur.

*Repris : lieux ayant leur propre pression, oxygène, température et bruit ; stocks où rien n'apparaît ni ne disparaît sans trace ; règle du facteur le plus faible. À créer : modules, réseaux, chaleur, pannes et réparations.*

## 3. Équipage

**Besoins.** Boire, manger, dormir. Un besoin non satisfait pèse sur les décisions, puis abîme le corps.

**Efficacité.** Une personne vaut sa compétence multipliée par sa capacité du moment, limitée par le pire de ces éléments : blessures, fatigue, eau, oxygène. Le stress réduit l'attention et l'apprentissage, et rallonge la réflexion.

**Attentes.** Chacun attend quelque chose du bord : une paie, du repos, de la sécurité, la vérité, une escale, un proche à protéger. Une promesse du capitaine est datée. Tenue, elle renforce la confiance ; rompue, elle l'abîme. Les attentes déçues mènent, dans l'ordre, à la plainte, au travail bâclé, au refus, puis au départ ou à la mutinerie.

**Liens et histoires.** Les gestes quotidiens (réparer, cultiver, composer les quarts) créent des liens, et ces liens créent des événements, même sans menace extérieure. Voir [Équipage et histoires](equipage_et_histoires.md).

*Repris : besoins, fatigue, stress, compétences, relations dirigées, promesses, vol. À adapter : le moteur calcule la compétence et la capacité séparément ; aujourd'hui, ni la fatigue ni le stress ne réduisent la qualité du travail. À créer : attentes, refus, départ, mutinerie.*

## 4. Dégâts

**Matériels.** Un impact touche un module précis. Il peut percer la coque, couper un réseau, déclencher un incendie ou détruire un équipement. Réparer demande une personne, du temps et des pièces.

**Organiques.** Une blessure a un endroit, une gravité et une évolution : saignement, brûlure, fracture, infection. Soigner demande un soignant présent, du temps et des doses. Un patient conscient peut refuser.

**Les deux se répondent.** Une brèche vide le module de son air ; fermer la porte sauve le vaisseau et condamne peut-être ceux qui restent derrière.

*Repris : infection, contagion, soins, doses, refus de soin, mort et deuil des proches. À adapter : le corps n'a qu'une intégrité globale et quelques fonctions d'organes, sans plaie localisée ; dans le vide total, un habitant du moteur survit 138 heures, il faut une règle d'asphyxie en minutes. À créer : tous les dégâts matériels.*

## 5. Combat

**Un seul vaisseau, deux modes.** Le combat n'a aucune statistique propre : il lit l'état réel du mode Vaisseau et y écrit ses conséquences.

| Dans le mode Vaisseau | En combat |
|---|---|
| radiateur mal réparé | moins de tirs avant la surchauffe |
| missiles vendus ou non payés | salves plus maigres |
| artilleuse épuisée | réaction plus lente |
| deux officiers en conflit | ordres transmis avec retard |
| capteur piraté à l'escale | faux contact à l'écran |

Au retour, les brèches, les blessés, les morts, les stocks vides et les rancunes restent.

**L'esprit : une bataille navale dans l'espace**, à la manière des romans *Honor Harrington*, dont on ne reprend que la tactique. La poursuite dure des heures, les échanges de tirs quelques minutes. On gagne surtout par la position, la préparation et le sang-froid.

1. **Approcher.** Un vaisseau garde son élan : freiner prend autant de temps qu'accélérer. Le cap choisi tôt décide de qui pourra tirer, et de qui pourra encore fuir.
2. **Identifier.** Les signaux mettent du temps à arriver. On voit l'ennemi là où il était, et il peut se faire passer pour un autre.
3. **Tirer par salves.** Les missiles portent loin mais sont comptés. Une salve doit être assez dense pour saturer la défense adverse. À courte portée, les armes à énergie sont dévastatrices pour les deux camps.
4. **Se défendre par couches.** Brouillage, puis leurres, puis antimissiles, puis tir rapproché. Tourner le vaisseau choisit le flanc exposé.
5. **Encaisser.** Pas de barre de vie : un impact touche un module et ceux qui s'y trouvent. Le capitaine arbitre entre réparer, soigner et continuer à tirer.
6. **Rompre ou se rendre.** Fuir, négocier et se rendre sont de vraies issues, avec des suites diplomatiques.

Le temps passe à la minute et s'arrête à chaque décision.

**Technologie : une science crédible, un peu élargie.** Les lois physiques connues tiennent toujours ; seule l'ingénierie a progressé. Pas de gravité artificielle, de bouclier gravitique ni de vitesse supérieure à la lumière. Trois limites pèsent sur tout : la masse à éjecter pour accélérer, l'énergie disponible, la chaleur à évacuer. L'accélération est aussi bornée par ce que les corps supportent.

| Équipement | Protège ou agit contre | Ne peut rien contre | Coût |
|---|---|---|---|
| Bouclier magnétique | plasma, faisceaux de particules chargées, une partie des radiations | lasers, missiles, débris neutres | énergie, chaleur, gêne pour les capteurs |
| Blindage | débris, éclats, un peu les lasers | impact direct à grande vitesse | masse |
| Antimissiles et tir rapproché | missiles | lasers | munitions, chaleur |
| Leurres et brouillage | capteurs ennemis | un observateur assez proche | énergie, stock |

Le bouclier magnétique est donc une couche de défense parmi d'autres, pas une bulle qui arrête tout.

**Assistance IA, selon l'IA.** L'aide reçue dépend de l'IA installée à bord. C'est un module : elle s'achète, s'use, se pirate et a une origine. Quatre traits la décrivent :

- **compétence** : qualité de ses calculs de tir, de trajectoire et d'identification ;
- **franchise** : elle annonce ses doutes, ou les cache ;
- **autonomie** : elle conseille, exécute sur ordre, ou agit seule ;
- **loyauté** : envers le capitaine, son fabricant ou une faction.

| Exemple d'IA | Apporte | Risque |
|---|---|---|
| Ancienne militaire | excellentes salves | pousse à l'affrontement |
| Civile de fret | navigation, économies | faible au tir, préfère fuir |
| Offerte par une faction | très complète | sert aussi les intérêts du donateur |
| Aucune | rien à pirater | tout repose sur l'équipage |

L'IA propose, avec sa confiance affichée. L'équipage peut la contredire, et le capitaine tranche. Lui déléguer fait gagner du temps, mais expose à ses erreurs et à son piratage.

**L'écran de combat : des tableaux et des commandes.** Le joueur lit des tableaux mis en forme et tape ses ordres, ou les choisit dans une liste. Il n'y a rien à viser à la main.

```
T+14 min                                      IA : ancienne militaire
CONTACT  CAP  DISTANCE (km)     VITESSE   IDENTITÉ         CONFIANCE
C1       042  8 000 à 11 000    approche  cargo civil ?    IA 80 %
C2       047  inconnue          ?         leurre ?         IA 35 %

MODULE       ÉTAT   CHALEUR   POSTE              NOTE
Radiateur 2  40 %   haute     Marek (épuisé)     surchauffe dans 9 min
Missiles     90 %   basse     Ines               12 restants

Ines : « C1 est trop chaud pour un cargo. »
IA   : salve de 6 sur C1 dès la portée, dans 22 min
> salve C1 6     > virer 120     > appeler C1     > accepter IA
```

**La technologie décide de ce que les tableaux contiennent, l'IA de ce qu'elle en fait :**

| À bord | Ce que le joueur voit |
|---|---|
| Vieux capteurs, pas d'IA | des mesures brutes et des cases vides ; il calcule et recoupe lui-même |
| Bons capteurs, pas d'IA | des mesures précises, sans conseil |
| Vieux capteurs, bonne IA | des estimations plausibles, parfois trop sûres d'elles |
| Bons capteurs, bonne IA | des prévisions, un tri des menaces et des ordres prêts à valider |

Une IA peu franche peut taire un doute, et une IA piratée peut fausser une case. Le joueur peut toujours demander la mesure brute.

*À créer entièrement : mouvement, armes, IA de bord et passage de l'heure à la minute. Repris : l'état des personnes que le combat lira.*

## 6. Information et guerre électronique

Le jeu sépare trois choses :

- **le fait** : ce qui s'est passé, que le joueur ne voit jamais directement ;
- **la déclaration** : ce que quelqu'un en dit, vrai ou faux ;
- **la croyance** : ce qu'une personne en retient, selon sa confiance dans la source.

Toute information affichée porte sa source et sa date. L'écran montre ce que le bord croit, pas la vérité.

**Le double jeu est possible, et il a des raisons.** Aucune partie n'impose un traître, et personne ne trahit au hasard. Un mensonge ou une trahison exige trois choses, enregistrées avant l'acte :

- **un mobile** : dette, peur, proche menacé, promesse rompue, conviction, ambition ou loyauté plus ancienne ;
- **une occasion** : un accès, un moment, un interlocuteur ;
- **un calcul** : ce que la personne pense gagner ou protéger vaut plus que le risque et que ses liens à bord.

Supprimer le mobile peut empêcher l'acte : payer la dette, tenir la promesse, mettre le proche à l'abri. Tout acte laisse au moins un indice trouvable, et le joueur peut comprendre après coup pourquoi c'est arrivé. Un indice n'est pas une preuve : un innocent peut avoir un mobile.

Les factions suivent la même règle avec leurs intérêts. Le capitaine aussi peut jouer double jeu : promettre à deux camps, cacher un danger à l'équipage. Ceux qui le découvrent en tiennent compte.

**Attaquer l'information.** Brouiller cache, leurrer invente, usurper fait parler un faux interlocuteur, pirater modifie ce qu'affichent vos instruments. Se défendre, c'est recouper, couper une liaison ou envoyer quelqu'un voir.

**La valeur de l'humain.** Un témoin direct vaut plus qu'un message, quel que soit le nombre de copies de ce message. Le témoignage s'achète, se protège et se perd avec la personne. Un témoin peut aussi mentir, se tromper ou être acheté.

*Repris : causes enregistrées pour chaque événement, choix pesant gains, liens et risques ; observations avec source, date et fiabilité ; témoins ; questions et enquêtes ; identité prétendue. À adapter : le mensonge n'existe que pour cacher une liaison, il faut l'étendre à tout sujet ; répéter un message finit par convaincre (croyance de 529 après un envoi, 791 après dix, sur 1000) ; il faudra remonter à la source d'origine pour ne la compter qu'une fois. À créer : mobiles, indices, capteurs, brouillage, leurres, piratage.*

## 7. Commerce et diplomatie

On gagne sa vie en transportant du fret, des passagers et des **témoignages**. Les prix dépendent de ce que chaque escale croit manquer : une fausse pénurie rapporte, jusqu'à ce qu'elle soit découverte.

Chaque faction garde la mémoire de vos actes, ou de ce qu'on lui en a rapporté. Elle peut ouvrir un port, un crédit, une technologie, ou les fermer.

Les lieux sont la Terre, la Lune, Vénus, Mars et la Ceinture, avec Proxima du Centaure à l'horizon. Leur politique évolue de façon procédurale : voir [Le monde autour du vaisseau](monde.md).

**Évoluer.** Le vaisseau, l'équipage, l'IA et le monde changent au fil de la partie, et les missions avec eux. Voir [Évolution](evolution.md).

**Faire évoluer le vaisseau.** Un module s'obtient par achat, récupération, alliance ou dette. Il prend de la place, de l'énergie et des postes. Accepter celui d'une faction, c'est aussi accepter ses techniciens, ses conditions ou ses portes dérobées.

*Repris : monnaie, transferts, prêts, contrats d'embauche, institution avec succession et légitimité. À créer : escales, marchés, factions, réputation, installation de modules.*

## 8. Choix ouverts

1. **Proxima** : proposition, un horizon qu'on n'atteint pas, mais qui divise les factions et l'équipage.
2. **Fin de partie** : proposition, l'aventure d'un équipage dure quelques années de jeu ; 2255 reste la date vers laquelle le monde tend.
3. **Taille de l'équipage** : proposition, 8 personnes au départ et 30 au plus.
4. **Autorité** : proposition, le joueur incarne le capitaine, qui peut être trompé, blessé ou destitué.
5. **Mort** : proposition, définitive, sans retour à une sauvegarde antérieure.
6. **Technique** : proposition, partir du moteur Python existant et n'envisager Nim que si la vitesse l'exige.
7. **Corps modifiés** : proposition, possibles pour tous, mais une mémoire assistée affaiblit la valeur du témoignage.
8. **IA** : proposition, le jeu ne tranche jamais si elle est une personne.

## Premier prototype proposé

Quatre modules, quatre personnes, une IA, un membre d'équipage qui peut avoir une raison de mentir et une seule rencontre hostile. Le test : les gestes quotidiens sont agréables à répéter, une négligence en mode Vaisseau doit se payer en combat, et une blessure en combat doit peser au retour.
