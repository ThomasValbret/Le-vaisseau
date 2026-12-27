"use strict";
/* La route et les ordres : les étapes voulues par le commandant, les routes que l'on peut prendre, et le droit de ne pas obéir. */

let capVise = null, jourSurPlace = 0;
function route() {
  const n = etat.navigation, r = [el("h3", {textContent: "Étapes de la route"})];
  r.push(el("p", {className: "doux", textContent: n.etapes.length ? `Route vers ${n.vers}, établie par ${n.par}.` : `La route est établie par ${n.par}. Pour passer par un astre ou par un point de l'espace, choisissez-le sur la carte.`}));
  n.etapes.forEach((e, i) => r.push(el("div", {className: "ligne"}, el("span", {style: "flex:1", textContent: `${i + 1}. ${e.nom}, ` + (e.jours ? `${e.jours} jour${e.jours > 1 ? "s" : ""} sur place` : "sans s'arrêter")}), n.prise ? null : bouton("Retirer", () => taper(`route retirer ${i + 1}`)))));
  if (n.refus) r.push(el("p", {className: "mal", textContent: n.refus}));
  for (const x of n.routes) r.push(el("div", {className: "ligne"}, el("span", {style: "flex:1", className: x.refus ? "doux" : ""}, x.texte, x.refus ? ` : impossible, ${x.refus}.` : `. ${x.passages.join(" ; ")}.`), x.choisie ? el("b", {textContent: "choisie"}) : bouton("Prendre", () => taper(`route prendre ${x.cle}`), {disabled: !!x.refus})));
  if (n.etapes.length) r.push(bouton(n.prise ? "Oublier les étapes, et aller droit au port" : "Effacer les étapes", () => taper("route effacer")));
  return r;
}
function ordres() {
  const o = etat.ordres, r = [el("h3", {textContent: "Vos ordres"})];
  r.push(el("p", {textContent: !o.ordre ? "Personne ne vous donne d'ordre." : o.terme ? `Vous tournez le dos à l'ordre « ${o.ordre.titre} ». On vous attend à destination (${o.ordre.vers}) jusqu'au jour ${o.terme}. Après, ce sera une désertion.` : `${o.ordre.titre}. Destination : ${o.ordre.vers}.`}));
  if (o.ordre && o.libre) r.push(bouton("Revenir à l'ordre", () => { capVise = null; taper("cap ordres"); }));
  r.push(el("details", {open: !!capVise, ontoggle: e => { if (!e.target.open) capVise = null; }}, el("summary", {textContent: "Mettre le cap ailleurs"}),
    el("div", {className: "ligne"}, ...o.caps.map(l => bouton(l, () => { capVise = l; taper(`cap ${l}`); }, {"aria-pressed": capVise === l}))),
    capVise && o.caps.includes(capVise) ? [ecrit(etat.console.at(-1) || ""), bouton(`Aller quand même : ${capVise}`, () => { const l = capVise; capVise = null; taper(`cap ${l} confirmer`); }, {className: "fort"})] : null));
  return r;
}

/* ---------- Sur la carte ---------- */
/* Le point du plan des planètes que l'on montre du doigt. De profil, ce plan n'est qu'un trait : on ne peut rien y choisir. */
function viser(x, y) {
  const {droite: a, bas: b} = axes(), u = (x - toileCarte.width / 2) / C.z, v = (y - toileCarte.height / 2) / C.z + b[2] * C.h, det = a[0] * b[1] - a[1] * b[0];
  return Math.abs(det) < .1 ? null : {x: C.x + (u * b[1] - v * a[1]) / det, y: C.y + (v * a[0] - u * b[0]) / det, z: 0};
}
function pointVise() {
  const {x, y} = C.vise, loin = Math.hypot(x, y), angle = (Math.atan2(y, x) * 180 / Math.PI + 360) % 360, haut = el("input", {type: "number", step: "0.01", value: C.vise.z, style: "width:6em", "aria-label": "Hauteur au-dessus du plan, en ua", onchange: e => { C.vise = {...C.vise, z: +e.target.value || 0}; e.target.blur(); C.sale = true; vus.delete("carteFiche"); afficher(); }});
  return [el("h2", {textContent: "Un point de l'espace"}), table(["", ""], [ligne("Distance au Soleil", ua(loin)), ligne("Angle", `${angle.toFixed(0)} degrés`)]), el("label", {className: "ligne"}, "Hauteur au-dessus du plan des planètes (ua)", haut), ...passerPar(`route etape ${loin.toFixed(4)} ${angle.toFixed(2)} ${C.vise.z}`)];
}
function passerPar(ordre) {
  const jours = el("input", {type: "number", min: 0, max: 200, value: jourSurPlace, style: "width:5em", "aria-label": "Jours sur place", onchange: e => jourSurPlace = Math.max(0, Math.min(200, Math.round(+e.target.value || 0)))});
  return [el("div", {className: "ligne"}, el("label", {}, "Y rester ", jours, " jours"), bouton("Passer par ici", () => { jourSurPlace = Math.max(0, Math.min(200, Math.round(+jours.value || 0))); taper(ordre + (jourSurPlace ? ` jours ${jourSurPlace}` : "")); }, {className: "fort"})),
    ...route().slice(1)];
}
