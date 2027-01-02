"use strict";
/* La page demande des pas à l'horloge commune. En pause, elle n'en demande plus. */
const $ = id => document.getElementById(id);
const el = (nom, props = {}, ...enfants) => { const e = document.createElement(nom); for (const [k, v] of Object.entries(props)) k in e && !k.startsWith("aria") ? e[k] = v : e.setAttribute(k, v); e.append(...enfants.flat().filter(x => x != null && x !== false)); return e; };
const bouton = (texte, onclick, props = {}) => Array.isArray(texte) ? el("button", {type: "button", onclick, ...props}, texte) : el("button", {type: "button", textContent: texte, onclick, ...props});
const pct = v => Math.round(v / 10) + "\u00a0%", km = v => Math.round(v).toLocaleString("fr") + "\u00a0km";
const duree = s => s == null ? "" : s >= 60 ? `${Math.floor(s / 60)} min ${String(s % 60).padStart(2, "0")}` : `${s} s`;
const barre = v => { const i = el("i"); i.style.width = v / 10 + "%"; return el("span", {className: "barre" + (v < 500 ? " mal" : ""), title: pct(v)}, i); };
const note = v => String(v).replace(".", ",") + "/20";
const ecrit = t => /\S {2,}\S|#{4}|%{3}/.test(t) ? el("pre", {textContent: t}) : el("p", {className: "prose", textContent: t});   // les tableaux gardent leurs colonnes
const table = (tetes, lignes) => el("table", {}, el("tr", {}, tetes.map(t => el("th", {textContent: t}))), lignes);
const ligne = (...cases) => el("tr", {}, cases.map(c => el("td", {}, c ?? "")));
const METIERS = {machines: "#e08a3c", navigation: "#a779c9", transmissions: "#4f8fd0", medecine: "#e9e4d8", securite: "#d2503f", intendance: "#d9c04a", armement: "#ff9579", science: "#74c9b4", piratage: "#ff5c9a", combat: "#c9705c", negociation: "#9fd38a"};
const dire = m => ({medecine: "médecine", securite: "sécurité", negociation: "négociation"})[m] || m;
const calme = matchMedia("(prefers-reduced-motion: reduce)").matches;

let choixCombat = null, etat, empreinte = null, choisi = null, onglet = "commandement", vitesse = 0, derniere = 1, occupe = false, enfonce = false, attente = false, style = "leche";
try { style = localStorage.getItem("vaisseau-style") || style; } catch {}
const gens = {};              // positions affichées
let tactiqueSeule = false, interieurSeul = false;
let etage = 0, etages = 1, planRecu = null, volumesPlan = {}, premierPlan = true, nomsEtages = [];   // les coordonnées de chantier sont [x, y] ou [x, y, étage]
const etageDe = c => c[2] || 0, surEtage = c => etageDe(c) === etage, caseIci = (x, y) => etage ? [x, y, etage] : [x, y];
const VITESSES = [1, 10, 60, 600, 3600, 21600];
const DITES = {1: "Temps réel", 10: "×10", 60: "1 min/s", 600: "10 min/s", 3600: "1 h/s", 21600: "6 h/s"};

/* ---------- Échanges ---------- */
let requete = Promise.resolve();
const fenetreTemps = crypto.randomUUID();
let ticketTemps = null, derniereAvance = null, avanceIncertaine = null, intentionTemps = 0;
const controleTemps = faire => ({type: "controle_temps", faire});
const avanceManuelle = d => d.type === "bataille" && d.action === "avancer"
   || d.type === "ligne" && /^(jours|finir)(\s|$)/i.test(d.ligne.trim());
const cadence = new Cadence();
let priseEnCours = false, avanceRefusee = false, recuAnterieur = false;
// Journal local borné, sans texte des ordres, identités, tickets ou vérités cachées.
const mesuresVol = window.mesuresVol = [];
function mesurer(donnees) {
  mesuresVol.push({reception_ms: performance.timeOrigin + performance.now(), ...donnees});
  if (mesuresVol.length > 200) mesuresVol.shift();
}
// Un événement communiqué n'est pas nécessairement la cause du solde.
// Ne pas en déduire une rencontre inconnue ni republier le récit de l'ordre.
function interruption(e, avant) {
  const recus = e.evenements.filter(x => x.pause).map(x => x.type);
  const question = avant && e.scene?.question && e.scene.question.texte !== avant.scene?.question?.texte;
  const motif = e.perimee ? "périmée" : e.refus || e.avance_refusee ? "refus"
    : e.avance?.restantes ? "avance partielle" : recus.length ? "alerte reçue"
    : question ? "question reçue" : null;
  return {motif, evenements_pause:recus, cause_attestee:e.avance_refusee || (e.avance && e.refus) ? "refus" : null};
}
function prevision(e) {
  if (e.organisation?.arrivee != null) return {source: "DT.position", jour: e.organisation.arrivee};
  if (e.mission) return {source: "échéance mission.duree", jour: e.jour + e.mission.duree - e.mission.jours};
  return {source: "aucune"};
}
// La clé privée du reçu survit au rafraîchissement du seul onglet.
// Elle ne donne aucun droit d'écriture. Ne jamais mémoriser le ticket.
function garderRecu(recu) {
  try {
    if (recu) sessionStorage.setItem("recu-avance", JSON.stringify(recu));
    else sessionStorage.removeItem("recu-avance");
  } catch { /* Stockage local désactivé. La page en cours reste utilisable. */ }
}
async function reprendreEtat() {
  let recu;
  try { recu = JSON.parse(sessionStorage.getItem("recu-avance")); } catch {}
  const headers = recu?.cle ? {"X-Recu-Avance":recu.cle} : {};
  const r = await fetch("/etat", {headers});
  if (!r.ok) throw new Error("État indisponible");
  const e = await r.json();
  try {
    const depart = "quitte-" + e.session_temps;
    avertirOrdres(JSON.parse(sessionStorage.getItem(depart) || sessionStorage.getItem("ordres-" + e.session_temps)));
    sessionStorage.removeItem(depart);
    suivreFile(e.session_temps);
  } catch {}
  if (recu && !e.avance && !e.accueil) {
    if (recu.confirme) recuAnterieur = true;
    else avanceIncertaine = "réponse non retrouvée après actualisation";
  }
  choixCombat = e.choix || null;
  recevoir(e, e.avance ? recu?.suite : null);
  // Une suite terminée n'a plus de solde, même si sa demande en avait un.
  garderRecu(derniereAvance?.restantes ? {...recu, confirme:true} : null);
}
let fileCommandes = 0, enFile = 0, transmis = 0;
// Deux compteurs privés de cette fenêtre, sans argument ni réémission.
// Le serveur peut avoir traité une commande dont la réponse a été perdue.
function suivreFile(session) {
  try {
    if (enFile || transmis) sessionStorage.setItem("ordres-" + session, JSON.stringify({enFile, transmis}));
    else sessionStorage.removeItem("ordres-" + session);
  } catch {}
  $("file-ordres").hidden = !enFile && !transmis;
  $("file-ordres").textContent = [enFile && "En attente · " + enFile,
    transmis && "Envoi en cours · confirmation attendue"].filter(Boolean).join(" · ");
}
// Lors du déchargement, le navigateur peut d'abord rejeter fetch puis
// vider les promesses. Garder la photographie prise avant cette annulation.
function noterDepart() {
  if (!etat || !(enFile || transmis)) return;
  try {
    sessionStorage.setItem("quitte-" + etat.session_temps, JSON.stringify({enFile, transmis}));
  } catch {}
}
addEventListener("beforeunload", noterDepart);
addEventListener("pagehide", noterDepart);
function avertirOrdres(bilan) {
  if (!bilan) return;
  $("incertitude").hidden = false;
  $("ordres-perdus").textContent = [
    bilan.enFile && "Ordres en attente non envoyés · " + bilan.enFile + ".",
    bilan.transmis && "Envoi sans confirmation · vérifiez le résultat à bord avant de renouveler l’ordre."
  ].filter(Boolean).join(" ") + " Aucun renvoi automatique.";
}
$("lu-ordres").onclick = () => { $("incertitude").hidden = true; };
async function envoyer(d, suite, saisie, automatique) {
  const depart = performance.now(), avant = etat.instant, cible = vitesse;
  const recu = d.type === "temps" || avanceManuelle(d) ? {cle:crypto.randomUUID(), suite} : null;
  if (recu) garderRecu(recu);
  const r = await fetch("/commande", {method: "POST", headers: {"Content-Type": "application/json"},
    body: JSON.stringify({...d, recu_avance:recu?.cle, plan: empreinte, revision: etat.revision, session_temps: etat.session_temps, fenetre: fenetreTemps, ticket_temps: ticketTemps})});
  if (!r.ok) throw new Error(`Réponse HTTP ${r.status}`);
  const e = await r.json();
  const fin = performance.now();
  if (automatique && automatique === intentionTemps && e.avance && !e.perimee) {
    cadence.confirmer(e.avance.jouees, fin - depart);
  }
  mesurer({type:d.type, saisie_ms:performance.timeOrigin+saisie.t, vue:saisie.instant,
    file_ms:depart-saisie.t, aller_retour_ms:fin-depart, ...e.mesure, avant, apres:e.instant,
    revision:e.revision, cible, ...e.avance, ...interruption(e, etat), prevision:prevision(e),
    ...(automatique && {debit:automatique === intentionTemps ? cadence.debit(fin) : null, enVolApresArret:automatique !== intentionTemps})});
  ticketTemps = e.ticket_temps;
  if (e.perimee || e.session_temps !== etat.session_temps) {
    // Les clics encore en file visent la même ancienne situation.
    fileCommandes++;
    arreterCadence("changement de contexte");
  }
  recevoir(e, suite);
  if (recu || e.session_temps !== saisie.session) {
    const relisible = e.avance && !e.perimee && e.session_temps === saisie.session && derniereAvance?.restantes;
    garderRecu(relisible ? {...recu, confirme:true} : null);
  }
  return !e.perimee;
}
function demander(d, acquerir = avanceManuelle(d), suite = null, automatique = null) {
  const file = fileCommandes, saisie = {t:performance.now(), instant:etat.instant, session:etat.session_temps};
  const mandat = etat.mandat, mode = etat.mode;
  // Les numéros du port peuvent être réattribués pendant une avance.
  const numero = d.type === "ligne" && /^accepter\s+(\d+)/i.exec(d.ligne.trim())?.[1];
  const offre = e => JSON.stringify([e.jour, e.lieu, e.port?.missions.find(m => m.n === +numero)]);
  const initiale = numero && offre(etat);
  const ordre = !["controle_temps", "temps"].includes(d.type);
  if (ordre) { enFile++; suivreFile(saisie.session); }
  requete = requete.then(async () => {
    let parti = false;
    if (file !== fileCommandes || (ordre && (mandat !== etat.mandat || mode !== etat.mode
        || (numero && initiale !== offre(etat))))) {
      mesurer({type:d.type, motif:"contexte modifié", vue:saisie.instant, apres:etat.instant});
      if (ordre) {
        enFile--; suivreFile(saisie.session);
        $("avis-bord").hidden = false;
        $("avis-bord").textContent = "Ordre non exécuté. La situation a changé, vérifiez votre demande.";
        noter($("avis-bord").textContent, "mal");
      }
      return false;
    }
    occupe = true;
    const attenteServeur = setTimeout(() => {
      $("traitement").textContent = d.type === "temps" ? "Le monde évolue…"
        : d.type === "sauver" ? "Sauvegarde en cours…"
        : d.type === "partie" ? "Préparation de la campagne…" : "Traitement de l’ordre…";
      $("traitement").hidden = false;
    }, 500);
    try {
      if (acquerir && !ticketTemps) {
        await envoyer(controleTemps("prendre"), null, saisie);
        if (!ticketTemps) return false;
      }
      if (suite && suite !== derniereAvance) return false;
      if (ordre) {
        enFile--;
        transmis++;
        parti = true;
        suivreFile(saisie.session);
      }
      return await envoyer(d, suite, saisie, automatique);
    } catch (e) {
      fileCommandes++;
      if (parti) avertirOrdres({transmis:1});
      arreterCadence("réponse inconnue");
      if (d.type === "temps" || avanceManuelle(d)) {
        avanceIncertaine = d.secondes ?? d.n ?? d.ligne;
        afficher();
      }
      $("resume").textContent = "Le serveur ne répond plus.";
      console.error(e);
      return false;
    } finally {
      if (ordre) {
        if (parti) transmis--;
        else enFile--;
        suivreFile(saisie.session);
      }
      clearTimeout(attenteServeur);
      $("traitement").hidden = true;
      occupe = false;
    }
  });
  return requete;
}
const homme = (action, nom, plus = {}) => demander({type: "homme", action, nom, ...plus});
const taper = texte => demander({type: "ligne", ligne: texte});
document.querySelector("#panneau-commandement .saisie").onsubmit = ev => {
  ev.preventDefault();
  const saisie = ev.currentTarget.querySelector("input"), texte = saisie.value.trim();
  if (texte) { saisie.value = ""; saisie.blur(); taper(texte); }
};
const combat = (action, plus = {}) => demander({type: "bataille", action, ...plus});
const forcer = (pupitre, ordre) => combat("forcer", {pupitre, ordre});

function recevoir(e, suite = null) {
  Musique.suivre(e);
  const avant = etat; etat = e; sale = true; if (etages > 1) montrerEtage();
  const changementPartie = avant && avant.session_temps !== e.session_temps;
  if (changementPartie) {
    notes.length = 0;
    recuAnterieur = false;
    $("incertitude").hidden = true;
    choixCombat = null;
    tactiqueSeule = interieurSeul = false;
    onglet = "commandement";
    sectionDemandee = null;
    choisi = null;
    vus.clear();
    derniereAvance = avanceIncertaine = null;
    arreterCadence("changement de partie");
  }
  if (!avant) mesurer({type:"ouverture", ...e.mesure, instant:e.instant,
    revision:e.revision, ...e.avance, ...interruption(e),
    incertitude:avanceIncertaine, recuAnterieur, prevision:prevision(e)});
  if (e.avance && !changementPartie) {
    recuAnterieur = false;
    avanceRefusee = !!(e.refus || e.avance_refusee);
    const jouees = (suite?.jouees || 0) + e.avance.jouees;
    derniereAvance = suite ? {...suite, jouees, restantes: suite.demandees - jouees} : e.avance;
    avanceIncertaine = null;
    if (derniereAvance.restantes || e.refus) arreterCadence("solde ou refus");
  }
  if (e.accueil) {
    derniereAvance = avanceIncertaine = null;
    document.querySelectorAll("[popover]").forEach(d => d.hidePopover?.());
  }
  if (e.accueil || (avant?.capitaine && e.capitaine && avant.capitaine !== e.capitaine)) notes.length = 0;
  if (e.choix) choixCombat = e.choix;
  if (e.plan) volumesPlan = e.volumes_plan || {};
  if (e.plan) { empreinte = e.empreinte; planRecu = e.plan; etages = compterEtages(); if (premierPlan) { premierPlan = false; etage = etageDe(e.gens?.find(g => g.nom === e.capitaine)?.case || [0, 0]); } if (etage >= etages) etage = 0; nomsEtages = rendu.noms = nommerEtages(e.plan); rendu.charger(e.plan, etage); montrerEtage(); const l = e.vitrine === "chantier" ? 1 : 1.5; if (l === 1) rendu.bornes = [0, 0, e.plan.largeur, e.plan.hauteur]; if (rendu.marge !== l || vueDe !== e.vitrine) { rendu.marge = l; vueDe = e.vitrine; if (rendu.T) rendu.toutVoir(); } }
  const avis = e.refus || e.evenements.find(x => x.pause)?.texte;
  $("avis-bord").hidden = !avis || !!e.accueil;
  $("avis-bord").textContent = avis || "";
  if (e.refus && !e.accueil) noter(e.refus, "mal");
  for (const x of e.evenements) if (e.mode === "bord" || x.type !== "bataille") noter(x.texte, x.pause ? "mal" : "");
  if (e.evenements.some(x => x.pause) || e.scene?.question && e.scene.question.texte !== avant?.scene?.question?.texte) arreterCadence("alerte ou question reçue");
  if (e.gens) for (const g of e.gens) { if (!g.case) { delete gens[g.nom]; continue; } metiers[g.nom] = g.specialite; const p = gens[g.nom], revenu = p && p.cache && !g.vu; if (p) p.cache = !!g.vu; if (revenu || p && g.vu) { p.route = []; [p.x, p.y] = g.case; } if (!p) gens[g.nom] = {x: g.case[0], y: g.case[1], route: []}; else { p.but = g.case; if (calme) { p.route = []; [p.x, p.y] = g.case; } else if (!p.route.length && g.trace.length && Math.abs(g.trace[0][0] - p.x) + Math.abs(g.trace[0][1] - p.y) <= 1) p.route = [...g.trace]; } }
  if (e.gens) for (const g of e.gens) { if (!g.case) continue; const p = gens[g.nom], z = etageDe(g.case); if (p.z !== z || z !== etage) { p.route = []; [p.x, p.y] = g.case; p.but = g.case; p.z = z; } }   // on ne marche que sur l'étage montré
  if (e.gens && (!choisi || !e.gens.some(g => g.nom === choisi))) choisi = e.capitaine;
  if (avant?.mode !== e.mode) { if (![avant?.mode, e.mode].every(m => m === "bord" || m === "bataille")) derniere = 1; vus.clear(); $("menu").hidden = true; }
  afficher();
  Musique.afficher();
}
const notes = [];
function noter(texte, classe = "") { const h = etat?.minute != null ? heure(etat.minute) + " " : ""; notes.push([h + texte, classe]); if (notes.length > 120) notes.shift(); }

/* ---------- Étages ---------- */
const SIGNES = [["passerelle", /^(pilotage|commandement)$/], ["habitation", /^(couchette|alcove|cabine|dortoir|cuisine|carre)$/], ["soute", /^soute$/], ["machines", /^reacteur/], ["moteurs", /^moteur/]];
function nommerEtages(plan) {   // le nom d'un étage est ce qu'on y trouve de plus parlant ; un nom ne sert qu'une fois
  const noms = [], pris = new Set(), types = [];
  for (const t of plan.tuiles) (types[t.z || 0] ||= new Set()).add(t.type);
  for (const [nom, motif] of SIGNES) for (let i = types.length - 1; i >= 0; i--) if (!noms[i] && !pris.has(nom) && [...types[i] || []].some(t => motif.test(t))) { noms[i] = nom; pris.add(nom); }
  return noms;
}
const compterEtages = () => Math.max(etat.vitrine === "chantier" && planRecu.etages || 1, ...planRecu.tuiles.map(t => (t.z || 0) + 1));   // au chantier, on montre aussi ceux qui restent à bâtir
function montrerEtage() {
  if (planRecu) etages = Math.max(etage + 1, compterEtages());
  const b = $("etages");
  b.hidden = etages < 2;
  const liste = b.querySelector("span");
  if (liste.children.length !== etages) {
    liste.replaceChildren(...Array.from({length:etages}, (_, i) =>
      bouton("", () => changerEtage(i), {"data-pont": i})));
  }
  for (let i=0; i<etages; i++) {
    const n = (etat?.gens || []).filter(g => g.case && etageDe(g.case) === i).length;
    const touche = liste.children[i];
    const nom = `${i} · ${premiere(nomsEtages[i] || "étage")}${n ? ` (${n})` : ""}`;
    if (touche.textContent !== nom) touche.textContent = nom;
    touche.setAttribute("aria-pressed", i === etage);
    touche.title = n ? `${n} positions connues sur ce pont` : "Afficher ce pont";
  }
}
function changerEtage(n) {
  if (n === etage || n < 0 || n >= etages || !planRecu) return;
  etage = n; pose.coin = pose.sous = null; $("menu").hidden = true; rendu.charger(planRecu, etage); if (etat.vitrine === "chantier") rendu.bornes = [0, 0, planRecu.largeur, planRecu.hauteur]; montrerEtage(); sale = true;
}
document.querySelectorAll("[data-etage]").forEach(b => b.onclick = () => changerEtage(etage + +b.dataset.etage));

/* ---------- Horloge ---------- */
let dernier = 0;
function image(t) {
  animer(Math.min(500, t - dernier), t);
  dernier = t;
  requestAnimationFrame(image);
}
function afficherDebit(t) {
  const sortie = $("debit");
  sortie.hidden = !vitesse;
  if (!vitesse) return;
  const debit = cadence.debit(t).toLocaleString("fr", {maximumFractionDigits:1});
  sortie.textContent = "Cible ×" + vitesse + " · confirmé ×" + debit
    + (cadence.nonEmises >= 1 ? " · débit limité" : "");
  sortie.title = "Secondes jouées par seconde réelle depuis la reprise. "
    + Math.floor(cadence.nonEmises) + " s de cible non émises en saturation.";
}
function horloge() {
  if (!vitesse || !etat || document.hidden) return;
  const t = performance.now();
  const n = cadence.prelever(t, !occupe && !enFile, etat.mode === "bataille" ? 120 : 86400);
  if (n) demander({type:"temps", secondes:n}, false, null, intentionTemps);
  afficherDebit(t);
}
function arreterCadence(motif) {
  const t = performance.now();
  if (vitesse) mesurer({type:"arrêt", motif, cible:vitesse, debit:cadence.debit(t),
    nonEmises:cadence.nonEmises, budget:cadence.budget, instant:etat.instant});
  intentionTemps++;
  priseEnCours = false;
  vitesse = 0;
  cadence.regler(0, t);
}
function regler(v) {
  arreterCadence(v ? "nouvelle allure" : "pause");
  const intention = intentionTemps, session = etat.session_temps;
  if (v) {
    derniere = v;
    priseEnCours = true;
    demander(controleTemps("prendre")).then(ok => {
      if (intention === intentionTemps) priseEnCours = false;
      if (ok && ticketTemps && intention === intentionTemps && session === etat.session_temps && !document.hidden) {
        vitesse = v;
        cadence.regler(v, performance.now());
        vus.delete("temps");
        afficher();
      }
    });
  } else if (ticketTemps) demander(controleTemps("rendre"));
  vus.delete("temps");
  afficher();
}
document.addEventListener("visibilitychange", () => {
  if (document.hidden && etat && !etat.accueil) regler(0);
});
$("avance-reste").onclick = () => {
  if (derniereAvance?.restantes && !avanceRefusee) {
    const taillePas = etat.mode === "bataille" ? 120 : 86400;
    const secondes = Math.min(taillePas, derniereAvance.restantes);
    demander({type: "temps", secondes}, true, derniereAvance);
  }
};
document.addEventListener("keydown", e => {
  if (e.target.closest?.("[data-musique], [data-volume-musique], #agrandir-tactique, [popover], [popovertarget]")) return;
  if (!etat || etat.accueil || /INPUT|SELECT|TEXTAREA/.test(e.target.tagName) || e.ctrlKey || e.metaKey) return;
  if (e.code === "Space") { e.preventDefault(); regler(vitesse || priseEnCours ? 0 : derniere); }
  else if (/^[1-6]$/.test(e.key)) regler(VITESSES[e.key - 1]);
  else if (e.key === "PageUp" || e.key === "PageDown") { e.preventDefault(); changerEtage(etage + (e.key === "PageUp" ? 1 : -1)); }
  else if (e.key === "Escape") { $("menu").hidden = true; if (pose.coin) { pose.coin = null; sale = true; } }
});
// Rien n'est redessiné sous le doigt : un bouton remplacé pendant l'appui perdrait le clic.
addEventListener("pointerdown", () => enfonce = true, true);
for (const n of ["pointerup", "pointercancel"]) addEventListener(n, () => setTimeout(() => { enfonce = false; if (attente) { attente = false; afficher(); } }, 0), true);

/* ---------- Affichage ---------- */
const vus = new Map();
function maj(id, donnees, dessiner) {   // ne touche qu'à ce qui a changé, et jamais au champ que l'on remplit
  const cle = JSON.stringify(donnees), d = $(id); if (vus.get(id) === cle || d.contains(document.activeElement) && /INPUT|SELECT/.test(document.activeElement.tagName)) return;
  const precedent = document.activeElement;
  const actif = d.contains(document.activeElement) ? [...d.querySelectorAll("button")].indexOf(document.activeElement) : -1, y = d.scrollTop;
  const bandeau = id === "panneau" ? [$("bandeau")] : [];
  vus.set(id, cle); d.replaceChildren(...bandeau, ...[dessiner()].flat().filter(x => x != null && x !== false)); d.scrollTop = y;
  if (actif >= 0) {
    const suivant = d.querySelectorAll("button")[actif];
    if (suivant && suivant.textContent === precedent.textContent && suivant.title === precedent.title)
      suivant.focus({preventScroll:true});
  }
}
const heure = m => `${String(Math.floor(m / 60)).padStart(2, "0")} h ${String(m % 60).padStart(2, "0")}`;
function fil(id, lignes) { const d = $(id), p = d.parentElement, bas = p.scrollHeight - p.scrollTop - p.clientHeight < 40; const cle = JSON.stringify(lignes); if (vus.get(id) === cle) return; vus.set(id, cle); d.replaceChildren(...lignes.map(([t, c]) => /\S {2,}\S/.test(t) && t.includes("\n") ? el("pre", {textContent: t}) : el("p", {textContent: t, className: c || ""}))); if (bas) p.scrollTop = p.scrollHeight; }
function afficherAccueil() { Salon.afficherAccueil(); }
function afficher() {
  const avance = derniereAvance, partielle = $("avance-partielle");
  const texteAvance = avanceIncertaine != null ? `Avance sans confirmation (${avanceIncertaine}). Consultez l'heure du serveur avant de la redemander.`
    : recuAnterieur ? "Dernière avance confirmée. Reçu antérieur indisponible pour cette révision."
    : avance ? `${avanceRefusee ? "Refus · " : ""}${avance.demandees} s demandées · ${avance.jouees} s jouées · ${avance.restantes} s restantes` : "";
  afficherDebit(performance.now());
  $("compteur").hidden = (!texteAvance && !vitesse) || !!etat?.accueil;
  partielle.hidden = !texteAvance;
  $("avance-reste").hidden = !avance?.restantes || avanceRefusee || avanceIncertaine != null || !!vitesse;
  if (partielle.textContent !== texteAvance) partielle.textContent = texteAvance;
  if (!etat) return; if (enfonce) { attente = true; return; }
  $("embarquement").hidden = true;
  $("passerelle").hidden = !!etat.accueil;
  const accueil = !!etat.accueil; $("accueil").hidden = !accueil; document.querySelector("header").hidden = accueil;
  if (accueil) { if (vitesse || priseEnCours) arreterCadence("accueil"); for (const id of ["bord", "scene", "combat", "atelier", "systeme", "alentours"]) $(id).hidden = true; return afficherAccueil(); }
  const m = etat.mode, table_ = m === "bord" && ouvert && !!etat.atelier, ciel = m !== "scene" && surCarte && !!etat.carte, pres = m === "bord" && !ciel && surAlentours && !!etat.alentours; $("systeme").hidden = !ciel; $("alentours").hidden = !pres; $("versCarte").hidden = m === "scene"; $("versCarte").textContent = !ciel ? "Carte du système" : m === "bataille" ? "Revenir au combat" : "Revenir à bord"; $("versAlentours").hidden = m !== "bord"; $("versAlentours").textContent = pres ? "Revenir à bord" : "Vue tactique"; $("atelier").hidden = !table_; $("bord").hidden = !(m === "bord" || m === "bataille") || table_ || ciel || pres; $("scene").hidden = m !== "scene"; $("combat").hidden = m !== "bataille" || ciel;
  if (m !== "bataille") tactiqueSeule = interieurSeul = false;
  if (interieurSeul) $("combat").hidden = true;
  const agrandir = $("agrandir-tactique");
  agrandir.hidden = m !== "bataille" || ciel;
  agrandir.textContent = interieurSeul ? "Voir la tactique" : tactiqueSeule ? "Afficher aussi le bord" : "Agrandir la tactique";
  agrandir.setAttribute("aria-pressed", String(tactiqueSeule));
  if (tactiqueSeule) $("bord").hidden = true;
  const interieur = !$("bord").hidden && !etat.vitrine;
  $("vue2d").hidden = $("vue3d").hidden = m === "scene";
  $("vue3d").disabled = !!etat.vitrine || !Object.keys(volumesPlan).length;
  $("vue2d").setAttribute("aria-pressed", interieur && !enVolume);
  $("vue3d").setAttribute("aria-pressed", interieur && enVolume);
  $("versCarte").setAttribute("aria-pressed", ciel);
  $("versAlentours").setAttribute("aria-pressed", pres);
  $("volume").hidden = $("volume-outils").hidden = !interieur || !enVolume;
  $("carte").hidden = interieur && enVolume;
  Pupitre.consoles(m, table_, ciel, pres, tactiqueSeule && !ciel);
  maj("temps", [vitesse], () => [bouton([Pupitre.icone("pause"), "Pause"], () => regler(0), {"aria-pressed": !vitesse, title: "Pause (espace)", "aria-label": "Pause"}), ...VITESSES.map((v, i) => bouton(DITES[v], () => regler(v), {"aria-pressed": vitesse === v, title: `${v} secondes simulées par seconde (touche ${i + 1})`}))]);
  $("sauver").disabled = !etat.sauvegarde_disponible;
  $("style").hidden = ciel || pres || !$("volume").hidden || table_;
  $("legendes").hidden = !interieur || enVolume;
  $("style").textContent = style === "tuiles" ? "Style illustré" : "Style tuiles";
  if ($("accueilBouton")) $("accueilBouton").hidden = accueil;
  if (table_) return afficherAtelier();
  if (m === "bord" || m === "bataille") {
    placerCommandement(ciel ? "cote-systeme" : pres ? "cote-alentours" : "cote-bord");
    afficherBord();
    const reponse = $("reponse-navigation"), texte = etat.console.at(-1) || "";
    reponse.hidden = !(ciel || pres) || !texte;
    if (!reponse.hidden && reponse.textContent !== texte) reponse.textContent = texte;
  }
  if (pres) return afficherAlentours();
  if (ciel) { const b = m === "bataille" ? etat.bataille : null, appel = b ? b.fin ? FINS[b.fin] + "." : b.propositions.length ? "Vos officiers attendent votre accord." : `Un combat est en cours. ${b.adversaire} à ${km(b.distance)}.` : etat.decision?.texte;
    $("carteAlerte").hidden = !appel; maj("carteAlerte", [appel], () => [el("p", {textContent: appel || ""}), bouton(b ? "Revenir au combat" : "Décider", () => basculerCarte(false), {className: "fort"})]); fil("carteFil", b ? b.journal.slice(-40).map(([t, x]) => [`${duree(t)}  ${x}`]) : [...etat.journal.slice(-12).map(t => [t, "doux"]), ...notes.slice(-40)]); return afficherCarte(); }
  if (m === "scene") afficherScene();
  if (!$("combat").hidden) afficherCombat();
}

/* ---------- À bord ---------- */
function placerCommandement(cote) {
  const panneau = $("panneau-commandement"), destination = $(cote);
  if (panneau.parentElement === destination) return;
  const focus = panneau.contains(document.activeElement) ? document.activeElement : null;
  destination.prepend(panneau);
  focus?.focus({preventScroll: true});
}

// Les mêmes rubriques sont disponibles sur les trois cartes.
function rubriques(e) {
  const quai = !e.mission;
  const n = e.occasions.ouvertes.length;
  return [
    [["commandement", "Commandement", 0], ["passerelle", "Passerelle", 0], ["postes", "Postes de combat", 2]],
    [["travail", "Travail et corvées", 2], ["medical", "Santé et formation", 4], ["vie", "Vie à bord et discipline", 1]],
    [["equipage", "Équipage", 1], ["dossier", "Dossier", 6], ["cale", "Magasin", 5], ["port", quai ? "Port" : "Mission", 7]],
    [["rapports", "Rapports", 6], ["cameras", "Caméras", 3], ["radio", "Radio", 3], ["renseignement", "Renseignement", 3]],
    [["monde", "Monde connu", 0], ["occasions", "Occasions" + (n ? " (" + n + ")" : ""), 6],
      ...(quai ? [["vivier", "Recruter", 1], ["flotte", "Vaisseaux", 7], ["chantier", "Chantier", 2]] : [])]
  ];
}
function ongletsDuBord() {
  const groupes = rubriques(etat);
  const actif = groupes.flat().find(([k]) => k === onglet);
  const bandeau = $("bandeau");
  bandeau.hidden = onglet === "commandement";
  bandeau.textContent = actif[1];
  bandeau.classList.toggle("services", actif[2] >= 4);
  bandeau.style.setProperty("--scene", actif[2] % 4);
  return Pupitre.navigation(groupes, onglet);
}
const personne = nom => etat.gens.find(g => g.nom === nom);
// Le panneau peut n'être reconstruit qu'au relâchement du pointeur.
// Mémoriser uniquement le titre à rejoindre, jamais une action à exécuter.
let sectionDemandee = null;
function ouvrirSection(rubrique, id) {
  sectionDemandee = id;
  ouvrirOnglet(rubrique);
}
function rejoindreTitre(id) {
  const cible = $(id);
  cible?.scrollIntoView({block:"start"});
  cible?.focus({preventScroll:true});
}
function commandement() {
  const e = etat, m = e.mission, p = e.port, r = [];
  const ordre = m || p.attend;
  const obstacles = p?.obstacles || [];
  const action = (texte, suite, options = {}) =>
    bouton([texte, Pupitre.icone("fleche")], suite, {className:"fort", ...options});
  const actionsMission = e.decision
    ? [action("Lire les choix", () => {
        if (surCarte || surAlentours) choisirInterieur(enVolume);
        Pupitre.montrerFil(false);
        $("decision").scrollIntoView({block: "nearest"});
        $("decision").querySelector(".choix button:not(:disabled)")?.focus();
      })]
    : m ? [action("Suivre le vol", () => ouvrirOnglet("port"))]
      : [action("Appareiller", () => taper("partir"), {disabled: !e.commandement_disponible || !!obstacles.length}),
        bouton("Préparer le départ", () => ouvrirOnglet("port"))];
  r.push(el("section", {className:"briefing"},
    el("div", {className:"illustration-ordre"},
      el("span", {textContent: e.decision ? "Décision attendue" : ordre.choisie ? "Mission acceptée" : "Ordre de mission"}),
      el("h2", {textContent:ordre.titre})),
    el("div", {className:"trajet"}, m ? m.de : e.lieu, Pupitre.icone("fleche"), ordre.vers,
      el("span",{textContent:m ? m.phase : "À quai"})),
    el("p", {textContent:ordre.ordre || ""}),
    obstacles.length ? el("p", {className:"mal", textContent:obstacles.join(" ")}) : null,
    !e.commandement_disponible && el("p", {className:"mal",textContent:"Commandement indisponible"}),
    el("div",{className:"actions-mission"}, actionsMission),
    !m && !e.decision && boutonOffres(p)));
  if (e.gens.length) {
    r.push(el("div",{className:"titre-role"}, el("h3",{textContent:"Équipage"}),
      bouton(["Voir les dossiers", Pupitre.icone("fleche")], () => ouvrirOnglet("equipage"))),
      el("div", {className:"portraits",role:"group","aria-label":"Ouvrir un dossier"},
        e.gens.map(g => bouton([buste(g, g.nom === e.capitaine, 58),
          el("span", {textContent:g.nom.split(" ")[0]})], () => choisir(g.nom),
          {title:g.nom + " · " + dire(g.specialite), "aria-label":"Dossier de " + g.nom}))));
  }
  r.push(el("div", {className:"actions-commandement"},
    e.commandement_disponible && bouton([Pupitre.icone("ordre"),"Parler et ordonner"], () => rejoindreTitre("ordre-personnel")),
    e.postes && bouton([Pupitre.icone("alerte"),"Postes de combat"], () => ouvrirOnglet("postes"))));
  if (e.commandement_disponible) r.push(el("h3", {id:"ordre-personnel",tabIndex:-1,textContent:"Parler et donner un ordre"}),
    el("p", {className:"doux", textContent:"Un ordre passe avant la routine. Pour réserver une heure ou un quart, ouvrez Travail et corvées."}),
    Organisation.selecteurIndividuel(ordresIndividuels), ...ordreCommun());
  if (e.gravite) r.push(el("p", {textContent: `Pesanteur du moment : ${e.gravite}.`}));
  r.push(...reperesCommandement());
  if (e.bord3d) {
    const b = e.bord3d;
    r.push(el("h3", {textContent: "Bord physique"}),
      el("p", {textContent: `Temps propre ${Math.round(b.temps)} s. Personnes observées : ${Object.keys(b.gens || {}).length}. Feux observés : ${b.feux}.`}),
      el("p", {textContent: b.rapport_machines?.rapport || "Aucun compte rendu des machines reçu."}),
      ...(b.alertes || []).slice(0, 6).map(t => el("p", {className: "mal", textContent: t})));
  }
  if (e.bilan) r.push(el("h3", {textContent: "Bilan de commandement"}),
    el("p", {textContent: `À ${e.bilan.lieu}, jour ${e.bilan.jour}. ${e.bilan.actes} mission${e.bilan.actes > 1 ? "s" : ""} close${e.bilan.actes > 1 ? "s" : ""}. Caisse ${e.bilan.credits.toLocaleString("fr")} crédits. ${e.bilan.equipage} personnes à bord.`}),
    ...(e.bilan.repos.length ? [el("p", {className: "mal", textContent: `Repos signalés dans le dernier rapport médical · ${e.bilan.repos.join(", ")}.`})] : []),
    ...e.bilan.journal.map(t => el("p", {textContent: t})),
    el("p", {className: "doux", textContent: "Ce bilan ne dit que ce que le bord sait. Il ne juge pas vos intentions."}));
  r.push(...carriere());
  r.push(el("h3", {textContent: "Commandes du bord"}), el("div", {className: "ligne"},
    ...[["etat", "État du bord"], ["postes", "Postes"], ["capitaine", "Vous"], ["promotion", "Grade"], ["camp", "Pavillon"], ["besoins", "Besoins"], ["repas", "Repas"], ["gravite", "Pesanteur"], ["vie", "Vie à bord"], ["equipage", "Rôle"], ["technos", "Technologies"], ["port", "Offre du port"], ["contrats", "Contrats"], ["journal", "Journal"]].map(([cmd, nom]) => bouton(nom, () => taper(cmd)))));
  r.push(el("h3", {textContent: "Dernière réponse"}), ecrit(e.console.at(-1) || "Rien encore."));
  r.push(el("p", {className: "doux", textContent: "Les officiers et l'horaire tiennent le courant. Un ordre particulier se donne ici."}));
  return r;
}
const commun = {poste: "", quoi: "rassembler", tache: ""};
function auxPostes() {   // un ordre de la vie du bord : à toute heure, ennemi ou pas
  const p = etat.postes; if (!p) return [];
  return [el("h3", {id: "postes-bord", tabIndex: -1, textContent: "Postes de combat"}), el("p", {textContent: p.tenus ? (p.attendus ? `L'équipage gagne ses postes : ${p.attendus} n'y sont pas encore.` : `Tout le monde est à son poste depuis ${p.depuis} minutes.`) : "L'équipage vit selon l'horaire."}),
    el("div", {className: "ligne"}, bouton(p.tenus ? "Fin des postes de combat" : "Aux postes de combat", () => homme("postes", null, {tenir: !p.tenus}), {className: "fort"}),
      ...Object.entries(p.exercices).map(([k, x]) => bouton(`S'exercer contre ${x.nom}`, () => homme("manoeuvres", null, {contre: k}), {disabled: !!x.refus, title: x.refus || "Même combat, mêmes gens, charges inertes. L'équipage part d'où il est."}))),
    el("p", {className: "doux", textContent: p.tenus ? "Les postes restent tenus jusqu’à votre ordre explicite de rompre ou de relever. Secours, veille médicale et avaries restent actifs." : `Exercice de l'équipage : ${p.pratique} %. Un dormeur met environ ${p.reveil.toLocaleString("fr")} minutes à se mettre en route.` + (p.pour_rien > 1 ? ` ${p.pour_rien} alertes sans personne en vue ces derniers jours : on commence à traîner.` : "")})];
}
function ordreCommun() {   // la voix du capitaine à tout le bord, ou la voie des officiers
  const o = etat.officiers, feu = etat.objets.alarmes.length, choix = {rassembler: "Me rejoindre", ...(Object.keys(etat.taches).length ? {tache: "Faire un travail"} : {}), repos: "Se reposer", ...(commun.poste ? {poste: "Aux postes de combat"} : {}), ...(feu ? {eteindre: "Combattre le feu"} : {})}; if (!choix[commun.quoi]) commun.quoi = "rassembler";
  if (!o.some(x => x.poste === commun.poste)) commun.poste = ""; if (!etat.taches[commun.tache]) commun.tache = Object.keys(etat.taches)[0]; const refaire = () => { vus.delete("panneau"); afficher(); };
  return [el("h3", {id:"ordre-bord",tabIndex:-1,textContent: "Donner un ordre"}), el("div", {className: "ligne"}, liste(commun.poste, {"": "À tout le vaisseau", ...Object.fromEntries(o.map(x => [x.poste, `Par ${x.nom}, ${x.titre.toLowerCase()} (${x.gens})`]))}, v => { commun.poste = v; refaire(); }, "À qui"),
      liste(commun.quoi, choix, v => { commun.quoi = v; refaire(); }, "Ordre"), commun.quoi === "tache" ? liste(commun.tache, etat.taches, v => { commun.tache = v; refaire(); }, "Travail") : null,
      bouton("Ordonner", () => homme("ordonner_a_tous", null, {poste: commun.poste, ordre: {quoi: commun.quoi, ...(commun.quoi === "tache" ? {tache: commun.tache} : {})}}), {className: "fort"})),
    el("p", {className: "doux", textContent: commun.poste ? "Un officier choisit qui envoyer, et laisse dormir ceux qui ne sont pas de quart." : o.length ? "Tout le monde lâche son travail, même ceux qui dorment." : "Aucun officier à bord : vos ordres passent par les liaisons disponibles."})];
}
const demandePiece = (d = {}) => demander({type: "archives", capitaine: etat.capitaine, ...d});
function ouvrirRepere(p, comparer = false) {
  onglet = "rapports";
  demandePiece({service: p.service, a: p.a, b: comparer ? p.b : null});
}
function reperesCommandement() {
  const points = etat.reperes_commandement || [];
  const lignes = [el("h3", {textContent: "Informations à votre disposition"})];
  if (!points.length) lignes.push(el("p", {className: "doux", textContent: "Aucun compte rendu ou constat signalé ici. Cela ne certifie pas l'état du bord."}));
  for (const p of points) {
    lignes.push(el("div", {},
      el("b", {textContent: p.titre}),
      el("p", {className: "doux", textContent: p.source + " · " + p.date}),
      el("p", {textContent: p.texte}),
      p.divergence ? el("p", {textContent: "Rapprochement de vos pièces : " + p.divergence + (p.nombre_divergences > 1 ? ` (${p.nombre_divergences} écarts au total)` : "") + " — autre pièce : " + p.autre_source + ", " + p.autre_date + ". La cause n'est pas établie."}) : null,
      el("div", {className: "ligne"},
        bouton("Lire la pièce", () => ouvrirRepere(p)),
        p.b != null ? bouton("Comparer les pièces", () => ouvrirRepere(p, true)) : null)));
  }
  lignes.push(bouton("Rapports et demandes", () => { onglet = "rapports"; afficher(); }));
  return lignes;
}
function piecesRecues() {
  const v = etat.archives, cats = etat.archives_categories || {};
  if (!v) return [bouton("Consulter les pièces reçues", () => demandePiece())];
  const choisir = (plus = {}) => demandePiece({service: v.service, page: v.page, a: v.a, b: v.b, ...plus});
  const lignes = [
    el("h3", {textContent: "Dossier de commandement"}),
    el("div", {className: "ligne"}, liste(v.service, cats, service => demandePiece({service}), "Dossier à consulter"),
      bouton("Actualiser", () => choisir()), bouton("Fermer", () => demandePiece({action: "fermer"}))),
    el("p", {className: "doux", textContent: (v.institutionnel ? "Dossier institutionnel du renseignement." : "Pièces reçues par ce capitaine.") + ` ${v.total} pièce(s) · page ${v.page}/${v.pages}. État du dernier affichage.`}),
    el("div", {className: "ligne"}, bouton("Plus récentes", () => choisir({page: v.page - 1}), {disabled: v.page <= 1}), bouton("Plus anciennes", () => choisir({page: v.page + 1}), {disabled: v.page >= v.pages}))];
  for (const p of v.pieces) lignes.push(el("div", {},
    el("b", {textContent: `Pièce ${p.id} · ${p.source} · ${p.date}`}), el("p", {textContent: p.resume}),
    el("div", {className: "ligne"}, bouton("Lire", () => choisir({a: p.id, b: null}), {"aria-pressed": v.a === p.id && v.b == null}),
      v.comparer && v.a != null && v.a !== p.id ? bouton(`Comparer avec la pièce ${v.a}`, () => choisir({b: p.id})) : null)));
  if (!v.pieces.length) lignes.push(el("p", {textContent: "Aucune pièce reçue dans ce dossier."}));
  if (v.a != null) {
    lignes.push(el("h3", {textContent: v.b == null ? `Pièce ${v.a} · ${v.selection.source} · ${v.selection.date}` : `Confrontation des pièces ${v.a} et ${v.b}`}),
      el("p", {className: "doux", textContent: "Ces documents ne sont pas un accès à la vérité du monde."}),
      ...v.contenu.map(ecrit));
    if (v.joindre) lignes.push(bouton("Demander un nouveau compte rendu à " + v.selection.source, () => choisir({action: "joindre"})));
    if (v.message) lignes.push(el("p", {textContent: v.message}));
  }
  return lignes;
}
function rapports() {
  const cats = etat.archives_categories || {};
  const comptes = Object.entries(etat.rapports_bord || {}).flatMap(([service, r]) => [
    el("h3", {textContent: cats[service] || service}),
    el("p", {textContent: r.rapport + (r.source ? ` Source : ${r.source}, reçu à ${r.date} s.` : "") + (r.statut ? ` · ${r.statut}` : "")}),
    el("div", {className: "ligne"}, bouton("Convoquer pour un compte rendu", () => homme("rapport", null, {service})),
      bouton("Historique", () => demandePiece({service})))]);
  return [el("h2", {textContent: "Rapports et réponses"}), ...comptes, ...piecesRecues(), ...(etat.console.slice(-8).map(t => ecrit(t))), el("h3", {textContent: "Journal"}), ...etat.journal.slice(-20).map(t => el("p", {textContent: t}))];
}
function monde() {
  return [el("h2", {textContent: "Monde connu"}), el("p", {textContent: `Vous êtes à ${etat.lieu}. Ce qui suit est ce que le bord a entendu, avec sa fiabilité quand le moteur la donne.`}),
    el("div", {className: "ligne"}, ...[["monde", "Faits récents"], ["nouvelles", "Ce que l'on entend"], ["flux", "Ce qui circule"], ["carte", "Carte"], ["habitats", "Habitats"], ["organisations", "Organisations"], ["factions", "Factions"], ["trafic", "Trafic"], ["personnalites", "Personnalités"], ["populations", "Populations"], ["politiques", "Politiques"], ["depeches", "Dépêches"], ["ondes", "Réseaux"], ["evenements", "Événements"], ["recherche", "Recherche"]].map(([cmd, nom]) => bouton(nom, () => taper(cmd)))),
    el("h3", {textContent: "Dernière réponse"}), ecrit(etat.console.at(-1) || "Aucune lecture encore.")];
}
function afficherBord() {
  const e = etat, m = e.mission; placerCarte($("vue"));
  $("titre").textContent = e.vaisseau; $("heure").textContent = `Jour ${e.jour}, ${heure(e.minute)}`;
  $("resume").textContent = m ? m.de + " → " + m.vers + " · Jour " + m.jours + " sur " + m.duree
    : "À quai · " + e.lieu + " · " + e.credits.toLocaleString("fr") + " crédits";
  maj("titulaire", [e.capitaine, e.grade, e.commandement_disponible], () => {
    const g = e.gens.find(g => g.nom === e.capitaine);
    return [g && buste(g, true, 38), el("span", {}, el("b",{textContent:e.capitaine}),
      el("small",{textContent:e.commandement_disponible ? e.grade || "Capitaine" : "Indisponible"}))];
  });
  if (m && ["chantier", "flotte", "vivier"].includes(onglet)) onglet = "port";
  const panneau = $("panneau");
  if (panneau.dataset.rubrique !== onglet) {
    // Le rang du bouton actif n'a de sens que lors du rafraîchissement
    // de la même rubrique. Dans un autre panneau, il désigne un autre ordre.
    if (panneau.contains(document.activeElement)) {
      panneau.tabIndex = -1;
      panneau.focus({preventScroll:true});
    }
    panneau.scrollTop = 0;
    panneau.dataset.rubrique = onglet;
  }
  maj("onglets", [onglet, !!m, e.occasions.ouvertes.length], ongletsDuBord);
  if (onglet === "chantier") maj("panneau", [onglet, e.chantier, e.credits, pose], panneauChantier);
  else if (onglet === "flotte") maj("panneau", [onglet, e.flotte, e.vitrine], panneauFlotte);
  else if (onglet === "commandement") maj("panneau", [onglet, choisi, personne(choisi), e.rapports_bord, e.capitaine, e.grade, e.commandement_disponible, e.mission, e.port, e.decision, e.repas, e.gravite, e.besoins, e.bilan, e.gens.map(g => [g.nom, g.specialite]), e.console.at(-1), e.officiers, e.objets.alarmes, commun, e.passerelle, e.bord3d, e.reperes_commandement], commandement);
  else if (onglet === "equipage") maj("panneau", [onglet, choisi, e.infirmerie, e.besoins, e.gens.map(g => [g.nom, g.fait, g.postes, g.repos, g.vu, g.signes])], listeEquipage);
  else if (["travail", "medical", "postes", "passerelle", "vie"].includes(onglet)) {
    const cle = [onglet, e.jour, e.organisation, e.gens.map(g => [g.nom, g.quart, g.taches, g.gestion?.entraine])];
    if (onglet === "travail" || onglet === "medical") {
      cle.push(e.organisation?.planning.filter(x => x.en_plage).map(x => personne(x.nom)?.fait));
    }
    if (onglet === "travail") cle.push(e.travail, e.rythme);
    if (onglet === "medical") cle.push(e.medical, e.infirmerie, e.gens.map(g => [g.nom, g.signes]));
    if (onglet === "postes") cle.push(e.postes, e.gens.map(g => !!g.vu));
    if (onglet === "passerelle") cle.push(e.lieu, e.gravite, e.mission, e.port, e.navigation, e.reperes_commandement, e.bord3d, capVise);
    if (onglet === "vie") cle.push(e.repas, e.passerelle, e.objets.vivres, e.besoins);
    maj("panneau", cle, () => e.organisation ? Organisation[onglet]() : [el("p", {textContent:"Commandement indisponible."})]);
  }
  else if (onglet === "dossier") { const g = personne(choisi); maj("panneau", [onglet, e.organisation, {...g, case: 0, trace: 0}, e.taches, e.elan.gens, {...e.passerelle, vivier: 0}], () => dossier(g)); }
  else if (onglet === "vivier") maj("panneau", [onglet, e.passerelle, e.credits, e.lieu], panneauVivier);
  else if (onglet === "cale") maj("panneau", [onglet, e.objets, e.besoins, e.repas, !!m, choisi], cale);
  else if (onglet === "cameras") maj("panneau", [onglet, e.cameras.liste, e.cameras.choix, e.credits, !!m, choisi], panneauCameras);
  else if (onglet === "radio") maj("panneau", [onglet, e.radio], panneauRadio);
  else if (onglet === "renseignement") maj("panneau", [onglet, e.renseignement, e.lieu], panneauRenseignement);
  else if (onglet === "occasions") maj("panneau", [onglet, e.occasions, e.credits], panneauOccasions);
  else if (onglet === "rapports") maj("panneau", [onglet, e.journal, e.console, e.rapports_bord, e.archives, e.archives_categories], rapports);
  else if (onglet === "monde") maj("panneau", [onglet, e.lieu, e.journal, e.console.at(-1)], monde);
  else maj("panneau", [onglet, m, e.port, e.elan, e.navigation, e.ordres, capVise, e.console.at(-1)], m ? mission : port);
  $("bord").classList.toggle("voix", !!e.decision?.audiences?.length);
  maj("decision", [e.decision, e.commandement_disponible, e.console.at(-1), e.port?.attend], decision);
  const lignes = [...e.journal.slice(-12).map(t => [t, "doux"]), ...notes.slice(-40)];
  Pupitre.liaisons(e, lignes);
  fil("fil", lignes);
  if (sectionDemandee) {
    const titre = sectionDemandee;
    sectionDemandee = null;
    rejoindreTitre(titre);
  }
}
const choisir = (nom, voir = true) => { choisi = nom; const g = etat.gens?.find(g => g.nom === nom); if (g?.case) changerEtage(etageDe(g.case)); if (voir) onglet = "dossier"; $("menu").hidden = true; sale = true; afficher(); };
const premiere = t => t.charAt(0).toUpperCase() + t.slice(1);
function sante(g) {   // ce que l'on voit de cette personne, puis ce que l'examen a établi
  const r = g.signes.map(s => el("p", {className: s.grave ? "mal" : "", textContent: premiere(s.texte) + "."}));
  if (g.vu) r.push(el("p", {className: "doux", textContent: "Hors de vue : on ne sait pas comment va cette personne."}));
  else if (!r.length) r.push(el("p", {className: "doux", textContent: "Aucun signe visible."}));
  if (g.diagnostics === null) r.push(el("p", {className: "doux", textContent: "Aucun diagnostic ne vous a été communiqué."}));
  else if (g.diagnostics.length) r.push(el("p", {}, el("b", {textContent: `Rapport de ${etat.medical.source}, jour ${etat.medical.jour} · ${etat.medical.statut} · `}), g.diagnostics.join(" ; ") + "."));
  return [el("h3", {textContent: "Santé"}), ...r];
}
function panneauMedical() {
  const d=etat.medical;
  if (!d) return [el("p",{textContent:"Pupitre médical indisponible."})];
  const r=[bouton("Demander un rapport au médecin",()=>demander({type:"medical",action:"rapport"}))];
  r.push(el("p",{textContent:d.source ? `Rapport de ${d.source} · jour ${d.jour} · ${d.statut}` : "Aucun rapport médical reçu."}),...infirmerie());
  for (const [nom, diagnostics] of Object.entries(d.diagnostics)) {
    r.push(el("p", {}, el("b", {textContent: `${nom} · `}), diagnostics.join(" ; ")));
  }
  for (const [nom, avis] of Object.entries(d.avis_psychologiques || {})) {
    r.push(el("p", {}, el("b", {textContent: `${nom} · `}), avis.texte));
  }
  const choix=el("select",{"aria-label":"Famille pharmaceutique"},d.offre.map(s=>el("option",{value:s.id,textContent:s.nom+" · "+s.prix+" crédits"})));
  const nombre=el("input",{type:"number",min:1,max:10000,value:1,"aria-label":"Quantité"});
  if(d.stocks.length)r.push(el("h2",{textContent:"Stock relevé à proximité du médecin"}),el("table",{},el("tr",{},["Famille","Utilisables","Comptés"].map(x=>el("th",{textContent:x}))),d.stocks.map(s=>ligne(s.nom,s.utilisable,s.nombre))));
  if(d.offre.length)r.push(el("div",{className:"ligne"},choix,nombre,bouton("Commander à quai",()=>demander({type:"medical",action:"acheter",objet:choix.value,nombre:Number(nombre.value)}))));
  if(d.source)r.push(el("h2",{textContent:"Appareils relevés à proximité du médecin"}));
  for(const m of d.appareils)r.push(el("div",{className:"ligne"},el("span",{style:"flex:1",textContent:m.nom+" · "+(m.actif?"actif":"indisponible")+(m.occupe?" · occupé":"")+(m.mesure?" · "+m.mesure.valeur+" "+m.mesure.unite:"")}),...(m.case.length?[bouton("Voir l’étage",()=>{const z=etageDe(m.case);changerEtage(z);sale=true;})]:[])));
  if(d.source&&!d.appareils.length)r.push(el("p",{className:"doux",textContent:"Aucun appareil signalé dans ce relevé."}));
  return r;
}
function infirmerie() {
  const i = etat.infirmerie; if (!i.patients.length) return [];
  const alites = i.patients.filter(p => p.lit), r = [el("h2", {textContent: "Patients mentionnés dans le rapport médical"})];
  for (const p of i.patients) r.push(el("div", {className: "ligne"}, el("span", {style: "flex:1"}, el("b", {textContent: p.nom}), ` ${p.jours} jours, ${p.arrive ? "sur" : "attendu sur"} ${p.ou.replace(/^à même /, "")}. `, el("span", {className: p.vu ? "doux" : "mal", textContent: p.vu ? "Soigné·e aujourd'hui." : "Sans soin aujourd'hui."}), p.infection ? el("span", {className: "mal", textContent: ` Infection, ${pct(p.infection)}.`}) : "", ...(g => g && g.signes.length ? [el("br"), el("span", {className: g.signes.some(s => s.grave) ? "mal" : "doux", textContent: premiere(g.signes.map(s => s.texte).join(", ")) + "."})] : [])(personne(p.nom))),
    p.lit ? bouton("Libérer le lit", () => homme("aliter", p.nom, {lit: false})) : [bouton("Donner un lit", () => homme("aliter", p.nom)), ...alites.map(x => bouton(`Prendre le lit de ${x.nom}`, () => homme("aliter", p.nom, {a_la_place: x.nom})))]));
  return [...r, el("p", {className: "doux", textContent: "Le médecin fait sa tournée seul. Pour envoyer quelqu'un d'autre, utilisez Commandement."})];
}
function besoins() {
  const b = etat.besoins, mot = m => m >= 60 ? "ils craquent" : m >= 40 ? "ça pèse" : m >= 20 ? "ça va" : "bien";
  return [el("h2", {textContent: "Ce qui manque aux gens"}), el("div", {className: "besoins"}, b.bord.map(x => el("div", {title: `${x.nom} : ${mot(x.manque)}`}, el("span", {textContent: x.nom}), el("meter", {min: 0, max: 100, low: 40, high: 60, optimum: 0, value: x.manque, "aria-label": x.nom}), el("span", {className: x.manque >= 60 ? "mal" : "doux", textContent: mot(x.manque)})))),
    ...(b.pire ? [el("p", {className: "mal", textContent: `Le plus dur : ${b.pire.nom.toLowerCase()}, chez ceux du service ${dire(b.pire.service)}.`})] : [])];
}
function listeEquipage() {
  return [...infirmerie(), ...besoins(), el("p", {className: "doux", textContent: `${etat.gens.length} personnes. Ouvrez une fiche pour consulter ses horaires. Les ordres se donnent dans Commandement.`}),
    el("table", {}, el("tr", {}, ["Nom", "Métier", "Appréciation", "En ce moment"].map(t => el("th", {textContent: t}))), etat.gens.map(g => {
      const r = el("tr", {className: "clic", tabIndex: 0, onclick: () => choisir(g.nom), onkeydown: ev => { if (ev.key === "Enter") choisir(g.nom); }, "aria-selected": g.nom === choisi},
        el("td", {}, el("div", {className: "qui"}, buste(g, g.nom === etat.capitaine), el("div", {}, el("b", {textContent: g.nom}), el("br"), el("span", {className: "doux", textContent: g.nom === etat.capitaine ? "capitaine" : g.postes[0] || g.grade})))),
        el("td", {textContent: dire(g.specialite) + (etat.organisation ? " · " + etat.organisation.heures[g.nom] + " h" : "")}), el("td", {textContent: g.dossier.appreciation}), el("td", {textContent: g.fait, className: g.repos ? "mal" : g.vu ? "doux" : ""})); return r; }))];
}
// Même intention que l'ancien pupitre 3D. On ne déduit ni le matériel
// disponible, ni la présence d'un appui, ni le succès du geste.
function appuisIndividuels(donner, malade) {
  const gestes = [
    ["Mettre les bottes magnétiques", {action:"bottes", porter:true}],
    ["Retirer les bottes magnétiques", {action:"bottes", porter:false}],
    ["S’attacher au fauteuil", {action:"attacher", protection:"fauteuil"}],
    ["Entrer dans le caisson", {action:"attacher", protection:"caisson"}],
    ["Se détacher", {action:"attacher", protection:""}],
  ];
  const faces = ["+X · vers la poupe", "−X · vers la proue", "+Y", "−Y", "+Z", "−Z"];
  faces.forEach((nom, i) => {
    const face = [0, 0, 0];
    face[Math.floor(i / 2)] = i % 2 ? -1 : 1;
    gestes.push(["Orienter les pieds · " + nom, {action:"orienter", face}]);
  });
  const choix = el("select", {"aria-label":"Geste d’équipement", disabled:malade},
    el("option", {textContent:"Choisir un geste", disabled:true, selected:true}),
    gestes.map(([texte]) => el("option", {textContent:texte})));
  const transmettre = bouton("Donner cet ordre", () => {
    const geste = gestes[choix.selectedIndex - 1];
    if (geste) donner({quoi:"equipement", ...geste[1]});
  }, {disabled:true});
  choix.onchange = () => { transmettre.disabled = malade || choix.selectedIndex < 1; };
  return el("details", {className:"detail-bord"},
    el("summary", {textContent:"Appuis et protections"}),
    el("p", {className:"doux", textContent:"Le membre d’équipage tente le geste sur place, avec le matériel disponible."}),
    el("div", {className:"ligne"}, choix, transmettre));
}
function ordresIndividuels(g) {
  const moi = g.nom === etat.capitaine, malade = g.repos > 0, r = [];
  if (!moi) r.push(el("div", {className: "ligne"}, bouton(g.canal === "de vive voix" ? "Parler" : "Appeler", () => homme("appeler", g.nom), {disabled: malade}), bouton("Aller le voir", () => homme("ordonner", etat.capitaine, {ordre: {quoi: "parler", cible: g.nom}}), {title: "Le capitaine se déplace"}),
    el("span", {className: "doux", textContent: {"de vive voix": "dans la même pièce", intercom: "joignable à l'intercom", messager: `il faut envoyer quelqu'un : ${g.delai} min`, injoignable: "aucune liaison ni passage"}[g.canal]})));
  else r.push(el("div", {className: "ligne"}, bouton("Réunir l'équipage ici", () => homme("reunir")), el("span", {className: "doux", textContent: "Cliquez une case du plan pour vous déplacer."})));
  if (!moi && ["machines", "securite", "navigation", "intendance"].includes(g.specialite)) {
    r.push(bouton("Demander un compte rendu", () => homme("rapport", g.nom, {service: g.specialite}), {disabled: malade}));
    const rapport = etat.rapports_bord?.[g.specialite];
    if (rapport) r.push(el("p", {textContent: rapport.rapport + (rapport.source ? ` Source : ${rapport.source}, reçu à ${rapport.date} s (${rapport.statut}).` : "")}));
  }
  const ordres = [g.ordre && `En cours : ${g.ordre}`, ...g.en_chemin.map(o => `En route vers ${g.nom} : ${o}`)].filter(Boolean);
  r.push(...(ordres.length ? ordres.map(o => el("p", {textContent: o})) : [el("p", {className: "doux", textContent: g.vu ? "Activité actuelle non confirmée : la dernière observation peut être périmée." : "Aucun ordre particulier : l'horaire et les tâches confiées suffisent."})]));
  g.file.forEach((o, i) => r.push(el("div", {className: "ligne"}, el("span", {style: "flex:1", textContent: `${i + 1}. ${o}`}), bouton("↑", () => homme("deplacer", g.nom, {i, j: i - 1}), {disabled: !i, "aria-label": "Avancer dans la file"}), bouton("↓", () => homme("deplacer", g.nom, {i, j: i + 1}), {disabled: i === g.file.length - 1, "aria-label": "Reculer dans la file"}), bouton("✕", () => homme("annuler", g.nom, {i}), {"aria-label": "Retirer"}))));
  const suite = el("input", {type: "checkbox", id: "suite"}), donner = ordre => homme("ordonner", g.nom, {ordre, ensuite: suite.checked});
  const taches = Object.entries(etat.taches), quoi = el("select", {"aria-label": "Tâche"}, taches.map(([k, t]) => el("option", {value: k, textContent: t}))), autre = el("select", {"aria-label": "Personne"}, etat.gens.filter(x => x.nom !== g.nom).map(x => el("option", {textContent: x.nom})));
  r.push(el("div", {className: "ligne", style: "margin-top:6px"}, quoi, bouton("Faire maintenant", () => donner({quoi: "tache", tache: quoi.value}), {disabled: malade})),
    el("div", {className: "ligne", style: "margin-top:6px"}, bouton("Étudier", () => donner({quoi: "etudier"}), {disabled: malade}), bouton("Se reposer", () => donner({quoi: "repos"}), {disabled: malade}), autre, bouton("Lui parler", () => donner({quoi: "parler", cible: autre.value}), {disabled: malade}), bouton("Le soigner", () => donner({quoi: "soigner", cible: autre.value}), {disabled: malade})),
    el("div", {className: "ligne", style: "margin-top:6px"}, el("label", {}, suite, " à la suite des autres ordres"), bouton("Tout annuler", () => homme("annuler", g.nom), {disabled: !g.ordre && !g.file.length && !g.en_chemin.length})));
  r.push(appuisIndividuels(donner, malade));
  return r;
}
function fond(g) {
  const taches = Object.entries(etat.taches), r = [];
  r.push(el("h3", {textContent: "Chaque jour, dans cet ordre"}));
  if (!g.taches.length) r.push(el("p", {className: "doux", textContent: g.vu ? "Répartition actuelle non confirmée. Une consigne envoyée n'est pas encore un accusé de réception." : "Aucune tâche de fond confiée."}));
  g.taches.forEach((k, i) => r.push(el("div", {className: "ligne"}, el("span", {style: "flex:1", textContent: `${i + 1}. ${etat.taches[k] || k}`}), bouton("↑", () => { const t = [...g.taches]; [t[i - 1], t[i]] = [t[i], t[i - 1]]; homme("affecter", g.nom, {taches: t}); }, {disabled: !i, "aria-label": "Faire plus tôt"}), bouton("✕", () => homme("affecter", g.nom, {taches: g.taches.filter(x => x !== k)}), {"aria-label": "Ne plus confier"}))));
  const plus = el("select", {"aria-label": "Tâche à confier", title: "Tâche quotidienne à transmettre"}, taches.filter(([k]) => !g.taches.includes(k)).map(([k, t]) => el("option", {value: k, textContent: t}))), quart = el("select", {"aria-label": "Quart", onchange: () => { const v = quart.value; quart.blur(); homme("horaire", g.nom, {quart: v}); }}, Object.entries(etat.quarts).map(([k, t]) => el("option", {value: k, textContent: "Quart du " + t, selected: k === g.quart})));
  if (g.quart == null) quart.prepend(el("option", {value: "", selected: true, disabled: true, textContent: "Quart actuel non confirmé"}));
  r.push(el("div", {className: "ligne", style: "margin-top:4px"}, el("label", {}, "Tâche ", plus), bouton("Confier", () => homme("affecter", g.nom, {taches: [...g.taches, plus.value]})), el("label", {}, "Horaire ", quart)));
  return r;
}
function dossier(g) {
  if (!g) return [];
  const d = g.dossier, moi = g.nom === etat.capitaine, malade = g.repos > 0, r = [];
  r.push(el("div", {className: "qui"}, buste(g, moi, 78), el("h2", {textContent: `${g.nom}, ${moi ? "capitaine" : g.grade}`})), el("p", {textContent: [d.age && `${d.age} ans`, d.origine, dire(g.specialite), ...g.postes].filter(Boolean).join(", ")}),
    el("p", {}, el("b", {textContent: g.fait}), malade ? el("span", {className: "mal", textContent: ` (${g.repos} jours de repos${moi ? "" : " selon le dernier rapport"})`}) : ""));
  if (g.porte) r.push(el("p", {textContent: `Porte : ${g.porte.nom.toLowerCase()}` + (g.porte.nombre > 1 ? ` × ${g.porte.nombre}` : "")}));
  r.push(...Organisation.horaire(g), bouton("Parler ou donner un ordre", () => {
    if (choisi === g.nom && personne(g.nom)) ouvrirSection("commandement", "ordre-personnel");
  }), ...sante(g));
  const faible = etat.elan.gens.find(x => x.nom === g.nom);
  if (faible) r.push(el("h3", {textContent: "Accélération"}), el("p", {className: "mal", textContent: faible.texte}));
  r.push(el("h3", {textContent: "Formations validées"}), ...d.formations.map(x => el("p", {textContent: x + "."})), el("p", {}, "Appréciation : ", el("b", {textContent: d.appreciation.toLowerCase()}), "."),
    el("h3", {textContent: "Ce que vous avez découvert"}), ...(d.decouvert.length ? d.decouvert.map(x => el("p", {}, x.texte, el("span", {className: "doux", textContent: ` (${[x.par, x.jour && `jour ${x.jour}`].filter(Boolean).join(", ")})`}))) : [el("p", {className: "doux", textContent: moi ? "Vous vous connaissez." : "Rien encore. Parlez-lui, ou écoutez vos officiers."})]));
  r.push(...gerer(g));
  if (d.service) r.push(el("p", {textContent: `Service : ${d.service.jours} jours, ${d.service.missions} missions, ${d.service.blessures} blessures.`}));
  if (d.avis) r.push(el("p", {className: "doux", textContent: `Le second : « ${d.avis} »`}));
  return r;
}
function travail() {
  const r = [el("div", {className: "ligne"}, bouton("Accepter la répartition du second", () => homme("accepter")), el("span", {className: "doux", textContent: `Rythme ${etat.rythme}`}))];
  if (!etat.travail.length) return [...r, el("p", {className: "doux", style: "margin-top:8px", textContent: "Les besoins de voyage seront affichés au départ. Les créneaux programmés restent actifs à quai."})];
  return [...r, el("p", {className: "doux", style: "margin-top:8px", textContent: "Heures d'aujourd'hui. En rouge, ce qui s'accumule ou que personne ne fait."}),
    table(["Travail", "Fait", "Demandé", "Confié à"], etat.travail.map(t => {
      const inscrits = etat.organisation?.planning.filter(x => x.tache === t.tache && !x.medecin &&
        x.etat === "Reçu" && (x.jour == null || x.jour <= etat.jour)) || [];
      const qui = [...new Set([...t.qui, ...inscrits.map(x => x.nom)])];
      const l = ligne(t.nom, String(t.fait).replace(".", ","), String(t.besoin).replace(".", ","), qui.join(", ") || "personne");
      if (t.retard || !qui.length) l.className = "mal";
      return l;
    }))];
}
const ranger = (id, plus = {}) => homme("ordonner", choisi, {ordre: {quoi: "ranger", pile: id, ...plus}});
let deplace = null;     // la pile dont on choisit la prochaine place sur le plan
function vivres(o) {     // le chiffre est celui de l'intendance : il peut être faux
  const v = o.vivres, k = v.chargement, n = el("input", {type: "number", min: 0, max: 5000, value: v.marge.nombre, "aria-label": "Marge de vivres", style: "width:80px"}), regler = sorte => homme("marge", null, {sorte, nombre: Math.round(+n.value || 0)});
  return [el("h3", {textContent: "Vivres"}), el("p", {textContent: `${v.compte} rations selon ${v.par || "le registre"}, soit ${v.jours} jours. ` + (v.jour ? `Dernier compte : jour ${v.jour}.` : "Personne n'a encore recompté.")}),
    el("div", {className: "ligne"}, bouton("Aller compter moi-même", () => homme("compter"), {disabled: !v.possible, title: "Le chiffre sera juste. Certains aiment voir leur capitaine au travail, d'autres non, et la passerelle s'en ressent deux jours."})),
    el("div", {className: "ligne"}, el("span", {textContent: "Marge à charger :"}), n, liste(v.marge.sorte, {pourcent: "% de la route", rations: "rations"}, regler, "Unité de la marge"), bouton("Fixer", () => regler(v.marge.sorte))),
    el("div", {className: "ligne"}, el("span", {textContent: "On embarque :"}), liste(v.type, Object.fromEntries(Object.entries(v.types).filter(([k, t]) => k === v.type || !t.refus).map(([k, t]) => [k, `${t.nom}, ${String(t.kilos).replace(".", ",")} kg par jour`])), sorte => homme("vivres", null, {sorte}), "Sorte de vivres"), el("span", {className: "doux", textContent: `${v.types[v.type].dit} ${String(v.tonnes).replace(".", ",")} t à bord.`})),
    el("div", {className: "ligne"}, el("span", {textContent: "Aux caméras, à plein temps :"}), liste(v.surveillant || "", {"": "personne", ...Object.fromEntries(v.candidats.map(x => [x, x]))}, x => homme("surveiller", x || null), "Sous-officier aux caméras"), el("span", {className: "doux", textContent: `Coûte ${v.influence} d'influence, et l'estime de la plupart des hommes. Il peut surprendre un vol.`})),
    k ? el("p", {className: k.total < k.route ? "mal" : "doux", textContent: `Prochaine route : ${k.jours} jours, ${k.route} rations et ${k.marge} de marge. L'intendance en chargera ${k.total}, les soutes en tiennent ${k.place}.`}) : null,
    etat.repas ? el("div", {className: "ligne"}, el("span", {textContent: "Repas servis :"}), ...["matin", "midi", "soir"].map(x => { const ouvert = etat.repas.ouverts.includes(x); return bouton(`${x} : ${ouvert ? "oui" : "non"}`, () => taper(`repas ${x} ${ouvert ? "non" : "oui"}`), {"aria-pressed": ouvert, title: "Fermer un service économise des rations, et se paie sur les corps et l'humeur."}); })) : null,
    el("div", {className: "ligne"}, el("span", {textContent: "Bonnes couches :"}), liste(o.couches, {grade: "selon le grade", tour: "à tour de rôle"}, regle => homme("couches", null, {regle}), "Attribution des couches"))].filter(Boolean);
}
function cale() {
  const o = etat.objets, vrac = o.piles.filter(p => !p.range), par = {}; for (const p of o.piles) (par[p.objet] ||= []).push(p);
  const r = [el("h2", {textContent: `Piles connues : ${String(o.tonnes).replace(".", ",")} t de matériel`}), el("p", {textContent: `${o.air == null ? "Autonomie d’air non mesurée" : `Air pour ${o.air} jours`}. Une soute range ${o.litres} litres et ${o.charge} kg.`})];
  r.push(el("p", {className: "doux", textContent: o.couverture || "Inventaire déclaré"}));
  if (o.eau) { const w = o.eau, L = v => `${v.toLocaleString("fr")} L`;
    r.push(el("div", {className: "ligne"}, el("span", {style: "flex:1", className: w.jours != null && etat.mission && w.jours < etat.mission.duree - etat.mission.jours ? "mal" : "", textContent: `Eau potable : ${L(w.propre)} sur ${L(w.capacite)}, ${w.jours == null ? "la réserve ne baisse pas" : `pour ${w.jours} jours`}. L'équipage en demande ${L(w.demande)} par jour, le recycleur en traite ${L(w.debit)}.`}),
      bouton(w.consigne === "normale" ? "Restreindre l'eau" : "Rétablir l'eau", () => demander({type: "ligne", ligne: `eau ${w.consigne === "normale" ? "restreinte" : "normale"}`}), {title: "Restreinte : 10 litres par personne au lieu de 25. On se lave moins et l'humeur baisse."})));
    if (w.percees) r.push(el("p", {className: "mal", textContent: `${w.percees} paroi${w.percees > 1 ? "s percées" : " percée"} : les conduites fuient.`}));
    if (w.coupes) r.push(el("p", {className: "mal", textContent: `Privés d'eau : ${w.coupes}.`})); }
  if (o.alarmes.length) r.push(el("p", {className: "mal", textContent: "Feu observé. Une purge est un ordre à exécuter au poste, après évacuation du local."}));
  r.push(...vivres(o));
  const b = etat.besoins, n = v => v.toLocaleString("fr");
  if (b.dechets) r.push(el("div", {className: "ligne"}, el("span", {style: "flex:1", className: b.dechets > b.place ? "mal" : "", textContent: `Déchets : ${n(b.dechets)} kg, place pour ${n(b.place)} kg.`}), etat.mission ? bouton("Larguer dans l'espace", () => demander({type: "ligne", ligne: "larguer"}), {title: "L'ONU n'aime pas les débris sur les routes."}) : ""));
  if (vrac.length) r.push(el("h3", {textContent: "Ce qui traîne"}), ...vrac.map(p => el("div", {className: "ligne"}, el("span", {style: "flex:1", textContent: `${p.nom} × ${p.nombre}, ${String(p.kg).replace(".", ",")} kg`}), bouton(`${choisi} : ranger`, () => ranger(p.id)))));
  if (etat.repas) r.push(el("p", {textContent: `Repas : ${etat.repas.servis} portions servies, ${etat.repas.manques} manquantes, distribution ${etat.repas.mode}.`}));
  r.push(el("h3", {textContent: "Inventaire"}), table(["Objet", "Nombre", "Poids", "État", "Brûle"], Object.values(par).map(l => { const n = l.reduce((a, p) => a + p.nombre, 0), e = Math.round(l.reduce((a, p) => a + p.nombre * p.etat, 0) / n), kg = l.reduce((a, p) => a + p.kg, 0);
    return ligne(el("span", {className:"qui"}, illustrations.vignette(l[0].objet, l[0].id), l[0].nom), String(n), `${Math.round(kg).toLocaleString("fr")} kg`, barre(e), l[0].danger || (l[0].inflammable > 60 ? "très bien" : l[0].inflammable > 15 ? "un peu" : "non")); })));
  const sel = el("select", {"aria-label": "Pile à déplacer"}, o.piles.map(p => el("option", {value: p.id, textContent: `${p.nom} × ${p.nombre}, en ${p.case.join(", ")}`})));
  r.push(el("div", {className: "ligne", style: "margin-top:8px"}, sel, bouton("Choisir sa place sur le plan", () => { deplace = +sel.value; noter(`Cliquez la case où ${choisi} doit porter cette pile.`); afficher(); })), el("p", {className: "doux", textContent: "Qui n'a rien à faire range ce qui traîne. Une chose hors de sa place se gâte ; près d'un feu, elle le nourrit."}));
  return r;
}
const enG = (v, n = 1) => `${v.toFixed(n).replace(".", ",")} g`;
function elan(p, envoyer, fini = false) {   // la limite de l'IA de bord, ce que le g suivant coûterait, et qui faiblit déjà
  const q = p.prochain, liste = l => l.slice(0, 4).join(", ").toLowerCase() + (l.length > 4 ? ` et ${l.length - 4} autres` : "");
  return [table(["", ""], [ligne("On subit", el("b", {textContent: enG(p.g, 2)})), ligne("Les moteurs donnent", enG(p.moteur, p.moteur < 1 ? 2 : 1)), ligne("L'IA de bord s'arrête à", enG(p.limite)), p.plus ? ligne("Vous avez validé", el("b", {className: "mal", textContent: `${p.plus} g de plus`})) : null].filter(Boolean)),
    p.absent ? el("p", {className: "mal", textContent: "Vous avez perdu connaissance. Vos officiers et l'IA tiennent le vaisseau."}) : null,
    q && !p.absent ? el("div", {className: "prop plat", style: "margin-top:6px"}, el("b", {textContent: `Aller jusqu'à ${enG(q.g)} ?`}),
      el("span", {className: q.gens.length ? "mal" : "doux", textContent: q.gens.length ? `Au bout d'une heure, ne tiendraient plus : ${q.gens.slice(0, 5).map(x => `${x.nom} (${enG(x.tient)})`).join(", ")}` + (q.gens.length > 5 ? `, et ${q.gens.length - 5} autres.` : ".") : "Tout le monde tiendrait une heure."}),
      el("span", {className: q.arrache.length || q.rupture ? "mal" : "doux", textContent: q.rupture ? "En une minute, le vaisseau se disloquerait." : q.arrache.length ? `En une minute, s'arracheraient : ${liste(q.arrache)}.` : q.abime.length ? `En une minute, souffriraient : ${liste(q.abime)}.` : "La structure tiendrait."}),
      el("div", {className: "ligne"}, bouton("Valider 1 g de plus", () => envoyer(p.plus + 1), {disabled: fini}))) : null,
    !q && !p.plus ? el("p", {className: "doux", textContent: "Vos moteurs n'atteignent pas cette limite : il n'y a rien à valider."}) : null,
    p.plus && !p.absent ? el("div", {className: "ligne", style: "margin-top:6px"}, bouton("Revenir à la limite de l'IA", () => envoyer(0), {disabled: fini})) : null,
    p.gens.length ? table(["Qui faiblit", ""], p.gens.slice(0, 12).map(x => ligne(x.nom, el("span", {className: x.rang >= 3 ? "mal" : "", textContent: x.texte})))) : null].filter(Boolean);
}
const acceleration = () => [el("h3", {textContent: "Accélération"}), ...elan(etat.elan, g => demander({type: "depasser", g}))];
function mission() { const m = etat.mission; return [el("h2", {textContent: m.titre}), el("p", {textContent: `${m.de} vers ${m.vers}, jour ${m.jours} sur ${m.duree}.`}), el("p", {textContent: m.ordre}), el("h3", {textContent: "Le vol"}), el("p", {textContent: m.vol}), el("p", {textContent: `En ce moment : ${m.phase}.`}),
  ...(m.suites.length ? [el("h3", {textContent: "Finir le vol autrement"}), ...m.suites.map(v => el("div", {className: "ligne"}, el("span", {style: "flex:1", className: v.refus ? "doux" : "", textContent: `${v.nom} : ` + (v.refus || `encore ${v.jours} jour${v.jours > 1 ? "s" : ""}` + (v.tonnes ? `, ${String(v.tonnes).replace(".", ",")} t d'ergols` : ""))}), v.actuel ? el("b", {textContent: "en cours"}) : bouton("Changer", () => demander({type: "ligne", ligne: "vol " + v.cle}), {disabled: !!v.refus})))] : []), ...route(), ...ordres(), ...acceleration()]; }
function munitions(m) {
  return [el("h3", {textContent: "Munitions"}), ...m.genres.map(g => el("div", {className: "ligne"}, el("span", {style: "flex:1", className: g.reste < g.places / 2 ? "mal" : "", textContent: `${g.nom[0].toUpperCase() + g.nom.slice(1)}s : ${g.reste} sur ${g.places}`}),
    bouton(`Remplir, ${(g.places - g.reste) * g.prix} crédits`, () => taper("munitions " + g.cle), {disabled: g.reste >= g.places || (g.places - g.reste) * g.prix > etat.credits, title: `${g.prix} crédits pièce`}))),
    el("p", {className: "doux", textContent: "Ce qui est tiré l'est pour de bon : on ne recharge qu'à quai."})];
}
function conduite(k) {
  const delai = el("input", {type: "number", min: k.bornes[0], max: k.bornes[1], value: k.delai, "aria-label": "Secondes avant autodestruction", style: "width:80px", onchange: () => taper("liaison delai " + delai.value)});
  return [el("h3", {textContent: "Si la liaison est coupée"}), el("p", {className: "doux", textContent: "Tant qu'elle tient, vous commandez et l'IA assiste. Coupée, chaque engin suit cette conduite" + (k.change ? ", que vous avez choisie." : ", celle de votre camp.")}),
    el("div", {className: "ligne"}, el("span", {style: "flex:1", textContent: "Les drones"}), liste(k.mode, Object.fromEntries(k.choix.map(x => [x.cle, x])), v => taper("liaison " + v), "Conduite des drones")),
    el("div", {className: "ligne"}, el("span", {style: "flex:1", textContent: "Parties vitales de l'autre"}), liste(k.epargner ? "oui" : "non", {oui: "les éviter", non: "tirer partout"}, v => taper("liaison epargner " + v), "Parties vitales")),
    el("div", {className: "ligne"}, el("span", {style: "flex:1", textContent: "Un missile perdu se détruit, en secondes après l'impact prévu"}), delai),
    k.change ? bouton("Rendre la conduite du camp", () => taper("liaison camp")) : null].filter(Boolean);
}
const dirige = b => (b.pointage < 1000 ? b.pointage ? `, visée depuis la passerelle : ${pct(b.pointage)} de sa précision` : ", personne pour ordonner le tir" : "") + (b.drones.nombre && b.guidage < 1000 ? `, drones menés à ${pct(b.guidage)}` : "");
const CHERCHE = {thermique: "la chaleur", radar: "l'écho radar", emissions: "ce qui émet", optique: "la forme"};
let rayonMissile = null;
function missile(t) {
  const dessin = (faire, plus = {}) => demander({type: "missile", faire, ...plus}), p = t.plan, noms = Object.keys(t.rayons);
  if (!noms.length) return [el("h3", {textContent: "Dessiner un missile"}), el("p", {className: "doux", textContent: "Il faut la technologie « Missiles à tronçons » : corps, moteur, charge, nez et cerveau se choisissent alors un par un."})];
  const debut = [el("h3", {textContent: "Dessiner un missile"}), el("div", {className: "ligne"}, bouton("Partir de rien", () => dessin("nouveau")), ...t.modeles.map(m => bouton(m.nom, () => dessin("modele", {id: m.id})))),
    ...t.dessins.map(n => el("div", {className: "ligne"}, el("b", {style: "flex:1", textContent: n}), bouton("Reprendre", () => dessin("ouvrir", {nom: n})), bouton("Effacer", () => dessin("effacer", {nom: n}))))];
  if (!p) return debut;
  const b = p.bilan, nom = el("input", {value: p.nom, maxLength: 24, "aria-label": "Nom du missile", onchange: () => { const v = nom.value; nom.blur(); dessin("nommer", {nom: v}); }}), rayon = noms.includes(rayonMissile) ? rayonMissile : noms[0];
  return [...debut, el("div", {className: "prop plat"}, el("div", {className: "ligne"}, nom, bouton("Garder ce dessin", () => dessin("garder"), {className: "fort", disabled: !b}), bouton("Fermer", () => dessin("fermer"))),
    ...p.pieces.map(x => el("div", {className: "ligne"}, el("span", {style: "flex:1"}, el("b", {textContent: x.nom}), el("span", {className: "doux", textContent: `  ${x.utile}`})), bouton("Retirer", () => dessin("retirer", {id: x.id}), {"aria-label": `Retirer ${x.nom}`}))),
    b ? table(["", ""], [ligne("Places", `${b.prises} sur ${b.places}`), ligne("Masse au départ", `${b.masse} kg`), ligne("Accélération au départ", `${b.acceleration.toLocaleString("fr")} g`), ligne("Réserve de vitesse", `${b.reserve.toLocaleString("fr")} km/s` + (b.etages.length > 1 ? `, soit ${b.etages.map(e => e.reserve.toLocaleString("fr")).join(" puis ")}` : "")), ligne("Dégâts", b.degats + (b.tetes > 1 ? ` × ${b.tetes}` : "")),
      ligne("Cherche", b.cherche.map(c => CHERCHE[c] || c).join(" et ")), ligne("Radar", b.furtif ? "discret" : "bien visible"), ligne("À froid", `s'écarte à ${b.gaz} m/s, se retourne en ${b.tourner} s`), ligne("Prix", `${b.supplement} crédits de plus que le missile de série`)]) : el("p", {className: "mal", textContent: p.probleme})),
    el("div", {className: "ligne"}, ...noms.map(n => bouton(n, ev => { rayonMissile = n; for (const x of ev.target.parentElement.children) x.setAttribute("aria-pressed", x === ev.target); ev.target.parentElement.nextSibling.replaceChildren(...choix(n)); }, {"aria-pressed": n === rayon}))), el("div", {}, ...choix(rayon))];
  function choix(n) { return t.rayons[n].map(x => el("div", {className: "ligne"}, el("span", {style: "flex:1", title: x.usage}, el("b", {textContent: x.nom}), el("span", {className: "doux", textContent: `  ${x.utile}`})), bouton(`Poser, ${x.prix} crédits`, () => dessin("poser", {id: x.id}), {"aria-label": `Poser ${x.nom}`}))); }
}
function armement(a) {
  const envoyer = plus => demander({type: "armement", ...plus}), monter = (i, k) => { const t = [...a.montees]; if (k) t[i] = k; else t.splice(i, 1); envoyer({tourelles: t}); };
  const fiche = c => `${c.nom} : ${km(c.portee)}, un coup toutes les ${c.cadence} s, ${c.degats} de dégâts sur ${c.vise}` + (c.places > 1 ? `, ${c.places} tourelles` : "");
  const champs = a.missiles.map(m => [m, el("input", {type: "number", min: 0, max: a.total, value: m.nombre, style: "width:64px", "aria-label": m.nom})]);
  // Un missile dessiné à bord coûte plus que celui qu'il remplace ; débarqué, on n'en reprend que la moitié.
  const charger = bouton("Charger ainsi", () => envoyer({soute: Object.fromEntries(champs.map(([m, i]) => [m.cle, +i.value || 0]))})), compte = () => {
    const n = champs.reduce((s, [m, i]) => { const d = (+i.value || 0) - m.nombre; return s + (d > 0 ? d * m.supplement : -Math.floor(-d * m.supplement / 2)); }, 0);
    charger.textContent = "Charger ainsi" + (n > 0 ? `, ${n} crédits` : n < 0 ? `, ${-n} crédits rendus` : ""); charger.disabled = n > etat.credits; };
  for (const [, i] of champs) i.oninput = compte;
  return [el("h3", {textContent: `Tourelles (${a.places})`}), ...(a.places ? a.montees.map((k, i) => liste(k, Object.fromEntries(a.canons.map(c => [c.cle, fiche(c)])), v => monter(i, v), `Tourelle ${i + 1}`)) : [el("p", {className: "doux", textContent: "Aucune. Elles se posent au chantier."})]),
    el("h3", {textContent: `Soute à missiles (${a.total})`}), table(["Missile", "Dégâts", "Réserve", "Nombre"], champs.map(([m, i]) => { const l = ligne(m.nom + (m.politique ? " (politique)" : ""), m.degats ? m.degats + (m.tetes > 1 ? ` × ${m.tetes}` : "") : "aucun", `${m.dv.toLocaleString("fr")} km/s`, i); l.title = m.texte + (m.supplement ? ` ${m.supplement} crédits de plus que le missile de série.` : ""); return l; })),
    el("div", {className: "ligne"}, charger, bouton("Laisser faire l'armurier", () => envoyer({soute: {}, tourelles: []}))),
    ...missile(a.table),
    ...a.interdites.map(x => el("p", {className: "doux", textContent: `${x.nom} : nous saurions la servir, mais il faut un titre pour des ${x.manque}.`}))];
}
function amenagements(a) {
  const ce = (x, fin) => {
    const resume = el("div", {className:"ligne"}, el("span", {style:"flex:1", className:x.refus ? "doux" : ""},
      `${x.nom} : ${x.effet} %`.replace(/([a-zé.]) %$/, "$1"), x.refus ? `. Impossible, ${x.refus}.` : ""), fin);
    const f = x.technique;
    if (!f) return resume;
    const fiche = el("details", {className:"detail-bord"},
      el("summary", {textContent:"Fiche technique · " + x.nom}),
      el("p", {textContent:`${nombre(f.masse_kg)} kg · ${nombre(f.litres)} L`}));
    if (f.cycle) {
      const c = f.cycle;
      fiche.append(el("p", {textContent:f.dimensions_cm.join(" × ") + " cm · " + f.matieres.map(dire).join(", ")}),
        el("p", {textContent:"Raccords · " + f.raccords.map(dire).join(", ")}),
        el("p", {textContent:"Entretien · " + f.entretien}),
        el("b", {textContent:"Cycle nominal par charge triée"}),
        el("p", {textContent:`${c.composants} composants en ${c.heures} h. Travail de ${c.travail_kwh} kWh et auxiliaires de ${c.auxiliaires_kw} kW.`}),
        el("p", {className:"doux", textContent:"Données de conception. Disponibilité des moyens et production non vérifiées."}));
    }
    return el("div", {}, resume, fiche);
  };
  const quai = (cmd, x) => taper(`${cmd} ${x.id}`);
  return [el("h3", {textContent: `Aménagements (${a.prises} salles sur ${a.total})`}), ...(a.bord.length ? a.bord.map(x => ce(x, bouton("Débarquer", () => quai("debarrasser", x), {title: "Rend la moitié du prix de l'objet"}))) : [el("p", {className: "doux", textContent: "Rien d'ajouté pour l'instant."})]),
    el("details", {open: deplie.amenager, ontoggle: e => deplie.amenager = e.target.open}, el("summary", {textContent: `Installer (${a.choix.length})`}), a.choix.map(x => ce(x, bouton(`${x.prix.toLocaleString("fr")} crédits, ${x.jours} j`, () => quai("amenager", x), {disabled: !!x.refus || x.prix > etat.credits}))))];
}
const deplie = {amenager: false};
function boutonOffres(p) {
  return bouton("Missions du port (" + p.missions.length + ")", () => ouvrirSection("port", "offres-port"));
}
function port() {
  const p = etat.port;
  return [el("h2", {textContent: p.attend.choisie ? "Mission acceptée" : "Ordre en cours"}), el("p", {}, el("b", {textContent: p.attend.titre}), ` vers ${p.attend.vers}. `, p.attend.ordre),
    p.obstacles.length ? el("p", {className: "mal", textContent: "Départ impossible : " + p.obstacles.join(" ")}) : null,
    el("div", {className: "ligne"}, bouton("Partir", () => taper("partir"), {className: "fort", disabled: !!p.obstacles.length}), p.attend.choisie ? bouton("Rendre la mission", () => taper("renoncer")) : null, bouton("Réparer le vaisseau", () => taper("reparer")), bouton(`Finir les travaux (${p.travaux})`, () => taper("finir"), {disabled: !p.travaux})),
    boutonOffres(p),
    el("h3", {textContent: "Façon de voler"}), liste(p.auto ? "auto" : (p.vols.find(v => v.choisi) || {}).cle, {auto: "laisser faire le pilote", ...Object.fromEntries(p.vols.filter(v => !v.refus).map(v => [v.cle, v.texte]))}, v => taper("vol " + v), "Façon de voler"),
    p.auto && p.vols.some(v => v.choisi) ? el("p", {className: "doux", textContent: `Le pilote propose : ${p.vols.find(v => v.choisi).texte}.`}) : null, p.recommandation ? el("p", {textContent: p.recommandation}) : null, el("p", {className: "doux", textContent: p.fragile}), ...route(), ...ordres(), ...p.vols.filter(v => v.refus).map(v => el("p", {className: "doux", textContent: `Impossible : ${v.texte}. ${/^il faut/i.test(v.refus) ? v.refus[0].toUpperCase() + v.refus.slice(1) : "Il manque : " + v.refus}.`})),
    ...acceleration(), ...amenagements(p.amenagements), ...munitions(p.munitions), ...conduite(p.conduite), ...armement(p.armement), el("h3", {textContent: "Drones"}), bouton("Ouvrir l'atelier des drones", () => basculerAtelier(true)),
    el("h3", {id: "offres-port", tabIndex: -1, textContent: "Missions du port"}),
    !p.missions.length ? el("p", {textContent: "Aucune autre mission proposée à cette escale."})
      : el("p", {className:"doux", textContent: p.attend.choisie ? "Vous avez déjà accepté une mission."
        : "Accessibles avec ce bâtiment • " + p.missions.filter(m => !m.manque.length).length + " sur " + p.missions.length}),
    ...p.missions.map(m => el("article", {className:"offre"},
      el("div", {className:"ligne"}, el("h3", {textContent:m.titre}), el("span", {className:"prix", textContent:m.paie.toLocaleString("fr") + " crédits"})),
      el("p", {className:"doux", textContent:"Vers " + m.vers + " · Vol estimé " + (m.vol_estime == null ? "indisponible" : m.vol_estime + " j") + " · Délai à quai de base " + m.delai + " j"}),
      el("p", {textContent:m.ordre}), ...m.savoir.map(x => el("p", {textContent:x})),
      m.manque.length ? el("p", {className:"mal", textContent:"Hors de portée • " + m.manque.join(", ") + "."}) : null,
      el("div", {className:"ligne actions"},
        bouton("Accepter", async ev => {
          const touche = ev.currentTarget;
          touche.disabled = true;
          const ok = await taper("accepter " + m.n);
          if (touche.isConnected) touche.disabled = false;
          if (ok && !etat.refus) $("panneau").scrollTop = 0;
        }, {className: !p.attend.choisie && !m.manque.length ? "fort" : "", disabled:p.attend.choisie || !!m.manque.length}),
        bouton("Se renseigner", () => taper("renseignement verifier " + m.n), {title:"Un second avis, contre de l’influence ou des crédits"}))))];
}
function decision() {
  const d = etat.decision;
  if (d) {
    const disponible = etat.commandement_disponible;
    return [
      el("h2", {textContent: disponible ? "Votre décision" : "Décision en attente"}),
      disponible ? null : el("p", {className: "doux", role: "status",
        textContent: "Commandement indisponible. Le temps peut avancer sans réponse."}),
      el("p", {textContent: d.texte}),
      ...(d.audiences || []).map(x => el("div", {className: "prop plat"},
        el("b", {textContent: x.nom}), el("span", {textContent: `« ${x.dit} »`}))),
      el("div", {className: "choix"}, d.choix.map(c => {
        const detail = c.obstacle || c.prix;
        const texte = c.texte + (c.combat ? "  [combat]" : "") + (detail ? `  (${detail})` : "");
        return bouton(texte, () => taper(String(c.n)), {disabled: !disponible || !!c.obstacle});
      }))
    ];
  }
  return [el("h2", {textContent: "Dernière réponse"}), ecrit(etat.console.at(-1) || "Rien encore.")];
}

/* ---------- Plan ---------- */
const carte = $("carte"), rendu = new Rendu(carte, {style, fondTransparent:true, clic: cliquer, survol: survoler, change: () => { $("menu").hidden = true; sale = true; }});
rendu.legendes = true;
$("legendes").onclick = () => {
  rendu.legendes = !rendu.legendes;
  $("legendes").setAttribute("aria-pressed", rendu.legendes);
  sale = true;
};
let sale = true, dessine = 0, viseScene = null;
let enVolume = false, isolerVolume = false;
const volume = creerVueVolume($("volume"), (visee, point) => {
  if (!visee) { $("menu").hidden = true; return; }
  if (visee.nom) { choisir(visee.nom); return; }
  const [x, y, z] = visee.case;
  changerEtage(z);
  cliquer(x + .5, y + .5, point, visee.exterieur);
}, () => {
  $("menu").hidden = true;
  sale = true;
});
function choisirInterieur(troisDimensions) {
  tactiqueSeule = false;
  interieurSeul = etat.mode === "bataille";
  surCarte = surAlentours = ouvert = false;
  enVolume = troisDimensions;
  $("menu").hidden = true;
  sale = true;
  afficher();
  if (!enVolume) taille();
}
$("vue2d").onclick = () => choisirInterieur(false);
$("agrandir-tactique").onclick = () => {
  interieurSeul = false;
  tactiqueSeule = !tactiqueSeule;
  sale = true;
  afficher();
};
$("vue3d").onclick = () => choisirInterieur(true);
document.querySelectorAll("[data-volume]").forEach(b => b.onclick = () => {
  volume.tourner(+b.dataset.volume, 0);
});
$("dessus-volume").onclick = () => volume.dessus();
$("recadrer-volume").onclick = () => volume.recadrer();
for (const id of ["parois-volume", "exterieur-volume"]) {
  $(id).onclick = () => {
    const actif = $(id).getAttribute("aria-pressed") !== "true";
    const masque = actif && id === "parois-volume";
    const entier = actif && id === "exterieur-volume";
    $("parois-volume").setAttribute("aria-pressed", masque);
    $("exterieur-volume").setAttribute("aria-pressed", entier);
    volume.habiller(masque, entier);
  };
}
$("coupe-volume").onclick = () => {
  isolerVolume = !isolerVolume;
  $("coupe-volume").setAttribute("aria-pressed", isolerVolume);
  $("menu").hidden = true;
  sale = true;
};
new ResizeObserver(() => { sale = true; }).observe($("volume"));
function taille() { const p = carte.parentElement; if (!p.clientWidth || !rendu.plan) return; const f = rendu.dpr; rendu.taille(Math.round(p.clientWidth * f), Math.round(p.clientHeight * f)); sale = true; }
new ResizeObserver(taille).observe(carte); addEventListener("resize", taille);
document.querySelectorAll("[data-zoom]").forEach(b => b.onclick = () => {
  const facteur = b.dataset.zoom === "0" ? 0 : b.dataset.zoom === "+" ? 1.4 : 1 / 1.4;
  if (!$("volume").hidden) volume.zoomer(facteur);
  else if (facteur) rendu.zoomer(facteur);
  else rendu.toutVoir();
});
function animer(dt, t) {
  if (!etat || etat.accueil) return;
  if (surCarte && etat.carte && etat.mode !== "scene") return animerCarte(dt);
  if (surAlentours && etat.alentours && etat.mode === "bord") { if (sale) { sale = false; dessinerAlentours(); } return; }
  if (etat.mode === "bataille") { if (sale) { sale = false; if (!$("combat").hidden) tactique(); if (!tactiqueSeule && rendu.plan) dessinerBord(); } return; }
  if (!rendu.plan) return;
  // Les gens marchent toujours à leur pas : quand les heures défilent, on ne montre qu'une partie de leurs trajets.
  const pas = dt / 1000 * (vitesse > 10 ? 7 : 5);
  for (const g of Object.values(gens)) { if (!g.route.length && g.but && (g.but[0] !== g.x || g.but[1] !== g.y)) { g.route = trajet(g, g.but); if (!g.route.length) { [g.x, g.y] = g.but; sale = true; } } let reste = pas; while (g.route.length && reste > 0) { const [a, b] = g.route[0], d = Math.hypot(a - g.x, b - g.y); sale = true; if (a !== g.x || b !== g.y) g.sens = Math.abs(a - g.x) > Math.abs(b - g.y) ? a > g.x ? "droite" : "gauche" : b > g.y ? "bas" : "haut"; if (d <= reste) { g.x = a; g.y = b; g.route.shift(); reste -= d; } else { g.x += (a - g.x) / d * reste; g.y += (b - g.y) / d * reste; reste = 0; } } }
  if (etat.mode === "bord" && etat.objets.feux.length && !calme && t - dessine > 60) sale = true;
  if (sale && t - dessine > 30) { sale = false; dessine = t; if (etat.mode === "bord") dessinerBord(); else if (etat.mode === "scene") dessinerScene(); }
}
function jeton(x, y, couleur, lettres, marque, n = 1) {
  const g = rendu.g, T = rendu.T, r = Math.max(5 * rendu.dpr, T * .42), a = rendu.px(x + .5), b = rendu.py(y + .5);
  if (marque) { g.strokeStyle = marque; g.lineWidth = Math.max(2, r * .22); g.beginPath(); g.arc(a, b, r * 1.3, 0, 7); g.stroke(); }
  disque(g, a, b + r * .15, r, "#0008"); disque(g, a, b, r, couleur); g.strokeStyle = "#14161c"; g.lineWidth = Math.max(1, r * .12); g.beginPath(); g.arc(a, b, r, 0, 7); g.stroke();
  if (r > 6) { g.fillStyle = "#14161c"; g.font = `700 ${Math.round(r * (lettres.length > 2 ? .8 : 1))}px system-ui,sans-serif`; g.textAlign = "center"; g.textBaseline = "middle"; g.fillText(lettres, a, b + r * .06); }
}
$("versCarte").onclick = () => basculerCarte(!surCarte);
document.querySelectorAll("[data-ciel]").forEach(b => b.onclick = () => ({"+": () => zoomerCarte(1.5), "-": () => zoomerCarte(1 / 1.5), voyage: cadrerVoyage, proche: cadrerProche, 0: cadrerTout})[b.dataset.ciel]());
function trajet(de, [bx, by]) {
  const l = rendu.plan.largeur, passe = (x, y) => rendu.s(x, y)?.franchissable, a = Math.round(de.x) + Math.round(de.y) * l, b = bx + by * l, avant = new Map([[a, -1]]), file = [a];
  for (let i = 0; i < file.length && !avant.has(b); i++) { const k = file[i], x = k % l, y = (k - x) / l; for (const [u, v] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) if (passe(x + u, y + v) && !avant.has(k + u + v * l)) { avant.set(k + u + v * l, k); file.push(k + u + v * l); } }
  const r = []; if (avant.has(b)) for (let k = b; k !== a; k = avant.get(k)) r.push([k % l, Math.floor(k / l)]); return r.reverse();
}
function silhouette(q, p, n, nombre) {
  const ecart = (n - (nombre - 1) / 2) * Math.min(.49, 1 / nombre);
  const g = rendu.g, T = rendu.T, X = rendu.px(p.x + .5 + ecart), Y = rendu.py(p.y + 1 - (n%2) * .075), marque = q.nom === choisi ? "#ffffff" : q.repos ? "#ff7d5c" : q.nom === etat.capitaine ? "#f0c75e" : null;
  if (T < LOIN * rendu.dpr) return jeton(p.x + n * .28, p.y - n * .22, METIERS[q.specialite] || "#999", "", marque);
  if (!p.route.length && /^a fermé sa porte/i.test(q.fait)) { if (n) return; rond(g, X - T * .3, Y - T * .9, T * .6, T * .84, T * .06, "#6b4a3a"); disque(g, X + T * .18, Y - T * .45, T * .05, "#f0c75e"); return; }
  const couche = !p.route.length && allonge(q.fait), lit = /infirmerie/.test(q.fait), pas = p.route.length ? (Math.floor((p.x + p.y) * 2.2) & 1 ? "marche1" : "marche2") : "debout";
  g.lineJoin = "round"; if (marque) { g.strokeStyle = marque; g.lineWidth = Math.max(2, T * .07); g.beginPath(); g.ellipse(X, Y - T * .06, T * .46, T * .2, 0, 0, 7); g.stroke(); }
  const [, haut] = dessinerPersonne(g, q.nom, q.specialite, X, Y, T, {illustre: style !== "tuiles", sens: p.sens || "bas", pose: couche ? "couche" : pas, lit, chef: q.nom === etat.capitaine, blesse: q.repos > 0, age: q.dossier.age || 35});
  if (q.porte && !couche) dessinerObjet(g, q.porte.objet, X + (p.sens === "gauche" ? -.3 : p.sens === "droite" ? .3 : 0) * T, Y - T * .3, T * .7, 1);
  const signe = /^(dort|somnole)/i.test(q.fait) ? "z" : /^(bavarde|parle)/i.test(q.fait) ? "…" : /^(répare|bricole)/i.test(q.fait) ? "⚒" : /^(soigne|porte) /i.test(q.fait) ? "+" : null;
  if (signe && !p.route.length) { g.font = `700 ${Math.round(T * .5)}px system-ui,sans-serif`; g.textAlign = "center"; g.textBaseline = "middle"; g.lineWidth = T * .1; g.strokeStyle = "#14161c"; g.strokeText(signe, X + T * .42, haut + T * .12); g.fillStyle = signe === "+" ? "#ff7d5c" : "#f5f1e8"; g.fillText(signe, X + T * .42, haut + T * .12); }
  if (rendu.legendes && (q.nom === choisi || nombre === 1 && T > 46 * rendu.dpr)) { g.font = `600 ${Math.max(11 * rendu.dpr, T * .3)}px system-ui,sans-serif`; g.textAlign = "center"; g.textBaseline = "top"; g.lineWidth = 3 * rendu.dpr; g.strokeStyle = "#14161c"; g.strokeText(q.nom, X, Y + T * .08); g.fillStyle = "#f5f1e8"; g.fillText(q.nom, X, Y + T * .08); }
}
function dessinerBord() {
  if (!$("volume").hidden && planRecu && etat.gens) {
    volume.dessiner(planRecu, volumesPlan, etat.gens.map(g => ({nom: g.nom, case: g.case, vu: g.vu,
      choisi: g.nom === choisi, couche: allonge(g.fait), couleur: METIERS[g.specialite] || "#a3a8b5"})),
      etat.objets.feux, isolerVolume ? etage : null);
    return;
  }
  if (!rendu.T) taille(); if (!rendu.T) return; rendu.fond(); if (!etat.gens) return;
  if (etat.vitrine && etat.vitrine !== "flotte") return dessinerChantier();
  const {g, T} = rendu, loin = T < LOIN * rendu.dpr;
  if (!loin) { const vues = {}; for (const p of etat.objets.piles.filter(p => surEtage(p.case))) { const c = p.case.join(), n = vues[c] = (vues[c] || 0) + 1; if (p.range && n > 2) continue; dessinerObjet(g, p.objet, rendu.px(p.case[0] + (p.range ? .28 + .44 * (n - 1) : .5)), rendu.py(p.case[1] + (p.range ? .97 : .9)), p.range ? T * .62 : T, p.nombre, p.id); } }
  if (etat.postes?.eclairage === "alerte") {
    g.save(); g.fillStyle = "rgba(175, 26, 22, .18)"; g.fillRect(0, 0, carte.width, carte.height); g.restore();
  }
  dessinerVoile(); rendu.passages(); if (rendu.legendes) rendu.etiquettesMateriel();
  const pile = new Map();
  for (const g of [...etat.gens].sort((a, b) => (gens[a.nom]?.y || 0) - (gens[b.nom]?.y || 0))) {
    const p = gens[g.nom];
    if (!p || p.z !== etage || (g.vu && p.route.length)) continue;
    const cle = Math.round(p.x) + "," + Math.round(p.y);
    if (!pile.has(cle)) pile.set(cle, []);
    pile.get(cle).push(g);
  }
  for (const groupe of pile.values()) groupe.forEach((g, n) => {
    if (g.vu) rendu.g.globalAlpha = g.nom === choisi ? .6 : .28;
    silhouette(g, gens[g.nom], n, groupe.length);
    rendu.g.globalAlpha = 1;
  });
  for (const f of etat.objets.feux) if ((f.length > 3 ? f[2] : 0) === etage) dessinerFeu(g, rendu.px(f[0] + .5), rendu.py(f[1] + .95), T, f.at(-1), calme ? 0 : performance.now());
  dessinerCameras();
  for (const p of rendu.pieces) { if (!p.cases.length) continue; const feu = etat.objets.alarmes.includes(p.cle); if (feu) rendu.contour(p, "#ff7d5c"); if (!p.automatise && (feu || (rendu.legendes && p.cases.length > 5))) rendu.etiquette(p, feu ? [`${p.nom} : alarme incendie`, `${p.nom} : au feu`, "Au feu"] : [p.nom], feu); }
}
function cliquer(x, y, point = [rendu.px(x) / rendu.dpr, rendu.py(y) / rendu.dpr], exterieur = false) {
  if (etat.mode === "scene") { const p = rendu.piece(Math.floor(x), Math.floor(y)); if (p) { viseScene = p.cle; vus.delete("ordresScene"); sale = true; afficher(); } return; }
  if (etat.vitrine === "chantier") return poserIci(Math.floor(x), Math.floor(y)); if (etat.vitrine && etat.vitrine !== "flotte") return; if (poserCamera(Math.floor(x), Math.floor(y))) return;
  const a = Math.floor(x), b = Math.floor(y), menu = $("menu"), ici = exterieur ? [] : etat.gens.filter(g => gens[g.nom]?.z === etage && Math.hypot(gens[g.nom].x + .5 - x, gens[g.nom].y + .5 - y) < .95), t = exterieur ? rendu.s(a,b) || rendu.e(a,b) : rendu.e(a,b) || rendu.s(a,b);
  if (!t && !ici.length) { menu.hidden = true; return; }
  if (deplace != null) { const id = deplace; deplace = null; menu.hidden = true; ranger(id, {case: caseIci(a, b)}); return; }
  const r = [];
  for (const g of ici) r.push(bouton(`Voir ${g.nom}`, () => choisir(g.nom)));
  if (t) { r.push(el("div", {className:"qui"}, illustrations.vignette(t.type),
      el("span", {className: "doux", textContent: `${t.nom}, ${t.etat == null ? "état non observé" : pct(t.etat)}`})));
    const matiere = MATERIAUX[t.materiau]?.nom || t.materiau;
    const montage = carene.technologie(planRecu, t);
    if (matiere) r.push(el("div", {className:"matiere"}, carene.echantillon(t.materiau), matiere));
    const lisible = s => ({haute_temperature:"haute température", helium3:"hélium 3",
      recuperation:"récupération", ecran:"écran", deuterium:"deutérium"})[s] || s.replaceAll("_", " ");
    if (montage.procede) r.push(el("small", {textContent:"Procédé · "+lisible(montage.procede)}));
    for (const {axe, valeur, couleur} of montage.composants) {
      const repere = el("i", {"aria-hidden":"true"});
      repere.style.backgroundColor = couleur || montage.accent;
      r.push(el("small", {className:"composant"}, repere, premiere(lisible(axe))+" · "+lisible(valeur)));
    }
    if (exterieur && rendu.s(a,b)) {
      r.push(bouton("Voir ce pont en coupe", () => {
        $("exterieur-volume").click();
        if (!isolerVolume) $("coupe-volume").click();
      }));
    } else {
      if (rendu.s(a, b)?.trappe) r.push(bouton("Trappe : voir l'étage du dessous", () => changerEtage(etage - 1)));
      if (rendu.s(a, b)?.type === "echelle") r.push(bouton("Échelle : voir l'étage du dessus", () => changerEtage(etage + 1)));
      const ordre = (quoi, ensuite) => { menu.hidden = true; homme("ordonner", choisi, {ordre: {quoi, case: caseIci(a, b)}, ensuite}); };
      if (rendu.s(a, b)?.franchissable) r.push(bouton(`${choisi} : aller ici`, () => ordre("aller")), bouton(`${choisi} : y aller ensuite`, () => ordre("aller", true)));
      if (t.etat != null && t.etat < (t.type === "recycleur" ? 850 : 600)) r.push(bouton(`${choisi} : réparer`, () => ordre("reparer")), bouton(`${choisi} : réparer ensuite`, () => ordre("reparer", true)));
      if (t.couche === "equipement") r.push(bouton("Voir sa fiche", () => { menu.hidden = true; taper("fiche " + caseIci(a, b).join()); }), bouton(`${choisi} : bidouiller`, () => ordre("bidouiller")), t.modifs?.some(m => m.copie && !m.sain) ? bouton(`${choisi} : inspecter`, () => ordre("inspecter")) : null); }
  }
  if (!exterieur) {
    for (const p of etat.objets.piles.filter(p => p.case[0] === a && p.case[1] === b && surEtage(p.case))) r.push(el("span", {className: "doux", textContent: `${p.nom} × ${p.nombre}, ${pct(p.etat)}`}), p.range ? null : bouton(`${choisi} : ranger`, () => { menu.hidden = true; ranger(p.id); }));
    if (etat.objets.alarmes.length) r.push(bouton(`${choisi} : combattre le feu`, () => { menu.hidden = true; homme("ordonner", choisi, {ordre: {quoi: "eteindre"}}); }), bouton("Vider cette pièce de son air", () => { menu.hidden = true; demander({type: "homme", action: "purger", case: caseIci(a, b)}); }));
  }
  menu.replaceChildren(...r.filter(Boolean)); menu.hidden = false; const v = $("vue"); menu.style.left = Math.max(4, Math.min(v.clientWidth - 238, point[0] + 12)) + "px"; menu.style.top = Math.max(4, Math.min(v.clientHeight - menu.offsetHeight - 6, point[1] + 8)) + "px"; menu.querySelector("button")?.focus();
}

/* ---------- Scènes à bord : abordage, assaut, pourparlers ---------- */
function placerCarte(ou) { if (carte.parentElement !== ou) { ou.prepend(carte); ou.append($("menu")); const z = document.querySelector("[data-zoom]").parentElement; ou.append(z); taille(); } }
function afficherScene() {
  const s = etat.scene; placerCarte($("vueScene")); $("titre").textContent = s.titre;
  $("heure").textContent = `Jour ${etat.jour} · ${heure(etat.minute)} ${String(etat.seconde).padStart(2, "0")} s`;
  $("resume").textContent = [s.minute == null ? "" : `Scène, minute ${s.minute} sur ${s.duree}`, s.materiel].filter(Boolean).join(" · "); sale = true;
  fil("filScene", s.journal.length ? s.journal.map(t => [t]) : etat.console.slice(-4).map(t => [t]));
  const dits = {pourparlers: [["Promettre", "promettre"], ["Prouver", "prouver"], ["Menacer", "menacer"], ["Rompre", "rompre"]],
    approche: [["Avancer", "avancer"], ["Tirer sur ce côté", "tirer"], ["S'amarrer", "amarrer"], ["Tourner au nord", "tourner nord"], ["à l'est", "tourner est"], ["au sud", "tourner sud"], ["à l'ouest", "tourner ouest"], ...(s.hacker ? [["Brouiller", "brouiller"], ["Pirater", "pirater"]] : []), ...(s.drones ? [["Drones : éclairer", "drones eclairer"], ["frapper", "drones frapper"], ["escorter", "drones escorter"]] : []), ["Renoncer", "renoncer"]]}[s.genre];
  const reponse = etat.console.filter(t => !t.includes("####")).at(-1) || "";
  maj("ordresScene", [s, viseScene, etat.console.at(-1), etat.commandement_disponible], () => dits ? [ecrit(etat.console.at(-1) || ""), el("div", {className: "ligne"}, dits.map(([t, c]) => bouton(t, () => taper(c)))), s.voix ? el("div", {className: "ligne", style: "margin-top:8px"}, "Qui parle : ", ...s.voix.map(v => bouton(v, () => taper("voix " + v), {"aria-pressed": v === s.parle}))) : null] : ordresScene(s));
  maj("commandesScene", [reponse], () => { const i = el("input", {placeholder: "Commande, ou « aide »", "aria-label": "Commande", autocomplete: "off"}); return [el("h2", {textContent: "Réponse"}), dits ? null : ecrit(reponse), el("form", {className: "saisie", onsubmit: ev => { ev.preventDefault(); const v = i.value.trim(); if (v) { i.value = ""; i.blur(); taper(v); } }}, i, bouton("Envoyer", null, {type: "submit"}))]; });
}
function ordresScene(s) {
  const lieu = s.lieux.find(l => l.cle === viseScene), r = [];
  if (s.question) r.push(el("div", {className: "prop"}, el("b", {textContent: `À décider, ${s.question.reste} min`}), el("span", {textContent: s.question.texte})), el("div", {className: "choix", style: "margin-bottom:10px"}, s.question.reponses.map((x, i) => bouton(x, () => taper(`repondre ${i + 1}`)))));
  r.push(el("p", {className: "doux", textContent: "Fixez le but, les chefs font le reste. Cliquez un compartiment sur le plan pour le viser."}), el("p", {}, el("b", {textContent: "Lieu visé : "}), lieu ? `${lieu.nom}, ` + (lieu.automates == null ? "rien de connu" : `${lieu.automates} automates` + (lieu.age ? `, vus il y a ${lieu.age} min` : "")) : "aucun"),
    lieu ? el("div", {className: "ligne"}, s.central.map(x => bouton({verrouiller: "Verrouiller ses portes", ouvrir: "Ouvrir ses portes", brouiller: "Brouiller les automates", pirater: "Pirater ses portes"}[x], () => taper(`${x} ${lieu.numero}`)))) : null);
  for (const g of s.groupes) { r.push(el("h3", {textContent: `Groupe ${g.id}, mené par ${g.chef} : ${g.ordre}`}));
    r.push(...s.equipes.filter(q => q.groupe === g.id).map(q => el("p", {}, el("b", {textContent: q.id + " "}), q.gens.map(x => el("span", {className: x.sante > 400 ? "" : "mal", textContent: `${x.nom} ${pct(x.sante)}  `})), q.robots ? `${q.robots} robots` : "")));
    r.push(el("div", {className: "ligne"}, Object.entries(s.ordres).map(([k, t]) => bouton(t, () => taper(`${g.id} ${k}` + (k === "tenir" || k === "porter" ? ` ${lieu.numero}` : "")), {disabled: (k === "tenir" || k === "porter") && !lieu}))),
      el("div", {className: "ligne", style: "margin-top:5px"}, s.consignes.map(k => bouton({prudent: "prudents", normal: "consigne normale", coute: "coûte que coûte"}[k], () => taper(`${g.id} ${k}`), {"aria-pressed": g.consigne === k})), bouton("Diviser", () => taper(`diviser ${g.id}`)), s.groupes.length > 1 ? bouton("Réunir", () => taper(`reunir ${g.id}`)) : null)); }
  r.push(el("div", {className: "ligne", style: "margin-top:12px"},
    s.auto ? bouton("Fin de minute de la scène", () => taper(s.auto), {disabled: !etat.commandement_disponible}) : null,
    bouton(s.genre === "assaut" ? "Replier tout le monde" : "Cesser le combat", () => taper("rendre"))));
  return r;
}
const metiers = {}, metierDe = nom => metiers[nom];
const petit = (c, couleur, dessin) => rendu.T < LOIN * rendu.dpr ? jeton(c.x, c.y, couleur, "") : dessin(rendu.px(c.x + .5), rendu.py(c.y + 1));
function dessinerScene() {
  if (!rendu.T) taille(); if (!rendu.T) return; rendu.fond(); const s = etat.scene, g = rendu.g, T = rendu.T; if (!s || !s.lieux) return;
  for (const l of s.lieux) { const p = rendu.pieces[l.cle]; if (!p || !p.cases.length) continue;
    if (!l.vu) for (const c of p.cases) carre(g, rendu.px(c.x), rendu.py(c.y), T, T, l.explore ? "#0a0b0f8c" : "#0a0b0fe0");
    if (l.but) { g.strokeStyle = "#f0c75e"; rendu.contour(p); }
    if (l.cle === viseScene) rendu.contour(p);
    const cases = p.cases.filter(c => rendu.franchissable(c.x, c.y)); let i = 0; const rang = cases.map((c, k) => [bruit(c.x, c.y, 11), k]).sort((a, b) => a[0] - b[0]), place = () => cases[rang[i++ % (rang.length || 1)]?.[1]] || p.cases[0];
    for (const q of s.equipes) if (q.lieu === l.cle && q.gens.some(x => x.sante > 400)) { for (const x of q.gens) { const c = place(), f = metierDe(x.nom); petit(c, "#6fb7ff", (X, Y) => dessinerPersonne(g, x.nom, f, X, Y, T, {pose: x.sante > 400 ? "debout" : "couche", blesse: x.sante < 700})); } for (let k = 0; k < q.robots; k++) { const c = place(); petit(c, "#74c9b4", (X, Y) => dessinerRobot(g, X, Y, T, "#74c9b4", "#e8fbf8")); } }
    for (let k = 0; k < (l.automates || 0); k++) { const c = place(); petit(c, l.age ? "#7d4a42" : "#ff6b57", (X, Y) => dessinerRobot(g, X, Y, T, "#7d2f28", "#ffd05c", l.age)); }
    rendu.etiquette(p, [l.nom], l.automates > 0); }
  for (const [c, x] of [["#ff6b57", s.ouvertes], ["#f0c75e", s.verrous], ["#ffffff", s.percees]]) for (const [a, b] of x.filter(surEtage)) { g.strokeStyle = c; g.lineWidth = Math.max(2, T * .12); g.strokeRect(rendu.px(a) + 2, rendu.py(b) + 2, T - 4, T - 4); }
}

/* ---------- Combat spatial ---------- */
let echelle = 0, suiviEchelle = true; const tir = {};
const SORTIS = {detruit: "détruit", rupture: "a rompu", retourne: "vous obéit", treve: "a cessé le feu", croisement: "au large"};
const FINS = {rupture: "L'adversaire rompt", detruit: "L'adversaire est détruit", retourne: "L'adversaire vous obéit", croisement: "Vous êtes passés", treve: "Cessez-le-feu", reddition: "Vous vous êtes rendus", perdu: "Le vaisseau ne répond plus"};
function afficherCombat() {
  const b = etat.bataille; sale = true; const face = b.adverses.filter(a => !a.fin).length; $("titre").textContent = `${b.exercice ? "Exercice" : "Combat"} : ${b.adverses.length > 1 && face > 1 ? face + " contacts" : b.adversaire}`; $("heure").textContent = "T+" + duree(b.t);
  $("resume").textContent = b.fin ? FINS[b.fin] : `${face > 1 ? b.adversaire + " à " : ""}${km(b.distance)}, ${b.vitesse == null ? "vitesse inconnue" : b.vitesse.toLocaleString("fr") + " km/s"}. ` + (b.vitesse == null ? "Croisement indéterminé." : b.croisement.dans ? `Croisement dans ${duree(b.croisement.dans)}, à ${km(b.croisement.distance)}.` : "Il s'éloigne.");
  maj("propositions", [b.propositions, b.fin, b.retour], () => b.fin ? [el("h2", {textContent: FINS[b.fin]}), ...b.retour.map(t => el("p", {textContent: t})), el("p", {textContent: "Le temps peut continuer sans clôture. Les appareils encore dehors restent à récupérer."}), ...(b.fin === "perdu" && b.drones.nombre ? [bouton("Abandonner les appareils non récupérés", () => { if (confirm("Confirmer l’abandon des appareils encore dehors ?")) combat("quitter"); })] : [])]
    : [el("h2", {textContent: "Vos officiers proposent"}), ...(b.propositions.length ? b.propositions.map(p => el("div", {className: "prop"}, el("span", {}, el("b", {textContent: `${p.qui} : `}), p.texte), el("span", {className: "doux", textContent: p.raison}), el("div", {className: "ligne"}, bouton("Valider", () => combat("valider", {id: p.id}), {className: "fort"}), bouton("Refuser", () => combat("refuser", {id: p.id}))))) : [el("p", {className: "doux", textContent: "Rien pour l'instant. Tout ordre que vous donnez vous-même prime pendant une minute sur l'avis du pupitre."})])]);
  fil("filCombat", b.journal.slice(-50).map(([t, x]) => [`${duree(t)}  ${x}`, /nous touche|Impact|touché·e|SURCHAUFFE|PIRATAGE|Départ de missiles|perdu/.test(x) ? "mal" : /au but|touche :/.test(x) ? "bon" : ""]));
  if (!$("p-tir")) $("panneaux").replaceChildren(...["salves", "tir", "manoeuvre", "corps", "drones", "montures", "pupitres", "defense", "machines", "capteurs", "regards", "electronique", "ondes", "modules"].map(k => el("div", {id: "p-" + k, className: "bloc" + (/pupitres|salves|montures|capteurs|ondes/.test(k) ? " large" : "")})));
  panneaux(b);
}
const liste = (valeur, choix, envoyer, nom) => { const s = el("select", {"aria-label": nom, onchange: () => { const v = s.value; s.blur(); envoyer(v); }}, Object.entries(choix).map(([k, t]) => el("option", {value: k, textContent: t.nom || t, title: t.texte || "", selected: k === String(valeur)}))); return s; };
const eteinte = s => el("span", {}, s.reperee ? el("b", {className: "mal", textContent: "éteinte, mais repérée "}) : "éteinte ", bouton("Allumer", () => forcer("tir", {salve: s.id}), {title: "Elle part de là où elle est, sans attendre les autres."}),
  ...(s.gaz ? ["gauche", "droite"].map(c => bouton(`Écarter à ${c}`, () => forcer("tir", {salve: s.id, ecarter: c}), {title: "Un souffle de gaz froid, une seule fois : elle dérive sans se montrer."})) : []));
function panneaux(b) {
  const vifs = b.adverses.filter(a => !a.fin), aPlusieurs = vifs.length > 1, celle = b.adverses.find(a => a.vise), noms = Object.fromEntries(vifs.map(a => [a.id, a.nom]));
  const viser = (valeur, envoyer, nom) => liste(valeur ?? "", {"": "cible du bord", ...noms}, v => envoyer(v || null), nom);
  const contacts = () => b.adverses.length < 2 ? [ligne(el("b", {style: "color:var(--eux)", textContent: b.adversaire}), km(b.distance) + (b.lui.flou ? ` ± ${km(b.lui.flou)}` : ""), b.lui.etat, "", b.vitesse == null ? "indéterminé" : b.croisement.dans ? duree(b.croisement.dans) : "s'éloigne", b.lui.defense != null ? `en arrête ${b.lui.defense}` : "?", b.lui.controle ? `piraté à ${pct(b.lui.controle)}` : "")]
    : b.adverses.map(a => ligne(el("b", {style: `color:var(--${a.fin ? "doux" : CAMP[a.avis][0]})`, textContent: a.nom, title: `${a.avis_nom}, ${a.source}`}), km(a.distance) + (a.flou ? ` ± ${km(a.flou)}` : ""), a.fin ? SORTIS[a.fin] : a.etat, "", a.fin ? "" : a.vitesse_connue === false ? "indéterminé" : a.croisement.dans ? duree(a.croisement.dans) : "s'éloigne",
      a.fin ? "" : a.vise ? el("b", {textContent: "cible du bord"}) : bouton("Viser", () => forcer("tir", {viser: a.id}), {title: a.avis === "ami" ? "C'est l'un des nôtres. Vos officiers n'ouvriront pas le feu d'eux-mêmes ; si vous l'ordonnez, il deviendra un ennemi, et cela se saura." : "Le bord manœuvre, tire et regarde d'abord vers la cible désignée."}), a.controle ? `piraté à ${pct(a.controle)}` : ""));
  const q = b.electronique, C = choixCombat, fini = !!b.fin, titre = (t, p) => el("h2", {}, t, p ? el("span", {className: "doux", style: "font-weight:400", textContent: `  ${p.qui}, ${pct(p.aisance)}` + (p.force ? `  (votre ordre tient encore ${p.force} s)` : "")}) : ""), pup = k => b.pupitres.find(p => p.cle === k), court = p => [p.qui, p.aisance, p.force > 0];
  if (!C) return;
  maj("p-pupitres", [b.pupitres.map(p => ({...p, force: 0})), b.ia, b.gens], () => [el("h2", {textContent: "Pupitres"}), el("p", {className: "doux", textContent: b.ia.muette ? "L'IA de bord est isolée : l'équipage tient tout à la main." : b.ia.competence ? `IA de bord : ${b.ia.nom}. Elle peut tenir les pupitres où son nom apparaît.` : "Aucune IA à bord : elle viendrait avec la technologie."}),
    table(["Pupitre", "Tenu par", "Aisance", "Consigne"], b.pupitres.map(p => ligne(p.nom, p.mode === "ia" ? el("span", {className: "ia", textContent: "L'IA"}) : liste(p.uid, Object.fromEntries(b.gens.filter(g => g.valide).map(g => [g.uid, `${g.nom}, ${dire(g.metier)}`])), v => combat("affecter", {pupitre: p.cle, uid: b.gens.find(g => String(g.uid) === v)?.uid}), "Qui tient : " + p.nom), el("span", {}, barre(p.aisance), " " + pct(p.aisance) + (p.arrive ? `, au pupitre dans ${p.arrive} s` : "")), liste(p.mode, Object.fromEntries(Object.entries(C.modes).filter(([k]) => k === "ia" ? p.ia : k !== "officier" || p.officier)), v => combat("confier", {pupitre: p.cle, mode: v}), "Consigne : " + p.nom))))]);
  maj("p-salves", [b.salves.map(s => [s.id, s.echos, s.vrais, s.arrivee, s.vises, s.distance, s.reserve, s.froid, s.retour, s.reperee, s.gaz, s.guidee, s.guidee === false && s.detruite, s.contre]), b.adverses.map(a => [a.etat, a.distance, a.vise, a.fin, a.controle, a.flou, a.avis]), b.lui.etat, b.distance, b.lui.controle], () => [el("h2", {textContent: "Contacts et salves"}),
    table(["", "Distance", "Échos, état", "Vrais", "Arrivée", aPlusieurs ? "Vise, ou visés par" : "Visés par", "Réserve"], [...contacts(),
      ...b.salves.map(s => ligne(el("b", {style: `color:var(--${s.camp === "nous" ? "nous" : CAMP[s.camp]?.[0] || "eux"})`, textContent: s.id + (s.camp !== "nous" && s.contre ? ` vers ${s.contre}` : ""), title: s.charge}), km(s.distance), s.echos, s.vrais ?? "?", s.guidee === false ? el("span", {className: "mal", textContent: `non guidée, se détruit dans ${duree(s.detruite)}`}) : s.froid ? eteinte(s) : s.retour ? "se retourne" : s.arrivee == null ? "passe au large" : duree(s.arrivee), s.camp === "nous" && aPlusieurs && s.guidee ? liste(s.contre, noms, v => forcer("tir", {salve: s.id, contre: v}), "But de la salve " + s.id) : s.vises ? `${s.vises} contre-missiles` : "", s.reserve != null ? `${s.reserve}\u00a0%` : ""))])]);
  const prets = b.tubes.filter(x => !x).length, attend = Math.min(...b.tubes.filter(x => x), 1e9);
  maj("p-tir", [b.hors_axe > b.axe && b.hors_axe, b.orientables, b.soute, prets, attend < 1e9 && !prets ? Math.ceil(attend / 5) : 0, b.guides, court(pup("tir")), b.salves.some(s => s.froid), aPlusieurs && Object.keys(noms).join(), fini], () => { const champs = b.soute.map(m => { const i = el("input", {type: "number", min: 0, max: Math.min(m.nombre, b.tubes.length), value: tir[m.cle] || 0, "aria-label": m.nom, oninput: () => tir[m.cle] = +i.value}); return [m, i]; }), regime = el("select", {"aria-label": "Régime", onchange: () => { tir.regime = regime.value; regime.blur(); }}, Object.entries(C.regimes).map(([k, t]) => el("option", {value: k, textContent: t.nom, title: t.texte, selected: k === (tir.regime || "croisiere")})));
    return [titre("Tubes et soute", pup("tir")), table(["Missile", "Soute", "Tirer"], champs.map(([m, i]) => { const l = ligne(m.nom, String(m.nombre), i); l.title = `${m.texte}. ${m.degats} de dégâts${m.tetes > 1 ? ` × ${m.tetes}` : ""}, ${m.acc * 100} g environ, ${m.dv} km/s de réserve` + (m.eclate ? `, agit à ${m.eclate} km` : ""); return l; })), el("p", {className: "doux", style: "margin-top:6px", textContent: `Tubes prêts : ${prets} sur ${b.tubes.length}` + (prets ? "" : `, le premier dans ${duree(attend)}`) + `. Vous en guidez ${b.guides} à la fois. ` + (b.hors_axe > b.axe ? `Il est à ${b.hors_axe}° de la proue : ` + (b.orientables ? `tir direct par ${b.orientables} tube${b.orientables > 1 ? "s" : ""} orientable${b.orientables > 1 ? "s" : ""} seulement.` : "pas de tir direct.") : "La proue le regarde : le tir direct est possible.")}),
      el("div", {className: "ligne"}, regime, aPlusieurs ? viser(tir.contre, v => { tir.contre = v; }, "Cible de la salve") : null, bouton("Feu", () => { const charge = Object.fromEntries(champs.map(([m, i]) => [m.cle, +i.value]).filter(x => x[1])); for (const k in charge) tir[k] = 0; forcer("tir", {charge, regime: regime.value, ...(aPlusieurs && tir.contre && noms[tir.contre] ? {contre: tir.contre} : {})}); }, {className: "fort", disabled: !prets || fini}), b.salves.some(s => s.froid) ? bouton("Allumer ce qui attend", () => forcer("tir", {allumer: true})) : null)]; });
  maj("p-montures", [b.montures.map(m => [m.type, m.emploi, m.etat, m.chance, Math.ceil(m.attend / 3), m.contre]), aPlusieurs && Object.keys(noms).join(), b.pointage, b.guidage], () => [el("h2", {}, "Armes à vue", el("span", {className: "doux", style: "font-weight:400", textContent: `  conduite de tir ${b.conduite}${dirige(b)}`})), b.montures.length ? table(["Arme", "État", "Portée", "Cadence", "Dégâts", "Chaleur", "Touche", "Emploi", ...(aPlusieurs ? ["Cible"] : [])], b.montures.map(m => { const l = ligne(`${m.id + 1}. ${m.nom}`, pct(m.etat), km(m.portee), `${m.cadence} s`, String(m.degats), String(m.chaleur), m.distance > m.portee ? "hors de portée" : m.chance == null ? "non estimée" : pct(m.chance), liste(m.emploi, C.emplois, v => forcer("tir", {monture: m.id, emploi: v}), "Emploi : " + m.nom), ...(aPlusieurs ? [viser(m.contre, v => forcer("tir", {monture: m.id, contre: v}), "Cible : " + m.nom)] : [])); l.title = m.texte; return l; })) : el("p", {className: "doux", textContent: "Aucune tourelle à bord. Elles se posent au chantier."})]);
  const n = b.nous;
  maj("p-manoeuvre", [n.cap, n.posture, n.flanc, n.acc, n.tourne, aPlusieurs && Object.keys(noms).join(), court(pup("manoeuvre"))], () => { const angle = el("input", {type: "number", min: 0, max: 359, value: n.cap.angle, "aria-label": "Cap en degrés", onchange: () => { const v = +angle.value; angle.blur(); forcer("manoeuvre", {mode: "cap", angle: v, poussee: n.cap.poussee || 100}); }}), pousse = el("input", {type: "range", min: 0, max: 120, step: 10, value: n.cap.poussee, "aria-label": "Poussée", style: "width:90px", onchange: () => { const v = +pousse.value; pousse.blur(); forcer("manoeuvre", {poussee: v}); }});
    return [titre("Manœuvre", pup("manoeuvre")), table(["", ""], [aPlusieurs && !["cap", "balistique"].includes(n.cap.mode) ? ligne("Par rapport à", viser(n.cap.de, v => forcer("manoeuvre", v ? {de: v} : {mode: n.cap.mode}), "Manœuvrer par rapport à")) : null, ligne("Route", liste(n.cap.mode, C.caps, v => forcer("manoeuvre", {mode: v, poussee: v === "balistique" ? 0 : n.cap.poussee || 100}), "Route")), n.cap.mode === "cap" ? ligne("Cap", angle) : null, ligne("Poussée", el("span", {style: "white-space:nowrap", title: `${n.cap.poussee} % de la poussée`}, pousse, ` ${String((n.acc * n.cap.poussee / 100).toFixed(2)).replace(".", ",")} m/s²`)), n.nez != null ? ligne("Proue", n.tourne ? el("b", {textContent: `se retourne, encore ${duree(n.tourne)}`}) : `demi-tour en ${duree(n.demi_tour)}` + (n.proue >= 50 ? `, ou freiner de face à ${n.proue} %` : "")) : null, ligne("Posture", liste(n.posture, C.postures, v => forcer("manoeuvre", {posture: v}), "Posture")), ligne("Flanc offert", liste(n.flanc, C.modules, v => forcer("manoeuvre", {flanc: v}), "Flanc offert"))].filter(Boolean)), el("p", {className: "doux", style: "margin-top:6px", textContent: C.caps[n.cap.mode].texte + "."})]; });
  if (b.pesee) maj("p-corps", [b.pesee, fini], () => [el("h2", {textContent: "Accélération"}), ...elan(b.pesee, g => combat("autoriser", {g}), fini)]);
  const d = b.defense;
  maj("p-defense", [{...d, leurres_actifs: d.leurres_actifs > 0}, court(pup("defense")), b.drones.nombre, b.drones.groupes.map(x => x.mission)], () => [titre("Défense rapprochée", pup("defense")), table(["", ""], [ligne("Contre-missiles", `${d.contres}, ${d.canaux} guidés à la fois`), ligne("Par écho", liste(d.par_missile, {1: "un", 2: "deux", 3: "trois"}, v => forcer("defense", {par_missile: +v}), "Contre-missiles par écho")), ligne("Engager à", liste(d.engage, {8000: "8 000 km", 5000: "5 000 km", 2500: "2 500 km"}, v => forcer("defense", {engage: +v}), "Distance d'engagement")), ligne("Dernier rempart", d.rapprochee ? `${d.rapprochee} batteries, sous 2 000 km` : "aucun"),
    ligne("Leurres", el("span", {}, `${d.leurres}  `, ...(d.leurres_actifs ? [`${C.leurres[b.regards.leurres_genre]?.nom || "actifs"}  `] : []), ...Object.entries(C.leurres).map(([k, t]) => bouton(t.nom, () => forcer("defense", {leurres: k}), {disabled: !d.leurres || fini, title: t.texte})))), ligne("Drones", b.drones.nombre ? el("span", {}, `${b.drones.nombre}  `, b.drones.groupes.length > 1 ? `en ${b.drones.groupes.length} groupes` : liste(b.drones.mission, C.drones, v => forcer("drones", {drones: v}), "Mission des drones")) : "aucun")])]);
  const G = b.drones.groupes, L = b.drones.liste, libre = C.groupes.find(n => !G.some(x => x.nom === n)), reunis = Object.fromEntries([...G.map(x => [x.nom, "groupe " + x.nom]), ...(libre && b.drones.nombre > 1 ? [[libre, `nouveau groupe ${libre}`]] : [])]);
  const affecter = repartir => forcer("drones", {repartir});
  maj("p-drones", [L, b.drones.coupee, G.map(x => [x.nom, x.nombre, x.mission, x.g, Math.round(x.loin / 10), x.reserve, x.contre]), aPlusieurs && Object.keys(noms).join(), court(pup("drones")), fini], () => { $("p-drones").hidden = !b.drones.nombre; return [titre("Drones", pup("drones")), el("p", {className: "doux", textContent: "Un groupe vole ensemble, au rythme du plus lent."}),
    table(["Groupe", "Drones", "Où", aPlusieurs ? "Mission et cible" : "Mission"], G.map(x => ligne(el("b", {textContent: x.nom}), L.length || G.length < 2 ? String(x.nombre) : liste(x.nombre, Object.fromEntries(Array.from({length: b.drones.nombre + 1}, (_, i) => [i, String(i)])), v => affecter({[x.nom]: +v}), "Drones du groupe " + x.nom), el("span", {title: x.reserve == null ? "" : "La réserve paie le départ, l'arrêt et le retour. Trop basse, le groupe rentre de lui-même."}, (x.dehors ? `à ${km(x.loin)} de nous, ${enG(x.g)}` : "au hangar") + (x.reserve == null ? "" : `, réserve ${String(x.reserve).replace(".", ",")} km/s`)), el("span", {}, liste(x.mission, C.drones, v => forcer("drones", {drones: {[x.nom]: v}}), "Mission du groupe " + x.nom), aPlusieurs ? viser(x.contre, v => forcer("drones", {viser: {[x.nom]: v}}), "Cible du groupe " + x.nom) : "")))),
    !L.length && libre && b.drones.nombre > 1 ? el("div", {className: "ligne"}, bouton("Séparer un groupe", () => { const gros = G.reduce((a, x) => x.nombre > a.nombre ? x : a); affecter({[libre]: Math.max(1, gros.nombre >> 1)}); }, {disabled: fini || G.every(x => x.nombre < 2), title: "La moitié du plus gros groupe en forme un nouveau."})) : null, b.drones.coupee ? el("p", {className: "mal", textContent: `Liaison coupée. Leur conduite : ${b.drones.conduite.texte}.`}) : null,
    ...L.map(x => el("div", {className: "prop plat"}, el("div", {className: "ligne"}, el("b", {style: "flex:1", textContent: `${x.nom}, ${pct(x.etat)}`}), L.length > 1 ? liste(x.groupe, reunis, v => affecter({[v]: [x.n]}), "Groupe de " + x.nom) : null),
      el("span", {textContent: `Son moteur donne ${enG(x.moteur)}. ` + (x.limite == null ? "" : `Son IA s'arrête à ${enG(x.limite)}, pour : ${x.fragile.toLowerCase()}.`)}),
      x.effort ? el("span", {className: x.effort >= 100 ? "mal" : "doux", textContent: x.effort >= 100 ? "Une pièce est fissurée et s'abîme." : `Effort accumulé : ${x.effort} % avant la première fissure.`}) : null,
      x.mortes.length ? el("span", {className: "mal", textContent: `Hors service : ${x.mortes.join(", ")}`}) : null,
      x.lance ? el("div", {className: "ligne"}, el("b", {className: "mal", textContent: "Limite levée"}), bouton("Lui rendre sa limite", () => combat("lancer", {n: x.n, oui: false}), {disabled: fini}))
        : x.bride ? el("div", {className: "ligne"}, bouton("Forcer au-delà", () => combat("lancer", {n: x.n, oui: true}), {disabled: fini, title: "Tout le groupe suit le plus lent."}), el("span", {className: "mal", textContent: x.cede ? `première fissure en ${enG(x.cede).replace(" g", " s")}` : "rien ne casserait encore"}))
        : el("span", {className: "doux", textContent: "Son moteur ne l'amène pas à cette limite."}), x.seul && (x.bride || x.lance) ? el("span", {className: "doux", textContent: "Pense seul : l'ordre se donne avant qu'il parte."}) : null))]; });
  const m = b.machines;
  maj("p-machines", [{...m, chaleur: Math.round(m.chaleur / 10)}, court(pup("machines"))], () => [titre("Machines", pup("machines")), table(["", ""], [ligne("Chaleur", el("span", {className: m.chaleur > 800 ? "mal" : ""}, el("span", {className: "barre" + (m.chaleur > 700 ? " mal" : "")}, el("i", {style: `width:${m.chaleur / 10}%`})), ` ${pct(m.chaleur)}`)), ligne("En deux minutes", `+${pct(m.produite)}, −${pct(m.evacuee)}`), ligne("Radiateurs", el("span", {}, liste(m.radiateurs, b.regards.radiateurs, v => forcer("machines", {radiateurs: v}), "Radiateurs"), m.arraches ? ` ${pct(m.arraches)} arrachés` : "")), ligne("Bouclier", m.a_bouclier ? liste(m.bouclier ? "oui" : "non", {non: "baissé", oui: "levé"}, v => forcer("machines", {bouclier: v === "oui"}), "Bouclier") : "aucun"), ligne("Réparer", liste(m.reparer || "rien", {rien: "rien", ...C.modules}, v => forcer("machines", {reparer: v === "rien" ? null : v}), "Réparer"))])]);
  const o = b.regards, v = b.capteurs, lecteurs = Object.fromEntries([["", "personne"], ...(b.ia.competence && !b.ia.muette ? [["ia", "l'IA"]] : []), ...b.gens.filter(g => g.valide).map(g => [g.uid, g.nom])]);
  maj("p-capteurs", [v.appareils, Math.round(v.solution / 20), v.kw, v.chaleur, v.secours && v.batterie, v.suivi, b.gens, fini], () => [el("h2", {textContent: "Capteurs et suivi des armes"}),
    table(["Appareil", "Lit", "Portée", "Précision", "Courant", "État", "Lu par", ""], v.appareils.map(x => { const l = ligne(x.nom, `${{thermique: "chaleur", optique: "reflet", radar: "écho radar", emissions: "émissions", sillage: "sillage", neutrinos: "neutrinos"}[x.canal]}${x.actif ? ", actif" : ""}`, km(x.portee), pct(x.precision), `${x.kw} kW`, pct(x.etat),
      el("select", {"aria-label": "Qui lit : " + x.nom, onchange: e => { const q = e.target.value; e.target.blur(); forcer("electronique", {capteur: x.id, servant: !q ? null : q === "ia" ? "ia" : b.gens.find(g => String(g.uid) === q)?.uid}); }}, Object.entries(lecteurs).sort(([a], [z]) => (a !== "") - (z !== "")).map(([k, t]) => el("option", {value: k, textContent: t, selected: k === String(x.qui ?? "")}))),
      bouton(x.marche ? "Éteindre" : "Allumer", () => forcer("electronique", {capteur: x.id, marche: !x.marche}), {disabled: fini || x.etat < 300, title: x.actif ? "Il donne la distance, et votre adresse." : "Il écoute sans se montrer."})); l.title = x.texte; return l; })),
    table(["", ""], [ligne("Solution de tir", el("span", {title: "Ce que nos appareils savent de lui. Un radar, ou des drones qui regardent d'ailleurs, donnent la distance."}, barre(v.solution), ` ${pct(v.solution)} : nos tirs valent ${pct(v.vise)}`)),
      ligne("Suivi des armes", liste(v.suivi, v.suivis, k => forcer("tir", {suivi: k}), "Suivi des armes")), ligne("Les capteurs demandent", `${v.kw} kW, ${pct(v.chaleur)} de chaleur en deux minutes`),
      v.jet != null ? ligne("Nos moteurs montrent", `un jet de ${v.jet.toLocaleString("fr")} MW à pleine poussée`) : null, v.secours ? ligne("Réacteur à terre", el("b", {className: "mal", textContent: `sur batterie, ${v.batterie} %`})) : null].filter(Boolean))]);
  maj("p-regards", [o, b.t % 10 === 0 ? b.t : 0], () => [el("h2", {textContent: "Voir et se cacher"}),
    o.perdu != null ? el("p", {className: "mal", textContent: `Contact perdu depuis ${duree(o.perdu)}. La carte montre où il serait s'il n'a rien changé.`}) : null, o.alerte ? el("p", {className: "mal", textContent: o.alerte}) : null,
    table(["", ""], [o.vus ? ligne("On nous voit d'environ", km(o.vus)) : null, ligne("Leurres", `${d.leurres} de reste, ${o.leurres.toLowerCase()}` + (d.leurres_actifs ? ` : trompent ${pct(o.leurre)} des missiles, encore ${duree(d.leurres_actifs)}` : "")),
      o.ombres.length ? ligne("Furtivité", o.ombres.join(", ")) : null, ...o.signature.map(x => ligne(`Notre ${x.nom}`.replace("Notre émissions", "Nos émissions").replace("Notre neutrinos", "Nos neutrinos"), el("span", {}, el("span", {className: "barre"}, el("i", {style: `width:${Math.min(100, x.force / 10)}%`})), ` ${x.force}`))),
      ...o.yeux.map(x => ligne(x.nom, `${x.canal}, ${km(x.portee)}${x.actif ? (q.actif ? ", allumé" : ", éteint") : ""}`))].filter(Boolean)),
    el("div", {className: "ligne"}, bouton(o.silence ? `Silence, encore ${duree(o.silence)}` : "Faire silence", () => forcer("machines", {silence: true}), {disabled: fini || !!o.silence, title: "Moteurs coupés, radiateurs rentrés, de profil, plus rien n'émet. La chaleur reste à bord et monte."}))].filter(Boolean));
  maj("p-electronique", [q, b.capteurs.brouillage, court(pup("electronique"))], () => [titre("Guerre électronique", pup("electronique")), table(["", ""], [ligne("Capteurs", liste(q.actif ? "oui" : "non", {non: "passifs, discrets", oui: "actifs, visibles"}, v => forcer("electronique", {actif: v === "oui"}), "Capteurs")), ligne("Brouillage", liste(q.brouiller ? b.capteurs.brouillage : "non", {non: "coupé", ...b.capteurs.brouillages}, v => forcer("electronique", v === "non" ? {brouiller: false} : {brouiller: true, brouillage: v}), "Brouillage")), ligne("Piratage", q.possible ? liste(q.piratage, C.piratages, v => forcer("electronique", {piratage: v}), "Piratage") : "personne pour cela"), ligne("Intrusion chez nous", el("span", {className: q.intrusion > 500 ? "mal" : "", textContent: pct(q.intrusion)}))])]);
  const ond = b.ondes, emettre = (o) => forcer("electronique", o);
  maj("p-ondes", [ond, b.adverses.map(a => [a.id, a.nom, a.avis, a.confiance, a.relie, a.etude, a.fin, a.source]), court(pup("electronique")), fini], () => [el("h2", {textContent: "Liaisons, et qui est qui"}),
    el("p", {className: ond.entendu ? "" : "doux", textContent: ond.entendu ? `Nous émettons : une oreille ordinaire nous entend jusqu'à ${km(ond.entendu)} environ.` : "Nous ne disons rien : personne ne nous entend."}),
    el("div", {className: "ligne"}, liste(ond.onde, Object.fromEntries(Object.entries(ond.appareils).map(([k, a]) => [k, `${a.nom}, porte à ${km(a.portee)}, entendu à ${km(a.entendu)}`])), v => emettre({onde: v}), "Appareil"),
      liste(ond.chiffre, Object.fromEntries(Object.entries(ond.chiffres).map(([k, c]) => [k, c.nom])), v => emettre({chiffre: v}), "Chiffre"),
      bouton(ond.liee ? "Fermer la liaison" : "Ouvrir la liaison", () => emettre({liee: !ond.liee}), {disabled: fini, title: "Avec l'escorte : on partage ce que l'on voit, et elle entend vos consignes. Tant qu'elle est ouverte, elle émet."}),
      ond.appareils[ond.onde].pointe ? null : bouton("Demander à tous qui ils sont", () => emettre({interroger: "tous"}), {disabled: fini})),
    el("p", {className: "doux", textContent: `${ond.appareils[ond.onde].nom} : ${ond.appareils[ond.onde].texte}. ${ond.chiffres[ond.chiffre].nom} : ${ond.chiffres[ond.chiffre].texte}.`}),
    b.adverses.some(a => CAMP[a.avis][0] === "ami") ? el("div", {className: "ligne"}, "Consigne à l'escorte ", liste(ond.consigne, Object.fromEntries(Object.entries(ond.consignes).map(([k, c]) => [k, c.nom])), v => emettre({consigne: v}), "Consigne à l'escorte"),
      liste(ond.appui || "", {"": "but de son choix", ...noms}, v => emettre({appui: v || null}), "But de l'escorte"), el("span", {className: "doux", textContent: ond.relies.length ? `elle nous entend : ${ond.relies.join(", ")}` : ond.sans_mot ? `sans liaison : par enveloppe scellée, il en reste ${ond.sans_mot}` : "elle ne nous entend pas"})) : null,
    table(["Contact", "Ce que nous croyons", "D'où nous le tenons", "Sûreté", ""], b.adverses.map(a => ligne(el("b", {style: `color:var(--${CAMP[a.avis][0]})`, textContent: a.nom}), CAMP[a.avis][1] + " " + a.avis_nom, a.source, a.avis === "inconnu" ? `coque étudiée à ${a.etude}\u00a0%` : pct(a.confiance),
      a.fin ? SORTIS[a.fin] : a.relie ? "en liaison" : ond.attend.includes(a.id) ? "nous attendons sa réponse" : a.confiance >= 1000 ? "" : bouton("Qui êtes-vous ?", () => emettre({interroger: a.id}), {disabled: fini})))),
    ond.feint ? el("div", {className: "ligne"}, bouton(ond.masque ? "Couper le faux répondeur" : "Se faire passer pour un marchand", () => emettre({masque: !ond.masque}), {disabled: fini})) : null]);
  maj("p-modules", [b.modules, b.cargos, b.convoi, fini], () => [el("h2", {textContent: "État du bord"}), table(["", ""], b.modules.map(x => ligne(x.nom, el("span", {}, barre(x.etat), " " + pct(x.etat))))), b.cargos[1] ? el("p", {textContent: `Cargos : ${b.cargos[0]} sur ${b.cargos[1]}` + (b.cargos[0] ? `, le plus loin à ${km(Math.max(...b.convoi.filter(c => !c.perdu).map(c => c.distance)))}. Nos contre-missiles couvrent ceux qui restent à moins de ${km(b.defense.engage)}.` : "")}) : null, el("div", {className: "ligne", style: "margin-top:8px"}, bouton("Négocier", () => combat("appeler"), {disabled: fini}), bouton("Se rendre", () => { if (abandon) combat("rendre"); else { abandon = true; vus.delete("p-modules"); setTimeout(() => { abandon = false; vus.delete("p-modules"); }, 4000); noter(""); afficher(); } }, {disabled: fini, textContent: abandon ? "Confirmer la reddition" : "Se rendre"}))]);
}
let abandon = false;
// Une couleur et un signe par avis : la couleur seule ne suffit pas à tout le monde.
const CAMP = {inconnu: ["inconnu", "?", "#e3c1ff"], presume_ami: ["ami", "+?", "#7fd68c"], ami: ["ami", "+", "#7fd68c"], neutre: ["neutre", "=", "#c9b98a"], presume_hostile: ["eux", "!?", "#ff6b57"], hostile: ["eux", "!", "#ff6b57"]};
const toile = $("tactique");
new ResizeObserver(() => sale = true).observe(toile);
document.querySelectorAll("[data-tac]").forEach(b => b.onclick = () => { const k = b.dataset.tac; if (k === "0") suiviEchelle = true; else { suiviEchelle = false; echelle *= k === "+" ? .7 : 1.4; } sale = true; });
toile.addEventListener("wheel", e => { e.preventDefault(); suiviEchelle = false; echelle *= e.deltaY < 0 ? .85 : 1.18; sale = true; }, {passive: false});
function tactique() {
  const b = etat.bataille, f = Math.min(3, devicePixelRatio || 1), W = toile.width = Math.round(toile.clientWidth * f), H = toile.height = Math.round(toile.clientHeight * f), g = toile.getContext("2d"); if (!W || !H) return;
  const vifs = b.adverses.filter(a => !a.fin || b.fin), bords = [b.nous, b.lui, ...vifs], milieu = c => (Math.min(...bords.map(o => o[c])) + Math.max(...bords.map(o => o[c]))) / 2, large = c => Math.max(...bords.map(o => o[c])) - Math.min(...bords.map(o => o[c]));
  const cx = milieu("x"), cy = milieu("y");
  if (suiviEchelle || !echelle) echelle = Math.max(9000, Math.hypot(large("x"), large("y")) * 1.25 / Math.min(1, W / H)) / H * f;    // km par pixel d'écran
  const k = echelle / f, X = x => W / 2 + (x - cx) / k, Y = y => H / 2 - (y - cy) / k, texte = (t, x, y, c, cote = "left") => { g.fillStyle = c; g.font = `${12 * f}px system-ui,sans-serif`; g.textAlign = cote; g.textBaseline = "middle"; g.fillText(t, x, y); };
  carre(g, 0, 0, W, H, "#070a12");
  const pas = [500, 1000, 2500, 5000, 10000, 25000, 50000].find(p => p / k > 70 * f) || 1e5; g.strokeStyle = "#141b2c"; g.lineWidth = 1;
  for (let x = Math.ceil((cx - W / 2 * k) / pas) * pas; x < cx + W / 2 * k; x += pas) { g.beginPath(); g.moveTo(X(x), 0); g.lineTo(X(x), H); g.stroke(); } for (let y = Math.ceil((cy - H / 2 * k) / pas) * pas; y < cy + H / 2 * k; y += pas) { g.beginPath(); g.moveTo(0, Y(y)); g.lineTo(W, Y(y)); g.stroke(); }
  let rang = 0; const cercle = (o, r, c, nom, tirets) => { if (r / k < 12 * f) return; g.strokeStyle = c; g.setLineDash(tirets ? [5 * f, 5 * f] : []); g.lineWidth = f; g.beginPath(); g.arc(X(o.x), Y(o.y), r / k, 0, 7); g.stroke(); g.setLineDash([]); const sens = o === b.nous && rang++ % 2 ? 1 : -1; texte(nom, X(o.x), Y(o.y) + sens * (r / k + 9 * f), c, "center"); };
  cercle(b.nous, b.defense.engage, "#3f7d74", "contre-missiles", true); for (const r of new Map(b.montures.map(m => [m.portee, m.nom]))) cercle(b.nous, r[0], "#2f5c8a", r[1].toLowerCase()); if (b.lui.portee) cercle(b.lui, b.lui.portee, "#8a3a30", "ses armes à vue");
  // Où l'on sera au plus près, si personne ne pousse
  const loin = b.croisement.dans > 7200, t = Math.min(b.croisement.dans || 600, 7200); for (const [o, c] of [[b.nous, "#6fb7ff"], [b.lui, CAMP[b.lui.avis][2]]]) { if (o.vitesse_connue === false) continue; g.strokeStyle = c + "77"; g.setLineDash([2 * f, 5 * f]); g.lineWidth = 1.5 * f; g.beginPath(); g.moveTo(X(o.x), Y(o.y)); g.lineTo(X(o.x + o.vx * t), Y(o.y + o.vy * t)); g.stroke(); g.setLineDash([]); if (b.croisement.dans && !loin) disque(g, X(o.x + o.vx * t), Y(o.y + o.vy * t), 3 * f, c + "aa"); }
  const fleche = (o, c, r) => { if (o.vitesse_connue === false) { disque(g, X(o.x), Y(o.y), r, c); return; } const a = o.nez != null ? -o.nez * Math.PI / 180 : Math.atan2(-o.vy, o.vx); g.save(); g.translate(X(o.x), Y(o.y)); g.rotate(a); g.fillStyle = c; g.beginPath(); g.moveTo(r, 0); g.lineTo(-r * .8, r * .65); g.lineTo(-r * .4, 0); g.lineTo(-r * .8, -r * .65); g.fill(); g.restore(); };
  if (b.ondes.entendu) cercle(b.nous, b.ondes.entendu, "#8a6fb0", "on nous entend", true);
  for (const a of b.adverses) if (a.relie && !a.fin) { g.strokeStyle = "#7fd68c88"; g.setLineDash([3 * f, 4 * f]); g.lineWidth = f; g.beginPath(); g.moveTo(X(b.nous.x), Y(b.nous.y)); g.lineTo(X(a.x), Y(a.y)); g.stroke(); g.setLineDash([]); }
  const pres = []; for (const s of b.salves) { const c = s.camp === "nous" ? "#9fd0ff" : CAMP[s.camp] && s.camp !== "hostile" ? CAMP[s.camp][2] : "#ffb09f"; if (s.allumee) { g.strokeStyle = "#ffd98a99"; g.lineWidth = 2 * f; const v = Math.hypot(s.vx, s.vy) || 1; g.beginPath(); g.moveTo(X(s.x), Y(s.y)); g.lineTo(X(s.x) - s.vx / v * 14 * f, Y(s.y) + s.vy / v * 14 * f); g.stroke(); } fleche(s, c, 5 * f); const ici = pres.filter(q => Math.hypot(q[0] - X(s.x), q[1] - Y(s.y)) < 26 * f).length; pres.push([X(s.x), Y(s.y)]); texte(s.id, X(s.x) + 2 * f, Y(s.y) + (s.camp === "nous" ? 14 : -14) * f * (1 + ici), c, "center"); }
  for (const x of b.drones.groupes) if (x.dehors) { disque(g, X(x.x), Y(x.y), 3.5 * f, "#74c9b4"); texte((b.drones.groupes.length > 1 ? `${x.nom} : ` : "") + (x.nombre > 1 ? `${x.nombre} drones` : "1 drone"), X(x.x) + 8 * f, Y(x.y) + 12 * f, "#74c9b4"); }
  for (const s of b.regards.sosies) { disque(g, X(s.x), Y(s.y), 4 * f, s.suivi ? "#ffd98a" : "#6fb7ff88"); texte(s.suivi ? `${s.id}, suivi` : s.id, X(s.x) + 8 * f, Y(s.y) - 10 * f, s.suivi ? "#ffd98a" : "#6fb7ff"); }
  for (const a of b.adverses) if (a.flou && !a.fin) { g.fillStyle = CAMP[a.avis][2] + "22"; g.beginPath(); g.arc(X(a.x), Y(a.y), Math.max(6 * f, a.flou / k), 0, 7); g.fill(); }
  for (const c of b.convoi) { fleche({...c, vx: b.nous.vx, vy: b.nous.vy}, c.perdu ? "#5b6070" : "#c9b98a", 5 * f); if (c.distance / k > 24 * f) texte(c.perdu ? `${c.id}, perdu` : c.etat < 1000 ? `${c.id}, ${pct(c.etat)}` : c.id, X(c.x) - 9 * f, Y(c.y), c.perdu ? "#5b6070" : "#c9b98a", "right"); }
  fleche(b.nous, "#6fb7ff", 9 * f); texte("Nous", X(b.nous.x), Y(b.nous.y) + 20 * f, "#6fb7ff", "center"); const etiquettes = [];
  for (const a of [...b.adverses].sort((x, y) => y.vise - x.vise)) { const c = a.fin ? "#7d6a66" : CAMP[a.avis][2], x = X(a.x), y = Y(a.y), signe = !a.fin ? " " + CAMP[a.avis][1] : ""; if (a.fin !== "detruit") fleche(a, c, (a.suit ? 6 : 9) * f);
    if (a.vise && b.adverses.length > 1 && !a.fin) { g.strokeStyle = "#ffd98a"; g.lineWidth = 1.5 * f; g.strokeRect(x - 13 * f, y - 13 * f, 26 * f, 26 * f); }
    const serre = etiquettes.filter(e => Math.hypot(e[0] - x, e[1] - y) < 34 * f).length; etiquettes.push([x, y]); if (serre) texte(a.id + signe, x + (serre * 14 - 14) * f, Math.min(y, ...etiquettes.map(e => Math.hypot(e[0] - x, e[1] - y) < 34 * f ? e[1] : y)) - 22 * f, c, "center"); else texte(a.nom + signe, x, y + 22 * f, c, "center"); }
  g.strokeStyle = "#a3a8b5"; g.lineWidth = f; g.beginPath(); g.moveTo(12 * f, H - 14 * f); g.lineTo(12 * f + pas / k, H - 14 * f); g.stroke(); texte(km(pas), 12 * f, H - 26 * f, "#a3a8b5"); texte(`lumière : ${String(b.retard).replace(".", ",")} s`, 12 * f, 16 * f, "#a3a8b5");
}

/* ---------- Départ ---------- */
$("sauver").onclick = () => demander({type: "sauver"});
$("accueilBouton").onclick = () => demander({type: "partie", faire: "accueil"});
$("style").onclick = () => { style = style === "tuiles" ? "leche" : "tuiles"; rendu.style = style; try { localStorage.setItem("vaisseau-style", style); } catch {} sale = true; afficher(); };
illustrations.charger(() => { rendu.oublier(); sale = true; });
Pupitre.installer();
reprendreEtat().then(() => { taille(); setInterval(horloge, 50); requestAnimationFrame(image); }).catch(e => { $("embarquement").hidden = false; $("embarquement").querySelector("span").textContent = "Impossible de charger la partie. Vérifiez le serveur puis rechargez la page."; console.error(e); });
