# Missions, grades et vaisseaux

La partie commence toujours avec le même vaisseau, un garant de l'ONU à cinq niveaux, lent et sobre. Les autres s'obtiennent. Le nom, *La Parole*, suit l'équipage.

**La boucle.** Une mission rapporte des crédits et de l'influence. L'influence achète un grade, ou des actions d'éclat le donnent. Le grade, les contacts, les technologies et les quêtes ouvrent des vaisseaux. Un plus grand vaisseau permet d'autres missions.

## 1. Les missions du port

`missions` montre d'abord les [dépêches à garantir](depeches.md) et les personnes à conduire, puis jusqu'à cinq offres. `accepter N` en prend une, `renoncer` la rend et déçoit le client. Sans choix, l'ordre en cours reste valable : mission écrite, nouvelle du monde, dépêche ou courrier.

Gains au premier niveau proposé, de la Terre à Mars :

| Mission | À partir du grade | Crédits | Influence |
|---|---|---|---|
| Fret urgent | lieutenant | 1 330 | 0 |
| Pli scellé | lieutenant | 570 | 3 |
| Passager sous garde | lieutenant | 950 | 4 |
| Remèdes à livrer | lieutenant | 660 | 5 |
| Aller voir | lieutenant | 570 | 5 |
| Appel de détresse | lieutenant | 480 | 6 |
| Épave à récupérer (rare) | lieutenant | 280 | 1, et peut-être un vaisseau |
| Galerie effondrée | lieutenant | 570 | 6 |
| Relevés scientifiques | capitaine | 1 570 | 5 |
| Dépannage en vol | capitaine | 2 420 | 4 |
| Escorte de convoi | capitaine | 2 850 | 4 |
| Inspection | capitaine | 1 280 | 9 |
| Prise d'otages | capitaine | 2 140 | 11 |
| Maintien de la paix | capitaine | 1 710 | 12 |
| Chasse aux pirates | colonel | 6 460 | 8 |
| Enquête sur un faux | colonel | 3 040 | 10 |
| Médiation | colonel | 2 850 | 14 |
| Évacuation | colonel | 2 470 | 16 |
| Tenir une ligne | colonel | 5 700 | 14 |
| Vaisseau volé à reprendre (rare) | capitaine | 3 140 | 5 |
| Levée de blocus | amiral | 9 980 | 21 |
| Assaut d'une station | amiral | 12 350 | 19 |
| Sommet à bord | amiral | 8 550 | 28 |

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

## 2. Les missions que le monde provoque

Une grève, une pénurie, une faillite, une élection ou un raid font naître des missions, sans que personne ne les ait écrites d'avance. Chacune assemble quatre choses :

- **Un évènement en cours**, avec celui qui paie et celui qui veut l'inverse. Les deux peuvent vous engager.
- **Un geste** parmi treize : livrer, escorter, évacuer, soigner, enquêter, négocier, conduire, inspecter, protéger, frapper, saboter, convoyer des fonds, réparer.
- **Un cadre** : un vaisseau ou un habitat. La scène et les choix changent.
- **Une complication**, selon l'origine de l'évènement : politique, financière, matières premières, industrielle, militaire ou sociale. L'adversaire peut aussi vous faire une offre.

Le résultat retourne au monde : stocks, caisses, rancunes, état de l'habitat. L'évènement s'arrête si vous l'avez réglé. La force d'un habitat attaqué vient de ses vraies défenses.

**Vaisseau ou habitat.** Les missions ordinaires du port ont, elles aussi, deux versions. Un appel de détresse vient d'un transport ou d'un habitat à la dérive, une prise d'otages d'une station ou d'un paquebot. Le pli scellé et les quêtes n'en ont qu'une.

## 3. Les grades

Deux chemins mènent au grade suivant :

- **L'acheter** avec `promotion`, contre de l'influence auprès de celui que l'on sert. Sans pavillon, c'est la Ceinture qui en décide.
- **Le mériter** par des actions d'éclat dans plusieurs missions. Il est alors gratuit et vient seul.

| Grade | Influence | Ou missions d'éclat |
|---|---|---|
| Capitaine | 30 | 4 |
| Commandant | 40 | 3 |
| Colonel | 55 | 4 |
| Amiral une étoile | 180 | 8 |
| Amiral deux étoiles | 260 | 10 |
| Amiral trois étoiles | 350 | 12 |

On reste sous-lieutenant le temps d'une seule mission. Dans les tableaux de cette page, « amiral » veut dire amiral une étoile.

Une mission ne compte que pour un éclat. Une mission trop facile pour votre grade ne compte pas. Le compte repart de zéro à chaque promotion et à chaque changement de capitaine.

## 4. Les vaisseaux

`vaisseaux` liste ceux dont on parle à votre grade. `vaisseau MODÈLE` montre le plan et ce qui vous manque.

| Modèle | Origine | Équipage | Prix | Grade | Autres conditions |
|---|---|---|---|---|---|
| `cargo` | Fonderies de Régolithe | 14 | 19 400 crédits | lieutenant | confiance 10 |
| `aviso` | Bureau des garants | 16 | 30 influence | capitaine | ONU |
| `contrebandier` | la Dérive | 20 | 57 700 crédits | capitaine | confiance 15, corsaire ou pirate |
| `prospecteur` | Coopérative des glaciers | 22 | 44 800 crédits | capitaine | confiance 12 |
| `temoin` | Familles de Pallas | 24 | 25 influence | capitaine | confiance 20, *Les voix de Pallas* |
| `hopital` | Équipages sans pavillon | 34 | 45 influence | capitaine | confiance 20, *La flotte blanche* |
| `fregate` | Bureau des garants | 45 | 80 influence | colonel | ONU, antimissiles |
| `ishtar` | École d'Ishtar | 48 | 70 influence | colonel | confiance 20, composite |
| `tharsis` | Compagnie de Tharsis | 60 | 122 600 crédits | colonel | confiance 20, *Essai d'un moteur*, plasma |
| `porte_drones` | Tessel | 90 | 114 400 crédits | amiral | confiance 25, une technologie de drones |
| `croiseur` | Bureau des garants | 120 | 160 influence | amiral | ONU, bouclier |
| `amiral` | Bureau des garants | 200 | 260 influence | amiral | ONU, escorte de *L'Aurore*, une technologie de fusion ou de champ |
| `patrouilleur` | Bureau des garants | 28 | 35 influence | capitaine | ONU |
| `greffe` | Bureau des garants | 26 | 40 influence | capitaine | ONU |
| `casques` | Bureau des garants | 55 | 75 influence | colonel | ONU |
| `briseur` | Bureau des garants | 85 | 150 influence | amiral | ONU, une technologie |
| `ambulance` | Équipages sans pavillon | 12 | 18 influence | lieutenant | confiance 10 |
| `arche` | Équipages sans pavillon | 40 | 60 influence | colonel | confiance 20 |
| `chroniqueur` | Gazette des témoins | 12 | 47 400 crédits | lieutenant | confiance 8 |
| `solidaire` | Mains nues | 14 | 32 400 crédits | lieutenant | confiance 10 |
| `veilleur` | Veilleurs | 20 | 54 100 crédits | capitaine | confiance 12 |
| `sentinelle` | Tessel | 30 | 68 400 crédits | colonel | confiance 15, une technologie |
| `muet` | Tessel | 24 | 63 600 crédits | colonel | confiance 20, une technologie |
| `eclaireur` | Société Proxima | 36 | 71 400 crédits | colonel | confiance 15 |
| `vedette` | Régie de la Lune | 10 | 52 700 crédits | lieutenant | confiance 6 |
| `douanier` | Régie de la Lune | 24 | 30 influence | capitaine | confiance 10 |
| `grue` | Fonderies de Régolithe | 30 | 26 400 crédits | capitaine | confiance 12 |
| `monolithe` | Fonderies de Régolithe | 100 | 68 500 crédits | amiral | confiance 25, une technologie |
| `vraquier` | Azote et Acides | 16 | 31 800 crédits | lieutenant | confiance 10 |
| `haut_vent` | Azote et Acides | 18 | 53 000 crédits | capitaine | confiance 14, une technologie |
| `jardin` | École d'Ishtar | 26 | 55 800 crédits | capitaine | confiance 12 |
| `clinique` | École d'Ishtar | 28 | 35 influence | capitaine | confiance 15 |
| `remorqueur` | Compagnie de Tharsis | 12 | 52 200 crédits | lieutenant | confiance 8 |
| `usine` | Compagnie de Tharsis | 70 | 70 100 crédits | colonel | confiance 18 |
| `cuirasse` | Compagnie de Tharsis | 150 | 260 500 crédits | amiral | confiance 30, sans l'ONU, une technologie |
| `citerne` | Coopérative des glaciers | 12 | 28 200 crédits | lieutenant | confiance 8 |
| `foreur` | Mines de Cérès | 30 | 50 300 crédits | capitaine | confiance 12 |
| `fourgon` | Mines de Cérès | 34 | 107 300 crédits | colonel | confiance 15, une technologie |
| `loup` | Dérive | 40 | 128 600 crédits | colonel | confiance 20, corsaire ou pirate |

La technologie doit être connue de celui que l'on sert ou du port d'origine. Il faut aussi se trouver dans ce port. Les prix en crédits suivent les coûts de l'époque.

- **Attribué ou acheté.** Un vaisseau payé en influence reste à son propriétaire : on le rend quand on en change, avec ce que l'on y a bâti. Un vaisseau payé en crédits est à vous. Il attend à quai, et se vend à la moitié de sa valeur.
- **Quitter l'ONU, c'est partir avec le vaisseau.** Il devient le vôtre.
- **Embarquer.** `obtenir MODÈLE` le place à quai, `embarquer MODÈLE` y installe l'équipage. Les logiciels et les formations suivent. Les pièces et les circuits restent dans la coque.
- **Équipage minimal.** Il faut 40 % de l'équipage prévu pour quitter le quai.

**Les variantes.** Chaque modèle existe aussi sous d'autres mains. À voix basse, un port en propose parfois un ou deux.

| Variante | Prix | Ce qui change | Qui peut l'acheter |
|---|---|---|---|
| Coque volée | 55 % du neuf | aucune condition ; reconnue une fois sur trois dans le port qui l'a construite, avec une amende | tous |
| Gréement pirate | 75 % | plus rapide, deux tourelles et une baie d'intrusion de plus, ni cabine ni archive | corsaires et pirates |
| Armement rebelle | 65 % | coque en acier, tourelle, missiles, drones et deux cabines de plus ; plus lent | tous, sauf l'ONU |

L'identifiant s'écrit `cargo:vole`, `cargo:pirate` ou `cargo:rebelle`. `regulariser` paie le propriétaire d'une coque volée, et la coque retrouve son nom. La mission *Vaisseau volé à reprendre* permet aussi de le garder.

**Les épaves.** Une épave remorquée jusqu'au port vous appartient. `restaurer MODÈLE` répare l'essentiel d'abord, autant que la caisse le permet. On garde son vaisseau pendant ce temps, et l'on peut s'y reprendre en plusieurs escales.

## 5. Limites actuelles

- L'escorte, la chasse aux pirates et la levée de blocus ouvrent un vrai combat sur les choix marqués `[combat]` : voir `vaisseau/README.md`.
- L'équilibre n'a été essayé que par des parties automatiques. Sur huit carrières de cinq ans, le premier grade tombe entre cinq et quinze mois, le deuxième entre un an et demi et trois ans et demi. Une seule a atteint le dernier, en moins de quatre ans.
- On s'arrête dans les habitats pendant une mission, mais on ne peut acheter, recruter et réparer que dans les cinq ports.
- Les plans des modèles sont composés par une règle commune. Ils se ressemblent.

## 6. Pour développer

- `chantier/travaux.py` : `TYPES` décrit chaque mission, `offres(c)` les propose, `terminer(c, m)` les paie.
- `chantier/flotte.py` : `fiche(id)` lit `chantier/modeles.py`, où `MODELES` décrit chaque vaisseau par ce qu'il doit faire, et `VARIANTES` ce qui change en d'autres mains. `composer(modele)` en tire un plan étanche et alimenté, au format de `Vaisseau.exporter()`.
- `chantier/conversions.py` : l'autre version de chaque mission, vaisseau ou habitat.
- `chantier/evenements.py` : `GESTES` et `SUITES`, assemblés avec les évènements de `societe/evenements.py`.
- Ajouter une mission ou un vaisseau, c'est ajouter une ligne à une table. `tests/test_flotte.py` vérifie qu'elle se joue.
