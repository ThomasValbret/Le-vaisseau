# LV-S4-695ef9c1-BIO · Reprise et confidentialité après #145

Contrôles locaux du 1er janvier 2027 UTC avant désignation par S0. Cette branche de preuves apporte cette note et un script externe. Elle ne modifie aucun comportement du jeu, objet, technologie, condition de pause ou contrat. #94 reste ouverte en brouillon. Voir #7, commentaires 8293414458 et 8293481940.

## Compositions vérifiées

- Socle #145 `a3cfdc9cd472c6d36001fe1b3d4f3ab8241e5352` / `67bfa43bd3cea754b808c3efbbd35207f039569f`.
- K #144 `ff4d86745329964912e77bc69005d5565872b224` inclus dans la base commune `c4ec77f1073dbd01e0f3f16a88b4a9544d674f52`. S3 `604be589f60fd78d118dd59556521106c9d62fcd` et S4 `856f000b5333d1c6a17f147d797b7c089323c555` donnent l’arbre `aa0fb4112d009bef2eef15cfbfcc266c0821c932` avant recalage.
- B1 seul, parents socle et `0adbc05e393ba2253813bb45d04cbbacf1db9224`, commit local `d622097bf0bd7026cb88bd8dfef1d4f8e836e183` / arbre `0ad8a78951a108fad68cb682709ba5be89010c28`. **55 sur 55** en 141,289 s.
- Contre-épreuve séparée avec H1 S7 `d9b44729f211ea9244b93d50b1d781e5c0d21c4b`. Parents socle et `0a8e8e9aac956484f9a16f16d827141a1735a77e`, commit local `c36bb81140169b5b68ac916bb8e4c97be0063ca9` / arbre `4ce16d85e972d7a7733588c066f86053fe862ee7`. **70 sur 70** en 230,077 s.
- Recomposition avec `git merge-tree --write-tree` puis `git commit-tree` dans l’ordre des parents indiqué. Les commits locaux ne sont pas publiés. Leurs arbres sont reproductibles. Delta binaire inchangé au passage de #141 à #145. Contrôles en copies détachées propres avant et après. Les sélections se recouvrent, aucun échec, aucune erreur, omission ou annulation dans ces deux commandes unittest. Les scripts sont comptés séparément.

## Reproduction

Depuis la racine testée, extraire les scripts hors du dépôt. Définir PREUVES avec le SHA de cette note ou le nom de sa branche `codex/s4-695ef9c1-biographies-preuves`. CPython 3.12.14, assertions actives.

```bash
export PYTHONPATH=$PWD PYTHONHASHSEED=42 QT_QPA_PLATFORM=offscreen PYTHONDONTWRITEBYTECODE=1
py=/workspace/.venv-vaisseau/bin/python
"$py" -V
git status -sb
git show -s --format='%H %T %P'
# B1
"$py" -m unittest -v tests.test_parcours_familiaux tests.test_biographies tests.test_histoires_carriere tests.test_temoignages_biographies_identites tests.test_temoignages_connaissances tests.test_temoignages_medical tests.test_temoignages_mensonges tests.test_passes.Vies.test_une_promesse_tenue_ou_trahie tests.test_continuations_spatiales.Continuations.test_poursuite_ancree_au_dela_de_30000_km tests.test_temoignages_confidences tests.test_temoignages_consultation
# Contrôle supplémentaire avec H1 uniquement
"$py" -m unittest -v tests.test_parcours_familiaux tests.test_biographies tests.test_histoires_carriere tests.test_temoignages_biographies_identites tests.test_temoignages_connaissances tests.test_temoignages_medical tests.test_temoignages_mensonges tests.test_histoire_locale tests.test_passes.Vies.test_une_promesse_tenue_ou_trahie tests.test_continuations_spatiales.Continuations.test_poursuite_ancree_au_dela_de_30000_km tests.test_temoignages_confidences tests.test_temoignages_consultation tests.test_stabilisation_quai
d=$(mktemp -d)
p=docs/echange/codex/sessions
for t in famille portraits quarts; do
  git show "3ab1d34fd472973fb7443329dd5dac837065ebe0:$p/LV-TEMOIGNAGES-20261229-6f3c91a2-BIO-$t.py" > "$d/s3-$t.py"
done
for t in courrier portraits; do
  git show "a198fbf4fcff0f220947f5d4a346ae94873a3d2b:$p/LV-S4-695ef9c1-BIO-$t.py" > "$d/s4-$t.py"
done
git show "$PREUVES:$p/LV-S4-695ef9c1-BIO-reprise.py" > "$d/LV-S4-695ef9c1-BIO-reprise.py"
"$py" -u "$d/s3-famille.py"
"$py" -u "$d/s4-courrier.py"
"$py" -u "$d/s3-portraits.py"
"$py" -u "$d/s4-portraits.py" --exiger-evolution
"$py" -u "$d/LV-S4-695ef9c1-BIO-reprise.py"
# H1 uniquement
"$py" -u "$d/s3-portraits.py" --s7
# Échec conservé sur les deux arbres
"$py" -u "$d/s3-quarts.py"
git status -sb
git show -s --format='%H %T %P'
```

## Résultats des recettes

Sur chacun des deux arbres, famille, courrier, portraits S3 et portraits S4 avec évolution réussissent. Oumar n’obtient aucun titre de vol à 19 ou 24 ans par sa seule affectation. Un cours terminé conserve le titre personnel à la reprise. La naissance ne vaut pas remise du courrier. Les lectures distinctes de Pavel et Lin sur `monde:3` restent inconnues du capitaine. Avec H1, le parcours supplémentaire de Maud sur `monde:95` réussit aussi.

Le script de reprise réussit ses cinq étapes dans cinq processus par arbre. Graine 10, confidence de Lin `parcours:personne-10:5`. L’observation par un tiers ne crée pas de pièce reçue. Après entretien, le texte reçu reste celui de l’entretien malgré une modification cachée. Chaque branche repart du même JSON. La relève par Tomas et la vacance en vol sans survivant ferment les archives déjà ouvertes et purgent la console. L’ancienne pièce reste conservée pour son destinataire, sans transfert au successeur, y compris après un second chargement. Les lectures contrôlées ne font pas avancer l’horloge.

Limites du montage. Une première relève forcée avec le seul appel à `succeder` laissait l’ancien effectif dans les quarts et provoquait `KeyError: Nils Silva` lors de la projection. Le script synchronise explicitement l’effectif après intervention sur la carrière. Il vérifie le terminal, la projection hybride et le contrôleur Web, sans interaction graphique ni preuve du déclenchement naturel de la relève. La vacance vérifie aussi le refus d'une demande d’archive.

**Réserve maintenue** sur les deux arbres. Le script de quarts échoue à l’égalité des dates de réception de Maud. De 194400 à 195300 s, pas 1 donne 195240 s et pas 5 donne 195000 s, avec ou sans reprise à +1 s. Une seule réception par essai. S0 suit la marche et la datation avec S2 et S3. Cette différence de 240 s subsiste sans H1.

S0 doit désigner le candidat et son intégrale unique. L’intégrale de #145 et les pushes rapides ne qualifient pas les biographies. S1 garde l’avis indépendant. S3 suit les acquisitions et S5 les vues clientes. H1 reste séparé chez S7. Rejouer ces contrôles sur la référence retenue, vérifier le checkout et les journaux des six groupes ainsi que l’agrégateur avant tout verdict.
