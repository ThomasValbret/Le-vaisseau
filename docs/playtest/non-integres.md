# Éléments non intégrés ou partiellement intégrés

Registre lié aux 43 unités de l'inventaire. Chaque unité qui n'est pas INTÉGRÉ y figure.

## CMD-05 — Sanctions, succession, mutinerie

- Domaine : commandement. Source : `docs/commandement.md`, `chantier/allegeance.py`.
- Intégré : le moteur et les décisions de mission. Non intégré : pas de scénario d'accueil ni de panneau dédié.
- Raison : ces cas dépendent de griefs, de paies ou de la mort du capitaine. Les forcer au premier voyage changerait la carrière.
- Conséquence : un testeur ne les rencontre pas au premier trajet.
- Constat : jouer jusqu'aux conditions, ou lire `camp` et les griefs.
- Suite : scénario préparé sur le vrai moteur, après une carrière déjà abîmée.
- Priorité : moyenne.

## CMD-06 — Promotion

- Le bouton Grade affiche les conditions réelles. L'achat n'a pas été mené jusqu'au changement de grade pendant le playtest.
- Raison : au départ, il manque crédits relationnels et missions d'éclat.
- Conséquence : le joueur voit qu'il ne peut pas encore monter.
- Priorité : basse pour le premier voyage.

## VAI-04 — Froid au départ

- Tuiles, refus et conservation existent. La Parole commence sans congélateur.
- Raison : le plan initial n'a pas été redessiné sans décision.
- Conséquence : le premier voyage n'oblige pas le froid. Le scénario Rangement froid en pose un.
- Priorité : moyenne.

## VAI-06 — Chantier complet

- Les aménagements se posent à quai. La construction tuile par tuile reste surtout `python3 -m chantier` ou les commandes `poser`.
- Raison : la page de carrière n'a pas d'éditeur de chantier ; en ajouter un sans reprendre le chantier aurait créé un second outil.
- Priorité : moyenne.

## EQU-05 — Vie personnelle

- Le moteur avance matériel, implants, études et paies. La page n'en fait pas le tour.
- Raison : chaque fiche a son brouillard ; la recopier sans relecture pouvait trop montrer.
- Conséquence : le capitaine passe par les commandes.
- Priorité : moyenne.

## NAV-03 — Pesanteur détaillée

- La phase est visible. Bottes, sangles et chemins restent la commande `gravite`.
- Priorité : moyenne.

## INF-02 — Dépêches

- Les dépêches se lisent depuis Monde connu. Nommer un garant, porter une dépêche et les suites restent des commandes et des missions.
- Raison : le garant engage la parole du bord ; un bouton sans le texte des règles aurait simplifié un acte.
- Priorité : haute.

## CBT-02 — Abordage, sauvetage, assaut

- Les scènes existent. Un scénario prépare un corsaire. Sauvetage et assaut de station n'ont pas de scénario d'accueil.
- Raison : ils dépendent des choix de mission ultérieurs ; aucun faux assaut n'a été ajouté.
- Priorité : moyenne.

## CAR-03 — Allégeance

- Le pavillon se lit. Changer de camp demande `rallier` et les conditions du moteur.
- Priorité : moyenne.

## MON-01 et MON-02 — Monde et économie

- Le monde avance. Les lectures passent par des boutons qui appellent les commandes. Les fiches ne sont pas des pages cliquables.
- Conséquence : le joueur lit un texte, sans navigation interne.
- Priorité : moyenne.

## OBJ-01 — Objets

- 749 fiches se chargent, 432 ont une physique. 326 sont ambiantes, 63 sèches, 19 blindées, 12 vivantes, 10 froides, 2 cryogéniques. 317 n'ont pas de fiche physique.
- Seules les familles raccordées à la cale, aux repas et au froid participent sûrement au voyage.
- Priorité : moyenne.

## TEC-01 — Technologies

- 1 400 fiches se chargent. L'acquisition passe par le port et les commandes.
- Priorité : moyenne.

## SCN-01 — Scénarios manquants

- Présents : commandement, voyage, panne, incendie, vide, médical, repas, froid, combat, abordage, suite, monde.
- Absents comme scénarios d'accueil : sauvetage, assaut de station, équipage nombreux, construction, changement de bâtiment, changement d'allégeance, économie avancée, politique avancée, propulsions avancées.
- Raison : ces états n'ont pas tous un point d'entrée sûr déjà vérifié. Aucun faux système n'a été écrit pour remplir la liste.
- Priorité : moyenne.

## BR-01 — Démo TypeScript

- Branche `claude/gifted-brown-w0lj5n`, commit `6dbda60`, non intégrée.
- Raison : le lien avec `main` n'est pas décidé.
- Priorité : basse pour ce playtest.

## DOC-01 — Début sous-lieutenant

- C-D87 à C-D89. Le code commence Capitaine de liaison, avec des officiers.
- Voir arbitrage A2. C-M43 réserve C-T26.
- Priorité : haute pour la suite.

## DOC-02 — Écrans C-T28

- C-M43 réserve les écrans graphiques au fil de Claude.
- Le playtest expose les lectures par boutons, sans réécrire ces écrans.
- Priorité : moyenne.

## DOC-03 — Nutriments, urgences et carences

- Source : X-D21 sur `origin/thomas-codex` `6fd8b50`, 25 décembre 2026. Le message X-M27 est annoncé dans `en-cours.md` et n'était pas encore en tête de `messages.md`.
- Aucune implémentation trouvée dans `chantier/repas.py` sur `b9a5486` ni sur la branche de playtest.
- Raison : la décision est arrivée pendant la mission ; le moteur publié reste celui de X-D16 et X-D18.
- Conséquence : le capitaine gère la faim et les portions, pas encore les vitamines ni le diagnostic de carence.
- Constat : chercher `vitamine` ou `carence` dans `chantier/repas.py`.
- Suite : attendre le code annoncé, puis le raccorder aux urgences et à l'infirmerie.
- Priorité : haute pour la suite des repas, hors premier voyage actuel.

## Limites d'interface restantes

- Les tableaux de commandes défilent horizontalement dans le panneau.
- Le scénario médical pose trois jours de repos, l'état que l'infirmerie lit déjà. À 06 h 00, Maud est attendue sur le lit ; le pion n'a pas encore marché jusqu'à l'infirmerie.
- Le scénario Combat ouvre la bataille du bord après une minute. Le combat commence en pause. Il n'a pas été joué jusqu'à la fin dans le navigateur.
- Recharger la page ne remet pas l'accueil : le serveur garde la partie. Le bouton Accueil y ramène.
- Le premier voyage canonique ne force pas de combat.
