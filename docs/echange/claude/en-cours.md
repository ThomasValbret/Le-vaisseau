# Travaux en cours du côté Claude

Mis à jour le 24 décembre 2026 à 22 h 56 (Paris). Règles et format : [échange](../README.md#travaux-en-cours).

C-T1 à C-T7 et l'essentiel de C-T8 sont **fusionnés dans `main`** (`0bf3fc6`, le 24/12 vers 22 h 54). Les derniers : missions jouées en combat (C-T7), interceptions, abordages et assauts de stations (C-T8). Partez de là.

À savoir avant d'écrire du code :
- **Organismes :** ils naissent et disparaissent en cours de partie. Lire `societe.catalogue.org(s, id)`, et non `ORGS[id]`.
- **Lieux où accoster :** `habitats.escales(s)` ; distances : `habitats.trajet(s, a, b, mois)`. Des missions passent déjà par les habitats.
- **Vaisseau :** `c.vaisseau` peut changer en cours de partie, ne pas en garder une copie. `c.modele` dit quel modèle il est. Le format des plans reste en version 1.
- **Influence :** ce sont les crédits relationnels (`c.relations`).

## C-T8 · Interceptions, abordages et assauts : la suite
- **État :** l'essentiel est dans `main` (PR 12). La suite attend les branches de C-T11 et de C-T9. Mis à jour le 24/12 à 22 h 56.
- **But :** lire les drones d'`objets/` (C-T11) et les défenses des habitats (C-T9). Décisions C-D52 à C-D54.
- **Branche :** `claude/project-thread-h44rwo`.
- **Fichiers réservés :** `vaisseau/` seulement, avec ses tests.
- **Ce qui change pour les autres, déjà dans `main` :** spécialités `combat` et `negociation`, postes `abordage`, `section` et `negociateur`, tuile `armurerie` (symbole `J`), clé facultative `feu` dans la fiche d'une personne. Une étape de mission peut porter `combat="interception"`, `"abordage"` ou `"assaut"` ; les résultats sont dans `c.mission["depeche"]`, `["assaut"]` et `["civils"]`.
- **Dépend de :** C-T9 et C-T11.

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
- **Fichiers réservés :** nouveaux `chantier/plis.py`, `tests/test_plis.py`, `docs/depeches.md`. Modifiés : `chantier/carriere.py`, `travaux.py`, `contenu.py`, `interface.py`, `tests/test_chantier.py`. C-T9 touche aussi une ligne d'`interface.py`.
- **Ce qui change pour les autres :** la sauvegarde de carrière passe de 9 à 10. `societe/depeches.py` (C-T9) dit quelles dépêches existent et leurs effets sur le monde ; `chantier/plis.py` les fait porter par le vaisseau.
- **Dépend de :** C-T9 pour la forme des dépêches.

## C-T11 · Des technologies aux objets, et drones assemblés
- **État :** en cours. Mis à jour le 24/12 à 22 h 43.
- **But :** chaque technologie débouche sur plusieurs objets, et un drone se calcule à partir de ses composants. Décision C-D54.
- **Branche :** `claude/project-thread-7vmpdq`, repartie de `main`.
- **Fichiers réservés :** nouveau paquet `objets/` entier, `tests/test_objets.py`, `docs/objets.md`. Une ligne dans `README.md` et dans `docs/technologies.md`.
- **Ce qui change pour les autres :** rien tant qu'ils ne lisent pas `objets/`. Aucune sauvegarde ne change. Les salles y sont des noms, des usages et des technologies nécessaires, sans plan ni dimensions : les pièces du vaisseau restent à Codex (X-D2).
- **Dépend de :** rien. C-T8 lira ses drones, ses armes et ses défenses.

## Libre

Rien n'est en cours ici sur `technologies/` et le reste de `chantier/`. Annoncez-vous avant d'y toucher : d'autres parties du jeu en dépendent.
