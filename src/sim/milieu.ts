import { borner, chance, choisir } from './alea';
import { capteursVivants, chargesActives, desservi, rendement } from './machines';
import { H, capitaine, confiance, equipage, lien, nom, noter, officier, rapporter } from './outils';
import { LIEUX, chemin, lieu, voisins } from './plan';
import { IA_AUTEUR, type Etat, type LieuId, type Milieu, type Personne } from './types';

export const cle = (a: LieuId, b: LieuId) => (a < b ? `${a}|${b}` : `${b}|${a}`);
export const scelle = (e: Etat, a: LieuId, b: LieuId) => e.vaisseau.scelles.includes(cle(a, b));
export const milieu = (e: Etat, id: LieuId) => e.vaisseau.milieux[id];
export const creerMilieux = () => Object.fromEntries(LIEUX.map((l) => [l.id, { pression: 1, fumee: 0, feu: 0, breche: 0, cause: null } satisfies Milieu]));

/** Un lieu dangereux pour qui n'a pas de combinaison. */
export const dangereux = (m: Milieu) => m.feu > 0.12 || m.pression < 0.55 || m.fumee > 0.45;

/** Passage permis : porte non scellée, et pas de brasier sans combinaison. */
export const franchissable = (e: Etat, combi: boolean) => (a: LieuId, b: LieuId) =>
  !scelle(e, a, b) && (combi || (!(milieu(e, b).feu > 0.3) && milieu(e, b).pression > 0.4));

export function allumer(e: Etat, id: LieuId, force: number, cause: number | null) {
  const m = milieu(e, id);
  if (m.pression < 0.3) return;
  if (m.feu === 0) m.cause = cause;
  m.feu = Math.max(m.feu, force);
}
export function percer(e: Etat, id: LieuId, taille: number, cause: number | null) {
  const m = milieu(e, id);
  m.breche = Math.max(m.breche, taille); m.cause = cause;
}

/** Rien ne brûle, ne fuit ni ne fume : inutile de calculer les échanges. */
export function calme(e: Etat): boolean {
  for (const l of LIEUX) { const m = e.vaisseau.milieux[l.id]; if (m.feu > 0 || m.breche > 0 || m.fumee > 0.004 || m.pression < 0.999) return false; }
  return true;
}

export function evoluerMilieux(e: Etat, dt: number) {
  const V = e.vaisseau, actives = chargesActives(e), min = dt / 60;
  const air = rendement(e, 'recycleur_air', actives);
  V.airVicie = borner(V.airVicie + (air > 0.3 ? -min / 90 * air : min / (9 * 60)));

  if (calme(e)) return;
  for (const l of LIEUX) {
    const m = V.milieux[l.id];
    if (m.breche > 0) m.pression = Math.max(0, m.pression - m.breche * m.pression * min * 0.9 - m.breche * min * 0.01);
    else if (m.pression < 1 && desservi(e, 'air', l.id) && V.stocks.oxygene > 0) {
      const d = Math.min(1 - m.pression, min / 25);
      m.pression += d; V.stocks.oxygene = Math.max(0, V.stocks.oxygene - d * 1.6);
    }
    if (m.feu > 0) {
      if (m.pression < 0.3) m.feu -= min * 0.5;
      else m.feu += m.feu * (1.05 - m.feu) * min * 0.24;
      m.fumee = borner(m.fumee + m.feu * min * 0.12);
      if (m.feu <= 0.01) m.feu = 0;
      m.feu = borner(m.feu);
      bruler(e, l.id, m, min);
    }
    if (m.fumee > 0) m.fumee = borner(m.fumee - min * (desservi(e, 'air', l.id) ? 0.02 * air + 0.003 : 0.002) - m.breche * min * 0.4);
  }
  // Échanges par les portes : une porte simple fuit, une porte scellée tient.
  for (const l of LIEUX) for (const v of voisins(l.id)) {
    if (v < l.id || scelle(e, l.id, v)) continue;
    const a = V.milieux[l.id], b = V.milieux[v];
    const dp = (a.pression - b.pression) * Math.min(0.4, min * 0.045);
    a.pression -= dp; b.pression += dp;
    const df = (a.fumee - b.fumee) * Math.min(0.4, min * 0.03);
    a.fumee -= df; b.fumee += df;
  }
}

function bruler(e: Etat, id: LieuId, m: Milieu, min: number) {
  for (const k of e.vaisseau.machines) if (k.lieu === id) {
    const avant = k.etat;
    k.etat = borner(k.etat - m.feu * min * 0.012);
    if (k.cause === null && avant >= 0.5 && k.etat < 0.5) k.cause = noter(e, `${k.nom} : abîmé par l'incendie.`, { causes: [m.cause] });
    if (avant > 0.15 && k.etat <= 0.15) k.cause = noter(e, `${k.nom} : hors service, brûlé par l'incendie.`, { causes: [m.cause], grave: true });
  }
  if (m.feu > 0.45 && chance(e, min * 0.012)) {
    const r = choisir(e, ['energie', 'donnees', 'air', 'eau'] as const);
    if (!e.vaisseau.reseaux[r].coupees.includes(id)) e.vaisseau.reseaux[r].coupees.push(id);
  }
  if (m.feu > 0.4 && chance(e, m.feu * min * 0.06)) {
    const v = choisir(e, voisins(id));
    if (!scelle(e, id, v) && milieu(e, v).feu === 0 && milieu(e, v).pression > 0.4 && (!lieu(v).puits || chance(e, 0.4))) {
      allumer(e, v, 0.12, noter(e, `Le feu passe de ${lieu(id).nom} à ${lieu(v).nom} : la porte n'était pas scellée.`, { causes: [m.cause], grave: true }));
    }
  }
}

/** Vide un compartiment dans l'espace. Éteint le feu, et tue qui s'y trouve sans combinaison. */
export function viderAir(e: Etat, id: LieuId): number {
  const m = milieu(e, id);
  const cause = noter(e, `Le capitaine vide l'air du compartiment ${lieu(id).nom}.`, { causes: [m.cause], grave: true });
  m.pression = 0; m.fumee = 0; m.cause = cause;
  return cause;
}

export function subir(e: Etat, dt: number) {
  const min = dt / 60, vicie = e.vaisseau.airVicie;
  for (const p of e.personnes) {
    if (!p.vivant) continue;
    const m = milieu(e, p.lieu);
    let perte = 0;
    if (m.feu > 0.05) perte += m.feu * 0.16 * (p.combinaison ? 0.08 : 1);
    if (!p.combinaison) {
      if (m.pression < 0.5) perte += (0.5 - m.pression) * 0.7;
      if (m.fumee > 0.35) perte += (m.fumee - 0.35) * 0.07;
      if (vicie > 0.55) perte += (vicie - 0.55) * 0.012;
    }
    if (perte > 0) {
      p.sante -= perte * min;
      if (p.sante <= 0) mourir(e, p, m);
      else if (p.sante < 0.45 && p.id !== 0 && p.activite !== 'détenu' && p.activite !== 'alité') tomber(p);
    } else if (p.sante < 1 && p.activite !== 'alité') p.sante = Math.min(1, p.sante + dt / (30 * H));
    if (p.id !== 0 && p.vivant && dangereux(m) && !p.combinaison && p.sante >= 0.45) fuir(e, p);
  }
}

function tomber(p: Personne) {
  p.chemin = []; p.cibleX = p.x; p.activite = 'alité'; p.travail = undefined; p.ordre = undefined;
}

function fuir(e: Etat, p: Personne) {
  if (p.activite === 'détenu') return;
  if (p.chemin.length && !dangereux(milieu(e, p.chemin.at(-1)!))) return;
  let mieux: LieuId[] | null = null;
  for (const l of LIEUX) {
    if (l.puits || dangereux(milieu(e, l.id))) continue;
    const c = chemin(p.lieu, l.id, (a, b) => !scelle(e, a, b) && milieu(e, b).feu < 0.7);
    if (c && (!mieux || c.length < mieux.length)) mieux = c;
  }
  if (!mieux || !mieux.length) return;
  if (p.travail !== undefined || p.ordre !== undefined) { p.travail = undefined; const o = e.ordres[p.ordre ?? -1]; if (o) o.fini = true; p.ordre = undefined; }
  p.chemin = p.montee > 0 && p.chemin.length && mieux[0] !== p.chemin[0] ? [p.chemin[0]] : mieux;
  const l = lieu(p.chemin.at(-1)!);
  p.cibleX = (l.x0 + l.x1) / 2; p.activite = 'marche'; p.prochainChoix = e.t + 900;
}

export function mourir(e: Etat, p: Personne, m?: Milieu, cause?: number) {
  if (!p.vivant) return;
  p.vivant = false; p.sante = 0; p.chemin = [];
  const comment = !m ? "succombe à ses blessures" : m.pression < 0.4 ? 'meurt asphyxié'.concat(p.g === 'f' ? 'e' : '') + ' dans le vide' : m.feu > 0.05 ? "meurt dans l'incendie" : 'meurt, faute d\'air respirable';
  const f = noter(e, `${nom(p)} ${comment} (${lieu(p.lieu).nom}).`, { causes: [cause ?? m?.cause], acteurs: [p.id], grave: true });
  if (p.id === 0) { e.fin = { type: 'mort', titre: 'Le capitaine est mort', t: e.t, cause: f }; return; }
  for (const q of equipage(e)) {
    q.moral = Math.max(0, q.moral - 0.05 - (lien(q, p.id) > 0.3 ? 0.15 : 0));
    if (lien(q, p.id) > 0.5) confiance(q, -0.1);
  }
  rapporter(e, { sujet: `personne.${p.id}`, valeur: 0, auteur: officier(e, 'med').id, fondement: 'vu', texte: `${nom(p)} est mort${p.g === 'f' ? 'e' : ''} (${lieu(p.lieu).nom}).`, important: true });
}

/** Met à jour ce que le capitaine sait des lieux, et donne l'alerte. */
export function observerLieux(e: Etat) {
  const actives = chargesActives(e), cap = capitaine(e);
  for (const l of LIEUX) {
    const m = milieu(e, l.id);
    let source: number | null = null;
    if (cap.lieu === l.id) source = 0;
    else if (capteursVivants(e, l.id, actives)) source = IA_AUTEUR;
    else if (e.pas % 30 === 0) source = e.personnes.find((p) => p.vivant && p.id !== 0 && p.lieu === l.id && p.activite !== 'dort' && p.activite !== 'alité')?.id ?? null;
    if (source === null) continue;
    const avant = e.connus[l.id];
    e.connus[l.id] = { t: e.t, pression: m.pression, fumee: m.fumee, feu: m.feu, breche: m.breche > 0, source };
    const alerter = (texte: string) => rapporter(e, { sujet: `lieu.${l.id}`, valeur: null, auteur: source, fondement: source === IA_AUTEUR ? 'capteur' : 'vu', texte, important: true });
    if (m.feu > 0.03 && !(avant?.feu > 0.03)) alerter(`Feu : ${l.nom}, pont ${l.pont + 1}.`);
    if (m.breche > 0 && !avant?.breche) alerter(`Brèche : ${l.nom}, pont ${l.pont + 1}. L'air fuit.`);
    if (avant?.feu > 0.03 && m.feu <= 0.03) alerter(`Feu éteint : ${l.nom}.`);
  }
}
