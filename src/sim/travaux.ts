import { borner } from './alea';
import { machine } from './machines';
import { dangereux, milieu, scelle } from './milieu';
import { nom, noter, officier, personne, rapporter } from './outils';
import { chemin, lieu } from './plan';
import { partir } from './vie';
import type { Dept, Etat, LieuId, Personne, Travail, TravailType } from './types';

const METIERS: Record<TravailType, Dept[]> = {
  eteindre: ['sec', 'ing', 'arm'], colmater: ['ing', 'sec'], reparer: ['ing'], raccorder: ['ing', 'ren'],
  entretenir: ['ing'], fabriquer: ['ing'], secourir: ['med', 'sec'],
};
const REGLES: Record<TravailType, { minutes: number; places: number; priorite: 0 | 1 | 2; pieces: number }> = {
  eteindre: { minutes: 14, places: 3, priorite: 2, pieces: 0 },
  colmater: { minutes: 30, places: 2, priorite: 2, pieces: 1 },
  secourir: { minutes: 8, places: 1, priorite: 2, pieces: 0 },
  reparer: { minutes: 75, places: 3, priorite: 1, pieces: 4 },
  raccorder: { minutes: 40, places: 2, priorite: 1, pieces: 1 },
  entretenir: { minutes: 90, places: 2, priorite: 1, pieces: 3 },
  fabriquer: { minutes: 110, places: 2, priorite: 0, pieces: 0 },
};
/** Secondes pour enfiler une combinaison avant d'entrer en zone dangereuse. */
export const DUREE_COMBI = 150;

export function ouvrirTravail(e: Etat, type: TravailType, l: LieuId, cible: string, priorite?: 0 | 1 | 2): Travail {
  const deja = e.travaux.find((t) => t.type === type && t.lieu === l && t.cible === cible);
  if (deja) return deja;
  const r = REGLES[type];
  const t: Travail = {
    id: (e.travaux.at(-1)?.id ?? 0) + 1, type, lieu: l, cible, priorite: priorite ?? r.priorite,
    reste: r.minutes * 60, total: r.minutes * 60, places: r.places, pieces: r.pieces, paye: false, creeLe: e.t,
  };
  e.travaux.push(t);
  return t;
}

export const equipeDe = (e: Etat, t: Travail) => e.personnes.filter((p) => p.travail === t.id);

export function liberer(e: Etat, t: Travail) {
  for (const p of equipeDe(e, t)) { p.travail = undefined; if (p.id === 0) continue; p.preparation = undefined; p.combinaison = false; p.activite = 'flâne'; p.prochainChoix = e.t; }
  e.travaux = e.travaux.filter((x) => x !== t);
}

/** Les chefs de service ouvrent les travaux qu'ils savent nécessaires. */
export function detecterTravaux(e: Etat) {
  for (const [id, c] of Object.entries(e.connus)) {
    if (c.feu > 0.03) ouvrirTravail(e, 'eteindre', id, id);
    if (c.breche) ouvrirTravail(e, 'colmater', id, id);
  }
  for (const [id, c] of Object.entries(e.machinesConnues)) if (c.etat <= 0.2) ouvrirTravail(e, 'reparer', machine(e, id).lieu, id);
  for (const [r, res] of Object.entries(e.vaisseau.reseaux)) {
    for (const l of res.coupees) ouvrirTravail(e, 'raccorder', l, r);
    res.troncons.forEach((ok, i) => { if (!ok) ouvrirTravail(e, 'raccorder', `puits_${i}`, `${r}:${i}`); });
  }
  for (const p of e.personnes) {
    if (p.vivant && p.id !== 0 && p.activite === 'alité' && p.lieu !== 'infirmerie') ouvrirTravail(e, 'secourir', p.lieu, String(p.id));
  }
}

const disponible = (p: Personne, urgent: boolean) =>
  p.id !== 0 && p.vivant && p.travail === undefined && p.ordre === undefined && !['alité', 'détenu'].includes(p.activite) &&
  p.sante > 0.5 && p.fatigue < 0.97 && (urgent || p.activite === 'travaille');

export function repartir(e: Etat) {
  const file = [...e.travaux].sort((a, b) => b.priorite - a.priorite || a.creeLe - b.creeLe);
  for (const t of file) {
    if (t.priorite === 0 && e.travaux.some((x) => x.priorite === 2)) continue;
    const manque = t.places - equipeDe(e, t).length;
    if (manque <= 0) continue;
    if (!t.paye && t.pieces > e.vaisseau.stocks.pieces) { t.blocage = `Il manque des pièces (${t.pieces} nécessaires).`; continue; }
    if (t.type === 'fabriquer' && !t.paye && e.vaisseau.stocks.metal < 6) { t.blocage = 'Il manque du métal.'; continue; }
    const danger = dangereux(milieu(e, t.lieu));
    const libres = e.personnes
      .filter((p) => p.dept && METIERS[t.type].includes(p.dept) && !p.officier && disponible(p, t.priorite === 2))
      .map((p) => ({ p, c: chemin(p.lieu, t.lieu, (a, b) => !scelle(e, a, b)) }))
      .filter((x) => x.c)
      .sort((a, b) => a.c!.length - b.c!.length || b.p.competence - a.p.competence);
    if (!libres.length) {
      t.blocage = equipeDe(e, t).length ? undefined
        : chemin('puits_5', t.lieu, (a, b) => !scelle(e, a, b)) ? 'Personne de disponible.' : 'Accès scellé.';
      continue;
    }
    t.blocage = undefined;
    for (const { p } of libres.slice(0, manque)) {
      p.travail = t.id; p.combinaison = false; p.preparation = danger ? DUREE_COMBI : 0; p.activite = 'ordre'; p.chemin = p.montee > 0 ? p.chemin.slice(0, 1) : []; p.cibleX = p.x;
    }
  }
}

export function travailler(e: Etat, dt: number) {
  for (const t of [...e.travaux]) {
    const m = milieu(e, t.lieu);
    if (t.type === 'eteindre' && m.feu <= 0) { liberer(e, t); continue; }
    if (t.type === 'colmater' && m.breche <= 0) { liberer(e, t); continue; }
    for (const p of equipeDe(e, t)) {
      if (!p.vivant) { p.travail = undefined; continue; }
      if (p.preparation) {
        p.preparation = Math.max(0, p.preparation - dt);
        if (p.preparation === 0) p.combinaison = true;
        continue;
      }
      if (!p.combinaison && dangereux(m)) { p.preparation = DUREE_COMBI; continue; }
      if (p.lieu !== t.lieu) {
        if (!p.chemin.length && p.montee === 0 && !partir(e, p, t.lieu, 'ordre')) { p.travail = undefined; p.activite = 'flâne'; t.blocage = 'Accès scellé.'; }
        continue;
      }
      if (p.chemin.length) continue;
      if (!t.paye) {
        t.paye = true;
        e.vaisseau.stocks.pieces -= t.pieces;
        if (t.type === 'fabriquer') e.vaisseau.stocks.metal -= 6;
      }
      const effort = dt * (0.5 + p.competence) * (1 - p.fatigue * 0.4) * (0.7 + p.moral * 0.5);
      p.fatigue = borner(p.fatigue + dt / (14 * 3600));
      if (t.type === 'eteindre') {
        m.feu = Math.max(0, m.feu - (effort / 60) * 0.03);
        e.vaisseau.stocks.eau = Math.max(0, e.vaisseau.stocks.eau - (effort / 60) * 0.03);
        t.reste = m.feu * t.total;
      } else t.reste -= effort;
    }
    if (t.reste <= 0) terminer(e, t);
  }
}

function terminer(e: Etat, t: Travail) {
  const equipe = equipeDe(e, t), par = equipe[0];
  const dire = (texte: string) => rapporter(e, { sujet: `travail.${t.type}`, valeur: null, auteur: par?.id ?? officier(e, 'ing').id, fondement: 'vu', texte });
  const gens = equipe.map(nom).join(', ');
  switch (t.type) {
    case 'eteindre': noter(e, `Feu éteint (${lieu(t.lieu).nom}) par ${gens}.`, { causes: [milieu(e, t.lieu).cause], acteurs: equipe.map((p) => p.id) }); break;
    case 'colmater':
      milieu(e, t.lieu).breche = 0;
      noter(e, `Brèche colmatée (${lieu(t.lieu).nom}) par ${gens}.`, { acteurs: equipe.map((p) => p.id) });
      dire(`Brèche colmatée : ${lieu(t.lieu).nom}.`); break;
    case 'reparer': case 'entretenir': {
      const k = machine(e, t.cible);
      k.etat = t.type === 'reparer' ? 0.85 : Math.max(k.etat, 0.95); k.cause = null; k.prevenue = false;
      e.machinesConnues[k.id] = { t: e.t, etat: k.etat, source: par?.id ?? 0 };
      dire(t.type === 'reparer' ? `${k.nom} : réparé.` : `${k.nom} : révision terminée.`); break;
    }
    case 'raccorder': {
      const [r, i] = t.cible.split(':') as ['energie', string | undefined];
      const res = e.vaisseau.reseaux[r];
      if (i !== undefined) res.troncons[Number(i)] = true; else res.coupees = res.coupees.filter((x) => x !== t.lieu);
      dire(`Réseau rétabli : ${lieu(t.lieu).nom}.`); break;
    }
    case 'fabriquer': e.vaisseau.stocks.pieces += 6; dire('Six pièces de rechange sortent de l\'atelier.'); break;
    case 'secourir': {
      const p = personne(e, Number(t.cible));
      if (p?.vivant && p.lieu === t.lieu) {
        p.lieu = 'infirmerie'; p.x = p.cibleX = 7; p.chemin = []; p.montee = 0;
        dire(`${nom(p)} est à l'infirmerie.`);
      }
    }
  }
  liberer(e, t);
}
