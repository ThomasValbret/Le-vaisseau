# S3 — Historique des rapports médicaux reçus

Session `LV-TEMOIGNAGES-20261229-6f3c91a2 / S3-20261231-ARCHMED`. Travail sur `codex/s3-archives-medicales-20261231`, issue du brouillon #111. La projection est préparée pour reprise par S0. S4 a confirmé que le reçu transmis demeure la source du contenu. S5 est destinataire de la recette de parité et de relève. [Ouverture de coordination](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8240298072) · [Retour S4](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8240316324)

## Références

| Référence | Commit | Arbre |
| --- | --- | --- |
| `main` observé après #124 | `8b3414bae95781a500b292ffc127ee5bbb45325f` | `15f36dc27aed5cdd28b5cc43674a0b6c6e73485d` |
| #111, base du lot | `3ca6c203a39c1be93af411f29471955213a3c5ea` | `45da0fce337a5dddedd1a6f1709f3d29096e139b` |
| #94 présente dans le candidat S0 | `e92800ea0c19687487ae930a79424e819940431d` | `2552dc15204a3fc93917dabc7ed1b9170c7f83ea` |
| Raccord d’engagement et de réception S4 | `62fff0f8d701e80d9ffb81583f49c16ae19a5a1c` | `a6f93543c669d7e82fa3ae3e7526b41e5b5cc37b` |
| Candidat corrigé de la recette précédente | `a94d0093f686f5fe266457cd383b15a8bfbf8957` | `93eb90af9597156f8980c6209db8140b5231cb6d` |
| Code et essais du lot | `2944e151be59491b962dde195cfb7e079a451c07` | `37a317d9d26bbd32e66bf1d3a7c8134784665b3e` |
| Composition locale avec `main` observé et le lot | `bfd0c6bf91b18780be51d8dfd7727b64f1686753` | `9ee57b9b3865065c615fb0747a2d5ca08f9c51e5` |

## Contrats

- `chantier/temoignages.py` ajoute la catégorie « Rapports médicaux reçus » à `archives`. L’index et le détail utilisent `rapports_recus(c, "medical")`, filtré par l’identité persistante du destinataire. Une version garde la source, le canal, la date, sa précision, la provenance disponible et le contenu du relevé. La lecture exploite exclusivement l’instantané archivé.
- `vaisseau/jeu.py` expose la même lecture au terminal par `archives medical [N]`. Les clients Web et Qt 2D lisent la catégorie distribuée par la passerelle. La demande d’un nouveau rapport continue de passer par `medical`. La présence du dossier dans l’interface 3D autonome et la qualification indépendante des clients restent à examiner avec S5.
- `tests/test_temoignages_medical.py` couvre la lecture des versions successives et le refus d’un accès au seul nom, la précision à la minute et la relève entre deux reprises de sauvegarde. La version d’un successeur commence avec ses propres reçus. La lecture ne verse aucune réception.
- La production de reçus médicaux réels dans le registre dépend du raccord S4. La projection fonctionne en lecture seule. La comparaison et la convocation d’un auteur restent hors de ce dossier. Le rattachement de la veille conserve son propre suivi avec S2.

## Recette

Environnement CPython 3.12.14, PySide6 6.12.1 et `QT_QPA_PLATFORM=offscreen`.

```sh
python -m unittest -v tests.test_temoignages_medical
# Sur la composition locale avec S4
python -m unittest -v tests.test_temoignages_medical tests.test_temoignages_consultation \
  tests.test_sante_reconciliation_s3 tests.test_sante_reconciliation \
  tests.test_sante_reconciliation_qt tests.test_familles
```

- Quatre essais versionnés réussis sur `2944e15` en 46,473 s. Sur l’arbre composé `9ee57b9`, 30 essais versionnés réussis en 95,661 s. La première exécution de la composition précédente avait relevé une fixture incomplète pour la vue S4 (`source` absente). Le montage complet a été corrigé et les essais rejoués sur la composition finale.
- Deux essais supplémentaires réussis sur `9ee57b9` en 36,989 s. La passerelle locale exerce `POST /commande` pour `medical` puis `archives`, recharge la sauvegarde par `partie reprendre` et vérifie l’index du successeur. Le parcours Qt 2D ouvre Rapports, sélectionne « Rapports médicaux reçus », lit une pièce et vérifie la disparition de son texte après la relève.
- Les campagnes finales comptent zéro échec et zéro essai ignoré. Les quatre nouveaux essais ont été rejoués sur les deux arbres. La recette ne couvre pas un navigateur complet ni la CI intégrale du candidat. S0 garde le choix de l’arbre d’intégration. S1 garde sa qualification indépendante. La tête du brouillon #111 reste `3ca6c203`.
