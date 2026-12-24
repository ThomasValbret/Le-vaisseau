export interface Accordable { g: 'f' | 'm' }
/** Accord en genre : acc(p, 'prêt', 'prête'). */
export const acc = (p: Accordable, m: string, f: string) => (p.g === 'f' ? f : m);
export const il = (p: Accordable) => acc(p, 'il', 'elle');
export const Il = (p: Accordable) => acc(p, 'Il', 'Elle');
export const lui = (p: Accordable) => acc(p, 'lui', 'elle');
const VOYELLE = /^[aeiouyhàâäéèêëîïôöùûü]/i;
export const de = (n: string) => (VOYELLE.test(n) ? `d'${n}` : `de ${n}`);
export const que = (n: string) => (VOYELLE.test(n) ? `qu'${n}` : `que ${n}`);

const deux = (n: number) => String(n).padStart(2, '0');
/** L'horloge de bord. t = 0 correspond au jour 1, 00:00. */
export function heure(t: number): string {
  const m = Math.floor(t / 60);
  return `J${Math.floor(m / 1440) + 1} ${deux(Math.floor(m / 60) % 24)}:${deux(m % 60)}`;
}
export function duree(s: number): string {
  if (s < 90) return `${Math.round(s)}\u00a0s`;
  const m = Math.round(s / 60);
  if (m < 90) return `${m}\u00a0min`;
  const h = Math.floor(m / 60);
  return m % 60 >= 5 ? `${h}\u00a0h\u00a0${deux(m % 60)}` : `${h}\u00a0h`;
}
export const pct = (v: number) => `${Math.round(v)}\u00a0%`;
export const Maj = (s: string) => s.charAt(0).toUpperCase() + s.slice(1);
