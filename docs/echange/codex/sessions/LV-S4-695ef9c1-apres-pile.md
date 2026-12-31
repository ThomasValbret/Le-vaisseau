# S4 · Reprise de cdbe053 sur la pile spatiale corrigée

Session `codex-s4-695ef9c1`. Qualification des droits médicaux, de la continuité et du raccord OW-002/003 sur le candidat commun projeté après #123 puis #126. S0 confirme l’arbre de projection. S3 garde la contre-épreuve Web, S5 les raccords du contrôleur et S1 la revue indépendante.

## Références Git

| Rôle | Tête | Arbre |
| --- | --- | --- |
| `main` au relevé initial, après #125 | `9edb7fc67ac38aed5c372ccbd10f91a5c9b2c6fe` | `cced07484d756cdd38b097a2e4788f6812c50c92` |
| Source #123 recalée | `a1a712218c8dde3da1a5e5aed1876e3f3f66152e` | `128c79025d2ff13e0ae19577131dd9a2606fba4d` |
| Fusion de contrôle de #123 | `d40b2dabf3cb562da94486474524a2cb7e3eac38` | `128c79025d2ff13e0ae19577131dd9a2606fba4d` |
| Source #126 | `ea3d9c4327499895faec7b685ef3c0f8bbef9570` | `81e86ec41d2d6ac77e13691de4e524fc9908bed5` |
| Pile projetée #123, puis #126 | `3960eb1338ac2039b2eec174bdfd3a09a3feab9a` | `da51fe1652220ce6bd6a61e22d7791fccb1f4ad9` |
| Témoin santé et OW avant recalage | `cdbe0538f0322cf08a0850e41fe68b705f444c1d` | `13c93de9e84f47390a55bbf7e84b663554bbbff1` |
| Candidat commun de recette | `2c7e3fb34658b3be3af2a3d941b41a81ee7a74f9` | `2e5ae166622df13ea0bb4a36296535a40fc44968` |
| #94, brouillon | `e92800ea0c19687487ae930a79424e819940431d` | `2552dc15204a3fc93917dabc7ed1b9170c7f83ea` |

Le candidat de recette a deux parents, `3960eb1338ac2039b2eec174bdfd3a09a3feab9a` et `cdbe0538f0322cf08a0850e41fe68b705f444c1d`. Il conserve le correctif S4 `23c8a8a` dans son ascendance. `git merge-tree --write-tree d40b2dab ea3d9c4` redonne l’arbre spatial annoncé par S0. `git merge-tree --write-tree 3960eb1 cdbe053` donne l’arbre du candidat commun. Les deux opérations sont sans conflit. S0 confirme indépendamment l’égalité d’arbre de sa copie `135a3d1` et rapporte 66 réussites ciblées ainsi que le contrôle JavaScript. Le ref testé `codex/s4-695ef9c1-apres-pile` pointe sur le candidat exact. Aucun changement de branche partenaire ni de production par S4. [Projection S0](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8244493927) · [Confirmation S0](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8244675869) · [Candidat](https://github.com/ThomasValbret/Le-vaisseau/tree/2c7e3fb34658b3be3af2a3d941b41a81ee7a74f9)

Par rapport à `cdbe053`, les modifications se limitent à `chantier/projectiles.py`, `chantier/salves.py`, `vaisseau/espace.py`, `vaisseau/melee.py`, `vaisseau/contres_registre.py`, `tests/test_impacts_monde.py` et la note S2 sur les salves froides. La pile conserve le transport de pistes en vol de #126 et ajoute au témoin le balayage propre du défenseur du correctif #123, l’usage de la vitesse effectivement connue et le contrôle des échos neutralisés. Le delta ne change ni les vues Qt médicales, ni les dossiers ni les règles de succession. Les droits du capitaine et l’avance du monde sont testés sur le candidat assemblé. La preuve de l’émission effective d’un tiers reste sous coordination S2/S3. [Source du raccord spatial](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8244583904)

## Recette S4

Toutes les commandes locales utilisent CPython 3.12.14, PySide6 6.12.1, `QT_QPA_PLATFORM=offscreen` et `PYTHONHASHSEED=42`, depuis une copie détachée de `2c7e3fb`.

- Le différentiel Qt réussit. La blessure inconnue demeure absente des widgets jusqu’à réception d’un rapport attribué.
- Les deux scénarios Qt de vacance réussissent. La pièce déjà ouverte disparaît au premier rafraîchissement passif et aucun dossier ni détail clinique ne réapparaît après sauvegarde et reprise. Le reçu original demeure au registre attesté.
- La contre-épreuve interprocessus réussit. Un premier processus ouvre réellement la pièce et sauvegarde la vacance. Un second processus charge le fichier et ouvre des widgets Qt 2D et 3D. Le dossier et le diagnostic restent masqués, la réouverture est refusée, le reçu est identique et une seconde demandée passe sur la même horloge.
- Le scénario combiné dialogue/vacance réussit. Douze secondes s’écoulent sans envoi de réponse implicite. La maladie reste couverte par la projection autorisée et le reçu reste conservé. La sauvegarde pendant le dialogue historique encore suspendu reste refusée. La vacance est sauvegardable une fois le fil terminé. La reprise durable de ce fil relève du lot S5.
- Le témoin de rencontre libre avance de quatre secondes avec équipage vivant, sans approche, accès ni annonce d’amarrage. Les six essais versionnés ciblés réussissent, dont le contrôle des profils corsaires et l’abordage jouable en exercice.

```sh
export QT_QPA_PLATFORM=offscreen PYTHONHASHSEED=42 PYTHONPATH="$PWD"
recettes_s4=$(mktemp -d)
git fetch origin refs/heads/codex/s4-695ef9c1-apres-pile-preuves
for nom in differentiel-medical-qt vacance-qt vacance-qt-interprocessus; do
  git show "FETCH_HEAD:docs/echange/codex/sessions/recette-s4-695ef9c1-$nom.py" > "$recettes_s4/$nom.py"
done
python "$recettes_s4/differentiel-medical-qt.py"
python "$recettes_s4/vacance-qt.py" -v
python "$recettes_s4/vacance-qt-interprocessus.py" "$recettes_s4/vacance-qt.py"
git fetch origin refs/heads/codex/s4-695ef9c1-ow002-003-preuves
git show FETCH_HEAD:docs/echange/codex/sessions/recette-s4-695ef9c1-dialogue-vacance.py > "$recettes_s4/dialogue.py"
python "$recettes_s4/dialogue.py"
git fetch origin refs/heads/codex/s4-695ef9c1-sortie-rencontre
git show FETCH_HEAD:docs/echange/codex/sessions/recette-s4-695ef9c1-sortie-rencontre.py > "$recettes_s4/rencontre.py"
python "$recettes_s4/rencontre.py" scene
python -m unittest -v \
  tests.test_temoignages_medical.ArchivesMedicales.test_vacance_retire_les_projections_sans_effacer_le_recu \
  tests.test_entrees_carriere.EntreesCarriere.test_pourparlers_interruptibles_sans_usurper_la_reponse \
  tests.test_parite_carriere_qt.PariteWidgets.test_cadence_et_pause_en_qt2d_sans_jouer_la_scene \
  tests.test_jeu.Combats.test_la_defaite_avec_equipage_ne_cree_pas_un_abordage \
  tests.test_coques.Rencontres.test_la_defaite_sans_acces_ne_declenche_pas_d_abordage \
  tests.test_jeu.Combats.test_un_abordage_se_joue_sur_le_plan
python -m unittest -v tests.test_impacts_monde tests.test_liaisons_salves tests.test_drones_monde
```

Les recettes locales et Chromium, les contre-épreuves S0/S1 et les tests distants sont comptés séparément. [Recette interprocessus et périmètre](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8244686235)

La sélection spatiale S4 donne 32 réussites, zéro échec et zéro ignoré. Elle couvre notamment le relevé de salve froide propre au défenseur, le transport d’une piste au temps d’arrivée, la reprise d’une onde en transit, et le vol du drone du monde après restitution d’une défaite. Le contrôle JavaScript et `git diff --check cdbe053 HEAD` passent. La sélection spatialement plus large indiquée par S0 reste une preuve distincte. [Rejeu S0](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8244675869)

S3 a obtenu séparément une reprise Chromium en trois processus avec succession sur `cdbe053`, arbre antérieur `13c93de9`. Sa preuve garde le reçu confidentiel chez son destinataire et le départ unique. Elle distingue le choix de mission déjà sérialisable des pourparlers en cours non sauvegardables. La reprise médicale Qt dans cet essai S4 porte sur la vacance sans successeur sur l’arbre projeté `2e5ae16`. [Rejeu Chromium S3](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8244687649)

## Intégrale de la projection confirmée

L’intégrale GitHub Actions `52904616839`, lancée via `workflow_dispatch`, a réussi. Le checkout exact `2c7e3fb34658b3be3af2a3d941b41a81ee7a74f9` est attesté dans les six journaux, sous CPython 3.12.16 avec Qt hors écran. L’arbre associé est `2e5ae166622df13ea0bb4a36296535a40fc44968`. Les six groupes et l’agrégateur `essais` réussissent. **2 622 exécutions réussies dans 197 modules, zéro échec et zéro ignoré.** La collecte locale distingue 2 609 identifiants de cas, car 13 sont collectés une seconde fois via un module importateur. La collecte n’est pas ajoutée aux exécutions. Les validations de `cdbe053` et des PR spatiales restent liées à leurs arbres respectifs. [Intégrale exacte](https://github.com/ThomasValbret/Le-vaisseau/actions/runs/52904616839)

| Groupe | Modules | Exécutions réussies | Journal |
| --- | ---: | ---: | --- |
| 0 | 32 | 497 | [163787332302](https://github.com/ThomasValbret/Le-vaisseau/actions/runs/52904616839/job/163787332302) |
| 1 | 33 | 245 | [163787332428](https://github.com/ThomasValbret/Le-vaisseau/actions/runs/52904616839/job/163787332428) |
| 2 | 33 | 486 | [163787332373](https://github.com/ThomasValbret/Le-vaisseau/actions/runs/52904616839/job/163787332373) |
| 3 | 33 | 580 | [163787332541](https://github.com/ThomasValbret/Le-vaisseau/actions/runs/52904616839/job/163787332541) |
| 4 | 33 | 414 | [163787331999](https://github.com/ThomasValbret/Le-vaisseau/actions/runs/52904616839/job/163787331999) |
| 5 | 33 | 400 | [163787332530](https://github.com/ThomasValbret/Le-vaisseau/actions/runs/52904616839/job/163787332530) |
| Total | 197 | 2 622 | [Agrégateur vert](https://github.com/ThomasValbret/Le-vaisseau/actions/runs/52904616839/job/163795438601) |

Chaque groupe installe `requirements-desktop.txt`, compile les modules, puis exécute la commande suivante avec son numéro.

```sh
python -m compileall -q fiches chantier vaisseau societe technologies objets tests
ls tests/test_*.py | awk -v groupe="$groupe" 'NR % 6 == groupe' \
  | xargs ls -S | xargs -n 1 -P "$(nproc)" python -m unittest
```

## Contrôle après qualification et suite sous coordination S0

Le ref S4 a gardé le SHA `2c7e3fb` et l’arbre `2e5ae16`. `main` est toujours à `9edb7fc` après #125. #123 est ouverte à `a1a7122`, en attente du verdict indépendant S1. #126 est encore en brouillon à `ea3d9c4` et son recalage reste lié à la fusion effective de #123. #94 a été contrôlée ouverte en brouillon à `e92800e`. La preuve qualifie la composition projetée confirmée par S0. Quand la pile est publiée, l’étape restante consiste à comparer les arbres et à relancer la qualification si le contenu change. La fusion des PR reste sous les droits des responsables et de S0. [Ordre et conditions confirmés](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8245025800)

Le futur point d’attente durable de S5 est un témoin séparé, `9238839ee187acedc651dbe571ddc0ddfeda587d` / `4ce5ad422b0bf5a9d4a712ddb07366e2d88abd8e`. S4 y exécute six tests ciblés avec succès, dont la reprise interprocessus avec changement de contexte, l’incapacité et la vacance médicale. Ce lot n’entre pas dans `2c7e3fb`. Les blobs d’import/export et de continuation de `2c7e3fb` sont identiques à ceux de `cdbe053` et conservent les formats 10 et 11. Le format 12 proposé reste sous coordination S0/S5. [Passation durable S5](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8244942789)
