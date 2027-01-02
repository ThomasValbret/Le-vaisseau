# Une passerelle, deux hôtes

[Décision du responsable X-D35 du 2 janvier 2027](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8296700952) · [Lancement](../DESKTOP.md) · [Règles](regles.md)

## Contrat commun

**S0** maintient une entrée depuis le dossier du jeu. Le raccourci et le lanceur propre au système appellent `python -m vaisseau`. Le sélecteur et la préférence de `vaisseau/lancement.py` précèdent la création de toute partie. L’installation consentie de Qt peut relancer Python dans l’environnement local. Seul l’interpréteur final ouvre le contrôleur.

**Le propriétaire métier** implémente la capacité, ses coûts, sa temporalité, ses droits et sa projection accessible une fois. **S5** présente ce contrat une fois dans les panneaux communs. Les vues intérieure 2D, intérieure 3D, tactique et stellaire consultent cette même carrière. Les règles et la géométrie restent dans les systèmes existants. La position d’un équipier, les portes et sa capacité d’agir conditionnent l’exécution réelle d’un ordre.

`vaisseau/serveur.py` dessert sur la boucle locale la même page et le même `Jeu`. Le navigateur et la fenêtre `QWebEngineView` de `vaisseau/bureau_qt.py` utilisent ce serveur. Les adaptations d’hôte se limitent à l’installation, la fenêtre, la fermeture, les entrées, les ressources et le rendu. Le son et les préférences locales d’affichage peuvent différer. Le choix du mode d’ouverture ne modifie ni l’horloge ni le fichier de partie.

## Autorité et fenêtres

- Le verrou système du lanceur porte sur le dossier de travail. Il est libéré à la fermeture ou à la mort du processus. Éviter d’ouvrir un fichier commun depuis deux installations distinctes.
- Lire `GET /etat`. Transmettre sur chaque `POST /commande` les champs `session_temps` et `revision` de la vue qui a servi à la décision. Remplacer la vue par la réponse. Pour les avances, conserver aussi le protocole de prise de contrôle par fenêtre et de ticket consommable.
- Sous `jeu.verrou`, un changement de session, une révision dépassée ou une référence absente entraîne un refus avec la projection à jour et `perimee`. Une avance refusée garde sa durée en solde. Ne jamais rejouer automatiquement l’ordre ni les clics en attente. Un pilote HTTP doit aussi suivre ce contrat.
- Le réglage `/ouverture` appartient à l’accueil local. Il ne peut ni changer la partie en cours ni créer un autre serveur.

## Retrait d’une ancienne présentation

Distinguer la possibilité, l’implémentation, la commande, la représentation et le diagnostic. Une action physique licite garde un chemin effectif. Un geste redondant peut disparaître. Un raccourci qui crée une indemnité sans travail ni approche ne se porte pas. S2 suit l’accostage effectif et son règlement. Les acteurs réalisent les opérations ordinaires selon les conditions locales. S5 expose les ordres utiles au capitaine et les moyens de déléguer.

Les modules des anciens clients et les anciens lanceurs de carrière sont retirés. Les bancs de plan, d’assaut et de combat restent distincts de la carrière. Les contrats d’entretien des drones par identité, de soins localisés, de colmatage et de conduite des services se traitent avec leurs propriétaires, indépendamment du choix de fenêtre. La commande métier demeure une voie utilisable quand elle est légitime.

## Recette indépendante S1

| Garantie à reprendre | Vérification sur la passerelle |
| --- | --- |
| Les anciens widgets représentaient le bord et ses volumes | Vérifier les pixels des deux vues, la rotation, les couches de la carte, les armes et la géométrie inchangée. Un clic de vue ne joue aucune durée. |
| Dossier, lieux, ordres et rapports | Vérifier destinataire et effet d’un ordre, refus sans droit et absence d’information non reçue. Ouvrir un portrait laisse la file d’ordres intacte. |
| Plusieurs clients partageaient les formats | Dans le navigateur, générer, commander et sauvegarder. Quitter, rouvrir dans Qt et reprendre le même instant. Répéter en sens inverse. Deux sauvegardes concurrentes issues de la même vue ne produisent qu’une écriture. |
| Continuation spatiale et pause | Reprendre en engagement, alterner les projections, jouer une seconde et retrouver la même interaction. La scène et les dialogues ne gouvernent pas le temps. |

Un test historique qui imposait le nom d’un exécutable, d’une classe ou un contournement de la simulation est remplacé selon X-D35. Conserver les garanties positives et négatives sur les conséquences. Les contrôles de poursuite, de franchissement des 6 000 secondes et de consommation restent dans les tests de carrière. Les contrôles graphiques utilisent Qt WebEngine et un navigateur réel. Un test hors écran Qt seul ne qualifie ni le navigateur, ni les pilotes GPU, ni l’intégration au bureau de chaque OS.

Sous Python 3.12 avec les dépendances Qt installées, exécuter dans des processus distincts si nécessaire.

```sh
python -m unittest tests.test_lancement tests.test_jeu.Page tests.test_page
python -m tests.recette_bureau_qt
python -m unittest tests.test_desktop tests.test_desktop_3d tests.test_interface_graphique_qt tests.test_raccords_desktop_qt tests.test_parite_carriere_qt tests.test_capitaine_situe_qt tests.test_sante_reconciliation_qt tests.test_continuations_spatiales_qt
```

## Références historiques, pas clients à lancer

| Branche ou outil | Classement |
| --- | --- |
| `quentin/playtest-desktop`, `quentin/playtest-3d` | Anciens portages Qt ; leurs apports ont rejoint l'intégration. Ne pas repartir de ces têtes anciennes pour jouer. |
| `cursor/playtest-integre-9758`, `cursor/integration-hybride-complete-ec88` | Étapes historiques de raccordement, pas une filière graphique concurrente à main. |
| `archive/moteur-2d` | Archive historique, pas le lancement actuel. |
| `claude/gifted-brown-w0lj5n` | Démonstration TypeScript autonome, non raccordée à la carrière Python. |
| `Partie3D`, `--combat`, `--abordage`, `--assaut`, `--plan` | Bancs et exercices explicitement hors carrière. Leurs diagnostics ou commandes directes ne démontrent pas les droits du capitaine. |

Ce classement ne supprime ni ne renomme de branche distante. Les anciens documents de prototype sont conservés comme historique, avec ce renvoi explicite.
