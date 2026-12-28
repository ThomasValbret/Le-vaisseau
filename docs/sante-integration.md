# Santé intégrée — lot de consolidation

Proposition sur branche, non validée au playtest. Le moteur de Kimi reste l'autorité du corps. Les paramètres biologiques sont des paramètres de jeu, pas des recommandations médicales.

- Aptitudes par tâche : séparer indisponibilité médicale et capacité fonctionnelle. Les compétences, les ordres et les postes demeurent ceux du jeu. L'activité physique ne restaure pas les tissus détruits.
- Nutrition : réserves et carences restent dans repas ; conséquences physiologiques et excès dans le corps. Les suppléments utilisent provisoirement le stock générique de médicaments, à remplacer par des objets dédiés du catalogue existant.
- Conditions de pesanteur issues de la physique existante ; adaptation gravitationnelle, densité osseuse, âge et neurodégénérescence progressive (modèle de jeu). La fréquence et la progression ne sont pas validées scientifiquement.
- Horloge absolue à l'arrivée, corps hors bord suspendus, événement par personne et événement de combat dédupliqué avant contamination.
- Tests ciblés : python -m unittest tests.test_sante_integration tests.test_sante tests.test_infirmerie tests.test_repas tests.test_hybride tests.test_campagne.

## Reste explicitement à faire
Triage, traitements et examens conditionnés par équipements, catalogue médical, permissions et surveillance continue ; réconciliation des infections historiques, blessures spécifiques de chaque accident, horloge unique des escales et du combat, passagers, reprise après changement de capitaine, rééducation complète et poste adapté, exposition cumulative aux radiations, pression et température. Les modèles et tests ajoutés ici ne démontrent pas ces raccords. Ne pas fusionner sans suite complète et playtest.

## Lot 2–3
Correction des deux causes d'échec CI (import pesanteur et horloge des morts). Ajout d'une migration d'infection vers santé, d'accidents typés incendie/climat/accélération, de cinq équipements constructibles selon les fiches historiques, des premiers traitements ciblés, d'une pression absolue reçue du bord, d'un cumul de dose exposé par API, des réserves d'organes et du sommeil individuel. Sommeil : modèle inspiré de Borbély et al. (2016, doi:10.1111/jsr.12371), NASA HHP Sleep Loss risk ; constantes de jeu non cliniquement calibrées. Contamination : dose agrégée par contact et locaux, risque exponentiel et tirage déterministe, lavage et nettoyage ; pas de simulation de bactéries individuelles.

Limites : absence de source de dose radiologique raccordée ; pression de tenue et modèle thermique encore simplifiés ; compensation professionnelle non raccordée aux aptitudes ; neurodégénérescence non diagnostiquée par le catalogue médical ; appareils sans réservation individuelle ni circuit d'alimentation par port ; pas de validation exhaustive des transitions. La migration infection est partielle (fallback ancien hors corps). La qualité de sommeil repose sur les gestes des quarts et la gêne thermique, pas un modèle lumineux ou EEG. Ne pas fusionner sans tests complets et correction des régressions.

## Lot 4
Les symboles des nouvelles tuiles sont uniques pour préserver les plans historiques. Le verdict du lot 3 était 220/221 tests ciblés réussis, avec régression de lecture du symbole L ; corrigée ici, à revalider. Les maladies neurodégénératives sont désormais des épisodes du registre de santé, diagnostiquables comme les autres maladies. La récupération fonctionnelle compense une fraction des pertes restantes sans effacer les lésions ; l'exercice au poste équipé permet une séance. Les appareils médicaux en 3D doivent être effectivement alimentés et dans le même compartiment respirable. Les soins restent approximatifs et les autres limites des lots précédents restent ouvertes.
