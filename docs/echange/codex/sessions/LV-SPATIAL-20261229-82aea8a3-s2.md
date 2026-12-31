# Reprise S2 — Qualification de la veille et des drones

Session `LV-SPATIAL-20261229-82aea8a3`, reprise S2 du 31 décembre 2026. Lot de qualification de la lignée spatiale. Les changements de connaissance humaine, d’identité générique, de physiologie et de restitution graphique relèvent respectivement de S3, S4 et S5. S0 arbitre les raccords et conduit l’intégration.

## Références observées

| Référence | Tête au relevé initial | Arbre |
| --- | --- | --- |
| `main` | `86d3215aa0fd141939ade4d00ccfdf743d9928d8` | `f39b7f9cafef08ad6cc8e81b815d87cf28a30c5e` |
| #120 `codex/veille-monde-20261230` | `6b5652984e609e97ac05556f1eb6191e26913bd3` | `f647442800fcdfad80b2a6fe4ab1610d4cb2ac36` |
| #121 `codex/drones-monde-20261230` | `8b7440c9b3a329b77c96339e958224c9455d6da6` | `18f6ae84935ade58927349c5ececea6acb0bb3de` |
| Correctif D3.1 dans le worktree S2 | `3377d699ab5548e72fd0001ee6a013b7fda94e4f` | `40acbe30a737b500de4f58839f3ee907b612eb9f` |

Le `main` du dépôt historique est à `d048d8e5d229e76ac377e256bdafef28d8880aca`. Les informations actives de Claude ont été relues à `7d9be1b65e38f49b5620e753ad081f680fd72b44`. C-M55 décrit une étape de passation. Pour le périmètre S2, C-D65 à C-D67 conservent leur pertinence sur les postes, la délégation et les moyens de détection. Les prescriptions plus récentes X-D31 à X-D34 et le mandat du 31 décembre gouvernent le calendrier, le combat émergent et la recette. Le rapport indépendant et le référentiel d’audit du 31 décembre restent à retrouver. Le point AUD-007 est donné explicitement dans le mandat S2.

La relecture des PR #104–106, #109, #110 et #112–119 confirme leur intégration et leur ordre. Elles fournissent déjà les états de vol et les caractéristiques réalisées, le calcul des contre-missiles, la continuation spatiale, les magasins et échéances, les tourelles et tirs directs, les écrans de leurres, les pistes et les politiques de pupitres. La #120 apporte la veille de proximité hors engagement. La #121 reprend sa tête exacte et ajoute la reprise du vol des drones construits après restitution du calcul. Les deux PR sont encore ouvertes en brouillon au relevé.

## Correctif et validation

`chantier/drones_monde.py` garde le rendez-vous vérifiable à la seconde quand le hangar affecté peut récupérer un drone déjà en retour. La réserve nulle interdit la correction de trajectoire et laisse subsister la vitesse acquise. `tests/test_drones_monde.py` reproduit le cas d’un drone qui franchit la limite de récupération sur son élan. Sur l’arbre de départ avec ce seul test ajouté, quatre appels d’une seconde le récupèrent alors qu’un appel de quatre secondes le laisse déployé. Après correction, le même appareil est récupéré dans les deux cas, avec la même fiche et la réserve toujours nulle. L’essai passe par une sauvegarde et deux reprises indépendantes.

- CI rapide #120 `52851462158` et #121 `52853980887` réussies sur les têtes initiales. CI intégrales GitHub Actions #120 `52851474570` et #121 `52853992336` réussies, avec six groupes et l’agrégateur chacun. Les arbres des références de fusion observées `fc3967ab1a1ecdd9854a345ddb0f3263b2d0184f` et `fdeddd4fdbc2954ed0af0c2f91532313f1e0271f` sont identiques aux arbres initiaux respectifs. Ces exécutions ne certifient pas le correctif.
- Sur la tête initiale #121, `python3 -m unittest -v tests.test_veille_monde tests.test_drones_monde` a exécuté 11 tests réussis sous Python 3.12.14. Le nouveau test `tests.test_drones_monde.DronesMonde.test_retour_sans_reserve_independant_du_pas_demande` a reproduit l’écart en échec avant correction.
- Sur le commit de code `3377d699ab5548e72fd0001ee6a013b7fda94e4f`, `QT_QPA_PLATFORM=offscreen python3 -m unittest -v tests.test_drones_monde tests.test_veille_monde` a exécuté 12 tests réussis sous Python 3.12.14, dont le nouveau test. Les deux comptes se recouvrent. Les trois références distantes étaient stables avant et après cet essai. Aucun essai humain revendiqué.

## Raccords pour S0

- #120 et #94 se recouvrent dans `quarts.py`. Préserver l’ordre du calendrier et des conséquences. `quarts.canal` conserve le capitaine comme émetteur par défaut et doit accepter l’émetteur réel lorsque la veille transmet. L’exploitation d’une piste suppose un opérateur présent et capable. Refaire la recette des absences temporaires, du remplacement réel et de l’alerte automatique X-D32 lors de la combinaison.
- #120, #94 et #111 se recouvrent dans `interface.py`. Préserver les commandes, les voies de refus pour absence de liaison et le journal effectivement accessible. S3 reprend identité, provenance et accès via ses contrats communs.
- #121 et #111 se recouvrent dans `flotte.py` et `vaisseau/jeu.py`. #121 et #94 se recouvrent dans `vaisseau/jeu.py` et `vaisseau/partie_hybride.py`. La restitution doit conserver l’identité du drone en vol, sans remplissage du hangar ni recharge. S4 raccorde les capacités et les conséquences humaines aux corps réels. S5 lit les états et les rapports via les projections autorisées.
- L’intégrateur qualifie #120 sur la base qu’il choisit, puis rapproche #121 et relance sa recette sur le résultat. Une CI verte sur une référence empilée antérieure ne dispense pas de vérifier les arbres et les raccords après intégration.

## Écarts encore ouverts

La veille #120 couvre les salves détaillées adverses et les salves de route déjà signalées, avec une mesure de distance réduite. Les transmissions différées, la couverture de tous les acteurs, les alertes et les décisions autonomes entre tiers exigent encore une recette. En #121, le lecteur actif produit toujours une partie du déplacement des drones. Les commandes de mission, la perte de contact, les liaisons, la reconnaissance et l’escorte restent incomplètes. Le retour sans réserve peut maintenir le calcul à la seconde tant que la récupération est possible. Le coût sur de longues périodes reste à mesurer.

AUD-007 concerne le programme des salves, la piste embarquée et les différences de contact entre le solveur historique et le monde. Les stocks et salves restent agrégés par endroits. La fabrication des caractéristiques réalisées, les inventaires individuels, la fragmentation, l’ordre des contacts subsecondes, le bilan électrique et les conséquences humaines exigent chacun un raccord et une recette. La sauvegarde du registre a été exercée ici, la sauvegarde intégrale du calcul actif et les performances globales ne sont pas qualifiées par cet essai.
