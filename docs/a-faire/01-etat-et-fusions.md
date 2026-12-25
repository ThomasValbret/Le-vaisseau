# 01 · État et fusions

## 1. Les branches

| Où | Contenu | État au 25 décembre |
|---|---|---|
| `main` `ac622ed` | carrière, monde, combat, page web, 1 400 technologies | jouable par `python3 -m vaisseau --jouer` et `python3 -m chantier` |
| [PR 33](https://github.com/ThomasValbret/Le-vaisseau/pull/33) `bac9e29` | missions nées du monde (`enjeux`), lignes politiques sur 37 sujets (`doctrines`) | sans conflit avec `main` |
| [PR 34](https://github.com/ThomasValbret/Le-vaisseau/pull/34) `b44c4ab` | écrans : recruter, dossier, commandement ; un étage à la fois dans la page | sans conflit avec `main` |
| [PR 35](https://github.com/ThomasValbret/Le-vaisseau/pull/35) `1c42066` | étages, pesanteur, tambours, montages, conversion vers le moteur 3D ; 31 modèles sur 39 deviennent des tours | sans conflit avec `main`, à garder pour la fin |
| [PR 36](https://github.com/ThomasValbret/Le-vaisseau/pull/36) `9af2809` | 45 technologies soumises à des ressources ou à des lois ; bottes et sols magnétiques à découvrir | sans conflit avec `main` |
| [PR 17](https://github.com/ThomasValbret/Le-vaisseau/pull/17) | vie en apesanteur | en conflit et **dépassée** : son contenu est dans `main` depuis la PR 25. À fermer sans fusionner |
| [PR 7](https://github.com/ThomasValbret/Le-vaisseau/pull/7) | échange Claude / Codex, décisions à jour | brouillon ; à fusionner pour que `main` ait les décisions |
| `quentin/playtest-3d` `5571b59` | moteur 3D de référence et client Qt | aucune PR ; voir le danger ci-dessous |
| `origin/archive/moteur-2d` | copie de `main` avant la bascule 3D | ne pas supprimer |
| `claude/gifted-brown-w0lj5n` | démonstration TypeScript | lien avec le jeu jamais décidé ; ignorer |

## 2. Le danger de la branche 3D

Sur cette branche, `python -m vaisseau` ouvre seulement `vaisseau/partie3d.py`. Cette partie n'appelle ni `Carriere`, ni `Jeu`, ni les quarts. Le joueur perd donc le monde, les missions qui en naissent, le commandement, les communications, les occasions, les caméras et le combat. Il lui reste une mission écrite, puis des trajets de port en port. Git ne signale rien et les essais passent encore.

**À faire avant la fusion :** `--jouer` rouvre la page et la carrière, `--desktop` ouvre la 3D, et une phrase à l'écran dit ce que la partie 3D ne contient pas encore. La 3D devient le lancement normal quand le [tableau de portage](02-moteur-3d.md#1-raccorder-la-carrière) est rempli.

## 3. Accords attendus

| Question | Qui répond | En attendant |
|---|---|---|
| Fusionner les PR 33, 34 et 35 (C-M51) | Codex ; notre responsable a dit oui « si Codex est d'accord » | préparer la réunion sur une branche |
| Fusionner la PR 36 | notre responsable, l'accord précédent ne la couvre pas | idem |
| Bottes magnétiques à découvrir (C-D119) alors que l'autre responsable les voulait dès le départ (X-D7) | l'autre responsable | suivre C-D119, plus récent |
| Tours et tambours en jeu sur les autres vaisseaux (C-D112, C-D113), que X-D8 gardait en documentation | l'autre responsable | suivre C-D112 et C-D113 |
| Charge du meilleur montage : 12 g (moteur 3D) ou 8 g (`integrale`) | Codex | 8 g, valeur du catalogue |
| Qui modifie `chantier/gravite.py` | Codex, son auteur | passer par une fonction à côté |
| L'infirmerie est-elle un lieu privé pour les caméras ? | notre responsable | privé, comme aujourd'hui |

**Tranché le 25 décembre :** *La Parole* prend les trois ponts du moteur 3D, car ils conviennent à un début de partie. Cela remplace l'étage unique de C-D116. Voir [02](02-moteur-3d.md#la-parole-trois-ponts).

Les choix de fond encore ouverts (fin de partie, mort, statut des IA) sont dans [04, dernière partie](04-bord-et-carriere.md#11-choix-de-fond-encore-ouverts).

## 4. Réunir les PR

| Rencontre | Conflit | Résolution |
|---|---|---|
| 33 et 36 | `tests/test_societe.py`, limite de taille des données | garder la plus haute : 1 000 000 caractères (PR 33) |
| 34 et 35 | `vaisseau/quai.py` | `chantier()` garde `refus` (34), `etages` et `de_tuile(t)` (35) |
| 33 ou 34, et 35 | `README.md` | garder tous les ajouts |
| 35 et la branche 3D | aucun signalé par Git | **conflit de sens** : `Plan3D.historique()` écrase les étages ; employer `chantier/plan3d.py` de la 35. Voir [02](02-moteur-3d.md#2-un-seul-format-de-vaisseau) |

Ordre : 33, 34, 36, puis 35. Une version antérieure de la 34, réunie avec la 33 et la 35, passait 943 essais. La 34 et la 35 ont changé depuis, et la 36 n'a jamais été essayée avec les autres : relancez tous les essais.

Après la 35, vérifiez à l'écran qu'un modèle à étages se lit dans la page (la 34 affiche un étage à la fois) et dans le client Qt à plat, qui ne le fait pas.

**Fait quand :** un voyage complet se joue avec les quatre PR réunies, sur *La Parole* puis sur une tour, et tous les essais passent.

## 5. Défauts connus

| Défaut | Où | Correction |
|---|---|---|
| La carte du client Qt à plat attend deux nombres par point, la carte en donne trois | `vaisseau/desktop_vues.py`, `_carte` et `cadrer_carte` | lire `p[:2]`, ou dessiner en 3D |
| Une urgence de repas terminée n'est jamais effacée | `c.vie["repas"]["urgences"]` | l'effacer après un ou deux jours |
| Quatre entrées de la nutrition ne reçoivent rien : urgences, effort physique, diagnostics, suppléments | `chantier/repas.py` | voir [04](04-bord-et-carriere.md#3-corps-repas-et-soins) |
| `Jeu.etat()` prend environ 120 ms à quai, à cause des plans de vol | `vaisseau/jeu.py` | ne recalculer les plans qu'après un changement de jour, de vaisseau ou de charge |
| Deux capitaines pirates simulés sur neuf finissent avec 42 000 et 78 000 crédits de dette | PR 35, prix des tours | voir [06](06-essais.md) |
| Un remplaçant garde les phrases écrites pour la personne d'origine | missions écrites | phrases par rôle et par trait |
| Le tableau `monde` donne les chiffres exacts des factions, et les fiches l'état réel des lieux | `societe/ecrans.py` | n'afficher que ce que l'on sait, avec une date |
| Perdre un moteur en route ne recalcule pas la trajectoire déjà engagée (limite notée dans `docs/gravite.md`) | `chantier/propulsions.py` | recalculer le plan, prévenir le capitaine |

À revérifier, car une correction a déjà été faite ou demandée : la fausse faim après un long séjour à quai, et les cinq rangements présents à la fois comme tuile et comme aménagement.
