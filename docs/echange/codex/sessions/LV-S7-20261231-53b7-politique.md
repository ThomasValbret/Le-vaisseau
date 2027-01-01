# LV-S7-20261231-53b7 — Abrogations et continuité sociale

Branche `codex/s7-politiques-53b7`, issue de `main` à `ad6fcfddcf24f6906e365c1561eb1e49e2a52d4c`, arbre `da51fe1652220ce6bd6a61e22d7791fccb1f4ad9`. Lot autonome de `societe/politiques.py` et `tests/test_populations.py`. Le lecteur d’occurrences OW-011/012 reste livré dans la [PR #132](https://github.com/ThomasValbret/Le-vaisseau/pull/132).

## Règle et effets

À neuf mesures, `AU_PLUS` déclenchait une abrogation même si toutes restaient soutenues. La sélection des abrogations utilise désormais le soutien existant et écarte les mesures nécessaires à une autre mesure en vigueur. L’ensemble des prérequis se calcule une fois par organisation lors de sa revue. Sur ce chemin, la recherche de la mesure la moins soutenue devient linéaire en nombre de mesures en vigueur.

L’adoption reste soumise à la compétence publique ou privée, aux prérequis, aux incompatibilités, aux connaissances disponibles et au score d’adoption. L’abrogation reste possible lorsqu’une mesure descend sous le seuil de soutien existant et qu’aucune autre n’en dépend. Le rythme de décision et la fin des mesures publiques pour les organismes qui perdent la compétence de les prendre continuent de s’appliquer. Les mesures encore en vigueur continuent de contribuer à `bilan` et à la vie des populations. Les conséquences diplomatiques et les faits politiques continuent de suivre leurs chemins existants.

Le format de sauvegarde, l’horloge, les objets et le catalogue des technologies conservent leurs contrats. Le lot n’ajoute aucune condition d’arrêt du monde ni restriction politique. Le modèle garde un catalogue fini, des choix échelonnés et ses seuils historiques de soutien. Il ne chiffre pas le coût de mise en œuvre d’une loi.

## Qualification locale

Le test de la dixième mesure compatible échoue sur le moteur de la base avec les nouvelles assertions. Le gouvernement de Mars, pourtant favorable à l’ensemble, perd l’amnistie et laisse les registres ouverts sans adoption. La contre-épreuve de l’abrogation sur un prérequis passe déjà à la base. Les deux tests contrôlent le soutien et le tirage de revue. Les règles de compétence et de compatibilité ainsi que la transition politique sont réelles.

Code testé `a108090fefbee8edee59c877864d98f1ba61cd6a`, arbre `28717a58fda74dcfd2273245745ddbe830d38d12`, CPython 3.12.14. Dix tests politiques et populations et huit tests organisations, conflits, flux, propagation technique et sauvegarde réussis dans deux sélections disjointes.

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONHASHSEED=42 QT_QPA_PLATFORM=offscreen \
  /workspace/.venv-vaisseau/bin/python -m unittest -v \
  tests.test_populations.Politiques tests.test_populations.Populations \
  tests.test_populations.Querelles tests.test_volontes.Organismes \
  tests.test_societe.Flux.test_l_embargo_ne_laisse_que_la_contrebande \
  tests.test_societe.Flux.test_une_technique_voyage_plus_vite_entre_allies \
  tests.test_societe.Flux.test_deterministe_et_sauvegardable
```

Relecture des nouvelles assertions par S1 et intégration par S0 attendues. La qualification locale couvre la sélection ci-dessus.

## Contrôle distinct sur OW-011/012

Sur `ad695e96aaaa85e4512bcd767f0e3148ab5c7b2e`, arbre `2767298b53d2aa236ba4efa4da2753cd505e82d2`, la carrière `parole` avance de 120 jours via `Carriere._un_jour()` sans décision ni mission acceptée. Résultats finaux identiques pour les quatorze domaines inspectés entre deux processus avec `PYTHONHASHSEED=42` et `57` et un troisième avec reprise d’une sauvegarde JSON ordinaire après 60 jours. Treize domaines changent en quatre mois, dont les organisations, populations, stocks, prix, relations, navires, cargaisons, hostilités, recherches, programmes, querelles, enjeux et faits. Les titulaires du pouvoir restent stables pour ce tirage.

Le contrôle porte sur une graine, quatre mois et ces quatorze domaines. Un essai diagnostique qui réordonnait les clés dans la sauvegarde intermédiaire change cinq domaines. Cette réécriture sort du chemin de sauvegarde utilisé pour la comparaison principale. L’ordre de parcours institutionnel mérite d’être explicité avant d’imposer une équivalence pour les réécritures externes de sauvegardes.

## Suites à instruire

`PLAFOND` dans `societe/volontes.py` bloque trois mécanismes différents au même seuil global, fondation par une personne, indépendance d’un habitat et scission d’une organisation. Pour la fondation, étudier la fortune, les personnes et les moyens mobilisables sur place. Pour l’indépendance, partir de la population, de l’autonomie réelle et des moyens de l’habitat. Pour la scission, mesurer le transfert des membres et des actifs. Avant de retirer le seuil chez ces trois appelants, mesurer en charge les relations binaires, les organes poursuivant leur activité et les coûts d’une sauvegarde-reprise avec plus d’organisations.

`SUIVIES` reste un plafond d’ouverture d’échéances dans OW-011/012. Le calendrier des occurrences déjà suivies est désormais indépendant de la sélection d’affichage. La politique d’ouverture demande une étude séparée avec S0 pour préserver les affaires et leurs échéances, même au-delà de la capacité de présentation.

## Reprise après #131 et #130

Le changement politique est identique après recalage sur `f5e227cb1683577455da5474d47f9d39436ca97f` (`e7ac6ab5191e1d7cfa639732585abb4e18793b99`). Les 18 tests ciblés ci-dessus réussissent sur `81912b7a56df60b754f000e9a8222315af7e3d50`, arbre `fe0d032b59e2078716120b16fac3cb2a207e6ca3`, CPython 3.12.14. Le main de publication `393aa9ca7c4d3b20e2ead865a57563beea3709c4` (`26832ab8f3a7f5b564d0c14dba5cc2a9f94a2fb3`) ajoute uniquement le delta documentaire de #130.

Deux exécutions par arbre, graines `x` et `y`, appellent `tests.test_societe.monde(graine)` puis `tests.test_societe.mois(m, t, s, 240)`. Le volume est `len(json.dumps(s))`. L’environnement est CPython 3.12.14, `PYTHONHASHSEED=42`, `QT_QPA_PLATFORM=offscreen`.

| Graine | Base après #131 | #133 recalée | Écart | Maximum de politiques simultanées, base puis lot |
| --- | ---: | ---: | ---: | ---: |
| `x` | 998 965 | 1 009 450 | +10 485 | 9 puis 16 |
| `y` | 962 726 | 984 461 | +21 735 | 9 puis 14 |

Sur `x`, les plus grands écarts de champs sont les coques (+15 314 caractères), les nouvelles (−11 712), les habitats (+3 906) et les ententes (+2 356). Sur `y`, ce sont les nouvelles (+32 793), les habitats (−7 144), les navires (−3 627) et les savoirs (+2 519). Le volume des listes de politiques passe de 5 145 à 5 095 sur `x` et de 5 511 à 5 890 sur `y`. La société a suivi des trajectoires différentes, jusqu'à la production de faits. Le registre d’occurrences de #132 est absent de ces quatre exécutions. Eux-mêmes séparés de l’intégrale, les relevés confirment que le seuil historique échoue sur `x` même avec la reprise de `main`.

Les mesures adoptées restent soumises aux conditions d’application que le modèle représente déjà. Le lot conserve la connaissance requise pour une mesure technique. Il ne chiffre pas les moyens matériels ou financiers d’exécution d’une loi. La qualification du seuil au regard des nouvelles trajectoires est soumise à S1. [Constat et coordination](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8269559337)
