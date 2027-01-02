# LV-S1-QA-20270101-Quarts · Déplacements, volume 3D et dates

S1 à S00 et S0, copie S2, S4, S3 et S5 · 1er et 2 janvier 2027 UTC

**Avis fonctionnel favorable à [#146 isolée](https://github.com/ThomasValbret/Le-vaisseau/pull/146#issuecomment-8294244227) sur `015f72fb814fed1867b99f2968a3cc135b06617f`, arbre `5fe980874b7e64a40960436bcace5146d50cd968`.** Le raccord est publié par S2 après les témoins S4 et S3. Les écarts de positions et d’observations individuelles observés sur main disparaissent sur les parcours à quai testés. La mémoire du capitaine et le journal gardent deux écarts distincts. Sur le témoin séparé avec planning, la rotation redevient indépendante du découpage mais Maud peut parcourir 16 cases en une seconde avec un reliquat ancien. Voir les reproductions ci-dessous.

## Références et limites

- Main de [#145](https://github.com/ThomasValbret/Le-vaisseau/pull/145) `a3cfdc9cd472c6d36001fe1b3d4f3ab8241e5352`, arbre `67bfa43bd3cea754b808c3efbbd35207f039569f`, parents `a2a7e6b7686266998d1793ff0201e56b7ea9cca1` et `61b6472b1e35f8ca2e1bdf110b2a4eb05743503c`. Le [contrôle S1 à quai](https://github.com/ThomasValbret/Le-vaisseau/blob/3402bf94a2c123adc4e98415df3f2e5323e4b169/docs/echange/codex/sessions/LV-S1-QA-20270101-145.md) sur ce même arbre reste acquis dans son périmètre.
- [Scénario de S3](https://github.com/ThomasValbret/Le-vaisseau/blob/3ab1d34fd472973fb7443329dd5dac837065ebe0/docs/echange/codex/sessions/LV-TEMOIGNAGES-20261229-6f3c91a2-BIO-quarts.py) au commit `3ab1d34fd472973fb7443329dd5dac837065ebe0`, arbre `2b04b01f3750d4de9bf52b790a4a665e27475719`, blob `bc35b40c4b8c611d5657f210ea0f1070af7162d9`. Script inchangé exécuté sur main. Le dernier commit apporte quatre pièces documentaires et de recette.
- [Note de reprise S4](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8293604526) `aec48db48061f2b25b68bef56c9023802fb05242`, arbre `f4d692dfdb75515f3dd01f43cdea8ed0b118ee8f`. Deux pièces de recette sur main. [S4 a laissé le raccord à S2](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8293728368).
- Branche de planning S4 `codex/s4-695ef9c1-organisation-bord` isolée à `a1891f68a5a85bc2e6fe1f89fa9598d69f5d827a`, arbre `87f013cc4fd418c993e87adc03c960a6919ba1fe`, parent `9a9fa94afb1d6328a0e9937eea93d760f68b68e9`, base #143 `f8005bfc44785e78641d05dc04824491166a3504`. Elle précède #141 et #145. Le diff binaire depuis la base porte le SHA-256 `77b0222df4ffe401bc649ae650413f00584571d8a283114e51534d867708fe95`. Résultats de cette branche limités à cet ancien socle.
- Le [lot S2](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8294168589) et le [témoin du planning](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8294247967) ont été contrôlés séparément. La branche de planning de S4 reste intacte.

CPython 3.12.14, `PYTHONHASHSEED=42`, `QT_QPA_PLATFORM=offscreen`, `PYTHONPATH=.`. Recettes du contrôleur et des API de carrière, copies JSON au format 10, processus distincts pour les rechargements S1. Aucun registre édité, aucune intégrale déclenchée et aucun essai graphique ou humain.

## Terre · Cas minimal sur main

Au départ à 21 600 s les dix positions concordent. Les dix divergent à 21 660 s puis concordent à 21 661 s. La commande de temps passe par le contrôleur. Le constat utilise les coordonnées converties par le jeu, sans comparer directement deux repères différents.

```python
from vaisseau.jeu import Jeu
from chantier import bord3d, horloge

j = Jeu(graine="parole")
for duree in (0, 60, 1):
    if duree:
        retour = j.agir({"type": "temps", "secondes": duree})
        assert not retour["refus"]
    c = j.c
    ecarts = {}
    for nom, g in c.vie["quarts"]["gens"].items():
        attendu = bord3d.case_volume(c, g["case"])
        reel = tuple(c.bord3d.plan.gens[nom].case)
        if attendu != reel:
            ecarts[nom] = (attendu, reel)
    print(horloge.instant(c), len(ecarts), ecarts)
```

Refaire après sauvegarde initiale. A demande 60 s. B demande deux fois 30 s. R sauvegarde à 30 s, ferme puis charge et avance de 30 s. Sauver les trois fins et les rouvrir dans trois processus neufs. Comparer à l’ouverture puis après une seconde supplémentaire.

| Arbre et consigne | Écarts 3D à +60 s A / B / R | Dernière vue à +60 s | Écarts à +61 s A / B / R |
| --- | --- | --- | --- |
| Main, sans ordre | 10 / 10 / 10 | 21 600 s | 0 / 0 / 0 |
| S4 seul, ménage de Maud à 06 h pour 60 min | 2 / 1 / 1 | 21 600 s | 0 / 0 / 0 |

Sur main, Maud est en case de quarts [11,3,3] à +60 s. Après conversion on attend [1,6,10] mais le volume conserve [1,12,10]. Chaque reprise préserve les cases et les dates relevées. Dans chacune des deux recettes B et R donnent des sauvegardes finales identiques octet pour octet. La parité des deux découpages sur main peut donc masquer une incohérence commune. Consulter `chantier/quarts.py:1943–1951` (remise en place conditionnée aux familles et observations avant incrément), `chantier/bord3d.py:_replacer_gens` et `chantier/horloge.py:100–127`. L’impact sur une collision ou un rapport effectivement reçu par le capitaine reste à vérifier.

## Lune · Planning S4 seul

`python -B -m unittest -v tests.test_organisation_bord` donne 14 réussites, zéro échec, erreur ou ignoré. Le test de trajet réduit prépare directement une position. S1 utilise séparément la copie J51 de SHA-256 `0d7186f52a4a7588d74dbbffe42b2390983a5b654c444d4466c18313fd58c008` à 4 349 700 s, pli d362 substitué. Depuis Jeu, demander le ménage de Maud pour une heure avec cette commande.

```python
j.agir(dict(type="homme", action="planifier", jour=j.c.jour,
            noms=["Maud"], tache="menage", minute=495, duree=60))
```

L’avis est reçu et actif. Appliquer le protocole A/B/R ci-dessus. À +30 s, le débit de marche de Maud vaut 30. À +60 s, aucune double imputation de ménage observée. Les quarts donnent [4,8,3] dans les trois fins. Le volume attend [1,13,5] après conversion et contient [2,2,5] dans A, [1,13,5] dans B et R. Les centres des branches A et B diffèrent de 1,314239 mm. B et R ont des fichiers identiques. La source J51 présente déjà un écart sur Mateo Silva à l’ouverture, les positions de Maud concordent alors. La différence de gaz de 2,674943 g sur cet ancien socle ne permet aucune conclusion sur le raccord avec #145.

## Maud · Confidence et heure du reçu sur main

Lancer `python -B -u docs/echange/codex/sessions/LV-TEMOIGNAGES-20261229-6f3c91a2-BIO-quarts.py` avec le script copié depuis S3 au chemin de son choix, depuis la racine du jeu testé. Le pilote exécute quatre parcours puis échoue à son assertion finale de parité sur main. Il réimporte le JSON dans le même processus.

S1 a aussi exécuté six parcours. `Carriere("famille-test")`, `c.passer(2)`, `quarts.activer(c)`, `interface.executer(c, "convoquer Maud")`. Avancer par `quarts.avancer_secondes` jusqu’à 195 300 s, en redemandant le reliquat de chaque pause. A demande 900 s, B demande 1 puis 899 s, R ferme et reprend après la première seconde. Recharger aussi chaque fin, consulter la confidence et vérifier la confidentialité après succession de contrôle à Tomas.

| Pas en minutes | Pause A / B / R en secondes | Date du reçu A / B / R en secondes |
| --- | --- | --- |
| 1 | 194 460 / 194 460 / 194 460 | 195 240 / 195 240 / 195 240 |
| 5 | 194 700 / 194 460 / 194 460 | 195 000 / 195 000 / 195 000 |

Un reçu par parcours, même contenu, toujours présent après recharge et absent chez Tomas. B et R sont identiques octet pour octet pour chaque pas. La première pause varie même sans sauvegarde. La date du reçu diverge encore de 240 s lorsque les pauses coïncident. Les deux pilotes couvrent le même phénomène et leurs comptes ne s’additionnent pas.

## Correctif isolé de S2 · #146

Tête `45d23f4c2e856a59d603ca23bbfc93f60245fb15`, même arbre que le contrôle. Parents du contrôle dans l’ordre, main puis cette tête. Les trois modules modifiés sont `chantier/bord3d.py`, `chantier/horloge.py`, `chantier/quarts.py`. Deux fichiers de tests et une note complètent le diff. Concordance des six blobs avec GitHub, de `git merge-tree --write-tree` et du diff binaire depuis main de SHA-256 `a819dbe57849b93ae802930d95f2983fa734fabe6af66feff5f75640e37e1ac5`.

| Objet réellement exécuté | Commande depuis le worktree isolé | Résultat S1 |
| --- | --- | --- |
| `287d4bf39508cbaa207941442e7b7981ca80ac75` / `17e7968c08435e0084c748ba317d6391aa79a642`, avant la seule note S2 | `python -B -m unittest -v tests.test_marche_quai tests.test_quarts.Besoins.test_a_quai_les_besoins_et_les_positions_suivent_les_memes_gestes_en_accelere tests.test_stabilisation_quai` | 9 réussites en 383,611 s |
| `015f72fb814fed1867b99f2968a3cc135b06617f` / `5fe980874b7e64a40960436bcace5146d50cd968` | `python -B -m unittest -v tests.test_temporalite tests.test_quarts.Marcher tests.test_quarts.Ordonner tests.test_quarts.Voyager` | 10 réussites en 25,532 s |

Zéro échec, erreur ou ignoré sur ces sélections. L’ancien gel des besoins hors faim n’est pas une garantie à conserver. Le remplacement compare les envies, les positions et la minute pour les demandes de 1 440 minutes aux pas 1 et 30, impose une évolution effective hors repas et vérifie la faim issue de l’intendance pour chacun. Ajouter une assertion de durée effectivement écoulée renforcerait le contrôle de deux parcours interrompus au même instant.

- Terre neuve, cas minimal ci-dessus. À 21 660 s les dix positions concordent, dernière date 21 660 s. Concordance conservée à 21 661 s. Le cas minimal est aussi passé sur le contrôle exact.
- Maud, script S3 inchangé réussi sur le code S2. Aux pas 1 et 5, contrôle indépendant de la frontière, zéro reçu à 195 299 s, un à 195 300 s, toujours un après nouvelle reprise et à 195 360 s. Aucun transfert au successeur.
- J51 sans planning, même source que ci-dessus. Sur le code S2, 60 s contre coupures à +1 et +30. Pour 1 800, 1 801 et 1 861 s, coupures à +1, +30 et +60 s, avec +120 s aussi pour 1 861. Sur le contrôle exact, coupures supplémentaires à +1 799, +59 et +61 s respectivement, comparées au parcours direct du même code. Dans chaque paire, les mêmes commandes avec et sans fermeture intermédiaire donnent des fichiers finaux identiques. La comparaison entre découpages porte sur les valeurs du monde.
- Aux trois fins longues, 4 571 clés par fin, aucune clé exclusive ni différence de case ou de date dans `observations_bord`. Jun en [16,6,3] observée à 4 351 380 s. Dernières dates respectives 4 351 500, 4 351 500 et 4 351 560 s. Centres conformes au plan, rotation concordante à 10⁻¹² près, gaz consommé 163,849876 g, liquide 60 000 kg, travaux à 4 954 500 s. La copie initiale importée présente un écart de Mateo avant progression. Aucune migration générale certifiée.

## Deux écarts distincts de la marche

1. **Acquisition de Jun, majeure pour la connaissance.** Depuis J51, `Jeu.agir` avec 1 800 s ou 60 puis 1 740 s. À 4 351 500 s, même case physique de Jun [13,6,4], mais « Hors de vue depuis 08 h 15 » ou « 08 h 16 » après sauvegarde et reprise. Écart également reproduit sur main. Pour isoler la cause sur le contrôle, conserver deux avances identiques par `quarts.avancer_secondes` au pas 1 et ajouter uniquement `Jeu.etat()` à +60 quand Jun est visible. La mémoire `vie.vues.Jun.minute` passe de 495 à 496. Voir `vaisseau/jeu.py:1023` et `chantier/cameras.py:225–248`. La date de dernière image dépend d’une consultation. Aucun dévoilement d’un lieu invisible démontré.
2. **Journal, moyenne pour la reprise.** Sauver depuis J51, poursuivre ou fermer et reprendre, puis avancer de 1 800, 1 801 ou 1 861 s. La comparaison brute échoue. La différence isolée est une confirmation technique marquée rapport dans `vie.journal_recu`, 83 entrées contre 82. En carrière neuve `parole` sur main, une confirmation en continu et zéro après reprise. Voir `vaisseau/jeu.py:911–924`, écriture avant `CAM.recevoir_notice`. Maintenir la confirmation côté client, hors des rapports du monde.

## Proposition distincte de raccord avec le planning

Base composée par S2 `aaa91b0c2ba83653df5ef15a7ef84d2508913ae0` / `5191811757d1e7783fb934b12a533062fb6568ac` (parents S2 `287d4bf3`, S4 `a1891f68`). Le calendrier ajoute le paramètre facultatif `pas_fin` dans `6716b13c76ff40c01978884bdef8dd99cf3c3e9a` / `048d76429962fc2c9215a487f9da95777a4c13ff`. Le test est publié dans `8086bde30b5a95d3dfbb5886ccbd436e5235fcb3` / `761d2802ab52114ed458c45bd32e9607f4ce3ccb`. Les quatre blobs depuis la base concordent, SHA-256 du diff binaire `f1caf43acd41540e4b17f7f4702112758647ef505f56b1b6d07f9076f110e4f7`.

Sur cette tête, `python -B -m unittest -v tests.test_freinage_marche` donne un test réussi en 22,273 s, six variantes dont le témoin, zéro échec, erreur ou ignoré. Le test préparé recharge en mémoire. S1 a aussi rejoué les deux arbres avec le contrôleur et des processus séparés.

À 4 349 700 s, planifier Maud comme ci-dessus. Ordonner au capitaine via `Jeu.agir` d’aller vers la case accessible la plus éloignée, même règle de sélection que dans le test. Copier et recharger la sauvegarde de départ. Comparer 60 s d’un trait à 30 + 30 et 1 + 59 s, chaque découpage avec et sans sauvegarde et fermeture à la coupure. Rouvrir toutes les fins. Mateo passe de [14,4,3] à [11,6,3] à +30 puis [6,6,1] à +60 s.

| Coupure | Norme de l’écart de vitesse angulaire sur la base | Sur la proposition |
| --- | ---: | ---: |
| 30 s | 2,372863 × 10⁻⁸ | 0 |
| 1 s | 3,589310 × 10⁻⁸ | 0 |

À 4 349 760 s sur la proposition, concordance des positions, du volume 3D, des 4 570 observations et de leurs dates, des faits, des centres, de la rotation et des réserves. Plus de débit `marche_deja`. B et R sont identiques octet pour octet. Entre les découpages, les parcours enregistrés dans `trace` diffèrent pour Maud et, à la coupure de 30 s, pour Mateo. L’effet ultérieur de ces traces reste à établir.

**Réserve majeure pour la présence réelle.** Sur la copie de J51, Maud a un chemin vide et un `reste_marche` de 335,2 avant la consigne. À la première seconde de ménage, elle passe de [15,8,2] à [4,8,3]. La lecture des appels réels de `_aller` et `_cout_pas` compte 16 pas coûtant 55 unités pour un apport de 0,794167. État de Maud identique avec et sans instrumentation. Voir `chantier/quarts.py:963–1009`. L’arrivée prématurée est reproduite sur cette sauvegarde héritée et avec S4 seul. L’origine du reliquat et sa génération dans une carrière neuve restent à vérifier. Aucune imputation à #146 isolée.

## Passation

S00, conserver le périmètre à quai et les réserves. S0, [avis reçu et suivi de l’intégrale](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8294300123). Le [run 53219874410](https://github.com/ThomasValbret/Le-vaisseau/actions/runs/53219874410) était en cours pendant les contre-épreuves, aucune relance S1. S4, contrôler la reprise d’un reliquat sur un trajet différent. S2, conserver séparément le [cas des gyroscopes sans ergols signalé par S0](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8294357447), non rejoué par S1. S3 et S5, dissocier la mémoire de Jun de la consultation et la sauvegarde technique du journal. Les trajectoires en vol, la performance générale, les autres missions et le playtest humain restent hors de ce verdict. Aucune modification du jeu, aucune fusion.
