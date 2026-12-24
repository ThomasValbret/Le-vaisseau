import { NOMS, NOMS_VAISSEAU, PRENOMS_F, PRENOMS_M } from '../contenu/noms';
import { borner, chance, choisir, entier, entre, melanger } from './alea';
import { creerAffaireEau } from './affaires';
import { semerDesseins } from './desseins';
import { H, noter } from './outils';
import { creerMachines, creerReseau } from './machines';
import { creerMilieux, observerLieux } from './milieu';
import { observerMachines } from './incidents';
import { lieu } from './plan';
import { STOCKS } from './sujets';
import { rapportDeService } from './rapports';
import { choisirDestination } from './vie';
import { DEPTS, type Dept, type Etat, type Personne, type Trait } from './types';

export const VERSION = 3;
/** Le jeu commence au matin du deuxième jour de bord. */
export const T0 = 86400 + 5 * H + 40 * 60;

const TRAITS: Trait[] = ['scrupuleux', 'orgueilleux', 'anxieux', 'loyal', 'ambitieux', 'sec', 'chaleureux', 'cynique', 'pieux', 'joueur'];
const EFFECTIF: Record<Dept, number> = { nav: 3, ing: 7, arm: 4, ren: 2, med: 4, sec: 4 };
const QUART_OFFICIER: Record<Dept, 0 | 1 | 2> = { nav: 0, ing: 2, arm: 0, ren: 1, med: 1, sec: 2 };

export function creerEtat(graine: number): Etat {
  const e: Etat = {
    version: VERSION, graine, alea: graine | 0, t: T0, pas: 0, mode: 'journee',
    vaisseau: {
      nom: '', jaugeEau: { type: 'juste' }, rationnement: false,
      stocks: { eau: 82, propergol: 74, nourriture: 46, medicaments: 40, pieces: 38, metal: 60, missiles: 24, leurres: 10, oxygene: 91 },
      machines: creerMachines(), milieux: creerMilieux(), scelles: [], delestage: [], airVicie: 0.05, missilesDouteux: 0, ecartMedicaments: 0,
      reseaux: { energie: creerReseau(), air: creerReseau(), eau: creerReseau(), donnees: creerReseau() },
    },
    personnes: [], capitaine: {}, chronique: [], rapports: [], affaires: [], ordres: [], travaux: [], demandes: [], connus: {}, machinesConnues: {}, prochainIncident: T0 + 2 * H, incidents: 0,
    desseins: [], promesses: [], mutinerie: { etape: 0, t: 0 }, secretsConnus: {}, routeConnue: false, prochaineFaveur: 0,
    prochainsRapports: { nav: 0, ing: 0, arm: 0, ren: 0, med: 0, sec: 0 },
    fluxEau: { taux: 0, cause: null }, malades: { nombre: 0, taux: 0, cause: null },
  };
  e.vaisseau.nom = choisir(e, NOMS_VAISSEAU);
  peupler(e);
  noter(e, `Le vaisseau « ${e.vaisseau.nom} » fait route, ${e.personnes.length} personnes à bord.`, { t: T0 - 20 * H });
  for (const d of DEPTS) {
    // Rapports de la veille au soir : déjà un peu vieux quand le jeu commence.
    rapportDeService(e, d, T0 - 7.7 * H + entre(e, -900, 900));
    e.prochainsRapports[d] = T0 + entre(e, 1.2, 5) * H;
  }
  creerAffaireEau(e);
  semerDesseins(e);
  e.prochaineFaveur = T0 + entre(e, 3.5, 5) * H;
  for (const k of e.vaisseau.machines) k.etat = entre(e, 0.72, 0.98);
  e.prochainIncident = T0 + entre(e, 1.5, 2.8) * H;
  observerLieux(e); observerMachines(e, () => true);
  e.rapports.sort((a, b) => a.t - b.t).forEach((r, i) => { r.id = i; });
  for (const s of STOCKS) e.vaisseau.stocks[s] = Math.max(0, e.vaisseau.stocks[s]);
  return e;
}

function peupler(e: Etat) {
  const noms = melanger(e, NOMS);
  const f = melanger(e, PRENOMS_F), m = melanger(e, PRENOMS_M);
  const creer = (dept: Dept | null, officier: boolean, quart: 0 | 1 | 2): Personne => {
    const id = e.personnes.length;
    const g = chance(e, 0.5) ? 'f' : 'm';
    const p: Personne = {
      id, g, nom: noms[id], prenom: g === 'f' ? f.pop()! : m.pop()!, dept, officier, quart,
      traits: melanger(e, TRAITS).slice(0, 2), competence: entre(e, officier ? 0.5 : 0.3, 0.95),
      lieu: 'mess', x: 0, chemin: [], cibleX: 0, montee: 0, activite: 'flâne', prochainChoix: 0,
      fatigue: entre(e, 0.1, 0.45), sante: 1, moral: entre(e, 0.5, 0.8),
      confiance: entre(e, -0.25, 0.45), relations: {}, vivant: true, releve: false,
    };
    if (p.traits.includes('loyal')) p.confiance = borner(p.confiance + 0.25, -1, 1);
    if (p.traits.includes('cynique')) p.confiance -= 0.12;
    e.personnes.push(p);
    return p;
  };

  const cap = creer(null, false, 0);
  cap.lieu = 'cabine'; cap.x = cap.cibleX = 19; cap.confiance = 1; cap.fatigue = 0.1;
  for (const d of DEPTS) creer(d, true, QUART_OFFICIER[d]);
  for (const d of DEPTS) for (let i = 0; i < EFFECTIF[d]; i++) creer(d, false, (i % 3) as 0 | 1 | 2);

  const equipe = e.personnes.slice(1);
  for (const p of equipe) {
    for (let k = 0; k < 4; k++) {
      const autre = choisir(e, equipe);
      if (autre === p) continue;
      const v = entre(e, -0.8, 0.95);
      p.relations[autre.id] = v;
      autre.relations[p.id] ??= borner(v + entre(e, -0.3, 0.3), -1, 1);
    }
    choisirDestination(e, p);
    p.lieu = p.chemin.at(-1) ?? p.lieu;
    p.chemin = [];
    const l = lieu(p.lieu);
    p.x = p.cibleX = entre(e, l.x0 + 1, l.x1 - 1);
    p.prochainChoix = e.t + entier(e, 5, 50) * 60;
  }
}
