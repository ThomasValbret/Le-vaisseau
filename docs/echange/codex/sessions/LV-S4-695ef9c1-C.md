# Passation S4 pour le Playtest C · LV-S4-695ef9c1-C

Relevé du 2 janvier 2027 pour S0 et S1. **Les ajouts S4 sont dans le premier cumul de diagnostic C1. Ne réappliquer aucun de ces lots sur C1.** S0 garde la composition, le lancement de l'intégrale et la publication. S1 garde l'avis indépendant.

- Base au départ, #145 `a3cfdc9cd472c6d36001fe1b3d4f3ab8241e5352` / `67bfa43bd3cea754b808c3efbbd35207f039569f`.
- Pendant les essais, #146 publiée sur main `ea6dc4a4a49e75b8357d43fd9e38322aa3c9d956` / `5fe980874b7e64a40960436bcace5146d50cd968`, parents #145 et `45d23f4c2e856a59d603ca23bbfc93f60245fb15`. [CI de #146](https://github.com/ThomasValbret/Le-vaisseau/actions/runs/53219874410) réussie. Les 2 719 succès sont rapportés par S0 pour #146 seulement.
- [C1](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8294618198) `codex/s0-playtest-c-raccord1-20270102`, `c3806e0376a123a651b69544d36039a2707bf7e9` / `2825c911a643b8aecd92ad5a169b4fa401bdab73`, parent unique #146. Les raccords dans carriere.py et jeu.js/py conservent aussi les apports S5, S6 et S7.
- [Inventaire Git](LV-S4-695ef9c1-C-inventaire.tsv) avant publication de cette note sur `codex/s4-695ef9c1-playtest-c-preuves` (parent #145). 28 références distantes dont #94, 12 références locales supplémentaires ou décalées, 84 copies initiales et 10 copies de contrôle ou de publication. Les 94 copies sont propres, y compris les fichiers non suivis non ignorés. Aucune réserve Git (stash). La copie de la présente note est exclue. Les états se recouvrent. Les montages locaux servent à isoler les écarts, sans branche produit à reprendre.

## Reconstitution depuis le socle, si nécessaire

Les chemins entre accolades partagent le même préfixe et le même suffixe.

1. **Déjà intégré.** Santé principale #131. #94 ouverte en brouillon, `thomas-codex-sante-integration`, parent `a362f5865ce71b1ad5f5e328bb74fefb9a33d14c` / `e7ac6ab5191e1d7cfa639732585abb4e18793b99`, tête `ebc1ebc6e57def7ffe6e7776da0b4c444a6526ca` / `7e78c02556ab09c41d58aae484f5d3f1bd319fd7`. Les sept fichiers P1 repris par #139 (`6004120f`) sont identiques sur #145. `chantier/{hematologie,immunologie,medecine_bord,pharmacologie,sante}.py`, `docs/echange/codex/sante-controle-2026-12-29.md`, `tests/test_sante_p1.py`. J234, depuis `064042bc1f8351563442fe58009f8cb03ece8259` / `8365db2842aa17d16866585fcc7a67722bfb7580` jusqu'à `0145cd73ec1378e83f536c6da6805407fc975eb6` / `021f06134d738c4b2646edfdf0419df1ae6d0414`. Aptitude par tâche et validation unique, `d69f19c9` et `0145cd73` repris dans #143 (`65d0c66c`, `ae725b5e`), `chantier/quarts.py`, `tests/test_quarts_j234.py`. Ne pas reprendre les anciennes branches de raccord.
2. **Organisation du bord.** `codex/s4-695ef9c1-organisation-bord` depuis #143 `f8005bfc44785e78641d05dc04824491166a3504` / `84841c3b96637d07522b2e58dd1e165f383d25c9`, `8a7e7fc9`, `9a9fa94a`, puis `a1891f68a5a85bc2e6fe1f89fa9598d69f5d827a` / `87f013cc4fd418c993e87adc03c960a6919ba1fe`. Déjà composé par S2 dans `8086bde3` via `aaa91b0c`. Conserver la limite de planning et le crédit de marche intermédiaire dans quarts, le freinage S2 (`6716b13c`), les gyroscopes et l'escale. `chantier/{branle_bas,organisation,quarts}.py`, `vaisseau/{jeu.html,jeu.js,jeu.py,organisation.js,passerelle.js,serveur.py}`, `tests/test_organisation_bord.py`, `docs/echange/codex/sessions/LV-S4-695ef9c1-organisation-bord.md`.

   Commandement séparé des créneaux, affectations répétables, plages en dossier, corvées, sport, formation, examens, mess, postes, Magasin et Passerelle. Vert signifie attribution reçue, jamais présence garantie. Le poste permanent ne vaut pas présence pendant un secours. Décalages individuels et progression des trajets entre deux minutes. Le formulaire de corvées propose aujourd'hui et demain. Dix minutes communes cumulées sont demandées pour l'examen sans communication du diagnostic. Des mouvements peuvent encore paraître groupés en accéléré.
3. **Complément santé, à prendre ensemble avant les parcours familiaux.** [Branche codex/s4-695ef9c1-playtest-c-soins](https://github.com/ThomasValbret/Le-vaisseau/compare/a3cfdc9c...a47237cb) sur #145, `db32eeb3c67d1bb9ecc464933a853ad7fc06d430`, `8e40d0d01c72705a58069e802c1215cba67a6fe3`, `a47237cbb2a5b1b5915b88ce13e2c8c542b8aa22` / `c981d7fbb17319ae53c1f1c6320eba8c315fd05c`. Provenance -x de `2bf6a540`, `bcea672a`, `31111a04`. Même patch-id stable `5b58a8cb1793e19abd19cda215301ff775cbbc0b` que `0fafb9ab..31111a04`. Écarter la reprise brute de p1-qualification qui chevauche medecine_bord et test_sante_p1. Projection avec #146 seule sans conflit, arbre `d61c51be91f50126c38f17be443343efe6bee07b`. 14 blobs distants vérifiés, +345 / −64. `chantier/{carriere,eau,familles,hygiene,intendance,medecine_bord,quarts,repas,sante}.py`, `tests/test_{depart,familles,repas,sante_p1,sommeil_hygiene_regression}.py`.

   Interruption des soins et transfusions, volume administré et stock sans double débit, recommandations selon la disponibilité du matériel. Hygiène, intimité, contraception, alimentation, sommeil et service de minuit suivent les conditions de bord et d'amarrage même sans mission. Les conventions existantes de ravitaillement à quai et de circuit d'eau optionnel subsistent.
4. **Familles.** Après K #144 `ff4d8674`, préserver les identités, témoignages et institutions de S3 et le substrat S7. Depuis `c4ec77f1073dbd01e0f3f16a88b4a9544d674f52` / `74bc1cf64498a297e6b9f94177235c0af3a6563e`, seuls `be6915f9fc5b2320b1fbe5a613a61bd8f1ea162c` puis `856f000b5333d1c6a17f147d797b7c089323c555` / `3125acefe2c7d5d4945e6c00f5ab5c086bfb82d7` sont du code produit sur `codex/s4-695ef9c1-parcours-familiaux`. Les deux commits suivants jusqu'à `a198fbf4` sont documentaires. `chantier/{enfance,familles,parcours_familiaux}.py`, `tests/test_parcours_familiaux.py`. Filiation par identité, relais, épisodes de soins déduits des gestes réels sans transformer un lien nominal ancien en preuve ni donner accès au capitaine.
5. **Passerelle.** Ancien correctif local publié sur `codex/s4-695ef9c1-playtest-c-passerelle` depuis `a1891f68`, `f1feb63d4e71c23f48f6deeca812e4b75aba5d91` / `e63c2e96e8d79e33b8fb715be97d6b16e1817d28`. Une ligne dans `vaisseau/jeu.js`, lieu et pesanteur dans la clé de rafraîchissement. **Déjà dans S5** `1b1f8d7c`, patch-id commun `1400e8c566077baaaf4e6bb3a062776e56f096b6`. Conserver Services S5 et J353 S3. Ne pas appliquer la ligne deux fois.

## Recettes séparées

CPython 3.12.14, Linux, Node 24.22.3, Playwright 1.62.1, Chromium 156.0.8078.79. Lancer à la racine de la copie détachée du jeu, avec les commits de preuve disponibles et Playwright résolu depuis le répertoire des pilotes. Les pilotes sont extraits hors de la copie. Vérifier `git status --porcelain -uall` et `git show -s --format='%H %T %P'` avant et après. Les campagnes se recouvrent.

```bash
export PYTHONPATH=$PWD PYTHONHASHSEED=42 QT_QPA_PLATFORM=offscreen PYTHONDONTWRITEBYTECODE=1
export PYTHON=/workspace/.venv-vaisseau/bin/python CHROMIUM=/usr/bin/chromium
p=docs/echange/codex/sessions
d=$(mktemp -d)
s=LV-S4-695ef9c1
proof=$(git rev-parse origin/codex/s4-695ef9c1-playtest-c-preuves)
for t in gestes.py web.cjs passerelle.cjs; do
  git show "$proof:$p/$s-C-$t" > "$d/$s-C-$t"
done
for t in postes.py web.cjs; do
  git show "e4956b4bd6c7a2be9332a5c0fbf4389d47ac85cb:$p/$s-organisation-integration-$t" > "$d/$t"
done
git show "aec48db48061f2b25b68bef56c9023802fb05242:$p/$s-BIO-reprise.py" > "$d/$s-BIO-reprise.py"
git show "3ab1d34fd472973fb7443329dd5dac837065ebe0:$p/LV-TEMOIGNAGES-20261229-6f3c91a2-BIO-quarts.py" > "$d/s3-quarts.py"
bord="tests.test_interventions_alerte tests.test_organisation_bord"
# C1
"$PYTHON" -m unittest -v tests.test_interventions_alerte tests.test_organisation_bord tests.test_parcours_familiaux tests.test_sante_p1 tests.test_familles tests.test_sommeil_hygiene_regression
"$PYTHON" -u "$d/postes.py"
"$PYTHON" -u "$d/$s-C-gestes.py"
"$PYTHON" -u "$d/$s-BIO-reprise.py"
"$PYTHON" -u "$d/s3-quarts.py"
node "$d/$s-C-web.cjs"
node "$d/$s-C-passerelle.cjs"
"$PYTHON" outils/distribution_c.py c3806e0376a123a651b69544d36039a2707bf7e9 "$d/C1.zip"
sha256sum "$d/C1.zip"
```

- **C1, 81/81** ciblés, 93,924 s. ZIP reconstruit localement, 863 blobs et manifeste, SHA-256 `239a40a4e0a605750b63e81931155400bf1ccb8ba8d23713f320f4e01b521c7e`. Essais sur la copie Git. Aucun ZIP distribué par S4.
- X-D32 en continu et après reprise dans un autre processus, réparation 6 min, incendie 5, secours 5, soin 61, relève 1. Les cinq concordent. Gestes sur contact préparé avec l'horloge réelle, coupures 0/1/30/60 s, deux minutes contiguës du même aidant en un épisode et examen unique à +600 s. Ce montage isole le geste du trajet.
- Confidentialité de Lin, succession et vacance après reprise dans cinq processus réussies sur dossier complet. Confidence de Maud reçue à 195 300 s dans les quatre variantes, pas de 1 et 5, avec et sans reprise à +1 s. Ancien écart de 240 s non reproduit ici.
- Web en deux processus, deux sauvegardes par processus, quarts, activités, mess, dossiers, retrait, Magasin et départ validés. Zéro erreur HTTP ou JavaScript relevée. Passerelle déjà ouverte mise à jour à 21 600 s sur données témoins, aucune commande envoyée.

**Réserve de confidentialité.** Les deux tests suivants échouent sur C1, puis réussissent tous deux sur la projection locale C1 + S3 `5700a52e`, `cca4cdcabbbb40d09ae0ddd3a6d542f619ace5eb` / `7fcf6d19b6f27bcc701860160d8f1204539cc1ba`. Il s'agit de dossiers incomplets simulés. [S1 signale en plus](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8294456646) les traits appris par entretien direct sans aucun des deux champs. [Arbitrage S0](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8294692648) confié à S3/K. Conserver la ligne privée sans accès implicite et maintenir la constitution institutionnelle. Le pli et la relève relèvent de S7. Rejouer après ces corrections sur la référence retenue.

```bash
git show 5700a52ee2140ffde8293348be3df051b4c1172b:tests/test_biographies.py > "$d/partiel.py"
PYTHONPATH="$PWD:$d" "$PYTHON" -m unittest -v partiel.Biographies.test_dossier_sans_libelle_apres_releve partiel.Biographies.test_confidences_non_attribuees_et_dossier_institutionnel
```

### Contrôles de provenance antérieurs à C1

| SHA / arbre | Résultats locaux séparés |
| --- | --- |
| `a47237cb` / `c981d7fb` ci-dessus | 92/92 sur soins en 168,103 s |
| #145 + organisation `eb89e94048d78048da825c6f2dce0734fb67caf1` / `1e88d1e440ceca4a77d3b88e95630793dd6d656e` | 18/18, cinq X-D32 et Web initial réussis |
| S2 `8086bde30b5a95d3dfbb5886ccbd436e5235fcb3` / `761d2802ab52114ed458c45bd32e9607f4ce3ccb` | 22/22, cinq X-D32 et Web initial réussis |
| S2 + gyroscopes, soins, Passerelle, Services et B1 `eb3bc0daaae3923687d2c0e9bfa1436002d0686f` / `70e4a0acab70b9a2a8cdc93081e1ec49928ec5ef` | 76/76, cinq X-D32, gestes, Lin et Maud réussis. Ancien pilote Web en échec sur le bouton Postes de combat déplacé dans Services. Pilote externe adapté au menu sans retirer les assertions. |
| Avec escale, compléments S5, J353 et H1 `2b26a16e2735f3a5eb50a351df6e744052f1ed9b` / `9543712c7bb448576b1ec0df89f4e9b58a753c05` | 30/30, gestes et deux pilotes Web adaptés réussis. Avec et sans planning, arrêt au choix d'escale à 21 720 s, 120 s écoulées sur 180 et 60 restantes. Le témoin sas concorde en continu et après reprise, mais **zéro ouverture effective**. Examiner la joignabilité avec S2 et S7, sans forcer une ouverture. |

```bash
# Chaque ligne de tests depuis l'arbre indiqué, avec l'environnement ci-dessus.
"$PYTHON" -m unittest -v tests.test_sante_p1 tests.test_sante_procedures tests.test_depart.Eau tests.test_depart.Conduites tests.test_familles tests.test_repas tests.test_sommeil_hygiene_regression
"$PYTHON" -m unittest -v $bord
"$PYTHON" -m unittest -v $bord tests.test_freinage_marche tests.test_marche_quai
# Sur les deux témoins avant Services
"$PYTHON" -u "$d/postes.py"
node "$d/web.cjs"
# eb3bc0da
"$PYTHON" -m unittest -v $bord tests.test_freinage_marche tests.test_stabilisation_quai tests.test_parcours_familiaux tests.test_sante_p1 tests.test_quarts_j234 tests.test_pupitre_s5 tests.test_confirmation_s5
# 2b26a16e
"$PYTHON" -m unittest -v tests.test_escale_lunaire tests.test_reprise_port_s5 tests.test_savoir_j353 tests.test_freinage_marche tests.test_stabilisation_quai tests.test_parcours_familiaux
git show "$proof:$p/$s-C-recettes/$s-fin-escale-reprise.py" > "$d/fin.py"
"$PYTHON" "$d/fin.py" "$d/escale.json"
"$PYTHON" "$d/fin.py" "$d/escale.json" 0 180
"$PYTHON" "$d/fin.py" "$d/escale.json" 1 180
git show "$proof:$p/$s-C-recettes/sas.py" > "$d/sas.py"
"$PYTHON" "$d/sas.py"
```

Les autres pilotes [de laboratoire](LV-S4-695ef9c1-C-recettes/) documentent le rendez-vous, l'air, les secours, l'observation, le bloc et la relève. Aucune validation C déduite des essais anciens de froid ou de CO₂. Pour les dépendances historiques, placer les pilotes à côté des exemplaires de S5 obtenus par `for t in issues navigation disponibilite; do git show "175962f087e613167634ad15cb591c724f95695d:$p/LV-S5-20261231-A61E-issues/$t.py" > "$d/$t.py"; done`. Les brouillons créneau-escale et fin-escale sont remplacés par les pilotes de rendez-vous et de reprise. Sauvegardes, captures et archives locales exclues.

Aucune modification de la physique pour réussir les essais, aucun nouvel arrêt mondial imposé par ce raccord. Les alertes et choix existants peuvent interrompre une avance demandée. Ni l'intégrale C, ni un essai humain, ni l'équivalence de toutes les vitesses ne sont attestés ici. Au gel puis à la publication, comparer arbres et blobs avant toute reprise. S0 porte l'intégrale unique. Repartir du main réellement publié pour le développement suivant.
