import { borner, chance, choisir, entre } from './alea';
import { avancerPersonne, chemin, lieu } from './plan';
import { franchissable } from './milieu';
import { H } from './outils';
import type { Activite, Dept, Etat, LieuId, Personne } from './types';

export const POSTES: Record<Dept, LieuId[]> = {
  nav: ['passerelle', 'passerelle', 'detection'],
  ing: ['machines', 'reacteur', 'regulation', 'atelier', 'radiateurs', 'moteur', 'reservoir'],
  arm: ['missiles', 'laser', 'leurres'],
  ren: ['renseignement', 'renseignement', 'coeur_ia', 'detection'],
  med: ['infirmerie', 'infirmerie', 'cuisine', 'serre'],
  sec: ['securite', 'hangar', 'coffre', 'securite'],
};
const REPOS: LieuId[] = ['mess', 'mess', 'serre', 'cuisine'];

/** Ce que dit l'horloge biologique : travail, repos ou sommeil. */
export function rythme(p: Personne, t: number): 'travail' | 'libre' | 'sommeil' {
  const h = (t / H) % 24;
  if (p.officier) {
    const debut = [23, 7, 15][p.quart];
    const depuis = (h - debut + 24) % 24;
    return depuis < 7 ? 'sommeil' : depuis > 21 ? 'libre' : 'travail';
  }
  const debut = [6, 14, 22][p.quart];
  const depuis = (h - debut + 24) % 24;
  return depuis < 8 ? 'travail' : depuis < 16 ? 'libre' : 'sommeil';
}

export const couchette = (p: Personne): LieuId =>
  p.id === 0 ? 'cabine' : p.officier ? 'q_officiers' : p.id % 2 ? 'q_babord' : 'q_tribord';

/** Lance un déplacement. Renvoie faux si aucun passage n'existe. */
export function partir(e: Etat, p: Personne, vers: LieuId, activite: Activite): boolean {
  const passe = franchissable(e, !!p.combinaison);
  const c = chemin(p.lieu, vers, passe);
  if (!c) return false;
  // Une personne engagée dans une échelle termine le pont avant de changer d'avis.
  if (p.montee > 0 && p.chemin.length && c[0] !== p.chemin[0]) {
    const suite = chemin(p.chemin[0], vers, passe);
    if (!suite) return false;
    p.chemin = [p.chemin[0], ...suite];
  } else p.chemin = c;
  const l = lieu(vers);
  p.cibleX = entre(e, l.x0 + 1, l.x1 - 1);
  p.activite = activite;
  return true;
}

export function choisirDestination(e: Etat, p: Personne) {
  const r = rythme(p, e.t);
  let vers: LieuId, act: Activite;
  if (r === 'sommeil') { vers = couchette(p); act = 'dort'; }
  else if (r === 'libre') {
    vers = chance(e, 0.6) ? choisir(e, REPOS) : couchette(p);
    act = vers === 'mess' || vers === 'cuisine' ? 'mange' : 'flâne';
  } else { vers = choisir(e, POSTES[p.dept ?? 'nav']); act = 'travaille'; }
  partir(e, p, vers, act);
  p.prochainChoix = e.t + entre(e, 25, 80) * 60;
}

export function vivre(e: Etat, dt: number) {
  const h = dt / H;
  e.vaisseau.stocks.nourriture = Math.max(0, e.vaisseau.stocks.nourriture - h / 24);
  for (const p of e.personnes) {
    if (!p.vivant) continue;
    const dort = p.activite === 'dort' && p.chemin.length === 0;
    p.fatigue = borner(p.fatigue + (dort ? -h / 7 : h / 19));
    if (p.id === 0) continue;
    const cible = 0.6 + p.confiance * 0.15 - (e.vaisseau.rationnement ? 0.12 : 0) - e.vaisseau.airVicie * 0.4 - (e.vaisseau.stocks.nourriture < 4 ? 0.25 : 0);
    p.moral = borner(p.moral + Math.sign(cible - p.moral) * Math.min(Math.abs(cible - p.moral), h * 0.02));
    p.zele = Math.max(0, (p.zele ?? 0) - h * 0.05);
    const arrive = avancerPersonne(p, dt, p.combinaison ? 0.75 : 1);
    if (p.activite === 'détenu' || p.activite === 'alité' || p.ordre !== undefined || p.travail !== undefined) continue;
    if (arrive && e.t >= p.prochainChoix) choisirDestination(e, p);
  }
}
