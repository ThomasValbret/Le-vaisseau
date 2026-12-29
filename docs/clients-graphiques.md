# Clients graphiques de carrière — référence de lancement

## Une branche d'intégration, trois clients

**Le jeu intégré vit dans `ThomasValbret/Le-vaisseau:main`. Il n'existe pas une branche graphique à récupérer séparément pour obtenir ses fonctionnalités.** Les trois clients ci-dessous vivent dans le même arbre et utilisent la même carrière. Les branches de développement sont des candidatures à l'intégration, pas trois variantes du jeu.

| Client | Commande explicite de cette livraison | Alias déjà présent dans main | Contrôleur |
| --- | --- | --- | --- |
| Navigateur | `python -m vaisseau --client web --partie partie.json` | `python -m vaisseau --jouer partie.json` | `vaisseau.jeu.Jeu` |
| Bureau Qt 2D | `python -m vaisseau --client qt2d --partie partie.json` | `python -m vaisseau.desktop partie.json` | le même `Jeu` |
| Bureau Qt 3D | `python -m vaisseau --client qt3d --partie partie.json` | `python -m vaisseau --desktop partie.json` | `PartieHybride` raccordée à `Jeu` |

`python -m vaisseau --clients` énumère ces entrées. `--partie` est facultatif ; pour commencer sans sauvegarde, omettre cette option. Les exemples avec `--partie partie.json` désignent une sauvegarde existante. Python 3.11 ou plus récent ; les clients Qt demandent `python -m pip install -r requirements-desktop.txt`. Sous Windows, `py` peut remplacer `python`.

La vue 3D représente le bord physique et ses occupants ; la tactique et la carte du système sont d'autres vues, pas d'autres parties. L'ouverture de l'Atelier 3D depuis Qt 2D partage le contrôleur existant. Les trois clients lisent le même format de carrière. **Ne pas ouvrir simultanément deux processus indépendants sur un même fichier de sauvegarde : ce n'est pas un mode multiclient synchronisé.**

## État exact au contrôle du 29 décembre 2026

| Référence | Statut vérifié / usage |
| --- | --- |
| `main@9cb346d` | Référence distante intégrée, après les PR 104–106 ; contient déjà les trois clients. |
| `codex/capitaine-situe-20261229@b672b6d` | PR #107 distante ouverte, en brouillon au contrôle initial. Première correction du capitaine situé, pas encore dans main. |
| `codex/interface-commandement-20261229` | **Branche locale de cette livraison**, descendante exacte de `b672b6d`. Commandes explicites, rapports/ordres et lisibilité de ce lot. Publication distante non effectuée ; le manifeste livré donne son SHA. |

Les options `--client`, `--partie`, `--clients` et le nouveau rendu appartiennent à cette livraison locale, **pas encore au main distant**. Rien ne doit laisser entendre qu'une PR supplémentaire aurait été ouverte ou fusionnée.

## Références historiques, pas clients à lancer

| Branche ou outil | Classement |
| --- | --- |
| `quentin/playtest-desktop`, `quentin/playtest-3d` | Anciens portages Qt ; leurs apports ont rejoint l'intégration. Ne pas repartir de ces têtes anciennes pour jouer. |
| `cursor/playtest-integre-9758`, `cursor/integration-hybride-complete-ec88` | Étapes historiques de raccordement, pas une filière graphique concurrente à main. |
| `archive/moteur-2d` | Archive historique, pas le lancement actuel. |
| `claude/gifted-brown-w0lj5n` | Démonstration TypeScript autonome, non raccordée à la carrière Python. |
| `Partie3D`, `--combat`, `--abordage`, `--assaut`, `--plan` | Bancs et exercices explicitement hors carrière. Leurs diagnostics ou commandes directes ne démontrent pas les droits du capitaine. |

Ce classement ne supprime ni ne renomme de branche distante. Les anciens documents de prototype sont conservés comme historique, avec ce renvoi explicite.

## Ce qui est effectivement commun et ce qui ne l'est pas

Carrière, missions, personnes, sauvegarde, temps et conséquences passent par les autorités communes. Les comptes rendus machines/sécurité/navigation/intendance utilisent le même fournisseur de connaissance ; les demandes et les ordres courants suivent les quarts.

Cela ne certifie pas la parité de tous les boutons. Le chantier historique reste particulièrement complet côté navigateur et Qt 2D. Le client Qt 3D conserve des limites de widgets et certaines commandes avancées historiques. La sauvegarde en scène active et les verrouillages du fil de scène ne sont pas résolus par cette livraison. Les dossiers médicaux relèvent du chantier santé indépendant.

## Lire la vue

Les petites étiquettes nomment le plan installé : ce ne sont pas des instruments donnant l'état réel. Le survol fournit le nom complet et distingue un emplacement observé d'un état non observé. Les silhouettes différencient tourelle, tubes lance-missiles, défense rapprochée, réservoirs et équipements intérieurs. Une option d'affichage ne pose, ne déplace ni ne répare un objet.

La coupe initiale est celle du capitaine, tournée vers les faces portant les meubles. Les noms tentent plusieurs positions et s'effacent lorsque la place manque plutôt que de se superposer ; le survol demeure. Les armes sont les objets déjà installés, avec leurs positions et faces réelles. Un plan connu n'autorise ni diagnostic caché ni invention d'une arme.

## Recette

```sh
python -m vaisseau --clients
python -m unittest tests.test_interface_commandement
QT_QPA_PLATFORM=offscreen python -m unittest tests.test_interface_graphique_qt
node --check vaisseau/jeu.js
node --check vaisseau/rendu.js
```

Les captures livrées sont celles des vrais clients Qt sur une carrière `parole`, pas celles d'un banc. Le rendu navigateur n'a pas été vérifié visuellement dans cet environnement : Chromium refuse la navigation locale avec `ERR_BLOCKED_BY_ADMINISTRATOR`. La syntaxe JavaScript et les tests Python de page/API sont distincts de cette validation visuelle.
