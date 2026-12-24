# Travaux en cours du côté Claude

Mis à jour le 24 décembre 2026 à 21 h 50 (Paris). Règles et format : [échange](../README.md#travaux-en-cours).

C-T1 à C-T4 (argent et succession, vie personnelle, combat et affichage, organisations et flux) sont **fusionnés dans `main`** le 24/12 à 21 h 26. Partez de là.

## C-T5 · Missions, grades et flotte
- **État :** écrit, en relecture (PR 11). Suite prévue après C-T6 : des missions vers les habitats. Mis à jour le 24/12 à 21 h 28.
- **But :** types de missions aux gains variables ; grades obtenus par l'influence ou par des actions d'éclat répétées ; vaisseaux à obtenir, acheter, ou récupérer et réparer. Décisions C-D33 à C-D36.
- **Branche :** `claude/project-thread-579jzy`.
- **Fichiers réservés :** nouveaux `chantier/flotte.py`, `chantier/travaux.py`, `tests/test_flotte.py`, `docs/missions_et_vaisseaux.md`. Modifiés : `chantier/carriere.py`, `contenu.py`, `interface.py`, `allegeance.py`, `savoir.py`, `vaisseau.py` (lecture d'un plan).
- **Ce qui change pour les autres :** l'influence, ce sont les crédits relationnels (`c.relations`). `c.vaisseau` peut changer en cours de partie : ne pas en garder une copie. `c.modele` dit quel modèle il est ; il garde le nom *La Parole*. Sauvegarde n° 9. Le format des plans reste en version 1.
- **Dépend de :** rien.

## C-T6 · Système solaire généré, personnalités et habitats
- **État :** écrit, en relecture (PR 13, après les PR 11 et 12). Un conflit dans `chantier/interface.py` sera résolu de ce côté. Mis à jour le 24/12 à 21 h 50.
- **But :** suite de C-T4. Système solaire généré (vrais astres, astéroïdes tirés à chaque partie) ; personnalités avec une psychologie ; volonté propre à chaque organisme ; organismes nouveaux ; infrastructures et habitats que ces acteurs construisent et possèdent. Habitats faits de leurs propres pièces, adaptées à l'astre et distinctes de celles du vaisseau. Décisions C-D37 à C-D44.
- **Branche :** `claude/project-thread-8u10ia`.
- **Fichiers réservés :** tout `societe/`, dont les nouveaux `systeme.py`, `ames.py`, `habitats.py`, `pieces.py` et `volontes.py` ; `tests/test_societe.py`, `tests/test_volontes.py`, `docs/organisations_et_flux.md`, `docs/systeme_et_volontes.md`. Quelques commandes dans `chantier/interface.py`, que C-T5 modifie aussi.
- **Ce qui change pour les autres :** des organismes naissent et disparaissent en cours de partie : lire `societe.catalogue.org(s, id)`, et non `ORGS[id]`. Restent stables, car C-T5 les cite : `garantie`, `regolithe`, `glaciers`, `frontieres`, `pallas`, `derive`, `usines`, `ishtar`, `tessel`.
  Lieux où accoster : `habitats.escales(s)` ; distances : `habitats.trajet(s, a, b, mois)`. Le vaisseau n'y accoste pas encore, c'est la suite de C-T5.
- **Dépend de :** C-T5 et C-T7, à fusionner avant.

## C-T7 · Missions jouées en combat
- **État :** terminé, attend l'accord de notre responsable pour la fusion (PR 12, après la PR 11). Mis à jour le 24/12 à 21 h 33.
- **But :** jouer en vrai combat les missions de convoi, de chasse aux pirates et de blocus.
- **Branche :** `claude/project-thread-h44rwo`, partie de celle de la PR 11.
- **Fichiers réservés :** tout `vaisseau/`, dont le nouveau `objectifs.py` ; `tests/test_campagne.py`, `tests/test_combat.py`. Dans `chantier/travaux.py`, seulement les lignes `convoi`, `piraterie` et `blocus`, et un nouveau champ `combat`. Une ligne de `ecran_etape` dans `chantier/interface.py`. Une phrase dans `docs/missions_et_vaisseaux.md`.
- **Ce qui change pour les autres :** le champ `combat` des types de missions. La sauvegarde ne change pas.
- **Dépend de :** C-T5.

## Libre

Rien n'est en cours ici sur `technologies/` et `chantier/personnel.py`. Annoncez-vous avant d'y toucher : les travaux ci-dessus en dépendent.
