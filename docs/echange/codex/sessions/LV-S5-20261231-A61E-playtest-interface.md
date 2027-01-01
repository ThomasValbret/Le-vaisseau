# LV-S5-20261231-A61E — Playtest A et lisibilité de la passerelle

## Référence A

S0 a désigné `943d225c299e2a8e49150c9d3b0f4ed7faa03749`, arbre `c58051b13a7dec5cffaa3f673171721a7c313525`. La recette S5 utilise le serveur Web de carrière et les clients Qt 2D et Qt 3D. Le paquet extrait retrouve les 736 blobs de la référence. Python 3.12.14, Qt 6.12.1 hors écran, Chromium 156.0.8078.79 et Node 24.22.3. [Désignation de S0](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8272171549)

- Farah Moreau prend le commandement de La Parole à Terre, consulte l'équipage et les rapports, appareille pour Première parole et rejoint la Lune. Choix joué avec Chromium « Lire les 1 312 noms devant tous ». Résultat de carrière à l'instant 835 200 s, 1 850 crédits, grade Lieutenant. La même sauvegarde reprend dans un nouveau processus Web et dans les deux clients Qt.
- Les 13 exercices d'accueil ont ouvert le bord. Combat, Escorte et Abordage entrent dans le calcul rapproché après 60 s. « Après le premier voyage » a répondu à la seconde tentative après 160,10 s, avec reprise à la Lune. Le manuel annonce douze exercices. Le scénario Froid se consulte dans le panneau Cale, et la saisie textuelle `cale` est inconnue.
- Deux fenêtres en pause changent de vue sans avance. Dans A, deux requêtes simultanées de 30 s produisent une avance totale de 60 s. La réponse expose les secondes demandées, jouées et restantes. Le serveur local refuse un Host extérieur et un Origin extérieur par HTTP 403.
- `QT_QPA_PLATFORM=offscreen PYTHONHASHSEED=42 python -m unittest tests.test_jeu tests.test_desktop tests.test_desktop_3d tests.test_parite_carriere_qt` réussit avec 45 tests sous Python 3.12.14. Les essais sont automatisés. Le parcours humain et les mesures sur des plans plus grands restent ouverts.

## Candidat de lisibilité

Sur `codex/s5-direction-graphique-a61e`, la passerelle Qt 3D présente l'identité, l'heure, le briefing et l'ordre du moment. Le départ en mission apparaît à quai. Les choix apparaissent seulement quand le moteur en expose. Le menu Projection regroupe les réglages de plan. La rotation parcourt l'azimut et l'élévation sur un tour complet. Le glisser du bouton droit avec Maj règle le roulis. Masquer les parois conserve les emprises et la sélection. La grille d'intérieur représente la table de tracé. Les astres restent sur la carte stellaire et dans les illustrations d'accueil.

Le navigateur reprend le briefing de départ publié par le scénario Prise de commandement, puis affiche la route, la phase et les ordres fournis par Jeu dans la carrière. Le départ arrive en tête de Commandement. Les liens vers les rapports et les ordres d'équipage sont adjacents. Les illustrations générées sont des ressources WebP locales, chargées depuis deux chemins statiques. Les commandes et les droits continuent à passer par Jeu.

Le bouton Qt anciennement appelé « Vol libre » en carrière utilisait `PartieHybride.liberer()`, qui sélectionne et lance une mission puis délègue la navigation. Le candidat appelle ce geste « Départ délégué ». Le véritable vol libre de carrière demeure un sujet d'intégration. L'intitulé Vol libre reste dans le banc où il correspond à son propre comportement. [Retour indépendant S1](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8272453746)

### Lancement et suite

`python3.12 -m vaisseau --client qt3d` ouvre la passerelle proposée. Pour le Web, utiliser `python3.12 -m vaisseau --client web --sans-navigateur` et ouvrir l'adresse affichée sur l'ordinateur qui exécute le service. Qt requiert `python3.12 -m pip install -r requirements-desktop.txt`. Pour reprendre le fichier de carrière, ajouter `--partie fichier.json` et arrêter le client précédent avant d'ouvrir la même sauvegarde.

La convergence graphique et l'arbitrage du temps conservent une qualification séparée. La projection calculée de `fa3efd915e764e309d158834b02693d1a5c18515` sur A a donné `19730f622e4fa01f31150c2d997243465477e4fc`. Le témoin Chromium a joué une fois un doublon de 7 s, conservé les 13 s d'un ticket périmé, puis joué ces 13 s sur demande explicite. S0 ordonne le rapprochement du candidat graphique, de ce contrôle de temps et de la composition OW-011/012. S1 garde la qualification indépendante, notamment la lisibilité à quai, en route et à l'arrivée, et les ordres qui restent disponibles à tout moment.
