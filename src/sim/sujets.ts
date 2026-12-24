import type { Dept, LieuId, StockId } from './types';

export interface Sujet {
  id: string; nom: string; unite: string; dept: Dept; lieu: LieuId;
  /** Écart au-delà duquel deux rapports se contredisent. */
  tolerance: number;
  /** Secondes au bout desquelles un rapport est périmé. */
  peremption: number;
}
const H = 3600;
const s = (id: StockId, nom: string, unite: string, dept: Dept, lieu: LieuId, tolerance: number, h: number): Sujet =>
  ({ id, nom, unite, dept, lieu, tolerance, peremption: h * H });

export const SUJETS: Record<StockId, Sujet> = {
  eau: s('eau', 'Eau', '%', 'ing', 'reservoir', 6, 5),
  propergol: s('propergol', 'Propergol', '%', 'ing', 'moteur', 4, 10),
  pieces: s('pieces', 'Pièces de rechange', '', 'ing', 'magasin', 4, 14),
  oxygene: s('oxygene', 'Oxygène', '%', 'ing', 'regulation', 4, 10),
  metal: s('metal', 'Métal', '', 'ing', 'magasin', 6, 14),
  nourriture: s('nourriture', 'Vivres', 'j', 'med', 'cuisine', 2, 14),
  medicaments: s('medicaments', 'Médicaments', '', 'med', 'infirmerie', 4, 14),
  missiles: s('missiles', 'Missiles', '', 'arm', 'missiles', 1, 14),
  leurres: s('leurres', 'Leurres', '', 'arm', 'leurres', 1, 14),
};
export const STOCKS = Object.keys(SUJETS) as StockId[];
export const estStock = (s: string): s is StockId => s in SUJETS;
