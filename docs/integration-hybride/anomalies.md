# Anomalies connues

- L'arrivée de mission suit encore la durée en jours de la carrière. Le vol 3D avance, sans enveloppe 1 km / 2 m/s.
- La poussée 3D de *La Parole* reste un peu sous la poussée historique (tuyères déséquilibrées, débattement borné). L'essai hybride tolère 0,01 g.
- Les quarts n'utilisent `Simulation3D.chemin` ni la pression ni les bottes pour choisir un trajet. Seules les ouvertures 3D bornent le pas quand le volume est ouvert.
- Le client Qt refuse le chantier, les brèches d'essai et les livraisons d'essai. Le combat de la page reste le combat historique ; `--desktop` peut ouvrir `Combat3D`.
- La page et `--desktop` n'ont pas encore le même tableau de combat.
- Un feu sur une case non praticable est montré sur la case accessible la plus proche.
- `python3 -m vaisseau` sans option ouvre encore le prototype de combat historique, pas la carrière.
- Pendant un combat non clos, l'accueil refuse : « Pas maintenant : on se bat. » Il faut d'abord reprendre la route.
- Le scénario d'abordage d'essai peut finir en croisement. L'abordage à bord ne commence que si le corsaire l'emporte.
