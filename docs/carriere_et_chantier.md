# Carrière et chantier

Complète les [règles du jeu](regles.md). Cette page décrit ce qui est **déjà jouable** dans `chantier/`.

```sh
python3 -m chantier
```

Il faut Python 3.11 ou plus récent, et rien d'autre. Tapez `aide` pour la liste des commandes.

## 1. Le point de départ

En 2151, un faux ordre d'évacuation, parfaitement signé, tue 1 312 personnes sur la station Pallas. C'est **l'Incident**. Depuis, l'ONU ne confie plus certaines nouvelles à un signal : elle les fait porter, et dire, par des humains.

Le premier vaisseau est imposé : **La Parole**, garant de la transmission de ces nouvelles et bâtiment d'escorte de personnalités. Le capitaine sert d'abord l'ONU, avec des missions écrites.

L'Incident est imposé, mais son auteur change à chaque partie : voir [Le monde](monde.md).

## 2. Des tuiles

Une tuile couvre 2 m sur 2 m. Elle a un type, un matériau et un état. On pose d'abord la structure (coque, cloison, porte, sas, pont), puis un équipement dessus, ou dehors contre la coque.

Trois conditions pour poser une tuile :

| Condition | Exemple |
|---|---|
| **Matériau** | un réacteur se fait en acier ou en titane, pas en aluminium |
| **Capacité de construction** | la Terre bâtit tout ; la Ceinture ne sait pas monter un moteur |
| **Technologie** | le titane doit être acquis, puis compris par l'équipage |

**Le matériau change le vaisseau.** Une coque légère raccourcit les voyages. Une coque résistante évite qu'un impact ouvre un compartiment.

| Matériau | Atout | Défaut |
|---|---|---|
| Acier | bon marché, solide | lourd |
| Aluminium | léger, évacue bien la chaleur | fragile |
| Régolithe fritté | presque gratuit sur la Lune | fragile, isole |
| Titane | très résistant | cher, technologie requise |
| Composite carbone | très léger, solide | très cher, technologie requise |

**Le vaisseau doit rester viable.** Pour quitter le quai, il lui faut : aucune fuite, un accès à chaque local, assez d'énergie, de radiateurs, d'air, de couchages, de vivres et d'ergols, et son archive scellée. Le jeu dit toujours ce qui manque.

## 3. Le chantier en station

L'équipage bâtit lui-même, à quai. Chacun travaille huit heures par jour selon sa compétence, à deux au plus par tuile, et progresse en travaillant. Démonter rend la moitié du matériau. Si l'on traîne trop, l'ONU s'impatiente.

**Les technologies.** Le jeu utilise les 1 400 technologies de [l'arbre](technologies.md). Une technologie passe par trois états utiles : **utilisée** (la moitié des avantages, une installation deux fois plus longue), **comprise** après étude, puis **maîtrisée** après quatre poses.

**Rien n'arrive seul à bord.** Ce que le monde découvre reste au port tant que vous ne l'avez pas obtenu.

| Voie | Pour quoi | Prix |
|---|---|---|
| **Acquérir au port** (`port`, `acquerir`) | ce dont ce port dispose à cette date | crédits pour un logiciel, crédits relationnels pour le reste |
| **Étudier à bord** (`etudier`) | tout ce dont on a entendu parler | du temps ; cinq fois plus si le monde l'ignore encore |
| **Contrat ou assurance** (`contrats`) | seulement des mises à jour informatiques, dans certains domaines, une au plus par contrat et par escale | une prime chaque mois |

Votre contrat de travail avec l'ONU comprend les mises à jour des transmissions, du secret et du témoignage. Les autres contrats se signent et se résilient à quai. Une prime impayée rompt le contrat.

**L'offre dépend du port et du temps.** La Terre vend beaucoup, la Ceinture peu, mais chacun a ses spécialités : l'extraction et les drones dans la Ceinture, l'agronomie sur Mars, la recherche sur Vénus. L'offre s'élargit avec les années.

**La découverte est progressive.** Treize champs sont ouverts au départ, sur trente-quatre. Les autres se révèlent en étudiant, ou en vivant quelque chose : une sortie, une épave, un piratage. Un évènement n'ouvre un champ que tous les 75 jours au plus.

**Mettre à jour le vaisseau.** Acquérir une technologie ne suffit pas : elle ne sert qu'une fois installée (`installer`).

| Installation | Où |
|---|---|
| Mise à jour informatique, réglage physique, formation de l'équipage | à quai ou en route |
| Équipement ou circuit du vaisseau | chantier de niveau 2 |
| Refonte de la carlingue | chantier de niveau 3 |

Si la seule personne qui comprenait une technologie quitte le bord, elle redevient seulement utilisée.

**Les zones automatisées.** Un châssis est un sol sans air. Il coûte peu et un impact n'y ouvre aucun compartiment. On y pose réacteur, réservoirs, soutes, hangar, navette ou bouclier. Un automate pilote huit machines.

**Les sorties dans l'espace.** En mission, `sortie` envoie deux personnes réparer la coque, l'extérieur et les châssis. Cela prend un jour et du matériau de la soute. Une personne peut se blesser. L'entraînement et les drones réduisent le risque.

**Drones, navette, équipe rouge.** Une rencontre peut survenir en route : épave à secourir, personnalité à recueillir, drone de blocus, intrusion dans les réseaux. On peut toujours accoster par le sas, ou couper les réseaux et piloter à la main. Un hangar à drones, une navette, un hacker ou une équipe rouge ouvrent de meilleures issues.

**Découvrir peu à peu.** Le catalogue, les technologies et les postes ne montrent que ce qui est proche. Le hangar et la navette demandent le grade de capitaine, la baie d'intrusion celui de colonel.

### Salles et matériel

`amenagements` montre ce que le bord sait faire installer. `amenager OBJET` le pose à quai, contre des crédits et quelques jours. Une salle prend six cases de pont libres. Un matériel demande sa salle, ou une machine précise : si elle tombe en panne, il ne sert plus. Les effets s'ajoutent à ceux des technologies. Pour l'accélération, dans une même salle, seul le meilleur équipement compte. Un objet qui a sa propre tuile se pose au chantier avec `poser`, à une case précise, et ses effets ne comptent qu'une fois. `debarrasser OBJET` rend la moitié du prix de l'objet.

## 4. L'équipage et ses postes

*La Parole* part avec **10 personnes**, vous compris. Aucun officier n'est nommé. Pavel, sous-officier, tient le mess dès le premier jour.

**Grandir.** On choisit à quai, dans un vivier propre à chaque port (`vivier`, puis `engager N`), avec votre influence ou vos crédits. Le vivier est plus petit pour un petit commandement. Hors des drapeaux, la taille n'a pas de limite fixe : il faut des couchages, de l'air, des vivres, de l'encadrement et de quoi payer. L'ONU paie un effectif qui dépend du grade, jusqu'à 200 personnes. Au-delà, les paies sortent de la caisse du vaisseau, et ces hommes ne devraient pas être à bord : voir [Effectifs et justice](effectifs_et_justice.md).

**Encadrer.** Vous encadrez 5 matelots, un officier ou un sous-officier 10. S'il manque des cadres, tout le chantier ralentit, jusqu'à deux fois.

| Pour devenir | Il faut |
|---|---|
| Sous-officier | 45 % de compétence dans sa spécialité |
| Officier | 60 %, un poste ouvert et la bonne spécialité |

Chaque mission fait progresser tout le bord.

| Poste d'officier | Ouvert au grade de | Personnes à bord | Effet |
|---|---|---|---|
| Second | commandant | 10 | encadre 10 personnes de plus |
| Chef mécanicien | capitaine |  | chantier jusqu'à 20 % plus rapide |
| Chef navigateur | lieutenant |  | trajets jusqu'à 10 % plus courts |
| Médecin de bord | commandant |  | rend possibles certains soins |
| Officier des transmissions | capitaine | 10 | l'ONU patiente 10 jours de plus |
| Intendant | colonel | 20 | vivres : 15 % d'autonomie en plus |
| Chef de la sécurité | commandant | 30 | une brèche coûte un jour de moins |
| Hacker de bord | colonel | 12 | repousse les intrusions sans perdre de temps |
| Chef de l'équipe rouge | amiral une étoile | 40 | remonte à l'auteur d'une intrusion, avec une baie d'intrusion |
| Officier scientifique | amiral une étoile | 40 | études jusqu'à 50 % plus rapides |
| Officier d'armement | colonel | 50 | impacts réduits de 15 % |
| Officier de renseignement | amiral une étoile | 60 | annonce l'effet probable des choix sur les factions |
| Responsable d'abordage | sous-lieutenant |  | mène les équipes dans un abordage ou un assaut |
| Lieutenant de section | commandant | 20 | commande les combattants du bord |
| Négociateur | commandant | 10 | parle en votre nom avant un assaut |

**Ce que le capitaine sait de ses gens.** `equipage` donne la liste complète. `dossier NOM` ouvre une fiche : formations validées, une appréciation globale, états de service, et ce que vous avez découvert. Le reste est dans [Les gens du bord et le commandement](equipage_et_commandement.md).

Le caractère reste caché. Aucun écran ne dit la confiance que chacun vous porte, ni ce qui lie deux personnes. Vous avez trois indices :

- **L'avis du second**, une phrase revue tous les deux mois. Il ménage ses amis et se trompe parfois. S'il ne vous est plus loyal, il ne vous alerte pas.
- **`liens`** : ce qui se voit à table. Une paire sur trois passe inaperçue.
- **`camp`** : un second loyal prévient quand une révolte se prépare. Sans second, personne ne le fait.

## 5. L'argent

Un crédit vaut à peu près mille euros d'aujourd'hui. Il y a deux bourses, et une troisième monnaie qui ne s'achète pas.

| | Caisse du vaisseau | Épargne de chacun | Crédits relationnels |
|---|---|---|---|
| **Origine** | budget de l'ONU chaque mois, indemnités, butins | la paie de chaque mois, une part des butins | les missions et les choix, faction par faction |
| **Usage** | matériaux, pièces, recrues, logiciels, primes | la vie personnelle ; le capitaine peut `verser` dans la caisse | équipements et procédés, acier de l'ONU |

**Vivre dans le vide se paie cher.** Un salaire moyen sur Terre vaut 3 crédits par mois. Un matelot en gagne 10, un sous-officier 15, un officier 24, et le capitaine de 40 à 110 selon son grade.

**Les prix suivent.** Un composant vaut 100 crédits, un réacteur environ 1 400, et une aile pour 200 personnes environ 56 000.

**Une paie en retard reste due.** Chaque mois impayé use la confiance de tous et compte parmi les reproches faits au capitaine.

## 6. Les grades

Vous commencez **sous-lieutenant**, pour une seule mission. Son retour vous fait lieutenant. Ensuite, un grade s'achète avec de l'**influence** ou se mérite par des **actions d'éclat**. Le détail, les missions et les vaisseaux à obtenir sont dans [Missions, grades et vaisseaux](missions_et_vaisseaux.md).

| Grade | Influence | ou actions d'éclat | Paie par mois |
|---|---|---|---|
| Sous-lieutenant |  |  | 32 |
| Lieutenant |  |  | 40 |
| Capitaine | 30 | 4 | 55 |
| Commandant | 40 | 3 | 65 |
| Colonel | 55 | 4 | 80 |
| Amiral une étoile | 180 | 8 | 110 |
| Amiral deux étoiles | 260 | 10 | 140 |
| Amiral trois étoiles | 350 | 12 | 180 |

**Le chantier spatial s'ouvre au grade de colonel.** Chaque pièce y coûte des crédits et un peu d'influence. Avant cela, on choisit parmi les vaisseaux débloqués, et l'on peut toujours réparer, ou reposer ce qui a été arraché. Sans l'ONU, le chantier ne demande ni grade ni influence.

**Perdre un grade.** Une faute apprise coûte, selon sa gravité, un blâme, de l'influence, un grade, ou la place. Renvoyé, vous choisissez : un homme ou une femme du bord prend la suite, au grade de lieutenant et sans vos autres vaisseaux ; ou vous refusez, pour un autre pavillon, sans pavillon, ou sous pavillon noir.

Le vaisseau grandit avec le grade et les technologies. Une **refonte** est versée à certaines promotions. Le **budget** peut doubler quand le bord comprend 200 technologies.

## 7. Le premier acte

Quatre missions écrites, avec des choix qui se répondent : *Première parole* (Terre, Lune), *La passagère* (Lune, Mars), *Deux versions* (Mars, Ceinture) et *Le témoin* (Ceinture, Terre). Entre elles, ou ensuite, les missions naissent de l'histoire du monde.

Une cinquième mission écrite, *Jusqu'au bord*, s'ouvre au grade de colonel. On accompagne *L'Aurore*, le premier vaisseau interstellaire, jusqu'à l'orbite de Neptune. L'aller-retour dure environ 280 jours. Il faut agrandir le vaisseau pour porter les vivres et les ergols du retour. La commande `reporter` propose une autre mission en attendant.

Certains choix demandent un équipement en état de marche. Bâtir le vaisseau ouvre donc aussi des issues.

## 8. Limites actuelles

- Les impacts remplacent le combat, qui n'est pas encore relié. Les abordages sont des choix, pas encore une scène jouée tuile par tuile.
- Le vaisseau s'affiche en lettres. La vue graphique lira le même plan, fourni par `Vaisseau.exporter()`.
- Un vaisseau de 200 personnes est vérifié par un test qui part avec de l'argent illimité. Personne n'y est encore arrivé en jouant normalement.
- Les sous-officiers encadrent tout le bord, pas encore un service précis.
- Les liens jouent en voyage, voir [La vie à bord](vie_a_bord.md), mais pas encore sur le chantier.
- Les prix et les gains n'ont été essayés que par des parties automatiques. À l'ONU, sans rien acheter, la caisse atteint environ 50 000 crédits en un an et demi et 200 000 en cinq ans. Sans camp, elle reste entre la dette et 10 000.
- Les effets liés au combat (tir, leurres, brouillage) sont calculés et sauvegardés, mais aucun combat ne les lit encore.

## 9. Pour développer

- `chantier/contenu.py` : matériaux, tuiles, technologies, lieux, grades, équipage, postes, plan de départ.
- `chantier/personnes.py`, `relations.py`, `commandement.py` : les gens, ce qui les lie, et ceux qui relaient vos ordres.
- `chantier/missions.py` : les missions et leurs choix.
- `chantier/travaux.py` : les missions proposées dans les ports, et leur difficulté.
- `chantier/plis.py` : les dépêches, leur garant, et les personnes à conduire.
- `chantier/flotte.py` : les vaisseaux que l'on peut obtenir.
- `chantier/histoire.py` : l'histoire du monde, ses causes et les missions qui en naissent.
- `chantier/savoir.py` : le lien avec l'arbre des technologies, l'offre des ports et les contrats.
- `chantier/allegeance.py` : pour qui l'on navigue, les révoltes, le renvoi et le travail sans l'ONU.
- `chantier/dossiers.py` : ce que le capitaine peut lire sur quelqu'un. Tout affichage passe par `c.dossier(nom)`, jamais par la fiche.
- `chantier/vie.py` : les tâches du voyage, la fatigue et les liens.
- `chantier/propulsions.py` : les moteurs, les façons de voler et ce que les corps supportent, voir [Propulsions](propulsions.md).
- `chantier/vaisseau.py` : la grille, l'étanchéité et les bilans, sans affichage.
- `chantier/carriere.py` : le chantier, l'équipage, les monnaies, les missions, la sauvegarde.

```sh
python3 -m unittest
```
