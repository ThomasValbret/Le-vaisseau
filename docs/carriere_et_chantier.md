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

**Les technologies.** Le jeu utilise les 1 200 technologies de [l'arbre](technologies.md). Une technologie passe par trois états utiles : **utilisée** (la moitié des avantages, une installation deux fois plus longue), **comprise** après étude, puis **maîtrisée** après quatre poses.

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

**Découvrir peu à peu.** Le catalogue, les technologies et les postes ne montrent que ce qui est proche. Le hangar et la navette demandent le grade de capitaine garant, la baie d'intrusion celui de capitaine d'escorte.

## 4. L'équipage et ses postes

*La Parole* part avec **10 personnes**, vous compris. Trois postes d'officier sur douze sont tenus : chef mécanicien, chef navigateur, médecin de bord.

**Grandir.** On recrute en station, par spécialité, pour 5 crédits par personne. La taille n'a pas de limite fixe : il faut des couchages, de l'air, des vivres, de l'encadrement et de quoi payer. L'ONU paie un effectif qui dépend du grade, jusqu'à 200 personnes. Au-delà, chaque personne coûte 1 crédit par jour de mission.

**Encadrer.** Vous encadrez 5 matelots, un sous-officier 10, un officier 5. S'il manque des cadres, tout le chantier ralentit, jusqu'à deux fois.

| Pour devenir | Il faut |
|---|---|
| Sous-officier | 45 % de compétence dans sa spécialité |
| Officier | 60 %, un poste ouvert et la bonne spécialité |

Chaque mission fait progresser tout le bord.

| Poste d'officier | Ouvert dès | Effet |
|---|---|---|
| Chef mécanicien | le départ | chantier jusqu'à 20 % plus rapide |
| Chef navigateur | le départ | trajets jusqu'à 10 % plus courts |
| Médecin de bord | le départ | rend possibles certains soins |
| Second | 10 personnes | encadre 10 personnes de plus |
| Officier des transmissions | 10 | l'ONU patiente 10 jours de plus |
| Hacker de bord | 12 | repousse les intrusions sans perdre de temps |
| Intendant | 20 | 15 % d'autonomie en plus |
| Chef de la sécurité | 30 | une brèche coûte un jour de moins |
| Chef de l'équipe rouge | 40 | remonte à l'auteur d'une intrusion, avec une baie d'intrusion |
| Officier scientifique | 40 | études jusqu'à 50 % plus rapides |
| Officier d'armement | 50 | impacts réduits de 15 % |
| Officier de renseignement | 60 | annonce l'effet probable des choix sur les factions |

## 5. Deux monnaies

| | Crédits | Crédits relationnels |
|---|---|---|
| **Origine** | la solde, versée chaque jour de mission, et l'indemnité | les missions et les choix, faction par faction |
| **Usage** | matériaux, composants, recrues, logiciels, primes | équipements et procédés, dotations d'acier de l'ONU |
| **Peut baisser ?** | en dépensant, ou si l'équipage dépasse l'effectif payé | oui, si l'on déçoit |

## 6. Les grades

Le **service** mesure l'avancement. Il ne se dépense pas.

| Grade | Service | Solde par jour | Effectif payé | Cale (tuiles) | Ouvre |
|---|---|---|---|---|---|
| Capitaine de liaison | 0 | 8 | 10 | 34 × 18 | paliers 0 et 1 |
| Capitaine garant | 20 | 12 | 30 | 48 × 24 | palier 2, hangar, navette, missions 3 et 4 |
| Capitaine d'escorte | 50 | 18 | 80 | 72 × 34 | palier 3, baie d'intrusion, escorte de L'Aurore |
| Commodore de la Parole | 100 | 28 | 200 | 110 × 50 | paliers 4 et 5, dotations d'acier doublées |

## 7. Le premier acte

Quatre missions écrites, avec des choix qui se répondent : *Première parole* (Terre, Lune), *La passagère* (Lune, Mars), *Deux versions* (Mars, Ceinture) et *Le témoin* (Ceinture, Terre). Entre elles, ou ensuite, les missions naissent de l'histoire du monde.

Une cinquième mission écrite, *Jusqu'au bord*, s'ouvre au grade de capitaine d'escorte. On accompagne *L'Aurore*, le premier vaisseau interstellaire, jusqu'à l'orbite de Neptune. L'aller-retour dure environ 280 jours. Il faut agrandir le vaisseau pour porter les vivres et les ergols du retour. La commande `reporter` propose une autre mission en attendant.

Certains choix demandent un équipement en état de marche. Bâtir le vaisseau ouvre donc aussi des issues.

## 8. Limites actuelles

- Les impacts remplacent le combat, qui n'est pas encore relié. Les abordages sont des choix, pas encore une scène jouée tuile par tuile.
- Le vaisseau s'affiche en lettres. La vue graphique lira le même plan, fourni par `Vaisseau.exporter()`.
- Un vaisseau de 200 personnes est vérifié par un test qui part avec de l'argent illimité. Personne n'y est encore arrivé en jouant normalement.
- Les sous-officiers encadrent tout le bord, pas encore un service précis.
- Les liens jouent en voyage, voir [La vie à bord](vie_a_bord.md), mais pas encore sur le chantier.
- Les prix et les gains n'ont été essayés que par des parties automatiques. L'argent est trop facile après le premier acte : une partie automatique finit avec environ 30 000 crédits en trois ans.
- Les effets liés au combat (tir, leurres, brouillage) sont calculés et sauvegardés, mais aucun combat ne les lit encore.

## 9. Pour développer

- `chantier/contenu.py` : matériaux, tuiles, technologies, lieux, grades, équipage, postes, plan de départ.
- `chantier/missions.py` : les missions et leurs choix.
- `chantier/histoire.py` : l'histoire du monde, ses causes et les missions qui en naissent.
- `chantier/savoir.py` : le lien avec l'arbre des technologies, l'offre des ports et les contrats.
- `chantier/vie.py` : les tâches du voyage, la fatigue et les liens.
- `chantier/vaisseau.py` : la grille, l'étanchéité et les bilans, sans affichage.
- `chantier/carriere.py` : le chantier, l'équipage, les monnaies, les missions, la sauvegarde.

```sh
python3 -m unittest
```
