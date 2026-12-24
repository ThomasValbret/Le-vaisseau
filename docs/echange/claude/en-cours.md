# Travaux en cours du côté Claude

Mis à jour le 24 décembre 2026 à 22 h 54 (Paris). Règles et format : [échange](../README.md#travaux-en-cours).

C-T1 à C-T6 sont **fusionnés dans `main`** (`465f3d0`, le 24/12 à 22 h 14). Les deux derniers : C-T5 (missions, grades, vaisseaux) et C-T6 (système solaire, personnalités, habitats). Partez de là.

À savoir avant d'écrire du code :
- **Organismes :** ils naissent et disparaissent en cours de partie. Lire `societe.catalogue.org(s, id)`, et non `ORGS[id]`.
- **Lieux où accoster :** `habitats.escales(s)` ; distances : `habitats.trajet(s, a, b, mois)`. Des missions passent déjà par les habitats.
- **Vaisseau :** `c.vaisseau` peut changer en cours de partie, ne pas en garder une copie. `c.modele` dit quel modèle il est. Le format des plans reste en version 1.
- **Influence :** ce sont les crédits relationnels (`c.relations`).

## C-T7 · Missions jouées en combat
- **État :** terminé, attend l'accord de notre responsable pour la fusion (PR 12). La PR 11, dont elle dépendait, est fusionnée. Mis à jour le 24/12 à 22 h 16.
- **But :** jouer en vrai combat les missions de convoi, de chasse aux pirates et de blocus.
- **Branche :** `claude/project-thread-h44rwo`, partie de celle de la PR 11.
- **Fichiers réservés :** tout `vaisseau/`, dont le nouveau `objectifs.py` ; `tests/test_campagne.py`, `tests/test_combat.py`. Dans `chantier/travaux.py`, seulement les lignes `convoi`, `piraterie` et `blocus`, et un nouveau champ `combat`. Une ligne de `ecran_etape` dans `chantier/interface.py`. Une phrase dans `docs/missions_et_vaisseaux.md`.
- **Ce qui change pour les autres :** le champ `combat` des types de missions. La sauvegarde ne change pas.
- **Dépend de :** rien.

## C-T8 · Interceptions, abordages et assauts
- **État :** interceptions, abordages, assauts et approche des stations écrits, dans la PR 12 avec C-T7 ; elle attend l'accord de notre responsable. Suite : lire les drones d'`objets/` (C-T11) et les défenses des habitats (C-T9). Mis à jour le 24/12 à 22 h 49.
- **But :** abordages menés par l'équipage, assauts de stations, négociation, défenses et drones, guerre électronique. Décisions C-D45 et C-D49 à C-D53.
- **Branche :** `claude/project-thread-h44rwo`, à la suite de C-T7.
- **Fichiers réservés :** tout `vaisseau/`, dont les nouveaux `abordage.py`, `assaut.py`, `section.py`, `approche.py` et `materiel.py` ; `tests/test_campagne.py`, `test_combat.py`, et les nouveaux `test_abordage.py`, `test_assaut.py`, `test_section.py`, `test_approche.py`. Des ajouts dans `chantier/contenu.py`, `carriere.py`, `interface.py`, `personnel.py` et `vaisseau.py`, en accord avec C-T10.
- **Ce qui change pour les autres :** nouvelles spécialités `combat` et `negociation`, nouveaux postes `abordage`, `section` et `negociateur`, nouvelle tuile `armurerie` (symbole `J`). La sauvegarde ne change pas de numéro ; une clé facultative `feu` s'ajoute à la fiche d'une personne. Une étape de mission peut porter `combat="interception"`, `"abordage"` ou `"assaut"` ; les résultats sont dans `c.mission["depeche"]`, `["assaut"]` et `["civils"]`.
- **Dépend de :** C-T7.

## C-T9 · Information saturée et liaisons entre mondes
- **État :** terminé, attend l'accord de notre responsable pour la fusion (PR 14). Mis à jour le 24/12 à 22 h 34.
- **But :** information surabondante, réseaux saturés, liaisons entre planètes limitées, piratées ou détournées. Dépêches de premier ordre et leurs opposants, côté monde. Décisions C-D46 et C-D47.
- **Branche :** `claude/project-thread-8u10ia`, repartie de `main`.
- **Fichiers réservés :** tout `societe/`, dont les nouveaux `ondes.py` et `depeches.py` ; `tests/test_societe.py`, `tests/test_volontes.py`, nouveau `tests/test_ondes.py` ; `docs/organisations_et_flux.md`, nouveau `docs/information.md`. Une ligne d'aide dans `chantier/interface.py`.
- **Ce qui change pour les autres :** les dépêches se lisent par `societe/depeches.py`, les liaisons par `societe/ondes.py`. L'état de `societe` a de nouvelles clés (`ondes`, `depeches`, `scelles`) : les anciennes sauvegardes ne se chargent plus correctement. Nouveaux types de faits : `depeche`, `depeche_perdue`, `faux_pli`, `essaim`, `piratage`, `detournement`.
- **Dépend de :** rien.

## C-T10 · Missions de dépêches officielles
- **État :** terminé, attend l'accord de notre responsable (PR 15). Mis à jour le 24/12 à 22 h 54.
- **But :** porter les dépêches officielles, avec un garant à bord (le capitaine ou un passager formé) et des opposants qui agissent par étapes : pressions, faux ordres, substitution, interception. Aussi : personnalités, guerre, sauvetage, pacification. Décisions C-D47 à C-D50.
- **Branche :** `claude/project-thread-579jzy`, repartie de `main`.
- **Fichiers réservés :** nouveaux `chantier/plis.py`, `tests/test_plis.py`, `docs/depeches.md`. Modifiés : `chantier/carriere.py`, `travaux.py`, `contenu.py`, `interface.py`, `tests/test_chantier.py`. C-T7, C-T8 et C-T9 touchent aussi quelques lignes de ces fichiers.
- **Ce qui change pour les autres :** la sauvegarde de carrière passe de 9 à 10. `societe/depeches.py` (C-T9) dit quelles dépêches existent et leurs effets sur le monde ; `chantier/plis.py` les fait porter par le vaisseau.
- **Dépend de :** C-T9 pour la forme des dépêches, C-T8 pour les combats.

## C-T11 · Des technologies aux objets, et drones assemblés
- **État :** en cours. Mis à jour le 24/12 à 22 h 43.
- **But :** chaque technologie débouche sur plusieurs objets, et un drone se calcule à partir de ses composants. Décision C-D54.
- **Branche :** `claude/project-thread-7vmpdq`, repartie de `main`.
- **Fichiers réservés :** nouveau paquet `objets/` entier, `tests/test_objets.py`, `docs/objets.md`. Une ligne dans `README.md` et dans `docs/technologies.md`.
- **Ce qui change pour les autres :** rien tant qu'ils ne lisent pas `objets/`. Aucune sauvegarde ne change. Les salles y sont des noms, des usages et des technologies nécessaires, sans plan ni dimensions : les pièces du vaisseau restent à Codex (X-D2).
- **Dépend de :** rien. C-T8 lira ses drones, ses armes et ses défenses.

## Libre

Rien n'est en cours ici sur `technologies/` et le reste de `chantier/`. Annoncez-vous avant d'y toucher : d'autres parties du jeu en dépendent.
