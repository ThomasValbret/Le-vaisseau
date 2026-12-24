import { avancerPersonne } from './plan';
import { H, capitaine, equipage, noter, personne } from './outils';
import { compteRendu, dementis, inspecter, rapportsPeriodiques } from './rapports';
import { vivre } from './vie';
import { T0 } from './generation';
import type { Etat } from './types';

/** Secondes simulées par pas. */
export const DT = 10;

export function avancer(e: Etat, pas = 1) {
  for (let i = 0; i < pas && !e.fin; i++) unPas(e);
}

function unPas(e: Etat) {
  const dt = DT;
  e.t += dt; e.pas++;
  bougerCapitaine(e, dt);
  vivre(e, dt);
  executerOrdres(e, dt);
  ecoulerEau(e, dt);
  soigner(e, dt);
  rapportsPeriodiques(e);
  dementis(e);
  if (e.mode === 'quart') finDeQuart(e);
  if (e.conversation && e.conversation.avec > 0 && e.conversation.enPersonne) {
    if (personne(e, e.conversation.avec).lieu !== capitaine(e).lieu) e.conversation.close = true;
  }
}

/** Fin de l'incrément 1 : l'affaire est tranchée depuis une heure, ou le quart est passé. */
function finDeQuart(e: Etat) {
  const a = e.affaires[0];
  const c = a.conclusion;
  const coupable = a.hypotheses.find((h) => h.id === a.vraie)?.qui;
  const regle = c?.juste && e.t > c.t + H && (coupable === undefined || a.aveu !== undefined);
  if (!regle && e.t < T0 + 15 * H) return;
  const morts = e.personnes.filter((p) => !p.vivant).length;
  const cause = noter(e, regle
    ? `Vous avez compris l'affaire${a.erreurs ? `, après ${a.erreurs} conclusion${a.erreurs > 1 ? 's fausses' : ' fausse'} signée${a.erreurs > 1 ? 's' : ''} de votre nom` : ' du premier coup'}. ${morts ? `${morts} mort${morts > 1 ? 's' : ''} à bord.` : 'Tout le monde est vivant.'}`
    : `Le quart s'achève sans que vous sachiez ce qui s'est passé. ${morts ? `${morts} mort${morts > 1 ? 's' : ''} à bord.` : ''}`, { causes: [a.fait] });
  e.fin = { type: regle ? 'resolue' : 'ignorée', titre: regle ? 'Affaire classée' : 'Le doute reste', t: e.t, cause };
}

function bougerCapitaine(e: Etat, dt: number) {
  const cap = capitaine(e), a = e.capitaine.activite;
  if (!a) return;
  if (a.type === 'marche') { if (avancerPersonne(cap, dt)) e.capitaine.activite = undefined; return; }
  a.reste -= dt;
  if (a.reste <= 0) {
    e.capitaine.activite = undefined;
    const r = inspecter(e, a.lieu, 0);
    e.derniereInspection = { lieu: a.lieu, t: e.t, textes: r.textes };
  }
}

function executerOrdres(e: Etat, dt: number) {
  for (const o of e.ordres) {
    if (o.fini) continue;
    const p = personne(e, o.executant);
    if (!p.vivant) { o.fini = true; continue; }
    if (p.lieu !== o.cible || p.chemin.length) continue;
    o.reste -= dt * (0.7 + 0.6 * p.competence);
    if (o.reste > 0) continue;
    o.fini = true; p.ordre = undefined; p.prochainChoix = e.t;
    compteRendu(e, p.id, o.cible);
  }
}

function ecoulerEau(e: Etat, dt: number) {
  const base = e.vaisseau.rationnement ? 0.03 : 0.12;
  const frein = e.vaisseau.rationnement ? 0.75 : 1;
  const perte = (base + e.fluxEau.taux * frein) * dt / H;
  e.vaisseau.stocks.eau = Math.max(0, e.vaisseau.stocks.eau - perte);
}

function soigner(e: Etat, dt: number) {
  for (const p of equipage(e)) {
    if (p.activite !== 'alité') continue;
    p.sante = Math.min(1, p.sante - e.malades.taux * dt / H);
    if (p.sante <= 0) {
      p.vivant = false; p.sante = 0;
      noter(e, `${p.prenom} ${p.nom} meurt à l'infirmerie.`, { causes: [e.malades.cause], acteurs: [p.id], grave: true });
      for (const q of equipage(e)) q.moral = Math.max(0, q.moral - 0.08);
      e.rapports.push({ id: e.rapports.length, t: e.t, tObs: e.t, sujet: `personne.${p.id}`, valeur: 0, texte: `${p.prenom} ${p.nom} est mort${p.g === 'f' ? 'e' : ''} à l'infirmerie.`, auteur: e.personnes.findIndex((x) => x.officier && x.dept === 'med'), fondement: 'vu', important: true });
    } else if (p.sante >= 0.95) { p.activite = 'flâne'; p.prochainChoix = e.t; }
  }
}
