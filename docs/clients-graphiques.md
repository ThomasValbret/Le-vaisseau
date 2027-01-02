# Clients graphiques de carrière — référence de lancement

## Une carrière, plusieurs clients

La passerelle est commune au Web, au bureau Chromium et à la nouvelle fenêtre Qt WebEngine. Les clients Qt historiques restent disponibles.

| Client | Commande explicite de cette livraison | Autre entrée | Contrôleur |
| --- | --- | --- | --- |
| Navigateur | `python -m vaisseau --client web --partie partie.json` | `python -m vaisseau --jouer partie.json` | `vaisseau.jeu.Jeu` |
| Bureau Chromium | `python -m vaisseau --client bureau` | Bureau.cmd ou Bureau.command | le même `Jeu` |
| Passerelle Qt WebEngine | `python -m vaisseau --client qt` | Bureau-Qt.cmd ou Bureau-Qt.command | le même `Jeu` |
| Bureau Qt 2D | `python -m vaisseau --client qt2d --partie partie.json` | `python -m vaisseau.desktop partie.json` | le même `Jeu` |
| Bureau Qt 3D | `python -m vaisseau --client qt3d --partie partie.json` | `python -m vaisseau --desktop partie.json` | `PartieHybride` raccordée à `Jeu` |

`python -m vaisseau --clients` énumère ces entrées. `--partie` est facultatif ; pour commencer sans sauvegarde, omettre cette option. Les exemples avec `--partie partie.json` désignent une sauvegarde existante. Utilisez Python 3.12 et [les instructions Qt](../DESKTOP.md). La passerelle Qt utilise `requirements-qt.txt`. Les deux clients historiques se contentent de `requirements-desktop.txt`.

La vue 3D représente le bord physique et ses occupants ; la tactique et la carte du système sont d'autres vues, pas d'autres parties. L'ouverture de l'Atelier 3D depuis Qt 2D partage le contrôleur existant. Tous les clients lisent le même format de carrière. **Ne pas ouvrir simultanément deux processus indépendants sur un même fichier de sauvegarde : ce n'est pas un mode multiclient synchronisé.**

## État exact au contrôle du 29 décembre 2026

| Référence | Statut vérifié / usage |
| --- | --- |
| `main@3d2b552` | Référence intégrée après fusion de #107 ; contient les trois clients. |
| `codex/capitaine-situe-20261229@b672b6d` | PR #107 fusionnée, CI intégrale réussie ; ce n'est plus une branche à réintégrer. |
| `codex/interface-commandement-20261229` | PR #108 publiée, ouverte en brouillon. Tête initiale `6d2754a`, puis corrections de parité sur cette même PR. |
| `thomas-kimi-personnalisation-graphique` | Tête `9cb346d` au contrôle : aucun commit propre face à #108. Pas un quatrième client plus avancé. |

Les options `--client`, `--partie`, `--clients` et le rendu amélioré sont dans la proposition #108, **pas encore dans le main contrôlé**. La CI initiale `52440109677` de #108 a échoué ; cinq assertions ont été reproduites puis traitées. Le résultat de la tête corrigée doit être vérifié séparément. Voir [le rapport de parité](echange/codex/parite-carriere-2026-12-29.md).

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

Qt 3D présente ses propres panneaux résumés à partir de la réponse publique `Jeu.etat()`. **Passerelle complète** y ouvre les dix panneaux de Qt 2D avec ce même contrôleur, sans recréer la carrière : commandement, équipage, dossier, travail, cale, port/mission, monde, rapports, carte et atelier. Le minuteur parent est arrêté ; seul le panneau actif demande l'avancement. La fermeture arrête le minuteur de ce panneau.

| Fonction | Navigateur | Qt 2D | Qt 3D |
|---|---|---|---|
| Date, état reçu, commandes | API `Jeu` | Même API | Façade vers le même `Jeu` |
| Vue du bord | Vue web | Coupe Qt | Projection 3D du même bord |
| Rapports et décisions | Réponse publique | Réponse publique | Résumés publics et Passerelle complète |
| Panneaux de carrière avancés | Panneaux web | Dix panneaux natifs | Les mêmes dix panneaux, accessibles sans nouvelle partie |
| Tactique et carte | Vues canoniques | Vues canoniques | Vues canoniques ; aucune arène ajoutée |
| Banc technique | Lancement explicite | Lancement explicite | Diagnostics seulement en banc explicite |

Un test associe un vrai serveur HTTP et les widgets des deux clients Qt au même contrôleur. Cela vérifie données, commandes et calendrier sur les cas exercés, **pas la parité exhaustive de tous les boutons**. Le rendu web n'est pas validé visuellement par ce test. Les contraintes de sauvegarde/scène, dossiers médicaux de #94 et actions historiques à reprendre restent identiques ou explicitement ouvertes ; aucun écran ne vaut preuve de leur achèvement.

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
