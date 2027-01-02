# LV-S4-695ef9c1-BIO — Parcours familiaux et sanitaires

## Répartition et provenance

Branche `codex/s4-695ef9c1-parcours-familiaux`. [Déclaration](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8292583354), [accord S3](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8292665193), [contrat S7](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8292764792). S0 compose les seuls deltas après le contrôle. S1 garde l’avis indépendant, S5 les vues. Aucun changement de branche partagée ni de #94.

| Objet | Commit | Arbre |
| --- | --- | --- |
| main après #141 | `a2a7e6b7686266998d1793ff0201e56b7ea9cca1` | `f909d12f4965d06d0c4548316b6a6b1eca972948` |
| #144 de K | `ff4d86745329964912e77bc69005d5565872b224` | `b73d2d6dc35fd8acecc5223de136593ba0b74412` |
| Contrôle commun de ces deux parents | `c4ec77f1073dbd01e0f3f16a88b4a9544d674f52` | `74bc1cf64498a297e6b9f94177235c0af3a6563e` |
| S4 initial | `be6915f9fc5b2320b1fbe5a613a61bd8f1ea162c` | `f430e34ce46c3edccf8c875de33ddf73d87218c7` |
| S4 avec correction pédiatrique et premier script | `a5510adab09baad930b422389a1957922ef5bf00` | `f920c8218a038adbbad129bd382cecd667086eb7` |
| S3 | `4aaf8e0233d4793114dc4bad14e9961864841e1e` | `853bfa79c3749f17b5e0720fa7d972fc317849fa` |
| Projection locale S4 a5510ad + S3, sans conflit | `c5f4ffd5374aaf0a396c3f2d19e5534457daae0a` | `151c9cba114e4d457d73d22d78451087bc390b29` |

La projection est reproductible par `git merge-tree --write-tree a5510ad 4aaf8e02`. Elle reste locale. Le script de portraits a été complété ensuite pour distinguer l’influence initiale des apprentissages S3. Les références finales sont dans la passation sur #7.

## Qui a fait quoi

- `familles.py` conserve les identités des parents au commencement de la gestation, puis la coque de naissance sur la fiche de l’enfant. La filiation subsiste quand un parent part. Le corps et l’identité restent les mêmes à l’engagement. Les adresses anciennes continuent à servir aux soins des anciennes sauvegardes, sans déduire d’identité parentale rétroactive.
- `enfance.py` distingue le trajet, le contact, l’étude avec un enfant conscient et l’examen achevé. Le dernier aidant peut retrouver l’enfant parmi les volontaires encore aptes, sans requérir sa présence pour que le monde avance. Le temps d’examen suit le soignant identifié. Sur le premier lot, neuf minutes pouvaient passer à un homonyme après reprise. Le test ajouté reproduit cet échec, puis vérifie que le soignant initial peut terminer sa visite sous une autre adresse. Les anciens compteurs nominatifs restent dans la sauvegarde, sans attribution de minutes ambiguës.
- `parcours_familiaux.parcours(c, personne_id)` relit l’état civil et l’historique familial. Les séquences d’aide contiguës sont regroupées. Aucun plafond de parcours ni copie de personnalité. Les observations privées passent par `temoignages.observer`. Le geste de proximité porte `geste_familial`, l’identité de l’adulte et celle de l’enfant, la date et la référence de l’acte. Le diagnostic reste hors de cet échange. La parenté ne suffit pas à acquérir une observation.
- S3 recoupe la pièce et inscrit le vécu sur la fiche déjà existante. Les témoignages, transmissions différées et droits du successeur restent chez S3. Aucune nouvelle mission, pause, vue, technologie, condition de fin ou obligation faite au joueur.

## Recette reproductible

CPython 3.12.14 depuis chaque racine propre. Les campagnes se recouvrent.

```sh
export PYTHONPATH=$PWD PYTHONHASHSEED=42 QT_QPA_PLATFORM=offscreen PYTHONDONTWRITEBYTECODE=1
python=/workspace/.venv-vaisseau/bin/python
s4="tests.test_parcours_familiaux tests.test_familles tests.test_enfance tests.test_horloge_familles tests.test_genetique_reproduction tests.test_sante_reconciliation_s3 tests.test_personnalites tests.test_temoignages_biographies_identites tests.test_temoignages_connaissances tests.test_temoignages_medical tests.test_temoignages_mensonges"
controle="tests.test_histoires_carriere tests.test_passes tests.test_voix"
"$python" -m unittest -v $controle
"$python" -m unittest -v $s4
"$python" -m unittest -v $s4 tests.test_biographies $controle
```

- Contrôle intact, première commande de tests. 34 réussites sur 37. Échecs de migration de confidence, de plaidoirie en mission ordinaire et de désaccord attendu sur le journal effacé. S3 porte ces raccords. Aucun test historique modifié par S4.
- S4, deuxième commande. 61 réussites sur 61 au premier lot et 62 sur 62 avec la correction, dont les dix cas de `tests/test_parcours_familiaux.py`. Le [push du premier lot](https://github.com/ThomasValbret/Le-vaisseau/actions/runs/53211069234) est une CI rapide.
- Projection S4 et S3, troisième commande. 110 réussites sur 110 en 188,044 s, dont les trois cas précédents. S3 a modifié la vérification de migration sur sa branche. Les trois campagnes ci-dessus n’ont ni erreur, ni omission, ni annulation. Aucune intégrale lancée par S4.
- Avec le lecteur S7 `be5d54f3e57e40675af7ab554591108b01768f68` / `fdb7bafbbd78ca7ec4596c581d05b673aecd22c4`, le second rapprochement local est `3a3fdfe7aca9965209ce1aa08690dbf0c9cb6dd1` / `1586df52d86bad77377dd58c23858652a3c75866`.

Ce contrôle a donné 27 réussites sur 27, aucune erreur, omission ou annulation, avec `"$python" -m unittest -v tests.test_parcours_familiaux tests.test_biographies tests.test_histoires_carriere tests.test_passes.Plaider.test_une_mission_ordinaire_s_y_prete_aussi tests.test_voix.Voix.test_chaque_scene_peut_diviser_le_bord`.

## Exemples et contre-épreuves

Les scripts sont destinés à la recette hors du jeu. Depuis la racine de la composition, pointer `preuves` vers la copie des scripts S4. Ne pas lancer avec les assertions désactivées.

```sh
preuves=docs/echange/codex/sessions/LV-S4-695ef9c1-BIO
"$python" "$preuves-portraits.py" --exiger-evolution
"$python" "$preuves-courrier.py"
```

[Portraits](LV-S4-695ef9c1-BIO-portraits.py). Sans S3, omettre l’option. Avec S3, elle vérifie le changement de conviction après la première aide d’un adulte à cet enfant, sa source exacte, la reprise et la non-répétition. La date de terme et les positions sont préparées. Ce témoin ne mesure pas un trajet ni une gestation complète. Le premier diagnostic de recette comparait à tort un profil neuf au profil déjà formé. La contre-épreuve corrigée vérifie la partie initiale des influences, puis isole le fait 67 sur copie sans toucher au monde.

- Graine `famille-test`. Quatre profils autour de l’exode Lune–Mars de décembre 2152. Les réactions calculées divergent. Seul Tomas livre une confidence sur sa sœur à l’entretien. L’origine ne prouve aucun contact avec les réfugiés.
- Même carrière avec S7. À Partance, deux personnes signent l’accord `monde:84`. La remise en état des établis `monde:87` a sa propre occurrence. Rien n’attribue les travaux aux signataires. Les pièces et les fiches survivent à la reprise JSON.
- Graine `10` avec S3. Deux interprétations de la pénurie de Vénus `monde:3` étudiée à Cérès. Aucune remise au commandement. Les références du monde sont locales à la carrière.

[Courrier](LV-S4-695ef9c1-BIO-courrier.py). Sur la projection avec S3 `4aaf8e02`, la contre-épreuve B1 échoue pour les deux situations construites à Terre. Sans preuve de présence ou de remise, le seul drapeau de mission change le récit de la naissance à terre, la confiance et l’équilibre. Dans les deux cas, la solidarité monte de quatre points et le commandement apprend la nouvelle. Ne pas déduire de cet essai un trajet atteignable en campagne. [Signalement et dépendances](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8292930491).

La signature sur la fiche des personnes de société est évincée après six autres événements, même quand le fait du monde demeure. La conservation relève de S7 et S3. Aucune duplication dans le dossier familial. Les nouvelles de proches, les migrations et les événements de société sans preuve individuelle restent à recouper auprès des fournisseurs concernés. L’intégration et la qualification générale restent à S0 et S1.
