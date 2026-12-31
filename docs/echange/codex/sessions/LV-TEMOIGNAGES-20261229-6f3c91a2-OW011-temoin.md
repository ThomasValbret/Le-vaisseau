# S3 · LV-TEMOIGNAGES-20261229-6f3c91a2 · Témoin Chromium OW‑011

Le témoin sépare le refus d'une ancienne réponse quand son occurrence a changé du refus d'accès aux reçus privés après une relève. [Résultat avant raccord](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8246034896) · [Raccord demandé par S5](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8247185455)

## Rejouer

Le script utilise Node.js avec `fetch` et `WebSocket` natifs (version vérifiée 24.22.3), Chromium (156.0.8078.79) et Python (3.12.14). Il lance Chromium en mode headless, le serveur Web du jeu et deux nouveaux processus de reprise. Aucun paquet Node n'est à installer. Les fichiers de sauvegarde temporaires sont supprimés à la fin.

Extraire le [script Chromium](S3-OW011-PRE-RACCORD.mjs) et la [fixture serveur](S3-OW011-PRE-RACCORD-fixture.py) dans le même dossier. Lancer la commande depuis la racine du worktree de l'arbre **à tester**, avec son environnement Python. `PYTHON` et `CHROMIUM` permettent de choisir les exécutables (par défaut `python3` et `chromium`).

```sh
PYTHON=/chemin/vers/python node /chemin/vers/S3-OW011-PRE-RACCORD.mjs
PYTHON=/chemin/vers/python node /chemin/vers/S3-OW011-PRE-RACCORD.mjs --raccord
```

Le premier mode est le témoin négatif sur `5793a7ab6619631cab92b8d6d0563c4c21edd4e0`, arbre `7fbb06a12bac42e07b39133449a08d52bfb183d0`. L'ancienne scène reste ouverte pour le titulaire après disparition et réapparition de `pirates|o51` (mois 141 puis 143) et accepte une réponse supplémentaire. Les contrôles de confidentialité réussissent après relève et après sauvegarde et reprise. Le second mode échoue sur ce même arbre à l'assertion de fermeture de la scène. Sur le futur arbre composé, le mode `--raccord` attend une réponse refusée avant la relève, un échange inchangé et une occurrence de remplacement sans effet ajouté, puis vérifie la confidentialité après relève et reprise.

## Frontière du témoin

La fixture greffe une étape de pourparlers à une offre réelle et injecte le passage de deux mois et la variation d'influence de l'acteur, selon le témoin S0. Les commandes Web prennent le relais pour ouvrir et mener l'échange, consulter les reçus, sauvegarder et faire avancer le temps. La relève est effectuée par `Carriere.succeder`. Le script compare le groupe, la date de réapparition, le titulaire et l'étape. Après publication de S7, le test sur le raccord devra vérifier aussi les deux références stables via son lecteur. Il ne rejoue pas le voyage entier ni une résolution forcée de la mission. La CI d'OW‑011 sera celle de la composition désignée par S0. [Ordre de composition](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8245738564)
