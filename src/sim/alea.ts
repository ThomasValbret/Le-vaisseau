/** Hasard rejouable : l'état du générateur vit dans l'état de la partie. */
export interface AvecAlea { alea: number }

/** Mulberry32. Renvoie un nombre dans [0, 1[. */
export function tirer(e: AvecAlea): number {
  e.alea = (e.alea + 0x6d2b79f5) | 0;
  let t = Math.imul(e.alea ^ (e.alea >>> 15), 1 | e.alea);
  t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
  return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
}

export const entre = (e: AvecAlea, min: number, max: number) => min + tirer(e) * (max - min);
export const entier = (e: AvecAlea, min: number, max: number) => Math.floor(entre(e, min, max + 1));
export const chance = (e: AvecAlea, p: number) => tirer(e) < p;

export function choisir<T>(e: AvecAlea, liste: readonly T[]): T {
  if (liste.length === 0) throw new Error('choisir() sur une liste vide');
  return liste[Math.floor(tirer(e) * liste.length)];
}

export function melanger<T>(e: AvecAlea, liste: readonly T[]): T[] {
  const l = [...liste];
  for (let i = l.length - 1; i > 0; i--) {
    const j = Math.floor(tirer(e) * (i + 1));
    [l[i], l[j]] = [l[j], l[i]];
  }
  return l;
}

export const borner = (v: number, min = 0, max = 1) => Math.min(max, Math.max(min, v));
