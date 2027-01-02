# Organisation du bord · LV-S4-695ef9c1

## Périmètre proposé

Le responsable demande de distinguer les ordres interpersonnels du travail planifié, de regrouper les activités et de rendre les déplacements moins simultanés. Cette branche d'essai Web est séparée de la santé P1 et de la livraison B.2. Les choix de durée et de présentation ci-dessous restent à revoir avec S0, S1, S2 et S5.

- Base #143 `f8005bfc44785e78641d05dc04824491166a3504`, arbre `84841c3b96637d07522b2e58dd1e165f383d25c9`.
- Branche `codex/s4-695ef9c1-organisation-bord`. Déclaration et contrats dans #7, commentaires 8276358695 et 8276412976.
- Premier candidat `8a7e7fc916214832ade12fe74c0f20ed28ba43b1`, arbre `7a6ffcfc3fa39234d7fcd5d5284ba3734ce208ad`.
- Code et tests retenus pour cette proposition `9a9fa94afb1d6328a0e9937eea93d760f68b68e9`, arbre `4f6b67f36c2a4c05392661b2bccb4078da4f9814`. La note est un ajout documentaire distinct. Les empreintes de tête et le résultat du push sont suivis dans #7. Aucune fusion, aucune modification de #94 ni de #141.

## Essayer la proposition

Sur Python 3.12, lancer `python -m vaisseau --client web --port 0` et commencer une partie de La Parole. Le temps peut rester en pause pour préparer le service.

1. Dans **Commandement**, choisir une personne pour lui parler, donner un ordre immédiat ou en préparer la suite. Un ordre interrompt la routine. Sa file ne se confond pas avec le planning.
2. Dans **Travail et corvées**, ouvrir **Machines**, choisir l'occupation et le titulaire de chaque ligne. Les quarts du matin, du soir et de nuit commencent à 06 h, 14 h et 22 h. Le vert et le texte « Attribué » confirment la réception. Le cadre devient vert avec trois quarts attribués. Cela ne certifie ni la couverture de chaque minute ni la présence physique. Retirer un seul créneau conserve les autres.
3. Choisir deux fois le même travail pour la même personne à des heures distinctes. Dans **Dossier**, lire les deux plages, la durée prévue et l'éventuel dépassement de l'horaire de base. Le cumul porte sur les créneaux reçus de la journée civile. Les heures de travail utile restent comptées séparément.
4. Le bouton **Corvées** mène au planning daté. Choisir une ronde ou un nettoyage, l'heure, la durée et les participants. Le journal reçu conserve la source, le canal et la date. Une consigne en chemin reste distincte d'un accusé de réception.
5. Dans **Santé et formation**, programmer un exercice ou une formation de groupe. Pour un examen individuel, sélectionner médecin et patient. Les deux doivent se rejoindre à l'infirmerie. Le rendez-vous ne donne accès à aucun diagnostic. Les qualifications individuelles gardent leur procédure existante.
6. Dans **Vie à bord et discipline**, régler les services du mess, affecter la cuisine et consulter les rations, le repos, le règlement et les sanctions datées connues. **Magasin** reprend l'inventaire connu, avec ses dates et incertitudes.
7. Dans **Postes de combat**, désigner une personne par quart ou pour toute heure d'appel. Une permanence 24 h ne crée pas une occupation continue. L'appel et la relève restent explicites. Le médecin conserve sa veille et le changement de quart ne rompt aucun poste.
8. Dans **Passerelle**, consulter la destination, le plan, la phase du vol, les alertes et les rapports disponibles. L'heure prévue vient du pilote s'il en fournit une. Sinon le jour indiqué est l'échéance du plan.

## Contrats et limites

- `chantier/organisation.py` et `chantier/quarts.py` ajoutent les créneaux à la personne des quarts, les vérifications de groupe avant envoi et le contrôle de l'aptitude à l'exécution. Un conflit, y compris à cheval sur minuit, refuse le groupe avant le premier envoi. Les messages peuvent ensuite être remis à des instants distincts. Les horaires existants, les tâches de fond, le second et les ordres restent disponibles. Les séances ne créditent ni une minute passée en trajet ni un local indisponible.
- La première affectation complète peut caler un lever qui n'a pas été fixé par le capitaine. Un service court du mess ne le déplace pas. Les huit heures sont une valeur initiale, modifiable dans la limite de la ligne. Les corvées datées proposées par le formulaire vont d'aujourd'hui à demain. Les activités de groupe peuvent être interrompues individuellement. Les examens demandent provisoirement dix minutes de présence commune cumulées sur le créneau et utilisent `INF.examiner(..., communique=False)`.
- Les déplacements utilisent le chemin, le coût des cases et les secondes du calendrier existant. Sauvegarder en chemin conserve le temps déjà utilisé dans la minute. Des départs au mess décalés de zéro à sept minutes, des phases individuelles pour les besoins, les promenades et les tournées évitent certains départs en bloc. Les trajets déterminés vers un lieu, un service, un rendez-vous, le mess, le lit ou une destination personnelle déjà choisie peuvent avancer entre deux minutes. Les autres décisions et les interventions d'urgence gardent leur cadence. Les pas accélérés peuvent encore regrouper des mouvements. Le pas d'une minute pendant un créneau actif peut coûter du temps de calcul sur un long trajet. Aucun verrou ni arrêt global ajouté.
- `chantier/branle_bas.py` consulte le plan enregistré uniquement à l'appel. La désignation ne remplace ni la transmission, ni la marche, ni le contrôle d'aptitude, ni les exceptions de secours. Les postes non désignés gardent le placement automatique.
- `vaisseau/jeu.py` ajoute la projection `organisation` et les actions `planifier`, `retirer_creneau`, `designation`, `relever`. Les horaires visibles relisent les avis attribués au titulaire. Les arrêts affichés sont les décisions datées de ce client. Pas de reconstitution de l'historique privé. Aucune nouvelle cellule, salle spécialisée, recette de cuisine, ressource, technologie, arme ou règle de propulsion. L'offre du mess reste celle des vivres disponibles.
- `vaisseau/jeu.html`, `jeu.js`, `organisation.js`, `passerelle.js` et `serveur.py` portent le client Web. Les clients Qt historiques ne reçoivent pas cette présentation. Pour les parcours automatisés de S5, la rubrique Cale porte désormais le libellé Magasin, sa clé reste `cale`.

## Preuves locales

Copies détachées propres avant et après les essais, sous CPython 3.12.14. Variables identiques pour les deux campagnes. La variable de cache XDG vise un répertoire extérieur au dépôt.

```sh
export PYTHONPATH="$PWD" PYTHONDONTWRITEBYTECODE=1 PYTHONHASHSEED=42 QT_QPA_PLATFORM=offscreen
git rev-parse HEAD HEAD^{tree}
git status --porcelain
python -m unittest -v tests.test_organisation_bord tests.test_quarts_j234
python -m unittest -q tests.test_branle_bas
python -m unittest -q tests.test_quarts.Marcher tests.test_quarts.Ordonner
python -m unittest -q tests.test_quarts.Travailler.test_le_premier_travail_de_la_liste_passe_d_abord tests.test_quarts.Travailler.test_ce_qui_a_trop_attendu_passe_devant tests.test_quarts.Voyager.test_un_feu_ramene_a_la_minute
for f in vaisseau/jeu.js vaisseau/organisation.js vaisseau/passerelle.js
do
    node --check "$f"
done
git status --porcelain
git rev-parse HEAD HEAD^{tree}
```

Sur `9a9fa94`, les quatre commandes unittest ci-dessus passent respectivement 22, 8, 8 et 3 cas distincts, sans erreur, échec, saut ni annulation. Les 14 cas écrits dans `tests/test_organisation_bord.py` sont inclus dans la première commande. Ils couvrent notamment le retrait sélectif, le conflit de nuit sans envoi partiel, le messager différé, le changement de titulaire, la priorité d'un ordre, l'absence de local et l'aptitude par geste. Un trajet de 12 secondes sauvegardé puis repris pendant 48 secondes aboutit au même emplacement, chemin, ordre et instant qu'une minute entière. Un créneau bref en pas de 1 et 30 minutes donne le même temps utile. Les pas de 60 et deux fois 30 secondes ne créditent pas la minute d'arrivée.

Sur `8a7e7fc`, les trois commandes suivantes ont passé 68, 18 et 3 cas. Ces résultats antérieurs recoupent la campagne retenue et ne s'y ajoutent pas.

```sh
python -m unittest -q tests.test_organisation_bord tests.test_quarts_j234 tests.test_choix_quarts tests.test_refus_decision_s5 tests.test_interface_commandement tests.test_capitaine_situe
python -m unittest -q tests.test_branle_bas tests.test_quarts.Marcher tests.test_quarts.Ordonner tests.test_quarts.Besoins.test_un_couple_s_isole_et_personne_n_en_dit_rien tests.test_quarts.Besoins.test_une_personne_par_cabinet_et_chacun_son_tour
python -m unittest -q tests.test_quarts.Travailler.test_le_premier_travail_de_la_liste_passe_d_abord tests.test_quarts.Travailler.test_ce_qui_a_trop_attendu_passe_devant tests.test_quarts.Voyager.test_un_feu_ramene_a_la_minute
```

Parcours Web automatisé sur le code retenu, Node 24.22.3, Playwright 1.62.1, Chromium 156.0.8078.79, fenêtre de 1440 × 960. Le serveur local est lancé sans sauvegarde personnelle avec la commande suivante.

```sh
python -u -c 'from vaisseau.serveur import lancer; from vaisseau.jeu import Jeu; lancer(None,0,False,jeu=Jeu())'
```

Trois lignes Machines initialement à pourvoir, même titulaire au réacteur sur deux quarts, troisième quart attribué, cadre complet, ronde, exercice à deux, formation à deux, examen, fermeture du petit déjeuner, désignation permanente sans alerte, vérification du dépassement de 16 h sur la fiche, lecture de la passerelle et du magasin, retrait du seul matin. Appareillage Terre–Lune effectivement demandé depuis Commandement, plan J10 affiché sans heure inventée et deux affectations encore visibles après le départ. Ce parcours automatisé ne remplace ni l'essai humain, ni une campagne longue, ni l'intégrale sur une composition S0.

### Contrôle indépendant du lot S3 demandé dans #7, commentaire 8276735780

Contrôle S4 distinct en lecture seule sur `19d610cae27e25652009916e0bbb2baa02fdb891` / `22d1d9c37940eba1d9a0febe4e73606eba31358b`, même base #143. Les six cas de `python -m unittest -q tests.test_savoir_j353` passent. Un témoin supplémentaire a décliné dix états sur des copies de la carrière `Jeu(graine="cameras")`. `CAM.peut_observer` est faux hors du rôle, en absence déclarée, sans identité, hors bord, sans corps, sans conscience, après décès, sans vision ou sans cognition. Il est vrai pour le témoin présent en état de voir. Heure mondiale, mémoire des vues et notices inchangées à chaque lecture. Aucun corps recréé. Ce contrôle ne qualifie pas encore un assemblage des deux branches.

## Reprise demandée

S0 garde la composition et l'intégration. S1 garde l'avis indépendant et la revue des assertions. S2 doit vérifier le placement et les exceptions en alerte. S3 et S5 doivent vérifier sur la future composition les projections personnelles, la reprise et les libellés Web. Aucune intégrale déclenchée par S4. Ne pas traiter des valeurs par défaut de cette proposition comme des arbitrages de conception.
