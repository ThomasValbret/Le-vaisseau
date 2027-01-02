# S6 · Livraison cumulative du Playtest C

Session `LV-S6-20261231-83b925a1` · 2 janvier 2027 · branche de preuves `codex/s6-passation-c-83b925a1`. [Demande S0](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8294421986) · [gel](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8294437716) · [têtes livrées](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8294518854) · [premier cumul S0](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8294618198).

**Les trois apports de jeu figurent déjà dans C1. Ne pas les appliquer une deuxième fois.** Le témoin [C1](https://github.com/ThomasValbret/Le-vaisseau/commit/c3806e0376a123a651b69544d36039a2707bf7e9) `c3806e0376a123a651b69544d36039a2707bf7e9`, arbre `2825c911a643b8aecd92ad5a169b4fa401bdab73`, a pour parent le main après #146 `ea6dc4a4a49e75b8357d43fd9e38322aa3c9d956`, arbre `5fe980874b7e64a40960436bcace5146d50cd968`. Son statut reste celui d’un diagnostic. S0 porte la composition et la distribution, S1 le verdict indépendant.

## Ce que S0 peut reprendre si la composition repart de main

Base des trois deltas nets, main après #141 `a2a7e6b7686266998d1793ff0201e56b7ea9cca1`, arbre `f909d12f4965d06d0c4548316b6a6b1eca972948`. Aucun des 40 chemins concernés ne change entre cette base, #145 et #146. Les trois lots s’appliquent séparément depuis cette base. Sur le contrôle #146 `015f72fb814fed1867b99f2968a3cc135b06617f`, arbre identique au main publié, leur projection brute donne `3cbd3e24ec3646cc36496be31fc80947f5659386`, +1 857 et −105, SHA-256 du diff binaire `4d1dd4689dcab9d2a5710c06f75bccffa9214264013f35c8007eb41e7deb28e5`.

| Ordre et branche | Tête et arbre | Périmètre et précaution |
|---|---|---|
| 1 · [codex/s6-rendements-83b925a1](https://github.com/ThomasValbret/Le-vaisseau/commit/610b03c7378d7bd3931d68b5914669ffff547cce) | `610b03c7378d7bd3931d68b5914669ffff547cce` / `7856307d250b3fb44d1d807311fe447ce91448e2` | 20 chemins +902 −97. Inclut le brouillon #140. Si `592901e6` est déjà repris, garder uniquement le dernier commit, huit chemins +305 −108. |
| 2 · [codex/s6-reemploi-83b925a1](https://github.com/ThomasValbret/Le-vaisseau/commit/1c3b05de453bdac354b5aa8f142314a78eeb584d) | `1c3b05de453bdac354b5aa8f142314a78eeb584d` / `da87667a3778767bf767ef77bb0a5e562a1a5251` | 16 chemins +851 −7. M1 et H2. Si M1 est déjà reprise, conserver le diff `5e54f663..1c3b05de`, quatre chemins +129. Le registre régénéré de M1 est nécessaire. |
| 3 · [codex/s6-aviso-83b925a1](https://github.com/ThomasValbret/Le-vaisseau/commit/f177d6c0a00634317253ec55ac963ffd6689c01d) | `f177d6c0a00634317253ec55ac963ffd6689c01d` / `af22b39fc8d49294fc53cd5fc9b3beede959db64` | 4 chemins +104 −1. Montages et dimensionnement des avisos neufs. Garder les montages réels des sauvegardes. |
| Déjà incluse · [#140](https://github.com/ThomasValbret/Le-vaisseau/pull/140) `codex/s6-ow010-proprietes-83b925a1` | `592901e65f673ad8f89bd9fcc25c76536e205766` / `5ce609bec5a550400f99f6224939f4cc96d30c7f` | 19 chemins +687 −79. Son intégrale historique précède la correction des rendements. |
| Déjà incluse · [M1](https://github.com/ThomasValbret/Le-vaisseau/commit/5e54f663ba749ba77d9d1f98c51ebb5d937f7f5a) `codex/s6-industrie-83b925a1` | `5e54f663ba749ba77d9d1f98c51ebb5d937f7f5a` / `ab45d000cf1cade64a8645a9f2c6b7a02c14d615` | 14 chemins +722 −7. Trois équipements, deux techniques, inventaire et effectifs régénérés. |

[Les 40 chemins à reprendre](a-reprendre.tsv) donnent chaque blob avant, après, sur le témoin élargi et sur C1, ainsi que l’empreinte de son fichier dans le ZIP. [Les 49 comparaisons par étape](deltas.tsv) séparent les deux étages de #140, M1, H2 et l’aviso. Ne pas additionner les chemins partagés.

### Raccords contrôlés sur C1

37 blobs correspondent directement aux trois têtes S6. Les trois autres ont été rapprochés avec les contributions des propriétaires.

- `chantier/carriere.py` conserve le chargement du savoir puis `AME.reprendre(p)`, `SO.brancher`, la reprise des identités et `PAS.preparer`. H1 appartient à S7, tête `604210f9e6cfc7d3b883737cdc888145318eeddd` / `39fa3484525b38da699bc420fa6d2b439a1f2b1f` issue de #141. Garder son correctif de génération et éviter la première version `630aa142`. Aucune reprise de #132, #133 ou #135 par S6.
- `vaisseau/campagne.py` garde la normalisation des plans v1 dans `_plan_sans_id` avec le pli de S7. Le blob C1 est identique à la projection élargie avec S7. L’essai du pli reste signalé ci-dessous.
- `vaisseau/jeu.py` conserve les appels à `Plan.fabriquer`. [Raccord S5](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8294583972) dans `_amenagements` après M1/H2. Garder `AME.valeurs(c.vaisseau, k, connues)` dans la ligne `dire` de S6 et le bloc complet `def fiche(k)` de S5. Le prix et le refus restent ceux du chantier. La génération du devis n’écrit pas de nouveaux effets sur un objet déjà installé. Le changement de contexte de la ligne `dire` conserve le patch-id sans contexte de `869b9892`, `f3840db58e403d3454be37c6794db167954be257`. Entre notre témoin `6b3f6dfb` et C1, le seul écart de ce fichier est le nom de la version affichée.

## Ce que le joueur peut exercer

- À quai, dans **Port → Aménagements → Installer → Fiche technique**, consulter une offre connue. Avec les deux procédés, l’atelier disponible et le prix demandé, utiliser `amenager presse_reprise`, sauvegarder et reprendre puis `debarrasser presse_reprise`. La fiche installée suit l’exemplaire. Les anciennes sauvegardes sans fiche reprennent ce qui est déductible à la date du dernier enregistrement.
- À l’atelier des drones, fabriquer une pièce compatible, faire progresser les connaissances, comparer l’exemplaire au nouveau dessin puis recharger. Les nouveaux procédés s’appliquent lors de la fabrication. L’ancienne limite de cinq ne sert qu’à reconstituer le format v1. Le correctif remplace l’assertion historique du doublement maximal par un contrôle au-delà du double avec une borne propre à la défense. Les apports de puissance, de matière, de portée, de thermique et de montage restent distincts.
- L’aviso neuf travaille en vol libre avec huit réacteurs et deux recycleurs sur le banc. Les 66 montages sanglés, le moteur et le réservoir supplémentaires entrent dans le bilan. Les plans déjà réalisés gardent leurs attaches. Revente à arbitrer par S0 avec S7, longs trajets et thermique avec S2.
- À la fabrique de quartier, le tour et la presse de quartier proposent respectivement 16 et 18 composants de 2 kg par charge de 40 kg. La presse de bord donne un devis de 17 composants et 6 kg de chutes pour 4 h et 12 kWh. L’état, le support, le savoir, le droit, le temps, l’énergie, les matières et les deux places se vérifient séparément. 51 L au sec et 6 L au bac autorisent un lot à bord. 50 et 7, ou 51 et 5, en autorisent zéro. La fiche de la machine décrit 24 heures de construction. Les 4 heures concernent un cycle de travail.
- Le calcul ne réserve rien. Le détenteur, l’occurrence et le débit effectif attendent S7, les transferts et les bilans attendent S2, les usages sanitaires restent chez S4. Ne déduire aucun stock d’une réserve régionale. Le conditionnement de 1 L par kg de chutes, les barèmes de rendement et les effets encore logarithmiques attendent les responsables avec Catalogue. Une nouvelle découverte ne procure ni le matériel ni un droit d’usage. Aucun verrou d’horloge, aucune fin de mission ni activité automatique ajoutée.

### Inventaire complet et historique

[Références observées](references.tsv) avant publication de la note, 13 branches distantes S6 et 21 copies locales dans les deux dépôts de travail. Aucun changement de fichier non commité, aucun stash sur ces copies. Cette branche de preuves, créée séparément sur #145 `a3cfdc9cd472c6d36001fe1b3d4f3ab8241e5352` / `67bfa43bd3cea754b808c3efbbd35207f039569f`, conserve le commit local `2dbf4ce711e647445b5e982c811407843c2657dc` comme second parent. [Le relevé des restrictions](../../s6-restrictions-historiques-2026-12-31.md) décrit sa base de décembre. Ses effectifs et plafonds sont historiques. [L’archéologie](https://github.com/ThomasValbret/Le-vaisseau/blob/7298b655dfa5d569bc7aaa8822f26e9e1cab8386/docs/echange/codex/s6-archeologie-2026-12-31.md) reste sur sa branche. Aucune de ces notes ne nécessite de code supplémentaire dans C.

- #125 intégrée à `9edb7fc6`. Les variantes après #124, #121 et sur `39713589`, y compris la locale `3a766332`, aboutissent au même blob de provenance `2f7e1dadd5f7be54a61c4d4cd69a1ac3584369d4`. Conserver les 26 écarts attribués à l’amont.
- #130 intégrée à `393aa9ca`. Les variantes après #123 et #126 et la source `ff7da1bf` ont le même blob de guide `39c60dad8cee5bc6810186963df9f04b11a212be`. Le guide a ensuite évolué avec #136, intégrée à `0f7c9cdd`, qui supprime le quota des génériques. Aucune restauration du guide précédent.
- [Comparaison des catalogues](https://github.com/ThomasValbret/Le-vaisseau/tree/5e54f663ba749ba77d9d1f98c51ebb5d937f7f5a/docs/echange/codex/sessions/LV-S6-20270101-inventaire) sur la branche de M1, 827 objets, 1 674 technologies dont 572 génériques. Sur les 224 ajouts de #100, 164 objets et 55 technologies restent sans homonyme. Quatre objets et un savoir ont le même identifiant avec une définition différente. Préserver les lecteurs actuels de `blindage_ceramique`, `interferometre_optique`, `lidar_multispectral`, `missile_eclair` et `traitement_signal_avance`. Dans C, le gain de connaissance ne crée aucune observation. Pour la suite, proposer la baie de réparation rapide avec diagnostic et pièces, les radiateurs amovibles avec délais et bilan thermique, le scellé d’urgence avec l’autorité du réseau et l’infirmerie de campagne avec S4. Ces portages restent à qualifier, sans importer le solveur historique.

## Preuves et limites des essais

Les essais locaux utilisent CPython 3.12.14, Qt hors écran et PYTHONHASHSEED=42. Chaque sélection ci-dessous a été exécutée séparément sur l’arbre indiqué, sans cumul, sans test ignoré ou annulé. Seule la sélection élargie et sa contre-épreuve du pli ont des échecs. Aucun changement de code d’une autre session, de test existant ou de référence de qualification pour les obtenir.

| Source | Résultat et provenance |
|---|---|
| Rendements `610b03c7` | 89 réussites locales. [Rapide 53221783223](https://github.com/ThomasValbret/Le-vaisseau/actions/runs/53221783223) sur ce SHA, CPython 3.12.16, 221 réussites. |
| #146 + trois têtes S6 + H1 | Arbre local `56194a69efe487cd37ee822a66d55c76ed05732f`. 202 réussites, dont poursuite à 30 000 km et reprises. |
| Témoin élargi avant fiche S5 | Arbre local `73671d4704d72adc24fa831a07bbadd8edf1db23`. Sur 42 méthodes, 41 réussites. Une méthode avec deux sous-cas, un échec et une erreur. |
| Même témoin sans S6 | Arbre local `9b8ee67737887840408a5b15c3598c2981a7b612`. Une méthode rejouée, mêmes traces hors chemin local. |
| Témoin élargi avec fiche S5 | Arbre local `6b3f6dfbc81d543bde16c7f03d03e7bcaf4439f0`. 18 réussites ciblées et pilote atelier réussi. Le pli n’est pas dans cette sélection. |
| C1 `c3806e03` | 43 réussites ciblées sous Python 3.12.14, puis parcours atelier sur le ZIP extrait. Pas de qualification intégrale de C par S6. |

Construction des témoins dans un index temporaire depuis les diff binaires. Le premier ajoute les trois têtes S6 puis H1 au contrôle #146. Le deuxième part du résultat `fd862944c1bababad44b750c31bcd135fd84edb6` de `git merge-tree --write-tree 74bdef6e 8086bde3`, qui inclut la résolution du conflit entre S4 et le mouvement à quai sur `chantier/quarts.py`. Ne pas y réappliquer S4. Les différences `30d86544..1b1f8d7c`, `f8005bfc..1707f6f9`, `f8005bfc..97ebba15` et `a2a7e6b7..604210f9` conduisent à `9b8ee677`. Puis les trois deltas nets S6 conduisent à `73671d47`, enfin la fiche S5 `1c3b05de..869b9892` avec la résolution ci-dessus donne `6b3f6dfb`. Ce sont des arbres locaux de diagnostic, pas des têtes à fusionner.

[Signalement du pli](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8294605847) et [réponse S0](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8294659955). Sans substitution, `connue` passe de 73 à 100 pour le pli d347, assertion ligne 119. Avec substitution, la clé `depeche` est absente ligne 109. S0 a reproduit la diffusion sur C1 et demande à S7 de préserver la progression en route et de qualifier la scène effectivement obtenue. Relecture indépendante chez S1. Aucun gel de l’information. La sélection des 43 tests ne vaut pas résolution de cette anomalie.

### Commandes locales

Travailler depuis la racine de chaque arbre extrait, avec les dépendances du projet. Les commentaires indiquent la référence de chaque sélection.

```sh
export QT_QPA_PLATFORM=offscreen PYTHONHASHSEED=42 PYTHONDONTWRITEBYTECODE=1
# 610b03c7
python -m unittest -v tests.test_proprietes_fabriquees tests.test_objets tests.test_physique
# 56194a69
python -m unittest -v tests.test_proprietes_fabriquees tests.test_industrie tests.test_rangement_reprise tests.test_aviso_montages tests.test_inventaire_carriere tests.test_histoire_locale tests.test_histoires_carriere tests.test_occurrences tests.test_amenagement tests.test_objets tests.test_physique tests.test_technologies tests.test_marche_quai tests.test_stabilisation_quai tests.test_continuations_spatiales.Continuations.test_poursuite_ancree_au_dela_de_30000_km
# 73671d47
python -m unittest -v tests.test_confirmation_s5 tests.test_organisation_bord tests.test_prises_effectives tests.test_reddition_distance tests.test_jeu.Amenager tests.test_proprietes_fabriquees.Reprise tests.test_industrie.Fabrication.test_bord_et_habitat_reels_apres_reprise tests.test_aviso_montages tests.test_reprise_port_s5 tests.test_escale_lunaire
# 9b8ee677
python -m unittest -v tests.test_reddition_distance.Reddition.test_la_lecture_apres_reprise_engage_le_client
# 6b3f6dfb
python -m unittest -v tests.test_fiche_materiel_s5 tests.test_jeu.Amenager tests.test_industrie tests.test_rangement_reprise tests.test_proprietes_fabriquees.Reprise
# C1
python -m unittest -v tests.test_proprietes_fabriquees tests.test_industrie tests.test_rangement_reprise tests.test_fiche_materiel_s5 tests.test_aviso_montages tests.test_jeu.Amenager tests.test_inventaire_carriere tests.test_continuations_spatiales.Continuations.test_poursuite_ancree_au_dela_de_30000_km
```

[CI de #140 avant les rendements](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8293062023) et [recettes par branche](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8293544761). Le succès des 2 720 tests du contrôle de la PR initiale n’est transféré à aucun autre arbre.

### Archive du diagnostic

Reconstruction depuis le dépôt Git avec le script de S0 à la référence C1. SHA-256 `239a40a4e0a605750b63e81931155400bf1ccb8ba8d23713f320f4e01b521c7e`. Les 863 blobs du dépôt correspondent à l’arbre GitHub non tronqué et les 863 empreintes du manifeste ont été revérifiées dans l’archive. Le manifeste est l’unique fichier ajouté. Aucune sauvegarde de joueur. Aucune archive parallèle diffusée.

Copier le [pilote](atelier.py) dans un emplacement séparé et lancer depuis la racine du jeu extrait. Il crée uniquement une partie de laboratoire en dossier temporaire. Les crédits et les savoirs y sont préparés pour atteindre le parcours. Le prix de 1 179 crédits est une observation locale sur `parole`. Le pilote utilise le contrôleur du jeu, sans automatiser le navigateur.

```sh
# Dans le dépôt du témoin C1
python outils/distribution_c.py c3806e0376a123a651b69544d36039a2707bf7e9 ../C1.zip
# Depuis le répertoire de cette note, avant de rejoindre le dossier du jeu extrait
pilote="$PWD/atelier.py"
# À la racine du jeu extrait
PYTHONPATH=. python "$pilote"
```

Dès la publication de C, comparer les blobs du nouveau main à ce relevé, puis contrôler sémantiquement les trois fichiers partagés. Repartir du main publié pour les développements ultérieurs. Garder la date et l’identité des matériels existants, sans dupliquer les entrées, les montages ni les effets des procédés.
