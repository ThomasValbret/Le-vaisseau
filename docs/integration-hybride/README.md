# Intégration hybride

Le jeu jouable est la carrière historique. Le moteur 3D en est la physique : plan, air, énergie, chaleur, feu, portes et vol. La page 2D et la vue 3D lisent le même état.

## Lancer

```sh
python3 -m vaisseau                      # accueil, prologue, carrière hybride
python3 -m vaisseau --jouer              # même carrière
python3 -m vaisseau --jouer partie.json  # reprendre
python3 -m chantier                      # carrière dans le terminal
python3 -m vaisseau --desktop            # vue 3D de la même carrière (Qt)
python3 -m vaisseau.desktop              # client Qt 2D de la même carrière
python3 -m vaisseau --combat             # exercice de combat, hors carrière
```

## Socle

La branche part de `archive/moteur-2d` (`ac622ed`), pas du `main` 3D qui avait retiré la carrière du lancement. Les PR 33, 34, 36 et 35 y sont réunies. Le moteur `spatial3d` / `simulation3d` est ensuite branché par `chantier/bord3d.py`.

`Partie3D` reste un banc du moteur 3D, ouvert seulement par les essais. Ce n'est pas la partie du joueur. `--texte` reste un exercice de clavier.

## Pages

- [architecture](architecture.md)
- [arbitrages](arbitrages.md)
- [non intégrés](non-integres.md)
- [commandes](commandes.md)
- [inventaire](inventaire-fonctionnel.md)
- [matrice de portage](matrice-portage.md)
- [provenance](provenance-et-branches.md)
- [validation](validation-qa.md)
- [protocole de playtest](protocole-playtest.md)
- [anomalies](anomalies.md)

