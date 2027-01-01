# Passerelle commune Web et bureau

Session `LV-S5-20261231-A61E`, branche `codex/s5-interface-commune-a61e`. La base de travail est la composition locale `e1fec58352f310281f93b9ace6391932772c0cc4` (arbre `a98a6cc6110af40211ab202697080f1f3d04a59f`), issue du candidat visuel `5612695` et du lot de convergence `fa3efd9`. L'intégration à `main` reste coordonnée par S0. [Coordination](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8272739617)

## Lancement

- `python3.12 -m vaisseau --client web` ouvre la passerelle dans le navigateur.
- `python3.12 -m vaisseau --client bureau` ouvre cette même page dans une fenêtre Chromium ou Chrome.
- Si le serveur est déjà actif, `python3.12 -m vaisseau --fenetre ADRESSE` ouvre une fenêtre sur la partie en cours. Remplacer `ADRESSE` par l’adresse locale affichée dans le terminal. Cette commande laisse le serveur existant aux commandes.
- Pour Chromium ou Chrome installé hors du PATH, indiquer l’exécutable avec la variable `VAISSEAU_CHROMIUM`. Les clients Qt historiques restent accessibles. La passerelle commune utilise Python et le navigateur, sans dépendance Qt.

La distribution fournit `JOUER.py`, qui transmet ces options. Les sauvegardes relatives sont dans `parties/`. Donner un nom de sauvegarde neuf à la création ou à un exercice. Pour un fichier existant, utiliser **Reprendre** ou `--partie fichier.json`.

## Commandes de présentation

Le briefing donne l’objectif de la mission et sa destination. Il reste dans le panneau Commandement quand on passe de l’intérieur 2D et 3D aux cartes tactique et stellaire. En 3D, glisser dans la vue ou utiliser les flèches pour effectuer un tour complet. Avec Maj, une rotation horizontale commande le roulis. La molette règle le zoom et **Recentrer** rétablit le cadrage de départ. **Masquer les parois** découvre les ponts et les appareils à partir du plan connu. La sélection des cases visibles reste disponible.

La caméra, le zoom et le filtre des parois restent dans la fenêtre. La géométrie projetée se place avec `volumes_plan` et les tuiles déjà accessibles au capitaine. Les états des appareils, les personnes et les feux gardent leur visibilité existante. Les deux accès utilisent le même contrôleur de carrière et le temps reste sous l’autorité du serveur local.

## Rejeu

Avec Node 24, Python 3.12 et Chromium disponibles, créer un dossier de captures puis lancer :

```sh
PYTHON=python3.12 node docs/echange/codex/sessions/LV-S5-20261231-A61E-graphique.mjs dossier-de-captures
```

Sous X11, définir `ESSAI_BUREAU=1` avec un écran disponible pour exercer la vraie fenêtre Chromium. Le script compare le rendu avant et après le tour complet, la rotation au pointeur, le roulis, le masquage et le recentrage. Il compare aussi l’export de la même carrière avant et après manipulation, puis vérifie la reprise en main du temps et le refus d’avancer deux fois avec le même ticket.

Le lot protège également le choix **Prendre le commandement** et les exercices d’une reprise implicite sur un nom existant, conformément au [constat S7](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8272745221). Les autres évolutions de l’accueil, du monde et du combat suivent leurs lots dédiés.
