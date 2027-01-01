> **Référence actuelle : [Clients graphiques de carrière](docs/clients-graphiques.md).** Qt 2D et Qt 3D vivent dans le même dépôt que le navigateur et partagent la carrière ; aucune ancienne branche de portage n'est à récupérer séparément.

> Sur cette branche, `--jouer` ouvre la carrière dans la page, `--desktop` ouvre la vue 3D de la même carrière, et `python3 -m vaisseau.desktop` ouvre le client Qt 2D de cette carrière. Voir [docs/integration-hybride/README.md](docs/integration-hybride/README.md).

# Playtest natif — Qt

Le portage Qt historique a été intégré dans `main`. Les anciennes branches `quentin/playtest-desktop` et `quentin/playtest-3d` ne sont pas les branches à récupérer pour lancer le jeu actuel. L'interface navigateur reste disponible ; les trois points d'entrée ne disposent pas encore de tous les mêmes raccords (voir [la reprise du 28 décembre](docs/echange/codex/reprise-audit-2026-12-28.md)).

## Installation et lancement

La référence du [playtest A](PLAYTEST.md) utilise Python 3.12. Depuis le répertoire extrait de son archive, créer l’environnement virtuel puis l’activer :

```sh
python -m venv .venv
# Activer l'environnement virtuel selon le système.
python -m pip install -r requirements-desktop.txt
python -m vaisseau --client qt2d
```

Sous Windows, créer l’environnement avec `py -3.12 -m venv .venv`. Sous Linux, Qt peut demander les bibliothèques système EGL, GL, X11/XCB ou Wayland. Sous Ubuntu/Debian, installer au besoin `sudo apt install libegl1 libgl1 libfontconfig1 libdbus-1-3 libxkbcommon0 libxkbcommon-x11-0 libxcb-cursor0`. L’exécution native utilise PySide6 Essentials. Après installation, elle fonctionne en local.

Pour ouvrir la vue 3D, utiliser `python -m vaisseau --client qt3d`.

Pour ouvrir une sauvegarde, utiliser `python -m vaisseau --client qt2d --partie partie.json`.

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
