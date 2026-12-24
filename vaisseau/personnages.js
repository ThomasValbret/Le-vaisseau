"use strict";
/* Les gens du bord, dessinés point par point : 12 de large, 16 de haut. Chacun garde toujours la même tête. */
const TEINTS = ["#f3cfb0", "#e2b48f", "#c99470", "#a8714c", "#8a5a3c", "#5f3d29"], TIGNASSES = ["#1b1412", "#3a251a", "#6a4025", "#a5622e", "#d8b46a", "#8f8a86", "#7a2f22"];
const COMBINAISONS = {machines: "#d97f34", navigation: "#9468b8", transmissions: "#4585c4", medecine: "#e9e4d8", securite: "#bb4335", intendance: "#c9b03e", armement: "#e8785c", science: "#58ab98", piratage: "#d9487f", combat: "#a75545", negociation: "#83b870"};
const graineDe = nom => [...nom].reduce((h, c) => Math.imul(h ^ c.charCodeAt(0), 16777619) >>> 0, 2166136261);
const sombre = (c, f = .7) => "#" + [1, 3, 5].map(i => Math.round(parseInt(c.slice(i, i + 2), 16) * f).toString(16).padStart(2, "0")).join("");
const planches = new Map();

/* pose : « debout », « marche1 », « marche2 », « couche » ; sens : « bas », « haut », « gauche », « droite » */
function portrait(nom, metier, {sens = "bas", pose = "debout", chef = false, blesse = false, age = 35} = {}) {
  const cle = [nom, metier, sens, pose, chef, blesse, age > 55].join("|"); let image = planches.get(cle); if (image) return image;
  image = document.createElement("canvas"); image.width = 12; image.height = 16; const g = image.getContext("2d"), n = graineDe(nom);
  const peau = TEINTS[n % 6], poil = age > 55 ? "#c9c5c0" : TIGNASSES[(n >>> 4) % 7], coupe = (n >>> 8) % 7, barbe = (n >>> 12) % 5 === 0, lunettes = (n >>> 15) % 5 === 0, large = (n >>> 18) % 3 === 0 ? 1 : 0, petit = (n >>> 21) % 4 === 0 ? 1 : 0;
  const tenue = COMBINAISONS[metier] || "#8b8f99", ombre = sombre(tenue), bottes = "#2b2731", p = (x, y, l, h, c) => { g.fillStyle = c; g.fillRect(x, y, l, h); };
  if (sens === "gauche") { g.translate(12, 0); g.scale(-1, 1); }
  const cote = sens === "gauche" || sens === "droite", dos = sens === "haut", y = petit, a = 3 - large, l = 6 + 2 * large;
  // Jambes
  const [g1, g2] = pose === "marche1" ? [1, 0] : pose === "marche2" ? [0, 1] : [0, 0];
  if (cote) { const e = pose === "marche1" ? 1 : pose === "marche2" ? -1 : 0; p(5 - e, 12, 2, 3, ombre); p(5 - e, 15, 3, 1, bottes); p(5 + e, 12, 2, 3, sombre(tenue, .85)); p(5 + e, 15, 3, 1, bottes); }
  else { p(4, 12, 2, 3 - g1, ombre); p(4, 15 - g1, 2, 1, bottes); p(6, 12, 2, 3 - g2, ombre); p(6, 15 - g2, 2, 1, bottes); }
  // Corps et bras
  if (cote) { p(4, 7 + y, 4, 6 - y, tenue); p(5, 8 + y, 2, 4 - y, ombre); p(5, 11, 2, 1, peau); }
  else { p(a, 7 + y, l, 5 - y, tenue); p(4, 11, 4, 2, tenue); p(a, 8 + y, 1, 3 - y, ombre); p(a + l - 1, 8 + y, 1, 3 - y, ombre); p(a, 11 - g1, 1, 1, peau); p(a + l - 1, 11 - g2, 1, 1, peau); p(4, 12, 4, 1, sombre(tenue, .5)); if (!dos) { p(6, 7 + y, 1, 4 - y, ombre); if (metier === "medecine") { p(4, 8 + y, 1, 1, "#d2503f"); } } }
  if (chef) { p(a, 7 + y, 2, 1, "#f0c75e"); p(a + l - 2, 7 + y, 2, 1, "#f0c75e"); }
  // Tête
  p(3, 2 + y, 6, 5, peau); p(3, 6 + y, 6, 1, sombre(peau, .85));
  if (!dos) { if (cote) { p(7, 4 + y, 1, 1, "#17131a"); } else { p(4, 4 + y, 1, 1, "#17131a"); p(7, 4 + y, 1, 1, "#17131a"); }
    if (lunettes) { g.globalAlpha = .75; cote ? p(6, 4 + y, 3, 1, "#a9d4e8") : (p(3, 4 + y, 2, 1, "#a9d4e8"), p(7, 4 + y, 2, 1, "#a9d4e8")); g.globalAlpha = 1; }
    if (barbe) { cote ? p(6, 6 + y, 3, 1, poil) : (p(3, 5 + y, 1, 2, poil), p(8, 5 + y, 1, 2, poil), p(4, 6 + y, 4, 1, poil)); } }
  // Cheveux : ras, courts, mi-longs, chignon, crête, longs, chauve
  if (coupe !== 6 || age < 40) { p(3, 1 + y, 6, dos ? 5 : 2, poil); if (coupe === 0) g.clearRect(3, 1 + y, 6, 1);
    if (cote) p(3, 2 + y, 2, 3, poil);
    if (coupe === 2 || coupe === 5) { p(2, 2 + y, 1, coupe === 5 ? 6 : 4, poil); if (!cote) p(9, 2 + y, 1, coupe === 5 ? 6 : 4, poil); if (dos) p(3, 5 + y, 6, coupe === 5 ? 3 : 1, poil); }
    if (coupe === 3) p(cote ? 2 : 5, y, 2, 2, poil); if (coupe === 4) { p(5, y, 2, 2, poil); } }
  if (blesse) { p(3, 3 + y, 6, 1, "#f5f1e8"); if (!dos) p(7, 3 + y, 1, 1, "#d2503f"); }
  planches.set(cle, image); return image;
}
/* Pose les pieds au bas de la case (x, y) ; T : taille d'une case à l'écran, en points. */
function dessinerPersonne(g, nom, metier, X, Y, T, o = {}) {
  const u = Math.max(1, Math.round(T * 1.3 / 16)), L = 12 * u, H = 16 * u; g.imageSmoothingEnabled = false;
  if (o.pose === "couche") { const im = portrait(nom, metier, {...o, sens: "bas", pose: "debout"}), h = 8 * u; g.drawImage(im, 0, 0, 12, 8, Math.round(X - L / 2), Math.round(Y - T * .95), L, h); g.fillStyle = o.lit ? "#dfe8e4" : "#5b7480"; g.fillRect(Math.round(X - T * .34), Math.round(Y - T * .95 + h - u), Math.round(T * .68), Math.round(T * .95 - h + u)); g.fillStyle = "#00000026"; g.fillRect(Math.round(X - T * .34), Math.round(Y - T * .95 + h + u), Math.round(T * .68), u); }
  else { g.fillStyle = "#0006"; g.beginPath(); g.ellipse(X, Y - u * .5, L * .36, u * 1.7, 0, 0, 7); g.fill(); g.drawImage(portrait(nom, metier, o), Math.round(X - L / 2), Math.round(Y - H), L, H); }
  g.imageSmoothingEnabled = true; return [X, Y - H, L, H];
}
function dessinerRobot(g, X, Y, T, corps, oeil, doute) {
  const u = Math.max(1, Math.round(T * 1.1 / 12)), p = (x, y, l, h, c) => { g.fillStyle = c; g.fillRect(Math.round(X + (x - 5) * u), Math.round(Y + (y - 12) * u), l * u, h * u); };
  if (doute) g.globalAlpha = .5; p(1, 11, 8, 1, "#0006"); p(1, 8, 2, 4, "#2b2731"); p(7, 8, 2, 4, "#2b2731"); p(2, 4, 6, 5, corps); p(3, 1, 4, 3, corps); p(2, 8, 6, 1, sombre(corps, .6)); p(3, 2, 4, 1, oeil); p(0, 5, 2, 1, sombre(corps, .75)); p(8, 5, 2, 1, sombre(corps, .75)); g.globalAlpha = 1;
}
const allonge = f => /guérit|^dort|à terre|porté/i.test(f);
/* Le buste seul, pour les listes et les dossiers. */
function buste(gens, chef, taille = 36) { const c = document.createElement("canvas"); c.width = 12; c.height = 12; c.className = "buste"; c.style.width = c.style.height = taille + "px"; c.getContext("2d").drawImage(portrait(gens.nom, gens.specialite, {chef, blesse: gens.repos > 0, age: gens.dossier?.age || 35}), 0, 0); c.setAttribute("aria-hidden", "true"); return c; }
