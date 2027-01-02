"use strict";
/* À quai : le chantier, où l'on pose le vaisseau case par case, et les vaisseaux que l'on peut obtenir. */
const pose = {outil: "poser", tuile: "pont", materiau: {}, coin: null, sous: null, famille: null, mm: 50, plaque: "acier"};
const ordreChantier = {tuile: "pont", case: "2,2", coin: "", materiau: "acier"};
let vueDe = null;
const nombre = v => v.toLocaleString("fr", {maximumFractionDigits: 4});
const surQuai = plus => demander({type: "quai", ...plus});
let navigationEnCours = 0;
async function ouvrirOnglet(k) {   // le serveur ne calcule le chantier ou les vaisseaux que si on les regarde
  const navigation = ++navigationEnCours, session = etat.session_temps;
  // Une ouverture de vitrine/radio peut encore revenir. Seul le dernier
  // choix pilote la prochaine demande de projection.
  const projection = ["radio", "chantier", "flotte"];
  if (occupe && (projection.includes(k) || projection.includes(onglet) || etat.vitrine || etat.radio)) await requete;
  if (navigation !== navigationEnCours || session !== etat.session_temps || etat.accueil) return;
  onglet = k; pose.coin = null; $("menu").hidden = true;
  const quoi = ["chantier", "flotte"].includes(k) ? k : null;
  if ((etat.vitrine || null) !== quoi) await surQuai({faire: "montrer", quoi});
  if (navigation !== navigationEnCours || session !== etat.session_temps) return;
  if (!!etat.radio !== (k === "radio")) await surOnde({faire: k === "radio" ? "ouvrir" : "fermer"});
  sale = true; afficher();
}
const tuileDe = c => c.palette.flatMap(f => f.tuiles).find(t => t.cle === pose.tuile);
const matiereDe = t => t.matieres.find(m => m.cle === pose.materiau[t.cle]) || t.matieres.find(m => !m.refus) || t.matieres[0];

function panneauChantier() {
  const c = etat.chantier; if (!c) return [el("p", {className: "doux", textContent: "Le chantier ouvre ses portes…"})];
  const t = tuileDe(c) || c.palette[0].tuiles[0], m = matiereDe(t), changer = plus => { Object.assign(pose, plus, {coin: null}); sale = true; afficher(); };
  const matiere = v => { pose.materiau[t.cle] = v; afficher(); };
  const ouverte = pose.famille ?? c.palette.find(f => f.tuiles.includes(t)).nom, retire = pose.outil !== "poser";
  return [el("h2", {textContent: `Chantier, ${c.lieu}, niveau ${c.niveau}`}), el("p", {}, el("b", {textContent: `${etat.credits.toLocaleString("fr")} crédits. `}), `Cale de ${c.cale[0]} cases sur ${c.cale[1]}.`), c.refus ? el("p", {className: "mal", textContent: c.refus}) : null,
    el("div", {className: "ligne"}, bouton("Poser", () => changer({outil: "poser"}), {"aria-pressed": !retire}), bouton("Démonter", () => changer({outil: "retirer"}), {"aria-pressed": pose.outil === "retirer"}), bouton("Blinder", () => changer({outil: "blinder"}), {"aria-pressed": pose.outil === "blinder"}), bouton("Remplacer", () => changer({outil: "remplacer"}), {"aria-pressed": pose.outil === "remplacer", title: "La même pièce, neuve : sans usure ni bidouillage"}), bouton("Défaire", () => surQuai({faire: "defaire"}), {disabled: !c.nombre}), bouton("Tout annuler", () => surQuai({faire: "annuler"}), {disabled: !c.nombre})),
    el("p", {className: "doux", textContent: "Cliquez une case, puis la case opposée pour remplir un rectangle. Deux clics au même endroit : une seule case."}),
    ...vuesChantier(c),
    pose.outil === "blinder" ? el("div", {className: "prop plat"}, el("b", {textContent: "Plaques de blindage"}), el("span", {className: "doux", textContent: "Elles s'ajoutent à la paroi choisie : coque, cloison, porte ou sas. Un rectangle ne prend que les murs. Épaisseur 0 : on les démonte."}),
      el("div", {className: "ligne"}, liste(pose.plaque, c.plaques.materiaux, v => { pose.plaque = v; }, "Matériau des plaques"), el("label", {}, "Épaisseur, mm", el("input", {type: "number", min: 0, max: c.plaques.maxi, step: 10, value: pose.mm, "aria-label": "Épaisseur en millimètres", oninput: e => { pose.mm = Math.round(+e.target.value) || 0; }})))) : null,
    ...commandesChantier(),
    retire ? null : el("div", {className: "prop plat"}, el("b", {textContent: t.nom}), el("span", {textContent: t.fonction[0].toUpperCase() + t.fonction.slice(1) + "."}), el("details", {}, el("summary", {textContent: "Sa fiche"}), ...t.fiche.map(x => el("p", {className: "doux", textContent: x}))), el("span", {className: "doux", textContent: [t.effet, "se pose " + (t.place.startsWith("sur") ? t.place : `: ${t.place}`)].filter(Boolean).join(", ") + "."}),
      el("div", {className:"nuancier", role:"group", "aria-label":"Aperçu des matériaux"},
        t.matieres.map(x => bouton([carene.echantillon(x.cle)], () => matiere(x.cle), {
          title: x.refus ? x.nom+" · "+x.refus : x.nom, className:x.refus ? "terne" : "",
          "aria-label": x.nom, "aria-pressed": m.cle === x.cle
        }))),
      el("div", {className: "ligne"}, liste(m.cle, Object.fromEntries(t.matieres.map(x => [x.cle, x.nom])), matiere, "Matériau"), el("span", {textContent: `${m.prix.toLocaleString("fr")} crédits, ${nombre(m.tonnes)} t` + (m.heures ? `, ${nombre(m.heures)} h` : "")})), m.refus ? el("span", {className: "mal", textContent: m.refus}) : null),
    ...(retire ? [] : c.palette.map(f => el("details", {open: f.nom === ouverte, ontoggle: e => { if (e.target.open) pose.famille = f.nom; }}, el("summary", {textContent: f.nom}), el("div", {className: "palette"}, f.tuiles.map(x => bouton(x.nom, () => changer({tuile: x.cle, famille: f.nom}), {"aria-pressed": x === t, className: x.matieres.every(y => y.refus) ? "terne" : "", title: matiereDe(x).refus || x.effet || x.nom})))))),
    el("h3", {textContent: c.nombre ? `Commandé : ${c.nombre} travaux, ${c.jours} jours` : "Ce que donne le vaisseau"}),
    table(c.nombre ? ["", "Maintenant", "Ensuite"] : ["", ""], c.bilan.map(b => { const d = v => `${nombre(b.nom === "Accélération" ? v : Math.round(v))} ${b.unite}`; return ligne(b.nom, d(b.avant), ...(c.nombre ? [b.avant === b.apres ? el("span", {className: "doux", textContent: "="}) : el("b", {className: b.mal ? "mal" : "", textContent: d(b.apres)})] : [])); })),
    ...c.problemes.map(p => el("p", {className: "mal", textContent: p})), c.nombre ? bouton(`Faire les travaux (${c.jours} jours)`, () => taper("finir"), {className: "fort"}) : null,
    Object.keys(c.stock).length ? el("p", {className: "doux", textContent: "En soute : " + Object.entries(c.stock).map(([k, n]) => `${nombre(n)} t de ${k.toLowerCase()}`).join(", ") + ". Ce stock sert avant tout achat."}) : null];
}
function vuesChantier(c) {   // au chantier seulement : en route, l'équipage dit où il gèle et où il étouffe
  const voir = quoi => surQuai({faire: "vue", quoi}), active = c.vue?.quoi || null;
  return [el("div", {className: "ligne"}, ...[[null, "Plan simple"], ["thermique", "Vue thermique"], ["electrique", "Vue électrique"]].map(([k, nom]) => bouton(nom, () => voir(k), {"aria-pressed": active === k}))),
    ...(c.vue ? c.vue.lignes.map(x => el("p", {textContent: x})) : []),
    active === "thermique" ? el("p", {className: "doux", textContent: "En grand : la température des pièces. En petit : celle d'un jour après l'arrêt du circuit de chaleur."}) : active === "electrique" ? el("p", {className: "doux", textContent: "Jaune : produit. Vert : garde. Bleu : consomme. Violet : moteur. Rouge : sans courant ou en panne."}) : null].filter(Boolean);
}
const teinteChaleur = t => { const p = [[-20, 40, 70, 190], [5, 70, 150, 230], [21, 90, 190, 130], [32, 240, 180, 60], [50, 220, 50, 30]], i = Math.max(1, p.findIndex(x => t <= x[0])), fin = t >= 50 ? p.length - 1 : i, [a, b] = [p[fin - 1], p[fin]], k = Math.min(1, Math.max(0, (t - a[0]) / (b[0] - a[0]))); return [1, 2, 3].map(j => Math.round(a[j] + (b[j] - a[j]) * k)).join(); };
function dessinerVue(c) {
  if (!c.vue) return;
  const {g, T} = rendu; g.textAlign = "center"; g.textBaseline = "middle";
  const ecrire = (texte, x, y, taille) => { g.font = `600 ${taille}px sans-serif`; g.lineWidth = Math.max(2, taille / 5); g.strokeStyle = "#0b1118d0"; g.strokeText(texte, x, y); g.fillStyle = "#fff"; g.fillText(texte, x, y); };
  for (const x of c.vue.cases) {
    if (!surEtage(x.case)) continue;
    const a = rendu.px(x.case[0]), b = rendu.py(x.case[1]);
    if (c.vue.quoi === "thermique") {
      g.fillStyle = `rgba(${teinteChaleur(x.t)},.72)`; g.fillRect(a, b, T, T);
      if (T > 26) { ecrire(`${Math.round(x.t)}°`, a + T / 2, b + T * .4, T * .3); ecrire(`${Math.round(x.seul)}°`, a + T / 2, b + T * .74, T * .2); }
    } else {
      const teinte = !x.marche ? "220,60,50" : x.n > 0 ? "245,200,60" : x.garde ? "90,200,120" : x.moteur ? "170,110,230" : "70,150,235";
      g.fillStyle = `rgba(${teinte},.72)`; g.fillRect(a, b, T, T);
      if (T > 26) ecrire(x.n ? (x.n > 0 ? "+" : "−") + nombre(Math.abs(x.n)) : nombre(x.garde), a + T / 2, b + T / 2, T * .28);
    }
  }
}
function commandesChantier() {
  const champ = (cle, nom) => el("label", {}, nom, el("input", {value: ordreChantier[cle], "aria-label": nom, oninput: e => { ordreChantier[cle] = e.target.value; }}));
  const poser = () => {
    const morceaux = [ordreChantier.tuile, ordreChantier.case, ordreChantier.coin, ordreChantier.materiau].map(s => String(s || "").trim()).filter(Boolean);
    taper("poser " + morceaux.join(" "));
  };
  return [el("h3", {textContent: "Ordre sans dessin"}),
    el("p", {className: "doux", textContent: "Le même chantier se commande par tuile et coordonnées. Le dessin du plan reste disponible."}),
    el("div", {className: "ligne"}, champ("tuile", "Tuile"), champ("case", "Case"), champ("coin", "Coin opposé"), champ("materiau", "Matériau")),
    el("div", {className: "ligne"}, bouton("Poser", poser), bouton("Démonter cette case", () => taper("retirer " + ordreChantier.case.trim())), bouton("Réparer", () => taper("reparer")), bouton("Finir les travaux", () => taper("finir")))];
}
function poserIci(a, b) {
  if (!etat.chantier || a < 0 || b < 0 || a >= rendu.plan.largeur || b >= rendu.plan.hauteur) return;
  if (!pose.coin) { pose.coin = [a, b]; pose.sous = [a, b]; sale = true; return; }
  const de = pose.coin, t = tuileDe(etat.chantier); pose.coin = null; sale = true;
  const bouts = {de: caseIci(...de), vers: caseIci(a, b)}; surQuai(pose.outil === "blinder" ? {faire: "blinder", ...bouts, materiau: pose.plaque, mm: pose.mm} : ["retirer", "remplacer"].includes(pose.outil) ? {faire: pose.outil, ...bouts} : {faire: "poser", ...bouts, tuile: t.cle, materiau: matiereDe(t).cle});
}
function survoler(x, y) {
  if (etat?.vitrine !== "chantier" || etat.mode !== "bord") return;
  const n = x == null ? null : [Math.floor(x), Math.floor(y)]; if (String(n) !== String(pose.sous)) { pose.sous = n; sale = true; }
}
function dessinerChantier() {
  const {g, T} = rendu, c = etat.chantier; if (!c) return;
  const {largeur: l, hauteur: h} = rendu.plan, X = x => rendu.px(x), Y = y => rendu.py(y);
  dessinerVue(c);
  g.strokeStyle = "#8fb4d022"; g.lineWidth = 1; g.beginPath();
  for (let i = 0; i <= l; i++) { g.moveTo(X(i) + .5, Y(0)); g.lineTo(X(i) + .5, Y(h)); } for (let j = 0; j <= h; j++) { g.moveTo(X(0), Y(j) + .5); g.lineTo(X(l), Y(j) + .5); } g.stroke();
  g.strokeStyle = "#8fb4d088"; g.lineWidth = Math.max(1, rendu.dpr); g.strokeRect(X(0), Y(0), l * T, h * T);
  for (const t of c.travaux.filter(t => surEtage(t.case))) { const teinte = {poser: "#7fd8a0", retirer: "#ff7d5c", reparer: "#f0c75e", blinder: "#9fb7ff"}[t.action]; if (!teinte) continue; const [x, y] = t.case; g.fillStyle = teinte + "40"; g.fillRect(X(x), Y(y), T, T); g.strokeStyle = teinte; g.strokeRect(X(x) + 1, Y(y) + 1, T - 2, T - 2); }
  const s = pose.sous, p = pose.coin || s; if (!s || !p) return;
  const [a, b, x, y] = [Math.min(s[0], p[0]), Math.min(s[1], p[1]), Math.max(s[0], p[0]) + 1, Math.max(s[1], p[1]) + 1], couleur = pose.outil === "retirer" ? "#ff7d5c" : "#f5f1e8";
  g.fillStyle = couleur + "30"; g.fillRect(X(a), Y(b), (x - a) * T, (y - b) * T); g.strokeStyle = couleur; g.lineWidth = 2 * rendu.dpr; g.strokeRect(X(a), Y(b), (x - a) * T, (y - b) * T);
}

function panneauFlotte() {
  const f = etat.flotte; if (!f) return [el("p", {className: "doux", textContent: "On cherche ce qui est à quai…"})];
  const voir = k => bouton(etat.vitrine === k ? "Revenir au nôtre" : "Voir le plan", () => surQuai({faire: "montrer", quoi: etat.vitrine === k ? "flotte" : k}), {"aria-pressed": etat.vitrine === k});
  const offre = x => el("div", {className: "prop plat"}, el("b", {textContent: x.nom}), el("span", {textContent: x.texte}), el("span", {className: "doux", textContent: `${x.equipage} personnes, ${x.masse.toLocaleString("fr")} t, ${x.vivres} jours de vivres, ${nombre(x.g)} g.`}),
    ...x.manque.map(m => el("span", {className: "mal", textContent: "Manque : " + m})), el("div", {className: "ligne"}, voir(x.cle), bouton(`Obtenir, ${x.prix.toLocaleString("fr")} ${x.monnaie === "influence" ? "d'influence" : "crédits"}`, () => taper("obtenir " + x.cle), {disabled: !!x.manque.length})));
  return [el("h2", {textContent: `À bord : ${f.actuel.toLowerCase()}`}), el("p", {className: "doux", textContent: f.attribue ? "Il vous est attribué : vous le rendrez en changeant de vaisseau." : "Il est à vous."}), f.vole ? bouton("Payer le propriétaire de la coque", () => taper("regulariser")) : null,
    ...(f.quais.length ? [el("h3", {textContent: "Vos autres vaisseaux"}), ...f.quais.map(q => el("div", {className: "prop plat"}, el("b", {textContent: `${q.nom}, à quai : ${q.lieu}`}), q.abimees ? el("span", {className: "mal", textContent: `${q.abimees} tuiles à réparer`}) : el("span", {className: "doux", textContent: "En état."}),
      el("div", {className: "ligne"}, voir(q.cle), q.ici ? bouton("Embarquer", () => taper("embarquer " + q.cle), {className: "fort"}) : null, q.ici && q.abimees ? bouton("Remettre en état", () => taper("restaurer " + q.cle)) : null, q.ici && !q.attribue ? bouton("Vendre", () => { if (pose.vendre === q.cle) { pose.vendre = null; taper("vendre " + q.cle); } else { pose.vendre = q.cle; vus.delete("panneau"); afficher(); } }, {textContent: pose.vendre === q.cle ? "Confirmer la vente" : "Vendre"}) : null)))] : []),
    el("h3", {textContent: "Ce dont on vous parle"}), ...f.offres.map(offre), ...(f.occasions.length ? [el("h3", {textContent: "À voix basse"}), ...f.occasions.map(offre)] : [])];
}
