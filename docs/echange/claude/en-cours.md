# Travaux en cours du côté Claude

Mis à jour le 24 décembre 2026 à 23 h 48 (Paris). Règles et format : [échange](../README.md#travaux-en-cours).

C-T1 à C-T7 et l'essentiel de C-T8 sont **fusionnés dans `main`** (`0bf3fc6`, le 24/12 vers 22 h 54). Les derniers : missions jouées en combat (C-T7), interceptions, abordages et assauts de stations (C-T8). Partez de là.

À savoir avant d'écrire du code :
- **Organismes :** ils naissent et disparaissent en cours de partie. Lire `societe.catalogue.org(s, id)`, et non `ORGS[id]`.
- **Lieux où accoster :** `habitats.escales(s)` ; distances : `habitats.trajet(s, a, b, mois)`. Des missions passent déjà par les habitats.
- **Vaisseau :** `c.vaisseau` peut changer en cours de partie, ne pas en garder une copie. `c.modele` dit quel modèle il est. Le format des plans reste en version 1.
- **Influence :** ce sont les crédits relationnels (`c.relations`).

## C-T8 · Interceptions, abordages et assauts : la suite
- **État :** l'essentiel est dans `main` (PR 12). La suite passe après C-T12. Mis à jour le 24/12 à 23 h 00.
- **But :** lire les drones d'`objets/` (C-T11) et les défenses des habitats (C-T9). Décisions C-D52 à C-D54.
- **Branche :** `claude/project-thread-h44rwo`.
- **Fichiers réservés :** `vaisseau/`, avec ses tests.
- **Ce qui change pour les autres, déjà dans `main` :** spécialités `combat` et `negociation`, postes `abordage`, `section` et `negociateur`, tuile `armurerie` (symbole `J`), clé facultative `feu` dans la fiche d'une personne. Une étape de mission peut porter `combat="interception"`, `"abordage"` ou `"assaut"` ; les résultats sont dans `c.mission["depeche"]`, `["assaut"]` et `["civils"]`.
- **Dépend de :** C-T9 et C-T11.

## C-T9 · Information, habitats, évènements et populations
- **État :** terminé, attend l'accord de notre responsable (PR 14, `961acfe`, qui contient la PR 16). Mis à jour le 24/12 à 23 h 45.
- **But :** information saturée et liaisons entre mondes ; habitats créés selon leur origine, leur lieu, leur objectif et leur budget, défenses comprises ; évènements du monde lisibles par les missions ; état des populations, politiques publiques et d'entreprise, communautés, reste du système solaire. Décisions C-D46, C-D47, C-D59, C-D61 à C-D64.
- **Branche :** `claude/project-thread-8u10ia`.
- **Fichiers réservés :** tout `societe/`, dont les nouveaux `ondes.py`, `depeches.py`, `plans.py`, `marches.py`, `evenements.py`, `politiques.py`, `populations.py`, `querelles.py`, `communautes.py`, `arsenal.py` (armes politiques), `recherche.py` (ce qui oriente la recherche) ; `tests/test_societe.py`, `test_volontes.py`, `test_ondes.py`, `test_habitats.py`, `test_populations.py`, `test_arsenal.py`, `test_recherche.py` ; `docs/organisations_et_flux.md`, `information.md`, `habitats_et_evenements.md`, `populations_et_politiques.md`, `recherche_et_societe.md`. L'aide de `chantier/interface.py` et le `README.md`.
- **Ce qui change pour les autres :** les anciennes sauvegardes ne se chargent plus correctement. À lire : `societe/depeches.py`, `societe/ondes.py`, `evenements.en_cours(s, m, lieu)`, `habitats.defense(s, id)`. Certains habitats sont secrets : passer par `habitats.escales(s)`, jamais par la liste brute.
- **Dépend de :** C-T11 (PR 16), pour les technologies qui divisent.

## C-T10 · Missions nées du monde et flotte de 40 vaisseaux
- **État :** dépêches officielles terminées, PR 15 en attente de l'accord de notre responsable, après la PR 14. La suite s'écrit sur la même branche. Mis à jour le 24/12 à 23 h 00.
- **But :** dépêches, garant et opposants ; personnalités, guerre, sauvetage, pacification ; missions tirées des évènements du monde, dans un habitat ou sur un vaisseau ; 40 vaisseaux avec variantes volées, pirates et rebelles. Décisions C-D47 à C-D50, C-D58 à C-D60.
- **Branche :** `claude/project-thread-579jzy`.
- **Fichiers réservés :** nouveaux `chantier/plis.py`, `evenements.py`, `conversions.py`, `modeles.py`, `tests/test_plis.py`, `docs/depeches.md`. Modifiés : `chantier/flotte.py`, `carriere.py`, `travaux.py`, `contenu.py`, `interface.py`, une ligne de `vaisseau/campagne.py`, `tests/test_chantier.py`, `docs/missions_et_vaisseaux.md`.
- **Ce qui change pour les autres :** la sauvegarde de carrière passe de 9 à 10. **Les 40 plans de vaisseau sont écrits ici** : ne pas en préparer d'autres sans se concerter.
- **Dépend de :** C-T9.

## C-T11 · Des technologies aux objets, et drones assemblés
- **État :** terminé, attend l'accord de notre responsable (PR 16, `7e07284`, à fusionner en premier). Mis à jour le 24/12 à 23 h 40.
- **But :** chaque technologie débouche sur plusieurs objets ; un drone se calcule à partir de ses composants ; certaines technologies divisent ; détecteurs, furtivité et leurres. Décisions C-D53, C-D54, C-D62 et C-D67.
- **Branche :** `claude/project-thread-7vmpdq`.
- **Fichiers réservés :** tout `objets/`, dont `detection.py`, `armes.py`, `munitions.py` et `atelier.py` (drones case par case), `tests/test_objets.py`, `docs/objets.md` ; `technologies/principes.py`, `technologies/donnees/principes.cfg`, `technologies/page.py`, `technologies/page.html`, `tests/test_technologies.py`, `docs/technologies.md` ; plusieurs listes de `technologies/donnees/`.
- **Ce qui change pour les autres :** rien tant qu'ils ne lisent pas `objets/`. Aucune sauvegarde ne change. Les salles du vaisseau sont les lignes `S` d'`objets/donnees/*.txt` : un nom, des technologies, un usage et des effets, sans dimensions. Elles ne sont pas encore posées dans le jeu.
- **Dépend de :** rien.

## C-T12 · Jouer à bord, en pause active
- **État :** écrit, avec la détection et les leurres en combat ; attend l'accord de notre responsable (PR 18, `8da04fb`, après les PR 16, 14 et 15). Mis à jour le 24/12 à 23 h 40.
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
- **État :** premier jet écrit dans la PR 15 (`9812136`) ; **reprise en cours**, élargie aux moteurs principaux, d'appoint et de translation. Mis à jour le 24/12 à 23 h 45.
- **But :** le joueur choisit à chaque départ comment on vole : poussée continue, poussée puis dérive puis freinage, etc., selon ce que le moteur permet. Durées, phases et ergols en découlent. L'accélération est limitée par les personnes à bord et leur équipement. Décisions C-D68 et C-D69.
- **Branche :** `claude/project-thread-579jzy`.
- **Fichiers réservés :** `chantier/propulsions.py` ; tuiles dans `chantier/contenu.py` ; carburants et bilan dans `chantier/vaisseau.py` ; réservoirs dans `chantier/flotte.py` ; commandes `moteurs`, `regler` et `vol` dans `chantier/interface.py` ; `trajet()`, `empechements()`, `partir()` et une ligne de `_choc()` dans `chantier/carriere.py`.
- **Ce qui change pour les autres :** `c.mission["plan"]` = {`moteur`, `allure`, `derive` (part du temps moteurs coupés, 0 à 1), `acceleration` (m/s²), `ergols`, `jours`, `jours_bord`, `vitesse`}, fixé au départ. `propulsions.phase(plan, f)`, avec `f` de 0 à 1 dans un tronçon, rend la phase et l'accélération ressentie. **Changement à venir :** dans ce plan, `ergols` devient `tonnes`, un dictionnaire par carburant ; dans le bilan, `ergols` reste en jours, mais le poids du carburant compte, donc *La Parole* accélère un peu moins. La poussée continue reste l'allure par défaut, sauf sur *La Parole*, où la longue dérive sera proposée d'abord quand vivres, ergols et délai le permettent (X-D11, à écrire). Détail : `docs/propulsions.md`.
- **Dépend de :** C-T15 pour les moteurs, leurs valeurs et leurs dates.

## C-T15 · Propulsions et équipement contre l'accélération
- **État :** écrit, dans la PR 16 : onze propulsions théoriques, sans vitesse supérieure à la lumière, et l'équipement contre l'accélération (`endurance_g`). Le calcul des voyages est dans C-T14. Mis à jour le 24/12 à 23 h 40.
- **But :** des propulsions aux principes variés, de la voile solaire à des moteurs théoriques proches de la vitesse de la lumière, sans la dépasser ; ce que chacune permet ; et l'équipement qui aide à supporter l'accélération. Décisions C-D68 et C-D69.
- **Branche :** `claude/project-thread-7vmpdq`.
- **Fichiers réservés :** `objets/`, `technologies/donnees/02_propulsion.txt`.
- **Dépend de :** rien.

## C-T16 · Personnes, soins et objets à bord
- **État :** commence, sur le fil du vaisseau graphique. Mis à jour le 24/12 à 23 h 45.
- **But :** chacun se déplace avec son propre dessin ; les soins dépendent des lits réellement libres et, au-delà, se font ailleurs, moins bien ; les objets occupent une place, pèsent, brûlent, servent et s'usent. Décisions C-D70 à C-D72.
- **Branche :** `claude/project-thread-h44rwo`, à confirmer.
- **Fichiers réservés :** nouveau `chantier/objets_bord.py` ; soins dans `chantier/quarts.py` et `repos` dans `chantier/personnel.py` ; `vaisseau/`.
- **Ce qui change pour les autres :** toute modification de l'infirmerie passe par ce travail.
- **Dépend de :** C-T17 pour les propriétés des objets. Doit respecter X-T2 : un lit intact mais sans air ne permet plus de soigner (`test_infirmerie_depressurisee_ferme_les_soins_et_la_cuisine`).

## C-T17 · Propriétés des objets
- **État :** attribué au fil des technologies. Mis à jour le 24/12 à 23 h 45.
- **But :** donner à chaque objet son volume, son poids, son inflammabilité, son usage et sa durée de vie. Décision C-D72.
- **Branche :** `claude/project-thread-7vmpdq`, à confirmer.
- **Fichiers réservés :** `objets/`.
- **Dépend de :** rien.

## Libre

Brancher les armes politiques (`societe/arsenal.py`) sur les achats et les missions du joueur : personne ne l'a pris.

X-T2, l'apesanteur à bord de *La Parole*, est terminé du côté de Codex : [PR 17](https://github.com/ThomasValbret/Le-vaisseau/pull/17), après les PR 16, 14 et 15. Codex garde `chantier/gravite.py` ; `chantier/vie.py` est de nouveau libre, sauf `couverture()` (C-T12).

Rien n'est en cours ici sur le reste de `technologies/` et de `chantier/`. Annoncez-vous avant d'y toucher : d'autres parties du jeu en dépendent.
