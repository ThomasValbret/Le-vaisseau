# Missions, grades et vaisseaux

La partie commence toujours avec le même vaisseau, un petit garant de l'ONU. Les autres s'obtiennent. Le nom, *La Parole*, suit l'équipage.

**La boucle.** Une mission rapporte des crédits et de l'influence. L'influence achète un grade, ou des actions d'éclat le donnent. Le grade, les contacts, les technologies et les quêtes ouvrent des vaisseaux. Un plus grand vaisseau permet d'autres missions.

## 1. Les missions du port

`missions` montre d'abord les [dépêches à garantir](depeches.md) et les personnes à conduire, puis jusqu'à cinq offres. `accepter N` en prend une, `renoncer` la rend et déçoit le client. Sans choix, l'ordre en cours reste valable : mission écrite, nouvelle du monde, dépêche ou courrier.

Gains au premier niveau proposé, de la Terre à Mars :

| Mission | À partir du grade | Crédits | Influence |
|---|---|---|---|
| Fret urgent | liaison | 1 330 | 0 |
| Pli scellé | liaison | 570 | 3 |
| Passager sous garde | liaison | 950 | 4 |
| Remèdes à livrer | liaison | 660 | 5 |
| Aller voir | liaison | 570 | 5 |
| Appel de détresse | liaison | 480 | 6 |
| Épave à récupérer (rare) | liaison | 280 | 1, et peut-être un vaisseau |
| Galerie effondrée | liaison | 570 | 6 |
| Relevés scientifiques | garant | 1 570 | 5 |
| Dépannage en vol | garant | 2 420 | 4 |
| Escorte de convoi | garant | 2 850 | 4 |
| Inspection | garant | 1 280 | 9 |
| Prise d'otages | garant | 2 140 | 11 |
| Maintien de la paix | garant | 1 710 | 12 |
| Chasse aux pirates | escorte | 6 460 | 8 |
| Enquête sur un faux | escorte | 3 040 | 10 |
| Médiation | escorte | 2 850 | 14 |
| Évacuation | escorte | 2 470 | 16 |
| Tenir une ligne | escorte | 5 700 | 14 |
| Levée de blocus | commodore | 9 980 | 21 |
| Assaut d'une station | commodore | 12 350 | 19 |
| Sommet à bord | commodore | 8 550 | 28 |

- **L'ONU ne demande que le faisable.** Ses offres et ses ordres conviennent toujours au vaisseau tel qu'il est, une fois réparé et ravitaillé. Une mission écrite trop ambitieuse vous attend, et l'on vous dit ce qui manque.
- **Les autres clients ne vous connaissent pas.** Leurs offres vont de « très simple » à « hors de portée ». Au-dessus de votre grade, il faut plus de monde à bord : 11 personnes pour le niveau 2, puis 18, 40, 90 et 140. Certaines demandent un équipement. L'écran dit ce qui manque.
- **La guerre se décide sur place.** Pour une ligne à tenir, un assaut, des otages ou une trêve, l'ordre met des minutes ou des heures à venir. Ces missions enchaînent deux décisions, et attendre l'ordre en est une.
- **Le niveau suit le grade.** Chaque niveau ajoute 50 % de crédits et 25 % d'influence. Les chocs grandissent aussi, de 25 %.
- **La distance compte.** Un long trajet paie plus. Entre la Terre et la Lune, l'influence est divisée par deux.
- **Certaines missions passent par un habitat**, celui du client s'il en possède un. On s'y arrête, puis on finit dans le port de la région. Les Confins sont proposés à partir du grade de garant, et l'on en revient par la Ceinture.
- **Le client compte.** L'influence va à sa faction, et pour moitié à celle que vous servez. Le client devient un contact : +5 pour une mission tenue, -5 pour une mission ratée ou rendue. Ses pires ennemis le remarquent.
- **Chaque mission pose un choix.** Une issue au moins ne demande aucun équipement. Certaines issues retirent une part du gain.
- **Sans l'ONU**, un corsaire ou un pirate ne trouve que les missions où personne ne demande de papiers.

Trois **quêtes** ne viennent qu'une fois, d'une organisation qui vous fait confiance : *Les voix de Pallas*, *Essai d'un moteur* et *La flotte blanche*. Mal terminées, elles sont perdues.

## 2. Les grades

Deux chemins mènent au grade suivant :

- **L'acheter** avec `promotion`, contre de l'influence auprès de celui que l'on sert. Sans pavillon, c'est la Ceinture qui en décide.
- **Le mériter** par des actions d'éclat dans plusieurs missions. Il est alors gratuit et vient seul.

| Grade | Influence | Ou missions d'éclat |
|---|---|---|
| Capitaine garant | 30 | 4 |
| Capitaine d'escorte | 90 | 7 |
| Commodore de la Parole | 200 | 10 |

Une mission ne compte que pour un éclat. Une mission trop facile pour votre grade ne compte pas. Le compte repart de zéro à chaque promotion et à chaque changement de capitaine.

## 3. Les vaisseaux

`vaisseaux` liste ceux dont on parle à votre grade. `vaisseau MODÈLE` montre le plan et ce qui vous manque.

| Modèle | Origine | Équipage | Prix | Grade | Autres conditions |
|---|---|---|---|---|---|
| `cargo` | Fonderies de Régolithe | 14 | 19 100 crédits | liaison | confiance 10 |
| `aviso` | Bureau des garants | 16 | 30 influence | garant | ONU |
| `contrebandier` | la Dérive | 20 | 43 900 crédits | garant | confiance 15, corsaire ou pirate |
| `prospecteur` | Coopérative des glaciers | 22 | 39 800 crédits | garant | confiance 12 |
| `temoin` | Familles de Pallas | 24 | 25 influence | garant | confiance 20, *Les voix de Pallas* |
| `hopital` | Équipages sans pavillon | 34 | 45 influence | garant | confiance 20, *La flotte blanche* |
| `fregate` | Bureau des garants | 45 | 80 influence | escorte | ONU, antimissiles |
| `ishtar` | École d'Ishtar | 48 | 70 influence | escorte | confiance 20, composite |
| `tharsis` | Compagnie de Tharsis | 60 | 91 400 crédits | escorte | confiance 20, *Essai d'un moteur*, plasma |
| `porte_drones` | Tessel | 90 | 99 000 crédits | commodore | confiance 25, une technologie de drones |
| `croiseur` | Bureau des garants | 120 | 160 influence | commodore | ONU, bouclier |
| `amiral` | Bureau des garants | 200 | 260 influence | commodore | ONU, escorte de *L'Aurore*, une technologie de fusion ou de champ |

La technologie doit être connue de celui que l'on sert ou du port d'origine. Il faut aussi se trouver dans ce port. Les prix en crédits suivent les coûts de l'époque.

- **Attribué ou acheté.** Un vaisseau payé en influence reste à son propriétaire : on le rend quand on en change, avec ce que l'on y a bâti. Un vaisseau payé en crédits est à vous. Il attend à quai, et se vend à la moitié de sa valeur.
- **Quitter l'ONU, c'est partir avec le vaisseau.** Il devient le vôtre.
- **Embarquer.** `obtenir MODÈLE` le place à quai, `embarquer MODÈLE` y installe l'équipage. Les logiciels et les formations suivent. Les pièces et les circuits restent dans la coque.
- **Équipage minimal.** Il faut 40 % de l'équipage prévu pour quitter le quai.

**Les épaves.** Une épave remorquée jusqu'au port vous appartient. `restaurer MODÈLE` répare l'essentiel d'abord, autant que la caisse le permet. On garde son vaisseau pendant ce temps, et l'on peut s'y reprendre en plusieurs escales.

## 4. Limites actuelles

- Les missions se jouent en un choix chacune. L'escorte, la chasse aux pirates et la levée de blocus ouvrent un vrai combat sur les choix marqués `[combat]` : voir `vaisseau/README.md`.
- L'équilibre n'a été essayé que par des parties automatiques. Un capitaine qui cherche l'éclat atteint le dernier grade en trois à six ans. Un capitaine qui ne cherche que l'argent met deux à cinq ans à passer le premier.
- On s'arrête dans les habitats pendant une mission, mais on ne peut acheter, recruter et réparer que dans les cinq ports.
- Les plans des modèles sont composés par une règle commune. Ils se ressemblent.

## 5. Pour développer

- `chantier/travaux.py` : `TYPES` décrit chaque mission, `offres(c)` les propose, `terminer(c, m)` les paie.
- `chantier/flotte.py` : `MODELES` décrit chaque vaisseau par ce qu'il doit faire. `composer(modele)` en tire un plan étanche et alimenté, au format de `Vaisseau.exporter()`.
- Ajouter une mission ou un vaisseau, c'est ajouter une ligne à une table. `tests/test_flotte.py` vérifie qu'elle se joue.
