# Architecture du playtest

## Points d'entrée

- `python3 -m vaisseau --jouer` : accueil, puis carrière minute par minute dans la page.
- `python3 -m vaisseau --jouer FICHIER` : reprise directe.
- `python3 -m chantier` : chantier et commandes de carrière dans le terminal.
- Exercices séparés : `--combat`, `--abordage`, `--assaut`.
- Catalogues : `objets`, `technologies`, `societe`.

La page envoie des demandes à `/commande`. Le serveur écoute seulement `127.0.0.1`.

## État

Une partie est une `Carriere`. Le plan, l'équipage, les stocks, la mission, le monde et `c.vie` appartiennent à cet état. La sauvegarde est `Carriere.exporter()`.

Les quarts (`c.vie["quarts"]`) jouent les minutes. Les repas (`c.vie["repas"]`) avancent aux mêmes minutes. La nuit ne retire plus les rations si le service a déjà couvert le jour.

Le combat de carrière passe par `campagne.rencontrer` et le même bâtiment. La page montre alors le mode bataille. Ce n'est pas l'exercice `--combat`.

## Modules raccordés pour le playtest

- `chantier/intendance.py` branche `repas.py` sur `objets_bord.consommer` et le rangement des rations produites.
- `chantier/objets_bord.py` reconnaît les locaux froids et spécialisés.
- `vaisseau/scenarios.py` prépare des états du vrai moteur, y compris un patient placé par l'infirmerie et une rencontre après une minute.
- `vaisseau/jeu.py` expose l'accueil, le grade de carrière, le bilan, la recommandation de navigation, les repas et la phase de pesanteur.
- `coffre_blinde` porte le symbole `k`, pour ne plus partager `b` avec les condensateurs.

## Sources de données

Les tuiles sont dans `chantier/contenu.py`. Les objets viennent de `objets/`. Les repas et rangements suivent `docs/repas.md` et `docs/rangements.md`. Aucun second catalogue n'a été créé.

## Compromis

Les contributions non fusionnées de la PR 22, de la PR 24 et des branches Codex ont été intégrées seulement sur cette branche de playtest. La carrière jouable actuelle est conservée, même si C-D87 décrit un autre début. Les chiffres de pesanteur suivent le bilan actuel, carburant compris. La longue dérive reste le choix du pilote ; l'officier de navigation recommande sans imposer.

## Risques

Un local froid posé sans courant ne conserve plus. Une récolte qui ne tient pas dans le stock est perdue. La commande `monde` montre ce que le port sait, pas l'état caché. X-D21 n'est pas encore dans le moteur des repas.
