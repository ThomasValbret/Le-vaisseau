# Arbitrages du playtest

Ces choix valent pour le playtest. Ils ne remplacent pas une décision commune des responsables.

## A1 — Intégrer des branches non fusionnées

- Sources Claude : PR 22 `claude/project-thread-h44rwo` `e73b296`, PR 24 `claude/project-thread-579jzy` `2eb5dd5`.
- Sources Codex : `thomas-codex`, `thomas-codex-repas` `b9a5486`, `thomas-codex-froid` `382f60a`.
- Contradiction : `main` `2a096bb` ne contient pas encore ces travaux ; les PR 17, 22 et 24 restaient ouvertes.
- Solution : les fusionner sur la branche de playtest seulement.
- Caractère : provisoire.
- Réversibilité : ne pas fusionner cette branche dans `main` sans revue.

## A2 — Carrière de départ

- Claude : C-D87 à C-D89, début sous-lieutenant, sans officiers. C-M43 réserve C-T26.
- Code actuel : Capitaine de liaison, officiers déjà à bord.
- Solution : garder le code jouable. Réécrire le début aurait bloqué le voyage déjà vérifié.
- Conséquence : le premier voyage n'illustre pas encore le début documenté.
- Caractère : provisoire.

## A3 — Pesanteur et masse du carburant

- Codex : essais et `docs/gravite.md` citaient 0,0102 g et 798,4 t.
- Code actuel : le bilan compte le carburant ; l'accélération du premier jour est d'environ 0,0095 g.
- Solution : garder la physique actuelle, corriger les essais et la note.
- Caractère : alignement sur le moteur, pas une nouvelle règle.

## A4 — Serre et rations

- C-M40 : la serre réduit les rations prises.
- X-D18 et C-M43 : la serre produit des rations vers le stock.
- Solution : suivre l'accord le plus récent, déjà porté par `repas.py`. L'autonomie affichée au départ reste celle du bilan.
- Caractère : provisoire tant que les responsables n'ont pas clos le point dans `main`.

## A5 — Démo TypeScript

- Source : `claude/gifted-brown-w0lj5n` `6dbda60`.
- Solution : ne pas migrer. Le lien avec `main` n'est pas décidé.
- Caractère : provisoire.

## A6 — Longue dérive et recommandation

- Sources : X-D11, X-D19, C-M43, C-D91.
- Comportement retenu : sur La Parole, le pilote propose d'abord la longue dérive. Solène, présente au poste de navigation, recommande un trajet plus court s'il existe. Le capitaine choisit.
- Preuve : au Port, « Le pilote propose : Fusion continue, longue dérive : 4 jours » et « Solène recommande Fusion continue, demi-dérive : 2 jours ».
- Caractère : provisoire pour la mise en œuvre ; le principe X-D19 est déjà accepté des deux côtés.

## A7 — Nutriments X-D21

- Source Codex : X-D21, commit d'échange `6fd8b50`, arrivé pendant la mission.
- Aucun code correspondant n'a été trouvé sur `thomas-codex-repas` `b9a5486`.
- Solution : ne pas inventer le suivi des vitamines. Garder le moteur de faim déjà raccordé.
- Caractère : provisoire, en attendant le code annoncé.

## A8 — Patient du scénario médical

- Le moteur lit une blessure dans `repos` et place le patient par `infirmerie.placer`.
- Solution : le scénario pose trois jours de repos, puis appelle `placer` pour que l'infirmerie montre le patient dès l'ouverture.
- Ce n'est pas une blessure parallèle.
- Caractère : raccord de playtest.
