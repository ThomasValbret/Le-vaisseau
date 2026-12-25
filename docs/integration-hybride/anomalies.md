# Anomalies connues

- L'arrivée de mission suit encore la durée en jours de la carrière. Le vol 3D avance, sans enveloppe 1 km / 2 m/s.
- La poussée 3D de *La Parole* reste un peu sous la poussée historique (tuyères déséquilibrées, débattement borné). L'essai hybride tolère 0,01 g.
- Les quarts bornent le pas par `_pas_possible`, mais le coût reste celui des quarts. Les bottes ne changent pas le trajet. `Simulation3D.chemin` n'est pas le Dijkstra des quarts.
- Le client Qt refuse le chantier, les brèches d'essai et les livraisons d'essai. Le combat de la page reste le combat historique ; `--desktop` peut ouvrir `Combat3D`.
- La page et `--desktop` n'ont pas encore le même tableau de combat. `Combat3D` ne retient pas encore les moteurs à la limite de pesée des essais de carrière.
- Un feu sur une case non praticable est montré sur la case accessible la plus proche.
- `python3 -m vaisseau` sans option ouvre la carrière. `--texte`, `--combat`, `--abordage`, `--assaut` et `--plan` restent des exercices hors carrière.
- Pendant un combat non clos, l'accueil refuse : « Pas maintenant : on se bat. » Il faut d'abord reprendre la route.
- Le scénario d'abordage d'essai peut finir en croisement. L'abordage à bord ne commence que si le corsaire l'emporte.
