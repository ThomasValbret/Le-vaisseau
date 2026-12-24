import { duree } from '../contenu/langue';
import { affaire, conclure, fixerSort, type Sort } from './affaires';
import { ouvrir, repondre, type Sujet } from './dialogue';
import { avancer } from './moteur';
import { capitaine, confiance, equipage, nom, noter, officier, personne, rapporter } from './outils';
import { lieu } from './plan';
import { SUJETS, STOCKS } from './sujets';
import { IA_AUTEUR, type Etat, type LieuId } from './types';
import { partir } from './vie';

export type Commande =
  | { type: 'aller'; lieu: LieuId }
  | { type: 'inspecter' }
  | { type: 'arreter' }
  | { type: 'parler'; avec: number }
  | { type: 'dire'; sujet: Sujet }
  | { type: 'raccrocher' }
  | { type: 'envoyer'; qui: number; lieu: LieuId }
  | { type: 'convoquer'; qui: number }
  | { type: 'rationner'; oui: boolean }
  | { type: 'conclure'; affaire: string; hypothese: string }
  | { type: 'sort'; affaire: string; choix: Sort };

export interface Resultat { ok: boolean; message?: string }
const non = (message: string): Resultat => ({ ok: false, message });
const oui = (message?: string): Resultat => ({ ok: true, message });

export const DUREE_INSPECTION = 12 * 60;

export function executer(e: Etat, c: Commande): Resultat {
  if (e.fin) return non('La partie est terminée.');
  const cap = capitaine(e);
  switch (c.type) {
    case 'aller': {
      e.conversation = undefined;
      if (!partir(e, cap, c.lieu, 'marche')) return non('Aucun passage ouvert vers ce lieu.');
      e.capitaine.activite = { type: 'marche' };
      return oui();
    }
    case 'arreter':
      e.capitaine.activite = undefined; cap.chemin = cap.montee > 0 ? cap.chemin.slice(0, 1) : []; cap.cibleX = cap.x;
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
      if (p.ordre !== undefined) return non(`${nom(p)} a déjà un ordre en cours.`);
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
    case 'conclure': return oui(conclure(e, affaire(e, c.affaire), c.hypothese));
    case 'sort': return oui(fixerSort(e, affaire(e, c.affaire), c.choix));
  }
}
