# Inventaire fonctionnel

État de cette branche, pas une déclaration de portage terminé.

| Domaine | Source jouable | État actuel |
|---|---|---|
| Accueil, prologue, carrière | `archive/moteur-2d` + PR 33–36 | Conservé. `--jouer` ouvre la carrière. |
| Monde, missions, doctrines, recherche | PR 33 et 36 | Dans la carrière, sans second monde 3D. |
| Écrans de commandement, recrutement, dossiers | PR 34 | Page historique. |
| Étages, pesanteur, tambours, montages | PR 35 | Conversion 3D du plan de chantier. |
| Vol, air, chaleur, portes | `spatial3d`, `simulation3d` | Branchés par `chantier/bord3d.py`. Placement de construction 0,5 m ; régions historiques 2 m. |
| Conduites et câbles | `chantier/reseaux.py` | Persistants. Sans segment, le bus simple reste. |
| Faim et rations | `besoins`, `repas`, piles | Un seul compteur. Le moteur 3D ne mange pas à part. |
| Feux | `objets_bord` | Autorité de carrière, reportés sur le volume. Propagation par les ouvertures 3D quand le volume est ouvert. |
| Combat, abordage, drones | carrière historique | Page et `--desktop` : `Combat3D` sur la même carrière, soute et pesée reprises, suites écrites par `campagne.appliquer`. Abordage : passage d'un compartiment à l'autre seulement par le volume converti. |
| Santé anatomique | `thomas-kimi-santé` | En quarts, le corps est l'autorité. Le repos en jours n'est plus qu'une lecture, sauf une sanction ou une carrière encore en jours. |
| *La Parole* à trois ponts | banc `Partie3D` | Non retenu. Recalculé par surface et épaisseur, le banc pèse 1 400,575 t à sec et 1 485,575 t avec 85 t d'ergols. Le bilan des tuiles du départ à un pont reste 860,9 t. La masse à sec de cette carrière est 1 981,525 t ; chargée, 2 041,525 t. Les coques de plancher extérieur sont pesées : un pont historique ne les paie pas. |
