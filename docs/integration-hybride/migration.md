# Migration

Une sauvegarde de carrière de cette branche peut contenir `bord3d`. À l'ouverture, ce bord est repris s'il est lisible ; sinon il est reconstruit depuis le vaisseau et les quarts.

Une sauvegarde du seul banc 3D (`format` 3D ou clé `simulation`) est refusée par la vue carrière. Ouvrir `python3 -m vaisseau --jouer FICHIER` avec une carrière.

Les anciennes sauvegardes sans `bord3d` restent lisibles : le volume est reconstruit.

La version de sauvegarde de carrière reste celle de `Carriere`. Le bord 3D est un champ facultatif.

La migration matérielle (`migration_materielle`, version 2) pèse chaque paroi réelle une fois. Une tuile ne paie que la sorte qu'elle est : un pont ne paie pas une coque. Une paroi partagée garde un seul état.

`vie["reserves"]["ergols"]` dit le reste. Un dictionnaire vide reste vide : la capacité des réservoirs ne revient pas. Une liste `prises` vide reste vide. Une poignée détruite ne revient pas dans la masse. Lire la masse ne écrit pas la carrière. L'ouverture du volume persiste la migration.
