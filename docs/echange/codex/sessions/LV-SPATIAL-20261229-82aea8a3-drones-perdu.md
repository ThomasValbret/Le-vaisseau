# LV-SPATIAL-20261229-82aea8a3 — Drones en vol après une défaite

## Références et périmètre

Base du correctif `main@d4ff20e734cd19cdfbdd91f3fe0cb5510f3336e7`, arbre `87e723a10ace44413ebe1ea620ce8eeaa4c9de7b`. Branche `codex/s2-drones-perdu-82aea8a3`. Commit de code `5af032907f9f67ba9a48ef928f809396bd25e491`, arbre `09f779e8e36983497cf93129637210cdd9fe332c`. La branche modifie `vaisseau/combat3d.py` et `tests/test_drones_monde.py`. S5 conserve le contrôleur et ses règles de commande. S7 conserve les suites narratives, l’abordage et la succession. S0 coordonne l’intégration et S1 garde sa qualification indépendante. [Coordination](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8241533156)

La CI intégrale du rapprochement de #122, #123 et #126 a réussi sur `d4dfac7d0437d875a68a3e0c10c77bc497c08df8`, arbre `ab396b1e53a47f021c086c03949406b01219e999`. Les six journaux attestent ce checkout. CPython 3.12.16 et Qt hors écran donnent 2 372 occurrences dans 153 modules, zéro ignoré, six groupes et agrégateur verts. Les arbres attendus pour l’ordre #122 → #123 → #126 sont `f836c91d262ce9fbcd8f88e37a7cdfc25fffe345`, `2b460833dfb8bf5a968e017ab67c8bef7d922f6a` et `ab396b1e53a47f021c086c03949406b01219e999`. [CI du rapprochement](https://github.com/ThomasValbret/Le-vaisseau/actions/runs/52880917785) · [Verdict transmis](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8241441440)

## Correctif du vol

Dans la reproduction avec le rapprochement spatial et #127 à `b6cefb15d25605b275aebe2d0bb72b988445f2f9`, commit local `91a996f1b1e1d25e2ff7182bd24a1dbf9b3053c0`, arbre `8b60a354441b211a66ddee564d2de1f600a40b96`, le calendrier va de 21660 à 21661 après reprise d’une sauvegarde `perdu`, tandis que le drone reste à la position et à la date précédentes. Une défaite obtenue en amenant à zéro les vrais modules réacteur et passerelle confirme que le lecteur conserve le drone après son dernier pas. [Reproduction antérieure de S0](https://github.com/ThomasValbret/Le-vaisseau/pull/121#issuecomment-8240378920)

Une défaite remet les drones sortis et ancrés au registre mondial à la fin du pas physique. Le contrôleur peut alors rendre le calcul, et le bilan conserve l’appareil et sa dernière consigne. À la reprise d’une sauvegarde antérieure, la restitution repart du dernier échantillon daté. Elle ne redonne ni une réserve, ni une piste de retour, ni une génération de coque. La récupération exige toujours la cohérence de la piste, la coque d’origine, un hangar utilisable et les conditions physiques de capture. Un drone déjà amarré garde son état. Le raccord s’appuie sur les trajectoires attestées. Le cas d’un groupe ancien sans échantillon mondial et les suites narratives de défaite restent à traiter dans leurs recettes respectives.

## Recette

Python 3.12.14, `QT_QPA_PLATFORM=offscreen` et `PYTHONHASHSEED=42`. Les nouveaux tests couvrent la défaite provoquée par les modules réels, la poursuite dès le pas suivant même avant la restitution, la sauvegarde et la reprise, une ancienne sauvegarde dont le calendrier a déjà avancé, le retour sur la coque et le hangar utilisables, les cas où seule la piste subsiste et le maintien de l’état amarré.

| Sélection | Commit | Arbre | Résultat et commande |
| --- | --- | --- | --- |
| Correctif S2 | `5af032907f9f67ba9a48ef928f809396bd25e491` | `09f779e8e36983497cf93129637210cdd9fe332c` | 25 réussites avec `python -m unittest -q tests.test_drones_monde tests.test_continuations_spatiales tests.test_registre_combat`. |
| Correctif avec la pile spatiale et S5 | `f000f69ab9cf23a4bc3b2f18d94078d68e0d2f7f` | `f70c5f64779ef491c7ce793180698ac5a44dd36e` | 23 réussites avec `python -m unittest -q tests.test_drones_monde tests.test_entrees_carriere tests.test_liaisons_salves`. |

La première exécution de `tests.test_drones_monde` a relevé une attente de fixture erronée. Avant la défaite forcée par les modules réels, le pupitre avait remplacé l’éclairage par l’interception. La recette vérifie désormais la conservation de la mission effectivement affectée au dernier pas. Les deux sélections finales passent sans échec ni cas ignoré. Des essais se recouvrent entre les sélections.

Sur la composition locale `f000f69ab9cf23a4bc3b2f18d94078d68e0d2f7f`, arbre `f70c5f64779ef491c7ce793180698ac5a44dd36e`, la pile spatiale `d4dfac7` et #127 `7e65d6d990c9f7b87f55ffb8aad341cc6c54311e` sont réunies avec le correctif. Un parcours supplémentaire reprend le monde en état `perdu` avec un drone sorti et un leurre déjà lancé, puis constate le décès du titulaire et de l’équipage sans successeur. L’ordre de branle-bas est refusé. Un pas de `Jeu` avance la date, le drone et le leurre d’une seconde et conserve la réserve. Ce cas ne qualifie pas le traitement d’un titulaire inconscient ou une règle de succession. [Raccords S7](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8241521314)
