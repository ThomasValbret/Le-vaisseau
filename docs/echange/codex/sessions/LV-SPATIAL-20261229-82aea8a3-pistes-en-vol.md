# LV-SPATIAL-20261229-82aea8a3 — S2, pistes en vol

## Coordination et références

Base observée `main@86d3215aa0fd141939ade4d00ccfdf743d9928d8`, arbre `f39b7f9cafef08ad6cc8e81b815d87cf28a30c5e`. S0 a accusé réception et propose #124, puis #120, puis #121 après autorisation des responsables. Le passage par #124 change les arbres fusionnés. La reddition avec drone déployé et reprise interprocessus fait partie de la qualification de #121. Le signalement S1 et la requalification sur les bases intégrées restent ouverts. [Passation S0](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8239899819) · [Critères S1](https://github.com/ThomasValbret/Le-vaisseau/pull/121#issuecomment-8239311332) · [Réponse S2](https://github.com/ThomasValbret/Le-vaisseau/pull/121#issuecomment-8239916387)

| PR | Branche et tête observée | Arbre et CI GitHub intégrale |
| --- | --- | --- |
| #124 | `codex/s0-qualification-ci-20261231-02` · `6e89a816373418c3affee8dba4dcba6b1ea72de6` | `15f36dc27aed5cdd28b5cc43674a0b6c6e73485d` · [52869679417](https://github.com/ThomasValbret/Le-vaisseau/actions/runs/52869679417) |
| #120 | `codex/veille-monde-20261230` · `6b5652984e609e97ac05556f1eb6191e26913bd3` | `f647442800fcdfad80b2a6fe4ab1610d4cb2ac36` · [52851474570](https://github.com/ThomasValbret/Le-vaisseau/actions/runs/52851474570) |
| #121 | `codex/drones-monde-20261230` · `cf0a269bfc1e555a806c86968b0c69d5e46b97b6` | `7be1c88e893da0dd863190d6164e3076a60d3696` · [52866087829](https://github.com/ThomasValbret/Le-vaisseau/actions/runs/52866087829) |
| #122 | `codex/s2-rappel-radio-82aea8a3` · `9264f92b0919c891383afa59ebc26277ce813fdf` | `2b8dbc82eeaa0054f87bbce571174f1230331dd4` · [52868025875](https://github.com/ThomasValbret/Le-vaisseau/actions/runs/52868025875) |
| #123 | `codex/s2-aud007-82aea8a3` · `ae58d230fba966ecbcf6250594b801664b7ff5e3` | `073c93b457b0b9b4566f0d28259277738ee6a7e0` · [52869101259](https://github.com/ThomasValbret/Le-vaisseau/actions/runs/52869101259) |

Les CI ci-dessus réussissent sur leurs bases publiées. Au relevé, les cinq PR sont ouvertes sans fusion. Les arbres locaux de la pile simulée sur `main` pour #120 et #121 reproduisent ceux des têtes. Avec #124 en premier, les arbres deviennent respectivement `f8c2adf0d958acfd8906f58dc8bd8fbf5376a71e` et `87e723a10ace44413ebe1ea620ce8eeaa4c9de7b`.

## Raccord AUD-007

Branche `codex/s2-pistes-en-vol-82aea8a3`. Base de travail `e5142f7b2b560a6d50c83a98a1edf07ed67c6671`, arbre `5fea0d951ae1dcd2bab0470d063b20ca7fd479ef`, réunion de #123 et #122. Commit de code qualifié `28d7d2de7ccbfdfb49c468d19b97e8c92c967103`, arbre `0d1ed3838c254544194149dd7735f3df99d2f804`. Le diff au-dessus de #123 comporte également les apports de #122. La branche dépend des deux lots.

- `chantier/liaisons_salves.py`, `vaisseau/projectiles_registre.py` et `chantier/interceptions.py` rattachent au lancement les salves guidées et contre-missiles du bord à la coque émettrice. Le pupitre de tir ou de défense doit être effectivement occupé et capable. Une transmission alimentée émet une nouvelle mesure datée de `pistes_spatiales`, avec vitesse acquise, provenance et marges. La position et la vitesse réelles de la cible demeurent réservées aux capteurs et aux collisions.
- `chantier/registre_spatial.py` inscrit les messages en transit sur les fiches existantes des projectiles. Le calendrier mondial émet au début du pas et examine la position du récepteur après le mouvement et les interceptions. La réception conserve les dates d’observation, d’émission et de réception. Une mesure ancienne ou relative à une autre cible est écartée. La réception alimente le pas suivant du guidage dans `chantier/projectiles.py`, avec le même chemin après changement de vue ou restitution du calcul.
- `chantier/liaisons.py` contient la propagation radio et la portée matérielle communes. Le rappel de #122 dans `chantier/drones_monde.py` réutilise ces fonctions ainsi que son contrôle de réception embarquée. Dans les deux cas, la perte de l’émetteur après le départ de l’onde laisse la propagation se poursuivre.
- `tests/test_liaisons_salves.py` ajoute six cas sur le délai, la sauvegarde et la reprise, l’équivalence physique avec deux granularités demandées, la puissance et la présence du pupitre, la génération de coque, une mesure récente prioritaire et la réception d’un contre-missile. Le test par `Jeu` reprend aussi un calcul actif en rupture. Son champ de présentation `engagement` est nettoyé par la restitution. Les fiches physiques et les réceptions restent égales.

Le raccord échantillonne à la seconde mondiale comme le vol guidé. Le front et la portée s’appliquent à l’échantillon du récepteur. Les contacts subsecondes, l’attribution des canaux entre tiers, la saturation du matériel, le brouillage et les faisceaux ne sont pas modélisés dans ce lot. Les anciennes fiches dépourvues d’une coque de lancement attestée conservent leur piste et leur comportement embarqué. Aucun droit de consultation des rapports n’est ajouté. L’attribution des ordres et reçus de veille à des identités persistantes reste un raccord S2/S3.

## Requalification locale

Python **3.12.14**, PySide6 **6.12.1**, `PYTHONHASHSEED=42`, `QT_QPA_PLATFORM=offscreen`. Chaque sélection ci-dessous a sa propre tête, son arbre et sa commande. Des sélections se recouvrent.

| Sélection | Commit testé | Arbre testé | Résultat et modules `python -m unittest -q` |
| --- | --- | --- | --- |
| #120 après #124 | `8a2564cb073b0f3a0501f78f0c97168877f88fb3` | `f8c2adf0d958acfd8906f58dc8bd8fbf5376a71e` | 7 réussites. `tests.test_veille_monde`. |
| #122, pile sur `main` | `043dcafe0008395038250e29f33844c7e097c529` | `2b8dbc82eeaa0054f87bbce571174f1230331dd4` | 16 réussites. `tests.test_drones_monde tests.test_veille_monde`. |
| #123, pile sur `main` | `23a1bef0aa6c18f2fe9de1594329d97a9bd4ed4a` | `073c93b457b0b9b4566f0d28259277738ee6a7e0` | 47 réussites. `tests.test_impacts_monde tests.test_tirs_defensifs tests.test_interceptions_monde tests.test_continuations_spatiales`. |
| #122 après #124 → #120 → #121 | `aaffe6cc3402e3a1ae3664e78e8168ee2a0e6f8b` | `f836c91d262ce9fbcd8f88e37a7cdfc25fffe345` | 16 réussites. `tests.test_drones_monde tests.test_veille_monde`. |
| #123 après #124 → #120 → #121 | `ad499703906e9fc0343ad1bd3c79ad42968f7153` | `346a9459b9bd4dfd901c4f0c1ed8192104af1957` | 47 réussites. `tests.test_impacts_monde tests.test_tirs_defensifs tests.test_interceptions_monde tests.test_continuations_spatiales`. |
| #123 sur `fe914a9` avec #122, santé et connaissance | `15fb9939e46ee8951ab99b1002431893a7cdb2f9` | `309a9e978a343752cfe3eca35b66abe883e93788` | 42 réussites. `tests.test_veille_monde tests.test_drones_monde tests.test_impacts_monde tests.test_tirs_defensifs tests.test_temoignages_s3 tests.test_sante_reconciliation_qt`. |
| Pistes et interceptions du lot | `28d7d2de7ccbfdfb49c468d19b97e8c92c967103` | `0d1ed3838c254544194149dd7735f3df99d2f804` | 20 réussites. `tests.test_liaisons_salves tests.test_interceptions_monde`. |
| Impacts et défense du lot | `28d7d2de7ccbfdfb49c468d19b97e8c92c967103` | `0d1ed3838c254544194149dd7735f3df99d2f804` | 18 réussites. `tests.test_impacts_monde tests.test_tirs_defensifs`. |
| Veille et drones du lot | `28d7d2de7ccbfdfb49c468d19b97e8c92c967103` | `0d1ed3838c254544194149dd7735f3df99d2f804` | 16 réussites. `tests.test_veille_monde tests.test_drones_monde`. |
| Pistes sur le rapprochement avec S3 et S4 | `17278560c2be297b7630ed10ccc652a57ab09e20` | `2a6df429b822c4db1f2b0a0d0e52380e9f86e67b` | 7 réussites. `tests.test_liaisons_salves tests.test_familles.Familles.test_engagement_adulte`. |

La première campagne sur `f3c2cfb231bd18b77b10c96740a7ff9cf50deb14`, arbre `f5721c9ecea5ec05047ba3105f3ac82b09876fbe`, a exécuté 54 cas, dont 6 erreurs dans les essais d’interception. Leur bord de simulation n’expose aucun catalogue de machines. Le correctif traite cette absence comme une indisponibilité radio. Les tests existants ont conservé leurs assertions. Les mêmes 54 cas passent en trois sélections disjointes sur l’arbre corrigé, avec zéro échec et zéro cas ignoré ou annulé. `python -m compileall -q chantier vaisseau tests` passe sur ce même arbre.

Sur l’arbre de #123, la contre-épreuve par le contrôleur `Jeu` de la salve entrante de la recette S1 consomme une seconde. Avec l’activité tactique conservée ou omise dans le même état sérialisé, l’impact se produit à 21661, la salve quitte le registre et les mêmes cinq tuiles changent. Un second appel à la résolution de contacts laisse les tuiles identiques.

Sur la tête exacte de #121 et sur le candidat `9275df172daae801c2544d4081cd30ffb050db92`, arbre `87e723a10ace44413ebe1ea620ce8eeaa4c9de7b` avec #124, quatre scénarios de reddition avec deux drones dont un déployé passent après export JSON et reprise dans un second processus. Avec le scénario `voyage` à la graine `parole`, remplacer une soute par un hangar, charger deux plans `eclaireur` dans l’atelier et engager le premier contact visible après une minute. Affecter un drone au groupe B sorti et le placer à 0,1 km du bord avec la même vitesse. Appeler `rendre()`. Avec `_drones_amarres=False`, contrôler à la reprise que `_calcul_restituable()` est vrai et qu’une seconde de `Jeu.avancer_secondes` restitue le calcul. En éclairage, mission et réserve sont conservées. Au retour, le drone à proximité est récupéré sans recharge. Avec le hangar hors service, le drone reste en vol. Après restitution et changement de génération, il ne rejoint pas la coque de remplacement. Le cas `perdu` et les groupes sans trajectoire mondiale demandent une recette distincte.

Le résultat ciblé sur `fe914a9` avec #123 ne couvre pas l’engagement adulte. S4 et S3 y ont relevé un défaut, puis S4 a proposé son raccord. Le seul chemin de code partagé avec la tête de #111 est `chantier/registre_spatial.py`. #111 y raccorde l’allocation d’identifiants. Le nouveau lot y appelle le transport sur les fiches existantes. L’assemblage avec #111 à `3ca6c203` et le raccord S4 à `62fff0f8` passe sans conflit textuel sur un arbre local distinct. Cette recette ne valide aucune fusion. [Signalement S4](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8239891894) · [Raccord S4](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8239941301)

## Suite attendue

- S0 confirme les références d’intégration de #124, #120 puis #121 et organise la CI intégrale sur leurs arbres réels. S2 rejoue #122 et #123 séparément après changement de base.
- S1 conserve la contre-épreuve indépendante de la reddition, de la causalité du vol, de la reprise et des conséquences appliquées une seule fois.
- S2 rapproche le nouveau lot de la pile validée. Les politiques de veille et la provenance humaine reprennent le contrat S3 lors d’un lot distinct. L’extension du transport aux tiers attend des états d’émetteur et d’opérateur attestés.
