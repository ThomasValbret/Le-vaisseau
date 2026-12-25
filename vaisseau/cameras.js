"use strict";
/* Les caméras du bord : le voile sur ce que personne ne montre, et l'onglet où l'on pose, coupe et tourne. */
const camera = {modele: null, choisie: null};
const surCamera = plus => demander({type: "camera", ...plus});
const FLECHES = {0: "vers la droite", 45: "en bas à droite", 90: "vers le bas", 135: "en bas à gauche", 180: "vers la gauche", 225: "en haut à gauche", 270: "vers le haut", 315: "en haut à droite"};

let couverture = null, couvertureDe = null;
function vuIci() { if (couvertureDe !== etat.cameras) { couvertureDe = etat.cameras; const c = etat.cameras; couverture = {net: new Set(c.cases.map(String)), chaud: new Set(c.formes.map(String))}; } return couverture; }
function dessinerVoile() {   // le plan reste connu ; ce qui s'y passe, non
  if (!etat.cameras) return; const {g, T} = rendu, {net, chaud} = vuIci(), l = rendu.plan.largeur, taille = Math.ceil(T) + 1;
  for (let i = 0; i < rendu.structure.length; i++) { const t = rendu.structure[i]; if (!t || /coque|cloison/.test(t.type)) continue; const cle = caseIci(t.x, t.y).join(); if (net.has(cle)) continue;
    g.fillStyle = chaud.has(cle) ? "#3a1f4a99" : "#0b0d13a8"; g.fillRect(Math.floor(rendu.px(t.x)), Math.floor(rendu.py(t.y)), taille, taille); }
  for (const [x, y] of etat.cameras.chaleurs.filter(surEtage)) { const a = rendu.px(x + .5), b = rendu.py(y + .5), d = g.createRadialGradient(a, b, 0, a, b, T * .6); d.addColorStop(0, "#ffd27a"); d.addColorStop(.5, "#ff7d3c"); d.addColorStop(1, "#ff7d3c00"); g.fillStyle = d; g.fillRect(a - T * .6, b - T * .6, T * 1.2, T * 1.2); }
}
function dessinerCameras() {
  if (!etat.cameras) return; const {g, T} = rendu, ouvert = onglet === "cameras"; if (!ouvert && T < 16 * rendu.dpr) return;
  for (const c of etat.cameras.liste) { if (!c.case || !surEtage(c.case)) continue; const a = rendu.px(c.case[0] + .5), b = rendu.py(c.case[1] + (ouvert ? .5 : .2)), r = T * (ouvert ? .3 : .16), ton = c.panne ? "#ff7d5c" : c.malvenue ? "#f0c75e" : "#7fd8ff", v = c.vers * Math.PI / 180, m = Math.min(c.angle, 360) * Math.PI / 360;
    if (ouvert && !c.panne) { g.fillStyle = ton + (c.n === camera.choisie ? "55" : "26"); g.beginPath(); if (c.angle < 360) g.moveTo(a, b); g.arc(a, b, T * 2.2, v - m, v + m); g.closePath(); g.fill(); }
    disque(g, a, b, r, "#14161c"); g.strokeStyle = c.n === camera.choisie && ouvert ? "#fff" : ton; g.lineWidth = Math.max(1.5, r * .3); g.beginPath(); g.arc(a, b, r, 0, 7); g.stroke(); disque(g, a, b, r * .42, ton); }
}
function panneauCameras() {
  const c = etat.cameras, l = c.liste, r = [el("h2", {textContent: "Caméras"}), el("p", {textContent: `Vous voyez ce que montrent ${l.filter(x => !x.panne).length} caméras sur ${l.length}, et ce que vous avez sous les yeux. Ailleurs, le plan garde la dernière image.`}),
    el("p", {className: "doux", textContent: "Appeler quelqu'un à l'intercom vous dit où il est. Filmer un endroit où l'on dort, se lave ou se soigne coûte la confiance de l'équipage."})];
  r.push(...l.map(x => el("div", {className: "prop plat", onmouseenter: () => { camera.choisie = x.n; sale = true; }, onmouseleave: () => { camera.choisie = null; sale = true; }}, el("b", {textContent: `${x.lieu} : ${x.nom.toLowerCase()}`}),
    el("span", {className: x.panne ? "mal" : "doux", textContent: (x.panne ? `Aucune image, ${x.panne}.` : `Montre ${x.voit} cases` + (x.angle < 360 ? `, tournée ${FLECHES[x.vers]}.` : ", tout autour.")) + (x.intime ? " Elle montre un lieu privé, et l'équipage le prend mal." : x.malvenue ? " Elle montre un lieu collectif, et cet équipage n'est pas militaire." : "")}),
    el("div", {className: "ligne"}, x.angle < 360 ? bouton("Tourner", () => surCamera({faire: "tourner", n: x.n})) : null, bouton(x.coupee ? "Rallumer" : "Couper", () => surCamera({faire: x.coupee ? "rallumer" : "couper", n: x.n})), etat.mission ? null : bouton("Déposer", () => surCamera({faire: "retirer", n: x.n}), {title: "Rend la moitié du prix"})))));
  if (!l.length) r.push(el("p", {className: "mal", textContent: "Aucune caméra à bord. Vous ne voyez que la pièce où vous êtes."}));
  r.push(el("h3", {textContent: "En poser une"}));
  if (etat.mission) r.push(el("p", {className: "doux", textContent: "Il faut être à quai."}));
  else r.push(...c.choix.map(x => el("div", {className: "ligne"}, el("span", {style: "flex:1"}, el("b", {textContent: x.nom, title: x.usage}), el("br"), el("span", {className: "doux", textContent: [`${x.portee} cases`, x.suit ? "suit quelqu'un" : x.angle < 360 ? `sur ${x.angle} degrés` : "tout autour", x.nuit && "voit dans le noir", x.fumee && "voit dans la fumée", x.mur && "traverse une cloison", x.reserve && `tient ${x.reserve} h sans courant`, x.suppose && `devine ${x.suppose} % de ce qu'elle montre`, !x.lit && "ne reconnaît personne", !x.intime && "ne gêne personne", x.dans && `se loge ici : ${x.dans}`].filter(Boolean).join(", ") + "."})),
    x.suit ? bouton(`Confier à ${choisi}, ${x.prix.toLocaleString("fr")} crédits`, () => surCamera({faire: "poser", modele: x.cle, porteur: choisi}), {disabled: x.prix > etat.credits}) : bouton(camera.modele === x.cle ? "Cliquez le plan" : `Poser, ${x.prix.toLocaleString("fr")} crédits`, () => { camera.modele = camera.modele === x.cle ? null : x.cle; vus.delete("panneau"); afficher(); }, {"aria-pressed": camera.modele === x.cle, disabled: x.prix > etat.credits}))));
  return r;
}
function poserCamera(x, y) {
  if (onglet !== "cameras" || !camera.modele || etat.mission) return false;
  const modele = camera.modele; camera.modele = null; vus.delete("panneau"); surCamera({faire: "poser", modele, case: caseIci(x, y)}); return true;
}
