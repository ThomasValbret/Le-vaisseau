# 03 · Un monde vivant

**Demandé.** « La construction de flottes, la dépendance en eau, en énergie, en matériaux, etc. entraînent le monde à être vivant. C'est cela qu'il faut chercher à atteindre, pas uniquement pour les technologies, mais pour tout : le développement, la colonisation, les conflits. »

La règle pour chaque ajout : **manque → décision → chantier → effet → réaction**. Un système qui ne change aucune décision du joueur peut attendre.

## 1. Ce qui existe déjà

Organisations et volontés, flux, habitats, populations, 74 politiques, communautés, armes politiques, esclavage, recherche liée à la société, information et délais, orbites en trois dimensions (`main`). Missions nées du monde et 37 sujets de doctrine (PR 33). Conditions de ressources et de lois (PR 36). Étendez ces modules, n'en créez pas de seconds.

Trois fonctions sont prêtes et peu ou pas employées : `societe.reseau.tension` (pénurie), `doctrines.ici(s, lieu, axe)` (ligne en vigueur quelque part), `Monde.cadre(lieu)` (lois et ressources qui limitent les découvertes).

## 2. Relier les politiques à leurs effets

**Demandé.** Les doctrines existent pour chaque État, parti, entreprise, église et association. Il leur manque des conséquences que l'on rencontre.

**À faire tout de suite :** remplacer les cadres fixes de `technologies/conditions.py` par les doctrines. `bioethique` et `technoethique` ont déjà les mêmes crans, de 0 (aucune règle) à 3 (strict). Le cran `ia` va aussi de « sans limite » à « aucune ne décide ». Les ressources, de 0 à 2, viennent des stocks et gisements du lieu. Un programme secret suit sa propre ligne, pas celle du pays : c'est ce qui lui permet d'inventer ailleurs ce qui est interdit ici.

| Sujet | Conséquence à rendre visible (proposé) |
|---|---|
| protection sociale, logement, vivres, soins | prix de l'air, files, dettes, gens prêts à partir, recrues qui signent pour faire soigner un proche |
| travail | grèves, salaires demandés, accidents, travail forcé dans ce que l'on transporte |
| école, études supérieures | niveau du vivier de chaque port, vitesse de recherche dix ans plus tard |
| infrastructures | temps d'escale, pannes de quai, capacité du chantier, coupures |
| police, justice | fouilles à quai, permission à terre risquée, extradition d'un équipier, évadés |
| séparation des pouvoirs, démocratie | qui peut signer un accord, combien de temps il tient, coups d'État et recours |
| identité, nation | refus d'accoster, quotas de passagers, tensions entre équipiers du même bord |
| presse, information, propagande | ce que l'on peut lire, prix d'un témoignage, version officielle à porter |
| religion | jours chômés, interdits alimentaires, sanctuaires, passagers protégés |
| bioéthique, éthique des techniques | implants légaux ici et saisis là, cliniques cachées, cobayes |
| droits de la personne, autres vivants | esclavage, statut des clones, animaux modifiés et esprits copiés |
| intelligences artificielles | IA de bord interdite d'accostage, bridée, ou réclamée comme réfugiée |
| écologie | quotas, déchets refusés, sabotage militant, mondes fermés |
| marchés, ressources, techniques | droits de douane, concessions, brevets, contrebande |
| voyage, vols privés | visas, zones interdites, sorties clandestines |
| colonisation, étoiles | primes de départ, convois, colons trompés sur leur destination |
| armée, flotte, armes autonomes, nucléaire | patrouilles, zones de tir, traités à vérifier par des humains |

**Doctrine militaire plus fine (demandé : « et ses sous-divisions »).** Ajouter, si elles changent une décision : défense ou frappe préventive, conscription ou professionnels, renseignement, guerre électronique, sort des prisonniers, usage de corsaires, défense planétaire, droit de riposte sans ordre quand le délai radio l'empêche.

**Qui décide vraiment.** Une ligne officielle, une ligne appliquée, une ligne secrète. L'écart nourrit les scandales. Un parti promet, un ministère traîne, une région désobéit, une entreprise achète une exception.

**Comment une ligne change :** élection, crise, attentat, pénurie, découverte, génération suivante, pression étrangère, mort d'un dirigeant, preuve apportée par le joueur. D'un cran à la fois, avec un délai, des opposants et une date.

**Dans la vie du capitaine :** visas, douanes, cargaisons interdites, procès, lois différentes à chaque port, votes à influencer, recensements falsifiés, schismes, journaux qui mentent selon leur ligne de presse.

**Fait quand :** voter une bioéthique stricte ferme des recherches dans ce lieu, en pousse une vers un habitat caché, et une mission en naît que le joueur peut prendre.

## 3. La Terre en pays

**Demandé.** La Terre se compose de pays, mais les décideurs sont, ou appartiennent à, de grands organismes et des pays indépendantistes. Le réchauffement a causé des migrations de masse, largement déportées vers l'espace.

**Proposé.** Une trentaine d'entités au plus, générées à chaque partie : 5 à 7 grands blocs, 15 à 20 pays membres suivis simplement, 3 à 6 pays indépendantistes, quelques villes et territoires sans État. Trop de pays donnerait des noms sans visage.

| Donnée d'un pays | Sert à |
|---|---|
| population, âge, niveau de vie, habitabilité restante | migrations, recrutement, colère |
| bloc, degré d'autonomie, contentieux | votes, sorties, guerres |
| eau, énergie, vivres, métaux : production et besoin | dépendances, achats, chantage |
| ports et ascenseurs orbitaux, laboratoires, chantiers | valeur stratégique, cibles |
| 37 lignes de doctrine, écart entre officiel et réel | lois, scandales |
| territoires perdus, camps, gens déplacés | dette morale, terrorisme, colonies |
| filiales : villes de la Lune, de Mars, de la Ceinture | affiliation ou révolte |

- **Blocs :** alliances climatiques, unions de l'eau, zones monétaires, ligues religieuses, compagnies à charte. Un bloc a un siège, un budget, un vote, des pays qui paient et d'autres qui profitent.
- **Indépendantistes :** quitter un bloc coûte un embargo et rend libre. Certains ont raison, certains ouvrent la porte aux trafics, certains sont payés par un rival.
- **Climat :** zones inhabitables, digues, villes déplacées, étés mortels, géo-ingénierie décidée par un seul, procès entre pays. La carte change en cent ans.
- **Déportation vers l'espace :** contrats de départ, tirage au sort, criminels et opposants, enfants séparés, villages entiers. Officiellement volontaire. Le joueur peut transporter ces gens, témoigner de ce qu'ils disent, ou se taire.
- **Loin des yeux :** utopies qui tiennent, utopies qui tournent mal, atrocités rentables. Un même habitat peut être décrit des trois façons par trois témoins honnêtes.
- **Lune, Mars :** pas des blocs unis. Villes loyales, protectorats, zones franches, régions indépendantes. L'affiliation se lit par lieu, et peut changer.
- **ONU :** sa force dépend des blocs qui paient. Un veto retarde une solde, un mandat, un secours. Le capitaine sert une institution qui peut manquer d'argent, mentir ou se diviser.

**Raccord :** aujourd'hui la Terre est un seul lieu. Gardez `Terre` comme région qui additionne ses pays, pour que les fonctions actuelles continuent, puis ajoutez le détail dessous. Les orbites terrestres deviennent des escales distinctes.

**Fait quand :** deux pays d'un même bloc votent différemment, l'un en sort, le prix d'une ressource et l'accueil dans un port changent, et une offre de mission le dit.

## 4. La recherche par domaine

**Demandé.** La recherche est segmentée en domaines et l'investissement se fait par domaine. Le progrès dépend de l'éducation, des laboratoires, des lois éthiques, du financement et des infrastructures. Entreprises, groupes secrets et églises peuvent chercher sans éthique, ce qui compense leur taille. Les découvertes se font en des lieux précis, d'abord sur Terre et sur Mars.

Les 34 domaines sont déjà rangés en sept filières dans `technologies.catalogue.FILIERES`. **Proposé :**

```text
progrès(entité, domaine) = budget × chercheurs × équipement × accès aux données
                           × liberté permise par la loi × continuité
```

- **Budget** réparti entre domaines, en points sur cent. Un bloc décide par filière, un laboratoire par domaine. Changer d'orientation coûte : une équipe dissoute ne se reforme pas en un mois.
- **Chercheurs** formés par l'école des années plus tôt. Des noms, une réputation, des élèves, une loyauté, un prix. On les recrute, débauche, protège, enlève ou réveille.
- **Équipement** : accélérateur, serre, télescope, clinique, supercalculateur, banc d'essai. Détruire le lieu retarde le domaine.
- **Loi** : au-dessous d'un seuil, la recherche est interdite ici. Elle part ailleurs ou se cache.
- **Sans éthique :** plus vite, plus d'accidents, victimes, chantage, résultats non vérifiables. L'avantage compense la taille, sans la dépasser à coup sûr.
- **Équilibre voulu :** la Terre découvre beaucoup au début, Mars monte en matériaux, agronomie et vie en milieu fermé, la Ceinture en extraction et en interdits. Renforcer Mars est une demande déjà transmise.
- **Traces :** publication, brevet, licence, vol, copie, réinvention, fausse découverte. Qui sait est tenu par `Monde.acces`.
- **Autres suites :** accident de laboratoire, épidémie, essai raté, domaine abandonné, technique perdue quand le seul habitat qui la maîtrisait meurt, loi votée après coup qui interdit l'usage sans effacer l'invention.
- **Conditions :** la PR 36 en pose sur 45 technologies. Les étendre à une partie des quelque 700 restantes : hélium 3, antimatière, clonage, esprits copiés. Ce qui existe en 2155 n'en a pas besoin.
- **Le bord :** `technologies/bord.py` ignore lois et ressources. Une recherche interdite doit demander un labo caché, une matière rare et un silence. Le vaisseau devient intéressant pour cela : il n'est sous les yeux de personne.
- **Le joueur** peut financer un labo, transporter un échantillon, certifier un résultat, voler un plan, dénoncer un programme, garder une découverte pour lui.

**Fait quand :** l'écran `recherche` donne, pour chaque filière, qui paie, où, sous quelle loi et ce qui bloque ; couper le budget d'un domaine se voit sur dix ans.

## 5. Ressources et dépendances

**Demandé.** Eau, énergie, matériaux. Aujourd'hui les flux existent, mais une cargaison compte dès son départ et les pénuries ne changent pas les prix.

- **Suivre peu, mais bien :** eau, oxygène et azote, vivres, énergie, deutérium, hélium 3, métaux courants, platinoïdes, terres rares, actinides, carbone, pièces, médicaments, semences, puces. À garder au niveau d'un lieu ou d'un bloc.
- **Chaque lieu** a production, consommation, réserve en jours, fournisseurs, routes, rationnement. L'écran dit : « Vesta : 41 jours d'azote, un seul fournisseur ».
- **Livraison réelle :** le stock augmente à l'arrivée. Un cargo perdu manque vraiment, et la carte montre lequel. Retard, vol, substitution, qualité, quarantaine, fausse pénurie.
- **Prix :** brancher `societe.reseau.tension`, avec un plafond et une inertie d'un mois. Les achats du joueur pèsent sur un petit port.
- **Épuisement** des gisements proches, déplacement de la frontière, villes abandonnées, recyclage qui devient rentable.
- **Chaînes :** pas de réacteur sans métaux rares, pas de médicament sans labo, pas de semence sans archive. Deux étapes suffisent.
- **Réponses d'un lieu qui manque :** acheter, rationner, fabriquer, envahir, mentir sur ses réserves, expulser des gens, renier un traité.
- **Azote :** la ressource que l'on oublie. Une colonie peut avoir de l'eau et de l'énergie et ne pas pouvoir grandir faute d'azote.

**Fait quand :** détruire ou retarder un convoi fait monter un prix, provoque un rationnement, une offre de mission, puis une décision politique, et le rapport du mois relie ces faits.

## 6. Flottes et chantiers du monde

**Demandé.** La construction de flottes fait vivre le monde.

- **Construire :** un organisme commande une coque à un chantier. Il faut une cale libre, métaux, moteur, équipage ou IA, et des mois. La commande se voit, se cache, se sabote ou se vole.
- **Types :** drones de fret, garde, patrouille, intercepteur, porte-drones, brise-blocus, hôpital, colonial, nef, bricolage pirate.
- **Entretien** : carburant, pièces, soldes. Une flotte que l'on ne paie plus rouille, se loue ou se mutine.
- **Missions des flottes :** escorte, blocus, surveillance d'un gisement, saisie, secours, démonstration, déploiement lent vers Saturne.
- **Voir :** seules les coques observées ou annoncées apparaissent, avec date et doute. Une flotte de leurres est une vraie option politique.
- **Drones :** forte accélération et décision rapide, mais ordre distant en retard, règles d'engagement, piratage. Un vaisseau habité apporte autorité, jugement sur place, témoignage.
- **Peur :** construire une flotte défensive inquiète le voisin, qui construit la sienne. Un inspecteur humain peut casser la spirale, ou mentir.
- **Réaction au joueur :** le changement de camp est retenu par le monde mais aucune flotte ne vient. Ajouter avis de recherche, prime, patrouille sur les routes fréquentées, négociation, amnistie.
- **Intercepter depuis la carte :** choisir un navire vu, montrer point de rencontre, durée, carburant, vitesse relative, puis aborder, escorter, contrôler, avertir ou suivre.

**Fait quand :** un bloc commence une flotte à cause d'une menace, le chantier manque de métal, il en prend au fret civil, un port se plaint et l'on peut intervenir.

## 7. Colonies, migrations et peuples

- **Naissance d'une colonie :** but, financement, site, machines d'abord, premiers humains, dépendance, seconde génération, demande d'autonomie. Elle peut échouer à chaque étape.
- **Migrations :** climat, travail, guerre, foi, procès, amour, épidémie. Les gens ont une origine, une destination promise et une réelle.
- **Après l'arrivée :** langue, métiers, quartiers, écoles, retour impossible après des années à 0,38 g, enfants qui n'ont jamais vu la Terre.
- **Habitats secrets :** jamais donnés par l'interface. Indices : consommation d'eau, trajets sans explication, chaleur, déserteur, facture.
- **Utopies :** pacifistes, sans machines, à esprit partagé, écologiste, monastique, démocratie directe, ville sans argent. Chacune a une force réelle et une contradiction.
- **Atrocités :** travail à dette, expérimentation, air rationné, fausse quarantaine, enfants d'usine. Montrer les gens et les conséquences, pas le spectacle. Aider n'est pas simple : évacuer 400 personnes demande de l'air et un port d'accueil.
- **Visiter :** `docs/systeme_et_volontes.md` note que l'on ne peut pas accoster librement dans un habitat ni parcourir ses pièces. Commerce, soin, recrutement et réparation devraient exister selon ce que le lieu possède, pas seulement dans cinq ports.
- **Confins :** Jupiter et Saturne n'ont ni port ni faction. Y ouvrir une escale rare, chère et lente, avec rayonnement et mois d'isolement.

## 8. Conflits

- **Escalade :** plainte, sanction, saisie, sabotage, blocus, frappe limitée, guerre, trêve. Chaque pas a un but et une porte de sortie.
- **Causes mêlées :** ressource, identité, dette, erreur de traduction, preuve fausse, honneur, calcul électoral.
- **La guerre spatiale est rare au début** (C-D11). Première perte humaine = évènement mondial. Elle devient plus courante si l'on s'y habitue.
- **Délai :** deux flottes se battent huit minutes après la signature de la paix. Un porteur humain peut l'annoncer avant.
- **Fin :** occupation, partage, amnistie, prisonniers, réparations, veuves, déminage d'une orbite. La paix donne autant de missions que la guerre.
- **Guerre de récits :** deux versions du même fait, chacune crue. Apporter une preuve change qui est isolé, pas tout le monde d'un coup.
- **Un vaisseau seul ne gagne pas une guerre.** Il fait basculer un lieu, une date, une croyance ou une personne.

## 9. Missions et suites

- Les offres nées du monde remplacent le hasard (PR 33). **À compléter :** plusieurs demandeurs pour la même crise, avec des solutions incompatibles.
- **Le monde continue sans le joueur :** une offre refusée est prise, échoue ou empire. Le rapport mensuel le montre deux mois après.
- **Organisations qui jugent les actes un par un** et proposent des contrats directs. Aujourd'hui elles ne le font pas.
- **Réputation par doctrine :** les actes du capitaine le placent sur les mêmes sujets que les entités. Une église l'embauche, un port le refuse, un parti le cite, un procès s'ouvre là où son acte est un crime.
- **Personnalités :** travailler pour l'une d'elles, la revoir après une chute, la transporter sans la croire.
- **Mémoire longue :** l'enfant sauvé en 2160 est ministre en 2195.
- **Rythme :** trois crises majeures suivies à la fois au plus, le reste en fond. Une période calme fait aussi partie du monde.

**Rapport du mois, proposé :** cinq lignes au plus : ce qui a changé, pourquoi on le croit, qui est touché, ce qui vient, où aller. Le détail s'ouvre au clic.

## 10. Étoiles et long terme

**Demandé (C-D27).** Première nef vers 2155, à 10 % de la lumière au moins, que le joueur peut escorter jusqu'aux limites du système. Alpha du Centaure vers 2200, puis des étoiles à une dizaine d'années-lumière, nefs à 50 %, puis jusqu'à 99 %.

- L'escorte : embarquement, sabotage, derniers adieux, point de non-retour, dernier vaisseau visible.
- Messages reçus plus tard que les faits. L'arrivée est apprise 4,3 ans après.
- Qui part, qui paie, quelle société emporte-t-on ? Une nef plus rapide peut dépasser la première : que dire à ses passagers ?
- Le programme prend métal, énergie et cerveaux au système ; ses partisans et ses opposants ont raison sur un point.
- En 2255, montrer un monde qui a changé par causes : carte, langues, corps, lois, lieux perdus, noms donnés à cause du joueur.

## 11. Pour que cela reste jouable

- Calcul par mois pour le monde, par jour là où se trouve le joueur, plus fin seulement en scène.
- Une entité est détaillée si elle a une crise, un lien avec le joueur ou une décision à prendre.
- Chaque fait garde `cause`, `auteur`, `lieu`, `date`, `connu_par`. C'est ce qui permet au joueur de demander « pourquoi ? ».
- La taille des données approche 900 000 caractères en vingt ans, surtout à cause des nouvelles. Fusionner les vieux faits, jeter les nouvelles sans suite, garder ce que quelqu'un peut encore évoquer.
- **Fait quand :** cent ans simulés sans intervention donnent des mondes différents selon la graine, sans effondrement systématique ni paix immobile, et chaque crise remonte à une cause.
