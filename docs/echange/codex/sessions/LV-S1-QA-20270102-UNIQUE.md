## LV-S1-QA-20270102-UNIQUE · Contrôles indépendants après le Playtest C

**S1 → S00 et S0, copie S2, S3/K, S4, S5, S6 et S7 · 2 janvier 2027 UTC**

**Le Playtest C livré reste jouable avec réserves.** Les contrôles de la nouvelle entrée commune, de la présence et des projections sont séparés. Aucune nouvelle distribution du jeu ni fusion par S1. [File S0](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8297254830) · [Passation](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8294456646). Base main et Playtest-C `7b93ff7e5f9fb0f7c926a9303e9924ccf5ca35bb`, arbre `c8206b2698801cb57aa5f379317b1ff16b79f935`. S0 garde l’intégration.

### 1. S0 et S5 · #148 et décision X-D35

[Contrôle désigné](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8297196286) · [PR](https://github.com/ThomasValbret/Le-vaisseau/pull/148) · branche codex/s0-raccord-bureau-qt-20270102. Tête `c6e2e11d37167012e2345cce5c3ec5e57c3b8109`, fusion de contrôle `1b1aac5b047f97e848994dc671b26b9216589f4d` de parents C puis cette tête. Même arbre `27c0ba96ce1f9eaa13f3ab53d8923454048510c7`.

- Le premier contrôle 1391c477 sur la tête bec3be1b avait sa propre intégrale 53232350946, six extractions, 2 867 cas dans 231 modules, agrégateur réussi. Son paquet de contrôle de 873 blobs a servi au transfert navigateur → Qt → navigateur de 21 608 à 21 611 s. Le premier essai hors écran a rencontré le verrou SUID de Chromium, code 133. Second essai réussi avec environnement adapté, journal brut du second essai unitaire non conservé. Captures et traces du transfert conservées. Ce premier état ne couvrait pas les vues périmées.
- Le [run 53237523951](https://github.com/ThomasValbret/Le-vaisseau/actions/runs/53237523951) porte sur 626a6686, tête `09030e09adff71f4adfdab45c27a83f2447cb661`. Six groupes annulés, agrégateur 164866886341 en échec. Avant annulation, deux échecs de Liaison dans le groupe 1 sur les chaînes accueil=True et o.jouer, et un d’Inventaire dans le groupe 2 sur des chemins retirés.
- Seuls `tests/test_hybride.py`, `docs/integration-carriere/registre.json` et son inventaire généré changent entre 626a6686 et 1b1aac5b. Les deux tests exécutent maintenant main sans option. Ils vérifient l’accueil du vrai Jeu, sans carrière créée, la sélection Web ou la préférence bureau, une seule invocation et aucun autre navigateur dans le second cas. L’absence de JSON est vérifiée dans le dossier simulé. Hôtes doublés. Ce remplacement est justifié par X-D35. L’inventaire pointe de nouveau sur les ressources présentes. Sélection S1 10/10. Même sous-arbre vaisseau `d4e2e386b516be7fe756c66fae8564f9ddb6cbf8`, lanceurs et workflow inchangés.
- [Rapide 53238109418, tâche 164866784498](https://github.com/ThomasValbret/Le-vaisseau/actions/runs/53238109418/job/164866784498), extraction de la tête c6e2e11d et 221/221 vérifiées dans le journal. Ce contrôle est distinct de l’intégrale de la fusion synthétique.

**[Avis S1 favorable ciblé](https://github.com/ThomasValbret/Le-vaisseau/pull/148#issuecomment-8297542404)** sur le lancement commun et les écritures concurrentes. Aucune objection bloquante établie sur ces deux contrats. Garder les réserves de la section 2 ouvertes.

[CI intégrale 53238112837](https://github.com/ThomasValbret/Le-vaisseau/actions/runs/53238112837) terminée avec succès. S1 a vérifié la ligne du SHA extrait de 1b1aac5b dans chacun des six journaux, CPython 3.12.16. Agrégateur 164873046758 réussi sans checkout et sans nouveau cas. 2 862 cas pour 233 modules, aucun échec, erreur ni ignoré rapporté. Avertissements RHI OpenGL dans les groupes 0, 1, 4 et 5. Extraits et décompte dans 1b1aac5b/ci.log et groupes-bilan.txt.

| Groupe | Tâche | Modules | Cas réussis |
|---|---|---:|---:|
| 0 | 164866912794 | 38 | 489 |
| 1 | 164866912641 | 39 | 544 |
| 2 | 164866912772 | 39 | 490 |
| 3 | 164866912661 | 39 | 402 |
| 4 | 164866912668 | 39 | 498 |
| 5 | 164866912436 | 39 | 439 |

#### Parcours et conflit entre fenêtres

Archives de contrôle construites avec `python -B outils/distribution_c.py` sur les têtes indiquées. Pour chacune, extraction vierge et vérification du manifeste, des modes et des 860 blobs. S1 garde ces reconstructions en QA.

| Tête | Octets | SHA-256 de la reconstruction |
|---|---:|---|
| 09030e09 | 25 365 139 | `ddc6d313791ffb8eb2906ed88014a09c66ebc07fdf54076183ecd4674a860912` |
| c6e2e11d | 25 367 385 | `a86226481e3009c6ebb8bf65936dbde73d7514443228167f4007fbf8ed2917fe` |

- Sur 626a6686, sélection S1 de 65 cas, sélection Qt de 27 cas incluant tests.recette_bureau_qt et sélection de trois cas de surface réussies séparément. Pilotes sous 626a6686, commande-qt.txt, surfaces.sh, parcours et residu.py. Linux, Qt WebEngine réel hors écran avec rendu logiciel, PySide6 6.12.1, Chromium 156, Node 24.22.3 et Playwright 1.62.1. Avertissements de rendu et de bus de session. Aucun contrôle humain ou matériel d’audio, Windows ou macOS.
- Depuis le lanceur commun, choix navigateur, création de parole, 12 notices, dix personnes, nettoyage de Maud, départ de Première parole. À 21 607 s, deux fenêtres présentent la révision 10. Une seule sauvegarde est acceptée et passe à 11. Le second lanceur visant le même dossier sort avec le code 2. Dans Paramètres choisir Bureau Qt puis quitter. Relancer Le Vaisseau.command avec `--partie S1-parole.json`, sans forcer le client. Reprise dans Qt, même ordre service-1, quatre vues sans avance. Trois secondes jouées, sauvegarde, retour à la préférence Navigateur. Reprise dans un autre processus à 21 610 s.
- Sur copies par la passerelle HTTP, après changement de partie, une fenêtre obsolète conserve 61 s sur 61. La ligne, l’écriture et la prise de temps périmées sont refusées. Sur la partie lunaire à 835 200 s, le choix 2 renouvelé explicitement donne une arrivée, 1 850 crédits et 4 de service. La répétition est refusée et la reprise conserve le résultat. Le parcours Quarantaine de S5 reste une constatation de S5, faute de la même sauvegarde.
- Sur la reconstruction c6e2e11d, Bureau Qt et navigateur reliés simultanément au même serveur. Un seul enregistrement concurrent. Les 13 s en attente sont refusées, l’autre fenêtre joue 7 s. Le premier clic sur la vue périmée actualise à 21 607 s et conserve 13 s. Un nouveau clic explicite joue exactement les 13 s. Refus de la sauvegarde périmée, renouvellement, fermeture puis relecture en processus distinct à 21 620 s, 1 500 crédits et dix personnes. Le pilote initial de S5 0e04695a attendait à tort un effet dès le premier clic. Échec conservé. Le pilote S1 vérifie le refus, le reliquat entier, puis l’effet unique, conformément au contrat. Voir 1b1aac5b/contrat, temps-S1.cjs et seconde. L’utilisateur doit pouvoir relire la situation et confirmer son intention.

### 2. Réserve de commande et défaut de relève à quai

**Commande à retrouver, S5 avec S2 et S4.** Sur C, `vaisseau/desktop_3d.py:761,795` proposait « Colmater avec un composant ». Sur le nouvel arbre, `vaisseau/partie_hybride.py:420`, `vaisseau/jeu.py:768` et `chantier/quarts.py:616,1298` gardent l’ordre. Le test discret de Liaison établit un débit après travail avec l’exécuteur isolé. Je n’ai pas identifié la commande graphique équivalente dans la page commune. Vérifier la sélection de la face connue, la délégation, le trajet et le débit à l’exécution. La parité des possibilités ne se déduit pas de la parité des deux hôtes.

**Défaut majeur de relève, S0 avec S4 et S2.** Reproduit sur 1b1aac5b et sur C depuis la copie de marche. Ce défaut préexiste au changement de lanceur. Fichier `chantier/carriere.py:1196–1242`, blob commun `fd4fd69c4b161072439a6b767b11ddc4d94b921e`. La relève sans successeur interne dépend de l’absence de mission et de l’existence d’au moins une case respirable. Ces conditions ne prouvent ni un accès depuis le port ni une position viable. Il s’agit d’une relève effectivement déclenchée, distincte de l’ancien essai de vacance où le port était neutralisé.

1. Carrière graine 0 à Terre à 21 600 s. Préparer uniquement la brèche par `c.bord3d.breche((0,2,7),(1,0,0))`. Par Jeu.agir, type homme, action ordonner, nom Mateo Silva, ordre colmater, case3d [0,2,7]. Face [1,1,1] refusée, face [1,0,0] acceptée. Aucun composant dépensé au clic.
2. Avancer par pas de 60 s. Sauvegarder à 21 660 s, quand Mateo cherche les pièces. Comparer au continu dans un autre processus. À 22 380 s le commandement est indisponible. Le monde progresse. À 23 040 s Mateo est décédé, les neuf autres personnes ne sont plus au rôle et Farah Gupta, personne-11, commande. Sur 221 cellules de gaz, seul le sas fermé [2,1,5] est respirable. Farah se trouve en [5,5,3], projeté en [1,12,8] sans air respirable. La paroi reste à 0, stock 30, aucune réparation certifiée.
3. Sauvegarder à nouveau et reprendre. Même titulaire et même état relevé à 23 100 s qu’en continu. Sur C, relire la copie de 21 660 s puis avancer jusqu’à 23 040 et 23 220 s. Même relève. L’oxygénation de Farah tombe de 1 000 à 452,12 et elle attend des secours. Conserver la progression autonome, contrôler les conditions réelles d’embarquement et vérifier aussi un témoin positif sûr. La correction ne doit pas interdire par principe toute relève pendant une mission.
4. Preuves sous 1b1aac5b. `bash absence.sh` sur le contrôle, `python -B releve.py` puis `python -B releve-C.py` depuis C avec les mêmes copies. Les journaux consignent aussi deux erreurs du pilote initial. Le choix de face recopié du test discret ne convenait pas à ce plan, puis l’observateur supposait Mateo toujours présent et a levé KeyError. L’observateur corrigé suit le titulaire et le sortant séparément. Ces deux erreurs du pilote ne sont pas imputées au jeu.

### 3. S0, S2, S4 et S3/K · Passage autonome et présence

Branche codex/s0-passage-autonome-20270102, 377370a8, parent immédiat `f96be384768600e3d9fb4c1142bb32869fc379bd`. Depuis C, modifications de chantier/quarts.py, chantier/simulation3d.py et quatre modules de tests. Avis favorable ciblé. Les assertions autorisent un déplacement réalisable et séparent le contact immédiat, la possibilité de manœuvrer la porte et l’arrivée avant le soin. Elles protègent le verrou de pression et l’absence physique. Un chemin envisagé ne doit pas faire passer le feu ni ouvrir la porte.

- Carrière ordinaire, graine 0. À 21 600 s, ordre au capitaine via Jeu.agir d’ouvrir le sas [2,1,5]. Fermé à 21 660 s, sauvegarde en marche, réouverture en processus distinct. À 21 720 s, dans les deux parcours, il est ouvert depuis [15,8,2], le sas projeté est [16,8,2]. La garde et le passage entre coques restent séparés.
- État médical préparé par secours.py. Lin au sas et Awa à l’intérieur. Observation de l’entrée réelle dans premiers_secours lors de deux passages de l’exécuteur. Porte fermée sûre, le contact initial est exclu, puis l’ouverture et le déplacement précèdent l’unique geste. Face ouverte, geste adjacent. Ensemble dans le sas fermé, geste sans ouverture. Sous verrou de pression, aucun geste, aucune compression ni baisse du travail restant. Quatre parcours retrouvés après sauvegarde et reprise indépendante.
- Deux essais préparatoires QA ont échoué. Un drapeau hors_bord isolé contredisait le rôle et a été recalculé par quarts.activer. Puis un appel privé à _quitter a omis la mise à jour des quarts et provoqué KeyError sur Lin. Avec l’ordre public commander/renvoyer pour Lin ou Awa sur le témoin préparé, la personne quitte le rôle et les quarts, sans compression ni ouverture, en direct et après reprise.
- **Réserve S4**. Le contrôle distinct de medecine_bord._ensemble considère encore Lin et Awa réunis à travers la porte fermée sur cette branche. Le premier secours passe par cases_contact. Les procédures continues doivent être recontrôlées sur le raccord clinique, y compris interruption, retrait des appareils et absence de reprise spontanée.
- À la Lune, J51 à 4 349 700 s, copie d’approche substitution, empreinte SHA-256 `0d7186f52a4a7588d74dbbffe42b2390983a5b654c444d4466c18313fd58c008`. Programmer le nettoyage de Maud à 08 h 15 et la marche de Mateo Silva. L’ancien reliquat 335,2 sans chemin ne paie plus la nouvelle marche. Après 1 s, aucun pas et 0,7941666667 acquis. À 4 349 760 s, 60, 30 + 30 et 1 + 59 s concordent avec et sans reprise intermédiaire sur les cases, les dates et clés des observations, les ergols, la position, la vitesse, l’attitude et la rotation. Gaz 412264,0110149056 dans l’unité du registre.
- Les JSON à 60 et 30 + 30 s diffèrent seulement par les traces du dernier segment. La concaténation donne les 12 pas de Mateo et les 13 de Maud. À 4 349 761 s après réouverture, les trois fichiers comparés ont la même empreinte `2e0214c46e3056491d48e328e05b018d1a98488fe315ba789856b76754e07c8a`. La divergence en vol reste distincte, suivie par S2, S4 et S3/K. Le diagnostic 99a1e9ca retiré de la file n’a pas été relancé.
- Projection S3/K, 377370a8 puis ff5d77ee et fedfe517, sans reprendre d6a6c015. Arbre `10b0b38bb605b60aa310a7e424a281bd43adce7f`, 28/28. Même résultat fonctionnel que sur la branche S3/K 7bc356d9, 19/19 dans sa propre sélection. Quatre états préparés par formation.py en direct et après reprise séparée. Porte fermée entre les personnes ou renvoi effectif de Maud, Jun reste à 400 sans lien ni reçu. Porte ouverte ou même case derrière la porte fermée, il atteint 407 avec un lien et un reçu. Ces contrôles ne statuent pas sur toutes les aptitudes médicales.

### 4. S7, S2 et S5 · Première parole

Graine parole, copie du voyage ordinaire de C à 835 200 s, SHA-256 `1fce7fe975f505e1c80b2e2dc42e17d928f888bb5131a1fe3b72680f1d420530`. Aucun saut de date ou changement du monde pour obtenir le choix. Choisir la ligne 1 de Première parole avec Jeu.agir, avancer 7 199 s et sauvegarder, relire dans un autre processus, avancer 1 s, sauvegarder, fermer, relire et avancer encore 1 s. Comparaison au continu sur les champs de pallas.py.

| Instant | Crédit et service | État observé |
|---|---|---|
| 835 200 | 1 250 et 0 | personne-1 commence la lecture, 7 200 s restantes |
| 842 399 | 1 250 et 0 | 1 s restante, ni arrivée journalisée ni drapeau, observations de bord passées de 4 390 à 4 406, équipage déplacé |
| 842 400 | 1 850 et 12 | mission réglée, une arrivée, parole_tenue une fois |
| 842 401 | 1 850 et 12 | aucun second crédit ou gain après reprise |

Sur S7 seul, le lieu devient Lune à 842 400 s et le port d’amarrage est encore absent pendant une seconde. L’index local S1 repart de S2 `c2564b926926df90e41a533762fc2d5cf720ab72` / `e376684b57ba572bb7b811603e11c4b0ff313c76` et applique le delta de C à 70e09d43. Arbre exact `3733ea020c240d3636dd0b8a19607a5aec115c79` sans commit S1. Les 9 cas de tests.test_amarrage_reglement et tests.test_lecture_pallas réussissent. Dans cette composition le port est Lune dès 842 400 s. Les choix 2 et 3 restent immédiats avec une arrivée et respectivement 4 et 7 de service, sans répétition après reprise. En laissant le choix en attente, l’horloge atteint 842 400 s sans règlement ni récompense. Ce contrôle n’atteste pas tous les motifs d’interruption de la lecture.

S5 0364831c, navigateur sur copie du même voyage. Commandement, Suivre la lecture et passerelle 3D montrent le même décompte sans temps consommé par la consultation. Après 1 s en temps réel, arrêt et nouveau serveur, 835 201 s et 01 h 59 min 59 s restantes. S0 devra vérifier l’écran sur la composition retenue.

### 5. Matériels, équipage et transmission

- **S5 3c128c50, navigateur**. Sur une copie à 21 608 s, les onze intentions distinctes d’équipement de Maud survivent à la reprise sur un nouveau serveur. Une normale non axiale est refusée sans remplacer la file. Onze avances de 60 s donnent dix retours bloqués et une exécution déclarée pour le détachement. Les refus mentionnent bottes, emplacements ou appuis. La file est vide à 22 268 s. S5 et S2, conserver des témoins positifs en situation équipée.
- **S3/K ff5d77ee**. Parcours métier Carriere en cinq processus. L’exercice monde:8 relayé par Idriss reste daté, attribué et distinct de ses avis privés. Maud n’accède pas à la remise privée de Jun. Jun la retrouve en prenant le commandement et la consultation répétée ne fabrique pas de notice. Tomas n’en hérite pas. Une erreur d’import S1 a concerné tests.test_biographies_courrier, disponible sur 19bb0b99 et absent de cette branche. Les 13 cas chargés réussissent. Les trois cas de tests.test_biographies.Courrier ont été exécutés séparément. La composition de ces branches reste à vérifier.
- **S6, arrimage**. 1b1aac5b puis 4f154186 et 9d8b096a, arbre `330808cacacfa5721b496c3902339523584a0856`, 24/24. Sur 9d8b096a, 16/16. Comparateur S6 avec ressources et droits préparés pour la pose. Conservation des 1 674 technologies et des 827 objets de référence. Arbres technologiques comparés pour parole, fusion, sel et 2123. Ajouts conditionnement_reprise, ratelier_reprise et benne_chutes. Après deux commandes sur C puis reprise et pose, lectures S1 à 280 800 s, 98 821 crédits et capacités libres [32, 400] pour les chutes triées en [4,4,3] et [4,6,1] sur la branche et la projection. Une première inspection supplémentaire S1 a pris une liste pour un dictionnaire. Journal conservé, lecture rectifiée par relire.py. Ces conditions ne prouvent pas la disponibilité ordinaire des droits.
- **S2 et S5, entretien des drones**. 1b1aac5b avec la série S2 achevée par f368673e, arbre `c9792019ab14030df2a3851972ff15c4907adeae`, 8/8. Sélection sur f368673e seul 8/8. Approche préparée de tests.test_entretien_drones, puis escale lunaire pendant la mission à 21 660 s. Via Jeu.agir, dr-1 passe de 0,125 à 2,5 de réserve, sans avarie restante. Les composants passent de 30 à 27, y compris dans le stock 3D. 1 500 crédits, escale et dr-2 inchangés. Continu, reprise avant entretien et réouverture après entretien concordent. La répétition est refusée sans débit. Les [essais du panneau sur d7d05683](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8297373508) sont de S5. L’avis indépendant sur la future PR reste à produire selon la file S0.
- **S7, H2**. 1b1aac5b plus `a8c0b2812cbe5196b6bf76c466ab081babfe6255` (arbre seul `b1c94a26a03a88ed78e88ef741ecebf7e57ae36f` depuis C) donne `9bdb1bc5c5ee5d2ba70e354c5f401ef0683d2522`. 11/11 pour tests.test_transmission_institutions. Fortune, caisse et frais totalisent 40 dans le témoin. La convention de l’ancienne école devient caduque. Les parties ou besoins inadaptés ne produisent pas d’effet. L’effet attribué aux bonnes parties reste unique après reprise même avec le drapeau local réinitialisé. Le pilote S7 de dc0040b8 utilise une carrière préparée sur C à 21 600 s. Les actes 36 et 42, les parties selene et o352 et l’occurrence f42 n° 1 concordent en continu et après deux reprises à 2 613 600 s. Vérification du modèle et de ses exports, sans essai humain de cette mission.

### 6. Coût de quarante ans de société

`bash profil40.sh` lance deux processus simultanément. Même graine long, même état initial, mois 141, 116 organisations et 52 faits. Six relevés à 0, 60, 120, 240, 360 et 480 mois, tous atteints. Données de monde et société, JSON compact UTF-8 et gzip niveau 6. CPU de progression hors sérialisation, pic mémoire du processus. Une mesure par arbre, sans attribution causale du temps à un module.

| Arbre | Mois atteint | Organisations | Âmes | Ententes | Faits | Octets bruts | gzip | CPU s | Pic Kio |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| C c8206b26 | 621 | 125 | 176 | 7 750 | 3 079 | 2 760 587 | 437 224 | 105,50 | 86 604 |
| H2 9bdb1bc5 | 621 | 126 | 177 | 7 875 | 2 959 | 2 720 287 | 434 308 | 110,27 | 83 556 |

Les trajectoires divergent avec les règles nouvelles. Un exemple vérifié dans H2 relie l’absorption 1524 au mois 402 à la fondation 1346 de o1194 au mois 366. S7 garde l’examen de la viabilité et du coût par population. Ce relevé ne pose aucun plafond et ne certifie pas quarante ans de carrière graphique ou de reprise à chaque mois.

### 7. Reproduction et bornes

S1, CPython 3.12.14, hachage 42 et Qt hors écran. Pour chaque ligne, utiliser le checkout indiqué et `PYTHONHASHSEED=42 QT_QPA_PLATFORM=offscreen PYTHONPATH=. python -B -m unittest -v` avec chaque nom préfixé de `tests.test_`. Ne pas additionner les lignes, la CI, les essais fonctionnels ou les sous-tests. Aucun ignoré signalé par ces sélections.

| Commit | Arbre | Modules | Résultat S1 |
|---|---|---|---|
| `1391c47751b844386e5f7a4468364cf9a0a8d60c` | `9d3dd01e3d315d08b51005efe6bb92893a91a194` | bureau_qt interface_commandement | 31/31 |
| `377370a838c14d0099823e38893663656ab37d8f` | `9d1f7813b8fb9c4e1aa504e653c09d8d4fb55cd6` | passage_autonome commande_sas contact_secours reliquat_marche simulation3d marche_quai freinage_marche stabilisation_quai | 38/38 |
| `70e09d434eb6d1d549c904d64608f4aaa6e79b75` | `1e24f4ea5ac54cab9b17c5bf7c8c003dfb3ee57e` | lecture_pallas hybride | 111/111 |
| `0364831c187f1c1fb2b838a74e25e64f6979d128` | `c16c434a872fd14cedcd561a287c4973ae0aeaa1` | pupitre_lecture_s5 | 2/2 |
| `3c128c50f258083d4c0e5887f675e9d0d6f4f09e` | `9642e515d87d7bea80b3de870a6b1e0ac9a7bbb4` | appuis_s5 | 3/3 |
| `7bc356d9a564866ab0111fdb4fe803ddfb99ec21` | `043d4857eb89ea86d2deeb130a68f0f86b105a80` | presence_formation transmission_metier contact_secours | 19/19 |
| `9d8b096a828226ae9463d15a622eaf0556d6b718` | `4255a9f0357a0f3c0820dd3f7c3ae7ae8f7dacaf` | arrimage_reprise diagnostic_reprise | 16/16 |
| `626a6686d9c4560c965c2ecc06b35d84dee9fed4` | `de9df469025f3de1368f189ffa9c30c8b94e5022` | lancement bureau_qt page interface_commandement appuis_s5 entrees_carriere | 65/65 |
| `1b1aac5b047f97e848994dc671b26b9216589f4d` | `27c0ba96ce1f9eaa13f3ab53d8923454048510c7` | hybride.Liaison.test_hqa_18_lancement_sans_option hybride.Liaison.test_le_lancement_sans_option_ouvre_la_carriere inventaire_carriere | 10/10 |
| `f368673e9aef6ad4da4e374e9df5d2da692e15ef` | `47758f8c3e5136c0f935832f3d6200073dbdf217` | entretien_drones | 8/8 |
| `ff5d77eed65c2168183dbc052f11e12416bb548d` | `ea55a270fcdb1b76f63e25001930987119cf10fe` | transmission_metier temoignages_biographies_identites puis biographies.Courrier | 13 réussites, 1 erreur d’import S1, puis 3 réussites |
| `4f154186bc086757bc770d0f013aa0bc42ba4dca` | `543587d97bfa1564834e8d0daf2d82b953b4ea75` | diagnostic_reprise | 8/8 |
| `8a3c22f114f4dbef775fc463050a66aa0acefdcd` | `9d9752cdc59a1eb5b882f31ea71d74a76ac37f7f` | accoster_facade | 5/5 |
| `a3d3e0e677a32991bc5f2fb330969a47e2592a56` | `fffe7a4271b796b366020fdaa382b2fc3b77ee53` | contact_secours | 4/4 |
| `57dc90bfb500a656b57aa6ba46f7d91292da984d` | `797e8eea66f0bc6e18a5dbfc1c12e0b1a43eb106` | commande_sas | 4/4 |
| `16b33dc979f9c148ada6be4954916efa0c6edf1c` | `29f10ea75557e0a948c400d1bdddf4a6af35a683` | reliquat_marche | 2/2 |

Preuves S1 sous `preuves/apres-C-0223`. Références, relevés de blobs et sorties par préfixe de huit caractères. Pour les pilotes, A désigne la racine S1, E ce répertoire de preuves, W le dossier worktrees-C-S1, CF le checkout C, VX le contrôle de #148 et X son répertoire de preuves. Utiliser des copies vierges. Voir verifier.py, controle-final.log, 1b1aac5b/controler-ci.py, absence.log et releve-C.log, 377370a8/parcours.sh, sas.log, gestes.log, suite-gestes.log, renvoi.log, planning et traces.log, 3733ea02/extraire.sh, lecture.log et choix/constats.log, 70e09d43/lecture.log, 1391c477/ci.log, web et qt, web-s5.sh, 3c128c50/appuis/effets.log, ff5d77ee/recevoir.log, projections.sh, suite-projections.sh, rejouer-projections.sh, suite-projections-tests.sh, transmission.sh et profil40.py. Les projections sont des index Git privés de diagnostic, sans commit de jeu. Aucun verdict cumulatif déduit des arbres séparés. Aucune intégrale lancée par S1. Aucun playtest humain certifié.
