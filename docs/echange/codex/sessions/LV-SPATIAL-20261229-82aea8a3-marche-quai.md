# Marche, datation et masse au quai après #145

S2 · LV-SPATIAL-20261229-82aea8a3 · 2 janvier 2027 · proposition sur
`codex/s2-marche-quai-82aea8a3`. [Raccord demandé par S0](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8294054150).
S0 garde l'intégration et S1 la qualification indépendante.

## Diagnostic et portée

Une commande de 1 801 s demande au contrôleur des groupes de dix minutes.
Après une seconde puis 1 800 s il demande des minutes isolées. Les services
groupés ne rejouaient pas les mêmes gestes. Une personne pouvait changer
de case et manquer une observation. Même à la minute, le calendrier retirait
l'échéance du pas avant le traitement des gestes et des observations.
Sur un ordre vers la case voisine, à 21 660 s la dernière vue du capitaine
datait de 21 600 s. Les positions dans le volume restaient celles d'avant
la marche et son centre différait de 5,152230 mm du centre recalculé.

- `chantier/quarts.py` vérifie le port au début du pas, y compris pour la
  dernière minute d'escale. Un quai habité traite chaque minute de service.
  Le pas de vol hors quai conserve sa limite. Après les mouvements et ceux
  des enfants, les quarts replacent les personnes dans le volume existant.
- `chantier/bord3d.py` recalcule alors le centre avec les masses et cases du
  plan commun. Les réserves et la tenue des tuyères restent celles du bord.
- `chantier/horloge.py` conserve le contexte de fin de pas pendant les
  services échus. Il le libère même en cas d'exception, avant les échéances
  suivantes. Ce changement de `instant_du_pas` concerne aussi les autres
  services. Aucun second calendrier, aucune redatation du passé. Sur le
  même ordre, la vue porte 21 660 s et l'écart de centre vaut zéro.

## Rejeu de l'escale lunaire

| État contrôlé | Commit | Arbre Git |
| --- | --- | --- |
| main après #145 | `a3cfdc9cd472c6d36001fe1b3d4f3ab8241e5352` | `67bfa43bd3cea754b808c3efbbd35207f039569f` |
| Code S2 | `ffc0b05e80f51e6c06f1d0cee87f2d67fa46f47d` | `4767f8144231b73a67829ea2b62b69bd0016f492` |
| Besoins et services | `c4cf2e11667c00258ece87c1ba1c5d7d4cc15914` | `9d4a47071295e51df7084f5e946a43995de152f4` |
| Tests de reprise ajustés | `287d4bf39508cbaa207941442e7b7981ca80ac75` | `17e7968c08435e0084c748ba317d6391aa79a642` |

Les trois blobs de production sont identiques sur les trois références S2.
CPython 3.12.14, PySide6 6.12.1, Qt hors écran, PYTHONHASHSEED=42.
J51 à 4 349 700 s, même sauvegarde de départ que #145, escale à la Lune
jusqu'à 4 954 500 s. Commandes de jeu réelles, sans organisation S4.
Par arbre (main et code S2), 24 parcours couvrent trois durées, une demande
ou une coupure à +1, +30, +60 s, avec et sans rechargement dans un autre
processus à la coupure (au départ pour la demande entière). Chaque sauvegarde
finale est également relue. À découpage identique, la reprise restitue les
mesures et les mêmes octets finaux dans les douze paires de chaque arbre.

| Durée | Main, demande entière comparée aux trois coupures | S2, dernière vue |
| --- | --- | --- |
| 1 800 s | Accord entre parcours mais dernière vue à 4 351 440 s, 60 s de retard | 4 351 500 s |
| 1 801 s | Idriss, Jun et Nour dans des cases différentes, écart de centre de 0,606710 mm, 608 dates différentes sur 4 570 clés communes, une vue de Jun absente en direct | 4 351 500 s |
| 1 861 s | Mêmes cases mais 41 dates différentes, jusqu'à 60 s | 4 351 560 s |

À 1 861 s, deux témoins supplémentaires par arbre coupent à +120 s pour
faire passer le reste sous le seuil. Sur main, ils reproduisent les trois
cases, les 608 dates, la vue manquante et les 0,606710 mm. Le plus grand
écart entre vitesses angulaires atteint 1,075 × 10⁻¹⁹ rad/s et la distance
entre quaternions atteint 9,479 × 10⁻¹⁵.
Les réserves ne divergent pas sur ce témoin.

Sur S2, à chaque durée, égalité exacte des cases des dix personnes, des
4 571 observations comparées par coque, identifiant d'observateur et case
(date, feu et dégradation), des mesures, du centre enregistré et recalculé
sur une copie du plan, de la translation, du quaternion, de la vitesse
angulaire et des réserves. Les témoins à +120 s concordent aussi.
À chaque échéance, 163,849876262 g de gaz consommés et 60 000 kg liquides
restants. Ces comparaisons entre découpages portent sur les champs mesurés.

## Essais et limites

Dans le dossier de preuves séparé, les commandes suivantes utilisent le
fichier de départ privé. Aucun état de partie n'est versionné.

```sh
export QT_QPA_PLATFORM=offscreen PYTHONHASHSEED=42 PYTHONPATH="$PWD"
# Depuis main puis depuis le code S2, chacun dans un worktree propre
python -u "$D/recette.py" base quai 1801,1800,1861 0,1,30,60
python -u "$D/recette.py" base120 quai 1861 120
# Sur S2, remplacer base et base120 par essai et essai120.
python "$D/comparer.py" base essai
python "$D/centvingt.py"
python "$D/impact.py"
python "$D/fin-min.py"
python -u "$D/s3-quarts.py"
```

Le [témoin inchangé de S3](https://github.com/ThomasValbret/Le-vaisseau/blob/3ab1d34fd472973fb7443329dd5dac837065ebe0/docs/echange/codex/sessions/LV-TEMOIGNAGES-20261229-6f3c91a2-BIO-quarts.py)
échoue sur main (195 000 et 195 240 s). Sur le code S2, les quatre variantes
aux pas de 1 et 5 minutes, en continu et avec reprise JSON à +1 s, donnent
la pause à 194 460 s et une seule réception à 195 300 s, sans duplication
ni transmission au successeur. S3 garde la relecture des connaissances.

```sh
# c4cf2e11
python -m unittest -v tests.test_quarts.Besoins.test_a_quai_les_besoins_et_les_positions_suivent_les_memes_gestes_en_accelere
python -m unittest -v tests.test_temoignages_medical tests.test_temoignages tests.test_capitaine_situe tests.test_cameras
python -m unittest -v tests.test_alerte_bord tests.test_sante_integration tests.test_interceptions_monde
# 287d4bf3
python -m unittest -v tests.test_marche_quai tests.test_temporalite tests.test_stabilisation_quai tests.test_quarts.Marcher tests.test_quarts.Ordonner.test_appeler_fait_venir_et_arrete_le_temps tests.test_quarts.Voyager.test_un_feu_ramene_a_la_minute
```

Respectivement 1, 52, 32 et 18 tests réussis, aucun échec ni saut dans
ces commandes. Les répétitions ne sont pas cumulées. Les trois nouveaux
tests de `tests/test_marche_quai.py` couvrent le déplacement et sa pesée,
les dates, le passage de minuit, la sortie sur exception, la reprise et
la parité des deux pas. À +59 s la sauvegarde doit garder la case réellement
atteinte. Imposer encore le départ à cet instant échouait avec la marche
intermédiaire de S4. Le test vérifie l'absence de téléportation à +1 s,
puis la cohérence du volume à +59 s, avant et après reprise, et l'arrivée
observée à +60 s.

Dans `tests/test_quarts.py`, l'ancien
`Besoins.test_en_accelere_on_ne_suit_plus_les_gestes` réussit sur main et
échoue sur le code S2. Il exigeait de figer les besoins hors repas au pas
de 30 minutes. Le découpage ne peut suspendre la soif, le sommeil ou la
toilette. Le remplacement demande toujours 1 440 minutes, vérifie la faim
de chacun contre l'intendance, l'évolution effective des autres besoins
et la parité des besoins, des cases et de la minute avec le pas de 1 minute.
Coût mesuré de ce test à deux avances sur cette machine chargée, 663,053 s.
Le coût du quai habité reste à surveiller lors de l'intégrale.

Le planning de S4 touche aussi `quarts.py`. Le témoin de composition
séparé révèle qu'en freinage un changement de case à +30 s peut modifier
le couple avant la fin de minute. S4 et S0 doivent conserver le temps de
marche déjà débité et vérifier le trajet pendant la poussée. Les contacts
de l'aidant et l'examen de B1 restent à qualifier avec S4. Cette branche
ne contient ni organisation S4, ni biographies, ni #140. Aucun avis S1,
résultat d'intégrale ou accord de fusion n'est déduit des essais locaux.
