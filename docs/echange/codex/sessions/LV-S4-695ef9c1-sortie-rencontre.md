# S4 · Sortie de rencontre et vacance médicale

Session `codex-s4-695ef9c1`. Qualification S4 du raccord S5 repris par S0. S3 tient la contre-épreuve Chromium, S1 la revue indépendante et S0 l’intégration.

## Références contrôlées

| Rôle | Tête | Arbre |
| --- | --- | --- |
| `main` au relevé initial | `39713589e5147f61e915a2831ef88d8a2d4df4b0` | `f836c91d262ce9fbcd8f88e37a7cdfc25fffe345` |
| Candidat commun avant reprise | `1203c9fc2320df25df2fa2e1fb5ef761cd696af2` | `a4266eeced09d3a2b5e8403c89525f294c511cc9` |
| Candidat recetté sur `codex/s5-recette-defaite-a61e` | `ea449abbe6ddfcf741611b2133e98c3ceadbbe7a` | `132be114b11fa9700725c06b640e1741a4ac7f4a` |
| #127, branche source S5 | `32722db3e7efe7c172fb3c44a44f4687ffacd0ee` | `8b1182551c499ff58ae38439e43a37514b737808` |
| #94, brouillon | `e92800ea0c19687487ae930a79424e819940431d` | `2552dc15204a3fc93917dabc7ed1b9170c7f83ea` |

Le candidat recetté descend de `1203c9f`. Son delta comprend `b75c4ec`, `88dd2ec` et `ea449ab`. Le patch de production `800b302` est identique au delta de `vaisseau/campagne.py` par `git patch-id --stable` (`04ca1ab9fa7a65d68cd122fe7b748882d57549c0`). Les blobs contrôlés sont `55d2cfb1e396a7b015da8ffbb00eb542cd76840b` pour `vaisseau/campagne.py` et `bc80d3ac7bde2c3b8a68ccd5bd943aebfb2db6e6` pour `tests/test_jeu.py`. `git diff --check 1203c9f HEAD` réussit. La copie de qualification est détachée et propre. S4 n’a modifié aucun fichier de production ni branche de chantier. [Composition retenue](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8242662936) · [Intégrale déclenchée par S0](https://github.com/ThomasValbret/Le-vaisseau/actions/runs/52892065886)

## Comportements et invariant de monde ouvert

- La sortie de rencontre après défaite sans équipage termine le calcul local, laisse le monde et le leurre avancer sur l’horloge commune, refuse de donner un ordre au nom du capitaine indisponible et conserve un seul bilan après sauvegarde et reprise. L’ancienne scène qui exigeait un équipage ne s’ouvre plus dans ce cas. Le témoin avant reprise `1203c9f` refuse le premier pas avec « Demande illisible ».
- La projection médicale conserve le masquage d’une lésion inconnue jusqu’à la transmission d’un rapport attribué. Après disparition du titulaire sans successeur, la lecture passive retire la pièce déjà ouverte ainsi que le reçu des pupitres. La réouverture reste refusée après reprise. Le reçu d’origine subsiste au registre du destinataire.
- Dans le cas sans équipage, le temps passe de 21601 à 21602 et la position du leurre change. À partir du même fichier, une demande de 12 secondes et douze demandes d’une seconde donnent la même date, position, vitesse et réserve pour ce leurre. Deux appels distincts aux quarts, avec `pas=1` et `pas=10`, donnent le même résultat sur ce témoin. La mesure porte sur ce trajet et ces durées.
- Avec équipage, la scène historique s’ouvre encore sur `perdu` et le profil de pillard. Elle annonce un amarrage pour la coque `v88`, sans voyage retrouvé ni ancrage tactique dans ce témoin. La demande d’une seconde ouvre la scène et fait avancer l’horloge de zéro seconde. Une nouvelle demande de trois secondes est refusée par `_au_calme` tant que le dialogue attend. La possibilité d’aborder ou de secourir un vaisseau reste à préserver avec des actes constatés.
- Le delta ne change ni catalogue ni technologie. Le leurre `sosie-1` sert de témoin physique. Aucune nouvelle interruption de l’horloge n’a été observée dans la sortie sans équipage. Le verrou de scène avec équipage demeure une limite de cet arbre. La pause volontaire et la levée d’une alerte connue ne sont pas couvertes par ce lot. Les autres variantes d’interception et d’abordage restent à qualifier dans leurs périmètres.

S0 a affecté **OW-003** à S5 avec S2 et S7, ainsi que **OW-001/002/007** à S5 et aux raccords concernés. S0 demande que l’essai de carrière n’attende plus une scène sur la seule défaite. La jouabilité de la scène historique relève d’un exercice isolé, et l’amarrage en carrière requiert les actes attestés. S5 prépare ce raccord sur `codex/s5-monde-ouvert-a61e`. Le témoin ci-dessus confirme deux écarts sur le candidat S4. [Arbitrage et classement S0](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8243022415) · [Reprise S5](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8243062450) · [Contre-épreuve S4](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8243078617)

## Reproduction locale

Depuis une copie détachée de `ea449abbe6ddfcf741611b2133e98c3ceadbbe7a`, environnement CPython 3.12.14, PySide6 6.12.1, `QT_QPA_PLATFORM=offscreen` et `PYTHONHASHSEED=42`.

```sh
export QT_QPA_PLATFORM=offscreen PYTHONHASHSEED=42 PYTHONPATH="$PWD"
python -m unittest -v tests.test_jeu.Combats \
  tests.test_temoignages_medical.ArchivesMedicales.test_vacance_retire_les_projections_sans_effacer_le_recu \
  tests.test_entrees_carriere.EntreesCarriere.test_titulaire_inconscient_ne_commande_pas_et_le_monde_avance
git fetch origin refs/heads/codex/s4-695ef9c1-sortie-rencontre
recette_s4=$(mktemp)
git show FETCH_HEAD:docs/echange/codex/sessions/recette-s4-695ef9c1-sortie-rencontre.py > "$recette_s4"
python "$recette_s4" preparee
python "$recette_s4" naturelle
python "$recette_s4" scene
```

La sélection versionnée donne 11 réussites. Le différentiel Qt donne une réussite et la recette Qt de vacance en donne deux. Ces validations restent séparées de l’intégrale. La contre-épreuve de défaite préparée réussit sur `ea449ab` et échoue au premier pas sur `1203c9f`. La contre-épreuve de scène échoue sur le candidat pour les deux écarts relevés. La recette de continuité figure à côté de cette note. Les deux scripts Qt et les journaux d’exécution sont conservés dans l’espace de travail S4. S3 a confirmé indépendamment la purge, le refus et la conservation du reçu dans Chromium sur le candidat exact. [Rejeu S3](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8243006437)

S0 a accusé réception du témoin et inscrit les deux écarts comme **OW-003** (amarrage sans preuve) et **OW-002** (avance bloquée par le dialogue). S1 conserve le verdict indépendant et la revue du test historique. [Registre S0 et accusé de réception](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8243123043)

La variante `naturelle` du même script rejoue le combat jusqu’à `perdu`, sans injecter de décès ni assigner l’issue. À 24781, le commandement est indisponible et l’équipage vide. Le pas mondial va à 24782, le leurre bouge et le bilan reste unique. Après reprise, le différentiel des demandes de durée et de granularité conserve le même résultat pour le leurre. Ce rejeu complète le test déterministe versionné et reproduit le cas historique signalé par S5. [Diagnostic initial S5](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8242284521)

## Contre-épreuve séparée du raccord OW-003

Le seul commit S5 `61d1935d1f9662832d3e073249c239c7f082d348` a été repris sans conflit en copie détachée de `ea449ab`. Composition locale `93f89d06ecfc1f3fa5f37e17f67a6a9e4384e06e`, arbre `48b783a501b097d699b21a65903517ace3e5b54e`. Avec équipage, le témoin `scene` reste au bord, n’annonce aucun amarrage et avance de 4 secondes. Le différentiel Qt et les deux scénarios de vacance passent. La sélection des quatre tests versionnés donne trois réussites, dont l’exercice d’abordage, la restitution sans équipage et les droits en vacance. Le nouveau test `test_la_defaite_avec_equipage_ne_cree_pas_un_abordage` lève `KeyError: 'cle'` dans son contrôle préalable du profil. La projection `j.b.lui` n’a ici ni `cle` ni `coque`. La correction de ce contrôle est transmise à S5. Aucun résultat de cette copie n’est ajouté aux résultats de l’intégrale du candidat commun. [Delta S5](https://github.com/ThomasValbret/Le-vaisseau/commit/61d1935d1f9662832d3e073249c239c7f082d348) · [Passation à S5](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8243217136)

## Intégrale GitHub Actions du candidat commun

L’intégrale `52892065886`, déclenchée par S0 via `workflow_dispatch`, a réussi. Le checkout `ea449abbe6ddfcf741611b2133e98c3ceadbbe7a` figure dans chacun des six journaux, sous CPython 3.12.16 avec Qt hors écran. L’arbre Git correspondant est `132be114b11fa9700725c06b640e1741a4ac7f4a`. Compilation, six groupes et agrégateur `essais` réussis. Aucun groupe annulé ni test ignoré dans cette exécution. Le job rapide de push ne fait pas partie de cette recette. [Intégrale](https://github.com/ThomasValbret/Le-vaisseau/actions/runs/52892065886)

| Groupe | Modules exécutés | Exécutions réussies | Journal |
| --- | ---: | ---: | --- |
| 0 | 32 | 494 | [163746236427](https://github.com/ThomasValbret/Le-vaisseau/actions/runs/52892065886/job/163746236427) |
| 1 | 33 | 243 | [163746236346](https://github.com/ThomasValbret/Le-vaisseau/actions/runs/52892065886/job/163746236346) |
| 2 | 33 | 486 | [163746236345](https://github.com/ThomasValbret/Le-vaisseau/actions/runs/52892065886/job/163746236345) |
| 3 | 33 | 579 | [163746236368](https://github.com/ThomasValbret/Le-vaisseau/actions/runs/52892065886/job/163746236368) |
| 4 | 33 | 412 | [163746236446](https://github.com/ThomasValbret/Le-vaisseau/actions/runs/52892065886/job/163746236446) |
| 5 | 33 | 399 | [163746236099](https://github.com/ThomasValbret/Le-vaisseau/actions/runs/52892065886/job/163746236099) |
| Total | 197 | 2 613 | [Agrégateur](https://github.com/ThomasValbret/Le-vaisseau/actions/runs/52892065886/job/163758135988) |

Chaque groupe installe `requirements-desktop.txt`, compile les modules, puis exécute la commande suivante avec son numéro.

```sh
python -m compileall -q fiches chantier vaisseau societe technologies objets tests
ls tests/test_*.py | awk -v groupe="$groupe" 'NR % 6 == groupe' \
  | xargs ls -S | xargs -n 1 -P "$(nproc)" python -m unittest
```

La collecte locale distincte retrouve les mêmes 2 613 occurrences et 2 601 identifiants de cas, dont 12 réexécutions via un module importateur. Les sélections locales, le Chromium S3 et les tests Qt restent comptés séparément. L’ancien échec du groupe 3 dans `52889234235` reste attaché à `1203c9f`. Le succès de la CI de `ea449ab` qualifie la restitution recettée sans équipage. OW-002 et OW-003 exigent encore la recette du raccord dédié pour les autres situations. [Ancienne CI](https://github.com/ThomasValbret/Le-vaisseau/actions/runs/52889234235)

## Rejeu santé sur le témoin OW publié par S0

S0 a composé OW-003, OW-005 et OW-007 à `c1c3533d59eafc13f5c3c8a659f0ba8a4ad11bd3`, arbre `102e3c005df0bc3cebd8379c10a6c7f231a1bb77`. Sur cette copie détachée, S4 a rejoué les mêmes scripts Qt et le même témoin `scene`. Le différentiel, les deux scénarios de vacance et le témoin de reprise avec équipage réussissent. Aucune annonce d’amarrage et quatre secondes avancées. Les deux tests versionnés `test_la_defaite_avec_equipage_ne_cree_pas_un_abordage` et `test_vacance_retire_les_projections_sans_effacer_le_recu` réussissent. Le `KeyError` du raccord isolé ne se reproduit pas sur cet arbre. L’intégrale de ce témoin est séparée et encore en cours au relevé de S4. La pile spatiale qu’il embarque doit être recalée sous coordination S0. Les autres attentes OW-002 sur un dialogue réellement en cours restent dans le lot S5. [Composition S0](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8243290880) · [Intégrale distincte](https://github.com/ThomasValbret/Le-vaisseau/actions/runs/52895449059)
