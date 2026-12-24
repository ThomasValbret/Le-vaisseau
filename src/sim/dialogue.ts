import { Il, de, pct } from '../contenu/langue';
import { chance, choisir } from './alea';
import { trouver } from './affaires';
import { capitaine, confiance, equipage, lien, nom, officier, personne, rapporter } from './outils';
import { lieu } from './plan';
import { ecrireValeur, lireJauge, mensongeSur, questionIA } from './rapports';
import { STOCKS, SUJETS } from './sujets';
import { IA_AUTEUR, type Etat, type Personne, type Trace } from './types';

export type Sujet =
  | { type: 'service' } | { type: 'eau' } | { type: 'remarque' } | { type: 'rumeur' } | { type: 'moral' }
  | { type: 'avis'; affaire: string } | { type: 'secret'; mode: 'rassurer' | 'menacer' }
  | { type: 'confronter'; affaire: string; trace: string }
  | { type: 'feliciter' } | { type: 'reprimander' }
  | { type: 'ia_jauge' } | { type: 'ia_acces' };

/** Un signe corporel, visible seulement en personne. Utile, mais pas infaillible. */
const SIGNES = [
  (p: Personne) => `${Il(p)} range ses outils pendant que vous parlez.`,
  (p: Personne) => `${Il(p)} répond un peu trop vite.`,
  (p: Personne) => `${Il(p)} fixe la porte derrière vous.`,
  (p: Personne) => `${Il(p)} se frotte le pouce contre la paume, encore et encore.`,
];

function dire(e: Etat, qui: number, texte: string, ton?: 'signe') {
  e.conversation?.lignes.push({ qui, texte, ton });
}

export function ouvrir(e: Etat, avec: number) {
  if (avec === IA_AUTEUR) {
    e.conversation = { avec, enPersonne: capitaine(e).lieu === 'coeur_ia', lignes: [] };
    dire(e, avec, 'Je vous écoute, capitaine.');
    return;
  }
  const p = personne(e, avec);
  const enPersonne = p.lieu === capitaine(e).lieu;
  e.conversation = { avec, enPersonne, lignes: [] };
  if (p.activite === 'dort' && p.chemin.length === 0) {
    p.activite = 'flâne'; p.prochainChoix = e.t + 1200; p.moral = Math.max(0, p.moral - 0.03);
    dire(e, avec, '« ... Capitaine ? Je dormais. Une minute. »');
  } else if (p.activite === 'détenu') dire(e, avec, p.confiance < -0.3 ? '« Vous venez voir votre œuvre ? »' : '« Capitaine. »');
  else if (p.activite === 'alité') dire(e, avec, '« Capitaine. Ne vous approchez pas trop. »');
  else dire(e, avec, saluer(e, p));
}

function saluer(e: Etat, p: Personne): string {
  if (p.confiance < -0.35) return '« Oui. »';
  if (p.traits.includes('chaleureux')) return choisir(e, ['« Capitaine ! Asseyez-vous donc. »', '« Ah, capitaine. Vous avez mangé ? »']);
  if (p.traits.includes('sec')) return '« Capitaine. »';
  if (p.traits.includes('anxieux')) return '« Capitaine ? Il y a un problème ? »';
  return choisir(e, ['« Capitaine. »', '« Je vous écoute. »', '« Capitaine, à vous. »']);
}

/** Le coupable d'une affaire en cours ment ; les autres disent ce qu'ils croient. */
const coupableDe = (e: Etat, p: Personne, id?: string) =>
  e.affaires.find((a) => (!id || a.id === id) && !a.conclusion?.juste && a.hypotheses.some((h) => h.id === a.vraie && h.qui === p.id));

function signe(e: Etat, p: Personne, ment: boolean) {
  if (!e.conversation?.enPersonne) return;
  if (chance(e, ment ? 0.75 : p.traits.includes('anxieux') ? 0.3 : 0.06)) dire(e, p.id, choisir(e, SIGNES)(p), 'signe');
}

const QUESTIONS: Record<Sujet['type'], string> = {
  service: "Où en est votre service ?", eau: "Que se passe-t-il avec l'eau ?",
  remarque: 'Avez-vous remarqué quelque chose, cette nuit ?', rumeur: 'Que dit-on à bord ?',
  moral: 'Et vous, comment tenez-vous ?', confronter: 'Expliquez-moi ceci.',
  avis: 'Qui a fait cela, à votre avis ?', secret: 'Je sais ce que vous cachez.',
  feliciter: 'Bon travail. Je le noterai.', reprimander: "J'attends mieux de vous.",
  ia_jauge: "Quel est le niveau d'eau ?", ia_acces: 'Montre-moi les registres de la nuit.',
};

export function repondre(e: Etat, s: Sujet) {
  const c = e.conversation;
  if (!c || c.close) return;
  dire(e, 0, QUESTIONS[s.type]);
  if (c.avec === IA_AUTEUR) {
    if (s.type === 'ia_jauge') dire(e, IA_AUTEUR, questionIA(e, 'jauge'));
    if (s.type === 'ia_acces') dire(e, IA_AUTEUR, questionIA(e, 'acces'));
    return;
  }
  const p = personne(e, c.avec);
  const affaireCoupable = coupableDe(e, p);
  switch (s.type) {
    case 'service': return service(e, p, !!affaireCoupable);
    case 'eau': return eau(e, p, !!coupableDe(e, p, 'eau'));
    case 'avis': return avis(e, p, s.affaire);
    case 'secret': return secret(e, p, s.mode);
    case 'remarque': return remarque(e, p, !!affaireCoupable);
    case 'rumeur': return rumeur(e, p);
    case 'moral': return moral(e, p);
    case 'confronter': return confronter(e, p, s.affaire, s.trace);
    case 'feliciter':
      if (e.t - (p.dernierMot ?? -1e9) < 6 * 3600) return dire(e, p.id, '« Vous me l\'avez déjà dit, capitaine. »');
      p.dernierMot = e.t; confiance(p, 0.08); p.moral = Math.min(1, p.moral + 0.06);
      return dire(e, p.id, p.traits.includes('cynique') ? '« C\'est noté où, exactement ? »' : '« Merci, capitaine. »');
    case 'reprimander':
      if (e.t - (p.dernierMot ?? -1e9) < 6 * 3600) return dire(e, p.id, '« J\'ai compris la première fois. »');
      p.dernierMot = e.t; confiance(p, p.traits.includes('orgueilleux') ? -0.16 : -0.07);
      p.zele = Math.min(1, (p.zele ?? 0) + 0.3);
      return dire(e, p.id, p.traits.includes('orgueilleux') ? '« Bien. » La mâchoire se serre.' : '« Bien, capitaine. Ça ne se reproduira pas. »');
    default: return;
  }
}

function service(e: Etat, p: Personne, ment: boolean) {
  if (!p.officier) {
    dire(e, p.id, p.dept ? `« Voyez avec ${nom(officier(e, p.dept))}, capitaine. Moi, j'exécute. »` : '« Je ne suis pas de service. »');
    return;
  }
  const stocks = STOCKS.filter((s) => SUJETS[s].dept === p.dept);
  if (stocks.length === 0) {
    dire(e, p.id, { nav: '« Nous tenons la route. »', ren: '« Beaucoup de bruit, peu de signal. Comme toujours. »', sec: "« Pas de bagarre cette nuit. L'ambiance est lourde. »" }[p.dept as string] ?? '« Rien de neuf. »');
    return signe(e, p, ment);
  }
  for (const s of stocks) {
    const v = Math.round(lireJauge(e, s));
    rapporter(e, { sujet: s, valeur: v, auteur: p.id, fondement: 'capteur', texte: `${SUJETS[s].nom} : ${ecrireValeur(s, v)}.`, mensonge: mensongeSur(e, s, p.id) });
  }
  dire(e, p.id, `« ${stocks.map((s) => `${SUJETS[s].nom} : ${ecrireValeur(s, lireJauge(e, s))}`).join('. ')}. »`);
  signe(e, p, ment);
}

function eau(e: Etat, p: Personne, ment: boolean) {
  const a = e.affaires.find((x) => x.id === 'eau');
  if (!a) return dire(e, p.id, '« Rien à en dire. »');
  if (a.conclusion?.juste) return dire(e, p.id, "« C'est réglé, non ? Je dormirai mieux. »");
  const ing = a.hypotheses[0].qui, med = a.hypotheses[1].qui;
  if (p.id === ing) {
    const j = pct(lireJauge(e, 'eau'));
    dire(e, p.id, ment ? `« ${j} au compteur. Vous voulez que je le démonte pour faire plaisir au médecin ? »`
      : a.vraie === 'panne' ? `« Le compteur dit ${j}. Je n'ai pas plongé la sonde moi-même, je l'avoue. »`
      : a.vraie === 'med' ? `« ${j}, et ça ne bouge pas. Allez plonger la sonde au pont 8, vous verrez. »`
      : `« Attendez... Le compteur dit ${j} maintenant. Hier soir c'était bien plus. Ce n'est pas normal. »`);
  } else if (p.id === med) {
    dire(e, p.id, ment ? '« C\'est l\'eau, je vous l\'ai dit. Inutile de fouiller l\'infirmerie, vous contamineriez tout. »'
      : '« Mes malades sont déshydratés. Je ne lis pas les compteurs, je lis les gens. Allez voir le réservoir. »');
  } else if (ment) dire(e, p.id, "« L'eau ? Voyez l'ingénierie. À votre place, je ferais escale, par prudence. »");
  else if (p.officier) {
    dire(e, p.id, lien(p, ing!) >= lien(p, med!)
      ? `« J'ai tendance à croire ${nom(personne(e, ing!))}. Mais je n'ai rien vu moi-même. »`
      : `« J'ai tendance à croire ${nom(personne(e, med!))}. Mais je n'ai rien vu moi-même. »`);
  } else dire(e, p.id, choisir(e, ['« La douche du pont 6 crachote, c\'est tout ce que je sais. »', "« On n'est pas censés en parler, mais tout le monde en parle. »"]));
  signe(e, p, ment);
}

/** Un avis sur une affaire : le coupable détourne, les autres suivent leurs affinités. */
function avis(e: Etat, p: Personne, id: string) {
  const a = e.affaires.find((x) => x.id === id);
  if (!a) return;
  const suspects = a.hypotheses.filter((h) => h.qui !== undefined && h.qui !== p.id && personne(e, h.qui).vivant).map((h) => personne(e, h.qui!));
  const ment = !!coupableDe(e, p, id);
  const moins = suspects.sort((x, y) => lien(p, x.id) - lien(p, y.id))[0];
  if (!moins) dire(e, p.id, '« Pas moi, en tout cas. »');
  else if (ment) dire(e, p.id, `« Je n'accuse personne. Mais ${nom(moins)} pose beaucoup de questions, ces temps-ci. »`);
  else if (lien(p, moins.id) < -0.15) dire(e, p.id, `« Si je devais parier : ${nom(moins)}. Nous ne nous aimons pas, alors méfiez-vous de mon avis. »`);
  else dire(e, p.id, "« Je ne sais pas, et je n'aime pas les listes de noms. Cherchez des preuves. »");
  signe(e, p, ment);
}

/** Dire à quelqu'un qu'on connaît son secret : un lien, ou une laisse. */
function secret(e: Etat, p: Personne, mode: 'rassurer' | 'menacer') {
  if (!e.secretsConnus[p.id] || p.secretAborde) return dire(e, p.id, '« Nous en avons déjà parlé. »');
  p.secretAborde = true;
  if (mode === 'rassurer') {
    confiance(p, 0.3);
    dire(e, 0, 'Cela reste entre nous.');
    dire(e, p.id, "Un long souffle. « Merci. Je ne sais pas ce que j'aurais fait à votre place. »");
    if (coupableDe(e, p) && p.confiance > 0.35) { p.tenu = true; dire(e, p.id, "« Alors j'arrête. Tout. Dès ce soir. »"); }
  } else {
    confiance(p, -0.35); p.tenu = true;
    dire(e, 0, 'Vous allez faire ce que je dis. Sinon, tout le bord saura.');
    dire(e, p.id, '« Je vois. » La porte se referme très doucement.');
  }
}

/** Un témoin parle s'il fait confiance, en personne, et sans oreille gênante. */
function remarque(e: Etat, p: Personne, ment: boolean) {
  for (const a of e.affaires) {
    if (a.conclusion?.juste) continue;
    const tr = a.traces.find((t) => t.genre === 'temoin' && t.temoin === p.id && t.trouvee === undefined);
    if (!tr) continue;
    if (!e.conversation!.enPersonne) return dire(e, p.id, '« ... Pas par interphone, capitaine. »');
    const gene = equipage(e).find((x) => x.lieu === p.lieu && x !== p && (x.officier || lien(p, x.id) < -0.3));
    if (gene) return dire(e, p.id, `Regard vers ${nom(gene)}. « Pas ici, capitaine. »`);
    if (p.confiance < -0.3) return dire(e, p.id, '« Si je parle, qui me protège ? La dernière fois, personne. »', undefined);
    trouver(e, a, tr, p.id);
    rapporter(e, { sujet: `affaire.${a.id}`, valeur: null, auteur: p.id, fondement: 'vu', texte: tr.texte, important: true });
    return dire(e, p.id, tr.texte);
  }
  dire(e, p.id, ment ? '« Rien. Une nuit calme. »' : choisir(e, ['« Non, rien. »', '« J\'ai dormi comme une pierre. »', '« Rien qui vaille votre temps, capitaine. »']));
  signe(e, p, ment);
}

/** Les rumeurs orientent : un nom de témoin ou un lieu, jamais la solution. */
function rumeur(e: Etat, p: Personne) {
  if (p.confiance < -0.4) return dire(e, p.id, '« On dit que vous posez beaucoup de questions. »');
  for (const a of e.affaires) {
    if (a.conclusion?.juste) continue;
    const restantes = a.traces.filter((t) => t.trouvee === undefined);
    const tr = restantes.length && chance(e, 0.65) ? choisir(e, restantes) : undefined;
    if (!tr) continue;
    if (tr.genre === 'temoin' && tr.temoin !== p.id) {
      const w = personne(e, tr.temoin!);
      return dire(e, p.id, `« ${nom(w)} ne dort plus. ${Il(w)} a vu quelque chose, à mon avis. »`);
    }
    if (tr.genre === 'lieu') return dire(e, p.id, `« Il y a eu du passage cette nuit, côté ${lieu(tr.lieu!).nom}. Allez savoir. »`);
    if (tr.genre === 'capteur') return dire(e, p.id, "« Demandez à l'IA qui était où cette nuit. Elle, elle ne dort pas. »");
  }
  const autre = choisir(e, equipage(e).filter((x) => x !== p));
  const v = lien(p, autre.id);
  dire(e, p.id, v > 0.3 ? `« ${nom(autre)} ? Quelqu'un de bien. On peut compter dessus. »`
    : v < -0.2 ? `« Méfiez-vous ${de(nom(autre))}. ${Il(autre)} raconte ce qui l'arrange. »`
    : choisir(e, ['« Que la traversée sera longue. »', '« Que les vivres sont meilleurs que l\'an dernier. »', '« Que vous signez trop vite, ou trop lentement. Ça dépend des tables. »']));
}

function moral(e: Etat, p: Personne) {
  const t = p.fatigue > 0.75 ? '« Je tiens debout par habitude. »'
    : p.moral < 0.35 ? '« Honnêtement ? J\'ai connu de meilleurs bords. »'
    : p.sante < 0.7 ? '« Ça tourne un peu. Je vais me rasseoir. »'
    : p.moral > 0.7 ? '« Bien, capitaine. Vraiment. »' : '« Ça va. On fait aller. »';
  dire(e, p.id, t);
  if (e.t - (p.dernierEgard ?? -1e9) > 8 * 3600) { p.dernierEgard = e.t; confiance(p, 0.04); p.moral = Math.min(1, p.moral + 0.03); }
  if (e.conversation?.enPersonne) {
    dire(e, p.id, p.confiance > 0.4 ? `${Il(p)} soutient votre regard, sans gêne.` : p.confiance < -0.2 ? `${Il(p)} garde ses distances.` : `${Il(p)} reste sur sa réserve.`, 'signe');
  }
}

function confronter(e: Etat, p: Personne, aid: string, tid: string) {
  const a = e.affaires.find((x) => x.id === aid);
  const tr = a?.traces.find((x) => x.id === tid);
  if (!a || !tr || tr.trouvee === undefined) return;
  dire(e, 0, tr.texte);
  const h = a.hypotheses.find((x) => x.qui === p.id);
  const coupable = h?.id === a.vraie;
  if (!coupable) {
    if (h && tr.designe.includes(h.id)) {
      confiance(p, -0.08);
      dire(e, p.id, p.traits.includes('orgueilleux') ? "« Vous m'accusez ? Faites-le par écrit, alors. »" : "« Je comprends que ça ait l'air mauvais. Ce n'est pas moi. »");
      return signe(e, p, false);
    }
    return dire(e, p.id, '« Je ne sais pas quoi vous dire. Ça ne me concerne pas. »');
  }
  const preuves = a.traces.filter((x) => x.trouvee !== undefined && x.designe.includes(a.vraie)).length;
  const force = preuves * 0.35 + Math.max(0, p.confiance) * 0.4 + (e.conversation!.enPersonne ? 0.15 : 0) - (p.traits.includes('orgueilleux') ? 0.15 : 0);
  if (tr.designe.includes(a.vraie) && force >= 0.65) {
    dire(e, p.id, `Long silence. « D'accord. C'est moi. ${a.id === 'eau' ? AVEUX[a.vraie === 'ing' ? 'ing' : a.vraie === 'med' ? 'med' : 'purge'] : a.id === 'taupe' ? AVEUX.taupe : a.id === 'ogives' ? AVEUX.ogives : AVEUX.stimulants} »`);
    const t: Trace = { id: `aveu_${p.id}`, genre: 'temoin', temoin: p.id, designe: [a.vraie], texte: `Aveu de ${nom(p)}, devant vous.` };
    if (!a.traces.some((x) => x.id === t.id)) { a.traces.push(t); trouver(e, a, t, p.id); }
    rapporter(e, { sujet: `affaire.${a.id}`, valeur: null, auteur: p.id, fondement: 'vu', texte: `${nom(p)} avoue.`, important: true });
    return;
  }
  dire(e, p.id, preuves < 2 ? '« Et ça prouve quoi, au juste ? »' : `« Je n'ai rien à ajouter. » ${Il(p)} attend de voir ce que vous avez d'autre.`);
  signe(e, p, true);
}
const AVEUX = {
  taupe: "Ils savent des choses sur moi. J'ai donné la route, rien d'autre. Je me répétais que c'était rien d'autre.",
  ogives: "L'argent était déjà dépensé quand j'ai compris qu'on se battrait peut-être.",
  stimulants: "J'ai commencé pour tenir une garde. Puis la suivante.",
  ing: 'Ma sœur vit là où nous allons. Ils rationnent à deux litres. Je ne pouvais pas arriver les mains vides.',
  med: "Le lot était périmé et je ne l'ai pas vu. Le temps que je comprenne, c'était trop tard pour le dire simplement.",
  purge: "Je dois de l'argent à des gens patients, jusqu'ici. Une escale, c'est tout ce qu'ils demandaient.",
};
