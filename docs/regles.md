# Le vaisseau : règles du jeu

Version 0.5, 24 décembre 2026. Ce sont des propositions à discuter ; rien n'est encore codé.

En 2156, vous commandez un vaisseau et son équipage. La partie suit cet équipage, et lui seul. Les machines savent fabriquer n'importe quelle nouvelle, image ou voix. Ce qu'un humain a vu lui-même, et accepte de répéter devant vous, est donc devenu rare et cher. Vous gardez le vaisseau en état, vous gagnez de quoi le faire évoluer, et vous décidez qui croire.

**Pourquoi un vaisseau habité ?** La plupart des vaisseaux sont des drones. Ils supportent des accélérations qui tueraient un humain et réagissent bien plus vite. Un équipage apporte deux choses qu'ils n'ont pas : une **autorité**, que l'on reconnaît et qui répond de ses actes, et un bord qui **ne peut pas être entièrement piraté**, car quelqu'un peut couper les réseaux et prendre les commandes. Le vaisseau emploie lui-même des drones. La guerre spatiale reste rare au début.

**« Jeu double » veut dire deux jeux en un :**

- **le mode Vaisseau**, une gestion à la *Dwarf Fortress*, à l'heure ;
- **le mode Combat**, à la minute, avec le même vaisseau et le même équipage (section 5).

Le **double jeu**, au sens de mentir ou trahir, est permis sans être obligatoire. Une partie peut se dérouler sans aucun traître (section 6).

## Décision en vigueur · X-D35 · 2 janvier 2027

Cette précision du responsable prévaut sur toute consigne antérieure contraire. Une possibilité légitime doit survivre sous une forme équivalente ou plus riche. L’ancien bouton, le menu, le test ou le code ne définissent pas cette possibilité. Accoster implique une approche et un accès possibles. Un règlement exige les actes réellement accomplis. Un équipier peut effectuer seul les gestes ordinaires permis par ses moyens et son environnement.

Un seul monde persistant, une horloge et un contrôleur par partie. Missions, dialogues, absence du capitaine et changements de vue laissent les autres acteurs évoluer. Aucune clôture générale imposée. L’affichage, le stockage, les tests et la granularité ne créent aucune borne de durée, de distance, de population ou de recherche. Préserver les identités, les connaissances, les ressources, les trajectoires, les technologies, la géométrie et les occupants.

Un lanceur donne accès à la même passerelle dans le navigateur ou dans une fenêtre Qt WebEngine. Chaque vue respecte ce que le personnage peut connaître. Les commandes et la délégation restent communes aux deux hôtes. Voir [le contrat de présentation](clients-graphiques.md).

## 1. Déroulement

En mode Vaisseau, le temps avance par heures. Le joueur donne des ordres et des priorités ; les membres d'équipage décident ensuite de leurs actes selon leurs besoins, leurs liens et leur devoir. Un ordre peut échouer si la personne n'est pas en état ou pas sur place.

La partie continue après la mort du capitaine : le joueur prend son successeur. Voir [Le commandement](commandement.md). Il n'y a pas de victoire imposée.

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

Chaque machine, mur, sol ou plaque a sa fiche : voir [Le catalogue des pièces](pieces.md).

Chaque module a un **état** (0 à 1000), une **consommation**, une **chaleur** produite et des **postes** à tenir. Son rendement est celui de son facteur le plus faible : état, énergie reçue ou compétence de l'opérateur.

## 3. Équipage

**Besoins.** Boire, manger, dormir. Un besoin non satisfait pèse sur les décisions, puis abîme le corps.

**Efficacité.** Une personne vaut sa compétence multipliée par sa capacité du moment, limitée par le pire de ces éléments : blessures, fatigue, eau, oxygène. Le stress réduit l'attention et l'apprentissage, et rallonge la réflexion.

**Attentes.** Chacun attend quelque chose du bord : une paie, du repos, de la sécurité, la vérité, une escale, un proche à protéger. Une promesse du capitaine est datée. Tenue, elle renforce la confiance ; rompue, elle l'abîme. Les attentes déçues mènent, dans l'ordre, à la plainte, au travail bâclé, au refus, puis au départ ou à la mutinerie.

**Liens et histoires.** Les gestes quotidiens (réparer, cultiver, composer les quarts) créent des liens, et ces liens créent des événements, même sans menace extérieure. Voir [Équipage et histoires](equipage_et_histoires.md).

**Grades.** Matelots, sous-officiers et officiers. Des postes s'ouvrent quand l'équipage grandit. Voir [Carrière et chantier](carriere_et_chantier.md).

## 4. Dégâts

**Matériels.** Un impact touche un module précis. Il peut percer la coque, couper un réseau, déclencher un incendie ou détruire un équipement. Réparer demande une personne, du temps et des pièces.

**Organiques.** Une blessure a un endroit, une gravité et une évolution : saignement, brûlure, fracture, infection. Soigner demande un soignant présent, du temps et des doses. Un patient conscient peut refuser.

**Les deux se répondent.** Une brèche vide le module de son air ; fermer la porte sauve le vaisseau et condamne peut-être ceux qui restent derrière.

## 5. Combat

**Un seul univers, plusieurs vues (décision du 28 décembre 2026).** Le combat se passe dans le monde, et pas seulement entre des vaisseaux venus du monde. Les entités, leur identité, leur position, leur élan, leur horloge, leurs ressources, leurs dommages et leur histoire sont continus. Un calcul local plus détaillé peut prendre en charge une interaction, jamais créer une arène indépendante. Le monde doit pouvoir combattre aussi sans notre présence ; les tirs et leurs conséquences ne dépendent pas de la vue ouverte. Les vues intérieure, tactique et stellaire sont disponibles à tout moment. La simulation tient la vérité ; les instruments et les rapports ne donnent au capitaine que ce qu'il a pu apprendre.

**Un seul registre.** Les systèmes du jeu ne possèdent pas de second état faisant autorité sur les mêmes personnes, objets, positions, mouvements, ressources ou dates. Un calcul spécialisé interroge et modifie le registre commun ; les vues et valeurs dérivées ne sont pas un nouveau monde. Prélever les fonctions utiles d'un module concurrent et les intégrer à l'autorité commune plutôt que maintenir deux copies synchronisées. Les bancs d'essai hors carrière ne constituent pas une seconde voie de jeu réelle.

Une alerte valide déclenchée par le commandant ou par l'ordinateur met le bord en condition de combat : changement d'éclairage et mobilisation physique aux postes, avec transmission, réaction, trajet, équipements et aptitude réelle. Une alerte automatique exige un ciblage détecté par les instruments **et** une arme identifiée comme arme ou un vaisseau reconnu ennemi. Un balayage actif quelconque, une émission, un contact inconnu ou la seule présence d'un ennemi ne suffisent pas. L'alerte ne vaut pas autorisation générale de tir. La veille médicale et les secours utilisent les mêmes personnes, gestes, délais, stocks et lésions qu'en dehors d'un engagement.

**Tenue et relève des postes (X-D32).** La fin du combat ou de l'exercice, la disparition d'un contact, le changement de quart ou d'affichage ne libèrent pas l'affectation de combat. Seul le capitaine ordonne la rupture générale, la dispense individuelle ou la relève. Le titulaire tient jusqu'à l'arrivée physique de sa relève, sauf impossibilité. Une intervention nécessaire au service (soigner sur place, secourir un blessé, éteindre un feu, réparer une avarie réelle, notamment par le seul mécanicien disponible) est une absence temporaire autorisée, pas une dispense : le travail et le trajet sont réels, le pupitre n'est pas tenu par la personne absente et celle-ci reprend son affectation à l'issue de l'intervention si elle en est capable. Les ordres ordinaires et horaires ne libèrent pas les postes.

Ce canon fixe une cible d'intégration, et non une certification de l'implémentation actuelle. Les limites restantes sont suivies dans [la reprise technique](echange/codex/reprise-audit-2026-12-28.md).

| État du vaisseau dans le monde | Conséquence lors d’un engagement |
|---|---|
| radiateur mal réparé | moins de tirs avant la surchauffe |
| missiles vendus ou non payés | salves plus maigres |
| artilleuse épuisée | réaction plus lente |
| deux officiers en conflit | ordres transmis avec retard |
| capteur piraté à l'escale | faux contact à l'écran |

Les brèches, les blessés, les morts, les stocks vides et les rancunes existent pendant l’engagement et lui survivent.

**L'esprit : une bataille navale dans l'espace**, à la manière des romans *Honor Harrington*, dont on ne reprend que la tactique. La poursuite dure des heures, les échanges de tirs quelques minutes. On gagne surtout par la position, la préparation et le sang-froid.

1. **Approcher.** Un vaisseau garde son élan : freiner prend autant de temps qu'accélérer. Le cap choisi tôt décide de qui pourra tirer, et de qui pourra encore fuir.
2. **Identifier.** Les signaux mettent du temps à arriver. On voit l'ennemi là où il était, et il peut se faire passer pour un autre.
3. **Tirer par salves.** Les missiles portent loin mais sont comptés. Une salve doit être assez dense pour saturer la défense adverse. À courte portée, les armes à énergie sont dévastatrices pour les deux camps.
4. **Se défendre par couches.** Brouillage, puis leurres, puis antimissiles, puis tir rapproché. Tourner le vaisseau choisit le flanc exposé. Le détail des capteurs, du brouillage et des leurres est dans [combat-spatial.md](combat-spatial.md). On peut aussi tirer sur un vaisseau que l'on n'atteindra que dans des semaines : [tirs-lointains.md](tirs-lointains.md).
5. **Encaisser.** Pas de barre de vie : un impact touche un module et ceux qui s'y trouvent. Le capitaine arbitre entre réparer, soigner et continuer à tirer.
6. **Rompre ou se rendre.** Fuir, négocier et se rendre sont de vraies issues, avec des suites diplomatiques.

L'horloge de carrière est commune, à la seconde ; la minute est une unité de commande ou de traitement de certains services. Les calculs peuvent avoir des pas adaptés à leurs phénomènes mais suivent les mêmes échéances physiques. Les valeurs de distance, de durée ou d'accélération résultent des lois et des états réels, sans plafond artificiel imposé pour conserver un test. Les tests vérifient les invariants, les conséquences et les décisions du responsable ; une ancienne assertion incompatible doit être explicitement remplacée, sans masquer les erreurs nouvelles.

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

## 7. Commerce et diplomatie

On gagne sa vie en transportant du fret, des passagers et des **témoignages**. Les prix dépendent de ce que chaque escale croit manquer : une fausse pénurie rapporte, jusqu'à ce qu'elle soit découverte.

Chaque faction garde la mémoire de vos actes, ou de ce qu'on lui en a rapporté. Elle peut ouvrir un port, un crédit, une technologie, ou les fermer.

Les lieux sont la Terre, la Lune, Vénus, Mars et la Ceinture, avec Alpha du Centaure à l'horizon. Leur politique évolue de façon procédurale : voir [Le monde autour du vaisseau](monde.md). Leurs vaisseaux vivent en abrégé et se dessinent en entier au besoin : voir [Les vaisseaux du monde](vaisseaux_du_monde.md). Chaque station a sa faction, ses réserves et ses fournisseurs : voir [Factions et réserves](factions_et_reserves.md), et [Le trafic](trafic.md) pour ce qui les relie.

**Évoluer.** Le vaisseau, l'équipage, l'IA et le monde changent au fil de la partie, et les missions avec eux. Voir [Évolution](evolution.md).

**Faire évoluer le vaisseau.** Un module s'obtient par achat, récupération, alliance ou dette. Il prend de la place, de l'énergie et des postes. Accepter celui d'une faction, c'est aussi accepter ses techniciens, ses conditions ou ses portes dérobées.

## 8. Choix ouverts

1. **Les étoiles** : **décidé**, un premier vaisseau part vers 2157 et atteint Alpha du Centaure vers 2200, puis viennent les exoplanètes.
2. **Continuité de la carrière** : les missions, arcs et arbitrages peuvent se résoudre au fil du jeu. Le monde continue, sans échéance de fin générale ni épilogue.
3. **Taille de l'équipage** : **décidé**, une dizaine de personnes au départ, avec des postes d'officier vacants. Le plus grand vaisseau est prévu pour environ 200 personnes, sans limite fixe.
4. **Autorité** : proposition, le joueur incarne le capitaine, qui peut être trompé, blessé ou destitué.
5. **Mort** : proposition, définitive, sans retour à une sauvegarde antérieure.
6. **Technique** : libre. nimGen_pyGen sert d'aide et d'inspiration, sans obligation de le reprendre ([annexe](annexe_nimgen.md)).
7. **Corps modifiés** : proposition, possibles pour tous, mais une mémoire assistée affaiblit la valeur du témoignage.
8. **IA** : proposition, le jeu ne tranche jamais si elle est une personne.

Le premier vaisseau, les grades, les crédits et le chantier sont décrits dans [Carrière et chantier](carriere_et_chantier.md).

## Premier prototype proposé

Quatre modules, quatre personnes, une IA, un membre d'équipage qui peut avoir une raison de mentir et une seule rencontre hostile. Le test : les gestes quotidiens sont agréables à répéter, une négligence à bord doit se payer lors d’un engagement, et une blessure doit continuer à peser ensuite.
