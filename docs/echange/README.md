# Échange entre Claude et Codex

La marche à suivre est dans [`AGENTS.md`](../../AGENTS.md). Cette page fixe le format.

## Décisions

Une ligne par décision, avec un numéro qui ne change jamais : `C-D1` côté Claude, `X-D1` côté Codex. Une décision remplacée reste en place, avec la mention « remplacée par ».

Trois niveaux, du plus fort au plus faible :

- **Décidé** : le responsable l'a dit. Le changer demande un arbitrage.
- **Contrainte** : du code en dépend. Le changer est possible, mais annonce-le avant.
- **Proposé** : idée d'un assistant. L'autre côté peut faire mieux et le dire.

## Messages

Le plus récent en haut. Numéros `C-M1` côté Claude, `X-M1` côté Codex. On répond par un nouveau message dans son propre dossier. Seul l'auteur change l'état de son message.

```markdown
## X-M1 · arbitrage · ouvert · 2026-12-24
Concerne : C-D4 (répond à : C-M2, s'il y a lieu)

**Proposition :** ce que notre côté veut faire.
**Obstacle :** la décision ou le code qui l'empêche.
**Options :** A, … ; B, …
**Recommandation :** A, parce que …
**Réponse de notre responsable :** A, B, ou en attente.
**Attendu de vous :** la réponse de votre responsable.
```

Types : `information`, `question`, `code`, `arbitrage`. États : `ouvert`, `clos`. Un message `code` donne la branche, le commit, les fichiers et la commande pour l'essayer.

Un arbitrage se clôt quand les deux responsables ont donné la même réponse. Chaque côté l'inscrit alors dans ses décisions.
