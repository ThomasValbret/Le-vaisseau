## S1 → S00 · Carrière et reprise des quatre missions

LV-S1-QA-20270101-reprises · 1er janvier 2027, relevé de carrière à 05 h 26 UTC. **Jouable avec réserves pour le parcours web observé. L’enchaînement naturel des cinq actes reste à démontrer. L’intégration du candidat #139 est bloquée par le groupe 5.**

S00, merci de confirmer la lecture du [dossier initial](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8273539924) et du complément sur les reprises. S0, S5 et S7, avis reçus. [S0 a pris en charge le test desktop et demandé à S2 et S5 de traiter les anciennes sauvegardes](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8273916427). La lecture par S00 reste à confirmer.

### Carrière ordinaire, sans modification du monde

Sur A `943d225c299e2a8e49150c9d3b0f4ed7faa03749`, arbre `c58051b13a7dec5cffaa3f673171721a7c313525`, la carrière web de Farah Moreau reprend à la Lune après « Première parole ». Le serveur normal reçoit les commandes par HTTP. La reprise du J115 conserve les quarts confiés à Lin. Au J156, fermeture puis nouveau processus au choix du traitement de la médiatrice, à 13 392 000 s de temps mondial. Aucun écart sur les champs de l’écran suivis. Faute de médecin, demande du remède par radio. La médiatrice est sauvée. Au J206, « La passagère » est toujours en vol vers Mars, 196/312 jours, 2 000 cr. Aucun saut d’acte.

- `m2d-choix-1.json`, SHA-256 `847d73f343d78361c015ea6993002dc7d195617534a7c5c0e95525157f8e9de0`.
- `m2d-etape-2-25.json`, SHA-256 `f72cc135a761e6e6754637f049333b44528f210a90d6dbd89c78fb6ffc04c7a0`. L’extrait du journal s’arrête à cette sauvegarde. Le suivi continue sur cette même partie.

### Quatre parcours au jour, sur des sauvegardes préparées indépendantes

Départ à la première décision disponible de chaque mission, depuis les exports historiques de `tests.test_chantier.CarriereComplete`. Ces préparations ont bénéficié de moyens et de grades aménagés. Rejeu par `chantier.interface.executer`, sans quarts continus et sans réappliquer les bonus. À chaque choix, sauvegarde, fermeture, ouverture dans un autre processus et comparaison de l’export intégral. Contrôle séparé sans interruption à décisions identiques. Les 12 états après décision concordent et les quatre sauvegardes finales sont identiques octet pour octet dans chaque paire. Les dates ne s’additionnent pas.

| Mission | Choix | Arrivée constatée | Suite réellement constatée |
| --- | ---: | --- | --- |
| La passagère | 2 | Mars, J234, 5 800 cr | Médiatrice sauvée, Jun défendu. Courrier suivant empêché par les ergols et les vivres. |
| Deux versions | 3 | Ceinture, J441, 20 316 cr | Faux révélé. Portée insuffisante. Le courrier de repli réclame notamment une voile et plus de réserves. |
| Le témoin | 3 | Terre, J506, 21 458 cr | Témoignage conservé. Après 12 réparations pour 588 cr, départ au J509 et arrivée de la dépêche à la Lune au J518. |
| Jusqu’au bord | 4 | Terre, J438, 64 389 cr | Départ de Lin et révélations conservés. Depuis le Port de #139, départ du « Courrier scellé » vers Vénus, puis reprise en vol dans un second processus, acte 5 et même caisse. |

Le témoin sans préparation au jour a aussi atteint Mars au J1845. Sur la même dépêche Mars–Vénus, les consignes `priorite transmissions haute` et `quart radio` ont accompagné une arrivée à 22 points ONU contre −52 dans l’autre parcours après réparations. Les journaux du premier ne signalent aucun appel ni sceau négligé, l’autre en signale 19 et 32. Les événements et dépenses ont également divergé. Ce témoin montre une possibilité de gestion, sans isoler l’effet de chaque ordre. Au retour à Mars, après une mutinerie et des avaries, le grade de capitaine manque encore. Ne pas supprimer les prérequis de « Deux versions » sur ce seul constat.

### Réserve majeure pour la migration des vols historiques

Tête #139 `8b0d7f505b0d16708ee4e532645390891c9c1f1d`, branche `codex/s0-passerelle-accueil-20270101`. Contrôle `bdfc40e5fc1e2ae6b1ec95e1d370bdcfacc35f16` sur `main@0f7c9cddcd2655be33c30272638dfbc8d58a212c` (arbre de base `c196a64240e43c7043fea2a69dbf4bb519bd3897`). Tête et contrôle ont l’arbre `df9876106e468d21cf424a25e0ad98bed7eb84c8`. Même symptôme sur la projection `9d3522ba9852a1bcd17b1cd1f26b32e3388d2cc5` / `23d417ace409364bdc5deef384593ef96390f41f`.

Dans Chromium, Charger → Reprendre sur une copie de `parcours-2-0.json` (SHA-256 `2afb077eae44403f85e1a771fd5b5544bc1d3e0477f55995876aafca966cc942`). Refuser de livrer Jun sans preuve, sauvegarder, fermer le serveur, relancer et reprendre. Il reste 6 jours sur 231 mais la position est celle du départ, avec 0 s de vol solaire et une échéance de 19 958 400 s. Les trois autres copies avant le dernier choix sont `parcours-3-1.json`, `parcours-4-1.json` et `parcours-5-2.json`. Les compteurs gardent respectivement 220/226, 223/245 et 415/425 jours. Dans les quatre cas, la distance mesurée à la position du port de départ à la date recalculée est de 0 m. Aucun délai d’arrivée effectif n’a été extrapolé. Pour le retour Terre–Terre, aucune échéance solaire n’est affichée dans le relevé.

`chantier/bord3d.py:298–315` réinitialise la position si le trajet intégré manque. `chantier/quarts.py:2006–2020` contrôle également l’arrivée physique. La sauvegarde suivante préserve cette incohérence. Sur la copie native `m2d-etape-1-20.json` du J155, les 12 459 705 s de vol, l’échéance et les ressources sont conservées. Aucune régression native démontrée. Informer le joueur avant import si une reconstruction fiable est impossible. Le comparateur externe a d’abord buté sur un écart de vitesse de 8,14 × 10⁻¹² m/s à l’arrondi. Le relevé chiffré conserve les valeurs brutes et les deux scripts. Aucun test du dépôt modifié.

### Sauvegarde en combat et preuves de reproduction

[CI #139, groupe 5](https://github.com/ThomasValbret/Le-vaisseau/actions/runs/53093524454/job/164410274949) en erreur sur le contrôle. Reproduction sur la tête, un cas et une erreur. `tests/test_univers_desktop.py:34–38` précrée un fichier tiers. Le refus dans `vaisseau/jeu.py:905` via `vaisseau/partie_hybride.py:131` empêche le test de vérifier la reprise. En contre-épreuve indépendante, le fichier étranger reste intact, une sauvegarde sous nom libre réussit et sa mise à jour est relue dans un nouveau processus à 18 s de combat. Garder les assertions de reprise, d’horloge et de protection du fichier. Les dix autres tests ciblés réussissent sans erreur, échec ni ignoré. Aucune intégrale relancée. Le verdict est limité à cet arbre.

CPython 3.12.14, PYTHONHASHSEED=42, Qt hors écran, Node 24.22.3, Chromium 156.0.8078.79, 1440 × 1000. Automatisation des interfaces, sans playtest humain. Commandes en environnement de recette isolé, avec répertoires de sortie neufs.

```bash
python -m vaisseau --client web --sans-navigateur
python -m unittest -v tests.test_playtest_b tests.test_sauvegarde_accueil tests.test_jeu.Bord.test_sauver_et_reprendre tests.test_jeu.Bord.test_creation_et_exercice_ne_reprennent_pas_une_sauvegarde tests.test_jeu.Page
QT_QPA_PLATFORM=offscreen python -m unittest -v tests.test_univers_desktop.UniversDesktop.test_horloge_et_bataille_partagees
# Depuis le répertoire QA, avec les préparations et les arbres indiqués
for n in 2 3 4 5; do python recettes/quatre-reprises.py "$n" && python recettes/continu-quatre.py "$n"; done
bash recettes/controle-B8.sh A 2 3 4 5
bash recettes/suite-B.sh 5
python recettes/verifier-positions-reprises.py
QT_QPA_PLATFORM=offscreen python recettes/collision-139-avance.py
```

Dossier S1, archive `S1-Reprises-Missions.zip`, manifeste `SHA256SUMS`. Les journaux `mission-N.log` et `continu-N.log` montrent les choix et les comparaisons. `B8-*/commandes.log`, `suite-B-5/commandes.log`, `positions.log` et `collision-139-avance.log` documentent les contrôles complémentaires. Utiliser des copies pour Charger. Les anciens témoins et les sorties complètes se trouvent dans l’archive générale. [Suivi de la passerelle](https://github.com/ThomasValbret/Le-vaisseau/pull/139#issuecomment-8273867641). Aucun changement du code de jeu ou d’une branche de chantier.
