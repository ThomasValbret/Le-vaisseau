# Matrice de portage

| Fonction | Archive 2D | Main 3D dépouillé | Cette branche |
|---|---|---|---|
| Lancement carrière | oui | non, banc 3D | oui, `--jouer` |
| Monde autonome | oui | non | oui |
| Commandement et dossiers | oui | non | oui |
| Plan à étages | PR 35 | aplati ou absent du lancement | converti sans aplatir |
| Physique 3D du même bord | non | banc séparé | oui, liée à `Carriere` |
| Arrivée physique 1 km / 2 m/s | non | navigation du banc | non, trajet encore en jours |
| Marche décidée par le chemin 3D | non | banc | `_pas_possible` si le volume est ouvert ; coût encore celui des quarts ; bottes pas encore |
| Combat sur l'état 3D | non | banc partiel | `Combat3D` dans `--desktop`, soute et pesée de la carrière ; la page garde le combat historique |
| Vue 3D de la carrière | non | banc | oui, `--desktop` |
| Client Qt 2D de la carrière | playtest-desktop | lancement détourné vers le banc | oui, `python3 -m vaisseau.desktop` |
