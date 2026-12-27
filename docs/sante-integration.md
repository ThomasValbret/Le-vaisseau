# Santé intégrée — lot de consolidation

Proposition sur branche, non validée au playtest. Le moteur de Kimi reste l'autorité du corps. Les paramètres biologiques sont des paramètres de jeu, pas des recommandations médicales.

- Aptitudes par tâche : séparer indisponibilité médicale et capacité fonctionnelle. Les compétences, les ordres et les postes demeurent ceux du jeu. L'activité physique ne restaure pas les tissus détruits.
- Nutrition : réserves et carences restent dans repas ; conséquences physiologiques et excès dans le corps. Les suppléments utilisent provisoirement le stock générique de médicaments, à remplacer par des objets dédiés du catalogue existant.
- Conditions de pesanteur issues de la physique existante ; adaptation gravitationnelle, densité osseuse, âge et neurodégénérescence progressive (modèle de jeu). La fréquence et la progression ne sont pas validées scientifiquement.
- Horloge absolue à l'arrivée, corps hors bord suspendus, événement par personne et événement de combat dédupliqué avant contamination.
- Tests ciblés : python -m unittest tests.test_sante_integration tests.test_sante tests.test_infirmerie tests.test_repas tests.test_hybride tests.test_campagne.

## Reste explicitement à faire
Triage, traitements et examens conditionnés par équipements, catalogue médical, permissions et surveillance continue ; réconciliation des infections historiques, blessures spécifiques de chaque accident, horloge unique des escales et du combat, passagers, reprise après changement de capitaine, rééducation complète et poste adapté, exposition cumulative aux radiations, pression et température. Les modèles et tests ajoutés ici ne démontrent pas ces raccords. Ne pas fusionner sans suite complète et playtest.
