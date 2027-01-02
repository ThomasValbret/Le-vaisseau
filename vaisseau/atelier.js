"use strict";
/* L'atelier des drones : à gauche les pièces, au milieu la grille, à droite ce que cela donne. */
let ouvert = false, enMain = null, couche = false, choisie = null, rayon = "composant";
const dessin = (faire, plus = {}) => demander({type: "atelier", faire, ...plus});
const RAYONS = {composant: "Machines", arme: "Armes", defense: "Défenses", detecteur: "Détecteurs", furtivite: "Furtivité"};
const REGLES = {arriere: "à l'arrière", bord: "contre le vide", axe: "au milieu", partout: "n'importe où"};
function basculerAtelier(oui) { ouvert = oui; enMain = choisie = null; dessin(oui ? "montrer" : "fermer"); }
function afficherAtelier() {
  const a = etat.atelier, p = a.plan;
  $("titre").textContent = "Atelier des drones"; $("heure").textContent = `Hangars : ${a.places} places`; $("resume").textContent = `${etat.credits.toLocaleString("fr")} crédits`;
  maj("at-palette", [a, rayon, enMain, couche], () => {
    const r = [bouton("Revenir à bord", () => basculerAtelier(false)), el("h2", {textContent: "Châssis", style: "margin-top:10px"})];
    if (!a.chassis.length) r.push(el("p", {className: "doux", textContent: "Nous ne savons encore construire aucun châssis : il faut des technologies de drones et de matériaux composites."}));
    r.push(...a.chassis.map(c => bouton([el("b", {textContent: c.nom}), el("small", {textContent: c.utile})], () => { choisie = null; dessin("nouveau", {chassis: c.id, nom: "Drone"}); }, {className: "piece", title: c.usage})));
    if (a.modeles.length) r.push(el("h2", {textContent: "Modèles courants"}), el("div", {className: "ligne"}, ...a.modeles.map(m => bouton(m.nom, () => { choisie = null; dessin("modele", {id: m.id}); }))));
    if (p) r.push(el("h2", {textContent: "Pièces", style: "margin-top:10px"}), el("div", {className: "ligne"}, ...Object.entries(RAYONS).map(([k, t]) => bouton(t, () => { rayon = k; afficher(); }, {"aria-pressed": rayon === k}))),
      el("label", {className: "ligne"}, el("input", {type: "checkbox", checked: couche, onchange: ev => { couche = ev.target.checked; ev.target.blur(); }}), "poser en travers les pièces de deux cases"),
      ...a.pieces[rayon].map(c => bouton([el("b", {textContent: c.nom}), el("small", {textContent: `${c.utile}. Se pose ${REGLES[c.regle]}. ${c.prix} crédits.`})], () => { enMain = enMain === c.id ? null : c.id; choisie = null; afficher(); }, {className: "piece", "aria-pressed": enMain === c.id, title: c.usage})));
    return r;
  });
  maj("at-grille", [p, enMain, choisie, a.plans, a.munitions, couche], () => {
    if (!p) return [el("h2", {textContent: "La table à dessin est vide"}), el("p", {className: "doux", textContent: "Prenez un châssis ou un modèle courant à gauche, ou un plan enregistré."}), plans(a)];
    const nom = el("input", {value: p.nom, maxLength: 24, "aria-label": "Nom du drone", onchange: ev => { const v = ev.target.value; ev.target.blur(); dessin("nommer", {nom: v}); }}), en = {};
    for (const t of p.tuiles) if (t.couche === "equipement") en[`${t.x},${t.y}`] = t;
    const forme = new Set(p.tuiles.filter(t => t.couche === "structure").map(t => `${t.x},${t.y}`)), grille = el("div", {className: "drone", style: `grid-template-columns:repeat(${p.largeur},78px)`});
    for (let y = 0; y < p.hauteur; y++) for (let x = 0; x < p.largeur; x++) {
      const k = `${x},${y}`, t = en[k]; if (!forme.has(k)) { grille.append(el("span")); continue; }
      grille.append(bouton(t ? t.nom : "", () => { if (t) { choisie = choisie === k ? null : k; enMain = null; afficher(); } else if (enMain) dessin("poser", {id: enMain, x, y, couche}); },
        {className: t ? `t-${p.types[t.type]}${t.etat < 300 ? " mort" : ""}` : "vide", "aria-pressed": choisie === k, "aria-label": t ? t.nom : `case libre ${x + 1}, ${y + 1}`, title: t ? `${t.nom}, ${pct(t.etat)}` : ""}));
    }
    const piece = choisie && p.pieces.find(q => q.cases.some(c => c.join() === choisie)), [x, y] = choisie ? choisie.split(",").map(Number) : [];
    return [el("div", {className: "ligne"}, nom, bouton("Enregistrer le plan", () => dessin("enregistrer"))), el("p", {className: "doux", textContent: enMain ? "Cliquez une case libre pour poser la pièce. L'avant est en haut." : "Choisissez une pièce à gauche, ou cliquez une pièce posée. L'avant est en haut."}), grille,
      piece ? el("div", {}, el("h2", {textContent: en[choisie].nom}), el("div", {className: "ligne"}, bouton("Retirer", () => { choisie = null; dessin("retirer", {x, y}); }),
        p.types[piece.id] === "arme" || piece.emports.length ? liste(piece.conduite, Object.fromEntries(p.conduites.map(c => [c.n, "tir " + c.nom])), v => dessin("regler", {x, y, conduite: +v}), "Conduite de tir") : null,
        ...a.munitions.map(m => bouton("Accrocher " + m.nom, () => dessin("accrocher", {x, y, id: m.id}), {title: m.utile})), piece.emports.length ? bouton("Décrocher " + piece.emports.at(-1).nom, () => dessin("decrocher", {x, y})) : null)) : null, plans(a)];
  });
  maj("at-bilan", [p, a.drones, a.a_quai, a.places], () => {
    const r = [], n = v => String(v).replace(".", ",");
    if (p) {
      r.push(el("h2", {textContent: p.nom}));
      if (p.bilan) r.push(table(["", ""], [ligne("Masse", `${p.bilan.masse.toLocaleString("fr")} kg`), ligne("Accélération", `${n(p.bilan.acceleration)} g`), ligne("Limite de son IA", `${n(p.bilan.limite)} g, pour : ${p.bilan.fragile.toLowerCase()}`), ligne("Réserve de vitesse", `${n(p.bilan.reserve)} km/s`), ligne("Demi-tour", `${n(p.bilan.demi_tour)} s`),
        ligne("Cerveau", String(p.bilan.ia)), ligne("Poussée perdue à voler droit", pct(p.bilan.perte)), ligne("Prix", `${p.prix.toLocaleString("fr")} crédits`)]));
      if (p.armes.length) r.push(el("h2", {textContent: "Armes"}), table(["Arme", "Portée", "Dégâts", "Tire vers"], p.armes.map(x => ligne(x.nom, km(x.portee), String(x.degats), x.cotes.length === 4 ? "partout" : x.cotes.join(", ")))));
      r.push(...p.problemes.map(t => el("p", {className: "mal", textContent: t})), ...p.avertissements.map(t => el("p", {className: "doux", textContent: "Attention. " + t})),
        bouton("Construire", () => dessin("construire"), {className: "fort", disabled: !p.constructible || !a.a_quai, title: a.a_quai ? "" : "Seul l'atelier d'un port peut le construire."}));
    }
    r.push(el("h2", {textContent: "Au hangar", style: "margin-top:14px"}));
    if (!a.places) r.push(el("p", {className: "doux", textContent: "Ce vaisseau n'a pas de hangar en état. Il se pose au chantier."}));
    else if (!a.drones.length) r.push(el("p", {className: "doux", textContent: "Aucun drone construit. Les hangars gardent leurs drones ordinaires."}));
    if (!a.a_quai && a.drones.length) r.push(el("p", {className: "doux", textContent: "Les opérations sur les appareils se font à quai. Les plans restent accessibles en vol."}));
    r.push(...a.drones.map(d => appareilAuHangar(d, a.a_quai)));
    return r;
  });
}

function appareilAuHangar(d, aQuai) {
  // Avant l’entretien par identité, la table ne donnait que le numéro d’atelier.
  const cible = d.id == null ? {n: d.n} : {id: d.id, n: d.n};
  const nom = [d.nom, d.id, pct(d.etat)].filter(v => v != null).join(" · ");
  const devis = d.entretien;
  let service = null;
  if (devis === 0) service = el("span", {className: "doux", textContent: "Entretien à jour"});
  else if (devis === null) service = el("span", {className: "doux", textContent: "Devis d’entretien indisponible"});
  else if (devis > 0 && d.id != null) {
    const prix = devis.toLocaleString("fr") + (devis === 1 ? " composant" : " composants");
    service = bouton("Réparer et ravitailler · " + prix, () => dessin("entretenir", {id: d.id}), {disabled: !aQuai});
  }
  return el("section", {style: "margin:12px 0", "aria-label": nom},
    el("b", {textContent: nom}),
    el("div", {className: "ligne", style: "margin-top:5px"}, service,
      d.reparer ? bouton("Réparer les pièces · " + d.reparer.toLocaleString("fr") + " crédits",
        () => dessin("reparer", cible), {disabled: !aQuai}) : null,
      bouton("Démonter", () => dessin("demonter", cible), {disabled: !aQuai})));
}

function plans(a) { return a.plans.length ? el("div", {}, el("h2", {textContent: "Plans enregistrés"}), ...a.plans.map(k => el("div", {className: "ligne"}, el("span", {style: "flex:1", textContent: k}), bouton("Ouvrir", () => { choisie = null; dessin("ouvrir", {nom: k}); }), bouton("Effacer", () => dessin("effacer", {nom: k}))))) : null; }
