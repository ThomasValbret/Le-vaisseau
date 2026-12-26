# Commandes vérifiées

Depuis la racine, Python 3.11 ou plus.

```sh
python3 -m unittest
python3 -m unittest tests.test_construction tests.test_extensibilite
python3 -m vaisseau --help
python3 -m vaisseau --jouer
python3 -m chantier --help
python3 -m chantier.plan3d /tmp/plans-3d
QT_QPA_PLATFORM=offscreen python3 -m vaisseau --desktop
QT_QPA_PLATFORM=offscreen python3 -m vaisseau.desktop
```

Qt : `pip install -r requirements-desktop.txt`. Le jeu de carrière n'en a pas besoin.
