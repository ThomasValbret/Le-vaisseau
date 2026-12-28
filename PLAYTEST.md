# Playtest intégré de Le Vaisseau

**Le jeu à essayer est celui de `main`**, lancé par `python3 -m vaisseau --jouer`. Notez le commit (`git rev-parse --short HEAD`) avec la graine : sans lui, un résultat d'essai ne se compare à rien.

Deux autres versions existent encore dans le dépôt et ne sont **pas** la référence : l'ancienne branche `cursor/playtest-integre-9758`, déjà fusionnée, et la démonstration TypeScript de `claude/gifted-brown-w0lj5n` (dossier `demo/`), jamais intégrée. Une recette ou un reçu écrit pour elles ne dit rien de ce jeu.

## Prérequis

Python 3.11 ou plus récent. Aucune dépendance. Le jeu reste local et hors ligne.

## Lancer

Depuis la racine du dépôt :

```sh
python3 -m vaisseau --jouer
```

La page s'ouvre sur `http://127.0.0.1:<port>/`. Sans navigateur :

```sh
python3 -m vaisseau --jouer --port 8770 --sans-navigateur
```

`--jouer partie.json` reprend ce fichier s'il existe, sinon le crée à la sauvegarde.
`--graine parole` fixe la situation. Sous Windows, `py` remplace `python3`.

Les anciens points d'entrée restent disponibles : `python3 -m vaisseau --plan`, `--combat`, `--abordage`, `--assaut`, et `python3 -m chantier`.

Le serveur écoute seulement `127.0.0.1`.

## Parcours conseillé

1. Lire l'accueil. Choisir la graine, puis **Prendre le commandement**.
2. Lire l'onglet Commandement : grade de carrière, bâtiment, mission, pesanteur, repas.
3. Ouvrir Équipage et un dossier. La répartition du second n'agit qu'après accord.
4. Au Port, lire le plan de vol. Le pilote propose la longue dérive. Solène, chef navigateur, peut recommander un trajet plus court. Le choix reste le vôtre. **Partir**.
5. Laisser le temps avancer. Un voyage calme est une partie valide.
6. À l'arrivée, trancher la décision. Le bilan dit ce que le bord sait. La carrière continue à quai.
7. **Sauvegarder**, puis **Accueil**, puis **Reprendre**.

Espace met en pause. Les touches 1 à 6 règlent l'allure.

## Commandes utiles

Le champ sous le plan accepte les commandes du bord : `etat`, `postes`, `capitaine`, `besoins`, `repas`, `gravite`, `vie`, `journal`, `monde`, `depeches`, `aide`.

Repas : `repas collectif`, `repas personnel`, `repas midi non`, `repas attribuer Nom 1`.

Les boutons de Commandement et de Monde connu appellent ces mêmes commandes et affichent la réponse.

## Scénarios

L'accueil propose douze essais sur le même moteur : prise de commandement, voyage calme, panne, incendie, vide, blessure, repas, froid, combat, abordage, suite après le premier voyage, monde et dépêches. Ils ne remplacent pas la carrière. Le premier voyage canonique ne force ni combat ni catastrophe.

## Sauvegarde

**Sauvegarder** écrit le fichier indiqué, `partie.json` par défaut, dans le dossier d'où le jeu a été lancé. **Reprendre** relit ce fichier. Une sauvegarde absente est refusée sur l'accueil.

## Limites

Le chantier complet, une partie du monde et plusieurs catalogues restent plus riches en commande qu'en panneaux dédiés. Les tableaux de postes défilent dans le panneau. Recharger la page ne quitte pas la partie en cours : le serveur la garde. Le détail est dans `docs/playtest/non-integres.md`.

## Anomalies

Noter la graine, le jour, l'heure de bord, la commande, et le texte affiché. Joindre la sauvegarde si elle existe.

## Client de bureau expérimental

Le client Qt 2D se lance par `python3 -m vaisseau.desktop`. La vue 3D de la même carrière se lance par `python3 -m vaisseau --desktop`. Voir [DESKTOP.md](DESKTOP.md) et [docs/integration-hybride/README.md](docs/integration-hybride/README.md).
