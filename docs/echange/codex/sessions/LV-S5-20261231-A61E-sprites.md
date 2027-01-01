# La Parole · recette graphique S5

Session LV-S5-20261231-A61E, branche `codex/s5-sprites-a61e`. La passerelle commune `67a477684763f65d7a18a2eec4569c5f84523e5a` est reprise sur le main de #138 `8016a4f1ef78e1e3d8910ac1d720a1d415481c13` par `2d1cf727c785446dc44e3f75c5ae779819e9fa8a` (arbre `82d6f789ba5f84c8de7d35af491eaf2290c084a5`). #137 est paru depuis. S0 garde l'ordre d'intégration et S1 la qualification indépendante.

## Démarrer

Extraire l'archive Git dans un répertoire inscriptible. Depuis sa racine, avec Python 3.12 et un navigateur local, lancer une seule carrière.

```sh
python3.12 -m vaisseau --client web
```

Sous Windows, remplacer `python3.12` par `py -3.12`. Pour une fenêtre dédiée, utiliser `--client bureau` avec Chrome ou Chromium. Pour rejoindre la carrière déjà lancée, ouvrir son adresse locale ou utiliser `python3.12 -m vaisseau --fenetre ADRESSE` en remplaçant ADRESSE par celle du serveur. Laisser ce serveur ouvert. Un second lancement indépendant crée un autre processus. Les clients Qt historiques restent disponibles séparément.

## À examiner en playtest humain

1. Créer une carrière avec un nom de sauvegarde neuf. Lire « Première parole », la destination et le motif de la mission. Ouvrir un portrait, revenir au commandement et identifier la dernière information reçue. Vérifier la lisibilité des libellés, des choix et des ordres au clavier.
2. Comparer les ponts 1, 3 et 4 en 2D et 3D. Sur Machines, inspecter le réacteur, sa matière et les composants montés. Sur Habitation, retrouver les tubes lance-missiles. Sur Passerelle, repérer la tourelle, les capteurs et les lance-leurres. Vérifier les emplacements et l'absence de diagnostic ajouté sur une pièce non observée.
3. En 3D, tourner librement, essayer Maj pour le roulis, zoomer et recentrer. Alterner « Vue extérieure », « De dessus », « Masquer les parois » et « Isoler le pont ». Cliquer une plaque de la coque et choisir « Voir ce pont en coupe ». Contrôler la lisibilité des ponts superposés et les détails de propulsion par-dessous.
4. Au chantier, parcourir le nuancier et la liste. Vérifier les refus, le prix et la masse. Le choix de l'échantillon prépare la sélection dans la palette. Seuls les ordres du jeu peuvent changer la construction. Sortir sans commander de travaux.
5. Appareiller, consulter successivement les cartes tactique et stellaire et le dossier médical. Garder le commandement accessible sans réponse imposée. Comparer le temps écoulé et le solde demandé aux changements de fenêtre. À la Lune, arbitrer, sauvegarder et reprendre. Noter le premier endroit où une commande, une provenance ou un refus n'est pas compris.

## Origine et limites

Le responsable demande des silhouettes adaptées au plan, aux matériaux et aux technologies. Le choix graphique des teintes et des gravures relève de S5. Les six planches originales locales sont distribuées avec le jeu. Les illustrations de rubriques ont une fonction décorative. Les silhouettes réutilisables sont attribuées par nom, sans servir d'identité de simulation. Le style tuiles demeure disponible.

La coque suit les cases et les niveaux de la projection installée. Les biseaux, reliefs et détails des appareils sont indicatifs. Leur forme ne donne ni mesure de collision, ni visée, ni preuve de mise en marche. Les tuyères utilisent le sens fourni par le plan. Les autres appareils extérieurs sont orientés selon leur appui. Les pièces sans modèle particulier gardent un pictogramme ou un volume générique. Les vues superposées utilisent un tri par profondeur moyenne. Contrôler les occultations aux angles rasants et isoler un pont pour lever une ambiguïté.

L'acier, l'aluminium, le titane, le régolithe fritté, le composite et l'alliage magnétique ont chacun une finition. Les variantes proviennent uniquement des procédés et versions montés du plan reçu. Une matière inconnue conserve une teinte neutre. Les repères de montage et légendes dépendent des composants, sans lire les recherches privées. Les dégâts demandent un état communiqué. La couleur d'un revêtement ne garantit jamais l'intégrité.

Pas de changement du moteur, des acquisitions, de l'horloge, des droits d'ordre, des sauvegardes ni du catalogue. Ce lot ne règle ni les suites de reddition avec pli, ni la première écriture concurrente de sauvegarde. Ces travaux sont coordonnés séparément. Le mode bureau est la présentation Web dans une fenêtre locale. Le dessin des deux anciens clients Qt reste inchangé.

## Rejeux automatisés

Node 24, Chromium et Python 3.12. Exécuter uniquement sur une partie de recette. Le premier script ouvre son propre serveur et contrôle aussi les demandes concurrentes et l'égalité de l'export de carrière. Avec X11 et `ESSAI_BUREAU=1`, la seconde fenêtre est celle du client bureau. Sinon, le script utilise deux pages. Les profils Chromium de recette sont temporaires.

```sh
mkdir -p captures
ESSAI_BUREAU=1 PYTHON=python3.12 PYTHONDONTWRITEBYTECODE=1 PYTHONHASHSEED=42 node docs/echange/codex/sessions/LV-S5-20261231-A61E-graphique.mjs captures
```

Pour le parcours de carrière, lancer un serveur local de recette dédié, puis le second bloc depuis un autre terminal. Utiliser un dossier neuf et l'adresse imprimée par le serveur si le port change.

```sh
python3.12 -m vaisseau --client web --sans-navigateur --port 8786
```

```sh
node docs/echange/codex/sessions/LV-S5-20261231-A61E-parcours.mjs trajet http://127.0.0.1:8786/
```

Pour les tests Python avec PySide6 disponible, utiliser le sous-ensemble suivant.

```sh
QT_QPA_PLATFORM=offscreen PYTHONDONTWRITEBYTECODE=1 PYTHONHASHSEED=42 python3.12 -m unittest -v tests.test_entrees_carriere tests.test_parite_carriere_qt tests.test_interface_commandement.Clients tests.test_jeu.Page tests.test_jeu.Bord.test_creation_et_exercice_ne_reprennent_pas_une_sauvegarde tests.test_page
```

Ces contrôles locaux couvrent une partie des parcours. La recette humaine, les autres configurations et la CI d'intégration ont leurs propres verdicts.

## Repères visuels

Captures automatiques de la carrière de départ sur l'arbre de travail `506c4a6d25a92a300a10e14f6c950d31fea3a9ed` avant ajout de cette note et des quatre fichiers PNG. CPython 3.12.14, Node 24.22.3 et Chromium 156.0.8078.79 sous Linux, seconde fenêtre sur X11 virtuel. Aucune séance humaine n'est déduite de ces images.

[Coque du bureau](LV-S5-20261231-A61E-captures/exterieur-bureau.png) · [Coupe en volume](LV-S5-20261231-A61E-captures/interieur-3d.png) · [Composants du réacteur](LV-S5-20261231-A61E-captures/montage.png) · [Nuancier du chantier](LV-S5-20261231-A61E-captures/materiaux.png)
