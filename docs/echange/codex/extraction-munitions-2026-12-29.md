# D2a — Réserve de munitions commune, 29 décembre 2026

Session : LV-SPATIAL-20261229-82aea8a3 (signature déclarative, non cryptographique).

Base : main 4966310664405351741d88cfd09e635a319bf114, arbre d339bfae707829e6f5b010d984f06f9b2d3a0116, après #109. Avant fusion main cfd729d et tête #109 e05bb44 relus sans divergence ; CI 52531148491 réussie. La branche K0 et la santé sont hors périmètre.

## Défaut reproduit et choix

Un débit du chemin lointain suivi de Combat3D._stocks_reels() faisait revenir un stock de 23 à 24 (24 initialement). Le même scénario après correction conserve 23. Le magasin existant de la carrière (vie.munitions via chantier/munitions.py) devient l'autorité des débits de missiles, antimissiles et leurres pour le calcul 3D de carrière et les chemins lointains raccordés. Aucun registre concurrent. Les projections du calcul et du volume sont rafraîchies en lecture ; le bilan ne recrédite plus les stocks. La reprise active relit le magasin et réenregistre les modèles assemblés. Les pertes de capacité constatées ne sont pas restituées par une réparation ; l'ancien ordre de réduction par identifiant est conservé comme approximation, pas comme loi physique.

## Tests

Campagne locale : 168 tests réussis, 12 modules (munitions_communes, interceptions_monde, tirs, tirs_recus, missiles, continuations_spatiales, campagne3d, groupes, espace, registre_spatial, impacts_monde, inventaire_carriere). Six tests nouveaux inclus. Puis 10 tests ciblés réussis après modification des tests de catalogue et de suivi (recouvrement, ne pas additionner). Reproduction séparée : 24 au lieu de 23 avant, 23 après. Tests locaux sur l'arbre de jeu e74ddad dont les fichiers métier sont identiques à e05bb44 ; les sept fichiers de coordination et de tests ajoutés au dernier commit ne sont pas dans cette copie. Vérification des SHA des blobs modifiés contre les fichiers locaux. La CI intégrale sur la nouvelle tête reste nécessaire.

## Tests évolutifs

Suppression des attentes de quantité historique de technologies et d'ensemble d'identifiants immuable, au profit de l'absence de collision et de l'ajout indépendant qui n'évince pas une amélioration générique. Le nombre de reprises de #100 et les états des dépendances ne sont plus figés par les tests. On vérifie les comptes dérivés, les cibles adoptées, l'unicité, les statuts documentés, les preuves et les critères. Les autres attentes de conception demeurent à examiner au cas par cas ; aucun catalogue retiré ou ajouté ici. K0 doit pouvoir changer le statut de sa dépendance.

## Limites / coordination

D2 reste partiel. Le magasin est agrégé, pas encore les caisses et trajets matériels. Les lecteurs abstraits historiques gardent leurs réserves locales, ainsi que les bancs autonomes. Les pertes hors engagement doivent encore être consignées au point physique commun dans tous les parcours. Les échéances des tubes et protections, les pistes, drones, stocks tiers et le retour/abordage automatique du pillard ne sont pas extraits par ce lot. Pas de nouveau mode combat, de nouvelle horloge ni de modification santé. Ne pas modifier le registre JSON partagé par K0 dans ce lot ; cette note documente D2a sans déclarer D2 terminé.
