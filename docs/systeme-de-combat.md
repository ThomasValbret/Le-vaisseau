# Système de combat : analyse du document préparatoire

Un document préparatoire a été écrit avec Mistral (branche `vibe/systeme-combat-1cce6e`) : 22 sections, 168 objets et 56 technologies. Cette page en garde ce qui sert, corrigé et vérifié dans le code. Elle remplace le document d'origine.

**Verdict : retenu en partie.** Le recensement est juste et deux idées sont neuves. Les objets et les technologies ne peuvent pas entrer tels quels.

## Ce qui existait déjà

Ces sections décrivent le jeu tel qu'il est. Les règles vivent dans une seule page chacune, à lire de préférence.

| Sujet du document | Où c'est réglé |
|---|---|
| Élan, capteurs, solution de tir, leurres, plusieurs adversaires (2, 3, 4, 11) | [Combat spatial](combat-spatial.md) |
| Fabrication des missiles et des drones (4.3, 6.1, 19) | [Armurerie](armurerie.md) |
| Qui nous voit, pourquoi il vient, comment l'éviter | [Avant un combat](approches.md) |
| Qui est à son pupitre quand le combat commence, et l'ordre « aux postes de combat » | [Aux postes de combat](postes_de_combat.md) |
| Tirs qui arrivent des jours plus tard | [Tirs lointains](tirs-lointains.md) |
| Parois, plaques, matériaux (17.1) | [Catalogue des pièces](pieces.md) |
| Corps, lésions, soins (18) | [Santé](sante.md) |
| Stress et traumatismes (9.3, 18.4) | [Santé psychique](sante-psychique.md) |

La pause sur événement et le délai de réaction (1.2) existent aussi, dans `espace.avancer`.

## Ce qui est entré dans le jeu

**La coque protège ce qu'elle couvre (17).** Le document demandait que le matériau et l'épaisseur décident des dégâts. En le vérifiant, on a trouvé un vrai trou : en combat, le blindage du bord comptait pour zéro. Les plaques achetées au chantier ne protégeaient rien derrière elles.

- Chaque machine visée a devant elle ses six cases de coque les plus proches. Leur matière, leur épaisseur, leurs plaques et leur état comptent, en moyenne.
- La référence est la coque nue d'aluminium de La Parole : les dégâts des armes la comptent déjà. Sans plaque, la coque ne change donc rien.
- Une paroi percée ne protège plus. Une arme perforante ignore une part du blindage, comme avant.
- La fiche d'une case de coque dit ce qu'elle épargne et ce qu'il y a derrière.

**Un missile n'explose pas toujours sur sa cible.** Dans le vide, rien ne porte ni ne freine le souffle. Les gaz et les éclats s'écartent à 2,5 km/s, tout en gardant l'élan du missile.

- Le choc se calcule avec la vitesse relative : le vecteur du missile moins celui du vaisseau.
- Partie trop tôt, la charge s'étale. Deux millisecondes d'avance font un nuage de cinq mètres de rayon ; au-delà, le vaisseau n'en reçoit plus qu'une part.
- Partie trop tard, elle a déjà dépassé la cible. À 45 km/s, ses éclats s'éloignent avec elle et ne touchent rien. À moins de 2,5 km/s, ils reviennent, moins vite.
- La même règle vaut pour nos missiles et pour les leurs. Les têtes nucléaires et à faisceau n'y sont pas soumises.

**L'arme décide de la blessure (18.2).** Le tableau du document, pris tel quel, tuait en un jour tout blessé par éclat, même léger. On sépare maintenant trois cas.

- **De plein fouet** : la personne était sur la trajectoire même. Elle meurt sur le coup. C'est rare, environ 2 % des blessés : un corps de 0,7 m² dans une salle de 36 m².
- **Le souffle** transmis par la coque donne une contusion du thorax. **Les éclats** percent la partie qu'ils trouvent. Au contact, c'est l'un ou l'autre ; de plus loin, il ne reste que les éclats.
- **Un laser ou un plasma** brûle, **un faisceau de particules** irradie.

La paroi affaiblit tous ces coups, sauf le plein fouet, qu'elle rend seulement plus rare.

**La doublure antiéclat.** Chaque plaque de blindage a derrière elle 20 mm de feutre d'aramide. Elle retient huit éclats sur dix quand la paroi est intacte, et elle isole du froid. Elle n'arrête pas le souffle.

**Les premiers secours.** Un voisin comprime aussitôt ce qui saigne au-dehors. Un petit saignement se bouche seul. Un pansement déjà posé n'est plus raccourci par la visite du médecin : ce défaut tuait des blessés soignés.

| Blessure | Souffle | Éclats |
|---|---|---|
| légère (200 sur 1000) | 8 survivants sur 8, 1 à 2 jours | 8 sur 8, moins d'un jour |
| moyenne (400) | 8 sur 8, 5 jours | 7 sur 8, 3 à 4 jours |
| grave (640) | 0 sur 8 | 3 sur 8, 10 jours |

Deux jours après la blessure, huit personnes par case, équipage à bord.

Six combats de carrière contre un chasseur, mêmes graines :

| Version | Dégâts aux machines, en moyenne |
|---|---|
| avant, coque nue | 1 115 |
| maintenant, coque nue | 1 054, car une charge sur vingt part trop tard et ne touche rien |
| maintenant, 100 mm d'acier devant les machines vitales (29 cases, 91 t) | 938, soit 11 % de moins que nue |

Six combats donnent un ordre de grandeur, pas une statistique. La précision de la fusée, la surface du vaisseau et l'efficacité de la doublure sont des choix d'équilibre. Une première version, où une charge sur neuf partait trop tard, affaiblissait trop les salves : cinq missiles de série ne détruisaient plus un chasseur.

**Corrigé par rapport au document.** Sa formule de perforation divisait des joules par une résistance multipliée par des millimètres, puis ajoutait des kilos. Les unités ne s'accordent pas. On utilise la règle de `pieces.traverser`, qui sert déjà aux chocs.

## Essayé, puis écarté

**Faire entrer le coup par la case qui protège.** Deux missiles passaient souvent au même endroit : la salle se vidait, et deux combats sur six étaient perdus au lieu d'aucun. Le point percé reste donc tiré sur toute la coque. Des combats plus durs restent possibles : une rencontre à l'aveugle peut être très punitive, et l'univers garde la trace d'une défaite.

**Les armes chimiques et biologiques.** Deux familles de plus, interdites partout et pourtant répandues : au départ, près d'une organisation de la Ceinture sur deux en détient, le plus souvent en secret. Le bord ne peut en charger qu'avec un titre, comme pour le nucléaire.

- Une charge chimique répand du sarin. La dose suit la gravité du coup : une égratignure gêne quelques heures, un coup grave fait tomber la respiration de moitié, sans tuer d'office.
- Une charge biologique sème une bactérie, qui met des jours à se déclarer. Elle ne blesse pas : elle se multiplie.
- **Une tenue d'EVA protège entièrement.** C'est la seule protection pour l'instant. Les antidotes existent dans le moteur de santé, mais personne ne les donne encore.

Savoir qui en détient relève du renseignement, traité dans son propre chantier.

## Pourquoi les 168 objets n'entrent pas tels quels

L'audit joint au document annonçait la conformité, mais n'avait lancé que deux fichiers d'essais. En lançant ceux des munitions et des missiles, et en montant les pièces une à une :

- **Entrer en combat plante** dès que certains nouveaux leurres sont connus : leur `niveau` (`chaud`, `actif`, `sillage`, `neutrino`, `arme`) n'existe pas dans `objets/detection.py`.
- **Des pièces font planter l'atelier ou ne poussent pas.** `guidage_radio_humain` et `chassis_essaim` lèvent une erreur. `moteur_fusion_munition` et `propulseur_double_etage` donnent 0 g : leur poussée est de 2 ou 3 N au lieu d'environ 200 000.
- **Les nez neufs ne voient rien**, parce qu'ils écrivent `chercheur` au lieu de `canal`.
- **Beaucoup d'attributs ne sont lus par aucun code** : `guidage`, `inertiel`, `taille`, `derive`, `programme`, `redondance`… L'objet ne fait qu'ajouter du poids.
- **Des armes ne tirent jamais** : `canon_ondes_grav`, `maser_combat`, `canon_sonique` et `missile_viral` ne sont ni dans `MISSILES` ni dans `CANONS`.
- **Les missiles biologique et chimique n'ont aucun régime politique.** Un vaisseau de l'ONU pourrait les charger sans que personne ne réagisse.
- **Deux armes contredisent la physique du jeu** : un canon sonique dans le vide, et des ondes de gravité utilisables à bord.
- **Les technologies sont des pourcentages** (`missiles+8`), alors que le document promet des paramètres physiques. L'arbre est plafonné à 1 400 : chacune en retire une autre.

## Ce qui vaut d'être fait ensuite

Dans cet ordre, une règle à la fois, avec son essai. Un objet n'entre que lorsque le code lit ce qui le distingue.

1. **Le guidage comme vraie règle (19)** : inertiel, sur faisceau, relayé par un drone, ou tenu par un humain à la radio. Ce dernier ne se pirate pas, mais dépend de la liaison et du délai.
2. **Les étages programmés d'un missile** : pousser, se taire, rallumer. C'est la suite des départs à froid.
3. **Des capteurs dimensionnés** : taille, puissance et portée au choix, comme les missiles et les drones à l'armurerie.
4. **La chirurgie à l'infirmerie** : une hémorragie interne grave tue encore à coup sûr, car personne n'opère.
7. **Les parois face aux impulsions électromagnétiques** : une paroi conductrice protège l'électronique, une paroi isolante non.
8. **La relève après une défaite** : un nouveau commandant, ailleurs, dans un vaisseau plus avancé, et un univers qui garde la blessure.

Les fichiers d'essais à lancer pour toute nouvelle arme ou pièce de munition : `test_objets`, `test_filiere`, `test_munitions`, `test_missiles`, `test_arsenal`, `test_engins`, `test_armurerie`, `test_veille`.
