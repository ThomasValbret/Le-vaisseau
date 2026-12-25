# Playtest natif — Qt

Branche expérimentale `quentin/playtest-desktop`, dérivée de `cursor/playtest-integre-9758` au commit `c01a4b5e4911941101775594c7cafcf65b435312`. Aucun changement dans les règles ni dans le moteur. L'interface navigateur reste disponible pour comparaison.

## Installation et lancement

Python 3.11 ou plus récent, sous Windows, Linux ou macOS :

```sh
python -m venv .venv
# Activer l'environnement virtuel selon le système.
python -m pip install -r requirements-desktop.txt
python -m vaisseau.desktop
```

Sous Windows, utiliser éventuellement `py -3` à la place de `python`. Sous Linux, Qt peut demander les bibliothèques système EGL, GL, X11/XCB ou Wayland. Sous Ubuntu/Debian, installer au besoin `sudo apt install libegl1 libgl1 libfontconfig1 libdbus-1-3 libxkbcommon0 libxkbcommon-x11-0 libxcb-cursor0`. Seul PySide6 Essentials est requis : le paquet WebEngine n'est pas installé. Aucun navigateur, WebView, serveur HTTP ou accès réseau n'est utilisé par le client après installation.

Point d’entrée équivalent : `python -m vaisseau --desktop`.

Pour ouvrir une sauvegarde : `python -m vaisseau.desktop partie.json`.

## Usage

- Accueil : nouvelle carrière, graine, reprise JSON et les douze scénarios du moteur.
- Plan : coupe en tuiles, équipage, matériel non rangé, feu, état des locaux. Zoom à la molette, déplacement par glisser, clic pour choisir un ordre, sélectionner un dossier ou déplacer une pile.
- Commandement, équipage, infirmerie, dossier, travail, cale, port/mission, monde et rapports : panneaux Qt et commandes directes.
- Carte du système et atelier : onglets natifs, carte des positions et routes connues ; palette de pièces, pose et retrait sur la grille.
- Combat : propositions, pupitres, manœuvre, tir, défense, machines, guerre électronique, négociation et reddition ; scène tactique simplifiée. Abordage et autres scènes : objectifs, groupes, consignes et questions.
- Pause au lancement. Les boutons 1 à 1440 représentent des minutes par pas en navigation, des secondes en combat (plafonnées à 120). Pas +1 avance manuellement. Espace bascule la pause, 1–6 sélectionnent les allures hors saisie. Pause sur événement bloquant, changement de mode, décision ou refus. En scène, pas manuel via les commandes du moteur.
- Sauvegarde : dialogue natif. Format JSON identique au playtest web.

## Limites du portage

Il s'agit d'une première interface Qt fonctionnelle à valider, pas d'une reproduction pixel pour pixel du client web. Le moteur, les scénarios, les sauvegardes et la documentation de couverture originale sont conservés sans prétendre résoudre les éléments non intégrés de Cursor.

Les silhouettes animées, l'interpolation des déplacements, les textures de tuiles et les portraits pixel art JavaScript ne sont pas repris ; les personnages sont figurés par des marqueurs. Le plan de scène est simplifié. La carte ne reproduit pas toutes les couches, orbites, échelles et filtres du navigateur. Les cartes tactiques ne reproduisent pas tous les effets, incertitudes de contact et indicateurs visuels.

Le dossier ne reprend pas tous les raccourcis de gestion de file et de réordonnancement des tâches. Les salves mixtes et certains réglages avancés du combat demandent encore des widgets dédiés. La fenêtre « Action avancée » accepte un objet JSON de l'API Jeu.agir ; ce n'est pas une console Python. Les commandes texte du jeu restent disponibles en navigation et en scène. Les arbres montrent uniquement les informations publiques déjà produites par le moteur.

Les anciens outils graphiques de chantier, de technologies et les exercices séparés n'ont pas été migrés : ils restent dans leurs interfaces d'origine. Le client natif porte la carrière intégrée, pas tout le dépôt.

## Essais

```sh
python -m unittest
python -m unittest tests.test_desktop
```

Les tests Qt utilisent la plateforme offscreen et sont ignorés si PySide6 est absent. Le parcours humain et les mesures de performance restent à faire sur un bureau réel. Ne pas considérer l'existence des tests comme preuve de leur exécution.
