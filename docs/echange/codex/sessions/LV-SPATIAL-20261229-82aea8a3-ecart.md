# LV-SPATIAL-20261229-82aea8a3 — Poursuite au-delà de 30 000 km

Base observée après #134 : `main@943d225c299e2a8e49150c9d3b0f4ed7faa03749`, arbre `c58051b13a7dec5cffaa3f673171721a7c313525`. Branche `codex/s2-ecart-poursuite-82aea8a3`. [Coordination S0](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8270407783)

Le calcul du plus proche passage à élan constant donne l'écart prévu si les coques ne poussent plus. Dans le témoin, un navire ancré s'éloigne encore sur son élan en franchissant 30 000 km. Son ordre d'approche et sa propulsion restent disponibles. Sur `943d225c`, avec le nouveau témoin ajouté, le premier pas donne pourtant `croisement` et la demande de temps suivante restitue le calcul. Les deux assertions de continuité échouent sous CPython 3.12.14.

Pour un calcul ancré à des navires du monde, le franchissement de cette distance n'attribue plus d'issue. Les machines, les trajectoires, les armes et l'information des acteurs gardent leurs propres règles. Le témoin suit la même coque, la même salve et la même horloge pendant que la séparation commence à diminuer, au-delà de 30 000 km. Il ne faut ni recréer une rencontre ni consommer sa continuation pour obtenir ce rapprochement. Cela applique X-D26 et X-D33.

Le banc historique conserve un témoin qui se termine par un croisement. Cela remplace l'ancien test qui exigeait la même sortie sur une coque ancrée. Les rencontres sans ancrage et le comportement de la salve froide du banc restent à traiter séparément. `Combat3D` peut déjà ancrer une rencontre qui désigne une coque persistante, même quand l'appelant ne fournit pas de géométrie mondiale explicite. Le détachement du solveur détaillé au cours d'une poursuite reste un raccord distinct. Les pas de calcul du bord et de l'interface ne changent pas le pas mondial d'une seconde pour ce calcul actif.

## Recette

CPython 3.12.14, PySide6 6.12.1, Qt hors écran. Les vues intérieure et tactique avancent en continu ou avec sauvegarde et reprise après le franchissement. Le test compare des demandes à la seconde ou de 3 puis 9 secondes. Il vérifie aussi le pas numérique effectivement exécuté à bord, d'une seconde ou d'un quart de seconde selon le parcours. La granularité de calcul est réappliquée après reprise. La sauvegarde contient l'état physique, pas le réglage de la recette.

À pas égal, les observations comprennent les ergols du bord et doivent être identiques. Entre les deux pas numériques, la recette compare le rapprochement, les positions à 10 cm par composante, les vitesses à 2 cm/s par composante et la réserve de la salve à l'identique. Le rejeu moteur a mesuré un écart maximal de 0,089 m en position et de 0,0094 m/s en vitesse sur une composante du bord. Le passage au quart de seconde donne aussi 5,633 kg d'écart d'ergol liquide à +3 s et 3,306 kg à +12 s. Cet écart du pilotage à pas différent reste ouvert. [Signalement à S0](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8270516418)

```sh
QT_QPA_PLATFORM=offscreen PYTHONHASHSEED=42 python -m unittest -v \
  tests.test_continuations_spatiales tests.test_continuations_spatiales_qt \
  tests.test_espace tests.test_adversaires tests.test_jeu tests.test_campagne
```
