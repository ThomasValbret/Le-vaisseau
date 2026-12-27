# Comment pousse chaque moteur

21 moteurs, 54 façons de pousser, et des dizaines de versions de chacun. Aucune poussée n'est écrite à la main : elle sort d'un modèle physique (`chantier/modeles_moteurs.py`) à partir de la masse installée. Aucun moteur n'est favorisé : le même calcul de vol les juge tous.

En jeu :

- `procedes` : les façons de pousser des moteurs du bord ; `procedes tout` : toutes ;
- `procede nucleaire particules` : remonter un moteur autrement. Il faut avoir installé la technologie, être à quai, avoir un bon mécanicien, et deux jours.

## Ce qui limite chaque famille

| Famille | D'où vient l'énergie | Ce qui la limite | Quand le moteur grandit |
|---|---|---|---|
| Chimique | le carburant lui-même | l'énergie par kilo : jet = √(2 × rendement × énergie) | rien ne change, on en met plus |
| Thermique | un cœur de fission qui chauffe de l'hydrogène | la température que le cœur supporte | mieux : la masse critique et l'écran pèsent moins en proportion |
| Électrique | le réacteur du bord | le courant, et ce que coûte chaque ion | rien ne change, on en met plus |
| Fusion | le plasma | les watts par kilo, dont une part sert à tenir le plasma | mieux : cette part diminue |
| Fragments de fission | les éclats eux-mêmes | la masse critique : en dessous, il ne marche pas | beaucoup mieux |
| Explosions | des charges jetées derrière | l'énergie de la charge, la part récupérée, ce que la plaque encaisse | mieux : une plaque large attrape plus de plasma |
| Voiles et faisceaux | le Soleil ou un émetteur | poussée = puissance ÷ vitesse du faisceau, deux fois | une voile solaire, oui ; dans un faisceau, non, elle partage la même lumière |

Les drones et les missiles passent par le même calcul, à leur taille (`objets/moteurs.py`). Dans `objets/donnees/`, une pièce dit seulement `procede=propulseur_solide:poudre` : sa masse et ce modèle donnent le reste, et les technologies y changent les mêmes composants que sur un vaisseau. Un missile taille sa poudre pour brûler six fois plus vite (`vif=6`) : la poussée est six fois plus forte et six fois plus brève, le jet ne change pas.

Une règle vaut pour tous : **puissance du jet = poussée × vitesse du jet ÷ 2**. À puissance égale, pousser deux fois plus fort veut dire jeter deux fois moins vite, donc brûler quatre fois plus par seconde.

## Des versions par dizaines

Un moteur se choisit aussi composant par composant : l'ergol, la grille, les aimants, la cathode, la turbine… Chaque choix change les nombres que lit le modèle, jamais la poussée directement. Un ergol plus léger fait donc un jet plus rapide **et** un rendement plus bas, sans que personne ne l'ait écrit.

- `versions` : les composants montés à bord ; `versions reacteur` : tous les choix d'une pièce, et ce que chacun donnerait sur ce vaisseau ;
- `version reacteur aimants haute_temperature` : changer un composant, deux jours à quai, avec un bon mécanicien.

Le premier choix de chaque composant est le plus bas : tout chantier sait le faire. Presque tous les autres demandent une technologie installée. Une pièce **livrée** dans une version plus haute n'exige pas la technologie : il faut la connaître pour changer la pièce, pas pour s'en servir.

| Pièce | Versions | Composants |
|---|---|---|
| Moteur chimique | 216 | **ergols** : méthane et oxygène, hydrogène et oxygène (`moteur_hydrogene`), un seul liquide, sans poison (`monergol_propre`)<br>**chambre** : cuivre refroidi, alliage réfractaire (`alliage_refractaire`), composite gradué (`composites_gradues`)<br>**tuyère** : cloche, noyau central (`tuyere_noyau`), cloche dépliante (`materiaux_memoire`)<br>**pompes** : turbopompes à gaz, pompes électriques (`pompes_electriques`), roues en verre métallique (`verre_metallique`) |
| Propulseurs à poudre | 81 | **grain** : canal en étoile, combustion lente (`propergol_pilotable`), blocs coulés en couches (`chimie_robotisee`)<br>**liant** : caoutchouc et aluminium, liant qui brûle aussi (`conception_materiaux`), hydrures de métal (`hydrures`)<br>**enveloppe** : acier, fibre tressée (`reservoirs_tresses`), nanotubes (`nanotubes`) |
| Moteur nucléaire thermique | 729 | **gaine** : gaines au niobium, carbure de zirconium (`alliage_refractaire`), tantale et hafnium (`composites_gradues`)<br>**cavité** : gaz qui tourne, tourbillon surveillé (`sondes_plasma`), uranium tenu par un champ (`aimants_haute_temperature`)<br>**réflecteur** : béryllium, réflecteur dessiné (`metamateriaux`), cœur aux actinides (`reacteur_surcritique_actinides`)<br>**canaux** : canaux droits, mousse de métal (`mousse_metallique`), canaux calculés (`conception_materiaux`)<br>**écran** : acier au bore, couches de polyéthylène (`polyethylene`), écran gradué (`blindage_gradue`) |
| Moteurs ioniques | 144 | **grilles** : molybdène, alliage réfractaire (`alliage_refractaire`), graphène empilé (`graphene`), carbone diamant (`carbone_diamant`)<br>**gaz** : xénon, mercure, krypton (`gaz_communs`), iode solide (`iode_solide`)<br>**alimentation** : transformateurs refroidis à l'eau, câbles supraconducteurs (`aimants_haute_temperature`), bobine de réserve (`stockage_smes`), branchement direct sur le réacteur (`conversion_directe`) |
| Moteurs à effet Hall | 144 | **canal** : nitrure de bore, parois à l'ombre du champ (`ecran_magnetique_moteur`), canaux emboîtés (`conception_materiaux`), parois de diamant (`carbone_diamant`)<br>**cathode** : cathode creuse, cathode durable (`cathodes_durables`), pointes de nanotubes (`nanotubes`)<br>**alimentation** : transformateurs refroidis à l'eau, câbles supraconducteurs (`aimants_haute_temperature`), bobine de réserve (`stockage_smes`), branchement direct sur le réacteur (`conversion_directe`) |
| Moteur à magnétoplasma | 384 | **aimants** : bobines refroidies, bobines à haute température (`aimants_haute_temperature`), bobines sans froid (`supraconducteur_ambiant`)<br>**récupération** : aucune, gaz préchauffé, ionisation froide (`plasma_non_thermique`), courant repris dans le jet (`conversion_mhd`)<br>**cathode** : tungstène, cathode durable (`cathodes_durables`), lithium coulant (`fluides_vide`)<br>**alimentation** : transformateurs refroidis à l'eau, câbles supraconducteurs (`aimants_haute_temperature`), bobine de réserve (`stockage_smes`), branchement direct sur le réacteur (`conversion_directe`) |
| Moteur à fusion | 360 | **combustible** : deutérium et tritium, deutérium et hélium 3 (`fusion_d_he3`), fusion catalysée (`fusion_catalysee`)<br>**divertor** : tungstène, lithium coulant (`fluides_vide`), nappe magnétique (`nappe_magnetique`)<br>**aimants** : bobines au niobium, bobines à haute température (`aimants_haute_temperature`), bobines sans isolant (`bobines_nues`), bobines sans froid (`supraconducteur_ambiant`)<br>**pilotage** : automates à seuils, plasma prévu par une IA (`fusion_pilotee_ia`), sondes dans le plasma (`sondes_plasma`) |
| Moteur à plasma dense | 216 | **chauffage** : antennes radio, impulsions courtes (`plasma_non_thermique`), faisceaux de neutres (`accelerateurs_compacts`)<br>**divertor** : tungstène, lithium coulant (`fluides_vide`), nappe magnétique (`nappe_magnetique`)<br>**aimants** : bobines au niobium, bobines à haute température (`aimants_haute_temperature`), bobines sans isolant (`bobines_nues`), bobines sans froid (`supraconducteur_ambiant`)<br>**pilotage** : automates à seuils, plasma prévu par une IA (`fusion_pilotee_ia`), sondes dans le plasma (`sondes_plasma`) |
| Moteur à fusion pulsée | 432 | **allumeur** : lasers à diodes, faisceaux d'ions (`accelerateurs_compacts`), laser ultraviolet (`laser_ultraviolet`), laser à rayons X (`laser_rayons_x`)<br>**bille** : glace de deutérium et tritium, billes de série (`cibles_fusion`), deutérium et hélium 3 (`fusion_d_he3`)<br>**aimants** : bobines au niobium, bobines à haute température (`aimants_haute_temperature`), bobines sans isolant (`bobines_nues`), bobines sans froid (`supraconducteur_ambiant`)<br>**pilotage** : automates à seuils, plasma prévu par une IA (`fusion_pilotee_ia`), sondes dans le plasma (`sondes_plasma`) |
| Moteur à fragments de fission | 144 | **confinement** : grilles sous tension, bobines à haute température (`aimants_haute_temperature`), bobines sans froid (`supraconducteur_ambiant`)<br>**combustible** : poussière d'uranium, poussière d'américium (`reacteur_surcritique_actinides`), poussière plus fine (`nanofabrication`)<br>**modérateur** : graphite, modérateur dessiné (`metamateriaux`)<br>**radiateurs** : panneaux rigides, pluie de gouttelettes (`gouttelettes`), ruban qui défile (`radiateur_ruban`), nappe de plasma tenue (`nappe_magnetique`) |
| Moteur à eau salée nucléaire | 27 | **enrichissement** : uranium à 20 %, uranium à 50 % (`convertisseurs_rapides`), uranium à 90 % (`reacteur_surcritique_actinides`)<br>**paroi** : film d'eau, film de lithium (`fluides_vide`), champ magnétique (`aimants_haute_temperature`)<br>**structure** : acier forgé, composite gradué (`composites_gradues`), nanotubes (`nanotubes`) |
| Voile à fragments de fission | 27 | **toile** : tissu de carbone, graphène (`graphene`), nanotubes (`nanotubes`)<br>**uranium** : couche mince, grains ordonnés (`nanofabrication`), actinides (`reacteur_surcritique_actinides`)<br>**pièges** : pièges à champ croisé, pièges denses (`piegeage_antimatiere`), antiprotons faits à bord (`usine_antimatiere_autonome`) |
| Voile solaire | 81 | **film** : polyimide aluminé, graphène métallisé (`graphene`), résille de nanotubes (`nanotubes`)<br>**monture** : mâts dépliants, voile qui tourne (`controle_vibrations`), mâts à mémoire de forme (`materiaux_memoire`)<br>**surface** : face simple, réseau qui dévie la lumière (`voile_diffractive`), dos qui rayonne (`peinture_emissive`) |
| Voile laser | 27 | **rebonds** : un seul rebond, trois rebonds (`optique_puissance`), dix rebonds (`photons_recycles`)<br>**tenue** : film d'aluminium, couches de carbone diamant (`carbone_diamant`), surface dessinée (`metamateriaux`)<br>**monture** : mâts dépliants, câbles en rotation (`nanotubes`), mâts à mémoire de forme (`materiaux_memoire`) |
| Miroir à photons recyclés | 27 | **miroir** : soixante allers-retours, cent cinquante allers-retours (`optique_quantique`), cinq cents allers-retours (`metamateriaux`)<br>**tenue** : film d'aluminium, couches de carbone diamant (`carbone_diamant`), surface dessinée (`metamateriaux`)<br>**monture** : mâts dépliants, câbles en rotation (`nanotubes`), mâts à mémoire de forme (`materiaux_memoire`) |
| Voile magnétique poussée | 27 | **boucle** : une boucle, deux boucles (`aimants_haute_temperature`), boucle sans froid (`supraconducteur_ambiant`)<br>**tenue** : film d'aluminium, couches de carbone diamant (`carbone_diamant`), surface dessinée (`metamateriaux`)<br>**monture** : mâts dépliants, câbles en rotation (`nanotubes`), mâts à mémoire de forme (`materiaux_memoire`) |
| Anneau à projectiles | 27 | **anneau** : aimants pulsés, bobines à haute température (`aimants_haute_temperature`), anneau de réserve (`stockage_smes`)<br>**tenue** : film d'aluminium, couches de carbone diamant (`carbone_diamant`), surface dessinée (`metamateriaux`)<br>**monture** : mâts dépliants, câbles en rotation (`nanotubes`), mâts à mémoire de forme (`materiaux_memoire`) |
| Ramasseur d'ergols | 27 | **cueillette** : entonnoir, paquets qui se guident (`guidage_autonome`), entonnoir magnétique (`aimants_haute_temperature`)<br>**tenue** : film d'aluminium, couches de carbone diamant (`carbone_diamant`), surface dessinée (`metamateriaux`)<br>**monture** : mâts dépliants, câbles en rotation (`nanotubes`), mâts à mémoire de forme (`materiaux_memoire`) |
| Moteur à antimatière | 81 | **bouteille** : bobines au niobium, bobines à haute température (`aimants_haute_temperature`), bobines sans froid (`supraconducteur_ambiant`)<br>**écran** : tungstène, écran gradué (`blindage_gradue`), carbone diamant et tungstène (`carbone_diamant`)<br>**dosage** : bouffées d'un microgramme, filet continu (`piegeage_antimatiere`), noyaux bien choisis (`source_muons`) |
| Miroir d'annihilation | 36 | **miroir** : miroir de plasma, plasma plus dense (`plasma_non_thermique`), cristal d'électrons (`superradiance`)<br>**écran** : tungstène, écran gradué (`blindage_gradue`), carbone diamant et tungstène (`carbone_diamant`)<br>**radiateurs** : panneaux rigides, pluie de gouttelettes (`gouttelettes`), ruban qui défile (`radiateur_ruban`), nappe de plasma tenue (`nappe_magnetique`) |
| Plateau à explosions | 1440 | **charge** : fission, comme en 1962, explosif chimique, hydrogène métallique (`hydrogene_metallique`), fission allégée (`simulation_multiphysique`), fission et fusion (`fusion_inertielle`), bille de fusion pure (`cibles_fusion`), fusion allumée par antiprotons (`microfission_antiprotons`), annihilation sous écran opaque (`piegeage_antimatiere`)<br>**récupération** : ce qui tombe sur le plateau, charges dirigées (`simulation_multiphysique`), lentille magnétique (`aimants_haute_temperature`), miroir magnétique et écran opaque (`conversion_mhd`), bulle magnétique fermée (`supraconducteur_ambiant`)<br>**amortisseurs** : pistons d'acier, composite gradué (`composites_gradues`), course magnétique (`roulements_magnetiques`), câbles de nanotubes (`nanotubes`)<br>**surface** : film d'huile, paroi qui transpire (`refroidissement_sacrificiel`), nappe de plasma tenue (`nappe_magnetique`) |
| Réacteur à fusion | 160 | **combustible** : deutérium et tritium, deutérium seul (`fusion_compacte`), deutérium et hélium 3 (`fusion_d_he3`), proton et bore (`fusion_p_bore`)<br>**conversion** : turbine à vapeur, turbine à gaz en circuit fermé (`cycle_brayton`), turbine au potassium (`turbine_potassium`), courant pris au plasma (`conversion_mhd`), conversion directe (`conversion_directe`)<br>**aimants** : bobines au niobium, bobines à haute température (`aimants_haute_temperature`), bobines sans isolant (`bobines_nues`), bobines sans froid (`supraconducteur_ambiant`)<br>**pilotage** : automates à seuils, plasma prévu par une IA (`fusion_pilotee_ia`) |
| Réacteur à fission | 60 | **cœur** : barreaux d'uranium, cœur à caloducs (`reacteur_caloducs`), cœur rapide aux actinides (`reacteur_surcritique_actinides`), cœur en vapeur d'uranium (`coeur_vapeur`)<br>**conversion** : turbine à vapeur, turbine à gaz en circuit fermé (`cycle_brayton`), turbine au potassium (`turbine_potassium`), turbine en céramique (`turbine_ceramique`), courant pris au plasma (`conversion_mhd`)<br>**écran** : acier au bore, couches de polyéthylène (`polyethylene`), écran gradué (`blindage_gradue`) |
| Centrale de propulsion | 60 | **cœur** : barreaux d'uranium, cœur à caloducs (`reacteur_caloducs`), cœur rapide aux actinides (`reacteur_surcritique_actinides`), cœur en vapeur d'uranium (`coeur_vapeur`)<br>**conversion** : turbine à vapeur, turbine à gaz en circuit fermé (`cycle_brayton`), turbine au potassium (`turbine_potassium`), turbine en céramique (`turbine_ceramique`), courant pris au plasma (`conversion_mhd`)<br>**écran** : acier au bore, couches de polyéthylène (`polyethylene`), écran gradué (`blindage_gradue`) |

### Le générateur à fusion de La Parole

Quatre composants : combustible, conversion, aimants, pilotage. La version la plus basse (deutérium et tritium, turbine à vapeur, bobines au niobium) ne donne que 0,33 kW par kilo, moins que la fission : quatre cinquièmes de son énergie partent en neutrons, qu'il faut changer en vapeur.

Avec du deutérium et de l'hélium 3, presque tout sort chargé : on prend le courant directement aux particules, sans turbine. Avec des bobines à haute température, cela fait **1,22 kW par kilo**, et trois fois moins de chaleur à rayonner. C'est le principe du [Direct Fusion Drive](https://arxiv.org/abs/2009.12621), un moteur étudié à Princeton et annoncé entre 0,75 et 1,25 kW par kilo. La densité de puissance et le gain des aimants restent des hypothèses réglées pour tomber dans cette plage.

## Les régimes

Un régime est une façon de se servir du même moteur, sans rien démonter.

- **Les électriques** ralentissent leur jet pour pousser plus. Chaque ion coûte la même énergie à fabriquer, qu'il parte vite ou lentement : le rendement baisse donc avec la vitesse. Un moteur ionique qui passe de 50 à 25 km/s ne pousse que 1,5 fois plus fort, pas deux.
- **La fusion** mêle plus ou moins d'ergol au plasma. Elle garde presque toute sa puissance.
- **Le cœur chauffé** n'a qu'un régime : sa vitesse de jet ne dépend que de sa température.

## Les moteurs mixtes

| Moteur | Fort | Sobre |
|---|---|---|
| Oxygène dans la tuyère nucléaire | 2,7 fois la poussée, jet plus lent d'un tiers | l'hydrogène seul |
| Cœur à deux usages | le cœur chauffe l'hydrogène | le même cœur fait du courant, des arcs jettent l'hydrogène presque deux fois plus vite |
| Hydrogène dans les éclats de fission | cent fois la poussée | les éclats seuls, à 5 170 km/s |
| Injection dans le plasma | jusqu'à 19 fois la poussée | le plasma presque pur |

On peut aussi monter deux moteurs différents : l'un en appoint, l'autre pour la route (voir [les moteurs](propulsions.md)).

## Une explosion ou des milliers ?

Des milliers. Le plateau reçoit une charge toutes les 0,86 seconde : environ 4 200 par heure de poussée. Pour chacune, la plaque recule et les amortisseurs lissent le choc. La variante « serrée par le champ » utilise des charges douze fois plus faibles, et la voile à explosions une charge toutes les cinq secondes, devant le vaisseau.

## La famille Orion

Trois choses décident, dans cet ordre :

1. **La charge** : ce qu'un kilo contient d'énergie, enveloppe comprise.
2. **La part récupérée** : ce que le plateau renvoie dans le bon sens. Le projet de 1962 n'en gardait que 0,65 %.
3. **La quantité** : la soute à charges en porte 60 tonnes par pièce, en plus des 40 du plateau.

Le même plateau de 94 tonnes, avec une récupération de 90 % :

| Charge | Énergie par kilo | Vitesse du jet | Appui |
|---|---|---|---|
| Explosif chimique | 6 MJ | 3,3 km/s | calcul |
| Hydrogène métallique | 216 MJ | 20 km/s | hypothèse |
| Fission de 1962 | 25 GJ | 213 km/s | étude pour la charge |
| Fission allégée | 200 GJ | 600 km/s | hypothèse |
| Fission et fusion | 4 TJ | 2 700 km/s | hypothèse |
| Bille de fusion pure | 100 TJ | 13 400 km/s | hypothèse |
| Fusion allumée par antiprotons | 200 TJ | 19 000 km/s | hypothèse |
| Annihilation sous écran | 9 000 TJ | 124 000 km/s, 0,41 fois la lumière | hypothèse |

Ce que le modèle dit, et que l'on n'attendait pas forcément :

- **Une bombe chimique ne bat pas un moteur chimique**, même récupérée à 90 %. L'énergie par kilo est la même, et une tuyère en garde déjà les deux tiers. Elle a un seul avantage : elle est permise partout.
- **L'annihilation nue ne peut pas rendre 90 %** : environ quatre dixièmes partent en rayons gamma et en particules neutres, que rien ne renvoie. Il faut un écran opaque qui se change en plasma. Il pèse neuf fois ce qui s'annihile, et c'est lui qui limite la vitesse.
- **Plus le jet est rapide, moins il pousse**, car le plateau ne supporte qu'une certaine puissance. On leste donc la charge : dix fois plus de masse, trois fois plus de poussée, trois fois moins de vitesse. Ce sont les régimes du plateau.
- **Une plaque nue ne reçoit pas de plasma trop rapide** : au-delà de 75 km/s environ, elle s'use, et l'on doit lester. Un champ magnétique lève cette limite.

Sur l'ancienne Parole, Lune-Mars à la première date : 91 jours avec de la fission allégée, un miroir magnétique et 400 tonnes de charges ; 54 jours avec 880 tonnes.

### Où c'est interdit

Les charges nucléaires et l'antimatière tombent sous des lois, zone par zone : la Terre, la Lune, Mars, et l'espace entre ces mondes. Rien n'est écrit d'avance : la graine rejoue les années de 2060 au début de la partie (`societe/sillages.py`). Dans deux parties sur trois environ, tout est fermé au départ ; dans une sur trois environ, l'armée martienne a une dérogation autour de Mars. Les lois changent encore pendant la partie.

- `sillages` : ce qui est proscrit, et depuis quand ; l'écran `vol` marque PROSCRIT les vols concernés.
- **Rien n'empêche de passer outre.** Cela coûte 15 points de relation auprès de l'ONU et de chaque monde concerné, une fois par voyage. L'équipage ne propose jamais un tel vol de lui-même.
- Il faut aussi un titre pour détenir ces charges : `armurerie`. Une charge chimique ne demande ni titre ni permission.

## La taille

| Moteur | Petit | Grand |
|---|---|---|
| Cœur de graphite | 114 kW par kilo, seul | 180 kW par kilo, à dix |
| Fragments de fission | rien sous trois pièces | 670 W par kilo à cinq pièces, 1 380 à vingt |
| Cœur gazeux | rien sous quatre pièces | il faut une cavité de plusieurs mètres |
| Ionique | 103 W par kilo de propulseur | pareil |

Quand un moteur est trop petit, `moteurs` le dit et donne le nombre de pièces qu'il faut.

## Toutes les façons de pousser

Les poussées valent pour le nombre de pièces indiqué, sans technologie d'amélioration, à la distance de la Terre pour les voiles. Le premier régime est celui de la fiche. La colonne « appui » dit d'où viennent les nombres :

- **mesuré** : un moteur a tourné, au sol ou dans l'espace, avec ce jet et ce rendement. Sa version de 2155 est plus grosse ;
- **étude** : un projet chiffré et publié, jamais construit ;
- **hypothèse** : la physique est connue, mais un des nombres (souvent les watts par kilo) est choisi pour le jeu.

| Pièce | Façon de pousser | Pièces | Régimes | Appui | Technologie |
|---|---|---|---|---|---|
| Moteur chimique | Méthane et oxygène | 1 | 2 500 kN à 3,7 km/s | mesuré | au départ |
| Moteur chimique | Détonation tournante | 1 | 2 500 kN à 3,85 km/s | étude | `detonation_rotative` |
| Moteur chimique | Trois ergols | 1 | 1 960 kN à 5,3 km/s | mesuré | `trois_ergols` |
| Moteur chimique | Hydrogène métallique | 1 | 2 500 kN à 9,64 km/s | hypothèse | `hydrogene_metallique` |
| Propulseurs à poudre | Poudre | 1 | 999 kN à 2,9 km/s | mesuré | au départ |
| Propulseurs à poudre | Bloc et oxygène liquide | 1 | 444 kN à 3,26 km/s | mesuré | `propulsion_hybride` |
| Propulseurs à poudre | Aluminium et glace | 1 | 740 kN à 2,25 km/s | hypothèse | `aluminium_glace` |
| Moteur nucléaire thermique | Cœur de graphite | 1 | 257 kN à 8,46 km/s | mesuré | au départ |
| Moteur nucléaire thermique | Cœur de tungstène et céramique | 1 | 250 kN à 8,65 km/s | étude | `coeur_cermet` |
| Moteur nucléaire thermique | Cœur de carbures mêlés | 1 | 223 kN à 9,6 km/s | hypothèse | `coeur_carbure` |
| Moteur nucléaire thermique | Lit de particules | 1 | 559 kN à 9,86 km/s | étude | `coeur_particules` |
| Moteur nucléaire thermique | Oxygène dans la tuyère | 1 | 257 kN à 8,46 km/s<br>399 kN à 6,57 km/s<br>700 kN à 5,76 km/s | étude | `postcombustion_nucleaire` |
| Moteur nucléaire thermique | Cœur à deux usages | 1 | 229 kN à 8,46 km/s<br>13,3 N à 15 km/s | étude | `reacteur_deux_usages` |
| Moteur nucléaire thermique | Cœur liquide | 1 | 68,4 kN à 16,5 km/s | hypothèse | `coeur_liquide` |
| Moteur nucléaire thermique | Ampoule nucléaire | 2 (au moins 2) | 56,6 kN à 24,4 km/s | hypothèse | `ampoule_nucleaire` |
| Moteur nucléaire thermique | Cœur gazeux ouvert | 4 (au moins 4) | 34,9 kN à 33,7 km/s | étude | `coeur_gazeux` |
| Moteurs ioniques | Grilles au xénon | 1 | 24 N à 50 km/s<br>30,9 N à 35 km/s<br>36,4 N à 25 km/s | mesuré | au départ |
| Moteurs ioniques | Grandes grilles à deux étages | 1 | 8,82 N à 150 km/s<br>13 N à 100 km/s<br>24 N à 50 km/s | étude | `grilles_larges` |
| Moteurs ioniques | Pointes de métal liquide | 1 | 9,53 N à 100 km/s | mesuré | `emission_champ` |
| Moteurs à effet Hall | Xénon | 1 | 38,9 N à 28 km/s<br>46,8 N à 20 km/s | mesuré | au départ |
| Moteurs à effet Hall | Krypton et argon | 1 | 27,9 N à 35 km/s<br>33 N à 25 km/s | mesuré | `gaz_communs` |
| Moteurs à effet Hall | Ondes hélicon | 1 | 11,3 N à 30 km/s | étude | `helicon` |
| Moteur à magnétoplasma | Arc et champ magnétique | 1 | 52,6 N à 100 km/s<br>81,1 N à 60 km/s<br>120 N à 30 km/s | étude | au départ |
| Moteur à magnétoplasma | Plasma chauffé par ondes | 1 | 45,5 N à 120 km/s<br>18,4 N à 300 km/s<br>102 N à 50 km/s<br>178 N à 20 km/s | mesuré | `plasma_ondes` |
| Moteur à magnétoplasma | Induction pulsée | 1 | 54,9 N à 60 km/s<br>41,5 N à 100 km/s | mesuré | `induction_pulsee` |
| Moteur à magnétoplasma | Arc dans l'hélium | 1 | 164 N à 12 km/s | mesuré | `electrothermique` |
| Moteur à fusion | Anneau de plasma | 1 | 660 N à 350 km/s<br>1,28 kN à 180 km/s<br>2,57 kN à 90 km/s | étude | au départ |
| Moteur à fusion | Plasma qui se tient lui-même | 1 | 182 N à 100 km/s<br>364 N à 50 km/s | étude | `plasma_inverse` |
| Moteur à fusion | Colonne étranglée | 1 | 513 N à 500 km/s<br>1,28 kN à 200 km/s<br>3,21 kN à 80 km/s | hypothèse | `striction_magnetique` |
| Moteur à fusion | Proton et bore | 1 | 105 N à 980 km/s<br>294 N à 350 km/s<br>685 N à 150 km/s | hypothèse | `moteur_p_bore` |
| Moteur à plasma dense | Plasma dense | 1 | 1,1 kN à 280 km/s<br>2,2 kN à 140 km/s | hypothèse | au départ |
| Moteur à plasma dense | Injection de masse | 1 | 1,02 kN à 280 km/s<br>2,86 kN à 100 km/s<br>7,14 kN à 40 km/s<br>19 kN à 15 km/s | hypothèse | `postcombustion_plasma` |
| Moteur à fusion pulsée | Billes et lasers | 1 | 4,3 kN à 175 km/s<br>8,35 kN à 90 km/s<br>16,7 kN à 45 km/s | hypothèse | au départ |
| Moteur à fusion pulsée | Manchon de métal | 1 | 1,87 kN à 50 km/s<br>3,12 kN à 30 km/s<br>5,85 kN à 16 km/s | étude | `fusion_manchon` |
| Moteur à fusion pulsée | Amorçage par antiprotons | 1 | 3,97 kN à 350 km/s<br>10,3 kN à 135 km/s | hypothèse | `microfission_antiprotons` |
| Moteur à fragments de fission | Poussière d'uranium | 8 (au moins 3) | 48,6 N à 5 170 km/s | étude | au départ |
| Moteur à fragments de fission | Hydrogène dans les éclats | 8 (au moins 3) | 48,6 N à 5 170 km/s<br>5,26 kN à 314 km/s | étude | `postcombustion_fragments` |
| Moteur à eau salée nucléaire | Sel à 20 % | 1 | 5 610 kN à 66 km/s | étude | au départ |
| Plateau à explosions | Plaque et amortisseurs | 4 (au moins 2) | 3 650 kN à 18,3 km/s | étude | au départ |
| Plateau à explosions | Explosions serrées par le champ | 4 (au moins 2) | 237 kN à 73,1 km/s<br>751 kN à 23,1 km/s | hypothèse | `mini_impulsions` |
| Plateau à explosions | Voile à explosions | 4 | 2 050 kN à 502 km/s | hypothèse | `meduse` |
| Voile à fragments de fission | Voile et uranium | 1 | 178 N à 73 km/s | étude | au départ |
| Voile solaire | Miroir mince | 1 | 4,74 N | mesuré | au départ |
| Voile solaire | Câbles chargés | 1 | 14,5 N | étude | `voile_electrique` |
| Voile solaire | Bulle de plasma | 1 | 36,3 N | hypothèse | `bulle_plasma` |
| Voile laser | Laser d'un port | 1 | 667 N | étude | au départ |
| Miroir à photons recyclés | Photons renvoyés | 1 | 40 kN | étude | au départ |
| Voile magnétique poussée | Faisceau de particules | 1 | 29,9 kN | hypothèse | au départ |
| Anneau à projectiles | Chapelet de projectiles | 1 | 40 kN | hypothèse | au départ |
| Ramasseur d'ergols | Piste d'ergols | 1 | 20 kN | hypothèse | au départ |
| Moteur à antimatière | Plasma chauffé | 1 | 5,44 kN à 1 000 km/s<br>10,9 kN à 500 km/s<br>21,8 kN à 250 km/s | hypothèse | au départ |
| Moteur à antimatière | Gaz chauffé | 1 | 111 kN à 49 km/s<br>272 kN à 20 km/s | étude | `antimatiere_gaz` |
| Moteur à antimatière | Jet de pions | 1 | 54,4 N à 100 000 km/s<br>272 N à 20 000 km/s | étude | `jet_pions` |
| Miroir d'annihilation | Lumière d'annihilation | 1 | 124 N à 300 000 km/s | hypothèse | au départ |

Ce tableau est écrit par `python3 -m chantier.procedes`.

## Comparé aux études

`tests/test_modeles_moteurs.py` refait ces comparaisons à chaque essai.

| Modèle | Publié | Écart permis | Source |
|---|---|---|---|
| Cœur solide, puissance | 161,6 MW pour 1,73 t ; 555 MW pour 3,3 t | 2 % | [NASA, 2014](https://ntrs.nasa.gov/citations/20140009572) |
| Cœur solide, jet | 885 à 911 s, de 2 680 à 2 790 K | 3 % | la même |
| Lit de particules | 441 kN pour 1,5 t ; 735 kN pour 2,5 t ; 1 000 s | 5 % | [Timberwind](https://en.wikipedia.org/wiki/Project_Timberwind) |
| Oxygène dans la tuyère | poussée × 1,61 et × 2,62 ; jet de 900 à 725 et 588 s | 6 % | [NASA, 2018](https://ntrs.nasa.gov/citations/20180008495) |
| Cœur gazeux ouvert | 3 000 à 5 000 s | dans la plage | [Gas core reactor rocket](https://en.wikipedia.org/wiki/Gas_core_reactor_rocket) |
| Ampoule nucléaire | 1 500 à 3 000 s | dans la plage | [Nuclear lightbulb](https://en.wikipedia.org/wiki/Nuclear_lightbulb) |
| Grilles au xénon | NEXT-C : 0,235 N, 4 155 s, 7,3 kW | 5 % | NASA |
| Effet Hall | AEPS : 0,6 N, 2 900 s, 12,5 kW ; X3 : 61 à 63 % vers 100 kW | 5 à 8 % | NASA, université du Michigan |
| Plasma chauffé par ondes | VX-200 : 72 % à 4 900 s, 50 % à 2 000 s | 5 % | Ad Astra |
| Fragments de fission | 43 N à 5 170 km/s ; avec hydrogène, 4 651 N à 314 km/s | 2 % | [Werka, NIAC](https://www.nasa.gov/wp-content/uploads/2019/04/niac_2011_phasei_werka_ffre_tagged.pdf) |
| Explosions | 3,5 MN, 1 850 s, 91 t, une charge par 0,86 s | 2 % | General Atomics, GA-5009 |
| Explosions serrées | 642 kN à 93 km/s, 200 t | 2 % | Mini-Mag Orion |
| Plasma qui se tient lui-même | 0,75 à 1,25 kW par kilo | dans la plage | [Direct Fusion Drive](https://arxiv.org/abs/2009.12621) |
| Manchon de métal | 1 606 à 5 722 s | dans la plage | Slough, NIAC |
| Câbles chargés | 1 N pour moins de 200 kg | 1 % | [arXiv 1404.7430](https://arxiv.org/abs/1404.7430) |

Certaines de ces études ont servi à régler leur propre modèle (fragments, explosions, câbles) : l'accord y prouve que le calcul est bien écrit, pas que la machine marcherait. Pour le cœur solide, les masses des deux moteurs fixent la droite, et la température du jet est la vraie vérification.

## Ce qui reste une hypothèse

- **Les émetteurs des ports** donnent tous 100 GW, quel que soit le faisceau. Personne n'en a construit.
- **L'antimatière** : 100 kW par kilo. La physique permet plus ; l'aimant et l'écran qui y résisteraient n'existent pas.
- **La fusion pulsée, l'amorçage par antiprotons, le proton et bore, la colonne étranglée** : leurs watts par kilo sont choisis au-dessus ou près de l'étude de la NASA pour Jupiter.
- **La bulle de plasma** : les essais au sol n'ont jamais retrouvé toute la poussée calculée.
- **L'indium et l'oxygène** ne sont pas des réservoirs à part : ils comptent dans ceux de gaz et d'hydrogène.

## Pour développer

- Ajouter un composant : une ligne dans `chantier/versions.py`. Ce qui est monté se lit dans `vaisseau.versions`, `{pièce: {composant: choix}}` ; ce qui n'y est pas est la version la plus basse. `python3 -m chantier.procedes` imprime les deux tableaux de cette page.
- Ajouter une façon de pousser : une ligne `_p(...)` dans `chantier/modeles_moteurs.py`, et `[tuile.procede+1]` sur sa technologie dans `technologies/donnees/`. Les essais vérifient l'énergie, la technologie et ce tableau.
- `propulsions.caracteristiques(c, moteur)` rend `regimes`. Le premier est toujours celui des champs `poussee` et `ejection` ; les suivants ne sont pas triés. Chacun : `nom`, `poussee` (kN), `ejection` (km/s), `duree` (h), `allumage` (min), `allumages`, `carburant`, `tonnes`, `source` (`bord`, `moteur`, `dehors`), `impulsions`, `puissance` et `chaleur` (MW). `masse` donne les tonnes du moteur.
- **Le calcul de vol ne lit qu'une partie de ces régimes** : ceux du même ergol qui poussent plus fort que la fiche. Changer d'ergol en route n'est pas encore volé.
