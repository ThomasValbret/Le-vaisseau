# Parité des clients et registre des contenus de carrière — 29 décembre 2026

## Mandat, référence, périmètre

Poursuivre les raccords oubliés, vérifier les clients graphiques, suivre systématiquement fonctionnalités, technologies, objets et histoires prévus pour la carrière. Armes, protections et détecteurs sont des objets du même monde ; **aucun mode combat n'est réintroduit**. La référence est la PR #108 à `6d2754a`, après #107 fusionnée dans `main@3d2b552`. Cette correction poursuit #108, sans reprise de la branche santé ni modification d'une règle physiologique.

## La CI précédente avait réellement échoué

Le run intégral `52440109677` sur `6d2754a` a cinq assertions en échec, reproduites localement avant correction. Les 56 tests du transfert précédent ne constituaient donc pas une validation intégrale.

| Cas | Correction |
|---|---|
| `test_vivres.Compter.test_la_page_montre_le_compte_pas_le_stock` | Voir des caisses ne compte pas les repas ; mémoire publique selon le registre déclaré, jusqu'à l'inventaire effectif. |
| `test_acceleration.Marche.test_une_forte_poussee_cloue_l_equipage` | Une accélération ressentie par le capitaine conscient garde son auteur ; le filtre ne la supprime pas comme fait inconnu. |
| `test_impacts_monde.ImpactsMonde.test_impact_sur_bord_sans_vue_tactique` | Un choc sur notre coque porte une preuve locale, sans dévoiler l'auteur du tir ou le bilan technique exact. |
| `test_objets_bord.Bruler.test_sans_air_pas_de_feu` | Attente historique de purge instantanée remplacée par une consigne puis le geste ; les tests dédiés vérifient l'exécution et le refus si quelqu'un entre entre-temps. |
| `test_quai.Flotte.test_on_regarde_le_plan_d_un_vaisseau_sans_quitter_le_sien` | Le plan public conserve la géométrie, pas un état omniscient ; invariance du vrai vaisseau conservée. |

Ces cinq cas ont ensuite réussi. Deux tests historiques changent une attente incompatible avec le mandat, sans suppression. L'alarme de projectile est maintenant consommée avec sa preuve même au passage de minuit ; une approche non observée ne réutilise plus une preuve laissée par un choc. Les approches détectées peuvent produire une notice instrumentale sans rétablir l'annonce de missiles invisibles. Le planificateur historique des rencontres reste à extraire : cela ne certifie pas toute la chaîne des rencontres.

## Même jeu, pas nécessairement mêmes widgets

Qt 3D utilisait encore des lectures directes de `Vol3D` et du solveur dans ses panneaux. Son résumé de carrière lit maintenant `Jeu.etat()` via `lecture_bord.lecture_carriere`. Navigation, intendance, personne sélectionnée, journal et choix de mission viennent des données publiques communes. Les choix conditionnels gardent leur numéro filtré. La présentation de plan n'affiche plus un vecteur de poussée réel ou un état corporel caché sous couvert de dessin. Les bancs explicites conservent leurs diagnostics.

Le bouton **Passerelle complète** ouvre les dix panneaux existants de Qt 2D dans Qt 3D, avec le même objet `Jeu`, la même carrière et la même simulation. Le minuteur de la fenêtre parente est arrêté ; le panneau actif demande seul les pas au calendrier commun. La fermeture arrête et détruit son minuteur. Ce n'est pas un nouveau client connecté à une copie de sauvegarde. Les fonctionnalités complexes (commandement, dossiers, travaux, cale, mission/port, monde, rapports, carte, atelier) sont ainsi accessibles sans nouvelle implémentation divergente.

La comparaison inclut un vrai serveur HTTP local et les widgets Qt : une commande HTTP fait avancer leur même calendrier d'une seconde ; une consigne passée par le panneau natif est relue par l'API web. Ce test ne certifie pas le rendu JavaScript dans Chromium. Les clients restent des présentations différentes ; ni tous les anciens dialogues, ni toutes les commandes textuelles, ni toutes les situations de combat n'ont été rejoués.

## Histoires : les choix ont un effet dans le bord

Les affaires d'amitié et de dispute annonçaient une réunion/séparation de quarts sans changer les horaires. `vie.appliquer_quarts`, appelé par le vrai choix de carrière, émet désormais la consigne existante. Réception différée, sauvegarde du message et refus d'une personne isolée sont testés. Aucun changement de quart ne relève magiquement un poste protégé. Les textes promettent une consigne transmise, pas une exécution déjà accomplie.

L'inventaire développe les **92 entrées de récit du corpus annoncé** : cinq missions, seize passés personnels, huit situations, huit demandes, cinquante-trois occasions et deux affaires de bord. Il conserve aussi les propositions historiques et celles de la réserve, dont 24 événements et 22 missions. Cela n'ajoute pas 92 nouveaux scénarios et ne prouve pas qu'ils ont tous été joués. Les demandes non réalisées restent lisibles avec source et statut.

## Un premier apport de catalogue vérifié

Reprise sélective de la proposition #100, source exacte `Game-generation/Le-vaisseau@32de8335056123f443c8ed1ff4dffc4af5f81897` :

| Entrée | Destination | Effet/limite |
|---|---|---|
| `traitement_signal_avance` | `technologies/donnees/14_capteurs.txt` | Prérequis existants, effet agrégé réduit et associations aux deux détecteurs ; pas de modèle de bruit prétendu. |
| `lidar_multispectral` | `objets/donnees/07_detection.txt` | Détecteur optique actif, énergie, masse et précision ; pas d'analyse chimique non simulée. |
| `interferometre_optique` | même catalogue | Détecteur optique passif, contraintes matérielles et savoir. |
| `blindage_ceramique` | `objets/donnees/05_combat.txt` | Catégorie défense, prérequis céramique, masse et blindage réellement lus. |
| `missile_eclair` | `objets/donnees/08_armes.txt` | Famille missile existante ; lecteurs de munition et atelier, sans stock initial gratuit. |

Disponibilité locale dépendante des connaissances, choix/placement à l'atelier, masse, protection, détection, prix de construction et sauvegarde d'un drone réel sont testés hors engagement. Les autres implantations navire/station, la commercialisation de toute catégorie et chaque trajectoire en action ne sont pas certifiées par ces tests. Aucun fichier du moteur `Bataille` n'est modifié pour ces ajouts.

Les nouvelles entrées ne doivent plus retirer une amélioration générique pour conserver artificiellement 1 400 technologies. Les 1 400 identifiants précédents sont conservés, soit 1 401 technologies après cet ajout et 824 objets. Les douze technologies avec revers de la réserve sont rapprochées des nœuds déjà présents : pas de doublons et pas de promesse que tous leurs revers sont jouables.

Chaque ajout ou modification du catalogue proposé est désormais suivi : **56 technologies, 168 objets proposés et 64 modifications**, avec source, arbre/catégorie de destination et raison de non-adoption. La reprise intégrale reste exclue. Les contenus incompatibles tels quels sont signalés ; les autres propositions non retenues restent à réconcilier, pas à faire disparaître de la documentation.

## Preuves et recette

24 nouveaux tests réussis sur le lot préparé : 14 métier, cinq widgets/API HTTP et cinq d'inventaire. Les cinq échecs initiaux ont été reproduits puis corrigés. Une autre exécution avec les tests d'approches a réussi ; ces ensembles se recouvrent, ne pas additionner leurs totaux. Compilation Python, syntaxe JavaScript et contrôle du diff effectués. La campagne élargie et la CI de la tête publiée doivent être lues dans leur relevé propre ; aucun résultat d'un ancien SHA ne les remplace.

```sh
python -m unittest tests.test_parite_carriere tests.test_inventaire_carriere
QT_QPA_PLATFORM=offscreen python -m unittest tests.test_parite_carriere_qt
python -m unittest tests.test_vivres tests.test_acceleration tests.test_objets_bord tests.test_quai tests.test_impacts_monde tests.test_approches
python -m unittest tests.test_objets tests.test_filiere tests.test_munitions tests.test_missiles tests.test_arsenal tests.test_engins tests.test_armurerie tests.test_veille tests.test_technologies
```

## Limites préservées, pas masquées

- La carrière conserve encore le solveur historique `Bataille`, ses appels et certaines contraintes de fil/scène. La sauvegarde en scène et l'autonomie complète des drones ne sont pas livrées ici.
- La chaîne des instruments, l'intercom détaillé, le messager physique, les journaux hérités et toutes les commandes de port restent à vérifier. Les panneaux médicaux appartiennent à #94 ; aucune combinaison avec sa tête mouvante n'est validée.
- Aucun mensonge universel, interrogatoire infaillible ou intrigue TypeScript importée. Les agents ont besoin de mobiles, occasions, actes et traces dans le monde existant.
- L'inventaire est un index de développeur ; il ne donne pas les histoires secrètes au capitaine et ne ferme pas le backlog Notion.

Les modifications communes à santé (notamment `quarts.py`, `carriere.py` et les clients) doivent être rapprochées par changement, jamais remplacées en bloc. L'autorité temporelle demeure dans `horloge.py`, inchangée.
