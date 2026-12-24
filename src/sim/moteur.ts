import { entre } from './alea';
import { demanderFaveur, gronder, poursuivreDesseins, rappelerPromesses, rendreEnquete } from './desseins';
import { expirer, observerMachines, user } from './incidents';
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
  poursuivreDesseins(e);
  rappelerPromesses(e);
  if (e.pas % 60 === 0) gronder(e);
  if (e.t >= e.prochaineFaveur) { e.prochaineFaveur = e.t + entre(e, 8, 12) * H; demanderFaveur(e); }
  rapportsPeriodiques(e);
  dementis(e);
  if (!e.fin && e.pas % 6 === 0 && equipage(e).filter((p) => p.activite !== 'alité').length < 8) {
    const cause = noter(e, "Il ne reste plus assez de monde debout pour tenir le vaisseau. Un appel de détresse part, sans espoir de réponse à temps.", { grave: true, causes: [e.chronique.findLast((f) => f.grave && f.acteurs.length > 0)?.id] });
    e.fin = { type: 'perdu', titre: 'Le vaisseau est perdu', t: e.t, cause };
  }
  if (!e.fin && e.mode === 'journee') finDeJournee(e);
  if (e.conversation && e.conversation.avec > 0 && e.conversation.enPersonne) {
    if (personne(e, e.conversation.avec).lieu !== capitaine(e).lieu) e.conversation.close = true;
  }
}

/** Bilan d'un jour et d'une nuit : ce que le capitaine a compris, et ce qui lui a échappé. */
function finDeJournee(e: Etat) {
  if (e.t < T0 + 30 * H) return;
  const justes = e.affaires.filter((a) => a.conclusion?.juste).length;
  const morts = e.personnes.filter((p) => !p.vivant).length, erreurs = e.affaires.reduce((n, a) => n + a.erreurs, 0);
  const cause = noter(e, `Un jour et une nuit. Affaires comprises : ${justes} sur ${e.affaires.length}, dont certaines que vous n'avez peut-être jamais vues. ${erreurs ? `Conclusions fausses signées de votre nom : ${erreurs}. ` : ''}${morts ? `Morts à bord : ${morts}.` : 'Tout le monde est vivant.'}`);
  e.fin = { type: 'journee', titre: justes === e.affaires.length ? 'Rien ne vous a échappé' : justes ? 'Vous avez vu clair, en partie' : 'Le doute reste', t: e.t, cause };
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
    if (o.type === 'enqueter') rendreEnquete(e, p, personne(e, o.personne!)); else compteRendu(e, p.id, o.cible);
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
