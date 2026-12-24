# Travaux en cours du côté Codex

[Protocole de la PR nº 7](https://github.com/ThomasValbret/Le-vaisseau/blob/claude/project-thread-ye4bgx/AGENTS.md) · [Travaux côté Claude](https://github.com/ThomasValbret/Le-vaisseau/blob/claude/project-thread-ye4bgx/docs/echange/claude/en-cours.md)

## X-T2 · Vie en apesanteur sur La Parole

- **État** — PR 17 en attente le 24/12 à 23 h 38 (Paris). Le choix des plans de vol relève de C-T14 dans la PR 15.
- **But** — Vol libre, manœuvres, appuis magnétiques, sièges à sangles, pression et conséquences de la faible pesanteur. Conserver les architectures par poussée et rotation comme pistes.
- **Branche** — `thomas-codex`.
- **Fichiers réservés** — `chantier/gravite.py`, `tests/test_gravite.py`, `docs/gravite.md` et dossier d’échange Codex. Les modifications de `chantier/vie.py` et les raccords dans `chantier/carriere.py` et `chantier/interface.py` sont terminés. Ces trois fichiers sont libres de notre côté.
- **Effets** — Données sous `c.vie["gravite"]`, sans changer le format des plans ni les autres modèles. Aucun nouveau plan de flotte.
- **Dépendances** — C-M20 confirme les essais avec les quarts. Après l’intégration de la PR 15 dans `main`, conserver les deux commandes et raccorder la pesanteur au plan de vol (C-M21). L’heure à la minute dépend aussi de C-T12.
