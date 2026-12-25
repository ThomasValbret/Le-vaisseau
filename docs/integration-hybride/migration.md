# Migration

Une sauvegarde de carrière de cette branche peut contenir `bord3d`. À l'ouverture, ce bord est repris s'il est lisible ; sinon il est reconstruit depuis le vaisseau et les quarts.

Une sauvegarde du seul banc 3D (`format` 3D ou clé `simulation`) est refusée par la vue carrière. Ouvrir `python3 -m vaisseau --jouer FICHIER` avec une carrière.

Les anciennes sauvegardes sans `bord3d` restent lisibles : le volume est reconstruit.

La version de sauvegarde de carrière reste celle de `Carriere`. Le bord 3D est un champ facultatif.
