# LV-S5-20261231-A61E — Restitution et convergence

La base publiée de ce lot est `393aa9ca7c4d3b20e2ead865a57563beea3709c4`, arbre `26832ab8f3a7f5b564d0c14dba5cc2a9f94a2fb3`. #131 a repris les apports de #127, ensuite clôturée comme PR source. Le raccord de restitution, la composition de recette et le lot d’interface ont des références distinctes. [Rapprochement de S0](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8269626343)

## Restitution et continuation

- Le delta S5 `daeed0874952530408c1d844c78a65dbd8727acd` (arbre `3960a56bcf13ec7eaabc22e43df0cb0ff6d6e563`), sur `codex/s5-ow012-restitution-a61e`, part du lecteur S3 `8b14e6f7b7196e9ab34c3609fd07cebd509382f2`. `chantier/interface.py` dispose les pièces autorisées du lecteur pour la console, le journal et ses archives. `vaisseau/jeu.py` effectue la consultation hors de l’écriture de notices. Les versions gardent leur provenance et leur seconde de réception. Le simulateur hors carrière `python -m societe` conserve sa propre vue de diagnostic. [Lecteur S3](https://github.com/ThomasValbret/Le-vaisseau/commit/8b14e6f7b7196e9ab34c3609fd07cebd509382f2)
- Sur `9ef78ede84f8771f273f8e8890342b9a3ba9ae6f` / `ad1b5ac791f64eea72a2a9aeabaf186e376980f0` avant codec, 46 essais ciblés réussissent. Sur `836d77a886df1dd4e2e3ea460f59f3270ebe896f` / `80b533a5f634f7934c4e375306f80c0688ca24b0` avec le codec compact de S7 `b838d96`, 44 essais ciblés réussissent dans `tests.test_receptions_evenements`, `tests.test_interface_commandement`, `tests.test_occurrences` et `tests.test_pourparlers_durables`. Les deux sélections se recouvrent.
- Le témoin différé réussit sur les deux arbres. La seule adaptation au témoin préparé consiste à attester la nouvelle effectivement livrée par `_a_bord` au moyen du lecteur S3. Après la sauvegarde et sept secondes jouées, le texte reçu est accessible, l’autre controverse reste inconnue, aucune notice n’est ajoutée et l’horloge ne change pas lors de la lecture. Le test ajouté exerce également le journal courant, le journal paginé et les droits après la relève. [Fixture S0](https://github.com/ThomasValbret/Le-vaisseau/blob/98bf0b5f95e7ab228bdab68ce91d6a61c68233d7/docs/echange/codex/sessions/recette-s0-controverses-composee.py)
- Le script exact de S3 avec `--raccord` réussit sur la composition compacte. Son exécution instrumentée séparée confronte les trois reprises via le lecteur S7. L’occurrence `pirates|o51` numéro 1 garde sa référence avant et après sauvegarde et après la relève. Son état est `remplacee`. La nouvelle occurrence porte le numéro 2. La réponse ancienne ne résout pas la nouvelle occurrence. Le reçu privé ne suit pas la relève. [Témoin exact S3](https://github.com/ThomasValbret/Le-vaisseau/commit/fbd8bbb3b9ab0e1f6bc7e0c0258ae1fefb6dbcae)
- S4 retrouve l’arbre provisoire et confirme son contrôle médical Qt. S4 et S5 reproduisent l’échec de `tests.test_societe.Flux.test_vingt_ans_sans_blocage` sur cet arbre avec 1 467 381 caractères pour le plafond historique de 1 000 000. Le rejeu S5 sous CPython 3.12.14 et `PYTHONHASHSEED=42` dure 54,385 s. Le codec réversible réduit le volume sauvegardé et restitue l’état brut utilisé par ce test. La qualification du seuil revient à S1 et S0. S0 doit arrêter le SHA, l’arbre et le porteur de l’intégrale. [Recette S4](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8269908102)

## Lot graphique

`codex/s5-convergence-main-a61e` reprend le panneau commun existant à `7785c79`. Le code du rejeu Chromium est `737c44a0599d34ac16821b212348df3daba7fc09` / `20021224813bdd07f16bc3ae098f828a6dd40458`. Le périmètre couvre la présentation et la frontière de commandes HTTP. Le raccord à l’intégration reste à ordonner par S0. Pour C-M2, le lot s’appuie sur la carrière Python et la géométrie du moteur 3D de référence établi par C-D118. Il reprend la page et ses commandes déjà raccordées.

| Accès | Lot livré | Portage à poursuivre |
| --- | --- | --- |
| Coupe 2D et tactique/stellaire | Rendus existants, choix de l’écran, même panneau et saisie des ordres en navigation | Qualifier les voyages et engagements longs sur tous les écrans |
| Intérieur 3D | Volumes aux coordonnées physiques du plan installé, rotation, zoom, isolation d’un pont, personnes accessibles, feux observés et menu de la même case pour se déplacer ou inspecter | Inventaire des scènes 3D complexes, gravité et formes détaillées, interventions et édition volumétrique des réseaux. Le rendu utilise le Canvas existant |
| Commandement | Officiers, dossiers, ordres, archives, santé et réponses consultables dans les quatre représentations | Recette des chemins d’atelier, de changement de titulaire et de santé avec les prochains lots |
| Ordinateur | `--fenetre ADRESSE` ouvre la même page dans Chromium ou Chrome, sur le serveur local déjà lancé | Recette humaine du bureau et distribution sur les autres plateformes |
| Qt 2D, Qt 3D, terminal, bancs | Points d’entrée conservés | Qualifier les équivalences avant tout retrait |

Les parcours détaillés des clients historiques et la comparaison des stratégies figurent dans [l’inventaire de convergence](https://github.com/ThomasValbret/Le-vaisseau/blob/cac6d4d3d5b40b519c3eef6c03c57d8286fe3d64/docs/echange/codex/sessions/LV-S5-20261231-A61E-convergence.md).

Les tuiles 3D proviennent du plan autorisé. Le lecteur de coordonnées de S2 ne transmet ici que le repère du plan installé, dans `volumes_plan` à côté du plan commun. La CI rapide de `f4cc105` a détecté une incompatibilité quand les coordonnées étaient directement ajoutées aux tuiles. Le test historique de parité du plan de quai réussit sur `97e23d4` après séparation des deux champs. L’état d’une tuile reste soumis à l’observation existante. Les géométries d’installation et les états de fonctionnement des câbles, conduites, emprises complexes et appareils demandent un raccord avec leurs propriétaires S2 et S6. [CI rapide en échec avant correction](https://github.com/ThomasValbret/Le-vaisseau/actions/runs/53068230364)

Le serveur conserve un seul contrôleur `Jeu`. Chaque reprise explicite du temps remet à la fenêtre un ticket consommé sous le verrou du contrôleur. Toute tentative avec un ticket périmé, répété ou d’une autre fenêtre conserve les secondes demandées à l’état restant. La réponse indique les secondes demandées, jouées et restantes. Une alerte connue peut interrompre un pas. Le joueur peut demander de jouer le solde par pas compatibles avec le moteur, avec un décompte cumulé. La reprise d’une sauvegarde invalide le ticket précédent. La fenêtre desktop se rattache à l’URL existante. Le navigateur fonctionne hors ligne avec le serveur en boucle locale. Le partage d’une sauvegarde entre deux processus indépendants et l’hébergement distant demandent des contrats séparés.

Les demandes périodiques de ce lot sont émises par le navigateur au premier plan. Si les deux lots sont ensuite réunis, le témoin S3 devra demander le contrôle avant ses demandes de temps explicites, par accord avec S3. Le script exact a été qualifié sur le lot OW séparé.

## Essais graphiques exécutés

Le témoin sous Node 24.22.3 et Chromium 156.0.8078.79 compare la sauvegarde complète avant et après deux cycles de vues, le changement de pont et la sélection d’une case. Une seconde fenêtre s’ouvre sur le même serveur. Une demande de 13 s avec un contrôle périmé joue 0 s, avec 13 s restantes. Deux envois concurrents du même ticket à 7 s aboutissent à une seule avance de 7 s. La commande « Jouer le reste » joue ensuite les 13 s explicites. Le lancement `--fenetre` a été essayé avec Chromium hors écran et l’URL du serveur déjà lancé. L’essai couvre La Parole au départ, avec une capture 1440 × 857. Les performances sur de grands plans et la distribution desktop interactive restent à qualifier.

Le témoin confirme ensuite que le monde avance pendant l’ouverture du chantier et que la pause volontaire reste disponible. Le contrôle HTTP de sauvegarde et reprise sur `07ce0d3` a confirmé qu’un ticket de la carrière précédente ne joue aucune seconde. Les 32 essais ciblés ci-dessous réussissent sous CPython 3.12.14 et Qt hors écran sur `97e23d44c9a6fabfca9c1659bcd0806e6058159e` / `e607a99a05413e4a9516635961b674873952d6b5`.

```sh
export PYTHONHASHSEED=42 PYTHONDONTWRITEBYTECODE=1 QT_QPA_PLATFORM=offscreen
python -m unittest tests.test_jeu.Page tests.test_parite_carriere_qt tests.test_page tests.test_entrees_carriere
node docs/echange/codex/sessions/LV-S5-20261231-A61E-graphique.mjs /chemin/vers/dossier-de-captures
```

## Recette humaine proposée

1. Lancer `python -m vaisseau --jouer --sans-navigateur`. Ouvrir l’URL affichée dans le navigateur, puis `python -m vaisseau --fenetre ADRESSE` pour ouvrir le même contrôleur sur le bureau.
2. Démarrer en pause. Ouvrir les rapports et la santé, passer plusieurs fois par l’intérieur 2D et 3D, la tactique et la carte du système. Isoler un pont, sélectionner la même case dans les deux intérieurs, puis donner un ordre de déplacement ou d’inspection et vérifier le compte rendu.
3. Partir en mission. En partant d’une fenêtre en pause, reprendre l’avance depuis l’autre, puis reprendre la main. Vérifier l’heure et le solde affiché après interruption. Laisser vivre un trajet et ses activités sans répondre à une décision en attente.
4. Mettre en pause, sauvegarder, reprendre et comparer le titulaire, l’instant et les rapports accessibles. En cas de rencontre, vérifier que les deux représentations et les deux fenêtres retrouvent les mêmes contacts et que le passage d’un écran à l’autre ne résout aucune interaction.
