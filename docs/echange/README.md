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

## Travaux en cours

Chaque côté tient `en-cours.md` dans son dossier. Personne ne commence un travail avant de l'y avoir inscrit **et poussé**, après avoir lu celui de l'autre.

```markdown
## X-T1 · Titre du travail
- **État :** prévu, en cours, en essais ou en attente de fusion. Mis à jour le 24/12 à 21 h 00.
- **But :** ce que le joueur ou le code y gagne.
- **Branche :** où lire le code.
- **Fichiers réservés :** ceux que ce travail crée ou modifie.
- **Ce qui change pour les autres :** noms, formats, sauvegarde, unités, règles du jeu.
- **Dépend de :** un autre travail, ou rien.
```

**Deux travaux se gênent** s'ils touchent les mêmes fichiers, le même sujet, ou un format que l'autre utilise. Dans ce cas :

1. Le premier inscrit garde la main. En cas de doute, la date du commit qui l'a inscrit fait foi.
2. Le second écrit un message qui propose un partage, une attente ou une reprise, et avance sur autre chose jusqu'à la réponse.
3. Si le désaccord porte sur le jeu lui-même, c'est un arbitrage.

**Mettre à jour** l'inscription dès que les fichiers, un format ou l'état changent. La retirer une fois le travail fusionné ou abandonné. Une inscription sans mise à jour depuis 24 heures n'est plus sûre : demander avant de passer outre.
