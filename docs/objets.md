# Objets et drones

Chaque technologie propre au-delà du palier 0 débouche sur au moins deux objets : elle en ouvre certains, elle en améliore d'autres. Le code est dans [`objets/`](../objets), sans dépendance.

```
python3 -m objets                       # combien d'objets de chaque type
python3 -m objets techno fusion_pulsee  # ce sur quoi débouche une technologie
python3 -m objets fiche laser_leger     # un objet
python3 -m objets modeles               # les drones courants
python3 -m objets plan ligne            # le plan d'un drone, case par case
python3 -m objets arme canon_rail tourelle 2
python3 -m objets missiles              # les munitions assemblées
python3 -m objets drone chassis_leger tuyere_chimique reservoir_drone pile_drone cerveau_simple canon_court
```

Sur la base de #140 après #141, le lecteur renvoie 824 entrées. Pour le décompte du catalogue installé, utiliser `python3 -m objets`.

| Famille | Nombre | Famille | Nombre |
|---|---:|---|---:|
| Salles du vaisseau | 109 | Matériel de salle | 146 |
| Métiers | 61 | Outils personnels | 50 |
| Salles de station | 72 | Matériel de station | 41 |
| Armes | 42 | Défenses et leurres | 27 |
| Composants de drone | 85 | Pièces de munition | 33 |
| Détecteurs | 18 | Furtivité | 10 |
| Caméras | 22 | Liaisons | 19 |
| Objets existants reliés aux technologies | 89 | | |

### Améliorations et fabrication

Le numéro de version compte les aides distinctes connues. Consulter `Objet.aides_pour(propriete, sues, materiau=...)` pour les sources effectives. Une sixième aide compatible peut encore améliorer l'efficacité du leurre `silence` contre les missiles sans augmenter celle contre les projectiles cinétiques. Aucune courbe universelle de doublement ne s'applique.

Le [fichier des propriétés](../objets/donnees/proprietes.txt) précise les associations de certaines fiches. Chaque ligne prend la forme `objet | grandeur | aide1 aide2`. Pour les grandeurs physiques des composants et munitions listées dans `DIMENSIONNEES`, écrire l'effet technologique à lire, par exemple `reacteur_drone | energie | cycle_brayton:energie nucleaire_electrique:reacteur_fission.energie`. Le champ `usage` conserve un lien de conception sans gain chiffré. Le moteur à procédé garde son propre calcul. Les autres fiches gardent la portée historique des aides à l'échelle de l'équipement.

Les effets identifiés portent sur le nominal. Leur valeur de fabrication provient de la partie et de la maîtrise du procédé. L'arrondi final peut masquer un petit gain. La [proposition S6](echange/codex/sessions/LV-S6-20270101-rendements.md) détaille les compromis et la calibration à revoir avec Catalogue et S2. La [première proposition](echange/codex/s6-ow010-proprietes-2027-01-01.md) reste consultable pour l'historique.

Un plan dessiné décrit ce qu’on souhaite construire. À la fabrication, les pièces, le châssis et les emports d’un drone conservent leurs valeurs et leurs sources. Les procédés de résistance installés à cette date s’appliquent aux pièces faites du matériau concerné. Les salles et matériels achetés par la commande `amenager` gardent aussi leur fiche jusqu’au démontage. Une découverte ultérieure ne transforme aucun de ces exemplaires.

## Armes et défenses

Six genres d'armes : cinétique, faisceau, missile, essaim, brouilleur, intrusion. Huit genres de défenses : canon, laser, antimissile, leurre, bouclier, blindage, durcissement, garde IA. Chaque défense a une efficacité de 0 à 1000 contre chaque genre d'arme. Aucune ne pare tout. Plusieurs défenses se complètent : chacune agit sur ce que les autres laissent passer.

### Familles

Les familles d'armes et leurs défauts s'inspirent d'Aurora 4X. Les chiffres sont à nous.

| Famille | Force | Faiblesse |
|---|---|---|
| Laser | touche aussitôt, perce, ignore le bouclier magnétique | faiblit avec la distance |
| Canon électromagnétique | frappe aussi fort de loin | un obus s'esquive |
| Obus guidé | corrige sa route | cher, frappe moins fort |
| Canon à cadence rapide, grenaille | arrêtent missiles et essaims | ne percent rien, portée courte |
| Plasma | dévastateur | de tout près seulement |
| Faisceau de particules | même force au bout de sa course, grille l'électronique | arrêté par un bouclier |
| Muons | ignorent bouclier et blindage | peu de dégâts, arme lourde et tardive |
| Micro-ondes | trois fois plus efficaces contre un bouclier, endorment les machines | rien contre la coque |
| Missiles | portée, choix de la charge | se comptent, s'interceptent, se trompent de cible |

La même arme se monte **fixe**, **en tourelle** (suit une cible rapide), **jumelée**, **quadruple**, **dans l'axe** (plus forte, une seule, droit devant), **compacte** (légère et lente) ou **en caisson** (tout part d'un coup).

### Qui décide du tir

| Conduite | Précision | Avant de tirer | Risque |
|---|---|---|---|
| À la main | normale | 10 s | l'erreur humaine |
| Assistée | +15 % | 5 s | faible |
| Sous veto : la machine tire si personne ne dit non | +25 % | 3 s | un intrus peut s'en servir |
| Autonome | +35 % | 1 s | se trompe plus, se pirate mieux, demande un titre |
| En réseau | +50 % | 1 s | toute l'escadrille se trompe ensemble, demande un titre |

### Armes politiques

Quatre régimes : `nucleaire`, `antimatiere`, `relativiste`, `autonome`. La technologie et l'argent ne suffisent pas, pour personne : ni le bord, ni un port, ni un tiers. Il faut un titre, que donne `societe/arsenal.py` : autorisation, partage, parrain ou vol. La fission militaire est connue de tous dès le départ ; seul le titre manque.

### Assembler une munition

Un corps, un moteur, une charge, un nez, et ce qui tient encore dedans : réservoir, tri des leurres, guidage final, seconde chance, leurres, jets de gaz froid, peau furtive, têtes multiples. Chaque pièce prend de la place et du poids. Le résultat s'emploie partout où l'on attend une arme. À quai, le bord dessine les siens : voir [l'armurerie](armurerie.md).

### Quand une arme arrive

Une partie des technologies militaires de paliers 1 et 2 manque encore au monde au départ, et chaque filière avance à son rythme, de trois fois plus lent à trois fois plus rapide. Sur seize parties, le laser ultraviolet arrive entre 2155 et 2223, les têtes multiples entre 2155 et 2214. Les antimissiles, le guidage autonome et le tir rapproché sont toujours connus.

## Voir et se cacher

On se trahit par six canaux : la chaleur, la lumière renvoyée, l'écho radar, les émissions, le sillage du moteur et les neutrinos du réacteur. Un détecteur n'en lit qu'un.

- **Passifs** : infrarouge, télescope, goniomètre, radar passif, récepteurs dispersés, pisteur de sillage, neutrinos. Ils ne se montrent pas.
- **Actifs** : radar, maser, laser, polarimètre, radar à photons corrélés. Ils éclairent, et on les entend de plus loin qu'ils ne voient.

La portée d'un détecteur passif suit la racine carrée de la signature, celle d'un actif sa racine quatrième. Un vaisseau moteur allumé se voit à 60 000 km. Froid, peint et de profil, il reste incertain vers 20 000 km. Il ne disparaît jamais.

| Contre-mesure | Ce qu'elle cache | Son prix |
|---|---|---|
| Radiateurs rentrés | la chaleur, de partout | elle s'accumule |
| Radiateurs orientés | la chaleur, d'un seul côté | on brille davantage de l'autre |
| Peinture absorbante, revêtements | radar, un peu la lumière | la coque chauffe un peu plus |
| Antennes muettes | les émissions | on parle moins |
| Tuyère diluée | le sillage | de la masse et de l'énergie |
| Module de furtivité | presque tout, à moitié | lourd, tardif, gourmand |

Les munitions chercheuses suivent la chaleur, l'écho radar, les émissions, ou les trois premiers sens à la fois. La furtivité baisse leur guidage. Contre un missile antiradar, il suffit de se taire.

**Leurres.** Une IA compare et finit par trouver le vrai vaisseau, d'autant plus vite qu'elle lit plusieurs canaux. Au bout de deux minutes face à une bonne IA, un leurre simple ne vaut presque plus rien, un leurre calibré par ordinateur tient à moitié. Un leurre conduit par algorithme échange son rôle avec le vaisseau et tient dix minutes, si le bord a la puissance de calcul.

**Par étapes.** Le jeu montre ces règles une à une, selon ce que le bord connaît : voir et être vu, se faire discret, choisir ses yeux, tromper, tromper une machine. Un adversaire n'a jamais plus d'une étape d'avance.

Dans `objets/detection.py` : `signature(etat)`, `distance_detection`, `chance_detection`, `chance_impact`, `credibilite`, `etape(sues)`, `etape_adverse`. Distances en km, temps en secondes, chances sur 1000. Les mêmes fonctions servent aux deux camps. Les portées sont réglées pour le combat du jeu, pas pour le réalisme.

## Un drone

Un châssis, puis ce que l'on y attache : moteur, réservoir, énergie, radiateur, roues d'inertie, capteurs, IA, liaison, armes, défenses. Les masses, les poussées, les puissances et les couples s'additionnent. Le reste s'en déduit :

- **accélération** : poussée divisée par la masse, limitée à 9 g s'il y a un pilote ;
- **réserve de vitesse** : équation de Tsiolkovski, avec la poussée et le jet que donne [le modèle des vaisseaux](moteurs.md) ;
- **demi-tour** : l'inertie, qui croît avec la masse et la longueur, contre le couple ;
- **chaleur** : ce qui n'est pas évacué s'accumule, et le drone doit cesser le feu après quelques pas ;
- **signature** : la chaleur, la taille et les émissions.

Un drone est refusé, avec la raison, s'il manque d'attaches, de charge utile, d'énergie, de moteur, d'ergols, ou de quelqu'un pour le conduire.

Les adversaires sont faits des mêmes composants. La guerre électronique marche donc dans les deux sens : on y résiste en se protégeant, ou avec une IA capable de finir seule.

### L'atelier : construire case par case

`objets/atelier.py` construit un drone comme `chantier/vaisseau.py` construit un vaisseau, avec ses propres pièces. Le châssis donne une grille, de 4 à 40 cases, l'avant en haut.

- Un moteur se pose là où son jet peut sortir. Armes, yeux et radiateurs touchent l'extérieur.
- Une arme ne tire que des côtés où elle voit le vide. Un affût voisin en fait une tourelle ou une arme axiale.
- Une masse mal répartie coûte de l'accélération. L'inertie suit la place réelle des pièces.
- Un cerveau collé à un réacteur chauffe et perd un quart de ses moyens.
- Un coup touche d'abord ce qui est devant. Une plaque encaisse pour ce qu'elle cache, une soute à munitions touchée blesse ses voisines.
- **Un drone porte des armes et d'autres drones**, eux-mêmes construits ici. Trois étages au plus, avec les systèmes gigognes.

Les adversaires ont des plans faits de la même façon : `atelier.modele(id)`.

## Propulsions et accélération

Les propulsions d'appoint et de translation sont solides (propergol, hybride, poudre à commande électrique), liquides (hydrogène, méthane, ergols hypergoliques, détonation tournante), à gaz froid ou électriques (effet Hall, magnétoplasma, gouttelettes, arc). Leurs améliorations sont décrites dans [technologies.md](technologies.md).

Onze propulsions théoriques s'ajoutent à la fusion, chacune avec son principe : eau salée nucléaire, explosions extérieures, voile à micro-ondes, laser à photons recyclés, voile à fragments, piste d'ergols, voile magnétique poussée par des ions, chapelet de projectiles, collecteur interstellaire, fusée photonique, trou noir. Aucune ne dépasse la lumière. Les cinq dernières ont une date plancher, entre 2180 et 2250. La nef à 99 % de la lumière peut venir de quatre voies différentes selon la partie.

Neuf avancées permettent des manœuvres impossibles aujourd'hui, toujours sans dépasser la lumière. Six s'écrivent `agencement.CLE` et ouvrent une règle de vol dans `chantier/propulsions.py` : `relais_direct`, `ensemble`, `inversion`, `orientable`, `voile_vive`, `appui`. Changer de façon de voler en route n'en demande aucune.

| Technologie | Palier | Ce qu'elle permet |
|---|---|---|
| `relais_moteurs` | 2 | passer d'un moteur à l'autre sans arrêt |
| `jets_opposes` | 2 | freiner sans se retourner |
| `moteurs_accordes` | 3 | allumer ensemble des moteurs différents |
| `jet_courbe` | 3 | pousser de côté avec le moteur principal |
| `voile_vive` | 3 | déployer une voile en pleine vitesse |
| `appui_interstellaire` | 4 | freiner ou tourner en s'appuyant sur le milieu interstellaire |
| `freinage_recupere` | 4 | recharger le bord en freinant |
| `poussee_repartie` | 4 | pousser dans toutes les directions |
| `corps_porte` | 5 | supporter dix fois la pesanteur, porté par un champ |

### Les montages selon la pesanteur

Un même équipement existe en cinq montages (`objets/configurations.py`). Les régimes sont `poussee` (un sol face aux moteurs, jusqu'à 1,5 g), `faible`, `forte`, `apesanteur` et `tambour`.

| Montage | Fonctionne en | Prix | Masse | Tient jusqu'à |
|---|---|---:|---:|---:|
| `fixe` | poussee, tambour | × 1 | × 1 | 1,5 g |
| `sanglee` | poussee, faible, apesanteur, tambour | × 1,25 | × 1,1 | 1,5 g |
| `renforcee` | poussee, forte, tambour | × 1,6 | × 1,5 | 6 g |
| `cardan` | comme sanglé, et quand le bas change de côté | × 1,8 | × 1,3 | 1,5 g |
| `integrale` | tout, dans toutes les directions | × 2,8 | × 1,7 | 8 g |

`fonctionne(config, regime, bas_change)`, `disponibles(sues)`, `moins_chere(regimes, sues)`, `prix(base, config)`, `masse(base, config)`. La paroi de fixation est à part, dans le plan. Les sangles existent dès le départ. Les bottes magnétiques et les sols magnétisés sont à découvrir (`bottes_magnetiques`, qui tiennent sur les portes et les métaux magnétiques, puis `sols_magnetiques`, plus efficaces) : avant cela on vit en apesanteur.

### Les caméras

Les objets de type `camera` sont les yeux de l'intérieur. Trois existent dès le départ : la caméra de coursive, la caméra infrarouge et la caméra à volet. Ensuite viennent les caméras intégrées à une porte, un pupitre, un lit de soin ou un casque, les blindées à réserve propre, le champ total, les caméras de robot et les marcheuses, la vision à travers les cloisons, la reconstitution des angles morts et les parois voyantes.

`objet.details["camera"]` donne à l'écran `portee` (cases), `angle` (degrés), `voit` (`visible`, `thermique`, `noir`), `lit` (reconnaît un visage) et `support` (`tuile`, `mur`, `casque`, `robot`, `drone`). `objets/cameras.py` répond à `voit(fiche, distance, ecart, noir, fumee, cloisons)`, `en_marche(fiche, etat, coupure)` et `integrees(tuile, sues)`. `intime` dit la gêne ressentie par l'équipage, de 0 à 5, et `suppose` la part de l'image qui est déduite et non vue.

### Ce que tient une pièce de drone

`objets/tenue.py` donne, en g, ce que chaque pièce supporte avant d'être abîmée. Le drone vaut sa pièce la plus fragile. `effort.py` s'en sert pour arrêter le pilote automatique et pour compter les dégâts.

| Ce qui compte | Effet |
|---|---|
| Nature de la pièce | de 9 g pour une voile à 30 g pour une plaque de blindage |
| Matériau | aluminium 1, titane 1,2, graphène 1,4, nanotubes 1,55, diamant 1,8 ; plus cher, et il faut la technologie |
| Attaches | une pièce lourde sur peu d'attaches, ou posée au bord, tient moins bien |
| Technologies | fixations et structure, aides visant `tenue_g` et procédés de résistance du matériau réellement employé |
| Qualité | de -10 à +10 %, fixée à la fabrication et gardée par la pièce |
| État | une pièce abîmée tient moins bien |

`Plan.forger(materiau, case)` change le matériau, `Plan.limite()` nomme la pièce la plus fragile. L'ossature à jonctions continues renforce tout le drone de 25 %.

### Le corps et la coque sous accélération

| Grandeur, en % | Ce qu'elle retarde |
|---|---|
| `endurance_g` | tous les effets à la fois |
| `conscience_g` | la paralysie et la perte de conscience |
| `souffle_g` | la gêne à respirer et l'embolie pulmonaire |
| `vaisseaux_g` | l'accident cérébral |
| `mobilite_g` | l'impossibilité de se déplacer et de travailler |
| `tenue_g` | l'arrachement des équipements et de la structure |

Les technologies de palier 0 font l'état de départ du vaisseau : leur effet n'est pas ajouté, ce sont les objets portés ou posés qui comptent. Existent dès le départ : habit compressif, siège couché, masque à pression positive, manœuvre de contraction, antihypertenseurs, vasopresseurs, fixations certifiées. L'antihypertenseur protège le cerveau mais fait s'évanouir plus tôt ; le vasopresseur fait l'inverse. Chaque voie a ensuite ses niveaux : habit intégral, à couches d'eau, puis qui devance la poussée ; respiration assistée, puis masque accordé ; antihypertenseur ciblé, puis chasseurs de caillots ; cadre de poussée, jonctions continues, structure qui se raidit, coque d'un seul cristal. Les moyens exotiques viennent en dernier : cœur auxiliaire, sommeil sous poussée, immersion totale, corps portés par le champ, champ de cohésion.

`endurance_g`, en %, dit ce qu'une salle, un matériel, un métier ou un outil ajoute à l'accélération qu'un corps supporte : siège moulé, cuve d'immersion, respiration liquide, injection, combinaison. Un vaisseau sans équipage n'en a pas besoin. Les voyages se calculent dans `chantier/propulsions.py`.

## Poids, encombrement, feu, usure

Tout ce qui se porte ou se range a une fiche physique : les objets du catalogue, les objets personnels, une quarantaine de marchandises (rations, sang, bouteilles, papier, ferraille) et les matériaux de l'atelier. Les valeurs sont dans `objets/donnees/physique.txt` ; celles des armes et des pièces de drone se déduisent de leur type et de leur masse. `python3 -m objets physique sang` affiche une fiche.

- **Porter** : jusqu'à 25 kg et 60 litres, une main suffit. Au-delà, il faut une personne de plus tous les 50 kg.
- **Ranger** : une case offre 1 500 litres. `conservation` dit ce que l'objet exige : ambiant, sec, froid, congelé, cryogénique, vivant ou blindé. La soute ordinaire ne convient qu'aux deux premiers, et jamais aux explosifs. `fixations` dit comment l'arrimer : casier, sangle ou berceau. Les locaux et les supports viennent de Codex, voir `11_rangements.txt`.
- **S'abîmer** : l'usage use (`usure`, en jours), le mauvais endroit gâte (`garde`, en jours), et chaque objet a ce qu'il craint : froid, chaud, vide, eau, rayons.
- **Brûler** : `inflammable` va de 0 à 100. `prend_feu` donne la chance par minute, `fumee` la chaleur dégagée et la toxicité.

Ces valeurs sont des conventions de jeu. Les règles à bord (qui porte, où l'on range, comment le feu se propage) sont dans `chantier/`.

## Pour les autres parties du jeu

| Appel | Rend |
|---|---|
| `objets.catalogue.de_techno(id)` | objets ouverts, objets améliorés |
| `objets.catalogue.accessibles(bord, titres)` | `{objet: "fabriquer" ou "acheter"}` |
| `objets.catalogue.fabricables(monde, lieu, titres)` | ce qu'un lieu sait faire aujourd'hui |
| `objets.catalogue.arme(id, sues)`, `defense(id, sues)` | valeurs de combat |
| `objets.catalogue.parade(genre, defenses)` | part arrêtée, sur 1000 |
| `objets.physique.physique(id)` | une fiche, lisible aussi comme un dictionnaire : poids, litres, conservation, inflammabilité, usure, mains, pile ; None pour une salle ou un métier |
| `objets.physique.abime`, `prend_feu`, `fumee` | l'état après quelques jours, le feu |
| `objets.armes.fiche(arme, monture, conduite, sues)` | portée, recharge, dégâts, chaleur, vitesse, étalement |
| `objets.armes.chance_toucher`, `degats` | pour ce qui se pointe ; les munitions chercheuses passent par `detection.chance_impact` |
| `objets.munitions.Munition(pieces, sues)` | une munition ; `.objet` s'emploie comme une arme |
| `objets.atelier.Plan`, `composer`, `modele`, `pieces` | construire un drone |
| `objets.drones.assembler(composants, sues)`, `modele(id, sues)` | un drone ; `.profil()` pour le combat |
| `objets.drones.groupe(drones)` | profil d'une escadrille |
| `objets.drones.gene(profil_a, profil_b)` | ce que A retire à B par brouillage |

`sues` est l'ensemble des technologies connues, donné par `objets.catalogue.sues(bord)`. `titres` est l'ensemble des régimes politiques détenus.

Les salles, le matériel, les métiers et les outils ne sont pas encore posés dans `chantier/` ni dans `societe/`. Les noms des salles du vaisseau peuvent changer avec le travail de Codex sur les locaux.

## Ajouter un objet

Une ligne dans `objets/donnees/` :

```
type | identifiant | nom | technologies | usage [valeurs]
```

Types : S salle, M matériel, P métier, O outil, H salle de station, E matériel de station, A arme, D défense, C composant de drone, T détecteur, F furtivité, U pièce de munition, X objet existant. Dans les technologies, `a, b/c, +d` veut dire a, et b ou c, et d l'améliore. Toutes les valeurs sont des conventions de jeu, à régler en jouant.
