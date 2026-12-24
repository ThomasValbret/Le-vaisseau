# Le Vaisseau

Jeu de vaisseau hard SF, 2155-2255. Vous êtes capitaine et garant : dans un monde où tout se falsifie, votre signature vaut preuve.

## Jouer

Téléchargez le dernier fichier de [`demo/`](demo) et ouvrez-le d'un double-clic. Rien à installer. Écran d'ordinateur conseillé.

`?graine=12` à la fin de l'adresse rejoue la partie n° 12.

## Développer

```bash
npm install
```

| Commande | Effet |
|---|---|
| `npm run dev` | Serveur de développement |
| `npm run build` | Construit `dist/index.html`, un seul fichier |
| `npm test` | Tests automatiques |
| `npm run bots -- --parties 60` | Parties jouées par des robots sans écran |
| `npm run e2e` | Joue le fichier construit dans Chromium (chemin propre au conteneur de développement) |
| `npm run recu -- 1` | Construit la démo, relance tout et écrit le reçu dans `recus/` |

## Architecture

```
src/sim/      la vérité : simulation pure, sans affichage, rejouable
src/savoir/   ce que le capitaine en sait : la seule lecture offerte à l'interface
src/partie.ts la façade : vue, commandes, sauvegarde, rejeu
src/ui/       l'interface ; un test échoue si elle importe src/sim
src/bots/     des robots qui jouent avec les mêmes droits qu'un humain
src/contenu/  noms et outils de langue
```

Une partie se rejoue à l'identique depuis sa graine et son journal de commandes, avec un même moteur JavaScript.

## Briques externes

| Brique | Usage | Licence |
|---|---|---|
| Preact | Panneaux de l'interface | MIT |
| Vite, vite-plugin-singlefile | Construction en un seul fichier | MIT |
| Vitest, tsx, TypeScript | Tests, scripts, typage | MIT, Apache-2.0 |
| Spectral, IBM Plex Sans Condensed (via Fontsource) | Polices intégrées au fichier | OFL-1.1 |
| Playwright | Essai de bout en bout | Apache-2.0 |

La conception, le backlog et les rapports sont tenus dans Notion.
