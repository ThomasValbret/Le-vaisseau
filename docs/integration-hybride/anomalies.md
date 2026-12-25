# Anomalies connues

- L'arrivée exige l'enveloppe de 1 km et 2 m/s. Les jours du contrat restent une estimation : le voyage continue tant que le rendez-vous n'est pas tenu.
- En voyage, `Vol3D` et la position solaire décrivent le même mouvement. L'arrivée lit cette position. Sans volume, l'ancien calcul de trajet reste.
- En croisière, la poussée 3D vient des propulseurs placés et de leur fiche. En combat, seuls les moteurs à `poussee` prennent le facteur historique. Un `jet` et un propulseur latéral gardent leur fiche. La consommation et la chaleur suivent la poussée obtenue. Une durée courte borne le fonctionnement. La surchauffe reste une protection. L'attitude de voyage est une rotation à taux borné : les tuyères converties ne tiennent pas le couple.
- Les rétrofusées historiques n'ont pas encore d'éjection ni de carburant sur leur fiche. Dès que ces champs sont écrits, le même lecteur en fait des propulseurs. Les voiles et miroirs sans éjection restent hors du modèle de fusée. Un système qui n'est pas un jet se déclare par un effort, ou par une fiche `effort` ; le moteur l'additionne sans devenir un propulseur.
- Avec le volume ouvert, le trajet des quarts suit le chemin 3D et le coût des prises. Le budget de marche non employé s'accumule. Les poignées se posent et se retirent par la commande `poignee`. Pas de bottes au départ. Sans volume, la grille historique demeure.
- Un feu sur une case non praticable est montré sur la case accessible la plus proche.
- `python3 -m vaisseau` sans option ouvre la carrière hybride. `--combat`, `--abordage`, `--assaut` et `--plan` restent des exercices hors carrière. L'ancienne partie au clavier n'est plus un lancement du jeu.
- La vue 3D de carrière ne dessine une personne que si le capitaine la voit. Hors de vue, la page garde le dernier repos connu, pas l'état actuel. Le banc `Partie3D` montre encore tout l'équipage du volume.
- Pendant un combat non clos, l'accueil refuse : « Pas maintenant : on se bat. » Il faut d'abord reprendre la route.
- Le scénario d'abordage d'essai peut finir en croisement. L'abordage à bord ne commence que si le corsaire l'emporte.
- *La Parole* de départ reste le plan historique à un étage, 860,9 t. Le banc à trois ponts, recalculé au catalogue, pèse 1 237,3 t à sec : il n'est pas adopté.
