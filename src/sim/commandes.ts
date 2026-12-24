import { duree } from '../contenu/langue';
import { affaire, conclure, fixerSort, type Sort } from './affaires';
import { ouvrir, repondre, type Sujet } from './dialogue';
import { avancer } from './moteur';
import { capitaine, confiance, equipage, nom, noter, officier, personne, rapporter } from './outils';
import { repondreDemande } from './incidents';
import { NOM_CHARGE, capteursVivants } from './machines';
import { cle, dangereux, milieu, viderAir } from './milieu';
import { lieu, voisins } from './plan';
import { DUREE_COMBI, equipeDe, liberer, ouvrirTravail } from './travaux';
import { SUJETS, STOCKS } from './sujets';
import { IA_AUTEUR, type Charge, type Etat, type LieuId } from './types';
import { partir } from './vie';

export type Commande =
  | { type: 'aller'; lieu: LieuId }
  | { type: 'inspecter' }
  | { type: 'arreter' }
  | { type: 'parler'; avec: number }
  | { type: 'dire'; sujet: Sujet }
  | { type: 'raccrocher' }
  | { type: 'envoyer'; qui: number; lieu: LieuId }
  | { type: 'enqueter'; par: number; cible: number }
  | { type: 'liberer'; qui: number }
  | { type: 'convoquer'; qui: number }
  | { type: 'rationner'; oui: boolean }
  | { type: 'conclure'; affaire: string; hypothese: string }
  | { type: 'sceller'; lieu: LieuId; oui: boolean }
  | { type: 'vider'; lieu: LieuId }
  | { type: 'equiper' }
  | { type: 'aider'; travail: number }
  | { type: 'priorite'; travail: number; priorite: 0 | 1 | 2 }
  | { type: 'annuler'; travail: number }
  | { type: 'fabriquer' }
  | { type: 'delester'; charge: Charge; oui: boolean }
  | { type: 'repondre'; demande: number; choix: string }
  | { type: 'sort'; affaire: string; choix: Sort };

export interface Resultat { ok: boolean; message?: string }
const non = (message: string): Resultat => ({ ok: false, message });
const oui = (message?: string): Resultat => ({ ok: true, message });

/** Portes et volets se commandent par le réseau de données, ou sur place. */
const joignable = (e: Etat, l: LieuId) => capteursVivants(e, l) || capitaine(e).lieu === l || voisins(l).includes(capitaine(e).lieu);

export const DUREE_INSPECTION = 12 * 60;

export function executer(e: Etat, c: Commande): Resultat {
  if (e.fin) return non('La partie est terminée.');
  const cap = capitaine(e);
  switch (c.type) {
    case 'aller': {
      e.conversation = undefined; cap.travail = undefined;
      if (!partir(e, cap, c.lieu, 'marche')) return non('Aucun passage ouvert vers ce lieu.');
      e.capitaine.activite = { type: 'marche' };
      return oui();
    }
    case 'arreter':
      e.capitaine.activite = undefined; cap.travail = undefined; cap.chemin = cap.montee > 0 ? cap.chemin.slice(0, 1) : []; cap.cibleX = cap.x;
      return oui();
    case 'inspecter': {
      if (cap.chemin.length) return non('Vous êtes en chemin.');
      if (lieu(cap.lieu).puits) return non("Rien à inspecter dans le puits.");
      e.capitaine.activite = { type: 'inspecte', lieu: cap.lieu, reste: DUREE_INSPECTION, total: DUREE_INSPECTION };
      return oui(`Inspection : ${duree(DUREE_INSPECTION)}.`);
    }
    case 'parler': {
      if (c.avec !== IA_AUTEUR) {
        const p = personne(e, c.avec);
        if (!p || c.avec === 0 || !p.vivant) return non('Personne ne répond.');
      }
      ouvrir(e, c.avec);
      return oui();
    }
    case 'dire': {
      if (!e.conversation) return non('Vous ne parlez à personne.');
      repondre(e, c.sujet);
      avancer(e, 6); // Une question, une réponse : une minute.
      return oui();
    }
    case 'raccrocher': e.conversation = undefined; return oui();
    case 'envoyer': {
      const p = personne(e, c.qui);
      if (!p || p.id === 0 || !p.vivant || p.activite === 'alité' || p.activite === 'détenu') return non('Cette personne ne peut pas y aller.');
      if (p.ordre !== undefined || p.travail !== undefined) return non(`${nom(p)} a déjà un ordre en cours.`);
      if (!partir(e, p, c.lieu, 'ordre')) return non('Aucun passage ouvert vers ce lieu.');
      const o = { id: e.ordres.length, type: 'verifier' as const, cible: c.lieu, executant: p.id, donneLe: e.t, reste: 15 * 60, fini: false };
      e.ordres.push(o); p.ordre = o.id;
      const s = STOCKS.find((x) => SUJETS[x].lieu === c.lieu);
      if (s) {
        const chef = officier(e, SUJETS[s].dept);
        if (chef.id !== p.id && chef.dept !== p.dept) {
          confiance(chef, -0.05);
          rapporter(e, { sujet: `personne.${chef.id}`, valeur: null, auteur: chef.id, fondement: 'ouï-dire', texte: `« J'apprends que vous faites contrôler mon service par ${nom(p)}. Vous auriez pu me le dire. »` });
        }
      }
      return oui(`${nom(p)} se met en route.`);
    }
    case 'enqueter': {
      const par = personne(e, c.par), cible = personne(e, c.cible);
      if (!par || !cible || par.id === 0 || cible.id === 0 || !par.vivant || !['ren', 'sec'].includes(par.dept ?? '')) return non('Seuls le renseignement et la sécurité savent enquêter.');
      if (['alité', 'détenu'].includes(par.activite) || par.ordre !== undefined || par.travail !== undefined) return non(`${nom(par)} n'est pas disponible.`);
      const l = par.dept === 'ren' ? 'renseignement' : 'securite';
      if (!partir(e, par, l, 'ordre')) return non('Aucun passage ouvert.');
      e.ordres.push({ id: e.ordres.length, type: 'enqueter', cible: l, personne: cible.id, executant: par.id, donneLe: e.t, reste: 2.5 * 3600, fini: false });
      par.ordre = e.ordres.length - 1;
      return oui(`${nom(par)} se renseigne sur ${nom(cible)}. Deux à trois heures.`);
    }
    case 'liberer': {
      const p = personne(e, c.qui);
      if (p?.activite !== 'détenu') return non("Cette personne n'est pas détenue.");
      p.activite = 'flâne'; p.prochainChoix = e.t; confiance(p, 0.2);
      noter(e, `${nom(p)} sort de cellule sur ordre du capitaine.`, { acteurs: [p.id] });
      return oui(`${nom(p)} est libre.`);
    }
    case 'convoquer': {
      const p = personne(e, c.qui);
      if (!p || p.id === 0 || !p.vivant || p.activite === 'alité' || p.activite === 'détenu') return non('Cette personne ne peut pas venir.');
      if (cap.chemin.length || lieu(cap.lieu).puits) return non('Arrêtez-vous quelque part avant de convoquer quelqu\'un.');
      if (!partir(e, p, cap.lieu, 'ordre')) return non('Aucun passage ouvert.');
      p.prochainChoix = e.t + 40 * 60;
      return oui(`${nom(p)} vient vous voir.`);
    }
    case 'rationner':
      if (e.vaisseau.rationnement === c.oui) return oui();
      e.vaisseau.rationnement = c.oui;
      noter(e, c.oui ? "Le capitaine rationne l'eau." : "Le capitaine lève le rationnement de l'eau.");
      if (c.oui) for (const p of equipage(e)) p.moral = Math.max(0, p.moral - 0.06);
      return oui(c.oui ? 'Rationnement affiché au mess. On grogne.' : 'Rationnement levé.');
    case 'sceller': {
      if (!joignable(e, c.lieu)) return non('Les portes ne répondent pas à distance : la ligne de données est coupée. Il faut y être.');
      const cles = voisins(c.lieu).map((v) => cle(c.lieu, v));
      e.vaisseau.scelles = c.oui ? [...new Set([...e.vaisseau.scelles, ...cles])] : e.vaisseau.scelles.filter((x) => !cles.includes(x));
      if (c.oui) {
        for (const p of e.personnes) {
          const etapes = [p.lieu, ...p.chemin];
          if (p.montee === 0 && etapes.some((l, i) => i > 0 && cles.includes(cle(etapes[i - 1], l)))) { p.chemin = []; p.cibleX = p.x; p.prochainChoix = e.t; }
        }
        noter(e, `Le capitaine fait sceller les portes : ${lieu(c.lieu).nom}.`);
      }
      return oui(c.oui ? `Portes scellées : ${lieu(c.lieu).nom}.` : `Portes rouvertes : ${lieu(c.lieu).nom}.`);
    }
    case 'vider': {
      if (lieu(c.lieu).puits) return non('Le puits ne donne pas sur l\'extérieur.');
      if (!joignable(e, c.lieu)) return non('Le volet ne répond pas à distance : la ligne de données est coupée.');
      const dedans = equipage(e).filter((p) => p.lieu === c.lieu && !p.combinaison);
      const cause = viderAir(e, c.lieu);
      for (const p of dedans) p.sante = Math.min(p.sante, 0.45);
      if (dedans.length) { noter(e, `${dedans.map(nom).join(', ')} ${dedans.length > 1 ? 'étaient' : 'était'} à l'intérieur.`, { causes: [cause], acteurs: dedans.map((p) => p.id), grave: true }); for (const p of equipage(e)) confiance(p, -0.1 * dedans.length); }
      return oui(`Volet ouvert : ${lieu(c.lieu).nom} se vide.`);
    }
    case 'equiper':
      if (cap.chemin.length) return non('Vous êtes en chemin.');
      e.capitaine.activite = { type: 'equipe', reste: DUREE_COMBI, total: DUREE_COMBI };
      return oui();
    case 'aider': {
      const t = e.travaux.find((x) => x.id === c.travail);
      if (!t || t.lieu !== cap.lieu) return non('Vous n\'êtes pas sur place.');
      if (!cap.combinaison && dangereux(milieu(e, t.lieu))) return non('Sans combinaison, vous n\'y survivrez pas longtemps.');
      if (cap.travail === t.id) return oui();
      cap.travail = t.id;
      for (const p of equipeDe(e, t)) if (p.id !== 0) { confiance(p, 0.05); p.moral = Math.min(1, p.moral + 0.05); }
      noter(e, `Le capitaine prête main-forte (${lieu(t.lieu).nom}).`, { acteurs: [0] });
      return oui('Vous prêtez main-forte. On vous fait de la place.');
    }
    case 'priorite': { const t = e.travaux.find((x) => x.id === c.travail); if (t) t.priorite = c.priorite; return oui(); }
    case 'annuler': { const t = e.travaux.find((x) => x.id === c.travail); if (t) liberer(e, t); return oui(); }
    case 'fabriquer': ouvrirTravail(e, 'fabriquer', 'atelier', 'pieces'); return oui("Commande passée à l'atelier : six pièces, contre six de métal.");
    case 'delester':
      e.vaisseau.delestage = c.oui ? [...new Set([...e.vaisseau.delestage, c.charge])] : e.vaisseau.delestage.filter((x) => x !== c.charge);
      return oui(`${NOM_CHARGE[c.charge]} : ${c.oui ? 'courant coupé' : 'courant rétabli'}.`);
    case 'repondre': {
      const d = e.demandes.find((x) => x.id === c.demande);
      if (!d || d.reponse !== undefined || !d.choix.some((x) => x.id === c.choix)) return non('Cette question ne se pose plus.');
      return oui(repondreDemande(e, d, c.choix));
    }
    case 'conclure': return oui(conclure(e, affaire(e, c.affaire), c.hypothese));
    case 'sort': return oui(fixerSort(e, affaire(e, c.affaire), c.choix));
  }
}
