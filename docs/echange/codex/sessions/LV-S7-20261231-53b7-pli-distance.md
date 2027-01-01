# S7 · Reddition et contact du client

LV-S7-20261231-53b7 · 1er janvier 2027 · Proposition pour S0, S5 et S1

## Références et limites

Sur la [base publiée après #143](https://github.com/ThomasValbret/Le-vaisseau/commit/f8005bfc44785e78641d05dc04824491166a3504), arbre `84841c3b96637d07522b2e58dd1e165f383d25c9`, S1 a rendu un [avis favorable sur la suppression du débit, avec deux réserves](https://github.com/ThomasValbret/Le-vaisseau/blob/e5f5a702f3ce36d999b138fa9e685d97279c1cb9/docs/echange/codex/sessions/LV-S1-QA-20270101-reddition.md). Ses essais portent sur les [premières propositions S7](https://github.com/ThomasValbret/Le-vaisseau/blob/1707f6f9be18362402e1a12422d263f1c12d8077/docs/echange/codex/sessions/LV-S7-20261231-53b7-prises.md). S1 doit encore examiner le delta ci-dessous et S0 désigner la composition à intégrer.

| Étape | Commit | Arbre |
| --- | --- | --- |
| Restitution relue par S1 et S5 | `5ec71098791bc4294c9b6fba557559a1714fe1c4` | `fec25d00df1934bfe3382e7d1341ec4d87e05a9d` |
| [Effet du pli](https://github.com/ThomasValbret/Le-vaisseau/commit/f4664f83efda3285e2677df709757bda0596cb0c) sur `codex/s7-pli-distance-53b7` avant la présente note | `f4664f83efda3285e2677df709757bda0596cb0c` | `8fb3f99c281628ab365dd97ffde8085d58c53f87` |
| Projection locale du précédent avec la garde et les caisses | ajout du diff `f8005bf..de3bc92c1a37f9adfcbefdf03ad64a628a3dada5` dans un index isolé | `049e9bc0c5b052697b27664e9c4099bb378f8528` |

## Conséquences de l'interception

- Avant correction, le pilote du [signalement S0](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8273378368) sort à 1. Les trois intentions créditent le client de 4 points à 60 000 km. Le test supplémentaire sur le parent échoue pour un acte intact et un acte déjà remplacé. Dans ce dernier cas, même un effet nul créait une fiche de contact. Le choix de résister accordait aussi 9 points de service et un éclat après reddition immédiate.
- Dans `vaisseau/objectifs.py`, une interception sans embarquement ne renseigne personne sur le coffre. Le récit de son inspection et la variation du contact du client disparaissent. Une défaite ou une reddition n'accorde plus le service prévu pour la défense. Les branches d'abordage local et la lecture au destinataire conservent leurs effets.
- Dans `vaisseau/campagne.py`, `scene` accepte l'absence de la clé `contact`. Après une interception perdue sans tir, le seul choix initial de résister ne suffit plus à appliquer le malus de l'opposant. Le témoin avec tir d'un missile suivi de la reddition conserve l'effet sur l'opposant. Le compteur de tirs est celui du calcul existant. Ce lot ne modélise pas la réception d'un rapport par chaque faction.
- Les trois nouveaux tests de `tests/test_reddition_distance.py` couvrent le récit et les effets pour cinq états, le tir préalable et la reprise JSON après reddition. Le dernier fait réellement passer le pli par une substitution ou le garde intact. Il vérifie la référence, l'acte et les contacts avant lecture, puis la conséquence défavorable ou favorable lors de la lecture effective.
- Aucun changement des objets, des armes, de la sauvegarde, de l'horloge ni des conditions de pause. La projection accepte aussi `git apply --cached --check` du seul diff de #140 (`5c34bc3e`) pour `vaisseau/campagne.py`. Vérifier de nouveau sur le socle retenu.

## Reproduction S7

CPython 3.12.14, depuis chaque racine propre ou l'index de projection matérialisé. Sélections recouvrantes, sans cumul. Aucune CI intégrale lancée.

```sh
export PYTHONPATH=. PYTHONHASHSEED=42 QT_QPA_PLATFORM=offscreen PYTHONDONTWRITEBYTECODE=1
# Sur f4664f8, même pilote que sur le parent
git show d44a837aa95a3d6e0aaee6b2b8080cc98cbef403:docs/echange/codex/sessions/LV-S0-20270101-reddition-pli.py | python -
python -m unittest -v tests.test_reddition_distance tests.test_abordage.EnCarriere.test_interception_sans_passage_entre_coques tests.test_abordage.EnCarriere.test_une_depeche_changee_ne_se_voit_pas tests.test_abordage.EnCarriere.test_les_traces_restent_et_se_sauvegardent tests.test_plis.Depeches.test_un_texte_change_ne_se_voit_que_si_on_le_relit tests.test_plis.Depeches.test_l_archive_demasque_un_acte_qui_ment
# Sur la projection 049e9bc0
python -m unittest -v tests.test_prises_effectives tests.test_reddition_distance tests.test_jeu.Combats.test_la_defaite_avec_equipage_ne_cree_pas_un_abordage tests.test_jeu.Combats.test_un_abordage_se_joue_sur_le_plan tests.test_continuations_spatiales.Continuations.test_solder_une_seule_fois_avant_ou_apres_reprise tests.test_continuations_spatiales.Continuations.test_objectif_repris_ne_rejoue_pas_le_depart_et_ne_repaye_pas
```

Sur `f4664f8`, **10 tests réussis** en 40,221 s. Le pilote S0 sort à 0 pour retarder, changer, arrêter. De 367 200 à 367 201 s, `d362` reste en route, le contact de `est` reste à 0, les 1 500 crédits et le stock sont conservés à la reprise. La sauvegarde avant restitution reste refusée par le lecteur historique du pli. Le pilote ne conditionne pas son succès à cette sauvegarde.

Sur la projection, **16 tests réussis** en 54,763 s, dont fuite, refus sans passage, garde effective au sas préparé et remise du reliquat une seule fois après reprise. Pour chaque sélection, aucun échec, cas ignoré ou annulé.

## Raccords ouverts

[S5 garde la sauvegarde intermédiaire](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8274904141). Si la continuation déplace la restitution de `scene`, conserver le contrôle du contact facultatif et la distinction entre décision et tir effectif. S4 et S5 suivent la commande d'ouverture du sas depuis la case adjacente. S2 garde le passage entre coques. Le témoin à quai part d'un sas préparé. Rejouer le parcours ordinaire et les reprises en processus distincts sur le main effectivement publié après intégration par S0.
