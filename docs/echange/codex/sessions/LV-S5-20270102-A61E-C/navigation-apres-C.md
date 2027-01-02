# Du dossier à un ordre individuel après le Playtest C

LV-S5-20261231-A61E · 2 janvier 2027 · branche `codex/s5-apres-c-passerelle-a61e`

## Reprise proposée à S0

Sur le main publié `7b93ff7e5f9fb0f7c926a9303e9924ccf5ca35bb`, arbre `c8206b2698801cb57aa5f379317b1ff16b79f935`, reprendre une seule fois `69987950d9f5f09a955810605de177414485f87d`, arbre `f3c48d4d0b2308799b86d74a3b0643c12e8c5069`. Le second commit documente la recette. Le premier comprend le correctif de c24902e7 et son témoin focus.cjs. Ne pas réappliquer ce dernier séparément.

Le jeu de #147 à 68f178a8 et le main ont le même arbre. Les 866 fichiers du colis publié reconstruit et du diagnostic 68f178a8 sont identiques octet par octet, seul le manifeste diffère. Sur C, jeu.js porte encore le blob parent du correctif de focus, 41a41f052c81ce66d5d2759d581a62b44972d904. Le blob corrigé est 120848fae78dd0fc50de5494d328a22718b9b31b. Le blob de jeu.py reste ce995f6e22d664507ffeef90d8567b997aaa0b10. Le correctif de consultation a8a08b0c passe git apply --check sur le socle et reste dans la composition des lecteurs chez S0.

## Effet et limites

Le clic sur la fiche de Maud dans le commandement de C transférait le clavier sur « L'y envoyer » par rang de bouton et décalait la fiche de 13 pixels. Un second appui sur Entrée risquait donc de déclencher un ordre. Échec du témoin sur le premier portrait, sans exécuter cet ordre. Sur le lot, l'ouverture d'une autre rubrique depuis le panneau place le focus sur le panneau. Le bouton « Parler ou donner un ordre » rejoint ensuite le titre, sans activer de commande. La personne du dossier reste sélectionnée. Le raccourci vers les offres du port utilise le même mécanisme après rendu.

Le changement de vue ne crée ni horloge ni ordre. Les boutons, droits, missions, archives, règles de pause, objets et technologies restent inchangés. Aucune nouvelle restriction. La restauration du focus pendant un rafraîchissement de la même rubrique reste distincte. Qualification S1 et vérification de l'enveloppe Qt WebEngine à faire sur leurs propres références.

## Preuves locales

CPython 3.12.14, PYTHONHASHSEED=42, PYTHONDONTWRITEBYTECODE=1, QT_QPA_PLATFORM=offscreen, Node 24.22.3, Playwright 1.62.1, Chromium Linux 156.0.8078.79, 1600 × 1000. Tests automatisés sans intervention humaine. Le lanceur Bureau.command a ouvert sa page en mode application. Un adaptateur de laboratoire a ajouté au navigateur un profil éphémère, le mode sans écran et un port de diagnostic dynamique. Le bac à sable Chromium était désactivé dans ce laboratoire isolé. Aucun changement de sécurité dans la distribution. Aucun appel réseau intercepté ou remplacé.

- Archive C reconstruite, SHA-256 `8664e42f2104d464b297ccb55c59f2e878d36ab868967995f46eb920d03acf30`. Régression observée dans l'extraction Web.
- Archive de travail du premier commit, SHA-256 `8aab850f1982c67a2c5210a5e70da5cb2f1652992171c2da370c25f7d8a2c2c6`. 867 empreintes vérifiées dans chacune des trois extractions. Aucun paquet de remplacement publié.
- Web et bureau sur deux copies distinctes de la même sauvegarde de recette. Maud par clic en 2D puis Lin au clavier en 3D. Haut de fiche à 0. Les transitions, y compris Entrée sur les titres, n'émettent aucune requête POST. Même heure, titulaire, mission, organisation, équipage, rapports et journal. À 21 600 s, une action explicite demande le compte rendu des machines à Lin par intercom. Une seule demande et une seule sauvegarde par client. Chacune a été rouverte dans un autre processus Python. Un seul ordre de parole adressé au capitaine, toujours en attente. Aucun compte rendu reçu n'est déduit de la demande.
- Web à quai sur monde neuf, graine parole. Offres ouvertes par clic puis clavier sans ordre ni avance supplémentaire.
- 55 tests unitaires ciblés réussis en 338,693 s sur le colis de travail extrait. Aucun échec, erreur, saut ou abandon. Les essais Chromium sont séparés. Aucune intégrale engagée par S5.

## Reproduire

Extraire chaque ZIP dans un dossier neuf. Garder les pilotes hors du colis. REC pointe vers ce dossier de preuves, PRE vers le même chemin à 7048defc8393039cd4fe9e30791953919ff1c3d8 sur codex/s5-playtest-c-recette-a61e. Les dossiers de sortie existent avant l'essai. Pour obtenir vol-s5.json, exécuter la partie Web de recette.cjs de PRE sur un serveur de test neuf. Ouvrir une copie vol-labo.json par processus. Ne jamais utiliser une partie personnelle.

```sh
python3.12 outils/distribution_c.py 69987950d9f5f09a955810605de177414485f87d pilote.zip
# Depuis chaque racine Le-Vaisseau extraite, avant la copie de travail
tail -n +8 MANIFESTE.txt | sha256sum --quiet -c -
# Web en vol, client puis relecture depuis la racine du colis
sh Lancer.command --port 8942 --sans-navigateur --partie vol-labo.json
node "$REC/focus.cjs" 8942 "$SORTIE"
node "$REC/liaison.cjs" web 8942 "$SORTIE"
PYTHONPATH=. python3.12 "$REC/relecture.py" vol-labo.json
# Bureau sur une autre copie, profil de laboratoire avec DevToolsActivePort
sh Bureau.command --port 8943 --partie vol-labo.json
node "$REC/liaison.cjs" bureau 8943 "$SORTIE" "$PROFIL"
PYTHONPATH=. python3.12 "$REC/relecture.py" vol-labo.json
# Accueil Web neuf
sh Lancer.command --port 8944 --sans-navigateur
node "$REC/liaison.cjs" quai 8944 "$SORTIE"
python3.12 -m unittest -v tests.test_pupitre_s5 tests.test_confirmation_s5 tests.test_refus_decision_s5 tests.test_interface_commandement tests.test_commandement
```
