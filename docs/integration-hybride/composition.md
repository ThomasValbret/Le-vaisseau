# Composition active

Manifeste local, version 1. Le noyau universel n'est pas livré : `noyau_universel: non livre`.

| Fournisseur | Identifiant | Mode au départ | Autorité |
|---|---|---|---|
| Espace | `espace.plan3d` | détaillé | `Plan3D` |
| Matière | `matiere.parois` | détaillé | `parois`, `vie.reserves` |
| Vol | `vol.vol3d` | détaillé | `Vol3D` |
| Bord | `bord.bord3d` | détaillé | carrière + `Simulation3D` |
| Réseaux | `reseaux.locaux` | simple, puis détaillé dès qu'un segment existe | `plan.reseaux` |
| Santé | `sante.chantier` | détaillé | `chantier.sante` |

Horloges : monde en jours, bord en minutes, physique en secondes propres. Le rendu n'a aucune autorité.

Profil : région historique 2 m, placement de construction 0,5 m.

Une lecture de masse ou du manifeste n'écrit pas la carrière. L'ouverture du volume écrit le manifeste et la migration de grille.
