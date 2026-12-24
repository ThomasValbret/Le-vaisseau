import { Il, acc, de, il } from '../contenu/langue';
import { NOM_DEPT } from '../contenu/noms';
import { borner, chance, choisir, entre, melanger } from './alea';
import { trouver } from './affaires';
import { REPONSES, demander } from './incidents';
import { H, capitaine, confiance, equipage, lien, nom, noter, officier, personne, rapporter } from './outils';
import { lieu } from './plan';
import { IA_AUTEUR, type Affaire, type Dept, type Etat, type Personne, type Trace } from './types';

/** Chaque officier porte un secret. La plupart sont humains, pas coupables. */
const SECRETS: ((p: Personne, ami: Personne) => string)[] = [
  (p) => `a falsifié son brevet, il y a longtemps. ${Il(p)} a tout appris sur le tas`,
  () => `a quitté un vaisseau en perdition avant l'ordre d'évacuer. Deux personnes y sont restées`,
  (_, a) => `partage la couchette ${de(nom(a))} et le cache, parce que le règlement l'interdit`,
  (_, a) => `doit une année de solde à ${nom(a)}`,
  () => `prend des stimulants pour tenir son quart`,
  () => `a vendu une copie de journal de bord, une fois, à un courtier`,
  () => `écrit chaque soir à un enfant qui ne répond plus`,
];
const MOTIFS = [
  "un courtier détient l'enregistrement qui ruinerait sa famille",
  'on lui a promis un commandement en échange de notre route',
  "son frère est otage, et personne ne l'a jamais su à bord",
  "la mission lui paraît injuste : ces preuves condamneront les mauvaises personnes",
];
const PIECES_DEPT: Record<Dept, string> = {
  nav: 'un gyromètre de la passerelle', ing: "des colliers de l'atelier", arm: 'un détonateur désarmé',
  ren: 'une clé de chiffrement', med: 'une batterie de défibrillateur', sec: 'un émetteur de garde',
};

export function semerDesseins(e: Etat) {
  const chefs = e.personnes.filter((p) => p.officier);
  const eau = e.affaires.find((a) => a.id === 'eau');
  const coupableEau = eau?.hypotheses.find((h) => h.id === eau.vraie)?.qui;
  const taupe = choisir(e, chefs.filter((p) => p.id !== coupableEau));
  creerAffaireTaupe(e, taupe, chefs);
  const secrets = melanger(e, SECRETS);
  chefs.forEach((p, i) => {
    if (p.id === taupe.id || p.id === coupableEau) return;
    p.secret = secrets[i](p, choisir(e, equipage(e).filter((q) => q !== p && !q.officier)));
  });
  const mineur = chance(e, 0.5) && taupe.dept !== 'arm' ? 'ogives' : taupe.dept !== 'med' && coupableEau !== officier(e, 'med').id ? 'stimulants' : 'ogives';
  if (mineur === 'ogives' && taupe.dept !== 'arm') creerAffaireOgives(e);
  else if (mineur === 'stimulants') creerAffaireStimulants(e);
}

/** Affaire majeure : quelqu'un transmet notre route. */
function creerAffaireTaupe(e: Etat, x: Personne, chefs: Personne[]) {
  const innocents = chefs.filter((p) => p !== x);
  const badge = choisir(e, innocents);
  const temoin = choisir(e, equipage(e).filter((p) => !p.officier && p.dept !== x.dept && p.activite !== 'alité'));
  const alibi = equipage(e).filter((p) => !p.officier && p !== temoin && p.activite !== 'alité').sort((a, b) => lien(b, badge.id) - lien(a, badge.id))[0];
  const motif = choisir(e, MOTIFS);
  x.secret = `transmet notre route : ${motif}`;
  const raison = noter(e, `${nom(x)} a une raison de nous trahir : ${motif}.`, { secret: true, acteurs: [x.id], t: e.t - 60 * H });
  const h = (p: Personne) => `taupe_${p.id}`;
  const traces: Trace[] = [
    { id: 'boitier', genre: 'lieu', lieu: 'detection', designe: [h(x)], texte: `Derrière le panneau d'antenne, un émetteur bricolé. On y reconnaît ${PIECES_DEPT[x.dept!]}.` },
    { id: 'badge', genre: 'capteur', designe: [h(badge)], texte: `Registre des portes : le badge ${de(nom(badge))} a ouvert Détection à 03:40. Un badge se prête, ou se vole.` },
    { id: 'temoin', genre: 'temoin', temoin: temoin.id, designe: [h(x)], texte: `« J'ai vu ${nom(x)} descendre de Détection, au milieu de la nuit. ${Il(x)} m'a dit qu'${il(x)} ne dormait pas. »` },
    { id: 'matelas', genre: 'lieu', lieu: 'q_officiers', designe: [h(x)], texte: `Sous le matelas ${de(nom(x))}, une table de codes recopiée à la main.` },
    { id: 'alibi', genre: 'temoin', temoin: alibi.id, designe: [], texte: `« ${nom(badge)} ? Impossible, nous avons joué aux cartes jusqu'à quatre heures. ${Il(badge)} cherchait son badge, d'ailleurs. »` },
  ];
  const a: Affaire = {
    id: 'taupe', titre: 'Le message de trop', ouverteLe: 0, cachee: true, fait: raison, vraie: h(x), traces, erreurs: 0,
    question: "Quelqu'un a émis de nuit, vers l'extérieur, hors journal.",
    hypotheses: [...chefs.map((p) => ({ id: h(p), quoi: 'transmet notre route', qui: p.id })), { id: 'personne', quoi: "Personne : un défaut de l'antenne" }],
  };
  e.affaires.push(a);
  e.desseins.push({ type: 'taupe', qui: x.id, affaire: a.id, etape: 0, prochain: e.t + entre(e, 6, 8.5) * H });
}

function creerAffaireOgives(e: Etat) {
  const x = officier(e, 'arm');
  const temoin = choisir(e, equipage(e).filter((p) => p.dept === 'arm' && !p.officier));
  const fait = noter(e, `${nom(x)} a accepté huit missiles périmés contre un pot-de-vin, et n'a rien dit.`, { secret: true, grave: true, acteurs: [x.id], t: e.t - 90 * H });
  x.secret = 'a embarqué huit missiles périmés contre de l\'argent';
  e.vaisseau.missilesDouteux = 8;
  const vraie = 'arm';
  e.affaires.push({
    id: 'ogives', titre: 'Les missiles périmés', ouverteLe: 0, cachee: true, fait, vraie, erreurs: 0,
    question: 'Huit missiles ne partiront peut-être pas. Qui le savait ?',
    hypotheses: [{ id: 'arm', quoi: 'le savait et se taisait', qui: x.id }, { id: 'port', quoi: 'Personne à bord : le port nous a trompés' }],
    traces: [
      { id: 'dates', genre: 'lieu', lieu: 'missiles', designe: ['arm', 'port'], texte: 'Huit missiles portent une date grattée puis repeinte. Ils sont périmés.' },
      { id: 'bon', genre: 'lieu', lieu: 'securite', designe: ['arm'], texte: `Dans les bons d'embarquement, ${nom(x)} a signé pour ces huit missiles, avec la mention « contrôlé ».` },
      { id: 'temoin', genre: 'temoin', temoin: temoin.id, designe: ['arm'], texte: `« Au port, ${nom(x)} m'a dit d'arrêter de compter les dates. J'aurais dû vous en parler avant. »` },
    ],
  });
}

function creerAffaireStimulants(e: Etat) {
  const x = officier(e, 'med');
  const temoin = choisir(e, equipage(e).filter((p) => p.dept === 'med' && !p.officier));
  const fait = noter(e, `${nom(x)} puise dans la pharmacie pour tenir debout, et falsifie le compte.`, { secret: true, grave: true, acteurs: [x.id], t: e.t - 200 * H });
  x.secret = 'puise dans la pharmacie et falsifie le compte';
  e.vaisseau.ecartMedicaments = 14; e.vaisseau.stocks.medicaments -= 14;
  e.affaires.push({
    id: 'stimulants', titre: 'La pharmacie fond', ouverteLe: 0, cachee: true, fait, vraie: 'med', erreurs: 0,
    question: 'Les médicaments comptés sur place ne correspondent pas aux rapports.',
    hypotheses: [{ id: 'med', quoi: 'se sert et falsifie le compte', qui: x.id }, { id: 'vol', quoi: "Un vol, par quelqu'un de l'équipage" }],
    traces: [
      { id: 'ampoules', genre: 'lieu', lieu: 'infirmerie', designe: ['med', 'vol'], texte: "L'armoire est à moitié vide. Le registre, lui, est plein." },
      { id: 'casier', genre: 'lieu', lieu: 'q_officiers', designe: ['med'], texte: `Des ampoules vides dans le casier ${de(nom(x))}, soigneusement rangées.` },
      { id: 'temoin', genre: 'temoin', temoin: temoin.id, designe: ['med'], texte: `« ${nom(x)} ne dort plus. ${Il(x)} refait les comptes ${acc(x, 'lui', 'elle')}-même, la nuit. Je n'ai pas osé. »` },
    ],
  });
}

const ouvrirAffaire = (e: Etat, a: Affaire) => { if (a.cachee) { a.cachee = false; a.ouverteLe = e.t; } };

export function poursuivreDesseins(e: Etat) {
  for (const a of e.affaires) if (a.cachee && a.traces.some((t) => t.trouvee !== undefined)) ouvrirAffaire(e, a);
  for (const d of e.desseins) {
    if (e.t < d.prochain) continue;
    const p = personne(e, d.qui), a = e.affaires.find((x) => x.id === d.affaire)!;
    if (!p.vivant || p.activite === 'détenu' || p.activite === 'alité' || a.conclusion?.juste || p.tenu) { d.prochain = Infinity; continue; }
    if (d.etape === 0) emettre(e, p, a); else saboter(e, p, a);
    d.etape++;
    d.prochain = d.etape < 3 ? e.t + entre(e, 6, 9) * H : Infinity;
  }
}

function emettre(e: Etat, p: Personne, a: Affaire) {
  a.fait = noter(e, `${nom(p)} émet notre route vers un vaisseau inconnu.`, { causes: [a.fait], secret: true, grave: true, acteurs: [p.id] });
  e.routeConnue = true;
  ouvrirAffaire(e, a);
  rapporter(e, { sujet: 'affaire.taupe', valeur: null, auteur: IA_AUTEUR, fondement: 'capteur', texte: "Émission brève depuis l'antenne, cette nuit, hors journal. Direction : aucun port connu. Je n'ai pas identifié l'auteur.", important: true });
}

/** Le sabotage laisse une trace de plus, là où il a eu lieu. */
function saboter(e: Etat, p: Personne, a: Affaire) {
  const cibles = e.vaisseau.machines.filter((k) => ['laser', 'lanceurs', 'capteurs', 'pompes', 'coeur'].includes(k.id) && k.etat > 0.3);
  if (!cibles.length) return;
  const k = choisir(e, cibles);
  const f = noter(e, `${nom(p)} sabote : ${k.nom}.`, { causes: [a.fait], secret: true, grave: true, acteurs: [p.id] });
  k.etat = 0.1; k.cause = f; k.prevenue = true;
  const n = a.traces.filter((t) => t.id.startsWith('sabotage')).length;
  a.traces.push({ id: `sabotage${n}`, genre: 'lieu', lieu: k.lieu, designe: [a.vraie], texte: `${k.nom} : ce n'est pas une panne. Le câble a été coupé net, avec l'outillage du service ${NOM_DEPT[p.dept!]}.` });
  rapporter(e, { sujet: `machine.${k.id}`, valeur: null, auteur: officier(e, 'ing').id, fondement: 'vu', texte: `« ${k.nom}, ${lieu(k.lieu).nom} : arrêt net, sans signe avant-coureur. Ça ne ressemble pas à une panne. »`, important: true });
}

/** Une enquête discrète sur une personne, confiée à un officier. */
export function rendreEnquete(e: Etat, par: Personne, cible: Personne) {
  const complice = e.desseins.some((d) => d.qui === par.id) && par.id !== cible.id && chance(e, 0.6);
  if (par.id === cible.id || lien(par, cible.id) > 0.7) {
    rapporter(e, { sujet: `personne.${cible.id}`, valeur: null, auteur: par.id, fondement: 'vu', texte: `Enquête sur ${nom(cible)} : rien. Dossier propre.`, important: true, mensonge: cible.secret ? noter(e, `${nom(par)} protège ${nom(cible)} et enterre l'enquête.`, { secret: true, acteurs: [par.id, cible.id] }) : undefined });
    return;
  }
  if (complice) {
    rapporter(e, { sujet: `personne.${cible.id}`, valeur: null, auteur: par.id, fondement: 'ouï-dire', texte: `Enquête sur ${nom(cible)} : des contacts douteux au dernier port. À votre place, je chercherais de ce côté.`, important: true, mensonge: noter(e, `${nom(par)} charge ${nom(cible)} pour détourner les soupçons.`, { secret: true, acteurs: [par.id, cible.id] }) });
  } else if (cible.secret) {
    e.secretsConnus[cible.id] = cible.secret;
    rapporter(e, { sujet: `personne.${cible.id}`, valeur: null, auteur: par.id, fondement: 'vu', texte: `Enquête sur ${nom(cible)} : ${il(cible)} ${cible.secret}.`, important: true });
    const a = e.affaires.find((x) => !x.conclusion?.juste && x.hypotheses.some((h) => h.id === x.vraie && h.qui === cible.id));
    if (a) {
      const t: Trace = { id: `enquete_${cible.id}`, genre: 'temoin', temoin: par.id, designe: [a.vraie], texte: `Enquête menée par ${nom(par)} : ${nom(cible)} ${cible.secret}.` };
      if (!a.traces.some((x) => x.id === t.id)) { a.traces.push(t); trouver(e, a, t, par.id); }
    }
  } else rapporter(e, { sujet: `personne.${cible.id}`, valeur: null, auteur: par.id, fondement: 'vu', texte: `Enquête sur ${nom(cible)} : rien qui sorte de l'ordinaire.`, important: true });
  if (chance(e, 0.4)) {
    confiance(cible, -0.2);
    rapporter(e, { sujet: `personne.${cible.id}`, valeur: null, auteur: cible.id, fondement: 'ouï-dire', texte: `« On fouille ma vie, capitaine. J'aurais préféré que vous me posiez la question. »` });
  }
}

// ---------------------------------------------------------------- faveurs et promesses

const FAVEURS = [
  { texte: 'Ma mère est mourante. Laissez-moi lui parler par l\'antenne, un quart d\'heure. Oui, cela signale notre position.', oui: 'Le message part. Quelque part, quelqu\'un a pu l\'entendre.', effet: (e: Etat) => { e.routeConnue = true; } },
  { texte: 'Mon équipe est à bout. Donnez-lui une journée pleine de repos.', oui: 'Le service tourne à effectif réduit, mais les visages se détendent.', effet: (e: Etat, p: Personne) => { for (const q of equipage(e)) if (q.dept === p.dept) q.fatigue = Math.max(0, q.fatigue - 0.4); } },
  { texte: 'Mettez huit pièces de côté pour mon service. Je ne veux plus mendier à chaque panne.', oui: 'Huit pièces changent d\'étagère.', effet: (e: Etat) => { e.vaisseau.stocks.pieces = Math.max(0, e.vaisseau.stocks.pieces - 8); } },
];

export function demanderFaveur(e: Etat) {
  const p = choisir(e, equipage(e).filter((q) => q.officier && !q.releve && !['alité', 'détenu'].includes(q.activite)));
  if (!p) return;
  const i = Math.floor(entre(e, 0, FAVEURS.length));
  demander(e, { de: p.id, type: 'faveur', cible: String(i), heures: 4, defaut: 'non', texte: `« ${FAVEURS[i].texte} »`, choix: [{ id: 'oui', texte: 'Accordé' }, { id: 'promesse', texte: 'Plus tard. Vous avez ma parole' }, { id: 'non', texte: 'Non' }] });
}
REPONSES.faveur = (e, d, choix) => {
  const p = personne(e, d.de), f = FAVEURS[Number(d.cible)];
  if (choix === 'oui') { confiance(p, 0.22); f.effet(e, p); noter(e, `Le capitaine accorde une faveur à ${nom(p)}.`, { acteurs: [p.id] }); return f.oui; }
  if (choix === 'promesse') {
    confiance(p, 0.08);
    const fait = noter(e, `Le capitaine donne sa parole à ${nom(p)}.`, { acteurs: [p.id] });
    e.promesses.push({ envers: p.id, faveur: Number(d.cible), t: e.t, echeance: e.t + entre(e, 7, 10) * H, fait });
    return `« Votre parole me suffit, capitaine. »`;
  }
  confiance(p, -0.1); return '« Bien. »';
};
REPONSES.promesse = (e, d, choix) => {
  const p = personne(e, d.de), pr = e.promesses[Number(d.cible)];
  if (choix === 'tenir') { confiance(p, 0.25); FAVEURS[pr.faveur].effet(e, p); noter(e, `Le capitaine tient la parole donnée à ${nom(p)}.`, { causes: [pr.fait], acteurs: [p.id] }); return '« Je savais que vous n\'oublieriez pas. »'; }
  confiance(p, -0.5);
  for (const q of equipage(e)) if (lien(q, p.id) > 0.3) confiance(q, -0.12);
  noter(e, `Le capitaine manque à la parole donnée à ${nom(p)}. Le bord l'apprend.`, { causes: [pr.fait], acteurs: [p.id], grave: true });
  return `${nom(p)} ne répond rien. Au mess, ce soir, on parlera de votre signature.`;
};

export function rappelerPromesses(e: Etat) {
  e.promesses.forEach((pr, i) => {
    if (pr.rappelee || e.t < pr.echeance || !personne(e, pr.envers).vivant) return;
    pr.rappelee = true;
    demander(e, { de: pr.envers, type: 'promesse', cible: String(i), heures: 3, defaut: 'manquer', texte: `« Vous m'aviez donné votre parole, capitaine. ${FAVEURS[pr.faveur].texte} »`, choix: [{ id: 'tenir', texte: 'Je tiens parole' }, { id: 'manquer', texte: 'Pas maintenant' }] });
  });
}

// ---------------------------------------------------------------- mutinerie

const mecontents = (e: Etat) => equipage(e).filter((p) => p.dept && p.confiance < -0.2 && p.activite !== 'alité' && p.activite !== 'détenu');
const fideles = (e: Etat) => equipage(e).filter((p) => p.dept && p.confiance > 0.15 && p.activite !== 'alité' && p.activite !== 'détenu');

export function gronder(e: Etat) {
  const m = e.mutinerie, contre = mecontents(e);
  const meneur = contre.filter((p) => !p.releve).sort((a, b) => (a.confiance - (a.officier ? 0.3 : 0)) - (b.confiance - (b.officier ? 0.3 : 0)))[0];
  if (m.etape === 0) {
    if (contre.length < 9 || !meneur) return;
    const f = noter(e, `${contre.length} personnes ne vous suivent plus. ${nom(meneur)} commence à les réunir.`, { secret: true, acteurs: [meneur.id], grave: true, causes: [e.chronique.findLast((x) => x.grave && !x.secret)?.id] });
    Object.assign(m, { etape: 1, meneur: meneur.id, t: e.t, fait: f });
    const loyal = fideles(e)[0];
    if (loyal) rapporter(e, { sujet: 'mutinerie', valeur: null, auteur: loyal.id, fondement: 'ouï-dire', texte: `« Capitaine, on se réunit aux quartiers bâbord, sans vous. ${nom(meneur)} parle, et on l'écoute. Faites quelque chose. »`, important: true });
    return;
  }
  const chef = personne(e, m.meneur!);
  if (m.etape !== 1) return;
  if (contre.length < 6 || !chef.vivant || chef.activite === 'détenu' || chef.confiance > 0) {
    noter(e, 'La colère retombe. Les réunions cessent.', { causes: [m.fait] }); Object.assign(m, { etape: 0, meneur: undefined }); return;
  }
  if (e.t < m.t + 2.5 * H) return;
  m.etape = 2;
  demander(e, {
    de: chef.id, type: 'ultimatum', cible: '', heures: 1, defaut: 'refuser',
    texte: `« Nous sommes ${contre.length}, capitaine. ${griefs(e)} Donnez-nous une raison de continuer à vous obéir. »`,
    choix: [{ id: 'ceder', texte: 'Céder sur tout' }, { id: 'parler', texte: 'Leur parler, seul, au mess' }, { id: 'arreter', texte: `Faire arrêter ${nom(chef)}` }, { id: 'refuser', texte: 'Refuser' }],
  });
}
function griefs(e: Etat): string {
  const g: string[] = [];
  const morts = e.personnes.filter((p) => !p.vivant).length;
  if (morts) g.push(`${morts} mort${morts > 1 ? 's' : ''} sous vos ordres.`);
  if (e.vaisseau.rationnement) g.push("L'eau rationnée.");
  if (e.personnes.some((p) => p.activite === 'détenu')) g.push('Des nôtres en cellule.');
  if (e.affaires.some((a) => a.erreurs)) g.push('Des accusations fausses, signées de votre main.');
  if (e.chronique.some((f) => /manque à la parole/.test(f.texte))) g.push('Une parole donnée, puis reprise.');
  return g.length ? g.join(' ') : 'Nous ne savons plus où vous nous menez.';
}

REPONSES.ultimatum = (e, d, choix) => {
  const m = e.mutinerie, chef = personne(e, d.de);
  const contre = mecontents(e), pour = fideles(e);
  const apaiser = (v: number, texte: string) => { for (const p of contre) confiance(p, v); Object.assign(m, { etape: 0, meneur: undefined }); noter(e, texte, { causes: [m.fait], acteurs: [chef.id] }); };
  if (choix === 'ceder') {
    e.vaisseau.rationnement = false;
    for (const p of e.personnes) if (p.activite === 'détenu') { p.activite = 'flâne'; p.prochainChoix = e.t; }
    for (const p of pour) confiance(p, -0.12);
    apaiser(0.3, `Le capitaine cède à ${nom(chef)}. Les cellules sont ouvertes, le rationnement levé.`);
    return 'Ils obtiennent tout. Ceux qui vous soutenaient baissent les yeux.';
  }
  if (choix === 'parler') {
    const force = pour.length * 0.045 + capitaine(e).sante * 0.15 + e.personnes.filter((p) => p.vivant && p.moral > 0.5).length * 0.012 + (chance(e, 0.5) ? 0.12 : 0);
    if (force > 0.5) { apaiser(0.35, `Le capitaine parle seul devant les mécontents. ${nom(chef)} finit par s'asseoir.`); return "Une heure debout, sans garde. À la fin, quelqu'un vous tend un café. C'est passé."; }
  }
  if (choix === 'arreter' && officier(e, 'sec').confiance > 0 && officier(e, 'sec').id !== chef.id) {
    chef.releve = true; chef.activite = 'détenu'; chef.lieu = 'cellule'; chef.x = chef.cibleX = 11; chef.chemin = []; chef.montee = 0;
    apaiser(-0.1, `${nom(officier(e, 'sec'))} arrête ${nom(chef)} sans un coup.`);
    return `${nom(officier(e, 'sec'))} vous obéit. ${nom(chef)} est en cellule. La colère, elle, est toujours là.`;
  }
  // Épreuve de force : on compte qui se range de quel côté.
  const rapport = contre.length / Math.max(1, pour.length);
  if (rapport > 1) {
    const cause = noter(e, `${contre.length} mutins contre ${pour.length} fidèles. ${nom(chef)} prend la passerelle. Le capitaine est consigné dans sa cabine.`, { causes: [m.fait], acteurs: [chef.id, 0], grave: true });
    e.fin = { type: 'mutinerie', titre: "Le bord n'est plus à vous", t: e.t, cause };
    return '';
  }
  for (const p of melanger(e, contre).slice(0, 3)) p.sante = borner(p.sante - entre(e, 0.2, 0.6), 0.1);
  chef.activite = 'détenu'; chef.releve = true; chef.lieu = 'cellule'; chef.x = chef.cibleX = 11; chef.chemin = []; chef.montee = 0;
  apaiser(0.05, `Les fidèles du capitaine l'emportent au corps à corps. ${nom(chef)} finit en cellule.`);
  return 'On se bat dans le puits, à mains nues. Vos fidèles tiennent. Personne ne dormira cette nuit.';
};

