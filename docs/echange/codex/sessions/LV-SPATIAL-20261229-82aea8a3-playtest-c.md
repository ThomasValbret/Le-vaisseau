# Playtest C · Passation spatiale et vérification de la composition

S2 · LV-SPATIAL-20261229-82aea8a3 · 2 janvier 2027

[Demande de S0](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8294421986) · [Gel S2](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8294453534) · [Réception des sept lots](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8294521623) · [C1](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8294618198).

**Ne réappliquer aucun des deltas S2 sur C1 ni sur le contrôle #147.** Les deltas de jeu utiles de S2 sont déjà dans
cette composition de diagnostic. S0 compose et publie le jeu. S1 garde la
qualification indépendante du cumul. Cette branche documente les sources et
fournit un pilote de recette séparé. Aucun de ses fichiers n'est requis pour
faire tourner C.

## Ordre et provenance

Les références qui suivent sont immuables pour cette recette. Le dernier
socle au début du gel était B.2 après #145, `a3cfdc9cd472c6d36001fe1b3d4f3ab8241e5352`
et arbre `67bfa43bd3cea754b808c3efbbd35207f039569f`.

| Objet | Commit | Arbre |
|---|---|---|
| #146, tête de `codex/s2-marche-quai-82aea8a3` | `45d23f4c2e856a59d603ca23bbfc93f60245fb15` | `5fe980874b7e64a40960436bcace5146d50cd968` |
| #146, contrôle | `015f72fb814fed1867b99f2968a3cc135b06617f` | `5fe980874b7e64a40960436bcace5146d50cd968` |
| #146, publication sur main | `ea6dc4a4a49e75b8357d43fd9e38322aa3c9d956` | `5fe980874b7e64a40960436bcace5146d50cd968` |
| Gyroscopes, `codex/s2-transition-gyroscopes-82aea8a3` | `b57e7bae5bf9d5bc15136788106c70ca25bda1c2` | `302dc325f46f5479f6c8aa07336b7490f84deb2c` |
| Escale avec gyroscopes, `codex/s2-playtest-c-escale-82aea8a3` | `74bdef6e5d317c214d05c10dde6ece2ccb5b00c6` | `dc02e9343a7e8f066f31b00c2968a4b41572f8d4` |
| Résolution de quarts avec S4 | `aaa91b0c2ba83653df5ef15a7ef84d2508913ae0` | `5191811757d1e7783fb934b12a533062fb6568ac` |
| Cadence pendant le freinage | `6716b13c76ff40c01978884bdef8dd99cf3c3e9a` | `048d76429962fc2c9215a487f9da95777a4c13ff` |
| Recette, `codex/s2-temoin-marche-s4-82aea8a3` | `8086bde30b5a95d3dfbb5886ccbd436e5235fcb3` | `761d2802ab52114ed458c45bd32e9607f4ce3ccb` |
| Assemblage local escale et planning | `4c53b0f8fd758a71d68c422afecf7bc0515772ba` | `fd862944c1bababad44b750c31bcd135fd84edb6` |
| Contrôle local avec aviso S6 et port S5 | `1b680b216a5ba9ed9f330c1e67112dabcc1254dd` | `29e35188b68bc29189e20abaf9bb2aef9403a2e9` |
| C1 de S0, parent unique #146 publié | `c3806e0376a123a651b69544d36039a2707bf7e9` | `2825c911a643b8aecd92ad5a169b4fa401bdab73` |

1. [#146](https://github.com/ThomasValbret/Le-vaisseau/pull/146) conserve
   l'échéance mondiale pendant les services de la minute, traite le quai
   habité à la minute et replace les occupants dans le volume après la marche.
   Les personnes déplacent la masse et voient les cases réellement traversées.
   Fichiers `chantier/horloge.py`, `chantier/quarts.py`, `chantier/bord3d.py`,
   `tests/test_marche_quai.py`, `tests/test_quarts.py` et
   [note de marche](LV-SPATIAL-20261229-82aea8a3-marche-quai.md). L'attente
   qui figeait les besoins en accéléré a été remplacée par une comparaison
   des besoins et positions sur la journée entière.
2. Sur `45d23f4c`, `b57e7bae` garde la même échéance de freinage quand
   la consigne à quai et le seuil de poussée sont nuls. Aucun changement de
   l'autorité angulaire des gyroscopes. Fichiers `chantier/bord3d.py` et
   `tests/test_stabilisation_quai.py`.
3. Sur `b57e7bae`, `74bdef6e` borne le calcul à l'approche du rendez-vous
   et conserve le dernier intervalle amarré. L'estimation ne provoque aucune
   arrivée. La distance et la vitesse restent à vérifier, au plus 1 000 m
   et 2 m/s. Fichiers `chantier/bord3d.py`, `chantier/quarts.py`,
   `tests/test_escale_lunaire.py`.
4. En parallèle, la résolution `aaa91b0c` a pour parents S2
   `287d4bf39508cbaa207941442e7b7981ca80ac75` (#146 sans la note)
   et S4 `a1891f68a5a85bc2e6fe1f89fa9598d69f5d827a`.
   Elle garde `ORG.limite` et la marche déjà débitée. Sur cette résolution,
   `6716b13c` raccorde le rappel facultatif `pas_fin` de l'horloge à
   `chantier/quarts.py` et `chantier/bord3d.py`. Le freinage actif suit
   le déplacement intermédiaire qui change le couple. La minute ne débite
   pas deux fois la marche. `8086bde3` ajoute `tests/test_freinage_marche.py`.
   Le planning S4 est inclus une fois. Le complément Passerelle S4
   `f1feb63d` et son équivalent S5 ne se cumulent pas.
5. Pour vérifier le raccord seul, `git merge-tree --write-tree 74bdef6e 8086bde3`
   redonne `fd862944`. Les projections locales n'ajoutent aucun code à
   récupérer. `1b680b21` ajoute aux deux lots les apports S6 `f177d6c0`
   puis S5 `0b322418`. Dans C1, comparaison à `4c53b0f8` sur les trois
   modules et les cinq fichiers de tests S2. Sept blobs identiques.
   Dans `quarts.py`, les autres changements concernent la procédure de
   soins et les services du port à minuit. Les apports de marche sont conservés.

## Contrôles et recettes

[Verdict fonctionnel S1 sur #146](https://github.com/ThomasValbret/Le-vaisseau/pull/146#issuecomment-8294244227)
et [intégrale 53219874410](https://github.com/ThomasValbret/Le-vaisseau/actions/runs/53219874410).
Les six journaux contrôlent `015f72fb` sous CPython 3.12.16, Qt hors écran.
Les groupes 0 à 5 donnent 467, 449, 482, 381, 562 et 378 réussites, soit
2 719 dans 209 modules. Agrégateur `164816066687` réussi. Sur le commit
publié, mêmes parents ordonnés `a3cfdc9c 45d23f4c`, mêmes 825 entrées Git
et six blobs, vérifiés également sur GitHub. Le diff binaire depuis #145 a
pour SHA-256 `a819dbe57849b93ae802930d95f2983fa734fabe6af66feff5f75640e37e1ac5`.
Le contrôle rapide de push ne se cumule pas avec ces résultats.

Mesures locales sous CPython 3.12.14, PySide6 6.12.1. Ces campagnes se
recouvrent. Les modules publics se lancent depuis la racine du commit indiqué.

```sh
export PYTHONPATH="$PWD" PYTHONHASHSEED=42 QT_QPA_PLATFORM=offscreen
# b57e7bae · 16 réussites
python -m unittest -v tests.test_stabilisation_quai tests.test_marche_quai tests.test_parite_tuyeres
# 74bdef6e · 13 réussites
python -m unittest -v tests.test_escale_lunaire tests.test_marche_quai tests.test_stabilisation_quai
# 6716b13c · 27 réussites
python -m unittest -v tests.test_organisation_bord tests.test_marche_quai tests.test_temporalite tests.test_stabilisation_quai
# 8086bde3 · 1 réussite, six parcours
python -m unittest -v tests.test_freinage_marche
# 4c53b0f8 · respectivement 18 puis 65 réussites
python -m unittest -v tests.test_escale_lunaire tests.test_freinage_marche tests.test_organisation_bord
python -m unittest -v tests.test_interface_commandement tests.test_capitaine_situe tests.test_etages.Montages tests.test_objets.Montages tests.test_drones_monde
# 1b680b21 · 7 réussites
python -m unittest -v tests.test_reprise_port_s5 tests.test_aviso_montages
```

- Sans la correction du seuil, à +30 s sans ergols, la distance entre les
  quaternions est de 1,119237 × 10⁻⁷ pour une tolérance de 10⁻¹².
  Sur la projection gyroscopes et planning `0652dd452c87707fb605d65c600a884c40995af6`
  (arbre `99fb989bee8367ec4995c110ef7546a018e38e12`), les douze
  parcours donnent la même rotation par configuration. Réservoirs vides,
  aucun débit. Avec le seul liquide disponible, 37,221070444 kg utilisés.
  La première sonde assimilait à tort absence de gaz et absence de tout
  ergol. La seconde relève les deux stocks séparément.
- J51 sur `4c53b0f8` depuis 4 341 601 s, 8 999 + 1 ou 8 998 + 2. À
  4 350 601 s puis après reprise et 60 s de plus, même port lunaire, même
  échéance à 4 954 500 s, mêmes cases, centre, réserves et translation.
  Les sorties brutes diffèrent en rotation. Normes des écarts au plus
  1,081 × 10⁻¹⁵ sur le quaternion et 3,186 × 10⁻²² rad/s. Le pli reste
  à bord. Aucun rejeu des sept jours ni certificat de remise sur ce cumul.
  Les sauvegardes sources restent privées. Les tests générés couvrent aussi
  le passage trop rapide et la fin des travaux.
## Contrôles sur le cumul

S0 a retenu [#147](https://github.com/ThomasValbret/Le-vaisseau/pull/147).
Le contrôle `25cbe09a0f9f5c113c9f307f518eaf4a8f6a5588` a pour parents
`ea6dc4a4a49e75b8357d43fd9e38322aa3c9d956` et
`9d206fa38c7606af5417129a0aa867f5a7f32763`. Ce dernier est la tête de
`codex/s0-playtest-c-monde-20270102`. Les deux ont pour arbre
`e4128eac55773cdbcd4e168d31b471dcbdba33d7`. Les 895 entrées et les
huit blobs S2 relus sur GitHub concordent avec Git. Ces huit blobs sont
identiques à C1. Les références ont été contrôlées avant et après les essais.

| Archive de diagnostic reconstruite depuis | Contenu | SHA-256 |
|---|---|---|
| C1 `c3806e03` | 863 blobs + manifeste | `239a40a4e0a605750b63e81931155400bf1ccb8ba8d23713f320f4e01b521c7e` |
| Tête #147 `9d206fa3` | 866 blobs + manifeste | `a2383ab1457a8cfe4a8d73a95e81b67188572ff12912694436266705eea071e1` |

```sh
# C1 détaché, 27 réussites
python outils/distribution_c.py c3806e0376a123a651b69544d36039a2707bf7e9 ../C1.zip
python -m unittest -v tests.test_escale_lunaire tests.test_freinage_marche tests.test_stabilisation_quai tests.test_marche_quai tests.test_parite_tuyeres tests.test_reprise_port_s5 tests.test_aviso_montages

# Contrôle #147 détaché, 5 réussites
python outils/distribution_c.py 9d206fa38c7606af5417129a0aa867f5a7f32763 ../C147.zip
python -m unittest -v tests.test_escale_lunaire tests.test_freinage_marche tests.test_stabilisation_quai.StabilisationQuai.test_freinage_sans_gaz_et_retour_au_pas_large
```

Le [pilote de défaite Qt](LV-SPATIAL-20261229-82aea8a3-perdu-qt.py)
provient de la branche de recette `a84648156adf6a9145d418c7dd807c3d451baa14`.
Le programme historique réutilise le nom de la sauvegarde. Sur `1b680b21`
et C1, trois sous-cas sur six échouent au refus légitime d'écrasement.
Le pilote de `c9ea07baeac71b0308b3606ca41f803caa171cb7` emploie la
scène de la version testée avec des noms distincts et les mêmes 18
assertions. Aucun changement de la protection du jeu.

```sh
# Depuis le dépôt contenant les objets de la branche de preuves
git show c9ea07baeac71b0308b3606ca41f803caa171cb7:docs/echange/codex/sessions/LV-SPATIAL-20261229-82aea8a3-perdu-qt.py > ../perdu-qt.py
# Depuis la racine du jeu testé, charger le jeu de cet arbre
PYTHONPATH="$PWD" PYTHONHASHSEED=42 QT_QPA_PLATFORM=offscreen python ../perdu-qt.py
```

Une méthode, six parcours réussis sur C1 puis six sur le contrôle #147.
Intérieur et tactique, sans reprise, reprise avant ou après `perdu`.
Déplacement du même drone sur trois secondes, réserve, mission, piste,
coque, équipage et dates contrôlés. Sur C1, le premier journal affichait
OK mais l'enveloppe sortait à 1. Nouvelle exécution avec code du processus
enfant mesuré, 0 sur C1 et 0 sur #147. Aucune exécution ignorée ni annulée
dans les campagnes positives indiquées. Aucune validation humaine déduite.

La [CI intégrale du cumul](https://github.com/ThomasValbret/Le-vaisseau/actions/runs/53223734523)
et le verdict S1 restent du ressort de l'intégration. Recontrôler l'arbre
retenu et la distribution publiée avant la reprise sur main.

## Rejeu et réserves

- Sur le commit publié de #146, depuis 4 349 700 s, les 24 parcours J51
  et deux témoins supplémentaires à +120 s donnent exactement les états du
  contrôle. Commande entière et coupures +1, +30 et +60 s, avec et sans
  reprise dans un autre processus. À +1 800, +1 801 et +1 861 s les dix
  cases et les 4 571 observations concordent à échéance égale. Dernières
  dates respectives 4 351 500, 4 351 500 et 4 351 560 s. Écarts nuls sur
  le centre recalculé, la translation, la rotation et les réserves.
  163,849876262 g de gaz débités et 60 000 kg liquides restants. Treize
  paires de sauvegardes identiques à coupe donnée. La première commande
  d'analyse a demandé par erreur la matrice de 24 aux deux seuls témoins.
  Relecture séparée des 24 et contrôle des 26 contre le contrôle de PR
  sans modifier les assertions ni les mesures.
- Sur `1b680b21` et C1, l'aviso neuf affiche 933 unités de chaleur pour
  1 000 évacuables, 707 d'électricité employées sur 800 produites. Sur
  120 s de trajet, identité des deux états physiques avec et sans reprise
  JSON à 60 s. Masse, translation, rotation, centre, chaleur et débits
  comparés. Ce test ne couvre pas tous les équipements ni les transferts.
- S4 et S7, sas de la graine 0. Le pilote de S4 à `1a65eff0` donne
  zéro ouverture en continu et après reprise, sur #146 publié et C1.
  Sur #146, C1 et le contrôle #147, 220 cases accessibles depuis le
  capitaine. La face intérieure (2,2,5) est joignable en 17 pas. Le
  chemin propose d'entrer dans le sas fermé (2,1,5) au 18e pas.
  `Plan.pres` cible le sas lui-même et `pas_volume` refuse l'entrée.
  Pas d'ouverture forcée. Examiner avec S0, S4 et S7 le geste depuis
  le côté accessible sans contourner le verrouillage de pression.
- Hors gel, les pilotes de `codex/s2-marche-route-82aea8a3` partent
  de #146. `6bff3a16311f92529fecd2832c7f3227fb2a23dc` /
  `70363cabbdaa0c31ad18e7c633f400099739f4a8` puis
  `de72ef0f508b4b8e32bd2f09c2c0f979c82c1efc` /
  `1d9bd7fcb9df5bb22e76fce9c4cb24d27b50cd31`.
  Depuis la racine, lancer avec Python les fichiers de cette session
  `-route-mesure.py` puis `-route-commandes.py`. Sur le garant en vol
  à 23 401 s, une commande de 1 801 s contre 1 + 1 800 s donne un
  déplacement différent de Lin, 92 dates différentes, 82 clés exclusives,
  0,429009 mm entre centres, 3 015,973 m entre positions, 0,059867 m/s
  et 224,296 g de gaz d'écart. Reprise JSON à +1 s contre coupure
  identique sans reprise, aucun écart mesuré. Les quarts traitent trois
  groupes de dix minutes ou trente minutes séparées. Cette différence
  n'explique pas seule la physique. Une seule mesure du coût CPU par
  parcours, insuffisante pour choisir une nouvelle cadence. Avec S0,
  S3 et S4, isoler le premier pas physique divergent avant de modifier
  le calcul. Aucune nouvelle horloge ni limite générale de croisière.

## Dépendances et reprises à exclure

- La filiation de #104 à #106, #109, #110, #112 à #123 et #126 est dans
  main. Les vols, rappels radio, guidage, liaisons et mises à jour de
  piste continuent d'utiliser les registres communs. Cette présence ne
  qualifie pas toute l'autonomie spatiale.
- #128 a été fermée sans fusion directe. `bf6cdbe7` puis la recette
  `a8464815` ont servi à la reprise de la défaite par #131. Conserver
  le test Qt séparé. Les autres projections conjointes S5/S7 et les
  variantes de reprise de #122, #123 et #126 sont des essais historiques.
- #134, #137, #141 et #145 sont déjà intégrées à B.2. Les apports P1
  `24dd5858` et P2 `6c7d6e0a` ont été repris par S0 en `002992b5`
  et `5fdc9584`. La proposition locale `8859fa8d` est dépassée.
  Les trois rapprochements de B.2 avec `24dd5858`, `6c7d6e0a`
  et l'ancienne livraison `e05bb442` redonnent l'arbre de B.2.
  `068586cd` est une préparation documentaire de P3. Elle n'ajoute
  aucun amarrage, transfert ou abordage automatique.
- Ne pas réimporter `8d16acd2` et sa note `8f44a272` depuis #143.
  La surveillance de l'escale est adaptée en `74bdef6e` au freinage
  de #145. Le prototype local `e8752f60` et l'essai `5de945b3`
  sont remplacés par ces raccords et `6716b13c`. Aucune reprise des
  anciennes branches d'outillage ou de leurs workflows.
- La consultation du savoir de Jun, les dossiers S3, la remise du pli,
  la relève, les droits et la qualification des clients relèvent des
  chantiers coordonnés par S0. Les mesures de ce lot ne tranchent pas
  leurs réserves. Les transferts intercoques restent à qualifier.

## Inventaire au gel de #147

Le premier inventaire comptait 96 copies. Relevé après les contrôles
et avant le présent document, 104 copies de travail dont le dépôt de
départ, 24 branches locales dont `work`, 46 références publiques relues
par Git et GitHub, avec les branches d'origine, de recette et d'outillage.
Toutes les copies sont propres, suivi des fichiers non indexés compris.
La liste des remises Git est vide. Les 25 fiches de PR de l'historique spatial sont distinctes
de la PR cumulative de S0. Les inventaires de travail ne se cumulent pas.

Les branches de session sont rattachées au SHA
et à l'arbre du relevé. Les branches locales de mesure dépassées ne sont
pas des dépendances de publication. Les projections détachées portent soit
des états historiques déjà repris, soit des essais et rapprochements
mentionnés ci-dessus. Le relevé des branches précède la publication de la présente note et de son pilote Qt, hors composition.

| Branche | Tête | Arbre | Disponibilité au relevé |
|---|---|---|---|
| `codex/livraison-spatial-82aea8a3` | `e05bb44238d917ff6e135927148527f953246078` | `d339bfae707829e6f5b010d984f06f9b2d3a0116` | GitHub |
| `codex/outillage-spatial-82aea8a3` | `ffc532c823ece8669ebaa9050864f03ff8be8e24` | `7a0b71ba97ade3dac50ea4f54ab41f2a04c5c560` | GitHub |
| `codex/s2-aud007-82aea8a3` | `a1a712218c8dde3da1a5e5aed1876e3f3f66152e` | `128c79025d2ff13e0ae19577131dd9a2606fba4d` | GitHub |
| `codex/s2-drones-perdu-82aea8a3` | `bf6cdbe79a1ce0b8f479dd8f42e80a261f81bb84` | `2d90a1dc5af1e6a7c4e7b81811b79fbc337488bb` | GitHub |
| `codex/s2-drones-perdu-qualification-82aea8a3` | `a84648156adf6a9145d418c7dd807c3d451baa14` | `790065364df86e46697b05f42341edd79efaf393` | GitHub |
| `codex/s2-ecart-poursuite-82aea8a3` | `053abbba62782aba5e626dc898dde2f789d2add0` | `ff863e9be7e65c4de999945f908cb7cd8b13d484` | GitHub |
| `codex/s2-ergols-tuyeres-82aea8a3` | `a1a3786ded84cd0ba04028d358056ab723f787c4` | `f909d12f4965d06d0c4548316b6a6b1eca972948` | GitHub |
| `codex/s2-escale-lune-82aea8a3` | `8d16acd2c910b5f1b2e1760c4925fb298846d63a` | `42a229de43682b8224ce7e023a98ddc8bab36342` | GitHub |
| `codex/s2-escale-lune-preuves-82aea8a3` | `8f44a272ce4d53ec28025bddadbd5a4f917cb4cb` | `71bb323cb97fc06058c0fe8bbf68505bb3e40138` | GitHub |
| `codex/s2-gaz-mesure-locale-82aea8a3` | `e8752f60690420cdf1abfa0e94a59ba3d6a9a01c` | `cc8d519c67f4bdbe9eb32cccdd6de9e4ced71e57` | Locale |
| `codex/s2-gaz-quai-82aea8a3` | `61b6472b1e35f8ca2e1bdf110b2a4eb05743503c` | `67bfa43bd3cea754b808c3efbbd35207f039569f` | GitHub |
| `codex/s2-interactions-physiques-82aea8a3` | `068586cd6e501eb36e7dd5a86d24a1d234eb67a0` | `6fd79730b9f2310a810cf7c81e7d4043384f8378` | GitHub |
| `codex/s2-liaisons-salves-tiers-82aea8a3` | `6c7d6e0a94e30a9cf775b73b38a2b17c52707f50` | `4f8deb16eddc88a49f2f3ed2fef26024a26abd40` | GitHub |
| `codex/s2-liaisons-tiers-82aea8a3` | `8859fa8d707c5211be955b3c4062b9cdaf37827e` | `8023e89011442c929baebcbcb23a5348fb97bac5` | Locale |
| `codex/s2-limites-poussees-82aea8a3` | `24dd58582df07b393c415317f4fd135923ef6ddd` | `14f457c089a878f353787e40e7adbf844b3895c8` | GitHub |
| `codex/s2-marche-quai-82aea8a3` | `45d23f4c2e856a59d603ca23bbfc93f60245fb15` | `5fe980874b7e64a40960436bcace5146d50cd968` | GitHub |
| `codex/s2-marche-route-82aea8a3` | `de72ef0f508b4b8e32bd2f09c2c0f979c82c1efc` | `1d9bd7fcb9df5bb22e76fce9c4cb24d27b50cd31` | GitHub |
| `codex/s2-ow004-6000-82aea8a3` | `b12bb2fcdbca22309e2745c2cdf5ec9f94c22788` | `c58051b13a7dec5cffaa3f673171721a7c313525` | GitHub |
| `codex/s2-pistes-en-vol-82aea8a3` | `c69c765b4baa424b2a795381f44d96fffd9ebdb5` | `da51fe1652220ce6bd6a61e22d7791fccb1f4ad9` | GitHub |
| `codex/s2-playtest-c-escale-82aea8a3` | `74bdef6e5d317c214d05c10dde6ece2ccb5b00c6` | `dc02e9343a7e8f066f31b00c2968a4b41572f8d4` | GitHub |
| `codex/s2-playtest-c-preuves-82aea8a3` | `c9ea07baeac71b0308b3606ca41f803caa171cb7` | `5b61cc32d5e1ebf3dc37410515b333f19dfef107` | Locale |
| `codex/s2-qualification-spatiale-82aea8a3` | `cf0a269bfc1e555a806c86968b0c69d5e46b97b6` | `7be1c88e893da0dd863190d6164e3076a60d3696` | Locale |
| `codex/s2-rappel-radio-82aea8a3` | `9264f92b0919c891383afa59ebc26277ce813fdf` | `2b8dbc82eeaa0054f87bbce571174f1230331dd4` | GitHub |
| `codex/s2-temoin-marche-s4-82aea8a3` | `8086bde30b5a95d3dfbb5886ccbd436e5235fcb3` | `761d2802ab52114ed458c45bd32e9607f4ce3ccb` | GitHub |
| `codex/s2-transition-gyroscopes-82aea8a3` | `b57e7bae5bf9d5bc15136788106c70ca25bda1c2` | `302dc325f46f5479f6c8aa07336b7490f84deb2c` | GitHub |
