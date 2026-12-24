import { duree, heure } from '../contenu/langue';
import { NOM_DEPT } from '../contenu/noms';
import type { Commande } from '../sim/commandes';
import type { Sujet as SujetDialogue } from '../sim/dialogue';
import { capitaine, nom, personne } from '../sim/outils';
import { LIEUX, dureeTrajet, lieu } from '../sim/plan';
import { ecrireValeur } from '../sim/rapports';
import { STOCKS, SUJETS } from '../sim/sujets';
import { IA_AUTEUR, type Dept, type Etat, type Personne, type Rapport, type StockId } from '../sim/types';

/**
 * Ce que le capitaine sait. C'est la SEULE lecture offerte à l'interface.
 * Rien ici ne doit révéler un mensonge, un coupable ou une loyauté.
 */
export type Certitude = 'vu' | 'rapporté' | 'périmé' | 'contredit' | 'inconnu';

export interface VueRapport {
  id: number; t: number; heure: string; age: string; auteur: string; auteurId: number; service: string;
  texte: string; fondement: string; important: boolean; observe: string | null;
}
export interface VueStock {
  id: StockId; nom: string; valeur: string; nombre: number | null; certitude: Certitude;
  source: string; age: string; autres: { valeur: string; source: string; age: string }[];
}
export interface VuePersonne {
  id: number; nom: string; role: string; dept: Dept | null; officier: boolean; g: 'f' | 'm';
  lieu: string; nomLieu: string; x: number; pont: number; montee: number; versPont: number;
  ici: boolean; etat: string; peutAgir: boolean; traits: string[];
}
export interface VueAffaire {
  id: string; titre: string; question: string; ouverte: string;
  hypotheses: { id: string; texte: string; qui?: number }[];
  indices: { id: string; texte: string; source: string; heure: string }[];
  conclusion?: { texte: string; heure: string; hypothese: string };
  sortAttendu?: { id: number; nom: string };
}
export interface VueConversation {
  avec: number; nom: string; role: string; enPersonne: boolean; close: boolean;
  lignes: { qui: 'moi' | 'autre' | 'signe'; texte: string }[];
  sujets: { texte: string; sujet: SujetDialogue }[];
}
export interface VueBilan {
  titre: string; intro: string;
  mensonges: { heure: string; auteur: string; dit: string; verite: string }[];
  verite: { heure: string; texte: string; grave: boolean; cache: boolean }[];
}
export interface VueCapitaine {
  graine: number; t: number; heure: string; vaisseau: string; capitaine: string;
  position: { lieu: string; nomLieu: string; x: number; pont: number; montee: number; versPont: number };
  activite: { texte: string; progres: number | null } | null;
  puitsIci: boolean;
  lieux: { id: string; nom: string; pont: number; x0: number; x1: number; puits: boolean; trajet: string }[];
  personnes: VuePersonne[];
  stocks: VueStock[];
  fil: VueRapport[];
  affaires: VueAffaire[];
  conversation: VueConversation | null;
  inspection: { lieu: string; textes: string[]; t: number } | null;
  rationnement: boolean;
  bilan: VueBilan | null;
}

const auteur = (e: Etat, id: number) => (id === IA_AUTEUR ? "L'IA de bord" : id === 0 ? 'Vous' : nom(personne(e, id)));
const role = (p: Personne) =>
  p.id === 0 ? 'Capitaine' : p.dept === null ? 'Passager' : p.officier ? (p.releve ? `Ex-officier, ${NOM_DEPT[p.dept]}` : `Officier, ${NOM_DEPT[p.dept]}`) : NOM_DEPT[p.dept];
const ilYA = (e: Etat, t: number) => (e.t - t < 60 ? "à l'instant" : `il y a ${duree(e.t - t)}`);

const FONDEMENT = { vu: 'vu sur place', capteur: 'lu sur un capteur', 'ouï-dire': 'estimé' } as const;

/** Croyance sur un stock : le dernier mot de chaque source, confronté aux autres. */
export function croyance(e: Etat, id: StockId): VueStock {
  const s = SUJETS[id];
  const derniers = new Map<number, Rapport>();
  for (const r of e.rapports) if (r.sujet === id && r.valeur !== null) derniers.set(r.auteur, r);
  const tous = [...derniers.values()].sort((a, b) => b.tObs - a.tObs);
  if (!tous.length) return { id, nom: s.nom, valeur: '?', nombre: null, certitude: 'inconnu', source: '', age: '', autres: [] };
  const mien = tous.find((r) => r.auteur === 0 && e.t - r.tObs < s.peremption);
  const tete = mien ?? tous[0];
  const recents = tous.filter((r) => r !== tete && e.t - r.tObs < 12 * 3600);
  const contredit = recents.some((r) => Math.abs(r.valeur! - tete.valeur!) > s.tolerance);
  const perime = e.t - tete.tObs > s.peremption;
  return {
    id, nom: s.nom, valeur: ecrireValeur(id, tete.valeur!), nombre: tete.valeur,
    certitude: mien ? 'vu' : contredit ? 'contredit' : perime ? 'périmé' : 'rapporté',
    source: auteur(e, tete.auteur), age: ilYA(e, tete.tObs),
    autres: recents.map((r) => ({ valeur: ecrireValeur(id, r.valeur!), source: auteur(e, r.auteur), age: ilYA(e, r.tObs) })),
  };
}

function vuePersonne(e: Etat, p: Personne): VuePersonne {
  const cap = capitaine(e);
  const ici = p.lieu === cap.lieu && p.id !== 0;
  const l = lieu(p.lieu);
  const etat = p.activite === 'alité' ? 'Malade, à l\'infirmerie' : p.activite === 'détenu' ? 'En détention'
    : p.ordre !== undefined ? 'Exécute votre ordre'
    : ici ? { travaille: 'Travaille', mange: 'À table', dort: 'Dort', flâne: 'Au repos', marche: 'En chemin', ordre: 'Vous attend' }[p.activite as 'travaille'] ?? '' : '';
  return {
    id: p.id, nom: nom(p), role: role(p), dept: p.dept, officier: p.officier && !p.releve, g: p.g,
    lieu: p.lieu, nomLieu: l.nom, x: p.x, pont: l.pont, montee: p.montee,
    versPont: p.montee > 0 && p.chemin.length ? lieu(p.chemin[0]).pont : l.pont,
    ici, etat, peutAgir: p.activite !== 'alité' && p.activite !== 'détenu' && p.ordre === undefined,
    traits: p.officier || ici ? p.traits : [],
  };
}

function vueConversation(e: Etat): VueConversation | null {
  const c = e.conversation;
  if (!c) return null;
  const sujets: VueConversation['sujets'] = [];
  if (!c.close) {
    if (c.avec === IA_AUTEUR) {
      sujets.push({ texte: "Quel est le niveau d'eau ?", sujet: { type: 'ia_jauge' } }, { texte: 'Montre-moi les registres de la nuit', sujet: { type: 'ia_acces' } });
    } else {
      const p = personne(e, c.avec);
      if (p.officier && !p.releve) sujets.push({ texte: 'Où en est votre service ?', sujet: { type: 'service' } });
      if (e.affaires.some((a) => a.id === 'eau')) sujets.push({ texte: "Que se passe-t-il avec l'eau ?", sujet: { type: 'eau' } });
      sujets.push(
        { texte: 'Avez-vous remarqué quelque chose ?', sujet: { type: 'remarque' } },
        { texte: 'Que dit-on à bord ?', sujet: { type: 'rumeur' } },
        { texte: 'Comment tenez-vous ?', sujet: { type: 'moral' } },
      );
      for (const a of e.affaires) {
        if (a.conclusion) continue;
        for (const tr of a.traces) if (tr.trouvee !== undefined && !tr.id.startsWith('aveu')) {
          sujets.push({ texte: `Montrer : ${abreger(tr.texte)}`, sujet: { type: 'confronter', affaire: a.id, trace: tr.id } });
        }
      }
      sujets.push({ texte: 'Féliciter', sujet: { type: 'feliciter' } }, { texte: 'Réprimander', sujet: { type: 'reprimander' } });
    }
  }
  const p = c.avec === IA_AUTEUR ? null : personne(e, c.avec);
  return {
    avec: c.avec, nom: auteur(e, c.avec), role: p ? role(p) : 'Voix du vaisseau', enPersonne: c.enPersonne, close: !!c.close,
    lignes: c.lignes.map((l) => ({ qui: l.ton === 'signe' ? 'signe' : l.qui === 0 ? 'moi' : 'autre', texte: l.texte })), sujets,
  };
}
const abreger = (s: string) => (s.length > 64 ? `${s.slice(0, 61).trimEnd()}...` : s);

function vueBilan(e: Etat): VueBilan | null {
  if (!e.fin) return null;
  const vus = new Set<string>();
  const mensonges: VueBilan['mensonges'] = [];
  for (const r of e.rapports) {
    if (r.mensonge === undefined) continue;
    const cle = `${r.auteur}|${r.mensonge}`;
    if (vus.has(cle)) continue;
    vus.add(cle);
    mensonges.push({ heure: heure(r.t), auteur: auteur(e, r.auteur), dit: r.texte, verite: e.chronique[r.mensonge].texte });
  }
  return {
    titre: e.fin.titre, intro: e.chronique[e.fin.cause]?.texte ?? '',
    mensonges,
    verite: [...e.chronique].sort((a, b) => a.t - b.t).map((f) => ({ heure: f.t < 0 ? 'Avant' : heure(f.t), texte: f.texte, grave: !!f.grave, cache: f.secret })),
  };
}

export function construireVue(e: Etat): VueCapitaine {
  const cap = capitaine(e), ici = lieu(cap.lieu);
  const a = e.capitaine.activite;
  const dest = cap.chemin.at(-1);
  return {
    graine: e.graine, t: e.t, heure: heure(e.t), vaisseau: e.vaisseau.nom, capitaine: nom(cap),
    position: { lieu: cap.lieu, nomLieu: ici.nom, x: cap.x, pont: ici.pont, montee: cap.montee, versPont: cap.montee > 0 && cap.chemin.length ? lieu(cap.chemin[0]).pont : ici.pont },
    activite: !a ? null : a.type === 'marche'
      ? { texte: `En chemin vers ${lieu(dest ?? cap.lieu).nom}`, progres: null }
      : { texte: `Inspection : ${lieu(a.lieu).nom}`, progres: 1 - a.reste / a.total },
    puitsIci: ici.puits,
    lieux: LIEUX.map((l) => ({ id: l.id, nom: l.nom, pont: l.pont, x0: l.x0, x1: l.x1, puits: l.puits, trajet: l.id === cap.lieu ? '' : duree(dureeTrajet(cap, l.id)) })),
    personnes: e.personnes.filter((p) => p.vivant && p.id !== 0).map((p) => vuePersonne(e, p)),
    stocks: STOCKS.map((s) => croyance(e, s)),
    fil: e.rapports.filter((r) => r.auteur !== 0 || r.important).slice(-60).reverse().map((r) => ({
      id: r.id, t: r.t, heure: heure(r.t), age: ilYA(e, r.t), auteur: auteur(e, r.auteur), auteurId: r.auteur,
      service: r.auteur > 0 ? role(personne(e, r.auteur)) : '', texte: r.texte, fondement: FONDEMENT[r.fondement],
      important: !!r.important, observe: r.t - r.tObs > 1800 ? `observé ${ilYA(e, r.tObs)}` : null,
    })),
    affaires: e.affaires.map((x) => {
      const hyp = (id: string) => { const h = x.hypotheses.find((y) => y.id === id)!; return h.qui === undefined ? h.quoi : `${nom(personne(e, h.qui))} ${h.quoi}`; };
      const conclue = x.conclusion;
      const coupable = conclue?.juste && x.aveu === undefined ? x.hypotheses.find((h) => h.id === conclue.hypothese)?.qui : undefined;
      return {
        id: x.id, titre: x.titre, question: x.question, ouverte: heure(x.ouverteLe),
        hypotheses: x.hypotheses.map((h) => ({ id: h.id, texte: hyp(h.id), qui: h.qui })),
        indices: x.traces.filter((tr) => tr.trouvee !== undefined).sort((p, q) => p.trouvee! - q.trouvee!)
          .map((tr) => ({ id: tr.id, texte: tr.texte, source: auteur(e, tr.via ?? 0), heure: heure(tr.trouvee!) })),
        conclusion: conclue && { texte: hyp(conclue.hypothese), heure: heure(conclue.t), hypothese: conclue.hypothese },
        sortAttendu: coupable !== undefined ? { id: coupable, nom: nom(personne(e, coupable)) } : undefined,
      };
    }),
    conversation: vueConversation(e),
    inspection: e.derniereInspection ? { lieu: lieu(e.derniereInspection.lieu).nom, textes: e.derniereInspection.textes, t: e.derniereInspection.t } : null,
    rationnement: e.vaisseau.rationnement,
    bilan: vueBilan(e),
  };
}

export type { Commande, SujetDialogue };
