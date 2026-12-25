# Reprise

## État à récupérer

Branche `cursor/playtest-integre-9758`. Ne pas partir de `main` seul : les fusions de playtest n'y sont pas.

## Commandes

```sh
python3 -m unittest
python3 -m vaisseau --jouer --port 8770 --sans-navigateur
```

## Fait

Socle fusionné. Repas et froid raccordés. Accueil, scénarios, sauvegarde. Voyage Terre–Lune joué dans le navigateur. Bilan, grade de carrière, recommandation de navigation. Scénarios médical et combat ouverts dans le navigateur.

## Arbitrages

Voir `docs/playtest/arbitrages.md`. Aucun n'est une décision canonique des deux responsables.

## Manque

Panneaux dédiés pour une partie des commandes. Chantier graphique complet. Catalogues dont toutes les familles ne sont pas encore suivies dans le voyage. Début de carrière C-D87. Nutriments X-D21. Abordage, sauvetage et assaut sans parcours navigateur complet dans cette livraison. Combat du scénario ouvert, non mené jusqu'à la fin.

## Suite utile

1. Relire les écrans `monde` et `depeches` avant d'en faire des fiches cliquables.
2. Décider le plan de départ et le grade initial.
3. Raccorder X-D21 quand le code existe.
4. Faire jouer le protocole humain.
5. Ne fusionner dans `main` qu'après revue.
6. Relire `origin/thomas-codex` et `origin/claude/project-thread-ye4bgx` avant toute suite : l'échange a bougé pendant cette mission.
