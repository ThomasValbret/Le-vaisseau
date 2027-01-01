# Jouer à Le Vaisseau · Playtest A

Le playtest A est une version de la carrière intégrée sur `main`. Il commence à bord de La Parole avec la graine `parole`.

| Référence | Valeur |
| --- | --- |
| Identifiant de livraison | `playtest-A-943d225c` |
| Commit intégré | `943d225c299e2a8e49150c9d3b0f4ed7faa03749` |
| Arbre Git | `c58051b13a7dec5cffaa3f673171721a7c313525` |
| Qualification de l’arbre | Six groupes et agrégateur réussis sur le contrôle de fusion de #134 |

[Télécharger l’archive du playtest A](https://github.com/ThomasValbret/Le-vaisseau/archive/943d225c299e2a8e49150c9d3b0f4ed7faa03749.zip) · [Intégrale #134](https://github.com/ThomasValbret/Le-vaisseau/actions/runs/53065366354) · [Essais rapides sur main](https://github.com/ThomasValbret/Le-vaisseau/actions/runs/53070005820)

## Lancer dans le navigateur

Installer Python 3.12, décompresser l’archive puis ouvrir un terminal dans le dossier extrait. Le client web utilise la bibliothèque standard de Python.

```sh
python3.12 --version
python3.12 -m vaisseau --client web --graine parole
```

Sous Windows, remplacer `python3.12` par `py -3.12`. Si le navigateur s’ouvre mal, utiliser `--sans-navigateur --port 8770` et ouvrir `http://127.0.0.1:8770/`. Le serveur local n’écoute que l’interface de bouclage. Arrêter cette instance avec Ctrl+C dans le terminal.

Les clients Qt 2D et 3D ouvrent la même carrière. Ils utilisent Python 3.12 et les dépendances de bureau. [Installer et lancer les clients Qt](DESKTOP.md) · [Clients, alias et archives](docs/clients-graphiques.md)

## Premier trajet et reprise

1. À l’accueil, garder la graine `parole`, choisir un nouveau fichier de sauvegarde et cliquer **Prendre le commandement**.
2. Consulter **Équipage**, **Commandement** et **Carte du système**. Ouvrir **Port** pour lire le plan de vol.
3. Cliquer **Partir** et avancer le temps. Espace bascule la pause et 1 à 6 règlent l’allure hors d’un champ de saisie.
4. Choisir la décision d’arrivée disponible. La carrière se poursuit à quai.
5. Cliquer **Sauvegarder**, revenir à **Accueil**, renseigner le même fichier puis cliquer **Reprendre**.

Le fichier par défaut est `partie.json` dans le dossier de lancement. Conserver une copie avant d’essayer un autre build et ouvrir une seule instance à la fois sur un fichier. Ce SHA lit les formats de carrière 10 et 11. Le format 11 exige une activité spatiale enregistrée. Un fichier d’exercice, de banc 3D ou d’une livraison ultérieure mérite une vérification séparée.

Le champ de commande accepte notamment `aide`, `etat`, `postes`, `capitaine`, `besoins`, `repas`, `gravite`, `vie`, `journal`, `monde` et `depeches`. L’accueil propose aussi des situations préparées sur le même moteur. Le premier trajet de la carrière peut rester calme.

Pour poursuivre cette campagne en Qt, sauvegarder, arrêter le serveur web puis ouvrir le même fichier avec `python3.12 -m vaisseau --client qt2d --partie partie.json` ou `python3.12 -m vaisseau --client qt3d --partie partie.json`. En Qt 2D, l’ouverture de l’Atelier 3D réutilise le contrôleur déjà ouvert. Dans le parcours continu, contrôler la date et la situation avant et après chaque changement de vue ou de client.

## Portée de cette version

| Statut | Fonctionnalités |
| --- | --- |
| Accessibles | Carrière de La Parole, accueil, équipage, commandement, rapports, port, voyage et décision d’arrivée, plan intérieur, carte du système, tactique, sauvegarde et reprise. |
| Partielles | Parité entre navigateur et Qt, représentation des contacts et des conséquences, interfaces du chantier et de certains catalogues. Les présentations et commandes disponibles varient selon le client. |
| Hors livraison A | Les changements OW-011/012 du candidat `ecab922a` et les deltas encore ouverts dans #94, #133, #135, #136 et #137. Les exercices et bancs se lancent par leurs points d’entrée dédiés. |

Une partie du chantier et de l’économie s’explore encore par les commandes du bord. La carte ne prétend montrer que les pistes et informations accessibles au capitaine. [Détail des éléments partiels](docs/playtest/non-integres.md)

Dans une poursuite, le franchissement de 30 000 km peut encore provoquer la restitution du calcul spatial alors qu’un ordre d’approche est en cours. Le témoin reproduit ce cas sur la référence A. [Anomalie et correctif en qualification](https://github.com/ThomasValbret/Le-vaisseau/pull/137)

Une reddition peut encore débiter la moitié de la caisse à la restitution d’un combat. Le scénario de carrière **Combat spatial** reproduit le débit à distance, 1 500 → 750 crédits, sans modification du stock. La prise ou la remise matérielle doit être raccordée avant de qualifier ce parcours. [Constat indépendant S1](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8272473479) · [Reproduction et responsables](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8272500128)

Pour signaler une anomalie, indiquer `playtest-A-943d225c`, le client, le système, la graine, le jour et l’heure de bord, les étapes et le résultat observé. Joindre une copie de la sauvegarde si elle permet de reproduire le cas.

## Parcours vérifié sur l’archive A

L’archive GitHub a été téléchargée et ses 736 fichiers ont été comparés aux blobs du commit. Le parcours S0 a utilisé CPython 3.12.14 et Chromium 156.0.8078.79 sous Linux, depuis une extraction neuve. Accueil, prise de commandement, équipage, carte stellaire et départ ont été exercés dans le navigateur. Les demandes de temps et la décision d’arrivée ont emprunté le serveur local. La carrière est revenue à quai. Le fichier au format 10 a ensuite été repris par un nouveau processus serveur, à la même minute de bord, 930.

La même sauvegarde web est aussi reprise dans un contrôle hors écran des fenêtres Qt 2D et Qt 3D raccordées au même `Jeu`. L’ouverture et la lecture de la vue conservent l’état de la carrière et son instant. Un pas d’une seconde fait avancer les deux fenêtres sur la même horloge. Les deux fenêtres conservent les mêmes objets de domaine pour la société et l’histoire du monde.

## Publier une livraison suivante depuis main

1. Épingler le SHA et l’arbre intégrés. Vérifier que l’intégrale qualifie ce même arbre et consigner son exécution. Attribuer un identifiant unique à la livraison.
2. Produire l’archive depuis le SHA épinglé. Télécharger l’artefact destiné au testeur, extraire une copie neuve et comparer les fichiers de jeu à l’arbre publié. Vérifier que l’identifiant du build est visible dans l’entrée du jeu ou dans l’interface du lanceur livré et qu’il correspond à la fiche de livraison.
3. Noter la version de Python et les dépendances validées par client. Rejouer l’installation, la nouvelle carrière, un trajet, la sauvegarde et la reprise avec un processus neuf. Vérifier les sauvegardes prises en charge et les refus attendus. Dater les preuves et les attacher au SHA.
4. Publier les commandes, les fonctionnalités accessibles, partielles et hors livraison, les anomalies connues et les preuves des parcours exécutés. Vérifier le lien de téléchargement ou, si un accès distant est disponible, celui de la session authentifiée. La version web de jeu reste en écoute locale et un accès distant doit respecter cette frontière.
