import { Il, acc, de, il, pct } from '../contenu/langue';
import { chance, choisir, entier, entre, melanger } from './alea';
import { H, confiance, equipage, lien, nom, noter, officier, personne, rapporter } from './outils';
import { partir } from './vie';
import type { Affaire, Dept, Etat, Personne, Trace } from './types';

type VarianteEau = 'detournement' | 'faute' | 'panne' | 'purge';
export const VARIANTES_EAU: VarianteEau[] = ['detournement', 'faute', 'panne', 'purge'];

/** L'ouverture : deux officiers se contredisent sur l'eau. Quatre vérités possibles. */
export function creerAffaireEau(e: Etat, forcee?: VarianteEau) {
  const variante = forcee ?? choisir(e, VARIANTES_EAU);
  const ing = officier(e, 'ing'), med = officier(e, 'med');
  const affiche = entier(e, 79, 87), reel = entier(e, 57, 65);
  const suspectsPurge = (['nav', 'arm', 'ren', 'sec'] as Dept[]).map((d) => officier(e, d));
  const coupablePurge = choisir(e, suspectsPurge);
  const matelots = (d: Dept) => equipage(e).filter((p) => p.dept === d && !p.officier);

  const malades = melanger(e, equipage(e).filter((p) => !p.officier && p.dept !== 'med')).slice(0, 3);
  for (const m of malades) { m.sante = entre(e, 0.55, 0.7); m.malade = true; m.lieu = 'infirmerie'; m.x = m.cibleX = entre(e, 1, 13); m.chemin = []; m.activite = 'alité'; }

  e.vaisseau.stocks.eau = variante === 'faute' ? affiche : reel;
  const traces: Trace[] = [];
  const t0 = e.t;
  let fait = 0;
  let vraie = '';
  const purge = (p: Personne) => `purge_${p.dept}`;
  const toutesPurges = suspectsPurge.map(purge);
  let texteIng = '', texteMed = '';
  let mensongeIng: number | undefined, mensongeMed: number | undefined;

  if (variante === 'detournement') {
    vraie = 'ing';
    const temoin = choisir(e, matelots('ing'));
    ing.secret = "détourne l'eau du bord";
    const raison = noter(e, `${nom(ing)} a de la famille dans un habitat qui manque d'eau.`, { secret: true, acteurs: [ing.id], t: t0 - 400 * H });
    fait = noter(e, `${nom(ing)} détourne l'eau du bord vers une citerne cachée dans le hangar.`, { causes: [raison], secret: true, grave: true, acteurs: [ing.id, temoin.id], t: t0 - 16 * H });
    mensongeIng = noter(e, `${nom(ing)} règle le compteur sur ${pct(affiche)} pour masquer la perte.`, { causes: [fait], secret: true, acteurs: [ing.id], t: t0 - 15 * H });
    e.vaisseau.jaugeEau = { type: 'figée', valeur: affiche };
    e.fluxEau = { taux: 1.2, cause: fait };
    traces.push(
      { id: 'citerne', genre: 'lieu', lieu: 'hangar', designe: ['ing', ...toutesPurges], texte: "Derrière les combinaisons, une citerne souple pleine d'eau. Elle n'est sur aucun inventaire." },
      { id: 'scelle', genre: 'lieu', lieu: 'reservoir', designe: ['ing', ...toutesPurges], texte: 'Le scellé du compteur a été coupé puis recollé. Quelqu\'un a choisi le chiffre affiché.' },
      { id: 'temoin', genre: 'temoin', temoin: temoin.id, designe: ['ing'], texte: `« Cette nuit, ${nom(ing)} m'a fait tirer un tuyau jusqu'au hangar. ${Il(ing)} m'a dit de ne pas le noter. »` },
      { id: 'portes', genre: 'capteur', designe: ['ing'], texte: `Registre des portes : ${nom(ing)} est ${acc(ing, 'entré', 'entrée')} au hangar trois fois cette nuit, sans ordre de travail.` },
    );
  } else if (variante === 'faute') {
    vraie = 'med';
    const temoin = choisir(e, matelots('med'));
    med.secret = "a donné un lot d'antibiotiques périmé et le cache";
    fait = noter(e, `${nom(med)} a soigné trois personnes avec un lot périmé. Leur état empire.`, { secret: true, grave: true, acteurs: [med.id, ...malades.map((m) => m.id)], t: t0 - 20 * H });
    mensongeMed = noter(e, `Par peur, ${nom(med)} accuse l'eau du bord.`, { causes: [fait], secret: true, acteurs: [med.id], t: t0 - H });
    e.malades = { nombre: 3, taux: 0.05, cause: fait };
    traces.push(
      { id: 'registre', genre: 'lieu', lieu: 'infirmerie', designe: ['med'], texte: "Trois lignes grattées dans le registre des doses. Dans la poubelle, des flacons d'antibiotique périmés." },
      { id: 'temoin', genre: 'temoin', temoin: temoin.id, designe: ['med'], texte: `« ${nom(med)} a changé le traitement en pleine nuit, puis m'a demandé de répondre que c'était l'eau. »` },
      { id: 'analyse', genre: 'capteur', designe: ['med'], texte: "Analyse de l'eau : conforme. Consommation des dernières 24 heures : normale." },
    );
  } else if (variante === 'panne') {
    vraie = 'panne';
    const temoin = choisir(e, equipage(e).filter((p) => !p.officier && p.activite !== 'alité' && p.dept !== 'med'));
    const gel = noter(e, `Le tartre bloque l'aiguille du compteur d'eau sur ${pct(affiche)}.`, { secret: true, t: t0 - 26 * H });
    fait = noter(e, "Une gaine fendue derrière la serre laisse fuir l'eau dans l'isolant.", { secret: true, grave: true, t: t0 - 22 * H });
    noter(e, `${nom(ing)} fait confiance au compteur et ne voit rien.`, { causes: [gel, fait], secret: true, acteurs: [ing.id], t: t0 - 7 * H });
    e.vaisseau.jaugeEau = { type: 'figée', valeur: affiche };
    e.fluxEau = { taux: 1.1, cause: fait };
    traces.push(
      { id: 'aiguille', genre: 'lieu', lieu: 'reservoir', designe: ['panne'], texte: "L'aiguille du compteur est prise dans le tartre. Le scellé est d'origine : personne n'y a touché." },
      { id: 'cloison', genre: 'lieu', lieu: 'serre', designe: ['panne'], texte: "La cloison est trempée derrière les bacs. L'eau s'infiltre dans l'isolant, goutte à goutte." },
      { id: 'temoin', genre: 'temoin', temoin: temoin.id, designe: ['panne'], texte: '« Ça goutte dans la cloison, derrière la serre. Je l\'ai signalé deux fois. On m\'a répondu que le compteur était bon. »' },
    );
  } else {
    vraie = purge(coupablePurge);
    const p = coupablePurge;
    const temoin = choisir(e, matelots('ing'));
    p.secret = "a purgé de l'eau pour forcer une escale";
    const raison = noter(e, `${nom(p)} doit une grosse somme et a promis une escale à son créancier.`, { secret: true, acteurs: [p.id], t: t0 - 300 * H });
    fait = noter(e, `${nom(p)} ouvre la purge pendant la nuit pour que le vaisseau manque d'eau et s'arrête.`, { causes: [raison], secret: true, grave: true, acteurs: [p.id], t: t0 - 3.5 * H });
    noter(e, `${nom(ing)} annonce un relevé de la veille, juste au moment où il a été fait.`, { causes: [fait], secret: true, acteurs: [ing.id], t: t0 - 0.2 * H });
    e.fluxEau = { taux: 1.8, cause: fait };
    traces.push(
      { id: 'vanne', genre: 'lieu', lieu: 'regulation', designe: toutesPurges, texte: 'Marques fraîches sur la vanne de purge. On l\'a ouverte à la main, sans la refermer complètement.' },
      { id: 'portes', genre: 'capteur', designe: [purge(p)], texte: `Registre des portes : ${nom(p)} est ${acc(p, 'entré', 'entrée')} en régulation à 02:12, hors service.` },
      { id: 'temoin', genre: 'temoin', temoin: temoin.id, designe: [purge(p)], texte: `« J'ai croisé ${nom(p)} qui sortait de la régulation, vers deux heures. ${Il(p)} avait les manches trempées. »` },
    );
  }

  if (vraie !== 'med' && chance(e, 0.6)) {
    traces.push({ id: 'rature', genre: 'lieu', lieu: 'infirmerie', designe: ['med'], texte: 'Une rature dans le registre des doses, corrigée et paraphée. Sans doute rien.' });
  }
  if (vraie !== 'ing' && chance(e, 0.5)) {
    traces.push({ id: 'inventaire', genre: 'lieu', lieu: 'magasin', designe: ['ing'], texte: "Deux raccords manquent à l'inventaire de l'ingénierie. La sortie n'est pas signée." });
  }

  texteIng = variante === 'purge'
    ? `« Le réservoir est à ${pct(affiche)}. C'est mon relevé d'hier soir. Votre médecin cherche une excuse. »`
    : `« Le réservoir est à ${pct(affiche)}, le compteur est formel. Votre médecin cherche une excuse. »`;
  texteMed = `« Trois malades cette nuit, et l'eau coule à peine au pont 6. Il en reste ${pct(reel - 2)}, pas plus. On vous ment. »`;

  const a: Affaire = {
    id: 'eau', titre: "L'eau du bord", ouverteLe: e.t, fait, vraie, traces, erreurs: 0,
    question: `${nom(ing)} et ${nom(med)} ne peuvent pas avoir raison tous les deux.`,
    hypotheses: [
      { id: 'ing', quoi: "détourne l'eau", qui: ing.id },
      { id: 'med', quoi: "invente la pénurie", qui: med.id },
      { id: 'panne', quoi: 'Personne ne ment : le compteur est en panne et une conduite fuit' },
      ...suspectsPurge.map((p) => ({ id: purge(p), quoi: "a purgé de l'eau en secret", qui: p.id })),
    ],
  };
  e.affaires.push(a);
  rapporter(e, { t: e.t - 600, tObs: variante === 'purge' ? t0 - 7.7 * H : t0 - 0.5 * H, sujet: 'eau', valeur: affiche, auteur: ing.id, fondement: 'capteur', texte: texteIng, mensonge: mensongeIng, important: true });
  rapporter(e, { t: e.t - 120, tObs: t0 - 0.5 * H, sujet: 'eau', valeur: reel - 2, auteur: med.id, fondement: 'ouï-dire', texte: texteMed, mensonge: mensongeMed, important: true });
}

export const affaire = (e: Etat, id: string) => {
  const a = e.affaires.find((x) => x.id === id);
  if (!a) throw new Error(`Affaire inconnue : ${id}`);
  return a;
};

export function trouver(e: Etat, a: Affaire, t: Trace, via: number) {
  if (t.trouvee !== undefined) return false;
  t.trouvee = e.t; t.via = via;
  noter(e, `Indice relevé : ${t.texte}`, { causes: [a.fait] });
  return true;
}

export type Sort = 'retourner' | 'couvrir' | 'blamer' | 'relever' | 'cellule';

/** Le capitaine signe sa conclusion au journal. Sa signature a des effets, qu'il ait raison ou non. */
export function conclure(e: Etat, a: Affaire, hypotheseId: string): string {
  const h = a.hypotheses.find((x) => x.id === hypotheseId);
  if (!h) throw new Error('Hypothèse inconnue');
  const juste = h.id === a.vraie;
  a.conclusion = { hypothese: h.id, t: e.t, juste };
  const accuse = h.qui !== undefined ? personne(e, h.qui) : undefined;
  const f = noter(e, accuse
    ? `Le capitaine signe : ${nom(accuse)} ${h.quoi}. ${juste ? "C'est exact." : "C'est faux."}`
    : `Le capitaine signe : ${h.quoi}. ${juste ? "C'est exact." : "C'est faux."}`,
  { causes: [a.fait], acteurs: accuse ? [accuse.id] : [], grave: !juste, secret: false });

  if (!juste) {
    a.erreurs++;
    if (accuse) {
      confiance(accuse, -0.6);
      for (const p of equipage(e)) if (lien(p, accuse.id) > 0.3) confiance(p, -0.15);
    }
    return accuse
      ? `${nom(accuse)} vous écoute sans un mot, puis demande que son désaccord soit inscrit au journal.`
      : a.id !== 'eau' ? 'Votre conclusion est inscrite au journal.' : "L'ingénierie démonte le compteur et suit les conduites. Résultat attendu dans deux heures.";
  }
  if (a.id === 'eau') resoudreEau(e, a, f);
  if (a.id === 'stimulants') e.vaisseau.ecartMedicaments = 0;
  if (a.id === 'ogives') { e.vaisseau.stocks.missiles -= e.vaisseau.missilesDouteux; e.vaisseau.missilesDouteux = 0; noter(e, 'Les missiles périmés sont mis au rebut.', { causes: [f] }); }
  for (const p of equipage(e)) confiance(p, 0.06);
  return accuse
    ? `${nom(accuse)} pâlit, puis s'assied. ${Il(accuse)} ne conteste pas. Son sort dépend de vous.`
    : a.id !== 'eau' ? 'Votre conclusion est inscrite. Elle est juste.' : "L'ingénierie remplace le compteur et colmate la gaine. Le niveau se stabilise.";
}

function resoudreEau(e: Etat, a: Affaire, cause: number) {
  if (a.vraie === 'ing') {
    e.vaisseau.stocks.eau = Math.min(100, e.vaisseau.stocks.eau + 14);
    noter(e, "La citerne cachée est reversée dans le réservoir.", { causes: [cause] });
  }
  e.fluxEau = { taux: 0, cause: null };
  e.vaisseau.jaugeEau = { type: 'juste' };
  e.malades = { nombre: e.malades.nombre, taux: -0.03, cause };
  rapporter(e, { sujet: 'eau', valeur: e.vaisseau.stocks.eau, auteur: officier(e, 'ing').id, fondement: 'capteur', texte: `Compteur contrôlé : le réservoir est à ${pct(e.vaisseau.stocks.eau)}.`, important: true });
}

/** Le sort réservé à une personne reconnue coupable. Tout le bord regarde. */
export function fixerSort(e: Etat, a: Affaire, sort: Sort): string {
  const h = a.hypotheses.find((x) => x.id === a.conclusion?.hypothese);
  if (!a.conclusion || h?.qui === undefined || a.aveu !== undefined) return '';
  const p = personne(e, h.qui);
  a.aveu = e.t;
  const proches = equipage(e).filter((x) => x !== p && lien(x, p.id) > 0.3);
  const autres = equipage(e).filter((x) => x !== p && !proches.includes(x));
  const effet = (coupable: number, amis: number, reste: number) => {
    confiance(p, coupable);
    for (const x of proches) confiance(x, amis);
    for (const x of autres) confiance(x, reste);
  };
  switch (sort) {
    case 'couvrir':
      effet(0.5, 0.05, 0);
      noter(e, `Le capitaine garde le secret ${de(nom(p))}. ${Il(p)} lui doit beaucoup.`, { causes: [a.fait], acteurs: [p.id], secret: true });
      return `« Je ne l'oublierai pas, capitaine. » Personne d'autre ne sait. Pour l'instant.`;
    case 'retourner':
      if (a.id !== 'taupe') { a.aveu = undefined; return ''; }
      effet(0.15, 0, 0);
      p.tenu = true; e.routeConnue = 'fausse';
      noter(e, `${nom(p)} émet désormais une fausse route, sous la dictée du capitaine.`, { causes: [a.fait], acteurs: [p.id], secret: true });
      return `${Il(p)} tape ce que vous dictez, mot pour mot. Ceux qui nous attendent attendront au mauvais endroit. Peut-être.`;
    case 'blamer':
      effet(-0.1, 0, 0.04);
      noter(e, `${nom(p)} reçoit un blâme au journal et garde son poste.`, { causes: [a.fait], acteurs: [p.id] });
      return `Le blâme est inscrit. ${Il(p)} reprend son poste, sous le regard des autres.`;
    case 'relever': {
      effet(-0.4, -0.1, 0.03);
      p.releve = true;
      const second = p.dept ? officier(e, p.dept) : undefined;
      if (second) second.officier = true;
      noter(e, `${nom(p)} est ${acc(p, 'relevé', 'relevée')} de ses fonctions.${second ? ` ${nom(second)} prend le service.` : ''}`, { causes: [a.fait], acteurs: [p.id] });
      return second ? `${nom(second)} prend le service. ${second.competence < p.competence ? 'Moins de métier, mais les mains propres.' : 'Le service ne devrait pas y perdre.'}` : '';
    }
    case 'cellule': {
      effet(-0.7, -0.25, 0.02);
      p.releve = true; p.activite = 'détenu';
      if (p.dept) officier(e, p.dept).officier = true;
      partir(e, p, 'cellule', 'détenu');
      noter(e, `${nom(p)} est ${acc(p, 'conduit', 'conduite')} en cellule.`, { causes: [a.fait], acteurs: [p.id], grave: true });
      return `Deux gardes l'encadrent jusqu'au pont 7. Dans le puits, on se tait quand ${il(p)} passe.`;
    }
  }
}
