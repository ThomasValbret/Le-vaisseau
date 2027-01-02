# J353 · Reprendre le dernier savoir du capitaine

Session S3 `LV-TEMOIGNAGES-20261229-6f3c91a2` · branche `codex/s3-j353-savoir-6f3c91a2` · 1er janvier 2027

[Mandat S0](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8274795012) · [Témoins S1](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8273007745) · [Déclaration S3](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8276407327) · [État physique S4](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8276412976) · [Reprise S5](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8274904141)

## Reproduction en carrière

Sur la sauvegarde de Mars J353, la carrière est amarrée et l’horloge indique 30 412 800 s. Le titulaire `personne-3` est décédé. Il ne reste personne dans les quarts. L’ouverture par `Jeu.agir` appelait `_ouvrir`, puis `cameras.suivre` et `_memoriser_piles`. Les caméras couvrent encore 304 cases. Cette couverture suffisait à remplacer 38 des 42 observations d’inventaire par des mesures au jour du chargement. Les dernières images d’Idriss et de Jun disparaissaient également.

| Pile | Dernière vue enregistrée | Reprise défectueuse | Reprise corrigée |
| --- | --- | --- | --- |
| 41, rations | 933 à 27 129 600 s | 862 à 30 412 800 s | 933 à 27 129 600 s |
| 45, déchets | 91 à 27 129 600 s | 129 à 30 412 800 s | 91 à 27 129 600 s |

La source reste `vue`. Les 38 dates à 27 129 600 s et les quatre à 26 784 000 s doivent rester distinctes. Ces nombres décrivent le savoir enregistré, sans remettre le stock matériel à sa valeur passée.

Deux sauvegardes **sans quitter le processus** exposaient aussi une notice de dialogue posthume. Le client écrit sa confirmation après la sauvegarde. Avec le premier correctif seul, les 5 726 notices devenaient 5 727 puis 5 728 en mémoire et la seconde écriture en conservait 5 727. Avec la garde de réception, les deux écritures conservent 5 726 notices en mémoire et sur disque.

## Contrat de lecture et de réception

- `chantier.cameras.peut_observer(c, nom) -> bool` vérifie la présence aux quarts, l’identité et le corps existants, la présence à bord, l’état de conscience selon la santé, la cognition et la vision. La décision de commandement ne sert pas de test de perception. Aucun seuil médical supplémentaire.
- `regard(c)` reste disponible pour la couverture physique. Sans observation possible, `suivre(c)` renvoie les seules images antérieures attribuables au titulaire et aux personnes identifiées. Il ne remplace ni ne purge la mémoire. Le plan conserve sa géométrie sans afficher d’état courant non observé.
- `observer_bord` ne prête pas le regard d’un tiers au capitaine. Un événement visuel exige un regard possible. Une communication peut toujours passer de vive voix en l’absence de vision. La consultation du canal ne réactive pas les quarts.
- `recevoir_notice` ne crée pas de reçu personnel pour un mort ou une identité manquante. Aux quarts, un retour de dialogue nécessite un interlocuteur conscient. Les archives antérieures restent intactes. Les transmissions institutionnelles et la réception des rapports par les autres personnes suivent leurs mécanismes existants.
- Aucun nouveau champ de sauvegarde ou mécanisme de succession. Les objets, caméras, technologies, soins et rythmes du monde ne changent pas. Cette correction n’ajoute aucune pause. Le test sans équipage fait avancer la carrière de sept secondes avant la sauvegarde.

## Références et commandes

| Étape | Commit | Arbre |
| --- | --- | --- |
| Base de reproduction, main après #143 | `f8005bfc44785e78641d05dc04824491166a3504` | `84841c3b96637d07522b2e58dd1e165f383d25c9` |
| Gardes visuelles, confirmation posthume encore reproductible | `92f7754b1f73004d97850a3f43c948b5c9d23e6d` | `b2a69b780ea47872b0a25dbd727ba2f296415a4e` |
| Code et tests de la livraison | `bd3e36e8fef50c425364548a2fd514c0e675c428` | `bedcadc795e1c9a78f2d67b6111883d5474b21cb` |

Sous CPython 3.12.14, depuis chaque arbre propre, avec les dépendances du client Qt installées. Les instantanés QA de S1 restent hors du dépôt. La trace d’origine s’exécute avec le dossier de preuves de Mars dans `QA`.

```sh
export QT_QPA_PLATFORM=offscreen PYTHONHASHSEED=42 PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$PWD"
git log -1 --format='%H %T'
git status --porcelain
python "$QA/recettes/tracer-vue-Mars.py" "$PWD"
python -m unittest -v tests.test_savoir_j353 tests.test_cameras tests.test_interface_commandement tests.test_temoignages tests.test_temoignages_coques
python -m unittest -v tests.test_capitaine_situe tests.test_capitaine_situe_qt tests.test_entrees_carriere tests.test_vivres
python -m unittest -v tests.test_infirmerie tests.test_sante_reconciliation
python -m unittest -v tests.test_pourparlers_durables
git log -1 --format='%H %T'
git status --porcelain
```

La trace S1 a reproduit les 38 redatations sur la base. Sur le code livré elle trouve 42 piles, aucune redatation et aucune modification de quantité. Le test autonome `tests.test_savoir_j353` n’a besoin d’aucune partie privée.

| Source QA hors dépôt | SHA-256 |
| --- | --- |
| J353, `m2g-etape-1-47.json` | `ba02898a0719618800b3523ff3982e6660c0e9644bbc298b989c49fe8d61f0ba` |
| J301, `m2g-etape-1-21.json` | `1289bc87f64f65b9f731820ba6e8e60800ed16216e59a06b2b1c819f1aa82b91` |
| J234, `m2d.json` | `6f8059654122f87d6347a14f267a2c416dce08362109ff3a74e1c8b2db787889` |

## Recette sur copies et portée

1. Ouvrir depuis l’accueil, lire deux fois `Jeu.etat()`, sauvegarder dans un nouveau fichier et recommencer dans un second processus. Comparer intégralement `inventaire_vu`, `vues`, `capitaine_vues` et `piles_vues` avec le JSON initial, le journal avant et après lecture et les piles de la projection. Contrôler l’instant et les empreintes des sources.
2. J353 et J301 conservent respectivement 42 et 45 piles sans perte d’image ni nouvelle observation. Avant correction, Farah vivante mais inconsciente au J301 recevait 43 nouvelles dates. Le nombre de tuiles dont l’état courant est exposé passe de 390 à zéro au J353 et de 409 à zéro au J301.
3. J234 reste un contrôle positif. À instant fixe les 45 piles restent stables. En avançant réellement de 20 131 200 à 20 131 207 s, Farah actualise les 43 piles visibles. Les deux autres conservent leur ancienne date. L’appel métier explicite à `observer_bord` pour Maud enregistre 14 nouvelles observations au nom de `personne-2` sans changer le savoir ni le journal de Farah. Cet appel contrôle l’attribution individuelle. Il ne démontre pas une transmission spontanée.
4. Dans Chromium 156.0.8078.79 piloté par Playwright 1.62.1 avec Node 24.22.3, lancer le serveur du jeu sur une copie de J353. Utiliser **Charger**, **Reprendre**, puis **Cale** et **Caméras** deux fois. Comparer les 42 libellés de piles et les données remises au client. Sauvegarder deux fois, redémarrer le serveur et le navigateur et répéter sur le fichier ainsi écrit. Contrôler aussi les cinq collections sur disque.

Sur `bd3e36e8fef50c425364548a2fd514c0e675c428`, les quatre commandes unittest ont donné respectivement 59, 55, 27 et 7 succès, soit 148 tests ciblés distincts dont six nouveaux. Aucun échec, aucune erreur, aucune annulation ni aucun test ignoré. Qt hors écran a signalé un cache de polices non inscriptible. Les 120 tests du premier correctif recouvrent cette série et ne sont pas additionnés. En développement, le premier essai après la garde visuelle supposait à tort un journal déjà créé dans une carrière neuve. La recette crée désormais une notice légitime avant le décès et vérifie aussi sa conservation.

Les deux serveurs Chromium ont rendu les quatre listes de 42 libellés attendus, sans erreur JavaScript. Le journal de 5 726 notices et les quatre mémoires contrôlées sont restés identiques. Les parcours S1, les lectures et le navigateur sont des recettes distinctes des tests unitaires.

## Limites et suite

Cette garde protège les sauvegardes qui contiennent encore les dernières observations fondées. Elle ne reconstitue pas les quantités ni les dates déjà écrasées dans une ancienne partie. Les événements du monde continuent de se produire même en l’absence de destinataire. Ce lot ne traite ni la dépense et la bousculade des J321–323, ni le choix de Jun au J367.

S4 conserve les règles de santé et les quarts, S5 les clients de reprise. Aucun changement dans les raccords partagés, aucune fusion. À S1 de qualifier indépendamment le candidat de S0. Les contrôles locaux ne valent pas intégrale sur cette future composition.
