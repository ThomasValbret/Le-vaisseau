import { pct } from '../contenu/langue';
import { entre } from './alea';
import { trouver } from './affaires';
import { H, equipage, lien, nom, noter, officier, personne, rapporter } from './outils';
import { lieu } from './plan';
import { STOCKS, SUJETS } from './sujets';
import { DEPTS, IA_AUTEUR, type Dept, type Etat, type LieuId, type StockId } from './types';

export const ecrireValeur = (id: StockId, v: number) =>
  SUJETS[id].unite === '%' ? pct(v) : SUJETS[id].unite === 'j' ? `${Math.round(v)} jours` : String(Math.round(v));

/** Ce que l'instrument affiche, qui n'est pas toujours ce qui est. */
export function lireJauge(e: Etat, s: StockId): number {
  const j = e.vaisseau.jaugeEau;
  if (s === 'eau' && j.type === 'figée') return j.valeur;
  if (s === 'medicaments') return e.vaisseau.stocks.medicaments + e.vaisseau.ecartMedicaments;
  return e.vaisseau.stocks[s];
}

/** Le fait que cache un officier en donnant ce chiffre, s'il en cache un. */
export function mensongeSur(e: Etat, s: StockId, qui: number): number | undefined {
  const id = s === 'eau' ? 'eau' : s === 'medicaments' ? 'stimulants' : undefined;
  const a = e.affaires.find((x) => x.id === id);
  if (!a || a.conclusion?.juste) return undefined;
  return a.hypotheses.find((h) => h.id === a.vraie)?.qui === qui && (s !== 'eau' || a.vraie === 'ing') ? a.fait : undefined;
}

/** Rapport de routine d'un officier sur les stocks de son service. */
export function rapportDeService(e: Etat, d: Dept, t = e.t) {
  const o = officier(e, d);
  for (const s of STOCKS.filter((x) => SUJETS[x].dept === d)) {
    const brut = lireJauge(e, s);
    const flou = SUJETS[s].unite === '%' ? 1.5 : 1;
    const v = Math.max(0, Math.round(brut + entre(e, -1, 1) * flou * (1.1 - o.competence)));
    rapporter(e, {
      t, sujet: s, valeur: v, auteur: o.id, fondement: 'capteur',
      texte: `${SUJETS[s].nom} : ${ecrireValeur(s, v)}.`, mensonge: mensongeSur(e, s, o.id),
    });
  }
}

export function rapportsPeriodiques(e: Etat) {
  for (const d of DEPTS) {
    if (e.t < e.prochainsRapports[d]) continue;
    e.prochainsRapports[d] = e.t + entre(e, 5.5, 7) * H;
    rapportDeService(e, d);
  }
}

/** Inspection sincère d'un lieu : stocks mesurés à la main et indices relevés. */
export function inspecter(e: Etat, id: LieuId, qui: number): { textes: string[]; indices: number } {
  const textes: string[] = [];
  let indices = 0;
  for (const s of STOCKS.filter((x) => SUJETS[x].lieu === id)) {
    const v = Math.round(e.vaisseau.stocks[s]);
    const texte = s === 'eau'
      ? `Sonde à main plongée dans le réservoir : ${pct(v)}.`
      : `${SUJETS[s].nom}, compté sur place : ${ecrireValeur(s, v)}.`;
    rapporter(e, { sujet: s, valeur: v, auteur: qui, fondement: 'vu', texte, important: true });
    textes.push(texte);
  }
  for (const a of e.affaires) {
    if (a.conclusion?.juste) continue;
    for (const tr of a.traces) {
      if (tr.genre !== 'lieu' || tr.lieu !== id || tr.trouvee !== undefined) continue;
      if (trouver(e, a, tr, qui)) {
        indices++;
        textes.push(tr.texte);
        rapporter(e, { sujet: `affaire.${a.id}`, valeur: null, auteur: qui, fondement: 'vu', texte: tr.texte, important: true });
      }
    }
  }
  if (id === 'q_officiers') {
    noter(e, 'Les couchettes des officiers sont fouillées.', { acteurs: [qui] });
    for (const p of e.personnes) if (p.officier && p.vivant) p.confiance = Math.max(-1, p.confiance - 0.07);
    textes.push('Les officiers sauront que leurs affaires ont été fouillées.');
  }
  return { textes, indices };
}

/** La personne envoyée a-t-elle intérêt à taire ce qu'elle voit ? */
function couvre(e: Etat, qui: number, id: LieuId): number | undefined {
  for (const a of e.affaires) {
    // On ne cache que ce qui est à voir ici.
    if (a.conclusion?.juste || !a.traces.some((t) => t.lieu === id && t.trouvee === undefined && t.designe.includes(a.vraie))) continue;
    const coupable = a.hypotheses.find((h) => h.id === a.vraie)?.qui;
    if (coupable === undefined) continue;
    const p = personne(e, qui);
    if (qui === coupable || (lien(p, coupable) > 0.75 && p.confiance < 0.1)) return a.fait;
  }
  return undefined;
}

/** Compte rendu d'une personne envoyée vérifier un lieu. */
export function compteRendu(e: Etat, qui: number, id: LieuId) {
  const p = personne(e, qui);
  const cache = couvre(e, qui, id);
  if (cache !== undefined) {
    const f = noter(e, `${nom(p)} voit ce qui se passe en ${lieu(id).nom} et ne le dit pas au capitaine.`, { causes: [cache], secret: true, acteurs: [qui] });
    for (const s of STOCKS.filter((x) => SUJETS[x].lieu === id)) {
      const v = Math.round(lireJauge(e, s));
      rapporter(e, { sujet: s, valeur: v, auteur: qui, fondement: 'capteur', texte: `${SUJETS[s].nom} : ${ecrireValeur(s, v)}, lu au compteur.`, mensonge: f, important: true });
    }
    rapporter(e, { sujet: `lieu.${id}`, valeur: null, auteur: qui, fondement: 'vu', texte: `${lieu(id).nom} : rien à signaler.`, mensonge: f, important: true });
    return;
  }
  const r = inspecter(e, id, qui);
  if (r.textes.length === 0) {
    rapporter(e, { sujet: `lieu.${id}`, valeur: null, auteur: qui, fondement: 'vu', texte: `${lieu(id).nom} : rien à signaler.`, important: true });
  }
}

/** Questions posées à l'IA de bord. Elle répond ce que disent ses capteurs. */
export function questionIA(e: Etat, q: 'jauge' | 'acces'): string {
  if (q === 'jauge') {
    const v = lireJauge(e, 'eau');
    const texte = `Le capteur du réservoir indique ${pct(v)}. Je n'ai pas d'autre source.`;
    rapporter(e, { sujet: 'eau', valeur: Math.round(v), auteur: IA_AUTEUR, fondement: 'capteur', texte });
    return texte;
  }
  const trouvees: string[] = [];
  for (const a of e.affaires) {
    if (a.conclusion?.juste || a.cachee) continue;
    for (const tr of a.traces) if (tr.genre === 'capteur') {
      trouver(e, a, tr, IA_AUTEUR);
      trouvees.push(tr.texte);
    }
  }
  if (trouvees.length) {
    rapporter(e, { sujet: 'registres', valeur: null, auteur: IA_AUTEUR, fondement: 'capteur', texte: trouvees.join(' '), important: true });
    return trouvees.join(' ');
  }
  return 'Registres consultés. Aucun accès inhabituel, aucune valeur hors norme. Cela ne prouve pas que mes capteurs sont justes.';
}

/** Suites d'une mauvaise conclusion : le réel répond, et le joueur peut relier. */
export function dementis(e: Etat) {
  for (const a of e.affaires) {
    if (!a.conclusion || a.conclusion.juste || e.t < a.conclusion.t + 2 * H) continue;
    a.conclusion = undefined;
    const texte = a.id === 'taupe' ? "L'antenne a encore émis. Celui que vous avez désigné n'a pas pu le faire. L'affaire est rouverte."
      : a.id !== 'eau' ? `${a.titre} : de nouveaux éléments contredisent votre conclusion. L'affaire est rouverte.`
      : a.vraie === 'med' ? "L'état des malades empire malgré votre décision. Votre conclusion était fausse : l'affaire est rouverte."
      : "Malgré votre décision, l'eau baisse toujours. Pression au pont 6 : au plus bas. L'affaire est rouverte.";
    noter(e, 'La conclusion du capitaine est démentie par les faits.', { causes: [a.fait], grave: true });
    for (const p of equipage(e)) p.confiance = Math.max(-1, p.confiance - 0.05);
    rapporter(e, { sujet: `affaire.${a.id}`, valeur: null, auteur: officier(e, 'sec').id, fondement: 'vu', texte, important: true });
  }
}
