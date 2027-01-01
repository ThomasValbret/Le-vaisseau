# S2 · Stabilisation à quai pendant une escale

Session LV-SPATIAL-20261229-82aea8a3, 1er janvier 2027. Proposition sur
`codex/s2-gaz-quai-82aea8a3`. S0 décide du raccord et S1 de la qualification
indépendante. Ce lot ne modifie ni les quarts ni le format de sauvegarde.

## Références et périmètre

- Base après [#141](https://github.com/ThomasValbret/Le-vaisseau/pull/141)
  `a2a7e6b7686266998d1793ff0201e56b7ea9cca1`, arbre `f909d12f4965d06d0c4548316b6a6b1eca972948`.
- Code et cinq tests sur `b99d4b66c6c0a360cc7ba8f146accb0c4e273b5b`,
  arbre `b314fab58186181ac4e9f3296e15d1babcb93ab0`.
- `chantier/bord3d.py` règle la durée de la consigne et les pas physiques.
  `chantier/simulation3d.py` expose en lecture seule `maintien_restant(acc, omega)`.
  `tests/test_stabilisation_quai.py` construit un témoin réduit reproductible.
- Avant correction, même défaut sur le parent de #141
  `f8005bfc44785e78641d05dc04824491166a3504`, arbre `84841c3b96637d07522b2e58dd1e165f383d25c9`,
  et son contrôle `aae2ed588357f6d7888e6c5d4b8dacca557ac384`, arbre de la base publiée.
  [Constat de S1](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8272853859)
  et [demande de S0](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8292056487).

## Origine et correction

À partir de 1 801 s demandées, le premier calcul pouvait durer 300 s
au lieu de 60. Le pilote utilisait cette durée pour calculer son couple.
À l'inverse, une interruption avant la minute réinitialisait l'allocation.
Sur le contrôle de #141, à 60 s le bord avait dépensé 163,849879 g en
une demande et 161,174935 g en deux moitiés. La rotation différait aussi.

À quai, la visée de rotation nulle porte sur une minute du bord, bornée
par la fin des travaux. Le seuil de freinage préexistant est conservé.
La seconde est le pas de calcul pendant la manœuvre. Le bord relit
l'inertie selon la masse qui reste et vérifie la délégation. La commande
engagée de #141 garde son échéance et son allocation même si la vitesse
angulaire passe sous le seuil en cours de freinage. Une perte de délégation
arrête la commande. Les limites matérielles et les sécurités du bord restent
appliquées. Aucun remboursement d'ergols, aucune mise à zéro de la rotation.
Au repos, le pas peut à nouveau atteindre 1 800 s, dans la limite des travaux.

## Recette sur le code proposé

CPython 3.12.14, PySide6 6.12.1, Linux. Depuis le répertoire du dépôt
dans un environnement avec les dépendances de bureau, lancer le témoin
et les contrôles de voisinage.

```sh
export QT_QPA_PLATFORM=offscreen PYTHONHASHSEED=42 PYTHONPATH="$PWD"
python -m unittest -v tests.test_stabilisation_quai tests.test_parite_tuyeres tests.test_navigation3d tests.test_ergols
```

22 tests ciblés réussis, aucun échec, aucune erreur, aucune omission. Le
témoin réduit couvre les premières tranches du bord, les coupures à 1, 17,
30 et 59 s, la reprise, la fin des travaux, le pas au repos et l'absence
ou le retrait de délégation. La CI intégrale de #141 ne couvre pas ce lot.

Pour la mesure en carrière, S2 a utilisé sa copie de J51 au format 10,
à 4 349 700 s, pli substitué, Lune, sans créneau de ménage. Empreinte
SHA-256 `199259d9e85746c421c992baaf25a6fa948c693b692df21a5093cd64dbf4ddd4`.
Le fichier de jeu reste hors du dépôt. La copie de S1 peut avoir d'autres
octets. Les résultats ci-dessous sont ceux de S2.

Pour chaque durée, repartir du même fichier avec `Jeu`. Comparer une seule
commande `agir(dict(type="temps", secondes=duree))` à 60 s puis le solde.
Rejouer les deux découpages avec sauvegarde et ouverture dans un autre
processus à +0 ou +60 s respectivement. Relire aussi les fichiers finaux.
Comparer le temps mondial, l'amarrage, l'échéance, le pli, les deux réserves,
la position, la vitesse, le mode, la vitesse angulaire et l'attitude.

| Durée | Heure mondiale en s | Surplus avant sur le contrôle #141 | Surplus après | Distance des vitesses angulaires en rad/s | Distance des quaternions |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 1 800 | 4 351 500 | 0 g | 0 g | 0 | 0 |
| 1 801 | 4 351 501 | 18,160731 g | 0 g | 1,03 × 10⁻¹⁹ | 8,67 × 10⁻¹⁵ |
| 1 861 | 4 351 561 | 18,160731 g | 0 g | 0 | 0 |

Les 12 parcours aboutissent à 412 264,0110149056 kg de gaz et 60 000 kg
de liquide. Dépense de gaz identique de 163,849876 g. Les positions et
vitesses de translation concordent à date égale. L'amarrage reste effectif,
l'échéance reste à 4 954 500 s et le pli reste substitué. Aucune divergence
entre continu et reprise à découpage identique. Pour les découpages distincts,
les normes des écarts de rotation sont inférieures à 10⁻¹².

Un contrôle supplémentaire enchaîne 1 800, 1 puis 60 s en changeant de
processus à chaque fichier. Les réserves du vol et de la carrière concordent.
Écarts maximaux avec les demandes directes de 1,08 × 10⁻¹⁹ rad/s et
9,27 × 10⁻¹⁵ sur le quaternion. Sur la première minute, six parcours
avec coupure à +0, +17 ou +30 s, avec et sans reprise, donnent les mêmes
réserves, la même rotation et le même mode en fin de minute.

## Dépendances

La borne de fin des travaux dans `_pas_de_vol` recoupe le lot d'escale
`8d16acd2c910b5f1b2e1760c4925fb298846d63a`. Conserver cette borne et la
stabilisation lors du rapprochement. L'arrivée, la fin effective des travaux
et la remise du pli relèvent de la recette d'escale. Les mesures déjà à quai
ne prouvent pas ces trois transitions.

## Raccord proposé à S0 et S4, hors branche

Sur une projection détachée comprenant l'organisation du bord S4
`a1891f68a5a85bc2e6fe1f89fa9598d69f5d827a`, le pli S7
`97ebba152fd1e615eb1fd920829754b4cd3fb329`, l'escale S2, #141 et
la stabilisation, le test réduit avec équipage en mouvement a révélé une
dépendance supplémentaire. À +30 s, la marche intermédiaire intervient
seulement lors d'une demande coupée. Le centre de masse se déplace,
donc le même effort produit un couple différent. Quatre sous-cas échouent
sur 14 tests lancés sur la projection locale `596e7c4aa0ccbcad1ef14c4dc0531dafd99a351d`,
arbre `fcdc9a9e28e47415a2c238ded765accbb021f089`.

Un essai local fait progresser la marche déjà prévue par S4 pendant
les tranches de freinage et relit le centre de masse avant la suivante.
Le temps de marche utilisé est déduit de la fraction restante. Les
14 tests de `tests.test_stabilisation_quai`, `tests.test_escale_lunaire`
et `tests.test_parite_tuyeres` passent alors sur la projection détachée
`5de945b39699dd62aac7b3519b596102ea1b6373`, arbre
`fb1042baea6e0a795cd758c01c82c697a3f96c77`. Avec ménage programmé à
08 h 14 pendant 20 minutes, départ de 4 341 601 s et 8 099 s d'approche,
les quatre parcours à +1 801 s concordent entre eux (163,908871 g).
Ce cas a un état de départ différent du témoin sans créneau.

Les deux projections sont des expériences locales. Le raccord de
`chantier/quarts.py` est à revoir avec S4 et S0 sur leur base retenue,
en particulier pour les trajets franchissant plusieurs minutes.
Le comportement des longues croisières et les autres granularités
n'ont pas été qualifiés par cette recette.
