# Les gens du bord et le commandement

Complète [Carrière et chantier](carriere_et_chantier.md) et [La vie à bord](vie_a_bord.md). Tout ce qui suit est jouable dans `chantier/`.

## 1. Ce que chacun est

Chaque personne naît avec tout cela, tiré de la graine de la partie :

- **quatre caractéristiques** : la constitution (tenue en g, convalescence, charges), l'intelligence (études, apprentissage), le charisme (commander, négocier, soigner) et l'agilité (piloter, tirer, réparer) ;
- **trente compétences**, de 0 à 1000, dont chacune sert quelque part ;
- **des traits**, comme loyal, félon, discipliné, avare ou rancunier ;
- **des idées politiques, une religion ou aucune, une orientation, un état de santé**, et parfois **des amis bien placés**.

**Le dossier n'en montre presque rien** : les formations validées et une appréciation. Le reste se découvre, un fait à la fois, en convoquant la personne (`convoquer NOM`), ou par votre second quand vous en avez un. Un homme qui a des amis bien placés a un dossier plus flatteur qu'il ne le mérite, et coûte cher à renvoyer.

| Compétence | Sert à |
|---|---|
| Vol | esquiver et piloter en combat |
| Navigation spatiale | raccourcir le transit |
| Conduite des moteurs | tenir le poste des moteurs |
| Propulsion spatiale | ralentir l'usure des moteurs |
| Mécanique | travailler plus vite au chantier |
| Électronique | détecter en combat |
| Réparation | réparer en sortie dans l'espace |
| Informatique | pirater et se défendre |
| Intelligence artificielle | conduire les drones et les tirs assistés |
| Communication | parler aux ports et aux adversaires |
| Histoire terrienne | reconnaître un faux |
| Politique | gagner plus d'influence en mission |
| Négociation | obtenir de meilleures indemnités |
| Gestion de l'équipage | encadrer plus de monde |
| Systèmes de survie | tenir quand l'air ou l'eau manque |
| Soins | raccourcir les convalescences, même celles de l'esprit |
| Premiers secours | stabiliser un blessé grave |
| Médecine | découvrir l'état de santé réel |
| Chirurgie | éviter les séquelles |
| Recherche | étudier plus vite les technologies |
| Armement | garder les armes prêtes |
| Missiles | guider les salves |
| Lasers | tirer au laser |
| Armes à projectiles | tirer au canon |
| Drones | mener l'escadrille |
| Furtivité | ne pas être vu, dans l'espace ou à pied |
| Combat au corps à corps | se battre dans une coursive |
| Combat à distance | tenir une position |
| Fusils | tirer de loin à l'abordage |
| Pistolets | tirer dans un couloir |

## 2. Les entraînements

Tout le monde a la formation de pilote de chasse, qui fait tenir 2 g de plus. `entrainer spatial NOM` prépare au vol spatial, qui en fait tenir 3. On peut aussi entraîner n'importe quelle compétence (`entrainements`). Les places sont comptées, et celui qui s'entraîne travaille moins. Un maître à bord fait progresser plus vite.

## 3. Ce qui les lie

Amis, couples, rivaux, ennemis, maître et élève, chef et équipier : ces liens naissent du caractère, des idées et des quarts partagés, et ils bougent seuls.

**Vos décisions ont des témoins.** Punir quelqu'un blesse ses amis et réjouit ses ennemis. Promouvoir fait un jaloux. Ne rien dire après une faute déçoit les plus disciplinés. Un choix de mission plaît au militariste et heurte le pacifiste ; trahir un pays touche ceux qui en viennent. Un bord qui n'a plus confiance finit par se soulever. Les travaux laissés de côté faute de bras usent la confiance plus que tout le reste : embauchez à temps.

## 4. Commander

Vous pouvez tout ordonner vous-même, à tout le vaisseau. Un officier rend son domaine plus efficace. Un sous-officier sous ses ordres encore plus. Un très mauvais officier nuit. `domaines` montre qui relaie quoi.

Au départ, vous n'avez aucun officier, seulement Pavel, sous-officier, au mess. Les postes s'ouvrent avec votre grade.

**En transit**, l'IA tient le cap. Avec un officier de navigation, le trajet est plus court et les imprévus coûtent bien moins de jours.

## 5. Au port

| Commande | Effet |
|---|---|
| `vivier` | ceux qui cherchent un embarquement dans ce port |
| `engager N [POSTE] [credits]` | les prend à bord, contre de l'influence ou des crédits |
| `renvoyer NOM` | débarque quelqu'un, contre de l'influence |

## 6. La discipline

`manquements` liste les fautes connues. `punir NOM PEINE` : blâme, corvée, retenue sur la paie, arrêts, ou perte de grade. Punir quelqu'un sans faute connue coûte cher à la confiance de tous. `ecouter NOM` l'envoie parler au médecin.

## 7. Vos fautes à vous

Quand une faute est apprise, sa gravité décide : un blâme, une perte d'influence, la perte d'un grade, ou le renvoi de l'ONU. Le renvoi laisse le choix : confier le vaisseau à quelqu'un du bord, qui commence lieutenant et ne garde que ce navire, ou refuser et continuer sous un autre pavillon, sans pavillon, ou sous pavillon noir.

**Corsaire en secret.** On peut prendre une lettre de course et rester officier de l'ONU aux yeux de tous. Les soupçons montent. `pretexte MOTIF` invente une avarie ou une quarantaine pour ne parler qu'à distance ; un prétexte déjà servi ne prend plus. Démasqué, vous perdez l'ONU.

## 8. Pour développer

- `chantier/personnes.py` : `de(c, nom)`, `aptitude(c, compétence, nom)`, `au_combat(fiche, geste, métier)`, `decouvrir`, `entrainer`.
- `chantier/relations.py` : `nature(c, a, b)`, `loyaute(c, nom)`, `reagir(c, acte, cible)`, `juger_choix(c, effets)`.
- `chantier/commandement.py` : `droit(c, quoi)`, `vivier`, `engager`, `renvoyer`, `punir`, `domaines`, `efficacite`, `ordre_par`, `sanctionner(c, gravité, motif)`.

## 9. Limites actuelles

- Les écrans de la page web ne montrent pas encore le vivier, les punitions ni les entraînements : tout passe par les commandes.
- L'équilibre a été réglé sur douze carrières automatiques de cinq ans. Un capitaine qui néglige son bord connaît souvent une mutinerie dès la troisième année.
