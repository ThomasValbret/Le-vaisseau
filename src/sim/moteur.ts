import { expirer, enDanger, observerMachines, user } from './incidents';
import { capteursVivants, chargesActives, rendement } from './machines';
import { calme, evoluerMilieux, mourir, observerLieux, subir } from './milieu';
import { detecterTravaux, repartir, travailler } from './travaux';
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
  user(e, dt);
  evoluerMilieux(e, dt);
  subir(e, dt);
  if (e.pas % 6 === 0 || !calme(e)) observerLieux(e);
  const actives = chargesActives(e);
  if (e.pas % 6 === 0) { observerMachines(e, (l) => capteursVivants(e, l, actives)); detecterTravaux(e); repartir(e); }
  travailler(e, dt);
  expirer(e);
  rapportsPeriodiques(e);
  dementis(e);
  if (!e.fin && e.pas % 6 === 0 && equipage(e).filter((p) => p.activite !== 'alité').length < 8) {
    const cause = noter(e, "Il ne reste plus assez de monde debout pour tenir le vaisseau. Un appel de détresse part, sans espoir de réponse à temps.", { grave: true, causes: [e.chronique.findLast((f) => f.grave && f.acteurs.length > 0)?.id] });
    e.fin = { type: 'perdu', titre: 'Le vaisseau est perdu', t: e.t, cause };
  }
  if (!e.fin && e.mode === 'quart') finDeQuart(e);
  if (e.conversation && e.conversation.avec > 0 && e.conversation.enPersonne) {
    if (personne(e, e.conversation.avec).lieu !== capitaine(e).lieu) e.conversation.close = true;
  }
}

/** Fin de l'incrément 1 : l'affaire est tranchée depuis une heure, ou le quart est passé. */
function finDeQuart(e: Etat) {
  const a = e.affaires[0];
  const c = a.conclusion;
  const coupable = a.hypotheses.find((h) => h.id === a.vraie)?.qui;
  const calme = e.incidents > 0 && !enDanger(e) && !e.demandes.some((d) => d.reponse === undefined);
  const regle = c?.juste && calme && e.t > c.t + H && (coupable === undefined || a.aveu !== undefined);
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
  if (a.type === 'marche') { if (avancerPersonne(cap, dt, cap.combinaison ? 0.75 : 1)) e.capitaine.activite = undefined; return; }
  a.reste -= dt;
  if (a.reste <= 0) {
    e.capitaine.activite = undefined;
    if (a.type === 'equipe') { cap.combinaison = !cap.combinaison; return; }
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
  const recyclage = rendement(e, 'recycleur_eau') > 0.3 ? 0 : 0.35;
  const frein = e.vaisseau.rationnement ? 0.75 : 1;
  const perte = (base + recyclage + e.fluxEau.taux * frein) * dt / H;
  e.vaisseau.stocks.eau = Math.max(0, e.vaisseau.stocks.eau - perte);
}

function soigner(e: Etat, dt: number) {
  const h = dt / H, actives = chargesActives(e), lits = rendement(e, 'lits', actives);
  for (const p of equipage(e)) {
    if (p.activite !== 'alité') continue;
    if (p.malade) p.sante -= e.malades.taux * h;
    else if (p.lieu !== 'infirmerie') p.sante -= 0.12 * h;
    else if (e.vaisseau.stocks.medicaments > 0) { p.sante += 0.035 * h * (0.4 + lits); e.vaisseau.stocks.medicaments = Math.max(0, e.vaisseau.stocks.medicaments - 0.12 * h); }
    if (p.sante <= 0) mourir(e, p, undefined, (p.malade ? e.malades.cause : undefined) ?? undefined);
    else if (p.sante >= 0.95) { p.sante = 1; p.malade = false; p.activite = 'flâne'; p.prochainChoix = e.t; }
  }
}
