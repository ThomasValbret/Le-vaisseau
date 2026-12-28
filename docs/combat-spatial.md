# Combat spatial : capteurs, suivi, contre-mesures, élan

Code : `vaisseau/veille.py` (les appareils et la solution de tir), `vaisseau/regards.py` (le contact perdu, les leurres), `vaisseau/adversaires.py` (plusieurs vaisseaux, le convoi), `vaisseau/batiments.py` (un vaisseau, quel que soit son camp), `vaisseau/bord.py` (le nôtre, vu comme les autres), `vaisseau/identification.py` (ami, ennemi ou neutre), `vaisseau/liaisons.py` (se parler), `vaisseau/melee.py` (ce que les autres se font entre eux), `vaisseau/espace.py` (la bataille), `vaisseau/combat3d.py` (le lien avec la coque). `vaisseau/escadrille.py` (les groupes de drones). Essais : `tests/test_veille.py`, `tests/test_groupes.py`, `tests/test_identification.py`.

## Les appareils

- **Un passif écoute** : chaleur, reflet, émissions, sillage. Il ne donne qu'une direction. **Un actif éclaire** : il donne aussi la distance, et l'autre l'entend.
- **Au départ** : un œil infrarouge (4 kW), une lunette (3 kW), un radar (60 kW). Les suivants viennent avec les technologies (`objets/donnees/07_detection.txt`).
- **Quelqu'un les lit.** Sans personne, un appareil atteint 75 % de sa portée ; un bon lecteur la porte à 125 %. Une personne en lit deux sans se disperser, une IA de bord les lit tous tant qu'elle répond. Le veilleur se fatigue.
- **Le courant.** Tout ce qu'un passif consomme devient de la chaleur à bord ; la moitié pour un émetteur, le reste part par l'antenne. Si le réacteur tombe, il reste une batterie de 40 kWh. Elle nourrit les passifs des heures, le radar environ une demi-heure.
- **Un coup au but** peut emporter un appareil. Dans la coque, il tient à la machine qui le porte : détruite, elle l'emporte.
- **Ce que nous montrons** vient des moteurs réels : poussée fois éjection, divisé par deux, donne la puissance du jet. Un propulseur ionique se voit de bien moins loin qu'un moteur chimique.

## La solution de tir

Ce que nos appareils savent de lui, de 0 à 100 %. Elle multiplie la chance de nos missiles et de nos tourelles, de 0,8 à 1,2.

Des passifs seuls plafonnent à 65 %. Pour aller plus haut, il faut la distance : un radar, ou des drones qui regardent d'ailleurs. Des drones en éclairage la mesurent donc sans que le vaisseau émette, s'ils portent un détecteur et si la liaison tient. Un missile qui n'est plus guidé perd ce bénéfice. L'adversaire suit les mêmes règles.

Le **suivi des armes** partage les mêmes canaux : pour nos missiles, contre les siens, ou à parts égales.

## Les contre-mesures

| Moyen | Contre quoi | Ce qu'il coûte |
|---|---|---|
| Feux | têtes qui suivent la chaleur | un leurre ; 40 secondes, mais 1,7 fois plus fort |
| Paillettes | têtes radar | un leurre ; 40 secondes, mais 1,7 fois plus fort |
| Leurre complet | les deux | un leurre ; de 90 à 420 secondes selon les technologies |
| Sosie | l'adversaire et ses missiles | un tube, un vrai missile, 15 minutes |
| Drone en leurre | un missile qui arrive | souvent le drone |
| Bruit | ses radars, de loin | 90 kW, et on nous entend de très loin |
| Têtes chercheuses | ses missiles en approche | 60 kW |
| Faux échos | sa solution de tir | 40 kW |

- **Le bruit se perce de près.** L'écho gagne sur le bruit quand la distance baisse : à 3 000 km, il n'en reste que la moitié.
- **Un sosie ne vaut que par notre silence.** Il imite un vaisseau froid. Pousser nous trahit, éclairer ou tirer dit lequel est le vrai.

## L'élan des armes

- **Missile.** La moitié de ses dégâts vient de sa charge, l'autre de sa masse et du carré de sa vitesse d'arrivée. La référence est le dernier étage du missile de série, 210 kg à vide, à 27 km/s : les vaisseaux se croisent à 25, le missile ajoute le reste. Le plafond est le double. Une charge nucléaire ne dépend pas de l'élan. Une charge chimique peut partir trop tôt, et s'étaler, ou trop tard, et ne rien toucher : voir [le système de combat](systeme-de-combat.md).
- **Obus.** Sa vitesse s'ajoute à celle à laquelle la cible vient à sa rencontre. Un canon frappe donc plus fort en se croisant qu'en poursuivant. Un laser n'y gagne rien.

## Notre blindage

Un coup qui passe vise une machine. La coque devant elle en retient une part, selon sa matière, ses plaques et son état : voir [Parois et blindage](pieces.md#parois-et-blindage). La coque nue de La Parole sert de référence et ne change rien. Le journal le dit quand la protection dépasse 10 %. Dans le combat hors carrière, la coque reste nue.

## Les groupes de drones

Jusqu'à quatre groupes, A à D. Chacun a sa mission, sa place, son élan et vole au rythme de son propre plus lent : un éclaireur n'attend plus une brute.

- **Séparer** est possible partout : le nouveau groupe part de la même place, avec le même élan. **Réunir** demande d'être au hangar, ou à moins de 50 km et de 0,5 km/s l'un de l'autre.
- **Chaque règle ne compte que les drones de sa mission.** Ceux en attaque occupent sa défense, ceux en brouillage détournent ses missiles, ceux en interception visent la salve la plus proche d'eux.
- **Les éclaireurs s'écartent de l'axe**, de 20 % de la distance : vu d'ailleurs, l'ennemi se mesure mieux. Deux groupes d'éclaireurs prennent chacun un côté.
- **L'officier des drones, ou l'IA, sépare de lui-même** : d'un côté ceux qui n'ont que des yeux, de l'autre les armés. À partir de quatre drones, la moitié escorte et l'autre frappe. Si vous répartissez vous-même, il garde vos groupes et ne propose plus que des missions.
- **Liaison coupée**, tous les groupes sortis suivent la conduite réglée d'avance. Un intrus prend les drones de série un groupe à la fois, le plus proche de lui.
- **La réserve paie trois fois** : partir, s'arrêter, rentrer. Dans la carrière, un groupe ne prend donc pas plus du tiers de sa réserve en vitesse, puis se laisse porter. Il rentre de lui-même quand il lui reste juste de quoi s'arrêter et revenir en un quart d'heure. Avant, il brûlait tout en moins d'une minute et dérivait, perdu.

Ce que cela change, sur 24 batailles par cas : contre un chasseur, 1,3 drone de série sur 4 revient, contre aucun avant ; avec deux éclaireurs et deux drones armés, 4,0 sur 4 contre 3,3. Les victoires ne bougent pas de plus de deux batailles.

## Plusieurs adversaires

Une bataille peut en compter huit, notés E à L. Chacun est un vrai vaisseau : sa place, son élan, ses tubes, sa chaleur, ses yeux, ses leurres, et ce qu'il sait de nous. L'adversaire F tire les salves F1, F2.

- **La cible du bord** sert de repère à tout : manœuvre, tubes, tourelles, drones, piratage, appel radio. On la change d'un ordre. Une salve, une tourelle, un groupe de drones ou la manœuvre peuvent aussi avoir la leur.
- **Une salve en vol se réoriente** tant qu'on la guide. Son élan, lui, ne change pas : il faut qu'il lui reste de quoi corriger. Si son but disparaît, elle passe à la cible du bord ; si plus personne ne la guide, elle se détruit.
- **Ils se parlent.** Ce que l'un voit, les autres l'apprennent, et deux paires d'yeux écartées mesurent mieux notre distance. Détruire l'électronique de l'un le sort du réseau.
- **Leur défense se recouvre** : chacun tire ses contre-missiles sur ce qui passe à sa portée, même destiné à un voisin.
- **Un suiveur** est un petit engin sans équipage : un tube, quatre missiles, un canon, 60 tonnes. Un coup au but suffit souvent. Il obéit à son meneur : si celui-ci cède, accepte une trêve ou se fait pirater, les siens coupent leurs feux. Si on le détruit, ils continuent seuls.
- **Le combat finit avec le dernier.** Un adversaire qui sort laisse les autres se battre ; « percer une ligne » se compte sur les moyens de tous.
- **L'officier de tir** vise le plus proche, le plus entamé, ou le meneur dont la chute entraîne les autres. Il ne vide pas ses tubes sur un petit engin. Si vous désignez vous-même la cible, il s'y tient. **L'officier de manœuvre** s'écarte de celui dont on passera le plus près, compté en portées de ses armes.

En carrière, la force d'une mission choisit d'abord le vaisseau d'en face parmi ceux du monde, voir [vaisseaux_du_monde.md](vaisseaux_du_monde.md). Un groupe étant plus dur à défaire depuis que les missiles vont à leur vraie vitesse, elle ne lui donne ensuite qu'un suiveur pour deux points. En route, un vaisseau croisé vient accompagné d'autant plus souvent que le monde est tendu : jamais en paix complète, une fois sur quatre avec un second vaisseau en guerre ouverte. Le combat par tableaux, au clavier, garde l'ancienne règle.

**Le convoi** est fait de vrais cargos, à 100 ou 200 km de nous selon la formation. Ils suivent à la mesure de leurs moteurs : manœuvrer fort les laisse derrière. Une salve entière vise un cargo ou le vaisseau, et nos contre-missiles ne couvrent que ce qui passe à leur portée.

Un cargo est un vaisseau comme un autre : mêmes signatures, mêmes yeux, mêmes dégâts. Un coup l'entame, un autre lui fait couper ses moteurs et rester en arrière, le dernier le détruit. L'adversaire doit le suivre pour le viser. S'il nous perd et garde un cargo en vue, il se rabat sur lui, tourelles comprises. On connaît son nom d'avance, puisqu'on est parti avec lui.

Ce que cela change, tout le bord confié à l'IA, 24 batailles par cas, victoires sans capteurs avancés puis avec :

| Contre un chasseur | Seul | Un suiveur | Deux | Trois | Un second chasseur |
|---|---|---|---|---|---|
| Techniques de départ | 24 | 22 | 17 | 15 | 8 |
| Capteurs et leurres avancés des deux côtés | 15 | 9 | 9 | 9 | 4 |

Pour une escorte de quatre cargos, sur 30 batailles : 4,0 cargos arrivent face aux drones seuls, 3,6 avec un suiveur, 2,7 avec deux. Avant, les quatre arrivaient presque toujours. Avec les missiles à la physique des vaisseaux : 2,9, puis 2,4, puis 2,0. Les nôtres mettent une dizaine de minutes de plus à arriver, et l'adversaire a le temps de tirer. Un duel reste identique à la seconde près : 80 batailles à un adversaire donnent le même journal qu'avant.

## Qui est qui

Un vaisseau ami, ennemi ou neutre est le même objet (`batiments.Batiment`), sous les mêmes lois. Ce qui change d'un vaisseau à l'autre est son **gabarit** : ses armes, ses yeux, ses liaisons, son chiffre, sa machine. Le camp décide seulement sur qui il tire, et il peut changer en cours de bataille. Un gabarit se donne par son nom ou par un dictionnaire, même partiel.

**Notre vaisseau** suit la même règle (`bord.Bord`). Pour les autres, il est une proie, une piste et une cible ordinaires, avec sa signature et son élan. Une seule différence : ses chiffres ne sont pas des totaux, ils se lisent dans la simulation de ses salles, de ses machines et de son équipage.

**Avec ou sans escorte, le moteur est le même.** Rien n'y dépend de qui d'autre est là. Chaque contact commence avec ce que l'on savait de lui avant (le champ `su` de son gabarit, voir `batiments.SU`) :

| Qui | Ce que le bord en sait au départ |
|---|---|
| Celui qu'une mission nous a annoncé, ou que nous avions reconnu en route | son nom, et qu'il est hostile |
| Un poursuivant que personne n'a reconnu | une lettre, « sans doute hostile » : il a coupé notre route |
| L'escorte et le convoi, partis avec nous | leur nom, et qu'ils sont des nôtres |
| Un passant | une lettre, rien d'autre |

La radio sert donc aussi face à un seul vaisseau. La carte dit ce que l'on **croit** : inconnu, sans doute ami, ami, neutre, sans doute hostile, hostile. Un allié passe par les mêmes capteurs que les autres : il se perd de vue comme eux. Voir quelqu'un tirer dit de quel côté il est, pas comment il s'appelle : pour cela, il faut étudier sa coque. On apprend qui il est de quatre façons :

| Comment | Ce que cela vaut | Ce que cela coûte |
|---|---|---|
| Le voir agir : il tire sur nous, ou sur un hostile | certain s'il nous tire dessus, sinon 60 % | attendre |
| Lui demander | la solidité du chiffre et du répondeur | on nous entend ; l'ennemi peut mentir |
| Ouvrir une liaison avec lui | certain | émettre tant qu'elle est ouverte |
| Étudier sa coque et sa chaleur | 65 %, et une erreur sur huit | du temps, sans un mot |

Un officier ne tire de lui-même que sur ce qu'il croit hostile. **Vous pouvez viser et tirer sur qui vous voulez, un ami compris.** Pour un ami certain, le désigner ne suffit pas : il faut ordonner le tir, tube par tube ou tourelle par tourelle.

Toucher un allié ou un marchand est une faute : tout le monde l'a vu.

- **Par erreur**, il crie sur toutes les ondes, et l'on peut encore cesser le feu.
- **En sachant qui il était**, il devient un ennemi de plus dès que la flamme de nos missiles se voit, et ses compagnons armés avec lui. Ils sont contre nous sans passer dans l'autre camp : eux et l'adversaire se battent toujours. La faute est bien plus grave, et l'organisme à qui appartient le vaisseau s'en souvient.

**Parler se paie en discrétion.** Ce qu'un appareil émet s'ajoute à nos émissions, donc à ce que lisent leurs goniomètres et leurs têtes chercheuses. La même loi vaut pour eux.

| Appareil | Porte à | Une oreille ordinaire l'entend à | Particularité |
|---|---|---|---|
| Radio ouverte | 250 000 km | 60 000 km | tout le monde en a une ; le brouillage la gêne |
| Radio à sauts | 180 000 km | 50 000 km | le brouillage ne la gêne pas |
| Faisceau hertzien | 150 000 km | 33 000 km | il faut savoir où est l'autre |
| Voix sous le bruit | 30 000 km | 15 000 km | à tous, tout bas |
| Fil laser | 90 000 km | 7 000 km | un seul à la fois |
| Laser sans débord | 140 000 km | 4 000 km | trois à la fois |
| Feux de coque | 8 000 km | 4 000 km | de près seulement |

Pour se comprendre, les deux doivent avoir la même sorte d'appareil. Un **chiffre** cache ce que l'on dit, jamais le fait qu'on l'a dit : un adversaire qui sait le lire peut donner la bonne réponse, et apprend où est l'escorte. Les carnets et les enveloppes scellées sont sûrs, mais s'usent.

**Une liaison ouverte** donne trois choses : une certitude, les yeux de l'escorte (vus d'ailleurs, donc une meilleure distance), et des consignes : riposter, feu libre, ne pas tirer, se retirer, ou un but précis. Sans liaison, l'escorte riposte d'elle-même. Elle refuse de tirer sur un ami ou un marchand. L'officier de guerre électronique demande leur nom aux inconnus par l'appareil le plus discret qui porte, et n'ouvre la radio que si l'on nous voit déjà.

En carrière, l'escorte est faite de vrais vaisseaux du registre, partis du port avec nous : voir [Ceux qui font route avec nous](escortes.md). Elle est dans toutes nos batailles du voyage, et si un marchand passe à moins de 60 000 km à cet instant, il s'y trouve pris aussi : c'est celui que montre la [vue tactique](alentours.md). Près d'un port il y a presque toujours quelqu'un, au large presque jamais. Le scénario « Qui est qui », à l'accueil, le montre tout de suite.

Tout le bord confié à l'IA, 24 batailles par cas, victoires contre un chasseur :

| | Un suiveur, seuls (l'ancienne règle) | Deux suiveurs, un escorteur | Les mêmes, et un marchand |
|---|---|---|---|
| Techniques de départ | 22 | 23 | 23 |
| Capteurs et liaisons avancés | 17 | 18 | 18 |

Ces chiffres datent des missiles à 45 km/s. Depuis que les missiles suivent la physique des vaisseaux (6 km/s en deux étages), les mêmes trois cas, avec les techniques des essais et une IA militaire, 24 batailles chacun, passent de 24, 23 et 24 victoires à 15, 18 et 18. Les autres batailles finissent en croisement, sans que personne soit détruit. Aucun escorteur n'est perdu.

La vraie escorte vaut donc ce que valait la soustraction. À la fin, tous les camps sont justes dans ces batailles. Nos officiers ont touché quatre fois un allié ou un marchand mal jugé, qui a aussitôt crié sur toutes les ondes. Un combat sans escorte ni passant n'a pas changé.

## Ce que cela coûte au calcul

Bataille pure, douze parties, huit drones, douze tubes, jusqu'à 117 missiles en vol : 0,13 ms par seconde simulée contre un adversaire, 0,21 ms contre sept. Avant, un seul adversaire coûtait 0,15 ms sur la même machine : l'accélération des drones n'est plus recalculée à chaque seconde. Le tableau envoyé à la page prend environ 0,8 ms.

## Ce qui manque

- La suite prévue est dans [l'analyse du système de combat](systeme-de-combat.md).
- L'adversaire « groupe de drones » vole encore d'un bloc. Ses suiveurs, eux, sont séparés.
- Un drone construit n'a que 1 à 4 km/s de réserve. Dans la carrière, il agit à quelques centaines de km du bord : il escorte, regarde de côté, ou frappe un ennemi qui passe tout près. Il ne va pas chercher un vaisseau à 20 000 km.
- Un coup sur nous arrive sur une salle, ses machines et ses gens. Un coup sur un autre vaisseau retire des points à un total : leur intérieur n'est pas simulé.
- Les sosies et le brouillage ne servent encore qu'à notre bord. Un adversaire qui nous a perdus doit nous revoir deux fois de suite avant de nous suivre de nouveau ; pour un autre vaisseau, une fois suffit.
- Par tableaux, l'escorte retire encore des forces à l'adversaire, et n'y prend aucun dégât.
- Les adversaires ne coordonnent pas encore l'arrivée de leurs salves, et l'escorte ne règle pas les siennes sur les nôtres.
- Tant que l'adversaire nous suit, ses tourelles ne visent que nous ; seules ses salves se partagent entre nous et les cargos.
- Les armes ne tirent pas encore sur la batterie : seuls les capteurs en dépendent.
- Les chiffres (veilleur, solution, brouillage) sont des choix d'équilibre, pas des mesures.
