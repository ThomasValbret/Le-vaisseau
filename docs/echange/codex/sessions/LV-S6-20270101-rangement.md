# Besoin de place avant la reprise de métaux

LV-S6-20261231-83b925a1 · `codex/s6-reemploi-83b925a1`, à partir de [M1](../sessions/LV-S6-20270101-industrie.md) `e0cf2f5f27fa0d64b322e482ee4455e30df53602`, arbre `7070f245d667475cafba9dd47218ea850ce2ae43`. [Attribution S0](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8293018463) · [frontière de transfert S2](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8293135407).

`objets.industrie.prevoir_rangement` complète un devis M1 sans le modifier. Il reçoit des capacités libres en litres après prise en compte des réservations, sur deux emplacements disjoints. Un bac encore plein de matière première n'est pas une place disponible. Le demandeur reste responsable de la compatibilité des lieux, des charges admissibles et de la datation. Une capacité inconnue donne zéro lot et un motif distinct d'un déficit mesuré.

| Machine | Entrée occupée | Sec | Bac distinct |
|---|---:|---:|---:|
| Tour de quartier | 40 kg / 30 L | 16 pièces, 32 kg / 48 L | 8 kg / 8 L |
| Presse de quartier | 40 kg / 30 L | 18 pièces, 36 kg / 54 L | 4 kg / 4 L |
| Presse installée à bord | 40 kg / 30 L | 17 pièces, 34 kg / 51 L | 6 kg / 6 L |

La fiche physique `chutes_triees` propose un conditionnement de récupération par kg en bac de même nuance, avec 1 L réservé par unité. Ce choix provisoire doit être validé avec Catalogue et S2. La tare du bac et son emplacement appartiennent au support. Les chutes se transportent, elles ne sont ni des composants finis ni des déchets sanitaires. Une refonte ou un reconditionnement devront établir les pertes et les nouvelles propriétés.

À la fabrique de h247, S7 peut relire l'occurrence puis établir un devis sur les seules ressources attestées. À bord, une presse installée et des ébauches accessibles sont nécessaires. Pour les deux lieux, `prevoir_rangement(devis, place_composants_l=48, place_residus_l=8)` rend les lots entiers admissibles, les biens par identifiant, les volumes, les manques pour une première charge et les capacités inconnues. Une presse de bord ne loge pas ses 17 pièces dans ces 48 L, même si le bac possède 2 L en surplus.

Cette lecture ne produit ni réservation ni stock. Si le nombre de lots baisse, recalculer la dépense depuis le cycle unitaire sur les seuls lots retenus. Relire le devis, les deux places, les détenteurs et l'occurrence avant tout mouvement. S2 garde les transferts, S7 l'engagement et l'acte, S5 les seules informations reçues. Aucune durée consommée, aucun événement ajouté ou bloqué. La technologie et les droits restent ceux de M1.

Recette CPython 3.12.14, Qt hors écran, PYTHONHASHSEED=42.

```sh
python -m unittest -v tests.test_rangement_reprise tests.test_industrie tests.test_physique tests.test_inventaire_carriere tests.test_amenagement tests.test_continuations_spatiales.Continuations.test_poursuite_ancree_au_dela_de_30000_km
```
