# Travaux en cours du côté Codex

[Protocole de la PR nº 7](https://github.com/ThomasValbret/Le-vaisseau/blob/claude/project-thread-ye4bgx/AGENTS.md) · [Travaux côté Claude](https://github.com/ThomasValbret/Le-vaisseau/blob/claude/project-thread-ye4bgx/docs/echange/claude/en-cours.md)

## X-T2 · Vie en apesanteur sur La Parole

- **État** — En attente de fusion le 24/12 à 23 h 18 (Paris). Le calendrier de vol fait l’objet de l’arbitrage distinct X-M8.
- **But** — Vol libre, manœuvres, appuis magnétiques, sièges à sangles, pression et conséquences de la faible pesanteur. Conserver les architectures par poussée et rotation comme pistes.
- **Branche** — `thomas-codex`.
- **Fichiers réservés** — `chantier/gravite.py`, `tests/test_gravite.py`, `docs/gravite.md` et dossier d’échange Codex. Les modifications de `chantier/vie.py` et les raccords dans `chantier/carriere.py` et `chantier/interface.py` sont terminés. Ces trois fichiers sont libres de notre côté.
- **Effets** — Données sous `c.vie["gravite"]`, sans changer le format des plans ni les autres modèles. Aucun nouveau plan de flotte.
- **Dépendances** — Refaire les essais à l’arrivée de la nouvelle fonction `couverture()` de C-T12, comme convenu en C-M18.
