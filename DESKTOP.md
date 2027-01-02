# Ouvrir Le Vaisseau sur le bureau ou dans le navigateur

Avec Python 3.12, ouvrez **Le Vaisseau.cmd** sous Windows, ou **Le Vaisseau.command** sous macOS et Linux. Si le gestionnaire de fichiers ouvre un éditeur, exécutez `sh "Le Vaisseau.command"` dans le dossier du jeu. Le choix graphique utilise Tk lorsque Python le fournit. Sur les distributions minimales, un choix au clavier permet d’ouvrir la même application graphique.

Pour ajouter une seule icône **Le Vaisseau** sur votre bureau, placez d’abord le dossier du jeu à son emplacement définitif. Depuis ce dossier, exécutez une fois `py -3.12 -m outils.installer_raccourci` sous Windows ou `python3.12 -m outils.installer_raccourci` sous macOS et Linux. L’outil respecte un raccourci existant. Certains bureaux Linux demandent d’autoriser le lancement du fichier local.

**Jouer dans le navigateur** ouvre la passerelle locale dans le navigateur par défaut. **Jouer sur le bureau · Qt** ouvre une fenêtre Qt avec Qt WebEngine embarqué. Au premier lancement sur le bureau, si nécessaire, le terminal propose d’installer les dépendances dans `.venv-qt` après votre accord. Prévoyez une connexion pour ce téléchargement. Aucun compilateur ni navigateur externe n’est nécessaire pour jouer sur le bureau avec les paquets binaires compatibles.

## Changer d’avis

Cochez **Mémoriser mon choix** pour passer directement au jeu la prochaine fois. Dans **Accueil → Paramètres → Au prochain lancement**, choisissez **Navigateur**, **Bureau Qt** ou **Me demander à chaque ouverture**. Si la fenêtre ne s’ouvre plus, relancez avec `python -m vaisseau --choisir` depuis le dossier du jeu en utilisant Python 3.12. La préférence est propre au compte utilisateur et extérieure aux parties.

**Sauvegarder**, puis **Accueil → Quitter → Fermer le jeu** arrête le contrôleur. Dans le navigateur, fermer uniquement l’onglet laisse le serveur actif. Revenez à son adresse locale affichée dans le terminal pour sauvegarder et quitter. Si vous avez plusieurs onglets ouverts, une commande périmée est refusée. Vérifiez le nouvel état avant de décider à nouveau.

## Diagnostic

- Pour installer les dépendances vous-même dans un environnement Python 3.12, exécutez `python -m pip install -r requirements-qt.txt` puis `python -m vaisseau --client bureau`. Ce mode explicite suppose Qt installé dans le Python appelé.
- La commande `python -m vaisseau --client web` ouvre directement le navigateur. Les deux options explicites conservent la préférence.
- Pour charger un fichier depuis la ligne de commande, ajoutez `--partie partie.json`. Les fichiers restent dans le dossier de travail. Utilisez la même installation pour une même partie.
- Pour les contrôles de développement, voir [le contrat de la passerelle](docs/clients-graphiques.md).
