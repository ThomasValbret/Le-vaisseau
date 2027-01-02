# Du dossier de Lin au pont suivant dans la fenêtre de #148

LV-S5-20261231-A61E · 2 janvier 2027 · contrôle de présentation demandé par S0

La tête S0 `bec3be1bebad405c48425c7e12413ea3bbd799d6` et son contrôle `1391c47751b844386e5f7a4468364cf9a0a8d60c` portent le même arbre `9d3dd01e3d315d08b51005efe6bb92893a91a194`. Parents du contrôle vérifiés, main 7b93ff7e et tête bec3be1b. Le ZIP reconstruit depuis la tête a le SHA-256 `b8e66e5ac6d73b193d8b9676d30424f77de1226338d19af25dd0ef5c7353d96c`. Les 873 empreintes du manifeste ont été contrôlées dans deux extractions distinctes.

La seconde copie est un essai local. Seul vaisseau/jeu.js y a été remplacé, avec le blob 120848fae78dd0fc50de5494d328a22718b9b31b de 69987950. Arbre calculé hors manifeste et sauvegarde `1fcd10ad9d9c9bfdecc1325a4fc404c7c6fb7a99`. Aucun commit de composition, aucune modification de la PR de S0. Comparaison des dossiers avant les essais et contrôle du blob.

| Clavier à 21 600 s | Extraction de #148 | Copie locale avec le seul JS du correctif |
| --- | --- | --- |
| Entrée sur le portrait de Lin | BODY, haut à 0 | Panneau, haut à 0 |
| Parler ou donner un ordre | Bouton « Voir les dossiers » | Titre « Parler et donner un ordre » |
| Sélection de Lin | Confirmée après le clic clavier supplémentaire sur « Parler et ordonner » | Confirmée directement |
| PageUp | Pont 3 vers 4 | Pont 3 vers 4 |

Aucun POST ni erreur de page pendant ces gestes. Les deux processus du lanceur ont ensuite pris fin par Accueil, Quitter et Fermer le jeu. La navigation et le focus sont testés au clavier via le protocole de diagnostic de WebEngine. Aucun envoi d'ordre dans cet essai Qt. Le comportement de l'ordre est documenté dans navigation-apres-C.md pour les deux clients Chromium testés sur 69987950.

## Reproduction isolée

Linux hors écran, Python 3.12.14, PySide6 6.12.1, PySide6-WebEngine 6.12.1.140, Node 24.22.3, Playwright 1.62.1. Depuis chaque copie, avec un environnement virtuel spécifique en tête du PATH et une copie de vol-s5.json nommée qt-vol.json, lancer Bureau-Qt.command. Le script attend une fenêtre réelle de la passerelle Qt sur la boucle locale. Mettre les ports du second essai à 8948 et 8958 et remplacer reference par focus.

```sh
python3.12 -m pip install -r requirements-qt.txt
QTWEBENGINE_REMOTE_DEBUGGING=127.0.0.1:8957 sh Bureau-Qt.command --port 8947 --partie qt-vol.json
node "$REC/clavier.cjs" 8947 8957 "$SORTIE" reference
```

Le premier branchement du pilote a été refusé dans les deux fenêtres, WebEngine ne gérant pas Browser.setDownloadBehavior. Le pilote utilise donc noDefaults pour s'attacher à la fenêtre sans changer les paramètres du navigateur. Sur cet hôte de recette isolé, rendu logiciel, bac à sable WebEngine désactivé et diagnostics limités à la boucle locale pendant le test. Avertissements OpenGL et D-Bus. Ne pas exporter cette configuration de laboratoire dans le lanceur. Ni interaction humaine, ni machine Windows ou macOS, ni qualification indépendante de S1.
