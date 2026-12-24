/**
 * Produit le reçu d'un incrément depuis une exécution réelle.
 * Usage : npm run recu -- <numéro> [parties par robot]
 * Aucun chiffre n'est saisi à la main. Un échec est inscrit comme tel.
 */
import { execFile, execFileSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { copyFileSync, existsSync, mkdirSync, rmSync, readFileSync, statSync, writeFileSync } from 'node:fs';
import { promisify } from 'node:util';

const n = process.argv[2];
if (!/^\d+$/.test(n ?? '')) throw new Error("Indiquez le numéro d'incrément : npm run recu -- 1");
const parties = Number(process.argv[3] ?? 60);
const lancer = promisify(execFile);
const git = (...a: string[]) => execFileSync('git', a, { encoding: 'utf8' }).trim();

async function essai(cmd: string, args: string[]) {
  const t = Date.now();
  try {
    const { stdout } = await lancer(cmd, args, { maxBuffer: 1 << 26 });
    return { ok: true, sortie: stdout, secondes: (Date.now() - t) / 1000 };
  } catch (e) {
    const x = e as { stdout?: string; message: string };
    return { ok: false, sortie: x.stdout || x.message, secondes: (Date.now() - t) / 1000 };
  }
}
const extraire = (s: string) => { const i = s.indexOf('{'); return i < 0 ? null : JSON.parse(s.slice(i, s.lastIndexOf('}') + 1)); };

const modifs = git('status', '--porcelain', '--', 'src', 'tests', 'scripts', 'package.json', 'index.html', 'vite.config.ts');
// Un ancien résultat ne doit jamais passer pour celui d'aujourd'hui.
rmSync('.captures/tests.json', { force: true });
const build = await essai('npm', ['run', '-s', 'build']);
const demo = `demo/le-vaisseau-i${n}.html`;
mkdirSync('demo', { recursive: true });
if (!build.ok) { console.error(`Construction impossible, aucun reçu écrit :\n${build.sortie}`); process.exit(1); }
copyFileSync('dist/index.html', demo);

const [tests, robots, e2e] = await Promise.all([
  essai('npx', ['vitest', 'run', '--reporter=json', '--outputFile=.captures/tests.json']),
  essai('npx', ['tsx', 'src/bots/lancer.ts', '--parties', String(parties)]),
  essai('node', ['scripts/e2e.mjs', demo]),
]);
const t = existsSync('.captures/tests.json') ? JSON.parse(readFileSync('.captures/tests.json', 'utf8')) : null;
const r = robots.ok ? extraire(robots.sortie) : null, b = extraire(e2e.sortie);
const recu = {
  increment: Number(n), date: new Date().toISOString(),
  commit: git('rev-parse', 'HEAD'), sourcesModifieesDepuisCeCommit: modifs !== '',
  node: process.version,
  demo: { fichier: demo, octets: statSync(demo).size, sha256: createHash('sha256').update(readFileSync(demo)).digest('hex') },
  construction: { reussie: build.ok, detail: build.ok ? undefined : build.sortie.slice(-2000) },
  tests: { reussis: t?.numPassedTests ?? null, echoues: t?.numFailedTests ?? null, total: t?.numTotalTests ?? null, secondes: tests.secondes },
  robots: { reussi: robots.ok, partiesParRobot: parties, resultats: r, secondes: robots.secondes },
  boutEnBout: { reussi: e2e.ok, etapes: b?.etapes ?? [], erreurs: b?.erreurs ?? [e2e.sortie.slice(0, 500)], secondes: e2e.secondes },
};
mkdirSync('recus', { recursive: true });
writeFileSync(`recus/i${n}.json`, JSON.stringify(recu, null, 2) + '\n');
const ouiNon = (x: boolean) => (x ? 'réussi' : 'ÉCHEC');
writeFileSync(`recus/i${n}.md`, `# Reçu, incrément ${n}

Écrit par \`npm run recu\`, sans saisie manuelle. Ces mesures disent que le jeu fonctionne, pas qu'il est amusant.

- Date : ${recu.date}
- Commit des sources : \`${recu.commit}\`${recu.sourcesModifieesDepuisCeCommit ? ' (ATTENTION : sources modifiées depuis)' : ''}
- Démo : \`${demo}\`, ${recu.demo.octets} octets, sha256 \`${recu.demo.sha256}\`
- Node : ${recu.node}
- Construction : ${ouiNon(build.ok)}
- Tests : ${t ? `${recu.tests.reussis} réussis, ${recu.tests.echoues} échoués, sur ${recu.tests.total}` : 'ÉCHEC, résultat illisible'}
- Bout en bout dans Chromium : ${ouiNon(e2e.ok)} (${recu.boutEnBout.etapes.length} étapes)
${recu.boutEnBout.etapes.map((x: string) => `  - ${x}`).join('\n')}
${recu.boutEnBout.erreurs.map((x: string) => `  - ERREUR : ${x}`).join('\n')}

## Joueurs robots

${r ? `| Robot | Parties | Bloquées | Fins | Heures de bord (moyenne) | Morts (moyenne) |
|---|---|---|---|---|---|
${Object.entries(r as Record<string, { parties: number; bloquees: number; fins: Record<string, number>; heuresMoyennes: number; mortsMoyens: number }>).map(([k, v]) => `| ${k} | ${v.parties} | ${v.bloquees} | ${Object.entries(v.fins).map(([f, c]) => `${f} : ${c}`).join(', ')} | ${v.heuresMoyennes} | ${v.mortsMoyens} |`).join('\n')}` : `ÉCHEC\n\n${robots.sortie.slice(-1500)}`}
`);
// Un résultat illisible compte comme un échec.
const ok = build.ok && tests.ok && t?.numPassedTests > 0 && t.numFailedTests === 0 && robots.ok && r !== null && e2e.ok && b !== null;
console.log(readFileSync(`recus/i${n}.md`, 'utf8'));
process.exit(ok ? 0 : 1);
