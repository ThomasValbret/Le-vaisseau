# Ce qui reste à faire : dossier d'intégration pour Cursor

État relevé le 25 décembre 2026, `main` à `ac622ed`. Claude s'arrête d'écrire du code ; Cursor prend l'intégration.

Ce dossier décrit l'intégration telle qu'elle était avant la carrière hybride. Il n'est plus le mandat courant. L'état réel, les masses mesurées et les défauts encore ouverts sont dans [la passation](../integration-hybride/passation.md). Ne pas relancer les lots L1 à L9 comme s'ils n'avaient pas commencé. La carrière hybride se lance déjà. Le plan à trois ponts n'est pas adopté. Une fusion de la branche 3D seule ferait encore disparaître la carrière : ne pas fusionner dans `main` depuis ce dossier.

## Par où commencer

1. Lisez [l'état et les fusions](01-etat-et-fusions.md) avant toute fusion. **La branche 3D se fusionne sans conflit et fait pourtant disparaître la carrière au lancement.**
2. Prenez les lots dans l'ordre ci-dessous. Chacun se termine par un critère « Fait quand ».
3. Pour un doute sur une règle du jeu, la référence est [decisions.md, jusqu'à C-D119](https://github.com/ThomasValbret/Le-vaisseau/blob/claude/project-thread-ye4bgx/docs/echange/claude/decisions.md). La copie de `main` est plus ancienne.

| Page | On y trouve |
|---|---|
| [01 État et fusions](01-etat-et-fusions.md) | pull requests, conflits, accords attendus, défauts connus |
| [02 Moteur 3D](02-moteur-3d.md) | raccord de la carrière, tuyères, tambours, anneaux, bottes, conversion des 39 vaisseaux, affichage |
| [03 Monde vivant](03-monde.md) | Terre en pays, politiques, recherche par domaine, flottes, ressources, migrations, conflits |
| [04 Vie à bord et carrière](04-bord-et-carriere.md) | commandement, équipage, missions, information, combat, économie, écrans |
| [05 Réserve d'idées](05-idees.md) | tout ce qui peut nourrir le jeu, sans engagement |
| [06 Essais et équilibrage](06-essais.md) | non-régression, performance, parties humaines, mesures |

## D'où vient chaque point

- **Demandé** : le responsable l'a voulu. À faire. Le numéro C-D renvoie à la décision.
- **Manque** : un trou constaté dans le code ou reconnu par sa documentation.
- **Proposé** : une idée ou un détail de réalisation de Claude. À changer librement. **Tous les chiffres proposés sont des points de départ, jamais essayés.**

## Ordre des lots

| Lot | Contenu | Dépend de |
|---|---|---|
| **L1** | Obtenir les accords, fusionner les PR 33, 34, 36, garder l'ancien lancement | accords |
| **L2** | Un seul format de vaisseau en trois dimensions, conversion des 39 modèles, PR 35 | L1 |
| **L3** | Carrière et monde branchés sur le moteur 3D, un premier voyage complet | L2 |
| **L4** | Temps accéléré : un voyage de plusieurs mois en quelques minutes | L3 |
| **L5** | Tuyères, rétrofusées, plusieurs tambours, anneaux, bottes et sols magnétisés | L2 |
| **L6** | Politiques reliées à la recherche, recherche par domaine, Terre en pays | L1 |
| **L7** | Ressources vitales, flottes, migrations, colonies, conflits | L6 |
| **L8** | Communications, commandement, combat, abordage et caméras dans la vue 3D | L3 |
| **L9** | Séances avec des humains, puis équilibrage | dès L3, puis après chaque lot |

L5 et L6 peuvent avancer en même temps que L3. Une petite partie jouable du départ à l'arrivée vaut mieux que dix systèmes non reliés.

## Ce qu'il faut préserver

- **Le joueur choisit.** Une proposition de l'IA ou d'un officier cède toujours à sa décision.
- **On ne sait que ce que l'on a appris.** L'écran montre une croyance, avec sa source et sa date. Une personne se lit par `c.dossier(nom)`, les habitats par `habitats.escales(s)` : les listes brutes révèlent des secrets.
- **L'humain à bord a une raison d'être** : il porte une autorité et ne se pirate pas entièrement. La plupart des autres vaisseaux sont des drones.
- **Rien ne dépasse la lumière**, ni un vaisseau, ni une nouvelle.
- **Une mission de l'ONU est toujours faisable** avec le vaisseau du joueur.
- **Même graine, même partie.** Tout hasard part de la graine.
- **Une partie jouée minute par minute ou accélérée** donne les mêmes stocks et la même faim.
- **Un seul endroit par sujet** : objets et technologies dans les fichiers `donnees/`, positions dans `societe/orbites.py`, montages dans `objets/configurations.py`.
- **Les règles hors de l'affichage.** Une règle va dans `chantier/`, `societe/` ou le moteur, jamais seulement dans Qt ou dans la page.
- **Bibliothèque standard seule** pour le jeu. Qt (`requirements-desktop.txt`) sert au client 3D.
- **La santé (X-T7, `thomas-kimi-santé`) reste de côté** jusqu'à nouvel ordre. N'écrivez pas un second système de blessures.
- Les anciennes sauvegardes peuvent cesser de marcher (C-D42) ; dites-le clairement à l'ouverture plutôt que d'échouer.
