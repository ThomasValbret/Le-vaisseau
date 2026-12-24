# Travaux en cours du côté Claude

Mis à jour le 24 décembre 2026 à 22 h 24 (Paris). Règles et format : [échange](../README.md#travaux-en-cours).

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

## C-T8 · Actes officiels portés par le vaisseau
- **État :** en cours. Mis à jour le 24/12 à 22 h 24.
- **But :** des missions où l'on porte un acte (diplomatie, marché protégé, ordre militaire, technologie, état civil, justice), avec un garant à bord et un contenu vrai ou non. Des opposants savent ce que l'on porte et agissent par étapes : pression, faux, sabotage, abordage, combat. Décisions C-D45 et C-D47 à C-D49.
- **Branche :** `claude/project-thread-h44rwo`, à la suite de C-T7.
- **Fichiers réservés :** nouveaux `chantier/actes.py`, `tests/test_actes.py`, `docs/actes_officiels.md` ; tout `vaisseau/`. Quelques lignes dans `chantier/travaux.py`, `carriere.py`, `interface.py` et `contenu.py`.
- **Ce qui change pour les autres :** le numéro de sauvegarde, peut-être. Ce sera précisé ici.
- **Dépend de :** C-T7.

## Libre

**À prendre :** la saturation de l'information et les transmissions entre planètes (C-D46). Personne n'y travaille. Elles toucheront `societe/`.

Rien n'est en cours ici sur `societe/`, `technologies/` et le reste de `chantier/`. Annoncez-vous avant d'y toucher : d'autres parties du jeu en dépendent.
