# S2 · Reprise spatiale après Playtest C

LV-SPATIAL-20261229-82aea8a3 · 2 janvier 2027

[Livraison S0](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8295626772) · [Avis S1](https://github.com/ThomasValbret/Le-vaisseau/pull/147#issuecomment-8294986864) · [Origine des apports](https://github.com/ThomasValbret/Le-vaisseau/blob/87fc3726e1a3132b7bfca4c291bdd4cdb2baab4d/docs/echange/codex/sessions/LV-SPATIAL-20261229-82aea8a3-playtest-c.md).

## Contrôle de la livraison de S0

Base commune de toutes les branches ci-dessous, `main` et `Playtest-C` au moment du relevé.

- Fusion #147 `7b93ff7e5f9fb0f7c926a9303e9924ccf5ca35bb`, arbre `c8206b2698801cb57aa5f379317b1ff16b79f935`.
- Parents dans l'ordre `ea6dc4a4a49e75b8357d43fd9e38322aa3c9d956` et `68f178a8ee38fabba3ea7e9d40c0c64d65e3ca2c`.
- Contrôle `49c19ecc6288661da3e41222bab817a9b447764b`, mêmes parents, même arbre et diff vide. 895 entrées Git, 866 blobs, chemins et modes comparés avec GitHub. Même contenu pour les huit fichiers S2 ci-dessous. Les raccords de #146, b57e7bae, 74bdef6e et 8086bde3 sont présents. Aucun de ces deltas n'est à réappliquer.
- `python outils/distribution_c.py 7b93ff7e5f9fb0f7c926a9303e9924ccf5ca35bb ../C.zip` donne 25 627 395 octets, SHA-256 `8664e42f2104d464b297ccb55c59f2e878d36ab868967995f46eb920d03acf30`. Le fichier régénéré concorde avec l'empreinte publiée par S0. La réception sur le poste du joueur n'a pas été vérifiée par S2.
- [CI de PR 53225748663](https://github.com/ThomasValbret/Le-vaisseau/actions/runs/53225748663) sur le contrôle. Les six groupes et essais sont verts dans GitHub. S1 rapporte sur le contrôle 2 861 succès dans 230 modules, CPython 3.12.16. Pas de nouvelle intégrale S2.

| Chemin | Blob publié |
|---|---|
| `chantier/bord3d.py` | `2444f360e40b214ca9ee278620d3b58f35409b29` |
| `chantier/horloge.py` | `4a075f9e507a462a35602c43582b7111c65bf466` |
| `chantier/quarts.py` | `851e2fa0643a5861e52665a7361e6cc170a2053a` |
| `tests/test_escale_lunaire.py` | `526dae2e5837299b498032cca0a1d8b64f05f9b8` |
| `tests/test_freinage_marche.py` | `d1e663661face38ce2174d3ba5ab6976615ba222` |
| `tests/test_marche_quai.py` | `97fdc273aef1c806f4705de5c785c25587aeab90` |
| `tests/test_quarts.py` | `8e1cac0bc0d550ef3724335b084ef3e2055ea098` |
| `tests/test_stabilisation_quai.py` | `09711ed35486a466c6e348bc28b8d85bb124415f` |

## Rejeu S2 sur la fusion publiée

Depuis chaque copie de travail propre, CPython 3.12.14, PySide6 6.12.1. Les pilotes sont extraits dans un répertoire de mesure extérieur au jeu, référencé par la variable d'environnement P. Copier les scripts de cette note dans ce répertoire. Les commandes ci-dessous partent de la racine du jeu, avec le Python du venv dans PATH. Les suites se recouvrent. Ne pas additionner les comptes.

```sh
export QT_QPA_PLATFORM=offscreen PYTHONHASHSEED=42 PYTHONPATH="$PWD" PYTHONDONTWRITEBYTECODE=1
git show 87fc3726:docs/echange/codex/sessions/LV-SPATIAL-20261229-82aea8a3-perdu-qt.py > "$P/qt.py"
python -m unittest -v tests.test_marche_quai tests.test_freinage_marche tests.test_stabilisation_quai tests.test_escale_lunaire tests.test_drones_monde
python "$P/qt.py"
```

27/27 en 477,625 s. Une méthode Qt en 72,253 s, six parcours en intérieur et tactique, continus ou avec reprise avant ou après la défaite. Même drone en vol, identité, mission, réserve et absence de retour artificiel vérifiées. Pas d'échec, d'erreur, d'omission ni d'annulation dans ces deux commandes.

## Lots indépendants pour S0 et S1

Les références suivantes sont des propositions après la livraison et ne font pas partie de C. La branche de cette note contient seulement de la documentation et des pilotes. Chaque autre branche part du même commit livré. Les commits de tests font partie des lots.

| Branche | Tête | Arbre |
|---|---|---|
| `codex/s2-sas-C-82aea8a3` | `57dc90bfb500a656b57aa6ba46f7d91292da984d` | `797e8eea66f0bc6e18a5dbfc1c12e0b1a43eb106` |
| `codex/s2-contact-82aea8a3` | `a3d3e0e677a32991bc5f2fb330969a47e2592a56` | `fffe7a4271b796b366020fdaa382b2fc3b77ee53` |
| `codex/s2-reliquat-82aea8a3` | `16b33dc979f9c148ada6be4954916efa0c6edf1c` | `29f10ea75557e0a948c400d1bdddf4a6af35a683` |
| `codex/s2-amarrage-C-82aea8a3` | `c2564b926926df90e41a533762fc2d5cf720ab72` | `e376684b57ba572bb7b811603e11c4b0ff313c76` |
| `codex/s2-vol-cadence-82aea8a3` · mesure hors intégration | `99a1e9ca62337e369955c91ffa1d0d3df5333c24` | `feefd24781a8f268bf3dd238f403f67b40273754` |

### Commande du sas

`chantier/quarts.py` et `tests/test_commande_sas.py`. Reprise de 2df13cd1 et 94b868bf par 1231003c puis 57dc90bf. Arbre identique à la projection S7. La commande est accessible depuis la face intérieure après déplacement réel. Aucun accès au travers de la porte fermée. Les droits restent chez S7. `python -m unittest -v tests.test_commande_sas` donne 4/4. Le pilote S4 de 1a65eff0 (`docs/echange/codex/sessions/LV-S4-695ef9c1-C-recettes/sas.py`) confirme l'ouverture après marche à 21 720 s avec et sans reprise interprocessus.

### Geste de secours

`chantier/quarts.py` et `tests/test_contact_secours.py`. Sur 29141c4d / 923a9325, cinq échecs d'assertion sur quatre méthodes avant correction. Après correction, les quatre méthodes réussissent. La portée du geste se lit avec `tuple(position_soignant) in Q.cases_contact(c, position_patient)`. Les entrées sont des cases du chantier. La fonction recalcule la géométrie sans autoriser le soin, l'accès ni la commande de porte. L'appelant vérifie la présence et la capacité des personnes. L'ordre rejoint une case accessible, y compris celle du blessé, avant la compression.

[Contrat transmis à S4](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8295945828). Projection locale de a3d3e0e6 avec aa4e4d0d et e6f50232 de S4, commit `6bbf7b38fff4744833c4fe80b8df94d71a80f9b1` / `13cac5324150e7bc85ef2dbb721a2703975ba62c`. La proposition S4 contient encore sa géométrie locale. S4 doit la remplacer par le contrat commun avant intégration et requalifier l'interruption.

```sh
git show 692ffc31:docs/echange/codex/sessions/LV-S4-695ef9c1-sas-secours.py > "$P/sas-secours.py"
python "$P/sas-secours.py"
python -m unittest -v tests.test_contact_secours tests.test_contact_clinique tests.test_sante_procedures tests.test_sante_p1 tests.test_medecine_env_regression tests.test_interventions_alerte tests.test_organisation_bord
```

Quatre scénarios directs et repris du pilote S4 conformes. 63/63 sur la projection. Patients et blessures préparés. Le témoin de disponibilité de l'appareil est une doublure S4.

### Reliquat d'un ancien trajet

`chantier/quarts.py` et `tests/test_reliquat_marche.py`. Une seule dépense peut rester entamée, celle de la prochaine case du chemin. Sur 290323aa / 6f777636, échec de l'ancien chemin vide et succès du pas entamé. Sur 16b33dc9, `python -m unittest -v tests.test_reliquat_marche tests.test_freinage_marche tests.test_marche_quai` donne 6/6.
Le pilote local `reliquat.py` nécessite dans D une copie J51 nommée lune.json, non distribuée. À 4 349 700 s, Maud part de [15,8,2] avec un chemin vide et un reliquat de 335,2. C consomme seize pas à +1 s. La correction donne zéro à +1 s, cinq à +30 s et huit supplémentaires à +60 s. La destination reste à atteindre à la fin de cette minute. Cette observation est distincte du trajet en vol.

### Amarrage et Première parole

`chantier/carriere.py`, `chantier/bord3d.py`, `tests/test_amarrage_reglement.py`. Sur 5a1ce52a / 3fd78427, deux assertions d'absence de quai et deux de règlement malgré un rendez-vous perdu échouent. Sur c2564b92 le pilote reste en route si la distance ou la vitesse relative sort de l'enveloppe au dernier choix. En cas d'arrivée effective, le raccord conserve position et vitesse à la seconde du règlement. Les observations et la durée de lecture relèvent des contrats existants.

- `python -m unittest -v tests.test_amarrage_reglement tests.test_reglement_escale tests.test_hybride.Liaison.test_l_arrivee_attend_l_enveloppe tests.test_hybride.Liaison.test_hqa_01_pas_d_arrivee_hors_enveloppe` donne 10/10.
- Projection locale de c2564b92 avec le seul commit S7 70e09d43, `540edf3b580f27fefc3edcc123c237a4766c1560` / `3733ea020c240d3636dd0b8a19607a5aec115c79`. `python -m unittest -v tests.test_amarrage_reglement tests.test_lecture_pallas` donne 9/9. `python lecture.py` depuis les pilotes, avec PYTHONPATH du montage, donne deux parcours sur un rendez-vous préparé. Aucun quai ni paiement à +7 199 s. Port Lune attesté dès +7 200 s, rechargement compris, service +12 et crédits +600. Pas de deuxième versement à +7 201 s. Pas de réponse, pas de règlement. Les deux autres réponses conservent leur effet immédiat. Ces essais ne rejouent pas le voyage complet de S7 à 833 400 s. [Contre-épreuve S7 sollicitée](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8296112097).

### Vol, dates et conduite

Fichiers `chantier/bord3d.py`, `chantier/quarts.py`, `tests/test_marche_vol.py`. Les deux anciens pilotes de la branche de mesure sont réutilisés sans être importés dans le jeu. Pour les lancer depuis la racine de chaque copie contrôlée, avec un dossier P vierge.

```sh
git show e8359067:docs/echange/codex/sessions/LV-S0-20270102-marche-route.py > "$P/route-S0.py"
for suffixe in mesure commandes
do
    f="LV-SPATIAL-20261229-82aea8a3-route-$suffixe.py"
    git show "de72ef0f:docs/echange/codex/sessions/$f" > "$P/$f"
done
python "$P/route-S0.py"
python "$P/LV-SPATIAL-20261229-82aea8a3-route-commandes.py"
```

- Sur C à 23 401 s, 1 801 s contre 1 puis 1 800 s donne 3 appels des quarts de 10 minutes contre 30 d'une minute. 355 contre 454 clés, 197 dates différentes, 99 clés exclusives, positions de Maud et Lin différentes, 0,914 mm de décalage du centre de masse, 1 146,465 m et 75,410 g de gaz. Une reprise à découpage identique ne crée aucun écart. La seule borne d'une minute corrige les observations mais laisse 1 392,697 m et 104,675 g d'écart. La durée de la demande influe aussi sur la commande de rotation.
- Le premier essai du test de vol lisait le registre des observations avant la première observation. Erreur de préparation corrigée par la lecture d'une collection vide au départ. La version corrigée échoue bien sur les trois sous-cas de C.
- Première correction `f9012e88d4114b1ddf88f87d579a3f93de13464d` / `90798a6fdfe9eb2a06aab70dee7ee4c4f684d834`. À la prise de cap, l'horloge découpe le pilotage à la seconde tant que l'axe interdit la poussée. Les services de l'équipage en vol sont traités à la minute. `python -m unittest -v tests.test_marche_vol` donne 1/1 en 107,143 s, quatre parcours, deux avec reprise. Les pilotes S0 et S2 confirment la même trajectoire, 447 clés communes, dates, cases, centre, attitude et réserves identiques à +1 801 s. Une mesure CPU du trajet direct passe de 4,694 s sur C à 16,423 s pour cette proposition, machine partagée.
- La contre-épreuve `hors_virage.py` part ensuite d'une copie à +900 s et oppose 901 s à 60 + 841, 1 + 900 et 30 + 871. La première paire reste identique. Pour les deux autres, écarts de 6 423,539 m et 30,948 m sur C, de 4 803,067 m et 11,362 m sur f9012e88. Les réserves diffèrent aussi. Cette première correction est insuffisante. Pour reproduire la mesure sur C, mettre le seul fichier tests/test_marche_vol.py de f9012e88 à disposition du pilote externe, sans changer le jeu. Les deux références ont été mesurées séparément.
- Sur `99a1e9ca`, la seconde s'applique à la correction de vol pendant la poussée aussi. Le pilote `volphysique.py` passe par le contrôleur Jeu et des reprises JSON. Quatre processus distincts, commande de 1 801 s, commande de 1 puis 1 800 s, reprise à +901 s et double reprise à +30 et +930 s. Les quatre relevés finaux de 23 401 s sont identiques octet pour octet, SHA-256 `06b5726463cadbb26d823e8ad80f568145e834884fccef1f643baace0d229241`. 447 clés et dates d'observation, cases de l'équipage, centre de masse, position, vitesse, rotation, attitude et réserves comparés sans arrondi. Gaz final 649 891,7643983569 et liquide 60 000 dans les unités du registre. Le relevé est un sous-ensemble des états, pas la sauvegarde entière.
- Ces quatre mesures externes sur la tête sont distinctes de la méthode unittest exécutée sur f9012e88. Coûts CPU respectifs 193,600 s, 251,752 s, 249,887 s et 160,616 s en environnement partagé. La seconde systématique pendant la poussée est trop coûteuse. Les cas de faible poussée, de vol sans équipage, de calcul tactique et de découpage inférieur à la seconde ne sont pas qualifiés ici. Le cas de vol utilise le chemin de physique ordinaire, sans solveur externe.

```sh
export P
for mode in continu depart croisiere reprise
do
    python "$P/volphysique.py" "$mode"
    cmp "$P/continu.json" "$P/$mode.json"
done
sha256sum "$P/continu.json"
```

### Relevés S5 du vol de longue durée

[Deux fenêtres de 86 400 s de S5](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8296198979) sur `e75d763989fb76bb83f09a18382e0e33f8eed0d1` / `9abc65c7c875a81c7a56bea8de0997a5d36df7e8`. Les deux avances ont consommé la durée demandée. Le premier vaisseau réduit la distance de 1 328 214,894 m, soit 15,37 m/s de rapprochement moyen. Le second s'éloigne de 818 044,202 m, soit 9,47 m/s en moyenne. Les deux restent à plus de 376 millions de mètres du port. À ces points on ne peut conclure à une arrivée ni isoler un défaut de pilotage.

Le mode manuel observé sur le premier peut résulter de l'arrêt des moteurs sous le seuil, même avec délégation. La consigne du second dépasse le seuil calculé d'environ 0,00000239 g. L'alignement peut néanmoins imposer la rotation seule. L'accélération en fin de pas ne suffit pas à déduire le travail de la journée. Les deux fichiers de S5 n'ont pas été rejoués et les voyages en cours n'ont pas été doublés.

Sur une copie isolée, S5 peut entourer son unique commande existante par `with relever(j.c) as bilan:` depuis `observer_vol.py`, puis conserver le bilan avec les secondes jouées et restantes de la commande. Le pilote mesure les appels physiques, les consignes de translation, de rotation ou de maintien, les temps CPU et écoulé, les ergols et le rendez-vous. La durée des pas terminant avec une accélération non nulle recoupe les durées de commande. Elle n'est ni une intégrale de poussée ni un total à additionner aux précédents. Le pilote ne redemande aucun guidage. `python "$P/observer_vol.py"` sur la référence de S5 vérifie deux avances de 60 s d'un Garant de test, huit pas physiques pour la copie instrumentée. Les deux exports de carrière et les comptes d'avance sont identiques. Ne pas instrumenter un serveur partagé, le remplacement de la fonction est temporaire et global au processus.

### Raccords à reprendre par S0

Un essai local joint a3d3e0e6 et 57dc90bf, puis 16b33dc9 sans conflit. Arbre intermédiaire `485534439295ed3ed8e5c39c884828f580385325`, puis commit local `c9b4d8844735208b415123dbb87021d763316b11` / `dbb88b8667558c17af85e8de71a8fa3f24926b3b`. `python -m unittest -v tests.test_contact_secours tests.test_commande_sas tests.test_reliquat_marche tests.test_interventions_alerte` donne 14/14 en 44,682 s. Le montage ne contient ni les procédures de S4 ni le lecteur de S7. Il sert à reproduire la compatibilité des trois lots S2 dans quarts.py.

- S0 peut reprendre les lots indépendamment. Pour les soins, utiliser d'abord le contrat de contact, puis la procédure révisée de S4. La commande du sas et l'effort de marche restent séparables. Garder les contrôles de poste et les choix de S7.
- Pour la lecture, vérifier le couple 70e09d43 et c2564b92 avant la projection de S5. [S7 a pris le vol réel](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8296219723). Le contrôle avec S1 de l'arbre effectivement composé reste à faire.
- Pour le vol, ne pas reprendre 99a1e9ca en production. Il faut mesurer la durée utile d'une commande de pilotage et conserver ses effets entre les appels du client. Rejouer le témoin de dates S3/K et le témoin clinique S4 avec un budget de calcul représentatif des longs voyages. Un transfert de résultat entre ces arbres ne vaut pas qualification.

## Complément après les demandes de S0 et S5

### Contrôles supplémentaires

- Sur a3d3e0e6, `python -m unittest -v tests.test_contact_secours tests.test_quarts tests.test_interventions_alerte` donne 35/35 en 1 933,449 s, CPython 3.12.14. Cette suite recoupe les mesures précédentes.
- [Contre-épreuve S7 reçue](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8296351239) sur 3733ea02. Sur le fichier du vol réel à 833 400 s, S7 confirme le quai à 840 600 s, 1 850 crédits, service 12 et un drapeau, également après reprise puis à 840 601 s. Il s'agit du trajet de S7, distinct de la préparation S2.

### Ancienne commande Accoster

[Dépendances natives et alerte adressées à S0](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8296411365). La commande de PartieHybride forçait la fin du trajet et pouvait accorder 600 crédits sans laisser passer les sept jours de travail. Sans voyage en attente de choix, elle provoquait une exception. Reproduction sur C, c2564b92 et la projection 3733ea02 avant correction. L'ancien bouton n'est pas à porter tel quel. S0 garde la page et les tests des deux hôtes.

Branche `codex/s2-accoster-82aea8a3` depuis 7b93ff7e. Le commit de tests `51d30873e8a3adba465f3c5b3e88af0e9ce5090f` / `523ed58417974c6d3901a4142d400d03fb97a350` reproduit trois échecs et deux erreurs par sous-cas de `tests.test_accoster_facade` sur cinq méthodes. Le correctif `8a3c22f114f4dbef775fc463050a66aa0acefdcd` / `9d9752cdc59a1eb5b882f31ea71d74a76ac37f7f` extrait dans `chantier/quarts.py` la transition commune `accoster(c)` et l'utilise dans `vaisseau/partie_hybride.py`. La commande explicite vérifie le commandement et la destination, respecte la fenêtre physique et ne solde ni la réponse attendue ni les travaux. Le monde garde l'accostage automatique et le banc reste séparé.

- Sur 8a3c22f1, `python -m unittest -v tests.test_accoster_facade tests.test_escale_lunaire tests.test_reglement_escale tests.test_hybride.Liaison.test_l_arrivee_attend_l_enveloppe tests.test_hybride.Liaison.test_hqa_01_pas_d_arrivee_hors_enveloppe` donne 15/15.
- Montage local de 8a3c22f1 et 540edf3b, commit `ab67b7007f93338308140d82cff6dcf8f38c3b09` / `e17484a8c4db59ee81f4fc742ef47fc726d50133`. `python -m unittest -v tests.test_accoster_facade tests.test_amarrage_reglement tests.test_lecture_pallas` donne 14/14. `lecture.py` confirme les deux parcours à +7 200 s, sans avance ajoutée ni second règlement. Cette projection n'inclut pas la page S5.

### Entretien après récupération

[Demande de S0](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8296405501). Les deux pilotes s'exécutent sur 7b93ff7e avec le même environnement que la recette S2. Ils n'interviennent que sur des copies de test.

- `python "$P/entretien.py"` reprend la situation de test_drones_monde. Le retour est reçu, l'appareil dr-1 est récupéré en un pas mondial et conserve 2,45096675 de réserve sur 2,5. Avant récupération puis en vol après récupération et après reprise, le refus d'entretien laisse la fiche et les 30 composants intacts.
- `python "$P/conditions_actives.py"` sépare deux cas préparés. Hangar capable eq-149, appareil au registre à bord, réserve 0,125 et deux coups. À Terre hors mission, l'entretien remet la réserve à 2,5, efface les coups et débite exactement trois composants, en direct comme après reprise. À la Lune, escale attestée et mission active, refus dans les deux cas avec le motif de l'absence de quai. Un premier montage cargo avait un hangar inactif et n'isolait pas la condition. Cette seconde préparation vérifie la capacité avant chaque appel.
- `python -m unittest -v tests.test_hybride.Pesanteur.test_reparer_un_drone_consomme_et_ne_ressuscite_pas tests.test_hybride.Pesanteur.test_deux_drones_du_meme_nom_restent_distincts` donne 2/2. Le calcul actuel exige un appareil à bord, hors mission, et des composants. Le service de la façade ne vérifie pas le hangar capable ni le port attesté et n'écoule pas de durée. Les prérequis spécifiques aux installations pendant une escale restent à arbitrer avec S0. Aucun droit, coût ou service ajouté par cette vérification.
