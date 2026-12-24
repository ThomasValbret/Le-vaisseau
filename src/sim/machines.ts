import { lieu, NB_PONTS } from './plan';
import type { Charge, Etat, LieuId, Machine, Reseau, ReseauId } from './types';

const m = (id: string, nom: string, l: LieuId, charge: Charge, demande: number): Machine => ({ id, nom, lieu: l, charge, demande, etat: 1, cause: null });
export const creerMachines = (): Machine[] => [
  m('reacteur', 'Réacteur', 'reacteur', 'vie', 0),
  m('auxiliaire', 'Générateur de secours', 'machines', 'vie', 0),
  m('propulsion', 'Moteur principal', 'moteur', 'propulsion', 34),
  m('pompes', 'Pompes des radiateurs', 'radiateurs', 'propulsion', 8),
  m('recycleur_air', "Recycleur d'air", 'regulation', 'vie', 9),
  m('recycleur_eau', "Recycleur d'eau", 'regulation', 'vie', 6),
  m('coeur', "Cœur de l'IA", 'coeur_ia', 'capteurs', 8),
  m('capteurs', 'Capteurs', 'detection', 'capteurs', 6),
  m('lits', 'Lits médicaux', 'infirmerie', 'vie', 3),
  m('atelier', "Machines de l'atelier", 'atelier', 'confort', 6),
  m('cuisine', 'Cuisine', 'cuisine', 'confort', 4),
  m('serre', 'Lampes de la serre', 'serre', 'confort', 7),
  m('laser', 'Batterie laser', 'laser', 'armes', 10),
  m('lanceurs', 'Lanceurs', 'missiles', 'armes', 5),
];
export const NOM_CHARGE: Record<Charge, string> = { vie: 'Survie', propulsion: 'Propulsion', capteurs: 'Capteurs et IA', armes: 'Armes', confort: 'Cuisine, serre, atelier' };
export const CHARGES: Charge[] = ['vie', 'propulsion', 'capteurs', 'armes', 'confort'];

const SOURCE: Record<ReseauId, number> = { energie: 10, air: 6, eau: 6, donnees: 1 };
export const NOM_RESEAU: Record<ReseauId, string> = { energie: 'Énergie', air: 'Air', eau: 'Eau', donnees: 'Données' };
export const creerReseau = (): Reseau => ({ troncons: Array(NB_PONTS - 1).fill(true), coupees: [] });

export const machine = (e: Etat, id: string) => {
  const x = e.vaisseau.machines.find((k) => k.id === id);
  if (!x) throw new Error(`Machine inconnue : ${id}`);
  return x;
};

/** Le lieu est-il relié à la source, colonne montante et branche comprises ? */
export function desservi(e: Etat, r: ReseauId, id: LieuId): boolean {
  const res = e.vaisseau.reseaux[r];
  if (res.coupees.includes(id)) return false;
  const a = SOURCE[r], b = lieu(id).pont;
  for (let i = Math.min(a, b); i < Math.max(a, b); i++) if (!res.troncons[i]) return false;
  return true;
}

export function production(e: Etat): number {
  const r = machine(e, 'reacteur').etat, a = machine(e, 'auxiliaire').etat;
  return (r > 0.15 ? 110 * Math.min(1, 0.35 + r * 0.75) : 0) + (r <= 0.4 && a > 0.15 ? 32 : 0);
}

/** Charges alimentées, après délestage choisi par le capitaine puis forcé par le manque. */
export function chargesActives(e: Etat): Set<Charge> {
  const dispo = production(e), actives = new Set<Charge>();
  let total = 0;
  for (const c of CHARGES) {
    if (e.vaisseau.delestage.includes(c)) continue;
    const d = e.vaisseau.machines.filter((x) => x.charge === c).reduce((s, x) => s + x.demande, 0);
    if (total + d > dispo + 1e-9) continue;
    total += d; actives.add(c);
  }
  return actives;
}
export const demandeTotale = (e: Etat) =>
  e.vaisseau.machines.filter((x) => !e.vaisseau.delestage.includes(x.charge)).reduce((s, x) => s + x.demande, 0);

export function tourne(e: Etat, id: string, actives = chargesActives(e)): boolean {
  const x = machine(e, id);
  if (x.etat <= 0.15) return false;
  if (x.demande === 0) return true;
  return actives.has(x.charge) && desservi(e, 'energie', x.lieu);
}
/** Rendement de 0 à 1 : nul si la machine ne tourne pas. */
export const rendement = (e: Etat, id: string, actives?: Set<Charge>) => (tourne(e, id, actives) ? Math.min(1, 0.4 + machine(e, id).etat * 0.8) : 0);

/** Les capteurs d'un lieu répondent-ils ? */
export const capteursVivants = (e: Etat, id: LieuId, actives?: Set<Charge>) => desservi(e, 'donnees', id) && tourne(e, 'coeur', actives);
