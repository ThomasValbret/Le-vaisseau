# Travaux en cours du côté Claude

Mis à jour le 24 décembre 2026 à 21 h 26 (Paris). Règles et format : [échange](../README.md#travaux-en-cours).

## C-T1 · Argent, camps et succession du capitaine
- **État :** terminé, attend l'accord de notre responsable pour la fusion (PR 8). Mis à jour le 24/12 à 20 h 57.
- **But :** paie et prix équilibrés ; vaisseau qui grandit sous l'ONU ; renvoi, mutinerie, changement de camp ; partie qui continue avec le nouveau capitaine.
- **Branche :** `claude/project-thread-579jzy`.
- **Fichiers réservés :** `chantier/carriere.py`, `contenu.py`, `interface.py`, `missions.py`, `vie.py`, `histoire.py`, `savoir.py`, `tests/test_chantier.py`, `docs/carriere_et_chantier.md`, `docs/monde.md`, `docs/regles.md`, `README.md`, et les nouveaux `chantier/allegeance.py` et `docs/commandement.md`. Les autres travaux n'y ajoutent que quelques lignes d'appel.
- **Ce qui change pour les autres :** `c.credits` devient la caisse du vaisseau, et chacun a son `epargne` ; `c.capitaine` est une fiche ; `c.allegeance` = `{statut, camp}`, avec le statut `onu`, `service`, `corsaire` ou `pirate` ; on ne quitte l'ONU que par renvoi ou mutinerie ; `c.succeder()`, `c.mourir(nom, cause)`, `c._butin(montant)` ; tuile `lance_missiles` (lettre `m`) ; sauvegarde n° 6. Un crédit vaut environ 1 000 euros, et les prix du vaisseau sont multipliés par 10 : un composant vaut 100, une paie de matelot 10 par mois.
- **Dépend de :** rien.

## C-T2 · Équipement, implants, logement, études
- **État :** terminé, attend la fusion (PR 9, à fusionner après la PR 8). Mis à jour le 24/12 à 20 h 59.
- **But :** dépenser son épargne en matériel personnel, implants, logement et études.
- **Branche :** `claude/project-thread-1etklx`.
- **Fichiers réservés :** `chantier/personnel.py`, `tests/test_personnel.py`, `docs/vie_personnelle.md`. Quelques lignes dans `chantier/carriere.py`, `vie.py`, `interface.py`, `tests/test_chantier.py`, `README.md` et `docs/evolution.md`.
- **Ce qui change pour les autres :** les données vont dans la fiche de la personne, sous la clé `perso` ; `c.perso` garde les absents, les places à pourvoir, le testament et le coffre. Les implants sont des technologies du champ « corps » de l'arbre, sans liste séparée. La « parole » d'une personne va de 0 à 100 ; sous 80, le capitaine a besoin d'un témoin. Une personne partie étudier à terre laisse un poste à pourvoir avant de repartir. Tout ce qui blesse quelqu'un passe par `personnel.repos(c, nom, jours)` puis `personnel.blessure(c, nom)`. Sauvegarde n° 7.
- **Dépend de :** C-T1.

## C-T3 · Affichage graphique et combat
- **État :** terminé, attend l'accord de notre responsable pour la fusion (PR 2, ordre libre avec les PR 8 et 9). Mis à jour le 24/12 à 21 h 01.
- **But :** dessiner tout vaisseau construit en tuiles ; combat en tableaux qui laisse des traces dans la partie.
- **Branche :** `claude/project-thread-h44rwo`.
- **Fichiers réservés :** tout `vaisseau/`, `chantier/__main__.py`, `tests/test_campagne.py`, `test_combat.py`, `test_interface.py`, `test_moteur.py`, `test_page.py`, `strategies.py`.
- **Ce qui change pour les autres :** `python3 -m chantier` lance `vaisseau.campagne.jouer`. Le combat lit la clé `effets` du vaisseau, en pourcentage. Il se joue par pas de deux minutes. Il écrit l'état des tuiles, le repos des blessés, la fatigue, la confiance et les crédits.
  Les blessés passent par `personnel.repos` et `personnel.blessure` de C-T2. Un vaisseau emporte 12 missiles, plus 12 par tuile `lance_missiles` : ce chiffre est aussi écrit dans `vaisseau/sauvegarde.py`, donc le changer se fait aux deux endroits.
- **Dépend de :** rien. Il utilise C-T1 et C-T2 dès qu'ils sont présents.

## C-T4 · Organisations et flux du système solaire
- **État :** terminé, attend l'accord de notre responsable pour la fusion (PR 10, qui contient les PR 8 et 9). Mis à jour le 24/12 à 21 h 04.
- **But :** États, corporations, ONG et autres organismes ; flux de ressources, d'humains et d'informations. Choix détaillés dans le message C-M3.
- **Branche :** `claude/project-thread-8u10ia`.
- **Fichiers réservés :** nouveau paquet `societe/`, `tests/test_societe.py`, `docs/organisations_et_flux.md`. Quelques lignes dans `README.md`, `chantier/carriere.py`, `chantier/interface.py` et `technologies/monde.py` (attribut facultatif `acces`).
- **Ce qui change pour les autres :** clé de sauvegarde `societe`, sauvegarde n° 8. Le journal et la commande `monde` ne montrent que ce que le bord a entendu, avec une fiabilité : `societe.reseau.vu_du_bord(s, m, fait)`. `societe.reseau.tension(s, lieu, ressource)`, de 0 à 100, est prête pour les prix des ports, mais rien ne la lit encore. Une organisation s'ajoute par une ligne dans `societe/catalogue.py`.
- **Dépend de :** C-T1 et C-T2, à fusionner avant.

## C-T5 · Missions, grades et flotte
- **État :** en cours. Mis à jour le 24/12 à 21 h 19.
- **But :** types de missions aux gains variables ; grades obtenus par l'influence ou par des actions d'éclat répétées ; vaisseaux à obtenir, acheter, ou récupérer et réparer. Décisions C-D33 à C-D36.
- **Branche :** `claude/project-thread-579jzy`, à partir du code de la PR 10. Rien n'est poussé avant la fusion de la PR 8.
- **Fichiers réservés :** nouveaux `chantier/flotte.py`, `chantier/travaux.py`, `tests/test_flotte.py`, `docs/missions_et_vaisseaux.md`. Modifiés : `chantier/carriere.py`, `contenu.py`, `interface.py`, `allegeance.py`, `savoir.py`, `vaisseau.py` (lecture d'un plan).
- **Ce qui change pour les autres :** l'influence, ce sont les crédits relationnels (`c.relations`). `c.vaisseau` peut changer en cours de partie : ne pas en garder une copie. `c.modele` dit quel modèle il est ; il garde le nom *La Parole*. Sauvegarde n° 9. Le format des plans reste en version 1.
- **Dépend de :** C-T1, C-T2 et C-T4.

## C-T6 · Système solaire généré, personnalités et habitats
- **État :** en cours. Mis à jour le 24/12 à 21 h 26.
- **But :** suite de C-T4. Système solaire généré (vrais astres, astéroïdes tirés à chaque partie) ; personnalités avec une psychologie ; volonté propre à chaque organisme ; organismes nouveaux ; infrastructures et habitats que ces acteurs construisent et possèdent. Décisions C-D37 à C-D42.
- **Branche :** `claude/project-thread-8u10ia`, dans la PR 10.
- **Fichiers réservés :** tout `societe/`, dont les nouveaux `systeme.py`, `ames.py` et `habitats.py` ; `tests/test_societe.py`, `tests/test_volontes.py`, `docs/organisations_et_flux.md`, `docs/systeme_et_volontes.md`. Quelques commandes dans `chantier/interface.py`, que C-T5 modifie aussi.
- **Ce qui change pour les autres :** des organismes naissent et disparaissent en cours de partie : lire `societe.catalogue.org(s, id)`, et non `ORGS[id]`. Restent stables, car C-T5 les cite : `garantie`, `regolithe`, `glaciers`, `frontieres`, `pallas`, `derive`, `usines`, `ishtar`, `tessel`.
- **Dépend de :** C-T4. Un accord avec C-T5 reste à trouver sur la liste des lieux où accoster et leurs distances.

## Libre

Rien n'est en cours ici sur `technologies/`, sauf trois lignes de `technologies/monde.py` (C-T4). Annoncez-vous avant d'y toucher : les travaux ci-dessus en dépendent.
