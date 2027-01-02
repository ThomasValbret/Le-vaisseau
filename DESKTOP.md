# Le Vaisseau · Bureau Qt

**Pour la passerelle du Playtest C avec illustrations, musique et quatre vues**, ouvrez le dossier décompressé dans un emplacement où vous pouvez écrire. Python 3.12 est requis.

- Windows · double-cliquez sur **Bureau-Qt.cmd**.
- macOS ou Linux · ouvrez un terminal dans ce dossier et lancez `sh Bureau-Qt.command`.

Si Qt WebEngine est absent, le lanceur propose de le télécharger dans `.venv-qt`. Tapez **o** et validez pour accepter. Comptez environ 260 Mo de téléchargement initial. En cas de refus, vous pouvez toujours utiliser **Lancer**. Sur Linux, la création de l’environnement peut demander le paquet système `python3-venv` correspondant à votre version de Python.

Cette fenêtre Qt intègre le moteur d’affichage de Qt WebEngine. Chrome ou Chromium séparés ne sont pas requis. Le serveur du jeu reste sur cet ordinateur, sur un port libre. Les réglages du profil Qt sont temporaires. La musique peut commencer après le premier geste. **F11** bascule le plein écran.

Choisissez une graine, **Générer un monde**, **Nouvelle partie**, puis **Prendre le commandement**. Pour une partie existante, fermez d’abord l’autre client puis utilisez **Charger** et **Reprendre**. Sauvegardez avant **Accueil → Quitter → Fermer le jeu**. Fermer par la croix demande confirmation et ne sauvegarde pas. [Guide de carrière](PLAYTEST.md)

## Installation manuelle facultative

Avec votre environnement Python activé dans le dossier du jeu, exécutez les deux premières commandes. Pour rouvrir directement une partie existante, utilisez la troisième au lieu de la deuxième.

```sh
python -m pip install -r requirements-qt.txt
python -m vaisseau --client qt
python -m vaisseau --client qt --partie "partie-parole.json"
```

Sous Windows, vous pouvez remplacer `python` par `py -3.12` hors environnement virtuel. Sur Mac et Linux, utilisez `python3.12`. Si Qt WebEngine ne fournit pas de paquet compatible avec votre plateforme, choisissez le lanceur Web. Ne désactivez pas l’isolation de Chromium pour démarrer le jeu.

## Clients historiques Qt 2D et 3D

### Installation et lancement

Python 3.12, sous Windows, Linux ou macOS :

```sh
python -m venv .venv
# Activer l'environnement virtuel selon le système.
python -m pip install -r requirements-desktop.txt
python -m vaisseau.desktop
```

Sous Windows, utiliser éventuellement `py -3` à la place de `python`. Sous Linux, Qt peut demander les bibliothèques système EGL, GL, X11/XCB ou Wayland. Sous Ubuntu/Debian, installer au besoin `sudo apt install libegl1 libgl1 libfontconfig1 libdbus-1-3 libxkbcommon0 libxkbcommon-x11-0 libxcb-cursor0`. Pour ces deux anciens clients, seul PySide6 Essentials est requis : le paquet WebEngine n'est pas installé. Aucun navigateur, WebView, serveur HTTP ou accès réseau n'est utilisé par le client après installation.

`--desktop` ouvre la vue 3D de la même carrière, pas ce client à plat.

Pour ouvrir une sauvegarde : `python -m vaisseau.desktop partie.json`.

## Usage

- Accueil : nouvelle carrière, graine, reprise JSON et les douze scénarios du moteur.
- **Intérieur** (bouton en haut, ou onglet Commandement) : coupe détaillée, sols par compartiment, murs, portes, meubles et machines dessinés, équipage, objets, feux et dégâts. Au-dessus du plan : style tuiles / vue détaillée, couches locaux, équipage, noms, matériel, dégâts ; zoom +/−, Tout voir et Centrer l'équipier. Molette, glisser et clic pour les ordres.
- Commandement, équipage, infirmerie, dossier, travail, cale, port/mission, monde et rapports : panneaux Qt et commandes directes.
- **Carte du système** (bouton en haut, ou onglet Carte) : sept couches Orbites, Noms, Habitats, Ports, Vaisseaux, Trajets et Gisements ; les boutons Notre route, Jusqu'à Mars et Tout le système recadrent. Prévoir : saisir les jours et Appliquer (Maintenant réinitialise). La fiche et la recherche du panneau de droite ne montrent que les contacts connus. Cliquer sur la carte sélectionne un contact ; cliquer dans la liste le centre. La route de notre vaisseau reste visible même quand les trajets des autres sont masqués. Revenir avec Intérieur.
- Atelier : palette de pièces, pose et retrait sur la grille.
- Combat : propositions, pupitres, manœuvre, tir, défense, machines, guerre électronique, négociation et reddition ; scène tactique simplifiée. Abordage et autres scènes : objectifs, groupes, consignes et questions.
- Pause au lancement. Les boutons 1 à 1440 représentent des minutes par pas en navigation, des secondes en combat (plafonnées à 120). Pas +1 avance manuellement. Espace bascule la pause, 1–6 sélectionnent les allures hors saisie. Pause sur événement bloquant, changement de mode, décision ou refus. En scène, pas manuel via les commandes du moteur.
- Sauvegarde : dialogue natif. Format JSON identique au playtest web.

## Limites du portage

Il s'agit d'une première interface Qt fonctionnelle à valider, pas d'une reproduction pixel pour pixel du client web. Le moteur, les scénarios, les sauvegardes et la documentation de couverture originale sont conservés sans prétendre résoudre les éléments non intégrés de Cursor.

Les équipements et les personnages sont dessinés en Qt avec des silhouettes vectorielles, et le plan offre deux styles. La carte reprend les sept couches, les cadrages, les orbites elliptiques, l'échelle et la sélection. Les textures, les portraits pixel art, l'éclairage du décor, l'interpolation animée des déplacements et le lissage des contacts du navigateur ne sont pas encore reproduits. Le plan de scène reste simplifié. Les cartes tactiques ne reproduisent pas tous les effets, incertitudes de contact et indicateurs visuels.

Le dossier ne reprend pas tous les raccourcis de gestion de file et de réordonnancement des tâches. Les salves mixtes et certains réglages avancés du combat demandent encore des widgets dédiés. La fenêtre « Action avancée » accepte un objet JSON de l'API Jeu.agir ; ce n'est pas une console Python. Les commandes texte du jeu restent disponibles en navigation et en scène. Les arbres montrent uniquement les informations publiques déjà produites par le moteur.

Les anciens outils graphiques de chantier, de technologies et les exercices séparés n'ont pas été migrés : ils restent dans leurs interfaces d'origine. Le client natif porte la carrière intégrée, pas tout le dépôt.

## Essais

```sh
python -m unittest
python -m unittest tests.test_desktop
```

Les tests Qt utilisent la plateforme offscreen et sont ignorés si PySide6 est absent. Le parcours humain et les mesures de performance restent à faire sur un bureau réel. Ne pas considérer l'existence des tests comme preuve de leur exécution.

## Chantier expérimental 3D

Dans `python -m vaisseau.desktop`, ouvrir une partie puis cliquer **Atelier 3D** dans la barre supérieure. La fenêtre principale est mise en pause ; l'atelier partage désormais la même carrière et la même simulation physique, via `PartieHybride`. Ce n'est plus une copie indépendante. Le raccord à `Jeu` est désormais présent : rencontres, temps et scènes passent par le contrôleur commun. Cela ne garantit pas la parité de tous les widgets ni la disparition des verrous de scène. Le banc `Partie3D`, ses essais et ses captures historiques restent distincts de cette carrière.
