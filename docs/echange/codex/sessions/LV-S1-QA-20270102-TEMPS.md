# S1 · Temps de jeu, commandes et prévisions de navigation

LV-S1-QA-20270102-TEMPS · 2 janvier 2027 · Qualification indépendante pour S00 et S0, copie S2, S3/K, S4, S5, S6 et S7.

**P0 reproduit sur le Playtest C du 2 janvier, dans le navigateur. Avis favorable avec réserves sur le raccord de file et de cadence de [#149](https://github.com/ThomasValbret/Le-vaisseau/pull/149#issuecomment-8299473604).** Le colis C reste inchangé. La physique dépend encore du découpage des demandes. Le raccord de commandes ne suffit donc pas à garantir l’équivalence d’un même long vol à toutes les allures. Les études de plan, H−6 et de débits ne constituent pas des arbitrages.

## Périmètres vérifiés

| Référence | Commit | Arbre |
|---|---|---|
| C, aussi main au départ | `7b93ff7e5f9fb0f7c926a9303e9924ccf5ca35bb` | `c8206b2698801cb57aa5f379317b1ff16b79f935` |
| Contrôle #148 | `1b1aac5b047f97e848994dc671b26b9216589f4d` | `27c0ba96ce1f9eaa13f3ab53d8923454048510c7` |
| main après #148, base P0 | `b32f129576bab3aab4f781765e5d471af3e60e6b` | `27c0ba96ce1f9eaa13f3ab53d8923454048510c7` |
| Tête #149 testée | `9232a5a8d9d2e5393029ba6ca723a72ca3ded07a` | `62da7065861e0117b2e74d8678ccbba63c350cce` |
| Contrôle Git #149, parents main puis tête | `367f64a000ebde3dd6b3bb49b536ce7c7707718c` | `62da7065861e0117b2e74d8678ccbba63c350cce` |
| S0, libellé de reçu, parent #149 | `720d6af54107263169322b37278fa69f99fadf96` | `d6b01f87b52b8a00b396b1e0cb28eecb838aee74` |
| S0, mesure du motif, parent 720d6af5 | `e6a2afd769bf677fc3347021d7f7021a041d3ab4` | `0f4fdd70ef3d4a94ae7926f95e1835797c37b66b` |
| S2, lecture des estimations, base b32f1295 | `672b342ecef9d905e6733133ed638bc0ce85afdc` | `bb4ddbe540903a93abb35561d710173b5f4b37cb` |
| Étude isolée S0, parent #149 | `68f53700df3f597850ad63a69f93494e617bdfa0` | `9f0e720b69420d2ed5f73ba20c56c6ea609ea40e` |

ZIP `Le-Vaisseau-Playtest-C-2027-01-02.zip`, 25 627 395 octets, SHA-256 `8664e42f2104d464b297ccb55c59f2e878d36ab868967995f46eb920d03acf30`. Manifeste, modes et 866 blobs conformes. Après extraction vierge par zipfile, contrôle des octets. Les deux .command exécutables dans l’archive n’ont pas leur droit d’exécution sur disque après extractall sous Linux. Lancement par Python, aucun essai de double clic macOS. Le responsable a confirmé la version et le navigateur. Les sauvegardes et mesures sont celles de S1.

### Temps de jeu dans les interfaces

Les lignes suivantes couvrent un même départ Web de Première parole, en vol à 21 607 s, sur les quatre séries de référence et les deux séries candidates. CPython 3.12.14, PYTHONHASHSEED=42, Node 24.22.3, Playwright 1.62.1, Chromium 156.0.8078.79 et Qt WebEngine 6.140.0 de PySide6 6.12.1, Linux, rendu logiciel hors écran. C utilise Chromium. Les séries initiales Web et Qt sur l’arbre de main après #148 utilisent **le commit de contrôle**. Le clic au port et la rencontre ont également été exercés sur le main fusionné.

| Série | Impulsions ×1, 4 reprises | Cible 600 s/s | Cible 21 600 s/s |
|---|---|---|---|
| C ZIP Web | 4 s | 161 s en 7,148 s, soit 22,52 s/s | 2 161 s en 6,678 s, soit 323,58 s/s |
| Checkout C Web | 4 s | 120 s en 6,600 s, soit 18,18 s/s | 2 158 s en 6,696 s, soit 322,29 s/s |
| Contrôle #148 Web | 4 s | 90 s en 7,078 s, soit 12,71 s/s | 1 441 s en 7,493 s, soit 192,31 s/s |
| Contrôle #148 Qt | 4 s | 150 s en 6,628 s, soit 22,63 s/s | 2 519 s en 7,262 s, soit 346,87 s/s |
| #149 Web | 0 s | 611 s en 6,739 s, soit 90,66 s/s | 1 156 s en 7,259 s, soit 159,25 s/s |
| #149 Qt | 0 s | 382 s en 6,741 s, soit 56,67 s/s | 404 s en 6,979 s, soit 57,89 s/s |

Durée murale du clic de départ au dernier des deux événements, demande de pause ou application de la dernière réponse de temps. Inclut la prise du contrôle. Une observation courte par cellule, CPU partagé, chargement, rendu et nombre de projections variables. Ces chiffres ne classent pas les hôtes. Sur #149 à 6 h/s, avant le clic de pause, l’écran indiquait ×157,5 Web et ×51,2 Qt et le débit limité. Il excluait encore respectivement 176 et 86 s déjà engagées. En fin de réponse, plus de rattrapage observé. Aucune garantie de débit nominal. Le débit à grande allure n’a pas progressé dans tous les cas.

**Mesure** · Dans le dossier de preuves S1 `temps-vol-0439`, observer.py relève l’entrée, les durées murale monotone et CPU du contrôleur, l’instant, le temps solaire, la raison visible et le retour. L’heure de publication précède l’encodage. Les pilotes JS relèvent clic, entrée en file, envoi, lecture et application dans la page. Cet instant ne mesure pas l’affichage matériel. mesures.csv rapproche les 91 émissions automatiques des séries initiales. Les traces #149 comprennent aussi les observations du candidat. Les contrôles recouper.py, chronologie.py et controler.py recoupent les séries. Pas d’animation faisant foi.

**Lecture et reproduction** · Dans vaisseau/jeu.js sur C, horloge dépend de requestAnimationFrame, borne dt à 500 ms et n’accumule que hors traitement et hors masquage. L’initialisation de compte à 1 accorde une seconde à chaque reprise. À ×1, attendre environ 180 ms après prise de contrôle, mettre en pause et laisser finir la demande. Sur le ZIP, quatre clics de marche totalisant 1,974 s jusqu’aux clics de pause, 4 secondes accordées. À 6 h/s, environ 6,17 s de trames occupées pendant les 6,535 s entre les clics. L’avance demandée et réellement confirmée est de 2 161 s. Le manque de débit vient en partie de la demande jamais émise.

Sur #149, cadence.js utilise un budget monotone borné et jeu.js sépare image et horloge. La cadence ne remplace ni les échéances ni le calendrier. Plafond de demande automatique 86 400 s hors bataille, 120 s en bataille. Jeu._temps et Jeu._avancer_monde traitent des demandes explicites jusqu’à 172 800 s hors bataille, avec un découpage dépendant de la durée. Jeu.agir calcule le reçu sur H.instant. Sur les fenêtres étudiées, demandées = jouées + restantes et fin = début + jouées, y compris au refus. Le temps solaire concorde pendant le vol. L’horloge visible à la minute peut rester identique après plusieurs secondes.

### Commandes sous charge

- Terre, graine parole, 21 600 s. Préparer le départ, touche 6, Missions du port, premier Accepter actif pendant le traitement. C Web et main Web/Qt enregistrent le clic, aucune émission ni explication. La garde de jeu.js abandonne le geste quand occupe est vrai. À l’arrêt, le témoin envoie accepter 2. Sur #149, une émission de cette offre par hôte, Frapper acceptée à 21 660 s. L’intention a attendu 1 928 ms Web et 1 830 ms Qt. La physique ne remonte pas à la date du clic.
- Pendant la marche, demander 21 600 s via la file de la page pour maintenir une requête longue. Entrée sur etat puis clic Sauvegarder. Avant actualisation les deux ordres passent une fois après le calcul. En réitérant avec actualisation immédiate, les deux restent sans effet. Sur C et le contrôle #148, aucune confirmation de perte. Sur #149, deux ordres non envoyés explicitement signalés, sans renvoi aveugle. Le serveur a terminé sa demande. Sur les premières séries, les fichiers rouverts dans d’autres processus conservent la première sauvegarde à 45 544, 45 500, 44 752 ou 45 891 s selon la série. La disponibilité d’un stockage de session fait partie du périmètre des essais de reconnexion.
- Depuis 21 607 s, Rapports, touche 4, Convoquer Machines, etat puis Entrée avant la pause. Après traitement, jours 1 en mission est refusé avec zéro seconde jouée. Demander ensuite 600 s et actualiser avant la réponse. Sur C Web et main Web, la rencontre avec Maud arrête à 21 660 s, 42 jouées et 558 restantes. Main Qt donne 43 et 557. Le rechargement retrouve l’heure sans le reçu. Sur #149, l’avance automatique initiale est de 60 s au lieu de 11 ou 10. Les deux hôtes donnent 600 / 53 / 547 à 21 720, reçu retrouvé sans ticket ni reprise automatique. Les cinq sauvegardes rouvertes ont une convocation et un compte rendu Machines encore inconnu.
- #149 avec 610 ms ajoutées après chaque réponse de temps, ×10, clic Équipage et etat pendant le premier traitement. Web 21 636 à la demande de pause puis 21 648 s, Qt 21 642 puis 21 652. Stabilité observée encore 1,4 s, puis reprise de 225 ms sans avance.
- Relève de banc déclarée. À la fin de la première avance, appel Carriere.succeder("Tomas", …) puis quarts.activer comme dans le témoin du capitaine situé. Deux gestes pendant le calcul, mandat modifié, deux refus locaux et aucune transmission de ces ordres. Un nouvel etat passe ensuite. Les deux avis restent dans notes et ne figurent plus dans le texte visible stabilisé de Rapports après Pause. S5 suit la visibilité. Le premier pilote incomplet sans réactivation des quarts provoque un KeyError sur Farah Moreau lors de Jeu._personne vers quarts._fiche. S4 doit vérifier si un appelant réel le permet. Pas de succession spontanée ni de preuve d’homonymie.
- Reçu reconstruit après actualisation, puis sauvegarde avec réponse différée de 800 ms après écriture et nouvelle actualisation. Deux parcours par hôte et par référence, avec ou sans clic Jouer le reste. Douze fichiers rouverts en processus distincts. Une seule sauvegarde à 21 720 ou 22 267 s. Dans le deuxième parcours 547 s engagées une seule fois, total confirmé 600 / 600 / 0. Le dialogue n’a pas exigé de réponse. Sur 9232a5a8 le texte du reçu partiel invalidé laisse croire à une avance en cours. 720d6af5 et e6a2afd7 distinguent correctement le reçu antérieur. e6a2afd7 relève aussi avance partielle, événement rencontre, cause non attestée. Ces corrections sont sur une branche distincte. À requalifier au raccord S0. Pour la projection locale 328e4928, S0 a signalé un sous-titre civil identique à +23 s et −1 s. Le prochain raccord du libellé est réservé à S0, la vérification à S5. Cette reproduction sur la composition est déclarée par S0 dans [#7](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8299731952).


### Fusion de #149 et contrôles automatisés

Fusion GitHub à 05 h 22 min 40 UTC, commit `765156f1b4427827f63d918dabe4cdfb1d371ece` observé sur main, arbre `62da7065861e0117b2e74d8678ccbba63c350cce`. Parents b32f1295 et 9232a5a8, ascendance vérifiée, diff vide face au contrôle. Sur [l’intégrale 53251283749](https://github.com/ThomasValbret/Le-vaisseau/actions/runs/53251283749), les six journaux attestent le checkout **367f64a000ebde3dd6b3bb49b536ce7c7707718c**, CPython 3.12.16. Par groupe de 0 à 5, **419, 507, 556, 496, 374 et 512**. Le workflow partage les 234 modules sur six restes distincts, 39 bilans OK chacun. 2 864 cas, aucun échec, aucune erreur ni aucun cas ignoré signalé dans ces bilans, aucun groupe annulé. Sous-tests non comptés à part. Agrégateur essais 164916339302 réussi sur le retour success des groupes, sans nouveau checkout. Extraits dans 9232a5a8/CI.log. Lecture de CI uniquement.

C et main b32f1295 ont chacun passé les 11 mêmes tests ciblés S1. Les 12 cas de 9232a5a8 comprennent le banc Node également passé séparément. Les six cas de tests.test_previsions_vol sur 672b342e contiennent neuf sous-tests explicites. Quatre essais H−6 séparés sur 68f53700. Aucun échec, erreur ni ignoré dans ces exécutions locales achevées. Ces comptes se recouvrent. Aucun nouveau lancement de campagne intégrale.

## Même calendrier, trajectoires différentes

**Défaut physique majeur ouvert, S2 avec S3/K et S0.** Reproduit avant #149 sur C et main b32f1295, puis sur la tête de #149 et le delta S2 672b342e séparément. Il ne faut ni changer la date publiée ni forcer l’arrivée à l’heure prévue pour obtenir la parité.

1. `Jeu(graine="parole")`, puis `Jeu.agir` de type homme, action planifier, noms [Maud], jour 1, minute 360, durée 60, tâche menage. Ligne partir, puis temps **2, 2, 1, 2 s**. Sauver à 21 607 s. Format 10, SHA-256 `4c689936801369eb43d506c7045ceb17cf0101db8c719c7cc94935f4522a0b09`, mêmes octets que le départ du navigateur C.
2. Sur copies, demander 43 200 s ou 21 600 + 21 600 s. Refaire le second parcours en sauvegardant à 43 207, fermer, reprendre et rouvrir aussi la fin. Même date mondiale de 64 807 s et temps solaire à 43 207 s. Aucun solde. Les grandeurs position, vitesse, ergols, temps solaire et prévision concordent entre parcours fractionné continu et repris.
3. En fractionnant, **147 412,937 m** entre les deux positions, norme de l’écart de vitesse **2,688586 m/s**, **7,009747 kg de gaz restant en plus**, arrivée prévue décalée de **+94,970 s**. Postes finaux identiques, mais 19 clés supplémentaires pour Idriss et une date distincte, case 10,2,1 à 43 260 au lieu de 46 800 s. Cela concerne ses observations. La réception par un autre acteur reste à établir. En remplaçant les quatre premières demandes par 7 s sur b32f1295, on mesure 62 783,293 m, 1,145303 m/s et +4,399590 kg. Les deux amorces comptent. [Rapprochement S2](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8299569681).
4. Contrôle inverse, rejouer **exactement** la suite de chaque hôte de #149 jusqu’à la première sauvegarde sur b32f1295, 9232a5a8 et 672b342e. À suite identique, états mesurés et fichiers identiques octet pour octet. Les suites Web et Qt se terminent à des dates différentes. Pour b32f1295, les 73 navires extérieurs suivis au départ changent de position interpolée et les positions des 75 en route à 64 807 concordent entre les découpages. Cela ne démontre ni les décisions futures ni l’économie sur le mois.

### Mesure des objectifs de débit

Temps mural et CPU en secondes de **chaque requête isolée** à Jeu.agir en vol, état initial commun à 21 607 s, hors démarrage, sauvegarde disque et affichage. Les 12, 24 et 48 h/s sont des hypothèses de débit. Une requête peut contenir de nombreux pas physiques.

| Durée demandée et confirmée | C, mur / CPU | C, s/s | b32f1295, mur / CPU | b32f1295, s/s |
|---|---|---|---|---|
| 43 200 s | 9,513 / 9,509 | 4 541 | 11,522 / 11,422 | 3 749 |
| 86 400 s | 14,750 / 14,724 | 5 858 | 14,698 / 14,681 | 5 878 |
| 172 800 s | 22,717 / 22,687 | 7 607 | 22,795 / 22,762 | 7 581 |

Aucune de ces cibles atteinte. Échantillon d’un voyage sur CPU partagé. Mesurer ensuite les distributions des temps de réponse sous ordres, trafic et alertes, puis la parité aux échéances communes avant d’accélérer. Conserver la progression des tiers.

### Prévision et arrivée physique

Dans C, vaisseau/jeu.py vers la ligne 1068 projette l’arrivée de la position de vol dans organisation.arrivee. La date civile en jours part de 1. La conversion en secondes est (jour − 1) × 86 400. La position de chantier/detours.py s’appuie sur la route solaire et la descente. Le devis de mission inclut aussi des travaux et le texte de vol arrondit. Le devis au départ mentionne neuf jours, 71,1 t de gaz rares, plein débit. L’équipe affichée dans navigation.par ne prouve pas l’identité de l’auteur d’une prévision passée. Le lot S2 672b342e corrige séparément le plancher temporel, le dépassement de l’estimation et les lectures susceptibles de régler les moteurs. Les six essais couvrent aussi des dates préparées, la frontière de minuit et des relectures après sauvegarde. Ce lot n’est pas inclus dans le contrôle de #149.

Parcours C via le contrôleur, demandes de 172 800 s depuis la sauvegarde de vol. Jalons observés **instant → estimation du rendez-vous**, en secondes du monde.

| Instant | Prévision à cet instant | Retard du rendez-vous observé |
|---|---|---|
| 21 607 | 759 369,463 | 75 830,537 s |
| 194 407 | 754 526,993 | 80 673,007 s |
| 367 207 | 751 014,936 | 84 185,064 s |
| 540 007 | 748 775,394 | 86 424,606 s |
| 712 807 | 833 993,323 | 1 206,677 s |

Premier rendez-vous admissible **observé** par bord3d.peut_arriver et premier appel à detours.accoster à **835 200 s, J10 16 h**, temps solaire 813 600 s à l’arrondi, distance 10,053 m, vitesse relative environ 0,00000041 m/s, gaz dépensé 67 489,114 kg. Le port reste nul à la décision. Pas de preuve de place à quai. Sur la dernière demande le jeu affiche « On attend votre décision. », 122 393 s jouées et 50 407 restantes. Nouvelle ouverture en processus distinct au même instant sans exécution du reste. Première estimation en avance d’environ 21 h 04, dernière d’environ 20 min 07. La date réelle est compatible avec le temps joué. Un voyage ne suffit pas à calibrer la prévision. Il faudrait confronter à des trajets indépendants les erreurs signées et absolues par horizon, route, qualité de l’information et événement prévu, sans retoucher l’historique.

## Études séparées, à soumettre aux responsables

**Plan de vol.** [Prototype de S0](https://github.com/ThomasValbret/Le-vaisseau/tree/118966a04b0fad74a56a38a24197848bf4875fa8/docs/echange/codex/sessions/LV-S0-20270102-vol) essayé depuis Passerelle dans Chromium et Qt sur 68f53700 puis sur sa révision `118966a04b0fad74a56a38a24197848bf4875fa8`, arbre `173ff04cb0dc6dc78129539e93fc131d21162a5e`. Seuls le README de l’étude et vaisseau/etude_vol.js changent. La révision indique l’équipe à la lecture, l’auteur non établi et l’heure de projection. Pour passer à des rapports individuels, il faudra établir la réception et sa source.

- Explication, modification, préavis à la Lune, frappe de 6 et espace dans le brouillon, Échap, réouverture puis effacement. Aucun envoi métier, aucune avance provoquée par les champs. Les deux hôtes conservent le texte lors de la réouverture. De 21 607 à 22 207 s, l’initiale reste J9 18 h 56 min 09, la révision passe à 18 h 58 min 03 (+114 s). F5 remplace la première estimation par la dernière. L’étude annonce cette limite. L’historique persistant de la prévision d’origine, les échanges réels et les réserves prévues par ergol restent à instruire.
- Le complément S1 Plan-de-vol-S1.html est une relecture locale de six jalons mesurés, avec chronologie, brouillons et scénario H−6 distinct. Aucune commande au serveur. Un solde arithmétique estimatif au départ ne vaut pas mesure au port. Contrôle automatisé de la page en largeurs 1 220 et 390 px. Le prototype de jeu reste celui de S0, commun aux deux hôtes.

**H−6.** Sur le banc S0, manœuvre connue J2 12 h, départ J2 04 h. Les trois demandes de 43 200, 86 400 et 172 800 s sont bornées à 7 200 s. Restes possibles de 36 000, 79 200 et 165 600 s à la main. Même reçu en double, relecture JSON des clés et reprise sans nouvel arrêt sur le seuil. Une vraie révision d’ordre permet une autre alerte. Si la réception intervient seulement à 06 h 10, le banc seul laisse les trois demandes traverser la manœuvre. En s’arrêtant à la réception, le signal est disponible. S0 doit donc traiter la réception comme échéance si la proposition est retenue. Ni arrêt automatique ni notification en jeu certifiés. Jamais de réponse obligatoire, de réarmement au rafraîchissement de l’ETA ou d’alerte révélant un ordre inconnu.

### Contrats et contre-épreuves proposées

- S0 et S5, conserver le reçu de durée et le rendre accessible après actualisation, exposer les refus y compris après pause, faire durer les transmissions réelles. Distinguer clic, admission ou refus, transmission, exécution et compte rendu. Retester les deux révisions de reçu et les projections sur leur composition effective.
- S2 et S3/K, isoler la première divergence avant de régler le débit. Historiser une occurrence de manœuvre, sa révision pertinente, sa source, la date d’émission et le reçu par destinataire. Une heure de passage n’atteste pas une poussée. Une réestimation seule ne doit pas créer un nouvel ordre.
- S4 et S7, tester capitaine présent, empêché, délégation bornée, révocation, suppléant compétent ou poste découvert. L’acceptation du plan doit engager seulement les ordres connus du signataire et de leurs exécutants après réception. Une relève ne transfère pas automatiquement les connaissances. Comparer les retards de préparation et d’observation explicables à matériel identique.
- S6 et S4, éprouver un vrai poste de pilotage alimenté, accessible, endommagé ou dépourvu de titulaire. Détailler les réserves par ergol, la marge de sécurité, le coût des corrections et la priorité entre délai et économie. Ne récompenser aucune réduction qui entame la sécurité. Ne pas ajouter de décalage aléatoire.
- S7, S2 et S6, dissocier préavis émis, reçu, répondu ou perdu, autorisation, attente, rendez-vous, vitesse relative, capture, orbite et éventuelle entrée atmosphérique. Contre-épreuves proposées avec accord sans trajectoire viable et approche physique sans réponse du port. Une mission ou un écran ne doit ni téléporter ni immobiliser tout le monde.

## Reproduction et limites

Dans une copie du dossier de mesures et sur des checkouts isolés, P désigne le dossier de pilotes, W le parent des checkouts nommés par leurs huit premiers caractères et QV le venv Qt. Utiliser PYTHONPATH=. depuis le jeu, PYTHONDONTWRITEBYTECODE=1, PYTHONHASHSEED=42 et QT_QPA_PLATFORM=offscreen. Chaque contrôle se fait sur une copie de partie. Conserver les originaux. Les pilotes observent le contrôleur et la page, avec latence ou relève simulées seulement aux endroits explicités.

```bash
python -B -m unittest -v tests.test_cadence tests.test_page.Serveur tests.test_pupitre_s5 tests.test_lancement
node tests/cadence.cjs
# Sur S2
python -B -m unittest -v tests.test_previsions_vol
# Sur l’étude S0
python -B docs/echange/codex/sessions/LV-S0-20270102-vol/essai.py -v
PYTHONPATH=docs/echange/codex/sessions/LV-S0-20270102-vol python -B "$P/h6-s1.py"
# À partir d'une copie de la recette et de entree.json
python -B "$P/bench.py" 43200
python -B "$P/bench.py" 21600-21600
for phase in bloc demi suite relecture; do python -B "$P/comparer.py" "$phase"; done
python -B "$P/bench.py" 172800
python -B "$P/trajet.py" continu
python -B "$P/trajet.py" reprise
node "$P/candidat.cjs" "$W/9232a5a8" web essai-web vol 29101
node "$P/etude2.cjs" "$W/118966a0" qt essai-qt etude 29243
```

Détail des autres commandes dans cible.sh, main/cible.sh, serie.sh, candidat.sh, recu.sh et recu-motif.sh. Sorties utiles dans chronologie.log, mesures.csv, recus.log, reprises.log, lunaire.log, 9232a5a8/controles.log, les dossiers comparaison/controle.log, 118966a0/etude-*/client.jsonl et les captures associées. La première vérification de relecture de 9232a5a8 attendait un journal de comparaison non encore créé. Les journaux manquants ont été produits avant la vérification finale avec executer-parite.sh. L’échec de ce pilote est conservé dans traces.log.

Premiers pilotes et démarrages en échec conservés, notamment sélecteur périmé, lancement Qt refusé dans le bac à sable puis relancé hors écran, avertissements graphiques et réseau au rechargement. Un essai jours 1 à quai interrompu au délai du pilote n’apporte pas de verdict. Les scénarios réussis ne couvrent ni tous les menus ni une coupure réseau persistante. Aucune recette humaine. Pour le responsable, essayer le même départ dans un paquet actualisé, donner un ordre pendant une accélération, actualiser en attente, contrôler la lisibilité du débit, du motif, de l’auteur et du reste, puis reprendre librement. Noter la version, les heures affichées, l’ordre et son reçu.

S1 n’a modifié aucun fichier de production ni lancé d’intégrale. L’intégrateur conserve une seule file. [Passation et historique](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8299038528).
