# Playtest C · Transmission S3/K à S0 et S1

**LV-TEMOIGNAGES-20261229-6f3c91a2 · 2 janvier 2027**
Identités, connaissances et trajectoires personnelles. S4 conserve la santé et les familles, S7 les faits du monde, S5 les clients. [Coordination](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8294421986) · [C1](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8294618198) · [Réserve S1](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8294456646) · [Réponse de S0](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8294692648)

## État de reprise par S0

**Déjà dans #147** · [S0 a repris les deux correctifs](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8294812651) sur `codex/s0-playtest-c-monde-20270102`. Ne pas les rejouer sur ce cumul. Le tableau donne les références sources et la marche de reconstruction éventuelle.

**À partir de C1**, reprendre `5700a52e` puis `f8bb3ed3`. [S0 a déjà accusé réception du premier](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8294659955). S’il est présent, prendre seulement le second. Les trois fichiers cumulés sont `chantier/personnes.py`, `chantier/temoignages.py` et `tests/test_biographies.py`. Les branches de livraison restent figées. Cette note et le pilote sont sur une branche de preuves distincte, depuis #146, sans modification du jeu.

| Lot | Base | Tête | Arbre de tête |
|---|---|---|---|
| J353 · `codex/s3-j353-savoir-6f3c91a2` | `f8005bfc44785e78641d05dc04824491166a3504` | `19d610cae27e25652009916e0bbb2baa02fdb891` | `22d1d9c37940eba1d9a0febe4e73606eba31358b` |
| #144 · `codex/k-biographies-identites-20270101` | `f8005bfc44785e78641d05dc04824491166a3504` | `ff4d86745329964912e77bc69005d5565872b224` | `b73d2d6dc35fd8acecc5223de136593ba0b74412` |
| Biographies · `codex/s3-biographies-6f3c91a2` | `c4ec77f1073dbd01e0f3f16a88b4a9544d674f52` | `3ab1d34fd472973fb7443329dd5dac837065ebe0` | `2b04b01f3750d4de9bf52b790a4a665e27475719` |
| [Libellé manquant](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8294629827) · `codex/s3-playtest-c-6f3c91a2` | `3ab1d34fd472973fb7443329dd5dac837065ebe0` | `5700a52ee2140ffde8293348be3df051b4c1172b` | `2299cb9b7584305a89658b1069a01b14dddee01f` |
| [Adresse ambiguë](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8294755225) · `codex/s3-playtest-c-droits-6f3c91a2` | `5700a52ee2140ffde8293348be3df051b4c1172b` | `f8bb3ed3ba3ae4c0fa460bcbc075249bb2c83810` | `9161526ce04cf43cadb5639def19151dad100783` |

Le socle relevé au départ était #145 `a3cfdc9cd472c6d36001fe1b3d4f3ab8241e5352` / `67bfa43bd3cea754b808c3efbbd35207f039569f`. En cours de recette, #146 est arrivé sur main à `ea6dc4a4a49e75b8357d43fd9e38322aa3c9d956` / `5fe980874b7e64a40960436bcace5146d50cd968`. Même arbre que `015f72fb814fed1867b99f2968a3cc135b06617f`, parents #145 et `45d23f4c2e856a59d603ca23bbfc93f60245fb15`. La base #143 a pour arbre `84841c3b96637d07522b2e58dd1e165f383d25c9`. La base technique des biographies est le contrôle #141 + #144, arbre `74bc1cf64498a297e6b9f94177235c0af3a6563e`. Ne jamais reporter ce merge technique sur main.

### Reconstruction si nécessaire depuis un socle sans les apports S3

1. **J353** est autonome. `92f7754b` conserve le dernier savoir réellement acquis, `bd3e36e8` garde la confirmation de sauvegarde hors du journal personnel du défunt. Dernier arbre exécutable `bedcadc795e1c9a78f2d67b6111883d5474b21cb`. La garde de perception dans `chantier/cameras.py` utilise le corps S4. Conserver aussi le traitement client S5 de la sauvegarde. Aucun retour en arrière du stock ni de l’horloge. [Note et contrat](https://github.com/ThomasValbret/Le-vaisseau/blob/19d610cae27e25652009916e0bbb2baa02fdb891/docs/echange/codex/sessions/LV-TEMOIGNAGES-20261229-6f3c91a2-J353.md).
2. **K**. La PR #144 est ouverte en brouillon au relevé. `29e3b7d3` rattache confidences et audiences aux personnes. `ff4d8674` ajoute les personnalités composites et convictions. Conserver les compléments ci-dessous pour les échecs du lot isolé. Les fichiers collectifs de coordination font partie du diff historique, à exclure du report technique.
3. **S3**. `4aaf8e02` relie études, décisions et confidences aux fiches K. `e92bad10` distingue promesse et lettre reçue. `0b7b0157` conserve le vécu hors du bord et utilise les contextes publics S7. `87e31a73` date les paroles et en distingue la citation. `604be589` atteste la formation de vol réellement achevée, indépendamment de la tolérance aux accélérations. Arbre exécutable `5f859be0f5e7ad4884958d35a2ad045111ce40ba`. `3ab1d34f` ajoute les [portraits et pilotes](https://github.com/ThomasValbret/Le-vaisseau/blob/3ab1d34fd472973fb7443329dd5dac837065ebe0/docs/echange/codex/sessions/LV-TEMOIGNAGES-20261229-6f3c91a2-BIO.md).
4. **Raccords**. Garder B1 S4 `be6915f9` puis `856f000b` et H1 S7 jusqu’à `d9b44729`, avec le planning, la santé et la marche à quai. Les quinze fichiers de code et tests S3 depuis la base technique sont identiques à C1 pour quatorze d’entre eux. Dans `chantier/carriere.py`, le cumul garde la préparation à la création et la personnalité de l’ancien titulaire avec les autres changements de carrière. Les deux blobs exécutables de J353 sont identiques dans C1. S5 conserve `dossiers.lisible` pour `Jeu._personne` et `g.dossier` ainsi que `temoignages.vue_consultation` pour les pièces. Aucune exposition de la fiche brute.
5. **Correctifs de livraison**. `5700a52e` donne priorité à l’identité de réception, même sans nom affichable. [S1 a établi](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8294456646) qu’une ligne de traits en entretien direct sans les deux champs échappait encore au filtre. `f8bb3ed3` couvre tous les sujets directs, y compris les anciens enregistrements à nom seul. Le nom ne recrée plus de destinataire de découverte lors de l’import. Les lignes restent archivées. Les pièces disposant de leur propre preuve restent consultables par leur destinataire. Les autres migrations documentaires restent inchangées.

### Inventaire des deltas

Les listes ci-dessous proviennent des arbres des branches, y compris leurs documents. `A` indique un ajout et `M` une modification.

**f8005bf..19d610c**

```text
M	chantier/cameras.py
A	docs/echange/codex/sessions/LV-TEMOIGNAGES-20261229-6f3c91a2-J353.md
A	tests/test_savoir_j353.py
 3 files changed, 282 insertions(+), 21 deletions(-)
```

**f8005bf..ff4d867**

```text
M	chantier/carriere.py
M	chantier/passes.py
A	chantier/personnalites.py
M	chantier/personnes.py
M	docs/echange/codex/decisions.md
M	docs/echange/codex/messages.md
A	docs/echange/codex/sessions/K-personnalites-2027-01-01.md
A	tests/test_personnalites.py
A	tests/test_temoignages_biographies_identites.py
 9 files changed, 481 insertions(+), 12 deletions(-)
```

**c4ec77f..3ab1d34**

```text
A	chantier/biographies.py
M	chantier/carriere.py
M	chantier/dossiers.py
M	chantier/interface.py
M	chantier/passes.py
M	chantier/personnalites.py
M	chantier/personnel.py
M	chantier/personnes.py
M	chantier/temoignages.py
M	chantier/vie.py
A	docs/echange/codex/sessions/LV-TEMOIGNAGES-20261229-6f3c91a2-BIO-famille.py
A	docs/echange/codex/sessions/LV-TEMOIGNAGES-20261229-6f3c91a2-BIO-portraits.py
A	docs/echange/codex/sessions/LV-TEMOIGNAGES-20261229-6f3c91a2-BIO-quarts.py
A	docs/echange/codex/sessions/LV-TEMOIGNAGES-20261229-6f3c91a2-BIO.md
M	societe/ames.py
M	societe/ecrans.py
A	tests/test_biographies.py
M	tests/test_histoires_carriere.py
M	tests/test_passes.py
 19 files changed, 1346 insertions(+), 73 deletions(-)
```

**3ab1d34..5700a52**

```text
M	chantier/personnes.py
M	tests/test_biographies.py
 2 files changed, 47 insertions(+), 5 deletions(-)
```

**5700a52..f8bb3ed**

```text
M	chantier/personnes.py
M	chantier/temoignages.py
M	tests/test_biographies.py
 3 files changed, 67 insertions(+), 6 deletions(-)
```

## Qualification de la livraison

### Contrôles locaux

CPython 3.12.14, `PYTHONPATH=$PWD`, `PYTHONHASHSEED=42`, `PYTHONDONTWRITEBYTECODE=1` et `QT_QPA_PLATFORM=offscreen`. Chaque ligne donne une sélection indépendante, sans échec, annulation ni saut. Ne pas additionner ces résultats. Les compositions locales de vérification ne sont pas des branches à intégrer.

| Référence | Arbre | Résultat et commande |
|---|---|---|
| `5700a52ee2140ffde8293348be3df051b4c1172b` | `2299cb9b7584305a89658b1069a01b14dddee01f` | 77/77 A |
| `75f82768d90c1a5ae300e89fae9965cea8af05d8` | `042762a0be0fa2188ba75c2e0e6569512ffed43f` | 100/100 B, #146 avec B1, H1 et les biographies |
| `1c27dd79f2be02095bfb1e1d41772fa723cdcee7` | `7fcf6d19b6f27bcc701860160d8f1204539cc1ba` | 122/122 C, C1 avec le premier correctif |
| `f8bb3ed3ba3ae4c0fa460bcbc075249bb2c83810` | `9161526ce04cf43cadb5639def19151dad100783` | 57/57 D |
| `2836d24e197312a2ebd6fae98c9deb78bc7b8575` | `0313647bee39e9a555becf9b302bdeb3eb0edc7a` | 141/141 E, C1 avec les deux correctifs |
| `25cbe09a0f9f5c113c9f307f518eaf4a8f6a5588` | `e4128eac55773cdbcd4e168d31b471dcbdba33d7` | 75/75 F, contrôle #147 |
| Même contrôle #147 | Même arbre | 6/6 `python -m unittest -v tests.test_savoir_j353` |

```sh
# A
python -m unittest -v tests.test_biographies tests.test_histoires_carriere tests.test_temoignages_biographies_identites tests.test_personnalites tests.test_temoignages_confidences tests.test_passes.Vies.test_une_promesse_tenue_ou_trahie tests.test_passes.Plaider.test_une_mission_ordinaire_s_y_prete_aussi tests.test_voix.Voix.test_chaque_scene_peut_diviser_le_bord tests.test_dossiers tests.test_commandement tests.test_receptions_evenements
# B
python -m unittest -v tests.test_biographies tests.test_histoires_carriere tests.test_temoignages_biographies_identites tests.test_personnalites tests.test_temoignages_confidences tests.test_passes.Vies.test_une_promesse_tenue_ou_trahie tests.test_passes.Plaider.test_une_mission_ordinaire_s_y_prete_aussi tests.test_voix.Voix.test_chaque_scene_peut_diviser_le_bord tests.test_dossiers tests.test_commandement tests.test_receptions_evenements tests.test_marche_quai tests.test_parcours_familiaux tests.test_histoire_locale
# C
python -m unittest -v tests.test_biographies tests.test_histoires_carriere tests.test_temoignages_biographies_identites tests.test_personnalites tests.test_temoignages_confidences tests.test_passes.Vies.test_une_promesse_tenue_ou_trahie tests.test_passes.Plaider.test_une_mission_ordinaire_s_y_prete_aussi tests.test_voix.Voix.test_chaque_scene_peut_diviser_le_bord tests.test_dossiers tests.test_commandement tests.test_receptions_evenements tests.test_marche_quai tests.test_parcours_familiaux tests.test_histoire_locale tests.test_savoir_j353 tests.test_temoignages_medical tests.test_temoignages_consultation tests.test_temoignages_s3
# D
python -m unittest -v tests.test_biographies tests.test_temoignages_confidences tests.test_temoignages_biographies_identites tests.test_personnalites tests.test_sante_reconciliation tests.test_sante_reconciliation_s3 tests.test_interventions.Genie tests.test_dossiers
# E
python -m unittest -v tests.test_biographies tests.test_histoires_carriere tests.test_temoignages_biographies_identites tests.test_personnalites tests.test_temoignages_confidences tests.test_passes.Vies.test_une_promesse_tenue_ou_trahie tests.test_passes.Plaider.test_une_mission_ordinaire_s_y_prete_aussi tests.test_voix.Voix.test_chaque_scene_peut_diviser_le_bord tests.test_dossiers tests.test_commandement tests.test_receptions_evenements tests.test_marche_quai tests.test_parcours_familiaux tests.test_histoire_locale tests.test_savoir_j353 tests.test_temoignages_medical tests.test_temoignages_consultation tests.test_temoignages_s3 tests.test_sante_reconciliation tests.test_sante_reconciliation_s3 tests.test_interventions.Genie
# F
python -m unittest -v tests.test_biographies tests.test_temoignages_biographies_identites tests.test_temoignages_confidences tests.test_temoignages_medical tests.test_receptions_evenements tests.test_sante_reconciliation_s3 tests.test_parcours_familiaux tests.test_histoire_locale tests.test_dossiers tests.test_interventions.Genie
```

Les nouvelles assertions échouaient pour les deux premières contre-épreuves, puis pour deux des trois compléments sur le premier correctif. Les deux CI rapides de source [53222560507](https://github.com/ThomasValbret/Le-vaisseau/actions/runs/53222560507) et [53223391548](https://github.com/ThomasValbret/Le-vaisseau/actions/runs/53223391548) ont exécuté chacune 221 tests sous CPython 3.12.16, avec succès. Ces CI ne qualifient pas le cumul.

### Vérifications en carrière

Sur le contrôle #147, les parents sont #146 et `9d206fa38c7606af5417129a0aa867f5a7f32763`. Tête et contrôle ont le même arbre. `python outils/distribution_c.py 9d206fa38c7606af5417129a0aa867f5a7f32763 destination.zip` donne le SHA-256 `a2383ab1457a8cfe4a8d73a95e81b67188572ff12912694436266705eea071e1`. Manifeste contrôlé, 866 blobs comparés octet par octet. C1 `c3806e0376a123a651b69544d36039a2707bf7e9` / `2825c911a643b8aecd92ad5a169b4fa401bdab73` donnait `239a40a4e0a605750b63e81931155400bf1ccb8ba8d23713f320f4e01b521c7e`, 863 blobs et manifeste. Ce sont des contrôles de contenu. S0 décide de la distribution.

Lancer depuis l'arbre visé, avec `PREUVES` désignant le répertoire de cette note et `BIO` le répertoire des pilotes de `3ab1d34f`.

```sh
export PYTHONPATH="$PWD" PYTHONHASHSEED=42 PYTHONDONTWRITEBYTECODE=1 QT_QPA_PLATFORM=offscreen
python "$PREUVES/LV-TEMOIGNAGES-20261229-6f3c91a2-C-recette.py"
python "$BIO/LV-TEMOIGNAGES-20261229-6f3c91a2-BIO-quarts.py"
python "$BIO/LV-TEMOIGNAGES-20261229-6f3c91a2-BIO-portraits.py" --s7
python "$BIO/LV-TEMOIGNAGES-20261229-6f3c91a2-BIO-famille.py"
```

- **Transmission**. Le pilote de cette note prépare trois controverses et les pièces de démonstration. Dans `evenements Mars` à 21 607 s, deux lectures après reprise conservent le texte reçu à 21 600 s et sa provenance à quai, ou n'affichent aucun récit en l'absence de réception. Aucune notice ajoutée. Ni accès direct aux faits ni nouvelle transmission pendant la consultation.
- **Relève**. Sur les quatre variantes, l'ancien titulaire conserve ses dix pièces privées. La projection des rubriques affiche respectivement 11, 11, 1 et 1 éléments selon les preuves d'identité. Après relève et reprise JSON, Tomas conserve la constitution publique seule et ne reçoit aucune des dix pièces. Le pilote compare les projections de `Jeu`, les archives et le journal. Ce sont des préparations contrôlées, sans simulation d'un entretien spontané.
- **Parcours**. Portraits, famille et quarts rejoués. À quai, Maud est reçue à 195 300 s avec les deux découpages, avec et sans reprise à +1 s. Le décalage de 240 s observé sur #145 n'est plus reproduit ici. [La divergence en vol signalée à S2](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8294700307) reste distincte.
- **J353**. Deux reprises Chromium 156.0.8078.79, Node 24.22.3, serveurs distincts, deux passages Services → Magasin (`cale`) → Caméras et deux sauvegardes par cycle. L'ancien pilote a attendu en vain le bouton sur C1. Son adaptation privée ouvre le menu Services avant le clic. Aucun changement de jeu. À 30 412 800 s, sans avancer, 5 726 notices conservées et aucun reçu posthume. Les 42 piles gardent leurs dates, quantités et sources, les deux images persistent et aucune tuile courante n'est montrée au défunt. Aucun défaut JavaScript relevé sur les cycles adaptés.
- **Contrôle moteur S1/S4**. Originaux vérifiés avant et après. `tracer-vue-Mars.py`, `double.py corrige`, `temoin.py` et `reprise.py` en processus séparés, deux reprises par source. J301 inconscient, 5 592 notices stables. J234 vivant, Farah observe de nouveau à +7 s, 43 piles actualisées et deux hors vue inchangées. Les 14 observations personnelles de Maud restent privées, 1 462 notices stables. Ces chiffres décrivent ces sauvegardes uniquement. Les originaux et pilotes QA restent privés.

Aucune modification de la physique, des objets, des technologies ou de l'écoulement du temps par les deux correctifs de livraison. Seule la preuve d'accès à un propos privé change. Une pièce sans attribution suffisante reste archivée. La consulter ne doit pas l'attribuer au nouveau titulaire. L'absence d'action pendant les lectures est volontaire, sans condition nouvelle sur l'avancement du reste du monde.


### Anciennes branches et écarts locaux

- **#111 et archives**. La source `codex/temoignages-traces-20261229` correspond à `codex/s3-identites-20261231`. #111 est fermée, indicateur brouillon conservé, sans fusion de la PR source. Le cumul #131 `f5e227cb1683577455da5474d47f9d39436ca97f` / `e7ac6ab5191e1d7cfa639732585abb4e18793b99` a repris les acquis, dont les archives médicales de `b80bca71` avec une garde supplémentaire en cas de vacance. Aucune reprise en bloc. Le rapprochement de `b672b6d3` avec #146 ne change pas l'arbre. `f792e41b` concerne uniquement un mécanisme de transfert historique.
- **OW-002/003/011/012**. `5793a7ab` est un support de CI. `c1c3533d` est une composition de recette S0. Les deux notes locales non suivies du chantier spatial sont des relevés de recette, dont le témoin rendu portable dans `fbd8bbb3`. Le delta local non commis de `tests/test_coques.py` dans le worktree corsaire (10 ajouts et 5 retraits) est couvert dans le socle par `test_la_defaite_sans_acces_ne_declenche_pas_d_abordage`. Aucune raison de revenir à la copie locale. La branche locale OW-012 et `8b14e6f7` ne divergent que sur deux documents. Le rapprochement de cette dernière avec #146 laisse l'arbre de #146 inchangé. #138 `8016a4f1ef78e1e3d8910ac1d720a1d415481c13` / `ecab922a48207d2239eed590aaa030cefc0f26d2` puis #139 `064042bc1f8351563442fe58009f8cb03ece8259` / `8365db2842aa17d16866585fcc7a67722bfb7580` ont précédé le socle courant.
- **Reflog et brouillons**. Aucun stash. `6396855` a le même arbre que `0351796`. `4715845` et `033c11e` divergent de `9f6cedd` sur la documentation, comme `2ef0c87` de `8b14e6f`. Le patch local J353 est identique au diff publié. Les trois pilotes BIO correspondent à ceux de `3ab1d34f`. Les dossiers de preuve rassemblent des contrôles et sauvegardes privés, sans moteur à récupérer. Le pilote de lecture différée utile est repris ici avec des données de démonstration.
- **#144**. Sur #147, les deux fichiers de tests K correspondent à la source. Les filtres portant sur les traits, dispositions et valeurs ont été renforcés dans les branches S3. Sur le contrôle corrigé, les deux fichiers exécutables de J353 et les trois fichiers des deux correctifs de livraison sont identiques aux sources finales. Pas de reliquat de code K à reprendre isolément. Conserver la provenance des documents de session, sans recopier les fichiers de coordination concurrents.

## Contrôle corrigé de #147

[Le premier contrôle](https://github.com/ThomasValbret/Le-vaisseau/actions/runs/53223734523) a échoué. Les six groupes ont extrait `25cbe09a0f9f5c113c9f307f518eaf4a8f6a5588` sous CPython 3.12.16. Journaux relus, 38/39/39/38/38/38 modules, respectivement 399/380/585/482/516/499 tests. Les groupes 1 et 5 ont échoué, puis la synthèse. Deux échecs de voix et un de diffusion, tous trois reproduits localement. Aucun saut relevé.

```sh
python -m unittest -v tests.test_societe.Partie.test_seule_une_nouvelle_livree_vaut_temoignage
python -m unittest -v tests.test_voix.Voix.test_aucune_phrase_ne_sert_plus tests.test_voix.Voix.test_chaque_choix_a_ses_mots
```

Le fait 52 d'apprentissage circulait déjà sur la graine acte. La présence d'une nouvelle après le choix ne prouvait plus la livraison. [Les quatre contre-épreuves S3](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8295027021) distinguent le fait 49 absent et le 52 déjà diffusé, pour histoire et libre. Le témoignage vers Mars ne crée pas de pièce entrante d'un tiers. Le correctif S0 vérifie les destinataires, l'absence de doublon, l'identité et la reprise sur les deux situations. La scène des caisses et la voix avaient deux libellés différents. S0 a changé la seule clé dans `chantier/voix.py`, sans toucher à la phrase, aux pondérations ni aux tests de voix. Les autres fichiers modifiés sont `tests/test_societe.py`, `PLAYTEST.md` et la note S0.

[Nouvelle référence S0](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8295147141) sur la même base #146. Tête `68f178a8ee38fabba3ea7e9d40c0c64d65e3ca2c`, contrôle `49c19ecc6288661da3e41222bab817a9b447764b`, arbre commun `c8206b2698801cb57aa5f379317b1ff16b79f935`. ZIP de la tête reconstruit localement, 866 blobs et manifeste vérifiés par `outils/distribution_c.py`, SHA-256 `77b23ec1a51ea90cf0082f4d3b5aa09e5564aff92aff8f7c2cfcf4c3d12918e5`. [Intégrale S0](https://github.com/ThomasValbret/Le-vaisseau/actions/runs/53225748663). S1 conserve son avis indépendant.

### Rejeu sur 49c19ecc

Sur ce nouvel arbre et sous CPython 3.12.14, 83/83 sur la sélection ci-dessous, dont les trois tests précédemment rouges. Les six tests J353 ont réussi séparément. Nouvelles exécutions des quatre pilotes de carrière de la section précédente et des contrôles privés, sans réutiliser les sorties de C1. Deux processus serveur Chromium distincts sur les copies de la sauvegarde, quatre sauvegardes. Comptes, dates, pièces personnelles, témoins vivants, images et absence de réception posthume conformes aux résultats détaillés plus haut. Trois empreintes originales stables avant et après. Les preuves de l'intégrale et la position de S1 sont à lire séparément sur #7.

```sh
python -m unittest -v tests.test_biographies tests.test_temoignages_biographies_identites tests.test_temoignages_confidences tests.test_temoignages_medical tests.test_receptions_evenements tests.test_sante_reconciliation_s3 tests.test_parcours_familiaux tests.test_histoire_locale tests.test_dossiers tests.test_interventions.Genie tests.test_voix tests.test_societe.Partie.test_seule_une_nouvelle_livree_vaut_temoignage
python -m unittest -v tests.test_savoir_j353
```

**Repères de jeu**. En carrière, consulter `dossier Lin`, `connaissances` puis `archives confidences`. Seul un entretien effectivement reçu donne une pièce. Comparer les pièces accessibles après relève et reprise. `evenements Mars` permet de consulter les versions institutionnelles reçues. Pour la famille et les formations, les [portraits de développement](https://github.com/ThomasValbret/Le-vaisseau/blob/3ab1d34fd472973fb7443329dd5dac837065ebe0/docs/echange/codex/sessions/LV-TEMOIGNAGES-20261229-6f3c91a2-BIO.md) distinguent le cours de Maud, la réception du bord et le vécu de chaque personne. Ils ne constituent pas une fiche publique du capitaine.

## Lectures de carrière après gel

[Accord de découpage S0](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8294861504). Sur #146 comme sur le premier contrôle #147, les consultations de monde et organisations ajoutaient chacune une notice. À sources identiques, changer la réserve martienne ou l'influence privée modifiait la projection. Le gel ne comprend pas les corrections suivantes.

- **S3**. Base `9d206fa38c7606af5417129a0aa867f5a7f32763`, branche `codex/s3-playtest-c-versions-6f3c91a2`. Prendre [7589a57c](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8295086319) / `6dd8e991b8ce5db95bb5af199875e1d0ca064fda`, puis [b98fe807f1c6ad7e0be90e15f01d8a8c59ea0cd9](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8295141674) / `22d9583be7b8d10385c23f09c29d3befee86d936`. `chantier/carriere.py` atteste les annonces effectivement entendues, `chantier/communications.py` les retours réussis de registres. `chantier/receptions_evenements.py` lit les pièces reçues par la coque et celles du titulaire. `chantier/interface.py` utilise `faits_recus(c, *, fait=None)` pour les récits de monde, nouvelles et pourquoi N. `tests/test_versions_carriere.py` protège huit cas. Une demande, un signal sans pièce datée ou une cause seulement connue du simulateur ne rendent pas un récit lisible. Les renvois explicites et démentis suivent les pièces accessibles. La disponibilité des mesures chiffrées dépend des producteurs de données. Le moteur autonome reste inchangé.
- **S5**. Appliquer le seul delta `a8a08b0c1931dccfcb8df7b88e7ec5adebe3c7e0` de C1 pour la consultation sans nouvelle notice dans `vaisseau/jeu.py`. Garder les tests de `tests/test_consultations_monde_s5.py`.
- **S7**. Intégrer `c87b8dabdd76a1561d0e71cae18ad755cb54e52d` sur les indicateurs, l'annuaire et les préparations de tests. Dans `ecran_monde`, conserver l'en-tête S7 avec `*indicateurs.monde(c)` puis le titre des récits S3 et `REC.faits_recus(c)`. Blob attendu sur cette base précise pour `chantier/interface.py`, `a0b39c64996d06928a45858200ec39c434d6ae89`. Sur la base corrigée, conserver aussi le témoin de diffusion S0 dans la méthode voisine de `test_ecrans`. S0 garde la composition.

### Preuves de lecture hors gel

Les cinq premiers témoins sur le parent ont produit quatre échecs et une erreur. Sur `7589a57c1de4ee70f45b496363e3193d693edad3`, 37/37 en local et [rapide de source](https://github.com/ThomasValbret/Le-vaisseau/actions/runs/53225376207) 221/221. Sur la projection locale avec S5 `89fd8c3ffcc2536aa984398e730589fd75d0ba61` / `e51147de0f85cd10e1e2bea776b6dd0a36c18c39`, 65/66. Le titre attendu « connus du bord » avait disparu. L'en-tête de S7 rétablissait le repère sur la composition `8f9abcf24767a88b4c041b1ac71c5644739d7ab0` / `d180207aa6882cb5bcc4d65bed28bf9b7a3aab8b`, 71/71. Le complément de libellé assure que S3 fonctionne aussi séparément, sans changement des assertions. 14/14 sur `b98fe807`. Avec S5 et S7, 71/71 sur `1ea191eabdcb208abbd70f5221c121f9383f7eae` / `28220f8fd2849c18618ee96ebd479b00091b7dd1`.

```sh
# Source initiale puis complément
python -m unittest -v tests.test_versions_carriere tests.test_receptions_evenements tests.test_histoire_locale tests.test_communications
python -m unittest -v tests.test_societe.Partie.test_ecrans tests.test_versions_carriere tests.test_receptions_evenements
# Projection privée réunissant les trois deltas
python -m unittest -v tests.test_versions_carriere tests.test_receptions_evenements tests.test_interface_commandement.Informations tests.test_histoire_locale tests.test_temoignages_monde tests.test_societe.Partie.test_le_bord_ne_sait_pas_tout tests.test_chantier.Interface.test_commandes tests.test_chantier.Interface.test_erreurs_sans_plantage tests.test_communications tests.test_occurrences tests.test_consultations_monde_s5 tests.test_societe.Partie.test_ecrans tests.test_indicateurs_carriere
python "$PREUVES/LV-TEMOIGNAGES-20261229-6f3c91a2-C-versions.py"
```

Le pilote initialise d'abord l'horloge de Jeu. La première préparation l'avait fait trop tard et a échoué sur la date attendue. Sur la projection finale, avant réception, aucun récit H1. À +7 s après la reprise, deux lectures de chaque commande par le terminal donnent le récit reçu à 21 600 s et la parole privée. Après relève et reprise, seul le récit de coque reste accessible. Le texte en circulation modifié demeure absent. Aucune nouvelle notice, export identique. Les deux variations privées de réserve et d'influence ne changent plus les synthèses. Aucune de ces projections n'est à fusionner.


### Compatibilité avec la tête corrigée

Le [rapide de b98fe807](https://github.com/ThomasValbret/Le-vaisseau/actions/runs/53225775068) a passé 221 tests sous CPython 3.12.16. Dans un worktree détaché, application locale de la même résolution des dix fichiers des trois équipes sur `49c19ecc`. Le contrôle privé `682d581bd10770c5fe3a1bbc2aebda43abc90662` / `aadb846b627ae11a3e4c573b33a8e9666f99e0dd` conserve le même blob d'interface et les deux tests de société. Sous CPython 3.12.14, 85/85 sur la sélection ci-dessous. Les deux pilotes de cette note et les mesures de variation privée ont été rejoués avec succès. Ce contrôle ne fait partie ni du colis ni de l'intégrale de S0.

```sh
python -m unittest -v tests.test_versions_carriere tests.test_receptions_evenements tests.test_interface_commandement.Informations tests.test_histoire_locale tests.test_temoignages_monde tests.test_societe.Partie.test_le_bord_ne_sait_pas_tout tests.test_chantier.Interface.test_commandes tests.test_chantier.Interface.test_erreurs_sans_plantage tests.test_communications tests.test_occurrences tests.test_consultations_monde_s5 tests.test_societe.Partie.test_ecrans tests.test_indicateurs_carriere tests.test_voix tests.test_societe.Partie.test_seule_une_nouvelle_livree_vaut_temoignage tests.test_savoir_j353
python "$PREUVES/LV-TEMOIGNAGES-20261229-6f3c91a2-C-versions.py"
python "$PREUVES/LV-TEMOIGNAGES-20261229-6f3c91a2-C-recette.py"
```

Pour une reprise depuis un autre main, vérifier d'abord les blobs déjà présents et le contrat de lecture. Le cumul après gel dépend de la composition S0 et de la qualification S1. Aucun des deux pilotes documentaires n'est à ajouter à l'exécutable.


## Références contrôlées

Branches S3, K et sources liées relevées à distance, hors la présente note. Les premières colonnes de livraison indiquent les bases métier. Les têtes ci-dessous servent à retrouver les sources, y compris les archives et branches de recette.

| Branche | Tête | Arbre |
|---|---|---|
| `codex/capitaine-situe-20261229` | `b672b6d33fb8356e83ad572f1febaf7dfa2e67e5` | `85c120359743c680d56a7cea82b91066bd6ebde2` |
| `codex/k-biographies-identites-20270101` | `ff4d86745329964912e77bc69005d5565872b224` | `b73d2d6dc35fd8acecc5223de136593ba0b74412` |
| `codex/s3-archives-medicales-20261231` | `b80bca71d8ffc49a44774ebc486d72cf11b712dd` | `b85a1dc3e0db81b33069451c9237b428fad69523` |
| `codex/s3-biographies-6f3c91a2` | `3ab1d34fd472973fb7443329dd5dac837065ebe0` | `2b04b01f3750d4de9bf52b790a4a665e27475719` |
| `codex/s3-j353-savoir-6f3c91a2` | `19d610cae27e25652009916e0bbb2baa02fdb891` | `22d1d9c37940eba1d9a0febe4e73606eba31358b` |
| `codex/s3-ow002-spatial-ci-6f3c91a2` | `5793a7ab6619631cab92b8d6d0563c4c21edd4e0` | `7fbb06a12bac42e07b39133449a08d52bfb183d0` |
| `codex/s3-ow011-preuves-6f3c91a2` | `fbd8bbb3b9ab0e1f6bc7e0c0258ae1fefb6dbcae` | `d99e5330f9ea3176c8e10b35ae73c3d9ee1bccf6` |
| `codex/s3-ow012-receptions-6f3c91a2` | `8b14e6f7b7196e9ab34c3609fd07cebd509382f2` | `5b096f382a32fc123d0a544db7531521b3fdc98b` |
| `codex/s3-playtest-c-6f3c91a2` | `5700a52ee2140ffde8293348be3df051b4c1172b` | `2299cb9b7584305a89658b1069a01b14dddee01f` |
| `codex/s3-playtest-c-droits-6f3c91a2` | `f8bb3ed3ba3ae4c0fa460bcbc075249bb2c83810` | `9161526ce04cf43cadb5639def19151dad100783` |
| `codex/s3-playtest-c-versions-6f3c91a2` | `b98fe807f1c6ad7e0be90e15f01d8a8c59ea0cd9` | `22d9583be7b8d10385c23f09c29d3befee86d936` |
| `codex/temoignages-traces-20261229` | `3ca6c203a39c1be93af411f29471955213a3c5ea` | `45da0fce337a5dddedd1a6f1709f3d29096e139b` |
| `codex/transfert-capitaine-20261229` | `f792e41bc855842f417d42c8e681304070734a2a` | `2c5609806982984c0374d76431da1330a906ef37` |

### Worktrees locaux

44 au relevé initial, 59 au contrôle de livraison, y compris les diagnostics créés pendant ce lot. Les libellés sont des noms de travail. Les SHA locaux détachés de recette ne sont pas des références publiées. Pour le worktree de preuves, la ligne indique la base avant commit de cette note.

| Worktree | Branche ou emploi | Tête | Arbre | Écarts |
|---|---|---|---|---|
| Le-vaisseau | `work` | `86d3215aa0fd141939ade4d00ccfdf743d9928d8` | `f39b7f9cafef08ad6cc8e81b815d87cf28a30c5e` | propre |
| Le-vaisseau-s3 | `codex/s3-identites-20261231` | `3ca6c203a39c1be93af411f29471955213a3c5ea` | `45da0fce337a5dddedd1a6f1709f3d29096e139b` | propre |
| Le-vaisseau-s3-archives-medicales | `codex/s3-archives-medicales-20261231` | `b80bca71d8ffc49a44774ebc486d72cf11b712dd` | `b85a1dc3e0db81b33069451c9237b428fad69523` | propre |
| Le-vaisseau-s3-archives-medicales-candidat | `recette` | `21874949ba619010e891adb4bb4850abdac74b9c` | `8152a19322f3ca1f585def9e36394390d8042288` | propre |
| Le-vaisseau-s3-archives-medicales-final | `recette` | `bfd0c6bf91b18780be51d8dfd7727b64f1686753` | `9ee57b9b3865065c615fb0747a2d5ca08f9c51e5` | propre |
| Le-vaisseau-s3-archives-vacance | `recette` | `6abb3debfbf1c6eaeda21c43d713518a0c89f9eb` | `7983afae31dc504efcbc79794ec67404155b0715` | propre |
| Le-vaisseau-s3-archives-vacance-s0 | `recette` | `1203c9fc2320df25df2fa2e1fb5ef761cd696af2` | `a4266eeced09d3a2b5e8403c89525f294c511cc9` | propre |
| Le-vaisseau-s3-archives-vacance-s4 | `recette` | `23c8a8a666ba7acbe5e126bc7654afae01290ad8` | `ba593dc89b2dbb554bb82812431ba3af44b31b54` | propre |
| Le-vaisseau-s3-archives-vacance-s5-reprise | `recette` | `ea449abbe6ddfcf741611b2133e98c3ceadbbe7a` | `132be114b11fa9700725c06b640e1741a4ac7f4a` | propre |
| Le-vaisseau-s3-archives-web | `recette` | `73f70963406c0acaa7fd27163fd6a6eb0b3ce82d` | `5a21bdccfc9ded3e11e3cd391162eaef4e73fb61` | propre |
| Le-vaisseau-s3-bio-145-6f3c91a2 | `recette` | `5a82281a205f11c5612db9c43dd1ff91d74c5474` | `0c638d1dda657cf50bec66d9d30127f49e5f0da4` | propre |
| Le-vaisseau-s3-bio-b1-s47-6f3c91a2 | `recette` | `dfe45a1f29145f49492e669e3124860c319f2424` | `b20b2345c7f111c1f837da61b66de995045650a8` | propre |
| Le-vaisseau-s3-bio-final-s4-6f3c91a2 | `recette` | `e4a8598d13b2cd094cda0de1a14d17c5c90da960` | `9093af6dfc3b6f446649c365fdf6c0895f220466` | propre |
| Le-vaisseau-s3-bio-final-s47-6f3c91a2 | `recette` | `a11f2abbcc8a60d861aac3d242bdabf56e508f58` | `d78dac5c9a9f4051be6c76af6f832a510487c85c` | propre |
| Le-vaisseau-s3-bio-pre-s7-6f3c91a2 | `recette` | `5dd3f82aa5daa8d6e6750a1363347ec54351a83b` | `ca9aa024b343ba955444bb7c2e90441d7ae5df5d` | propre |
| Le-vaisseau-s3-bio-s4-6f3c91a2 | `recette` | `576a6dd31401786248b2788f170bd719cedf09ca` | `e122ad458b59fd36f2c487f4a29fa5a2f41e4ce8` | propre |
| Le-vaisseau-s3-bio-vol-s4-6f3c91a2 | `recette` | `b72581e289376cb732d7e3fd6b69d0f7ea83ea86` | `aa0fb4112d009bef2eef15cfbfcc266c0821c932` | propre |
| Le-vaisseau-s3-bio-vol-s47-6f3c91a2 | `recette` | `e85109704afb915bc4ec86f12f61719777da110e` | `ddca3af864ee2a60a63b5bab48ced7033d0a1b57` | propre |
| Le-vaisseau-s3-biographies-6f3c91a2 | `codex/s3-biographies-6f3c91a2` | `3ab1d34fd472973fb7443329dd5dac837065ebe0` | `2b04b01f3750d4de9bf52b790a4a665e27475719` | propre |
| Le-vaisseau-s3-c-147-6f3c91a2 | `diagnostic C` | `25cbe09a0f9f5c113c9f307f518eaf4a8f6a5588` | `e4128eac55773cdbcd4e168d31b471dcbdba33d7` | propre |
| Le-vaisseau-s3-c-147bis-6f3c91a2 | `diagnostic C` | `49c19ecc6288661da3e41222bab817a9b447764b` | `c8206b2698801cb57aa5f379317b1ff16b79f935` | propre |
| Le-vaisseau-s3-c-controle-6f3c91a2 | `diagnostic C` | `75f82768d90c1a5ae300e89fae9965cea8af05d8` | `042762a0be0fa2188ba75c2e0e6569512ffed43f` | propre |
| Le-vaisseau-s3-c-lectures-147bis-6f3c91a2 | `diagnostic C` | `682d581bd10770c5fe3a1bbc2aebda43abc90662` | `aadb846b627ae11a3e4c573b33a8e9666f99e0dd` | propre |
| Le-vaisseau-s3-c-lectures-6f3c91a2 | `diagnostic C` | `1ea191eabdcb208abbd70f5221c121f9383f7eae` | `28220f8fd2849c18618ee96ebd479b00091b7dd1` | propre |
| Le-vaisseau-s3-c-monde-146-6f3c91a2 | `diagnostic C` | `ea6dc4a4a49e75b8357d43fd9e38322aa3c9d956` | `5fe980874b7e64a40960436bcace5146d50cd968` | propre |
| Le-vaisseau-s3-c-versions-6f3c91a2 | `codex/s3-playtest-c-versions-6f3c91a2` | `b98fe807f1c6ad7e0be90e15f01d8a8c59ea0cd9` | `22d9583be7b8d10385c23f09c29d3befee86d936` | propre |
| Le-vaisseau-s3-c-versions-s5-6f3c91a2 | `diagnostic C` | `89fd8c3ffcc2536aa984398e730589fd75d0ba61` | `e51147de0f85cd10e1e2bea776b6dd0a36c18c39` | propre |
| Le-vaisseau-s3-c-versions-s57-6f3c91a2 | `diagnostic C` | `8f9abcf24767a88b4c041b1ac71c5644739d7ab0` | `d180207aa6882cb5bcc4d65bed28bf9b7a3aab8b` | propre |
| Le-vaisseau-s3-c1-6f3c91a2 | `diagnostic C` | `c3806e0376a123a651b69544d36039a2707bf7e9` | `2825c911a643b8aecd92ad5a169b4fa401bdab73` | propre |
| Le-vaisseau-s3-c1-complement-6f3c91a2 | `diagnostic C` | `2836d24e197312a2ebd6fae98c9deb78bc7b8575` | `0313647bee39e9a555becf9b302bdeb3eb0edc7a` | propre |
| Le-vaisseau-s3-c1-droits-6f3c91a2 | `diagnostic C` | `1c27dd79f2be02095bfb1e1d41772fa723cdcee7` | `7fcf6d19b6f27bcc701860160d8f1204539cc1ba` | propre |
| Le-vaisseau-s3-combinaison | `recette` | `94b0431d7d1378bf065c8984fef8ee4878075492` | `a9bff7f61478de26dba6b251fe11da1b2d0d1a1a` | propre |
| Le-vaisseau-s3-croise-publie | `recette` | `ee4e1d566b3ac23a2bc5491a6c4ccd0e2826c133` | `875419c4c74ff0c503c2416b3290d5cb84b7dd1b` | propre |
| Le-vaisseau-s3-j353-6f3c91a2 | `codex/s3-j353-savoir-6f3c91a2` | `19d610cae27e25652009916e0bbb2baa02fdb891` | `22d1d9c37940eba1d9a0febe4e73606eba31358b` | propre |
| Le-vaisseau-s3-ow002-durable | `recette` | `9238839ee187acedc651dbe571ddc0ddfeda587d` | `4ce5ad422b0bf5a9d4a712ddb07366e2d88abd8e` | propre |
| Le-vaisseau-s3-ow002-spatial | `codex/s3-ow002-spatial-ci-6f3c91a2` | `5793a7ab6619631cab92b8d6d0563c4c21edd4e0` | `7fbb06a12bac42e07b39133449a08d52bfb183d0` | deux notes de recette |
| Le-vaisseau-s3-ow003 | `recette` | `c1c3533d59eafc13f5c3c8a659f0ba8a4ad11bd3` | `102e3c005df0bc3cebd8379c10a6c7f231a1bb77` | propre |
| Le-vaisseau-s3-ow003-corsaire | `codex/s3-ow003-corsaire-20261231` | `c1c3533d59eafc13f5c3c8a659f0ba8a4ad11bd3` | `102e3c005df0bc3cebd8379c10a6c7f231a1bb77` | test local supplanté |
| Le-vaisseau-s3-ow003-corsaire-s5 | `recette` | `cdbe0538f0322cf08a0850e41fe68b705f444c1d` | `13c93de9e84f47390a55bbf7e84b663554bbbff1` | propre |
| Le-vaisseau-s3-ow003-ow002 | `recette` | `e787dfd4d7cc503382d218709bcd0dad22267417` | `875333f6a54d3d6775cb1c126e514e4288f55e37` | propre |
| Le-vaisseau-s3-ow011-012-139-4e5cf4e9 | `recette` | `4e5cf4e950661e57ddc617b1ac93466dcb94958b` | `8365db2842aa17d16866585fcc7a67722bfb7580` | propre |
| Le-vaisseau-s3-ow011-012-139-8b0d7f50 | `recette` | `8b0d7f505b0d16708ee4e532645390891c9c1f1d` | `df9876106e468d21cf424a25e0ad98bed7eb84c8` | propre |
| Le-vaisseau-s3-ow011-012-15874c5 | `recette` | `15874c537826206e7a826201d44c598503a32c16` | `7cd416b4e8e4bfdbaaeb04ba95341f76023aec6c` | propre |
| Le-vaisseau-s3-ow011-012-5d7c48e | `recette` | `5d7c48e3626071ab71832dd6efa94cc053764f65` | `ecab922a48207d2239eed590aaa030cefc0f26d2` | propre |
| Le-vaisseau-s3-ow011-012-main-064042bc | `recette` | `064042bc1f8351563442fe58009f8cb03ece8259` | `8365db2842aa17d16866585fcc7a67722bfb7580` | propre |
| Le-vaisseau-s3-ow011-012-main-0f7c9cdd | `recette` | `0f7c9cddcd2655be33c30272638dfbc8d58a212c` | `c196a64240e43c7043fea2a69dbf4bb519bd3897` | propre |
| Le-vaisseau-s3-ow011-012-main-8016a4f1 | `recette` | `8016a4f1ef78e1e3d8910ac1d720a1d415481c13` | `ecab922a48207d2239eed590aaa030cefc0f26d2` | propre |
| Le-vaisseau-s3-ow011-012-main-c3681d2b | `recette` | `c3681d2bb558036daeb7ac7582b2f2f769a73aa2` | `ff863e9be7e65c4de999945f908cb7cd8b13d484` | propre |
| Le-vaisseau-s3-ow011-compose | `recette` | `b5b4071aa3d85be1666c4f275fc138810a87e79c` | `0ec3c20ccc362e349b1165866bab824712a430bc` | propre |
| Le-vaisseau-s3-ow011-preuves | `codex/s3-ow011-preuves-6f3c91a2` | `fbd8bbb3b9ab0e1f6bc7e0c0258ae1fefb6dbcae` | `d99e5330f9ea3176c8e10b35ae73c3d9ee1bccf6` | propre |
| Le-vaisseau-s3-ow012-publication | `recette` | `8b14e6f7b7196e9ab34c3609fd07cebd509382f2` | `5b096f382a32fc123d0a544db7531521b3fdc98b` | propre |
| Le-vaisseau-s3-ow012-receptions | `codex/s3-ow012-receptions-6f3c91a2` | `e4800af0293cbdb57461ba94cd7cd0c24b509c75` | `ef0fe9638a73d00ddec650cbfc2ad44bd714d12b` | propre |
| Le-vaisseau-s3-playtest-c-6f3c91a2 | `codex/s3-playtest-c-6f3c91a2` | `5700a52ee2140ffde8293348be3df051b4c1172b` | `2299cb9b7584305a89658b1069a01b14dddee01f` | propre |
| Le-vaisseau-s3-playtest-c-droits-6f3c91a2 | `codex/s3-playtest-c-droits-6f3c91a2` | `f8bb3ed3ba3ae4c0fa460bcbc075249bb2c83810` | `9161526ce04cf43cadb5639def19151dad100783` | propre |
| Le-vaisseau-s3-playtest-c-preuves-6f3c91a2 | `codex/s3-playtest-c-preuves-6f3c91a2` | `ea6dc4a4a49e75b8357d43fd9e38322aa3c9d956` | `5fe980874b7e64a40960436bcace5146d50cd968` | note et deux pilotes |
| Le-vaisseau-s3-recette-integration | `recette` | `768fdcd3dc31fb63edf6a43ed5326b14599abde8` | `a2e38cd0ed56502ba5b3f7719a8370dae50ae769` | propre |
| Le-vaisseau-s3-recette-r94r111 | `recette` | `a94d0093f686f5fe266457cd383b15a8bfbf8957` | `93eb90af9597156f8980c6209db8140b5231cb6d` | propre |
| Le-vaisseau-s3-recette-s0 | `recette` | `98892d294e51ee7be3c6e8f3d79bb9360ae8a7de` | `acfbd04459227a301fe3b213ccb537c742e4e084` | propre |
| Le-vaisseau-s3-validation-croisee | `recette` | `6a4cd4a8d6bd76f853b82e82dc61f9037561fcf3` | `8edabc7629b9f86303d893c9324d48a0ffde23b5` | propre |
