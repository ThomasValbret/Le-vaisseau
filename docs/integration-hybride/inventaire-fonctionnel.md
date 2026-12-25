# Inventaire fonctionnel

État de cette branche, pas une déclaration de portage terminé.

| Domaine | Source jouable | État actuel |
|---|---|---|
| Accueil, prologue, carrière | `archive/moteur-2d` + PR 33–36 | Conservé. `--jouer` ouvre la carrière. |
| Monde, missions, doctrines, recherche | PR 33 et 36 | Dans la carrière, sans second monde 3D. |
| Écrans de commandement, recrutement, dossiers | PR 34 | Page historique. |
| Étages, pesanteur, tambours, montages | PR 35 | Conversion 3D du plan de chantier. |
| Vol, air, chaleur, portes | `spatial3d`, `simulation3d` | Branchés par `chantier/bord3d.py`. |
| Faim et rations | `besoins`, `repas`, piles | Un seul compteur. Le moteur 3D ne mange pas à part. |
| Feux | `objets_bord` | Autorité de carrière, reportés sur le volume. |
| Combat, abordage, drones | carrière historique | Jouables sur la page. Le client 3D renvoie vers la carrière. |
| Santé anatomique | `thomas-kimi-santé` | Laissée de côté. Blessures historiques seulement. |
| *La Parole* à trois ponts | banc `Partie3D` | Non retenu : masse et locaux non accordés au catalogue. |
