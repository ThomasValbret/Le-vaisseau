import { execFile } from 'node:child_process';
import { cpus } from 'node:os';
import { Partie } from '../partie';
import { ROBOTS, type Bilan } from './robots';

/** Limite de sécurité : une partie qui la dépasse est déclarée bloquée. */
const PAS_MAX = 40_000;

export function lancer(robot: string, graine: number): Bilan {
  const p = Partie.nouvelle(graine);
  const depart = p.vue().personnes.length, t0 = p.vue().t;
  ROBOTS[robot](graine)(p);
  while (!p.vue().bilan && p.pas < PAS_MAX) p.avancer(200);
  const v = p.vue();
  return { robot, graine, fin: v.bilan?.titre ?? null, heures: (v.t - t0) / 3600, morts: depart - v.personnes.length, pas: p.pas };
}

export function synthese(bilans: Bilan[]) {
  const r: Record<string, { parties: number; bloquees: number; fins: Record<string, number>; heuresMoyennes: number; mortsMoyens: number }> = {};
  for (const b of bilans) {
    const s = (r[b.robot] ??= { parties: 0, bloquees: 0, fins: {}, heuresMoyennes: 0, mortsMoyens: 0 });
    s.parties++; if (b.fin === null) s.bloquees++;
    const f = b.fin ?? 'BLOQUÉE';
    s.fins[f] = (s.fins[f] ?? 0) + 1;
    s.heuresMoyennes += b.heures; s.mortsMoyens += b.morts;
  }
  for (const s of Object.values(r)) {
    s.heuresMoyennes = Math.round((s.heuresMoyennes / s.parties) * 10) / 10;
    s.mortsMoyens = Math.round((s.mortsMoyens / s.parties) * 100) / 100;
  }
  return r;
}

/** Une campagne se partage entre plusieurs processus : chacun joue les graines de son rang. */
export async function campagne(n: number, processus = Math.max(1, cpus().length)) {
  const lots = await Promise.all(Array.from({ length: processus }, (_, k) => new Promise<Bilan[]>((ok, non) => {
    execFile('npx', ['tsx', 'src/bots/lancer.ts', '--lot', String(k), String(processus), String(n)], { maxBuffer: 1 << 26 }, (err, out) => {
      if (err) return non(err);
      try { ok(JSON.parse(out) as Bilan[]); } catch (e) { non(e as Error); }
    });
  })));
  const bilans = lots.flat(), attendu = n * Object.keys(ROBOTS).length;
  if (bilans.length !== attendu) throw new Error(`Campagne incomplète : ${bilans.length} parties sur ${attendu}`);
  return synthese(bilans.sort((a, b) => a.graine - b.graine));
}

if (process.argv[1]?.endsWith('lancer.ts')) {
  const l = process.argv.indexOf('--lot');
  if (l > 0) {
    const [k, sur, n] = process.argv.slice(l + 1).map(Number), bilans: Bilan[] = [];
    let i = 0;
    for (const robot of Object.keys(ROBOTS)) for (let g = 1; g <= n; g++) if (i++ % sur === k) bilans.push(lancer(robot, g));
    process.stdout.write(JSON.stringify(bilans));
  } else {
    const i = process.argv.indexOf('--parties'), n = i > 0 ? Number(process.argv[i + 1]) : 40, t = Date.now();
    console.log(JSON.stringify(await campagne(n), null, 1));
    console.log(`${n} parties par robot en ${((Date.now() - t) / 1000).toFixed(1)} s`);
  }
}
