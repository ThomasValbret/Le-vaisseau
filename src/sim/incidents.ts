import { Maj, acc, il } from '../contenu/langue';
import { borner, chance, choisir, entre } from './alea';
import { machine } from './machines';
import { allumer } from './milieu';
import { H, confiance, equipage, lien, nom, noter, officier, personne, rapporter } from './outils';
import { ouvrirTravail } from './travaux';
import type { Demande, Etat, Machine } from './types';

const SIGNES: Record<string, string> = {
  recycleur_air: "Le recycleur d'air vibre et chauffe. Un palier est en train de lâcher.",
  recycleur_eau: "Le recycleur d'eau laisse passer du sel. Une membrane est fendue.",
  pompes: 'Les pompes des radiateurs cavitent. Le caloduc se vide par à-coups.',
  cuisine: 'La cuisine fait sauter ses fusibles. Un câble est à nu derrière les fours.',
  atelier: "Les machines de l'atelier sentent le brûlé. L'isolant est cuit.",
  serre: 'Les lampes de la serre grésillent. Le ballast est en fin de vie.',
  laser: 'La batterie laser garde une charge résiduelle. Un condensateur fuit.',
  lanceurs: 'Les lanceurs forcent sur le chargeur. Un vérin est tordu.',
  coeur: "Le cœur de l'IA surchauffe. Une plaque de refroidissement est encrassée.",
  capteurs: 'Les capteurs perdent le zéro. Un connecteur est oxydé.',
  auxiliaire: 'Le générateur de secours démarre mal. Son carburant est vieux.',
  propulsion: 'Le moteur tremble à mi-régime. Une bobine est désaxée.',
  lits: 'Les lits médicaux affichent des erreurs. Une carte est à changer.',
  reacteur: 'Le réacteur oscille. Une boucle de contrôle est à recaler.',
};

export function demander(e: Etat, d: Omit<Demande, 'id' | 't' | 'echeance'> & { heures: number }): Demande {
  const { heures, ...reste } = d;
  const x: Demande = { ...reste, id: e.demandes.length, t: e.t, echeance: e.t + heures * H };
  e.demandes.push(x);
  return x;
}

export function user(e: Etat, dt: number) {
  const h = dt / H;
  for (const k of e.vaisseau.machines) {
    k.etat = borner(k.etat - h * (k.etat < 0.5 ? 0.055 : 0.004));
    if (k.etat < 0.5 && !k.prevenue) prevenir(e, k);
    if (k.etat < 0.33 && k.etat > 0.15 && chance(e, h * 0.9)) lacher(e, k);
  }
  if (e.t >= e.prochainIncident) {
    e.prochainIncident = e.t + entre(e, 5, 8) * H;
    if (chance(e, 0.3) && e.incidents > 0) humeur(e); else fragiliser(e);
  }
}

/** Une pièce s'use : l'avertissement vient toujours avant la catastrophe. */
export function fragiliser(e: Etat, id?: string) {
  const sains = e.vaisseau.machines.filter((k) => k.etat > 0.5 && !['reacteur', 'propulsion', 'auxiliaire'].includes(k.id));
  if (!sains.length && !id) return;
  const k = id ? machine(e, id) : choisir(e, sains);
  k.etat = 0.48;
  k.cause = noter(e, `${k.nom} : une pièce arrive en fin de vie.`, { secret: true });
  prevenir(e, k);
}

function prevenir(e: Etat, k: Machine) {
  k.prevenue = true;
  e.incidents++;
  const ing = officier(e, 'ing');
  demander(e, {
    de: ing.id, type: 'revision', cible: k.id, heures: 1.8, defaut: 'attendre',
    texte: `« ${SIGNES[k.id]} Je peux réviser tout de suite : trois pièces, deux personnes. Sinon, je ne réponds de rien d'ici quelques heures. »`,
    choix: [{ id: 'reviser', texte: 'Révisez maintenant' }, { id: 'attendre', texte: 'Ça attendra' }],
  });
  e.machinesConnues[k.id] = { t: e.t, etat: k.etat, source: ing.id };
}

function lacher(e: Etat, k: Machine) {
  const d = e.demandes.findLast((x) => x.type === 'revision' && x.cible === k.id);
  const refus = d?.reponse === 'attendre' ? noter(e, `${Maj(k.nom)} : la révision a été repoussée.`, { causes: [k.cause] }) : k.cause;
  k.cause = noter(e, `${k.nom} : la pièce usée lâche et prend feu.`, { causes: [refus], grave: true });
  k.etat = Math.min(k.etat, 0.2);
  allumer(e, k.lieu, 0.3, k.cause);
  // Ceux qui travaillaient à côté prennent la gerbe d'étincelles.
  for (const p of e.personnes) if (p.vivant && p.lieu === k.lieu && chance(e, 0.45)) {
    p.sante -= entre(e, 0.3, 0.85);
    noter(e, `${nom(p)} est ${acc(p, 'brûlé', 'brûlée')} par l'explosion.`, { causes: [k.cause], acteurs: [p.id], grave: true });
  }
}

function humeur(e: Etat) {
  const gens = equipage(e).filter((p) => !p.officier && !['alité', 'détenu'].includes(p.activite));
  if (!gens.length) return;
  const a = gens.find((p) => gens.some((q) => lien(p, q.id) < -0.35));
  if (a && chance(e, 0.6)) {
    const b = gens.find((q) => lien(a, q.id) < -0.35)!;
    demander(e, {
      de: officier(e, 'sec').id, type: 'bagarre', cible: `${a.id}:${b.id}`, heures: 3, defaut: 'rien',
      texte: `« ${nom(a)} et ${nom(b)} se sont battus au mess. ${nom(b)} dit que c'est ${acc(a, 'lui', 'elle')} qui a commencé. ${nom(a)} dit le contraire. Personne n'a rien vu, bien sûr. »`,
      choix: [{ id: 'a', texte: `Consigner ${nom(a)}` }, { id: 'b', texte: `Consigner ${nom(b)}` }, { id: 'deux', texte: 'Consigner les deux' }, { id: 'parler', texte: 'Je leur parlerai' }],
    });
  } else {
    const p = choisir(e, gens);
    demander(e, {
      de: officier(e, 'med').id, type: 'fete', cible: String(p.id), heures: 4, defaut: 'non',
      texte: `« C'est l'anniversaire ${/^[aeiouy]/i.test(p.prenom) ? "d'" : 'de '}${nom(p)}. L'équipage voudrait un vrai repas. Compter deux jours de vivres. »`,
      choix: [{ id: 'oui', texte: 'Accordé' }, { id: 'non', texte: 'Pas cette fois' }],
    });
  }
}

/** Applique une réponse. Les autres modules ajoutent leurs propres types de demande. */
export const REPONSES: Record<string, (e: Etat, d: Demande, choix: string) => string> = {
  revision(e, d, choix) {
    const k = machine(e, d.cible);
    if (choix !== 'reviser') return `« Bien. Je l'inscris à votre nom. »`;
    ouvrirTravail(e, 'entretenir', k.lieu, k.id, 1);
    return `Révision ouverte : ${k.nom}.`;
  },
  bagarre(e, d, choix) {
    const [a, b] = d.cible.split(':').map((x) => personne(e, Number(x)));
    if (choix === 'parler') { confiance(a, 0.08); confiance(b, 0.08); a.relations[b.id] = (a.relations[b.id] ?? 0) + 0.25; b.relations[a.id] = (b.relations[a.id] ?? 0) + 0.25; return 'Vous les recevez ensemble. Ils se serrent la main, mollement.'; }
    if (choix === 'rien') { for (const p of equipage(e)) p.moral = Math.max(0, p.moral - 0.02); return ''; }
    for (const [p, puni] of [[a, choix !== 'b'], [b, choix !== 'a']] as const) {
      if (puni) { confiance(p, choix === 'deux' ? -0.08 : -0.18); p.moral = Math.max(0, p.moral - 0.1); } else confiance(p, 0.05);
    }
    return choix === 'deux' ? 'Consignés tous les deux. Au moins, ils sont d\'accord sur vous.' : 'La consigne est affichée. Une moitié du mess approuve.';
  },
  fete(e, d, choix) {
    const p = personne(e, Number(d.cible));
    if (choix !== 'oui') { p.moral = Math.max(0, p.moral - 0.06); return ''; }
    e.vaisseau.stocks.nourriture = Math.max(0, e.vaisseau.stocks.nourriture - 2);
    for (const q of equipage(e)) q.moral = Math.min(1, q.moral + 0.07);
    confiance(p, 0.15);
    return `On chante faux au mess. ${nom(p)} garde le sourire toute la journée, ${il(p)} vous a gardé une part.`;
  },
};

export function repondreDemande(e: Etat, d: Demande, choix: string): string {
  d.reponse = choix;
  const f = REPONSES[d.type];
  if (!f) throw new Error(`Demande sans effet : ${d.type}`);
  return f(e, d, choix);
}

export function expirer(e: Etat) {
  for (const d of e.demandes) if (d.reponse === undefined && e.t >= d.echeance) {
    repondreDemande(e, d, d.defaut);
    noter(e, `Le capitaine n'a pas répondu à ${nom(personne(e, d.de))} à temps.`, { acteurs: [d.de] });
  }
}

/** L'état des machines n'est connu que si leurs capteurs parlent. */
export function observerMachines(e: Etat, vivants: (l: string) => boolean) {
  for (const k of e.vaisseau.machines) {
    if (!vivants(k.lieu)) continue;
    const avant = e.machinesConnues[k.id];
    e.machinesConnues[k.id] = { t: e.t, etat: k.etat, source: -1 };
    if (avant && avant.etat > 0.15 && k.etat <= 0.15) {
      rapporter(e, { sujet: `machine.${k.id}`, valeur: null, auteur: -1, fondement: 'capteur', texte: `${k.nom} : arrêt complet.`, important: true });
    }
  }
}
export const enDanger = (e: Etat) => Object.values(e.vaisseau.milieux).some((m) => m.feu > 0.03 || m.breche > 0);
