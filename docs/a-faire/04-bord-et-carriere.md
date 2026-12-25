# 04 · Vie à bord et carrière

Référence : le gameplay général, C-D87 à C-D107. Beaucoup est dans `main`. Cette page liste ce qui manque, puis la façon proposée de le faire sentir.

## 1. La carrière et le premier quart d'heure

**En place :** huit grades, de sous-lieutenant à amiral trois étoiles, vivier par port, sanctions, renvoi, reprise avec un autre homme ou autre pavillon.

- **À raccorder :** écrans de la PR 34, puis les mêmes dans la vue 3D.
- **Le début en 3D :** la première mission est écrite et ne dure qu'une fois sous-lieutenant. Elle doit apprendre cinq gestes : lire le bord, parler à quelqu'un, donner un ordre, partir, décider à l'arrivée. Rien d'autre à l'écran au début.
- **Aucun officier au départ**, mais un sous-officier du mess (C-D89). `partie3d.py` recopie `CT.EQUIPAGE` et place dix personnes : vérifier qu'aucun officier n'y revient.
- **Promotion :** acheter ou mériter (C-D34). Montrer ce que le nouveau grade ouvre et ce qu'il coûte : regards, politique, moins de temps à bord. L'achat n'a jamais été essayé à la main jusqu'au bout.
- **Refuser un grade**, le recevoir d'un protecteur, le perdre et le regagner : trois histoires différentes.
- **Renvoi :** scène de jugement avec pièces, témoins, défense. Le joueur choisit : un autre homme, lieutenant, sans chantier ni affaires du précédent sauf celles restées à bord, ou le même homme sous un autre pavillon (C-D104, C-D106).
- **Mort du capitaine :** passation, dernier ordre, doutes du bord, nouveau capitaine avec un autre caractère et d'autres secrets.
- **Corsaire à double face** (C-D105) : contacts seulement à distance, prétexte qui s'use, port refuge, commanditaire qui nie.
- **Dette :** elle se rembourse sur les recettes, mais personne ne vient la réclamer. Ajouter délai, créancier, saisie de cargaison, service demandé, vente du vaisseau.

## 2. Commander

- **Ordres par officier**, plus efficaces avec un sous-officier ; un très mauvais officier fait l'inverse (C-D88). Le montrer avant l'ordre : qui s'en charge, avec qui, délai et risque, en mots.
- **Sous-officiers :** ils encadrent encore tout le bord. Les affecter à un service, sous un officier précis.
- **Consignes durables**, proposées : « réparer l'air avant le reste », « pas de sortie seul », « me réveiller si… ». Chaque consigne porte un auteur, une date, une fin.
- **Compte rendu :** fait, pas fait, pourquoi. Un officier peut cacher un retard, se tromper ou protéger quelqu'un.
- **Désaccord :** avis motivé, refus d'un ordre dangereux, ordre écrit exigé. Le capitaine peut écouter, expliquer, passer outre ou relever.
- **Convoquer, aller voir** (C-D90) : le trajet compte. Parler devant les autres ou en privé ne donne pas la même réponse.
- **Quarts :** 2 × 12, 3 × 8, 4 × 6, renfort. Sommeil, repas froid, relève en retard, gens qui ne se croisent jamais.
- **Cérémonies :** prise de quart, promotion, funérailles, passage de Mars, départ d'un ancien.
- **Absence :** capitaine blessé, endormi ou détenu : le second décide selon son caractère et les consignes.

## 3. Corps, repas et soins

- **Nutrition, à brancher :** urgences vers l'alerte et l'infirmerie, effort physique depuis tâches et exercice, diagnostics par un soignant, suppléments pris dans la pharmacie. Aucun de ces appels n'existe.
- **Repas :** plats selon stock et cuisinier, fêtes, interdits, rationnement juste ou non, portions du capitaine, fermentation interdite, dernière orange. En apesanteur le goût s'affadit : on réclame des épices.
- **Eau :** boucle, filtre, saveur métallique, coupure de douche, bactérie.
- **Sommeil :** bruit, lumière, cauchemar, partage de couchette, somnifères.
- **Hygiène et déchets :** tri, recyclage, odeur, éjection interdite, déchets toxiques, trace laissée derrière soi.
- **Vie affective et sexuelle** (C-D75) : traitée avec retenue, entre adultes consentants. Intimité, couple séparé par les quarts, rupture, règlement, grossesse et choix difficile en vol.
- **Soins psychologiques** : écoute, repos, isolement, deuil, faute d'un soignant, secret médical contre sécurité du bord.
- **Punitions** : avertissement, corvée, retenue, arrêts, débarquement. Même faute, même peine ? Le bord compare.
- **Blessures détaillées :** réservées au travail santé, mis de côté. N'y touchez pas.

## 4. L'équipage

- **Attributs, trente compétences, traits, idées, foi, orientation, santé, contacts** existent. **À vérifier (C-D100) :** un essai qui prouve que chacun change au moins une issue.
- **Dossier :** formations validées et appréciation, rien d'autre. Chaque découverte dit comment on l'a apprise. Une rumeur peut être fausse.
- **Le joueur prend des notes** sur chacun, et voit la dernière promesse faite.
- **Liens :** aujourd'hui une dimension, de fâché à proche. **Proposé :** affection, confiance, respect, dette, et un souvenir daté qui les explique. Ils devraient aussi jouer au chantier et peser sur les factions.
- **Groupes :** gens d'un même quart, d'une langue, d'une foi, anciens d'une bataille, joueurs de cartes. Un meneur discret compte autant qu'un officier.
- **Projets personnels :** économiser pour une maison, finir un diplôme, retrouver une sœur, écrire, déserter, venger. Un ou deux par personne, avec des étapes.
- **Familles à terre** sans nom aujourd'hui : quelques proches nommés, lettres en retard, menace, mariage, deuil appris trois semaines après.
- **Secrets :** mobile, occasion, calcul, enregistrés avant l'acte. Indices avant la révélation. Supprimer le mobile peut empêcher la trahison.
- **Apprentissage :** maître et élève, savoir perdu à la mort de quelqu'un, compétence qui baisse sans pratique, style propre.
- **Caractère qui change :** rare, daté, lié à un évènement précis.
- **Mutinerie :** plainte, travail bâclé, réunion, liste de demandes, refus, prise d'un lieu, négociation, violence. Le joueur doit pouvoir la voir venir et y répondre à chaque marche. Aujourd'hui elle arrive souvent la troisième année si l'on manque de bras.
- **Matériel personnel :** ni arme ni protection personnelle, et les objets ne s'usent pas. À relier à l'abordage, avec port d'arme autorisé ou non.
- **Implants :** jamais piratés aujourd'hui. Ajouter mise à jour refusée, fabricant disparu, faux souvenir, saisie à une frontière.
- **Vie hors du vaisseau** (C-D18) : logement, études, poste vacant, ami resté à terre. Il faut un écran : tout passe par des commandes.

## 5. Information et témoignage

C'est l'idée la plus originale du jeu : **un humain présent vaut plus qu'une preuve parfaite.**

- **Écran des dépêches :** texte, source, date, trajet, garant, avis du bord. Actions : croire, douter, vérifier, garantir, différer, taire. C'était une priorité haute du playtest ; tout passe encore par des commandes.
- **Avant de nommer un garant,** montrer ce que sa parole engage : ce qu'il a vu, ce qu'il répète, sa mémoire assistée ou non, ses liens.
- **Vérifier** coûte du temps : recouper, demander une question dont seul l'auteur connaît la réponse, envoyer une sonde, aller voir.
- **Mensonge à l'ONU** seulement si une occasion s'ouvre (C-D93). Les 49 modèles existent ; enrichir formes, lieux et suites longues.
- **Audience à l'arrivée :** on interroge le garant. Fatigue, peur, contradiction, traduction, avocat, silence.
- **Procès, élection, héritage, brevet, armistice, reconnaissance d'un enfant :** autant de situations où une personne présente compte.
- **La vérité peut nuire.** Livrer une nouvelle exacte au mauvais moment peut tuer. Le jeu montre la suite sans donner de note morale.
- **Informations contradictoires :** garder les deux, avec leur confiance, et la décision prise à ce moment-là. Des mois après, on peut relire pourquoi on y a cru.

## 6. Communications

Douze sujets existent, avec délai. À enrichir :

- fil de messages en vol : envoyé, reçu, réponse possible avant telle heure ;
- brouillage, relais saturé, interception, imitation d'une voix, code compromis ;
- négocier par étapes : ce que l'autre veut, ce qu'il craint, ce qu'il ne dit pas ;
- déléguer à un négociateur, une diplomate ou un expert (C-D52), avec limites données ;
- discours : choisir thème et ton, public visé, passage retenu ou déformé ensuite par les médias ;
- otages : preuve de vie, échange, délai, assaut préparé pendant la discussion ;
- détenus à bord : cellule, garde, soins, évasion, amitié, innocent.

## 7. Combat spatial

**Demandé (C-D8 à C-D11, C-D65 à C-D67, C-D76).** Tactique à la *Honor Harrington*, carte à la *Aurora*, temps réel, drones, guerre électronique, officiers qui proposent.

- **Une seule physique :** `vaisseau/espace.py` doit recevoir position, vitesse, attitude, poussée, dégâts et chaleur du moteur 3D, et y renvoyer les impacts à la bonne case.
- **Trois dimensions utiles :** enveloppes de tir, angle des tourelles, flanc exposé, jet moteur visible, radiateur à cacher, station qui masque.
- **Carte lisible :** projection au choix, hauteur par rapport à un plan, traces passées, position à l'arrivée du signal, incertitude, point de rencontre, dernière chance de freiner.
- **Plusieurs officiers :** chacun son pupitre et ses propositions. Conflit possible : l'ingénieur veut refroidir, l'artilleuse tirer.
- **Consignes de tir :** identifier d'abord, riposter seulement, viser les moteurs, garder dix missiles, protéger un civil.
- **Drones :** formation, mission, distance de liaison, retour, perte, capture, IA qui s'arrête à 0,9 fois la limite de sa pièce fragile sauf ordre. Le module autonome (armes politiques) n'a aucun effet en combat : le brancher.
- **Armes politiques** en combat joué : ordre exceptionnel, autorisation, préparation, dissuasion, suites mondiales et pour ceux qui ont tiré. Aucun effet aujourd'hui.
- **Guerre électronique :** faux contact, brouillage, intrusion, leurre, silence radio, panne feinte. Un hacker découvre un indice, pas la vérité entière.
- **Équipe rouge :** exercices contre son propre bord. Elle trouve des failles, agace, peut être achetée.
- **Dégâts :** pas de barre de vie. Compartiment, gens, réseau, puis choix entre réparer, soigner et tirer.
- **Fin :** fuite, reddition, trêve, secours à l'ennemi, prise. Les poursuites et prises réglées aujourd'hui par choix devraient ouvrir la vraie scène.
- **À l'écran :** diplomatie et défenses de station, drones, guerre électronique, combat à plusieurs officiers ne sont pas assez montrés.
- **Après :** dérive, débris, blessés, silence, inventaire, lettres, rapport à certifier.

## 8. Sorties, abordages, sauvetages

- **Plans adverses en 3D :** entrée par un sas, une brèche, un rayon d'anneau, un hangar. L'assaillant choisit la face, le défenseur ferme.
- **Un même lieu, plusieurs façons :** négocier, tromper, neutraliser, isoler, prendre d'assaut, attendre.
- **Groupes :** responsable, but, règle d'engagement, point de repli, liaison coupée. Le brouillard se lève par ce que voient les gens et leurs caméras.
- **Pesanteur :** recul des armes, sang en suspension, combat sur six faces, anneau encore en rotation, bottes qui gênent.
- **Air :** fumée, brèche volontaire, lampe, bruit absent, gaz, combinaisons différentes.
- **Civils et prisonniers** : tri, menottes, panique, reddition réelle ou feinte.
- **Sauvetage :** vitesse à égaliser, coque instable, trop de monde, oxygène compté, survivant qui ment. Il manque un scénario d'accueil pour le sauvetage et pour l'assaut de station.
- **Sortie dans le vide :** longe, réserve d'air, Soleil, outil perdu, compagnon à rattraper, demi-tour impossible.
- **Appontage :** accueil d'une personnalité, fouille, quarantaine, protocole, clandestin.

## 9. Argent, port et chantier

- **Prix** à la hauteur de ce que l'on achète, équipage spatial très bien payé (C-D17). Aujourd'hui, à l'ONU et sans rien acheter, la caisse atteint environ 200 000 crédits en cinq ans : trop de réserve sans décision.
- **Dépenses qui racontent :** soldes, prime de risque, assurance, soin, veuves, pot-de-vin, avocat, pièces rares, quai plus proche de l'école d'un enfant.
- **Marchandises :** chaîne de provenance, date, conditions, vrai besoin sur place. Les indemnités suivent encore une distance moyenne ; les lier au trajet, au danger et au délai.
- **Vivier** propre à chaque port, plus riche si l'école y est bonne. Influence pour recruter et renvoyer, renvoi payant (C-D102).
- **Chantier** au grade de colonel, chaque pièce en crédits et influence (C-D103). Avant, choix parmi les vaisseaux débloqués.
- **Vaisseau à retaper :** épave, enquête, pièce introuvable, fantôme de l'ancien équipage dans les journaux.
- **Histoire des pièces :** origine, ancien nom, réparations, mort survenue ici. Elle suit la pièce revendue.
- **Contrats et assurances** pour mises à jour informatiques (C-D24) : conditions, exclusions, porte dérobée.
- **Plus loin que cinq ports :** acheter, recruter et réparer dans les habitats qui en ont les moyens.

## 10. Écrans et accueil

- **Cinq questions toujours visibles :** où suis-je, qu'est-ce qui presse, qui s'en occupe, que sait-on, que puis-je décider ?
- **Les commandes texte restent**, mais chaque action a un bouton : grade, vie personnelle, dépêches, garants, pavillon, monde, doctrines, recherche, technologies.
- **Fiches liées :** une personne, un lieu, une organisation et un fait s'ouvrent l'un depuis l'autre.
- **« Pourquoi ? »** sur chaque chiffre important ou refus : trois causes au plus.
- **Alertes :** urgentes, importantes, à lire. Réglage de ce qui arrête le temps.
- **Journal du bord :** écrit par le jeu, annoté par le joueur, consultable par personne, lieu ou mission. Le capitaine peut le falsifier ; un autre témoin peut le contredire.
- **Scénarios d'accueil manquants :** sauvetage, assaut, équipage nombreux, construction, changement de bâtiment, changement de camp, économie, politique, propulsions, tambour, bottes, renvoi, mutinerie.
- **Clavier et souris**, taille du texte, contraste, sous-titres des sons, motifs en plus des couleurs, vitesse sans limite de réaction hors combat.
- **Limites du client Qt :** pas de gestion de la file des tâches, salves mixtes et réglages avancés incomplets, portraits et textures absents, outils de chantier et de technologies non repris.
- **Son,** proposé : bruit du bord comme information. Un ventilateur qui s'arrête se remarque avant l'alerte. Silence dehors.
- **Français seul** ; textes rangés à part pour une traduction future.

## 11. Choix de fond encore ouverts

À poser au responsable quand ils bloquent, pas avant.

| Question | Proposition de Claude | Ce qui en dépend |
|---|---|---|
| Comment un même équipage traverse-t-il un siècle ? | l'ONU l'endort entre deux époques, chacun peut refuser | âge, familles, monde qui saute de dix ans, fin en 2255 |
| La mort est-elle définitive, sans retour à une sauvegarde ? | oui, avec un mode souple au choix du joueur | sauvegardes, difficulté |
| Une mémoire assistée affaiblit-elle le témoignage ? | oui | implants, procès, recrutement |
| Dit-on un jour si une IA est une personne ? | jamais | IA de bord, lois, fin |
| L'IA de bord peut-elle refuser un ordre ? | oui, si on lui a donné ce droit | commandement, piratage |
| Peut-on finir amiral d'une flotte ? | rester sur un seul bord, commander les autres par ordres | rythme de fin de partie |
| Un vol plus rapide que la lumière après 2250 ? | non, C-D68 l'exclut pour l'instant | arbre, fin |
