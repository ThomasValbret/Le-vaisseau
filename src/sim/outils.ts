import type { Dept, Etat, Fait, Personne, PersonneId, Rapport } from './types';

export const H = 3600;
export const nom = (p: Personne) => `${p.prenom} ${p.nom}`;
export const personne = (e: Etat, id: PersonneId) => e.personnes[id];
export const capitaine = (e: Etat) => e.personnes[0];
export const officier = (e: Etat, d: Dept): Personne => {
  const valides = e.personnes.filter((x) => x.dept === d && x.vivant && !x.releve);
  return valides.find((x) => x.officier)
    // Sans titulaire, le plus compétent du service en répond.
    ?? valides.sort((a, b) => b.competence - a.competence)[0]
    ?? e.personnes.find((x) => x.dept === d)!;
};
export const equipage = (e: Etat) => e.personnes.filter((p) => p.id !== 0 && p.vivant);

export function noter(
  e: Etat, texte: string,
  o: { causes?: (number | null | undefined)[]; acteurs?: PersonneId[]; secret?: boolean; grave?: boolean; t?: number } = {},
): number {
  const f: Fait = {
    id: e.chronique.length, t: o.t ?? e.t, texte,
    causes: (o.causes ?? []).filter((c): c is number => typeof c === 'number'),
    acteurs: o.acteurs ?? [], secret: o.secret ?? false, grave: o.grave,
  };
  e.chronique.push(f);
  return f.id;
}

export function rapporter(e: Etat, r: Omit<Rapport, 'id' | 't' | 'tObs'> & { t?: number; tObs?: number }): Rapport {
  const complet: Rapport = { ...r, id: e.rapports.length, t: r.t ?? e.t, tObs: r.tObs ?? r.t ?? e.t };
  e.rapports.push(complet);
  return complet;
}

export function confiance(p: Personne, delta: number) {
  p.confiance = Math.max(-1, Math.min(1, p.confiance + delta));
}
export const lien = (a: Personne, b: PersonneId) => a.relations[b] ?? 0;
export const eveille = (p: Personne) => p.activite !== 'dort';
