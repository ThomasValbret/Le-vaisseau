# S6 · Le travail réellement nécessaire à la reprise des métaux

Session `LV-S6-20261231-83b925a1` du 2 janvier 2027 sur `codex/s6-diagnostic-reprise-83b925a1`.
[Livraison de S0 et ordre de reprise](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8295626772) · [avis de S1](https://github.com/ThomasValbret/Le-vaisseau/pull/147#issuecomment-8294986864).

## Rapprochement de la livraison

Le Playtest C — Monde vivant, branche `Playtest-C`, et `main` à la reprise donnent `7b93ff7e5f9fb0f7c926a9303e9924ccf5ca35bb`, arbre `c8206b2698801cb57aa5f379317b1ff16b79f935`.
Les deux parents de #147 sont `ea6dc4a4a49e75b8357d43fd9e38322aa3c9d956` et `68f178a8ee38fabba3ea7e9d40c0c64d65e3ca2c`. Les 866 chemins, modes et blobs concordent entre Git et GitHub. Même arbre que le contrôle `49c19ecc6288661da3e41222bab817a9b447764b`. Les 2 861 succès de [l'intégrale de #147](https://github.com/ThomasValbret/Le-vaisseau/actions/runs/53225748663) sont rapportés par S0 pour ce contrôle.

Les [49 changements intermédiaires](https://github.com/ThomasValbret/Le-vaisseau/tree/30b4580a17618ba5d4cdbc88367156e736823183/docs/echange/codex/sessions/LV-S6-20270102-C) couvrent 40 chemins nets depuis `a2a7e6b7686266998d1793ff0201e56b7ea9cca1`. Les 40 sont livrés. Pour chacune des trois têtes, le contrôle inverse avec `git diff --binary -U0 a2a7e6b7 <tête> | git apply --unidiff-zero --reverse --check` réussit sans toucher aux fichiers.

| Apport | Tête conservée | Comparaison des blobs finaux |
|---|---|---|
| #140 avec les rendements par propriété | `610b03c7378d7bd3931d68b5914669ffff547cce` | 17 identiques et 3 raccords contrôlés |
| [Machines M1](LV-S6-20270101-industrie.md) et [rangement H2](LV-S6-20270101-rangement.md) | `1c3b05de453bdac354b5aa8f142314a78eeb584d` | 16 identiques |
| [Montages de l'aviso](LV-S6-20270101-aviso.md) | `f177d6c0a00634317253ec55ac963ffd6689c01d` | 4 identiques |

- Dans `chantier/carriere.py`, la reprise des aménagements suit l'import des savoirs du bord et précède le branchement de la société et la reprise des identités.
- Dans `vaisseau/campagne.py`, la comparaison des plans normalise le format v1 par import et export.
- Dans `vaisseau/jeu.py`, la fabrication passe par le plan et respecte le coût avant attribution de l'identité. La fiche S5 est limitée aux modèles accessibles. La ligne d'effet de l'aménagement posé lit les valeurs de l'exemplaire.

Aucun delta à rejouer. #125, #130 et #136 sont dans l'ascendance du socle. Le ZIP reconstruit depuis le commit publié pèse 25 627 395 octets, SHA-256 `8664e42f2104d464b297ccb55c59f2e878d36ab868967995f46eb920d03acf30`, conforme à l'empreinte annoncée. Les 866 fichiers extraits concordent. Sur une extraction neuve, le pilote de la passation simule les savoirs et les crédits. L'offre à 1 179 cr, la pose payée, la sauvegarde disque, la reprise de la fiche et le retrait passent. Le devis donne 17 pièces et 6 kg de chutes avec 51 et 6 L, zéro avec 50 et 7 L ou 51 et 5 L.

## Lot suivant, hors distribution

**Proposition S6.** Une fabrique dispose de trois charges triées et de douze heures de conduite. Son tour à 50 % d'état exige quatre heures et 14 kWh par charge. Le bac n'accepte que 16 kg de chutes. Pour les deux charges qui tiennent, il faut donc 80 kg, huit heures et 28 kWh. Le devis fournit 32 composants et 16 kg de chutes. Aux tarifs d'essai de 5 cr par charge, 0,25 cr par kWh et 3 cr par heure, les coûts directs valent 41 cr.

- `objets.industrie.prevoir_rangement` expose désormais `ferraille_kg`, `heures` et `kwh` après limitation des deux sorties. `cout_variable` détaille les trois postes. Une ligne consommée dont le tarif manque garde le total inconnu. Un tarif explicitement nul est permis. Le calcul exclut investissement, transport, frais fixes, arrondi de paiement et valeur de revente.
- À bord, `chantier.reprise_metaux.diagnostiquer` lit une pile désignée, l'atelier choisi, les savoirs du bord, la présence de la presse et deux rangements disjoints. Les lecteurs de `chantier.objets_bord` donnent le refus éventuel et les unités admissibles en masse et en volume. Les litres de déficit expriment le volume utilisable pour ce produit. Un emplacement inconnu reste distinct d'un emplacement refusé.
- Une pile en soute peut faire l'objet d'une estimation avant transport. Le résultat daté conserve la source, la destination de travail et `a_acheminer_kg`. Les entrants occupent toujours leur place. Un bac qui accepte six kg supplémentaires limite deux charges à une seule, soit 40 kg à apporter, quatre heures et 12 kWh. Réévaluer après tout changement, même à date égale. La presse installée n'a pas encore de position individuelle ni de mesure d'usure propre. L'atelier désigné doit fonctionner.

L'appelant doit attester le tri, la compatibilité de nuance, le droit, l'accès, les réservations, la compétence, l'énergie et la durée disponibles. La date est celle du monde. Cette lecture interne ne crée ni observation, ni ordre, ni débit, ni réparation, ni production, ni arrêt de l'horloge. Aucune commande joueur, entrée de catalogue ou donnée de sauvegarde ne change.

## Raccords restant à instruire

- [S2](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8293135407) et Catalogue gardent le contrôle du conditionnement provisoire à 1 L/kg, de la thermique, des trajets et du transfert effectif. Avec [S7](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8292764792), relire l'occurrence, les détenteurs, les tarifs et les disponibilités avant d'engager les heures et d'imputer les biens une seule fois. Aucun prix universel déduit du banc.
- S3/K et S5 gardent les sources accessibles et leur restitution. Aucune remontée automatique de l'état réel d'un tiers. Les circuits sanitaires de S4 restent séparés. S1 conserve l'avis indépendant et S0 la qualification cumulative.
- [Inventaire de #100](LV-S6-20270101-inventaire/apports-100.tsv), lignes 5 et 205. La `baie_reparation_rapide` propose équipement et redondance, `maintenance_preventive` un savoir fondé sur le diagnostic. Ces identifiants restent absents. Pour porter ces possibilités, il faudra lier le diagnostic à une machine identifiée, à son état, aux matrices et joints ou aux plaquettes disponibles, puis au travail constaté. Aucun des bonus globaux de temps, d'entretien, de sécurité ou de santé n'est appliqué ici.

## Reproduction

CPython 3.12.14 avec Qt hors écran. Dans la copie propre de la livraison, le pilote est le fichier `atelier.py` du dossier de passation lié plus haut, à lancer depuis la racine extraite avec `PYTHONPATH=.`. Les résultats de la distribution et du développement sont distincts.

```sh
export QT_QPA_PLATFORM=offscreen PYTHONHASHSEED=42
python -B outils/distribution_c.py 7b93ff7e5f9fb0f7c926a9303e9924ccf5ca35bb /tmp/Le-Vaisseau-Playtest-C-2027-01-02.zip
python -B -m unittest -v tests.test_proprietes_fabriquees tests.test_industrie tests.test_rangement_reprise tests.test_fiche_materiel_s5 tests.test_aviso_montages tests.test_jeu.Amenager tests.test_inventaire_carriere tests.test_continuations_spatiales.Continuations.test_poursuite_ancree_au_dela_de_30000_km tests.test_parite_carriere.CatalogueAdditif tests.test_amenagement tests.test_sauvegarde_accueil tests.test_objets tests.test_physique tests.test_technologies
```

Sur le commit publié, 186 succès dans 14 modules, aucun échec, erreur, test ignoré ou annulé. Sur la branche de développement, les huit nouveaux essais de `tests/test_diagnostic_reprise.py` couvrent notamment le devis à cadence réduite, le tarif inconnu, la pile choisie, le rangement encore occupé, les avaries, l'absence de savoir et la reprise sans mutation.

```sh
export QT_QPA_PLATFORM=offscreen PYTHONHASHSEED=42
python -B -m unittest -v tests.test_diagnostic_reprise tests.test_proprietes_fabriquees tests.test_industrie tests.test_rangement_reprise tests.test_fiche_materiel_s5 tests.test_amenagement tests.test_objets_bord tests.test_rangements tests.test_rangements_specialises tests.test_physique tests.test_inventaire_carriere
```

Avant ajout de cette seule note, l'arbre `a96e680200fd5272f7b852a182a8c5be148b8340` a donné 94 succès dans 11 modules en 146,366 s, sans échec, erreur, test ignoré ou annulé. La passation sur #7 rattache le rejeu au commit complet. Aucun cumul des deux sélections.
