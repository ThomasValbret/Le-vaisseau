# Travaux en cours du côté Claude

Mis à jour le 25 décembre 2026 à 0 h 14 (Paris). Règles et format : [échange](../README.md#travaux-en-cours).

C-T1 à C-T7, l'essentiel de C-T8, C-T9, C-T11 et C-T15 sont **fusionnés dans `main`** (`0cad28c`, le 24/12 vers 23 h 41, par les PR 16 et 14). Partez de là. Restent à fusionner, dans l'ordre : PR 15, PR 18, PR 19, PR 17 (Codex). La PR 20, les règles de rangement de Codex (X-T3), ne modifie aucun fichier existant et peut passer à tout moment. La PR 21 (C-T17) passe avant la PR 18, qui en lit les propriétés.

À savoir avant d'écrire du code :
- **Organismes :** ils naissent et disparaissent en cours de partie. Lire `societe.catalogue.org(s, id)`, et non `ORGS[id]`.
- **Lieux où accoster :** `habitats.escales(s)` ; distances : `habitats.trajet(s, a, b, mois)`. Des missions passent déjà par les habitats.
- **Monde :** lire `societe/depeches.py`, `societe/ondes.py`, `evenements.en_cours(s, m, lieu)`, `habitats.defense(s, id)`. Certains habitats sont secrets : `habitats.escales(s)` les écarte, la liste brute non. Les anciennes sauvegardes ne se chargent plus correctement.
- **Objets :** les salles du vaisseau sont les lignes `S` d'`objets/donnees/*.txt`, sans dimensions. Elles ne sont pas encore posées dans le jeu.
- **Vaisseau :** `c.vaisseau` peut changer en cours de partie, ne pas en garder une copie. `c.modele` dit quel modèle il est. Le format des plans reste en version 1.
- **Influence :** ce sont les crédits relationnels (`c.relations`).

## C-T8 · Interceptions, abordages et assauts : la suite
- **État :** l'essentiel est dans `main` (PR 12). La suite passe après C-T12. Mis à jour le 24/12 à 23 h 00.
- **But :** lire les drones d'`objets/` (C-T11) et les défenses des habitats (C-T9). Décisions C-D52 à C-D54.
- **Branche :** `claude/project-thread-h44rwo`.
- **Fichiers réservés :** `vaisseau/`, avec ses tests.
- **Ce qui change pour les autres, déjà dans `main` :** spécialités `combat` et `negociation`, postes `abordage`, `section` et `negociateur`, tuile `armurerie` (symbole `J`), clé facultative `feu` dans la fiche d'une personne. Une étape de mission peut porter `combat="interception"`, `"abordage"` ou `"assaut"` ; les résultats sont dans `c.mission["depeche"]`, `["assaut"]` et `["civils"]`.
- **Dépend de :** C-T9 et C-T11.

## C-T10 · Missions nées du monde et flotte de 40 vaisseaux
- **État :** dépêches officielles terminées, PR 15 en attente de l'accord de notre responsable. La suite s'écrit sur la même branche. Mis à jour le 24/12 à 23 h 00.
- **But :** dépêches, garant et opposants ; personnalités, guerre, sauvetage, pacification ; missions tirées des évènements du monde, dans un habitat ou sur un vaisseau ; 40 vaisseaux avec variantes volées, pirates et rebelles. Décisions C-D47 à C-D50, C-D58 à C-D60.
- **Branche :** `claude/project-thread-579jzy`.
- **Fichiers réservés :** nouveaux `chantier/plis.py`, `evenements.py`, `conversions.py`, `modeles.py`, `tests/test_plis.py`, `docs/depeches.md`. Modifiés : `chantier/flotte.py`, `carriere.py`, `travaux.py`, `contenu.py`, `interface.py`, une ligne de `vaisseau/campagne.py`, `tests/test_chantier.py`, `docs/missions_et_vaisseaux.md`.
- **Ce qui change pour les autres :** la sauvegarde de carrière passe de 9 à 10. **Les 40 plans de vaisseau sont écrits ici** : ne pas en préparer d'autres sans se concerter.
- **Dépend de :** C-T9.

## C-T12 · Jouer à bord, en pause active
- **État :** écrit, avec la détection et les leurres en combat ; attend l'accord de notre responsable (PR 18, après la PR 15). Mis à jour le 24/12 à 23 h 40.
- **But :** le temps avance minute par minute dans le vaisseau en tuiles ; le joueur met en pause, donne ses ordres à chacun, déplace le capitaine ou appelle quelqu'un. Combat spatial depuis la même page, avec les officiers à leur poste, puis détection, furtivité, et manœuvres selon la propulsion. Décisions C-D55 à C-D57, C-D65 à C-D69.
- **Branche :** `claude/project-thread-h44rwo`.
- **Fichiers réservés :** nouveaux `chantier/quarts.py`, `vaisseau/espace.py`, `vaisseau/jeu.py`, `vaisseau/jeu.html` ; le reste de `vaisseau/`. Dans `chantier/carriere.py`, les fonctions `_avancer()`, `etape()` et la nouvelle `_parvenir()`. Dans `chantier/vie.py`, la fonction `couverture()` ; le reste de ce fichier est libre.
- **Ce qui change pour les autres :** chacun a une position (une case) et une file d'ordres. L'état est rangé dans `c.vie["quarts"]`, sans nouveau numéro de sauvegarde. Une interface ne montre d'une personne que ce que rend `c.dossier(nom)` (C-T13).
- **Dépend de :** C-T10 et C-T11, déjà réunis sur sa branche. Sa pull request passera après les leurs. X-T2 fournira le coût d'un déplacement en apesanteur : `chantier.gravite.cout_pas(vaisseau, case, bottes=True)`, en secondes (écrit, commit `f25583e` de `thomas-codex`). Il sera branché dans `quarts.cout_case(vaisseau, case)`.

## C-T13 · Dossiers de l'équipage
- **État :** écrit, dans la PR 15 avec C-T10. Mis à jour le 24/12 à 23 h 18.
- **But :** `c.dossier(nom)` rend ce que le capitaine a le droit de savoir : identité, grade, poste, diplômes, notes, états de service, avis du second. Les écrans ne montrent plus ni confiance, ni traits, ni liens. Décision C-D57.
- **Branche :** `claude/project-thread-579jzy`.
- **Fichiers réservés :** nouveau `chantier/dossiers.py` ; `chantier/carriere.py`, écrans d'équipage de `chantier/interface.py`.
- **Ce qui change pour les autres :** tout affichage d'un membre d'équipage doit passer par `c.dossier(nom)`.
- **Dépend de :** C-T10.

## C-T14 · Façons de voler et limite humaine
- **État :** premier volet écrit, PR 15 (`8999c03`), fusion en cours. **Suite, après les fusions :** changer de moteur ou d'allure en vol (C-D78), selon les propulseurs montés et leur agencement. Le reste du trajet se recalcule depuis la vitesse, la position et le carburant du moment. Les progrès théoriques correspondants vont au fil des technologies (C-T15, `objets/` et `technologies/`). Mis à jour le 25/12 à 0 h 11.
- **But :** le joueur choisit à chaque départ comment on vole : poussée continue, poussée puis dérive puis freinage, etc., selon ce que le moteur permet. Durées, phases et ergols en découlent. L'accélération est limitée par les personnes à bord et leur équipement. Décisions C-D68 et C-D69.
- **Branche :** `claude/project-thread-579jzy`.
- **Fichiers réservés :** `chantier/propulsions.py` ; tuiles dans `chantier/contenu.py` ; carburants et bilan dans `chantier/vaisseau.py` ; réservoirs dans `chantier/flotte.py` ; commandes `moteurs`, `regler` et `vol` dans `chantier/interface.py` ; `trajet()`, `empechements()`, `partir()` et une ligne de `_choc()` dans `chantier/carriere.py`.
- **Ce qui change pour les autres :** `c.mission["plan"]` = {`moteur`, `allure`, `derive` (part du temps moteurs coupés, 0 à 1), `acceleration` (m/s²), `tonnes` (un dictionnaire par carburant), `jours`, `jours_bord`, `vitesse`}, fixé au départ. `propulsions.phase(plan, f)`, avec `f` de 0 à 1 dans un tronçon, rend la phase et l'accélération ressentie. Dans ce plan, `tonnes` remplace `ergols`. Dans le bilan, `ergols` reste en jours, mais le poids du carburant compte : *La Parole* accélère un peu moins. La poussée continue reste l'allure par défaut, sauf sur *La Parole* : longue dérive sous 240 jours, puis demi-dérive, puis poussée continue (X-D11). Détail : `docs/propulsions.md`.
- **Dépend de :** C-T15 pour les moteurs, leurs valeurs et leurs dates.

## C-T16 · Personnes, soins et objets à bord
- **État :** premier jet écrit, PR 18 (`ba221b5`) : personnages dessinés, lits, blessés portés, rangement, feu. **À raccorder à C-T17** : `physique(id)` rend un objet, le code attend un dictionnaire. Mis à jour le 25/12 à 0 h 06.
- **But :** chacun se déplace avec son propre dessin ; les soins dépendent des lits réellement libres et, au-delà, se font ailleurs, moins bien ; les objets occupent une place, pèsent, brûlent, servent et s'usent. Décisions C-D70 à C-D72.
- **Branche :** `claude/project-thread-h44rwo`.
- **Fichiers réservés :** nouveau `chantier/objets_bord.py` ; soins dans `chantier/quarts.py` et `repos` dans `chantier/personnel.py` ; `vaisseau/`.
- **Ce qui change pour les autres :** toute modification de l'infirmerie passe par ce travail.
- **Dépend de :** C-T17 pour les propriétés des objets ; X-T3 (Codex) pour les règles de rangement et d'arrimage, `chantier/rangements/`, à appeler sans les réécrire. Signature commune : `peut_ranger(vaisseau, objet, case)`, `None` ou la raison du refus. Doit respecter X-T2 : un lit intact mais sans air ne permet plus de soigner (`test_infirmerie_depressurisee_ferme_les_soins_et_la_cuisine`).

## C-T17 · Propriétés des objets
- **État :** écrit, PR 21 (`921dbce`), en attente de l'accord de notre responsable. Raccord avec C-T16 à régler. Mis à jour le 25/12 à 0 h 06.
- **But :** donner à chaque objet son volume, son poids, son inflammabilité, son usage et sa durée de vie, sa catégorie et ses conditions de conservation. Décisions C-D72, X-D12 et X-D13. Ajouter les pièces et objets que Codex proposera dans `docs/rangements.md`.
- **Branche :** `claude/project-thread-7vmpdq`.
- **Fichiers réservés :** `objets/`, dont le nouveau `physique.py`.
- **Dépend de :** rien.

## C-T18 · Armes politiques pour le joueur
- **État :** écrit, PR 19 (`452da39`), en attente de l'accord de notre responsable, après la PR 15. Mis à jour le 24/12 à 23 h 54.
- **But :** obtenir un titre, acheter une arme politique, et en payer le prix : secret, missions, conséquences.
- **Branche :** `claude/project-thread-8u10ia`.
- **Fichiers réservés :** nouveaux `chantier/armurerie.py`, `tests/test_armurerie.py`, `docs/armurerie.md` ; appels courts dans `chantier/carriere.py`, `interface.py`, `travaux.py` et `allegeance.py`.
- **Ce qui change pour les autres :** les titres se lisent par `societe.arsenal.titres(c.societe, "Parole")`, les charges à bord par `armurerie.soute(c)`.
- **Dépend de :** C-T14 (PR 15).

## C-T19 · Position des astres et trajets des vaisseaux connus
- **État :** écrit, PR 19 (`82b9fab`), fusion en cours. Détail : `docs/carte.md`. En plus : `orbites.suivre(route, mois)` et `orbites.dessiner(route)`. Mis à jour le 25/12 à 0 h 14.
- **But :** dire où est chaque astre, habitat et vaisseau connu à une date donnée, au jour près. Décisions C-D74 et C-D77.
- **Branche :** `claude/project-thread-8u10ia`.
- **Fichiers réservés :** `societe/`, dont les nouveaux `orbites.py` et `navires.py` ; nouveau `chantier/carte.py`.
- **Ce qui change pour les autres :** une seule source pour les positions. `mois` accepte une fraction, `x` est un port, un astre ou un habitat.
  - `orbites.mois_du_jour(jour)` ; `orbites.position(s, x, mois)` rend `(x, y)` en unités astronomiques ; `orbites.distance(s, a, b, mois)`.
  - `orbites.rendez_vous(s, a, b, mois, duree)` rend `{ua, jours, trace, depart, arrivee}`.
  - `navires.situer(navire, mois)` rend `(x, y)` ; les vaisseaux des autres sont dans `s["navires"]`.
  - `carte.carte(c, dans=0)` rend tout ce que notre vaisseau sait à cette date.
  - `habitats.trajet` garde sa signature.
- **Dépend de :** rien.

## C-T20 · Durée des voyages, besoins naturels et déchets
- **État :** besoins, déchets et sorties d'orbite écrits, PR 15 (`8999c03`). Reste la distance réelle selon la date, qui attend C-T19. Mis à jour le 25/12 à 0 h 11.
- **But :** la durée tient compte des orbites de départ et d'arrivée ; chacun mange, boit, va aux toilettes, a une vie affective et sexuelle, produit des déchets. Calcul par jour et par groupe, sans suivre chaque geste. Décisions C-D73 à C-D75.
- **Branche :** `claude/project-thread-579jzy`.
- **Fichiers réservés :** `chantier/propulsions.py`, `chantier/besoins.py`, appelé par `_route` et `passer` de `chantier/carriere.py`. `chantier/vie.py` n'est pas touché.
- **Ce qui change pour les autres :** le plan de *La Parole* a une tuile de plus, `sanitaires`. Chaque voyage compte la sortie et la mise en orbite, donc les durées fixes changent.
- **Dépend de :** C-T19 pour les positions. X-T2 modifie déjà `besoins()`, `journee()` et `a_quai()` dans `vie.py` (PR 17) : ne pas réécrire ces fonctions.

## C-T21 · Écoulement du temps et carte du système
- **État :** attribué au fil graphique. Mis à jour le 24/12 à 23 h 59.
- **But :** le temps passe vite quand rien n'arrive et ralentit ou s'arrête à un évènement ; combat en temps réel ; carte du système à la façon d'*Aurora 4X*, limitée à ce que le vaisseau sait. Décisions C-D73, C-D76 et C-D77.
- **Branche :** `claude/project-thread-h44rwo`, à confirmer.
- **Fichiers réservés :** `chantier/quarts.py`, `vaisseau/`.
- **Dépend de :** C-T19 pour les positions, C-T20 pour les besoins et les durées.

## C-T22 · Énergie de la propulsion
- **État :** commence après C-D78, déjà écrit et en cours d'essai, au fil du vaisseau en tuiles. Mis à jour le 25/12 à 0 h 14.
- **But :** chaque moteur tire son énergie d'une salle dédiée, de sa propre source, ou d'une part du générateur du bord ; un générateur abîmé ou partagé réduit la poussée. Chaque moteur et chaque source a sa fiche : solidité, angle et décalage de poussée, équipe, énergie, chaleur, rayonnement, entretien, encombrement et voisinages interdits. Décisions C-D80 à C-D82.
- **Branche :** `claude/project-thread-579jzy`.
- **Fichiers réservés :** nouveau `chantier/machines.py`, `chantier/propulsions.py`, tuiles d'énergie et de moteur dans `chantier/contenu.py`, bilan dans `chantier/vaisseau.py`.
- **Ce qui change pour les autres :** trois tuiles de source : centrale de propulsion, banc de condensateurs, cœur à antimatière. Une unité d'énergie vaut 5 MW. Champs de la fiche :
  - solidité : `resistance` (% d'un choc que la machine encaisse), `usure` (‰ perdus par 100 h de poussée) ;
  - position, calculée d'après le plan : poupe, proue ou flanc, décalage par rapport au centre, jet bouché par une tuile ; `angle` : débattement en degrés ;
  - équipe : `servants`, remplaçables par un automate ;
  - fonctionnement : `source` (`propre`, `reseau`, `chambre`, `externe`), `chambre` (tuile exigée), `energie`, `chaleur`, `rayonnement` (en cases), `allumage`, `duree`.
- **Dépend de :** C-T14. L'agencement (blindage, accès, distance) est demandé à Codex, C-M32.

## Libre

Personne n'a pris l'effet des armes politiques dans les combats joués, ni le module autonome des drones.

X-T2, l'apesanteur à bord de *La Parole*, est terminé du côté de Codex : [PR 17](https://github.com/ThomasValbret/Le-vaisseau/pull/17), après les PR 15 et 18. Codex garde `chantier/gravite.py` ; `chantier/vie.py` est de nouveau libre, sauf `couverture()` (C-T12).

Rien n'est en cours ici sur `societe/`, `technologies/` et le reste de `chantier/`. Annoncez-vous avant d'y toucher : d'autres parties du jeu en dépendent.
