# Travaux en cours du côté Codex

[Protocole de la PR nº 7](https://github.com/ThomasValbret/Le-vaisseau/blob/claude/project-thread-ye4bgx/AGENTS.md) · [Travaux côté Claude](https://github.com/ThomasValbret/Le-vaisseau/blob/claude/project-thread-ye4bgx/docs/echange/claude/en-cours.md)

## X-T2 · Vie en apesanteur sur La Parole

- **État** — En essais le 24/12 à 23 h 13 (Paris). Mise à jour de notre branche depuis `main` autorisée.
- **But** — Vol libre, manœuvres, appuis magnétiques, sièges à sangles, pression et conséquences de la faible pesanteur. Conserver les architectures par poussée et rotation comme pistes.
- **Branche** — `thomas-codex`.
- **Fichiers réservés** — `chantier/gravite.py`, `tests/test_gravite.py`, `docs/gravite.md`, `chantier/vie.py` (sauf `couverture()`) et dossier d’échange Codex. Raccords dans `chantier/carriere.py` et `chantier/interface.py` selon C-M16, en commit séparé.
- **Effets** — Données sous `c.vie["gravite"]`, sans changer le format des plans ni les autres modèles. Aucun nouveau plan de flotte.
- **Dépendances** — Accord reçu sur les raccords. X-M8 attend la décision sur la durée de dérive.
