# Playtest C · Preuves S5 de la passerelle

Session LV-S5-20261231-A61E. Branche de preuves codex/s5-playtest-c-recette-a61e, hors jeu et hors qualification. Ne pas inclure les pilotes ni leurs sorties dans le colis. S0 fixe les références et publie le jeu. S1 garde son indépendance.

## Inventaire de reprise au 2 janvier 2027

Les fichiers branches.tsv et arbres.tsv recensent les 40 couples branche et tête S5 observés localement ou publiés et les 71 copies de travail recensées hors branche de preuves et espace de départ. Le relevé précède ce commit de preuves. Une ligne détachée est une copie de travail, jamais une instruction de fusion. Les traces de parties, sorties de laboratoire et profils ne sont pas publiés. Les anciennes reprises de #127, #131, #138 et #143, dont les refus et les dialogues, ne sont pas à empiler sur C.

Base #145 a3cfdc9cd472c6d36001fe1b3d4f3ab8241e5352, arbre 67bfa43bd3cea754b808c3efbbd35207f039569f. Les correctifs ci-dessous sont déjà repris sur C1.

| Ordre avant C1 | Portée et dépendances |
|---|---|
| 1. e5ffc564 après S4 | Pupitre, briefing, commandes et bascule des représentations, menus de bord S4 conservés. Dans vaisseau, accueil.js, jeu.html, jeu.js, pupitre.css, pupitre.js, rendu.js, volume.js, serveur.py, illustrations/ciel.webp et quart.webp. Test tests/test_pupitre_s5.py. Remplace d124b9b. |
| 2. 9a3a0426 | jeu.py, tests/test_confirmation_s5.py. Une confirmation de sauvegarde reste locale à la console. Une lecture ou sauvegarde ne doit pas créer de pièce de renseignement. Équivalent de b47d7c0. |
| 3. 73a0eb67 | jeu.js. Afficher l'indisponibilité des réponses quand le titulaire ne peut commander. Équivalent de eef7d11. |
| 4. 5fd44562 | jeu.py et tests/test_reprise_port_s5.py. Lire la réserve commune à quai par munitions.etat, sans construire de vaisseau d'exercice. Recouvre e75d763 et b51ee37. |
| 5. 1b1f8d7c | jeu.js. Clé lieu et pesanteur de S4 f1feb63d, une fois seulement. |
| 6. 869b9892 après les modules industriels S6 | jeu.py, jeu.js, tests/test_fiche_materiel_s5.py. Catalogue autorisé, physique et industrie.fiche. Conserver AME.valeurs et les effets fabriqués lors du raccord. |

Les cinq premiers deltas sont sur codex/s5-playtest-c-raccord-a61e à 1b1f8d7c84907cff21c035a3b3b6f1ea624e1272, arbre 7be78ccd8148ed46e8352371fc4e543807250125. Exclure le parent de projection S4 30d86544030ce2c1bf4c8da516c13c3cc17bade8, arbre 1e88d1e440ceca4a77d3b88e95630793dd6d656e. La fiche est sur codex/s5-playtest-c-materiel-a61e à 869b9892af1c32ef2a139469e8faedabf13b6d6d, arbre 625bd04f1355793a8f1f04172fb476fbeb4b840d, base 1c3b05de453bdac354b5aa8f142314a78eeb584d, arbre da87667a3778767bf767ef77bb0a5e562a1a5251. Les projections locales préparatoires e2578ecc et cf72f27d n'ajoutent aucun correctif de production.

## Reproduction sur l'archive extraite

C1 est la composition de diagnostic de S0 sur codex/s0-playtest-c-raccord1-20270102, c3806e0376a123a651b69544d36039a2707bf7e9, arbre 2825c911a643b8aecd92ad5a169b4fa401bdab73. Son parent #146 est ea6dc4a4a49e75b8357d43fd9e38322aa3c9d956, arbre 5fe980874b7e64a40960436bcace5146d50cd968. ZIP reconstruit avec CPython 3.12.14, empreinte 239a40a4e0a605750b63e81931155400bf1ccb8ba8d23713f320f4e01b521c7e, 863 fichiers Git et MANIFESTE.txt.

Depuis le dépôt contenant les pilotes, avec la référence C1 disponible localement, préparer des espaces neufs sous Linux. Pour une autre référence, remplacer le SHA et vérifier son propre manifeste. Le jeu demande Python 3.12. Seule la recette automatisée demande Node 24, Playwright et Chromium.

```sh
export D="$PWD/docs/echange/codex/sessions/LV-S5-20270102-A61E-C"
export LAB="$(mktemp -d)" PYTHONDONTWRITEBYTECODE=1 PYTHONHASHSEED=42 QT_QPA_PLATFORM=offscreen
export REF=c3806e0376a123a651b69544d36039a2707bf7e9
git show "$REF:outils/distribution_c.py" > "$LAB/distribution.py"
python3.12 "$LAB/distribution.py" "$REF" "$LAB/C1.zip"
cd "$LAB"
sha256sum C1.zip
for nom in web bureau portraits essais
do
  unzip -q C1.zip -d "$nom" || exit 1
  (cd "$nom/Le-Vaisseau" && tail -n +8 MANIFESTE.txt | sha256sum --quiet -c -) || exit 1
done
mkdir captures donnees
npm install --prefix "$LAB" playwright@1.62.1
export NODE_PATH="$LAB/node_modules" CHROMIUM=/usr/bin/chromium
cd "$LAB/web/Le-Vaisseau"
sh Lancer.command --port 8906 --sans-navigateur &
WEB=$!
```

Attendre l'annonce du serveur. Garder les variables du même shell. Les pilotes prennent le port local comme argument. Ne jamais les diriger vers une partie du joueur. Les demandes de temps avancent réellement la partie de test. La sauvegarde en vol est prise avant ce contrôle.

```sh
node "$D/recette.cjs" web 8906 "$LAB/captures"
python3.12 "$D/temps.py" 8906
node "$D/monde.cjs" 8906 "$LAB/captures"
cd "$LAB/bureau/Le-Vaisseau"
cp -n "$LAB/web/Le-Vaisseau/vol-s5.json" vol-reprise.json
export PROFIL_S5="$LAB/profil-bureau" VAISSEAU_CHROMIUM="$D/chromium-recette.sh"
sh Bureau.command --partie vol-reprise.json --port 8913 &
BUREAU=$!
```

Après ouverture du jeu et création de DevToolsActivePort dans le profil temporaire, exécuter le contrôle bureau. Le lanceur du jeu fournit l'adresse de la fenêtre Chromium. Le pilote attend une copie neuve de la sauvegarde, sans partage de fichier entre processus.

```sh
node "$D/recette.cjs" bureau 8913 "$LAB/captures" "$PROFIL_S5"
cd "$LAB/portraits/Le-Vaisseau"
PYTHONPATH="$PWD" python3.12 "$D/portrait.py" "$LAB/donnees"
PYTHONPATH="$PWD" python3.12 "$D/presse.py" "$LAB/donnees/presse.json"
sh Lancer.command --partie "$LAB/donnees/titulaire.json" --port 8908 --sans-navigateur &
LIN=$!
sh Lancer.command --partie "$LAB/donnees/releve.json" --port 8909 --sans-navigateur &
RELEVE=$!
sh Lancer.command --partie "$LAB/donnees/presse.json" --port 8911 --sans-navigateur &
PRESSE=$!
```

Attendre les trois annonces. Arrêter ensuite uniquement ses propres serveurs de test. Conserver les captures et les journaux localement, hors dépôt.

```sh
node "$D/portrait.cjs" titulaire 8908 "$LAB/captures"
node "$D/portrait.cjs" releve 8909 "$LAB/captures"
node "$D/presse.cjs" 8911 "$LAB/captures"
cd "$LAB/essais/Le-Vaisseau"
python3.12 -m unittest -v tests.test_confirmation_s5 tests.test_organisation_bord tests.test_pupitre_s5 tests.test_jeu.Page tests.test_refus_decision_s5 tests.test_reprise_port_s5 tests.test_fiche_materiel_s5 tests.test_industrie.Fabrication
```

## Résultats S5 et limites

Recette automatique Linux, CPython 3.12.14, Node 24.22.3, Playwright 1.62.1, Chromium 156.0.8078.79, 1600 × 1000. Lors de l'essai Web, Playwright lance Chromium en mode sans écran. Le premier lancement bureau a échoué avant tout affichage, le bac à sable SUID de Chromium étant indisponible sur cet hôte. Un autre port d'essai était déjà pris. Pour la recette uniquement, un exécutable intermédiaire local a permis à Chromium sans écran de fonctionner dans le conteneur avec son bac à sable interne désactivé. Ce réglage n'est fourni ni dans l'archive ni dans le pilote. Profil éphémère, aucun accès extérieur nécessaire au jeu, aucune authentification. Aucun essai Windows ou macOS, aucun test audio, aucun playtest humain.

- C1 extraite, campagne parole. Création réelle depuis l'accueil, chronique, Première parole, dossier de Maud, formations, rotation disponible dans le volume, bascule des parois. Consultation de la fiche de l'armoire confinée, 30 kg et 70 L. Les vues de bord et ouvertures de ces panneaux ne déclenchent pas de commande. Les cartes interrogent le serveur sans modifier l'instant, le titulaire, les crédits, l'équipage affiché ou le planning.
- Trois affectations reçues au réacteur, Maud à 06 h et 14 h, Idriss à 22 h. Séance commune à 11 h pour Lin et Pavel. Permanence de manœuvre attribuée à Idriss sans alerte. Appareillage, carte, tactique, coupe, sauvegarde. Ces contrôles établissent les consignes, pas la réalisation future du travail.
- Copie ouverte par Bureau.command. Dix noms, cinq entrées de planning avec leurs identifiants, permanence et mission retrouvés à 21 600 s. Deux sauvegardes sans pièce nouvelle. Vitesse 1 min/s puis pause à 21 603 s, dernière demande de 3 s, jouées 3, restantes 0. Le pas d'animation varie avec l'hôte. Dans un contrôle distinct sur le serveur Web, un ticket révoqué et un double envoi simultané donnent 1 s réellement avancée en tout. Chaque refus conserve la durée non jouée.
- Deux campagnes de contrôle distinctes. Sur Carriere(10), personnes.decouvrir avec Lin, sauvegarde puis relève de Tomas, reprise des deux fichiers par le jeu. Un reçu privé visible chez le titulaire, zéro chez son successeur. La lecture n'ajoute pas de reçu. Le contrôle porte sur un document complet. Pour la presse, préparation par le moteur avec les deux savoirs du test de catalogue. Cycle nominal de 17 composants en 4 h, 8 kWh de travail, auxiliaires de 1 kW. La consultation n'envoie aucun ordre et n'attribue aucune production. Ces conditions de laboratoire ne constituent pas le départ ordinaire.
- Le pilote monde.cjs doit échouer sur le jeu non corrigé. Les événements reçus se consultent sans écriture. Sur C1, Organisations porte en revanche le journal de 6 à 7 à 21 601 s. Garder l'assertion de non-écriture. Le correctif S5 reste isolé. L'autorité des valeurs et les versions reçues sont des chantiers distincts S7 et S3/K. Le lecteur de carrière doit rester la source de ces textes.
- En console, les détails par nom ou lieu, pourquoi N, confidences N et les commandes de comparaison détaillées restent utiles. Monde connu dispose aussi de boutons d'accès aux listes. Une synthèse ne prouve pas l'actualité de chaque chiffre. Aucune chaîne industrielle complète, aucune équivalence des anciens clients Qt ni toutes les issues de campagne ne sont qualifiées par cette recette.

## Référence suivante

La PR #147 est une qualification distincte, sur la tête 9d206fa38c7606af5417129a0aa867f5a7f32763, contrôle 25cbe09a0f9f5c113c9f307f518eaf4a8f6a5588, arbre commun e4128eac55773cdbcd4e168d31b471dcbdba33d7. Le paquet reconstruit de la tête compte 866 fichiers suivis et le manifeste, empreinte a2383ab1457a8cfe4a8d73a95e81b67188572ff12912694436266705eea071e1. Rejouer la procédure sur des extractions neuves. Pour la photo 05, le pilote publié remonte explicitement en haut du dossier avant de capturer. Les assertions sont conservées.

Après le relevé TSV, les témoins ont aussi été appliqués à #146 et #147 en copies détachées. Le delta isolé a8a08b0c1931dccfcb8df7b88e7ec5adebe3c7e0, arbre 351d8ab79e3b89b8330abbe51f96317f312981b8, sur codex/s5-playtest-c-consultations-a61e après C1, est le seul à examiner pour cette anomalie. La branche locale de mise au point d144b78, la projection 9c8fd05e et son complément de test a3c1baf2 ne sont pas des livraisons supplémentaires. La première préparation du test de confidence sur parole ne produisait aucun document. Le témoin utilise donc Carriere(10), exige la pièce initiale et vérifie sa conservation. Aucun profil ni fichier de sauvegarde à copier dans le dépôt.

## Bilan du colis de la tête 9d206fa3

Les 30 tests unittest ciblés listés plus haut ont réussi sur l'extraction séparée de C1, aucun ignoré, 1 022,215 s. Ce décompte concerne uniquement c3806e03.

Après reconstruction et vérification des 866 fichiers du ZIP de #147, les deux lanceurs ont été exécutés à nouveau, extraction Web sur 8920, bureau sur 8921 et trois scénarios isolés sur 8922 à 8924. Même environnement Linux et mêmes réserves sur le navigateur de test que sur C1.

- Sur ce nouveau paquet, le parcours Web de 15 vues est passé, dont la fiche de l'armoire, le dossier, la programmation, les deux intérieurs, la carte et la tactique. La photo du haut du dossier est prise après remontée dans son panneau.
- Le serveur Web à 21 600 s refuse le ticket révoqué en restituant une seconde entière. Sur deux envois concurrents du ticket courant, un seul est exécuté. À 21 601 s, Événements laisse le journal à six pièces et Organisations le porte à sept. Échec attendu et constaté du pilote monde.cjs sur #147. Sur la projection de laboratoire 9c8fd05eb05682f2c7230a4dce5cc3f9868b8e13, arbre cd262762049ce52a4752e8f180f19cd47c1b8101, même jeu.py que le correctif final a8a08b0c, ce pilote passe sur le titulaire de portrait.py à quai, zéro notice avant et après les quatre consultations. Les données affichées par les synthèses restent à qualifier avec S3/K et S7.
- Bureau.command, autre processus. Mission Première parole, dix noms et planning avec identifiants identiques, cinq créneaux, permanence à la manœuvre. Deux sauvegardes sans nouvelle pièce, puis dernière demande 2 s, jouées 2, restantes 0, pause à 21 602 s. C'est une copie en vol après appareillage. La résolution à la Lune relève du parcours séparé de S0.
- Lin, le dossier et les archives montrent un reçu à 21 600 s au titulaire et aucun à Tomas. Presse présentée sur les deux savoirs préparés, accès, dimensions, cycle et éligibilité du bouton comparés au contrôleur, sans action ni fabrication.
- Dossier de Maud. Dans la copie Web de #147 en vol, le focus partait sur « L'y envoyer ». Dans C1 au port, il partait sur « L'envoyer parler au médecin » à 507 px. Aucune commande exécutée. Le commit c24902e729114431dd83018261ba66da91c03dbe sur codex/s5-playtest-c-focus-a61e, arbre 085f0d4100e991b14c67e2311bd2d6d3d4d212fe, est distinct de #147. Son pilote focus.cjs sur l'archive extraite et la partie titulaire de portrait.py passe à la souris pour Maud puis au clavier pour Lin. Défilement à zéro, aucun bouton étranger activé, même instant, aucun POST.
- Aucun déclenchement de CI S5. S0 a suspendu l'intégration de #147 après l'échec du groupe 5, distinct des défauts de consultation. S0 conserve l'intégration et S1 l'avis indépendant.

### Vérifier la répartition proposée par le second

Prendre une quatrième extraction neuve. Dans le répertoire du jeu, copier la sauvegarde du parcours Web à 21 600 s et démarrer son serveur. Garder les mêmes variables que pour les autres pilotes.

```sh
cd "$LAB"
unzip -q C1.zip -d delegation
cd delegation/Le-Vaisseau
tail -n +8 MANIFESTE.txt | sha256sum --quiet -c -
cp -n "$LAB/web/Le-Vaisseau/vol-s5.json" repartition.json
sh Lancer.command --partie repartition.json --port 8928 --sans-navigateur &
```

Après l'annonce du serveur, utiliser un répertoire de résultats différent des captures du premier parcours.

```sh
mkdir "$LAB/repartition"
node "$D/repartition.cjs" 8928 "$LAB/repartition"
python3.12 "$D/verifier-delegation.py" "$LAB/web/Le-Vaisseau/vol-s5.json" repartition.json
```

Le pilote initial avait attendu à tort le champ faire du message de délégation. Cette première interaction n'est pas comptée. Le pilote corrigé lit action et a été exécuté sur une nouvelle copie de la sauvegarde initiale. La commande a modifié le tableau de 26 tâches, sans toucher aux cinq créneaux ni à la permanence. La sauvegarde contient 18 accusés pour les neuf membres d'équipage, aucun en transit. La vérification accepte aussi une consigne différée attestée pour chaque couple destinataire et action. Une réception ne prouve pas que le travail est terminé.

[Planche des 24 captures du candidat #147](apercu-147.png) tirée du carnet hors ligne. Les vues de la presse et de la biographie utilisent des sauvegardes de recette distinctes, comme précisé ci-dessus.

## Contrôle corrigé retenu par S0

[Demande de S0](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8295147141). Base main #146 ea6dc4a4a49e75b8357d43fd9e38322aa3c9d956. Branche codex/s0-playtest-c-monde-20270102, tête 68f178a8ee38fabba3ea7e9d40c0c64d65e3ca2c, contrôle 49c19ecc6288661da3e41222bab817a9b447764b, arbre commun c8206b2698801cb57aa5f379317b1ff16b79f935. Remplacer la référence C1 dans le protocole précédent. ZIP par outils/distribution_c.py de la tête, SHA-256 77b23ec1a51ea90cf0082f4d3b5aa09e5564aff92aff8f7c2cfcf4c3d12918e5. Les 866 blobs correspondent à Git, le seul ajout est MANIFESTE.txt. Cinq extractions neuves vérifiées par le manifeste. Aucun changement de la branche qualifiée. Les changements depuis 9d206fa3 concernent PLAYTEST.md, chantier/voix.py, tests/test_societe.py et la note S0.

Mêmes versions Linux que plus haut. La recette graphique reste automatisée. Même pilote de laboratoire hors du jeu pour Chromium sans écran. La sortie de Chromium mentionne D-Bus, Crashpad et TLS. Aucune exception JavaScript observée par recette.cjs. Aucun essai Windows, macOS, son ou playtest humain.

- Web sur 8931. Génération parole, histoire, commandement, matériel accessible, Maud, 3D avec et sans parois, programmation, permanence, départ, stellaire, tactique, 2D et sauvegarde. Les données contrôlées dans attendu.json sont identiques au premier contrôle. Une fenêtre révoquée conserve sa seconde. Deux tentatives concurrentes de 1 s avec le même ticket donnent 1 s simulée au total, instant 21 601.
- Bureau sur 8932 à partir de la sauvegarde Web à 21 600. Même mission, dix personnes, planning et permanence. Deux sauvegardes sans ajout au journal. Avance puis pause à 21 602, deux secondes demandées, deux jouées et aucune restante.
- Sur 8933 et 8934, le dossier et les archives de Lin montrent la confidence au seul titulaire Nils Silva. Une pièce puis zéro pour Tomas après relève. Sauvegardes de contrôle distinctes.
- Sur 8936, la proposition du second acceptée modifie le tableau de 26 tâches. La sauvegarde enregistre 18 accusés pour les neuf membres d'équipage et le rapport du second. Les cinq entrées individuelles, dont deux pour l'exercice commun, la permanence et l'heure restent identiques. Le comparateur renforcé a été rejoué sur les deux versions de #147. Il détecte séparément en mémoire le retrait d'un créneau de Maud, la perte de la veille, le changement de minute et le changement de référence pour Pavel.
- Échec reproductible du pilote monde.cjs sur la deuxième lecture. Événements garde six notices, Organisations en crée une septième. Le pilote s'arrête sur l'écart, sans valider Personnalités ni Dépêches. Correctifs hors gel à composer par S0 avec les lecteurs S3/K et S7, séparément du focus des dossiers. La lecture en vol ne vérifie pas la parité entre découpages temporels ni les passages de sas signalés par S1.
- Sur 8935, en partie d'étude distincte, les deux savoirs accordés à Maud rendent la presse consultable. La fiche de conception indique 240 kg, 480 L, 100 × 60 × 80 cm et 17 composants en 4 h, 8 kWh de travail, auxiliaires de 1 kW. Aucun ordre de production passé.

### Première escale après livraison

[Demande de S0](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8295303818). Diagnostic sur le code du contrôle corrigé. Dans vaisseau/jeu.py, la branche sans mission construit port. Dans vaisseau/jeu.js, le briefing et le résumé en déduisent « À quai ». Ce raccourci contredit le témoin S0 à la Lune. L'interface devra pouvoir afficher l'escale sans déclarer un amarrage. Faire remonter l'attestation de S2 par detours.port_amarrage et les motifs des actes nécessitant le quai, tout en laissant disponibles les actes permis à distance.

Attendre la projection d'activité et de décision de S7 avant d'annoncer une lecture, son échéance et sa conclusion. Ne pas déclencher deux heures depuis un libellé de bouton. Contrôler les quatre parcours suivants sur une seule base désignée. Ces essais de la future activité restent à faire.

1. Lire tous les noms, sauvegarder et reprendre avant 7 200 s. À 7 199 s, aucun règlement final. À 7 200 s, vérifier une seule conclusion y compris après rechargement.
2. Lire l'ancienne liste. Conserver les conséquences propres à ce choix sans lui attribuer les deux heures par défaut.
3. Remettre la liste sans lecture. Même contrôle sur sa conséquence distincte.
4. Laisser le choix ouvert et reprendre le temps. Vérifier la continuité des autres activités et l'absence de réponse implicite.

Sur chaque chemin, relever l'heure, la mission, les droits à distance, l'attestation d'amarrage et les effets comptables avant et après sauvegarde. Comparer les panneaux Ordres, Passerelle et Port. Un changement de vue ou un rafraîchissement ne doit rien déclencher.

[Planche des 24 captures du contrôle corrigé](apercu-68f178a8.png). Les vues 01 à 15 suivent une partie Web, 16 à 18 sa reprise en bureau, 19 à 24 des contrôles séparés de dossier, presse et délégation. Vérification du carnet hors ligne dans Chromium avec les 24 images, le filtre En route et le passage au clavier à la carte stellaire.
