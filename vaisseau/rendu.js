"use strict";
/* Dessine n'importe quel vaisseau en tuiles : { largeur, hauteur, tuiles, compartiments }.
   Même format que chantier/vaisseau.py, exporter(). Une tuile couvre 2 m sur 2 m.
   Le décor est peint par morceaux gardés en mémoire : seul ce qui est à l'écran est calculé. */

const bruit = (x, y, k = 0) => { let h = (x * 374761393 + y * 668265263 + k * 982451653) | 0; h = Math.imul(h ^ (h >>> 13), 1274126177); return ((h ^ (h >>> 16)) >>> 0) / 4294967296; };
const rond = (g, x, y, l, h, r, c) => { g.fillStyle = c; g.beginPath(); g.roundRect(x, y, l, h, r); g.fill(); };
const disque = (g, x, y, r, c) => { g.fillStyle = c; g.beginPath(); g.arc(x, y, r, 0, 7); g.fill(); };
const carre = (g, x, y, l, h, c) => { g.fillStyle = c; g.fillRect(x, y, l, h); };

/* mur : dessus, reflet, face ; sol : voile posé sur la couleur de la salle */
const MATERIAUX = {
  magnetique: {nom: "Alliage magnétique", mur: ["#3e7275", "#89cfbf", "#1a424c"], sol: "#42b5a955"},
  acier: {nom: "Acier", mur: ["#8d8796", "#a9a3b1", "#4b4654"], sol: null},
  aluminium: {nom: "Aluminium", mur: ["#c3cad0", "#e4e9ec", "#77808a"], sol: "#ffffff26"},
  regolithe: {nom: "Régolithe fritté", mur: ["#b08a66", "#cba883", "#6b4e38"], sol: "#c98f5a40"},
  titane: {nom: "Titane", mur: ["#7190ab", "#9bb7ce", "#3b5066"], sol: "#6f9cc038"},
  composite: {nom: "Composite carbone", mur: ["#45434d", "#66636f", "#201e26"], sol: "#0000004d"},
};
const SOLS = {com: "#46566b", passerelle: "#574a63", infirmerie: "#94aca5", reacteur: "#5e4a44", vie: "#575f45", quartiers: "#80674a", soute: "#6b5b48"};
/* Vue de loin et style tuiles : une couleur et un signe par équipement */
const EQUIPEMENTS = {
  console: ["#79d0d6", "╤"], antenne: ["#7fb0e6", "¥"], siege: ["#8f74a3", "╥"], pompe: ["#c08a6a", "○"], couchette: ["#a4573f", "Θ"], medical: ["#e8efea", "≡"],
  reacteur: ["#ffab5e", "☼"], reservoir: ["#9cc7cd", "O"], serre: ["#86b84e", "♣"], soute: ["#c59b5f", "■"], pilotage: ["#79d0d6", "╤"], transmissions: ["#7fb0e6", "¥"],
  archive: ["#e6c66a", "◊"], cabine: ["#c98f7a", "∩"], dortoir: ["#7f8fb0", "D"], cuisine: ["#e0a25a", "≈"], recycleur: ["#a5c9b4", "§"], atelier: ["#d99a4e", "Π"], bouclier: ["#8f9dff", "◎"],
  armurerie: ["#c9705c", "J"], capteur: ["#d9e6ee", "¤"], hangar: ["#8fc7a0", "Y"], navette: ["#e9e4d8", "N"], automate: ["#79d0d6", "I"], baie_intrusion: ["#ff5c7a", "Q"], radiateur: ["#d6cfd9", "‖"], moteur: ["#ff9d5c", "◄"], moteur_plasma: ["#a78bff", "◄"], antimissile: ["#ff7d5c", "↑"], lance_missiles: ["#ffb08a", "m"], affut_missiles: ["#ffb08a", ":"], arme: ["#ffd05c", "†"],
  reacteur_fission: ["#9be86a", "☼"], reserve_eau: ["#5aa9e6", "O"], recycleur_eau: ["#5aa9e6", "§"], reserve_oxygene: ["#e9f4ff", "O"], vestiaire: ["#e9e4d8", "V"], chambre_commandant: ["#c98f7a", "∩"], commandement: ["#e6c66a", "╤"], poste_tir: ["#ff7d5c", "╤"], poste_drones: ["#8fc7a0", "╤"], magasin_munitions: ["#ffb08a", "▣"], lance_leurres: ["#ffd05c", "∴"], salle_repos: ["#c08fb0", "◦"],
  congelateur: ["#9cc7cd", "F"], armoire_froide_medicale: ["#e8efea", "f"], vivarium: ["#86b84e", "v"], cuve_cryogenique: ["#b9d9ff", "y"], coffre_blinde: ["#c59b5f", "▣"],
};
const HABIT = {1: "#e08a3c", 2: "#d2503f", 3: "#a779c9", 4: "#4f8fd0", 5: "#e9e4d8", 6: "#d9c04a"}, PEAU = {1: "#e2b48f", 2: "#8a5a3c", 3: "#f0c9a8", 4: "#c99470", 5: "#6e4630", 6: "#e6bd94"}, CHEVEUX = {1: "#7a3420", 2: "#1d1512", 3: "#d8b46a", 4: "#2b201a", 5: "#18110e", 6: "#22181a"};

/* Le jet de chaque propulsion : cœur, bord, halo */
const FLAMMES = {moteur: ["#fff3d0", "#ff9d5c", "255,140,80"], moteur_plasma: ["#f1ecff", "#a78bff", "150,120,255"], moteur_chimique: ["#ffffff", "#ffd05c", "255,200,90"], moteur_nucleaire: ["#ffe9e0", "#ff7d5c", "255,110,80"], moteur_ionique: ["#e8fbff", "#5cc8ff", "90,190,255"],
  moteur_hall: ["#e6fff8", "#5ce0c0", "90,224,190"], moteur_magnetoplasma: ["#ffe9ff", "#e07bff", "220,120,255"], propulseur_solide: ["#fff8e0", "#ffb23c", "255,170,60"], moteur_fragments: ["#f0ffe0", "#a6e05c", "160,224,90"], moteur_pulse: ["#ffffff", "#ff8ad0", "255,130,200"],
  moteur_antimatiere: ["#ffffff", "#8fb0ff", "140,170,255"], moteur_sel: ["#e8fff0", "#4fe08a", "80,224,140"]};
const VOILES = {voile_solaire: "#e9d9a8", voile_laser: "#ff9a9a", voile_magnetique: "#8f9dff", voile_fragments: "#a6e05c", magnetovoile: "#7fb0e6", miroir_photons: "#e4f6f6", miroir_annihilation: "#c9b8ff"};
for (const [k, c] of Object.entries(FLAMMES)) EQUIPEMENTS[k] ||= [c[1], "◄"];
for (const [k, c] of Object.entries(VOILES)) EQUIPEMENTS[k] ||= [c, ")"];
Object.assign(EQUIPEMENTS, {tuyeres_froides: ["#d9e6ee", "‹"], tuyeres_liquides: ["#ffb08a", "‹"], tuyeres_electriques: ["#79d0d6", "‹"], reservoir_liquide: ["#d9a066", "O"], reservoir_hydrogene: ["#b9d9ff", "O"], reservoir_gaz: ["#c7a8e6", "O"], soute_charges: ["#e0574f", "O"]});

const SOL = new Set(["pont", "chassis"]);
const HORS_USAGE = 300, ABIME = 700, LOIN = 9;  // LOIN : sous cette taille en pixels, dessin simplifié

class Rendu {
  constructor(toile, {style = "leche", fondTransparent = false, marge = 2, clic = () => {}, survol = null, change = () => {}, molette = () => true} = {}) {
    Object.assign(this, {toile, style, fondTransparent, marge, clic, survol, change, molette, morceaux: new Map(), T: 0, x: 0, y: 0});
    this.g = toile.getContext("2d"); this._gestes();
  }

  /* ---------- Modèle ---------- */
  charger(plan, etage = 0) {   // un seul étage à la fois ; les bornes, elles, valent pour tous
    this.plan = plan; this.tuiles = plan.tuiles.filter(t => (t.z || 0) === etage); const {largeur: l, hauteur: h} = plan;
    this.structure = new Array(l * h); this.equipement = new Array(l * h);
    this.bornes = [l, h, 0, 0]; const b = this.bornes;
    for (const t of this.tuiles) this[t.couche][t.y * l + t.x] = t;
    for (const t of plan.tuiles) {
      b[0] = Math.min(b[0], t.x); b[1] = Math.min(b[1], t.y); b[2] = Math.max(b[2], t.x + 1); b[3] = Math.max(b[3], t.y + 1);
    }
    if (!plan.tuiles.length) this.bornes = [0, 0, l, h];
    this.pieces = plan.compartiments.map(c => ({...c, cases: [], boite: [l, h, 0, 0]}));
    for (const t of this.tuiles) if (t.couche === "structure" && t.compartiment != null) {
      const p = this.pieces[t.compartiment], q = p.boite; p.cases.push(t);
      q[0] = Math.min(q[0], t.x); q[1] = Math.min(q[1], t.y); q[2] = Math.max(q[2], t.x + 1); q[3] = Math.max(q[3], t.y + 1);
    }
    for (const p of this.pieces) p.lampes = this._lampes(p);
    this._blocs(); this.oublier();
  }
  s(x, y) { return x < 0 || y < 0 || x >= this.plan.largeur || y >= this.plan.hauteur ? undefined : this.structure[y * this.plan.largeur + x]; }
  e(x, y) { return x < 0 || y < 0 || x >= this.plan.largeur || y >= this.plan.hauteur ? undefined : this.equipement[y * this.plan.largeur + x]; }
  mur(x, y) { const t = this.s(x, y); return !!t && !SOL.has(t.type); }
  piece(x, y) { const i = this.s(x, y)?.compartiment; return i == null ? null : this.pieces[i]; }
  franchissable(x, y) { const e = this.e(x, y); return !!this.s(x, y)?.franchissable && (!e || e.franchissable); }
  oublier() { this.morceaux.clear(); }

  /* Une lampe tous les quatorze mètres environ, toujours sur une case de la pièce */
  _lampes(p) {
    const [a, b, c, d] = p.boite, nx = Math.ceil((c - a) / 15), ny = Math.ceil((d - b) / 10), r = new Map();
    if (!p.cases.length) return [];
    const portee = Math.max(3, Math.min(9, Math.max((c - a) / nx, (d - b) / ny) * .6));
    for (let i = 0; i < nx; i++) for (let j = 0; j < ny; j++) {
      const x = a + (i + .5) * (c - a) / nx, y = b + (j + .5) * (d - b) / ny;
      if (this.piece(Math.floor(x), Math.floor(y)) === p) r.set(x + "," + y, [x, y, portee]);
    }
    if (!r.size) { const mx = (a + c) / 2, my = (b + d) / 2, t = p.cases.reduce((m, t) => Math.hypot(t.x - mx, t.y - my) < Math.hypot(m.x - mx, m.y - my) ? t : m); r.set("", [t.x + .5, t.y + .5, portee]); }
    return [...r.values()];
  }
  /* Réacteurs et lits voisins : une seule grande machine, un lit de deux cases */
  _blocs() {
    const vus = new Set();
    for (const t of this.tuiles) {
      if (t.couche !== "equipement" || vus.has(t)) continue;
      const meme = (x, y) => { const o = this.e(x, y); return o && o.type === t.type && o.materiau === t.materiau && !vus.has(o); }; let w = 1, h = 1;
      if (t.type === "reacteur" || t.type === "reacteur_fission") { while (meme(t.x + w, t.y)) w++; const ligne = y => { for (let i = 0; i < w; i++) if (!meme(t.x + i, y)) return false; return true; }; while (ligne(t.y + h)) h++; if (w < 2 || h < 2) w = h = 1; }
      else if ((t.type === "couchette" || t.type === "medical") && meme(t.x, t.y + 1)) h = 2;
      for (let i = 0; i < w; i++) for (let j = 0; j < h; j++) { const o = this.e(t.x + i, t.y + j); vus.add(o); o.tete = t; }
      t.bloc = [w, h];
    }
  }

  /* ---------- Caméra : (x, y) est la case au centre, T la taille d'une case en pixels ---------- */
  get dpr() { return Math.min(3, devicePixelRatio || 1); }
  ajustee() { const [a, b, c, d] = this.bornes, m = 2 * this.marge; return Math.max(1, Math.floor(Math.min(this.toile.width / (c - a + m), this.toile.height / (d - b + m)))); }
  toutVoir() { const [a, b, c, d] = this.bornes; this.x = (a + c) / 2; this.y = (b + d) / 2; this.T = this.ajustee(); this.entier = true; this._bouge(); }
  taille(l, h) {
    if (this.toile.width !== l || this.toile.height !== h) { this.toile.width = l; this.toile.height = h; this.ciel = null; }
    if (this.entier || !this.T) this.toutVoir(); else this._bouge();
  }
  zoomer(f, px = this.toile.width / 2, py = this.toile.height / 2) {
    const min = this.ajustee(), max = Math.max(min, Math.round(80 * this.dpr)), v = f > 1 ? Math.max(this.T + 1, Math.round(this.T * f)) : Math.min(this.T - 1, Math.round(this.T * f)), T = Math.max(min, Math.min(max, v));
    if (T === this.T) return false;
    const [cx, cy] = this.case(px, py); this.T = T; this.entier = T === min;
    if (this.entier) { this.toutVoir(); return true; }
    this.x = cx - (px - this.toile.width / 2) / T; this.y = cy - (py - this.toile.height / 2) / T; this._bouge(); return true;
  }
  viser(p) { const [a, b, c, d] = p.boite; this.T = Math.max(this.ajustee(), Math.min(Math.round(60 * this.dpr), Math.floor(Math.min(this.toile.width / (c - a + 4), this.toile.height / (d - b + 4))))); this.x = (a + c) / 2; this.y = (b + d) / 2; this.entier = this.T === this.ajustee(); if (this.entier) this.toutVoir(); else this._bouge(); }
  _bouge() { const [a, b, c, d] = this.bornes; this.x = Math.max(a, Math.min(c, this.x)); this.y = Math.max(b, Math.min(d, this.y)); this.toile.style.touchAction = this.entier ? "pan-y" : "none"; this.change(); }
  px(x) { return Math.round(this.toile.width / 2 - this.x * this.T) + x * this.T; }
  py(y) { return Math.round(this.toile.height / 2 - this.y * this.T) + y * this.T; }
  case(px, py) { return [this.x + (px - this.toile.width / 2) / this.T, this.y + (py - this.toile.height / 2) / this.T]; }
  _gestes() {
    const c = this.toile, doigts = new Map(); let depart = null, glisse = false, ecart = 0;
    const point = e => { const r = c.getBoundingClientRect(); return [(e.clientX - r.left) * c.width / r.width, (e.clientY - r.top) * c.height / r.height]; };
    const distance = () => { const [a, b] = [...doigts.values()]; return Math.hypot(a[0] - b[0], a[1] - b[1]); };
    c.addEventListener("pointerdown", e => { if (e.button) return; doigts.set(e.pointerId, point(e)); depart = point(e); if (doigts.size === 1) glisse = false; else { glisse = true; ecart = distance(); } try { c.setPointerCapture(e.pointerId); } catch {} });
    c.addEventListener("pointermove", e => {
      const p = point(e), q = doigts.get(e.pointerId);
      if (!q) { this.survol?.(...this.case(...p), e); return; }
      doigts.set(e.pointerId, p);
      if (doigts.size === 2) { const n = distance(), f = n / ecart; if (f > 1.08 || f < .93) { const [a, b] = [...doigts.values()]; this.zoomer(f, (a[0] + b[0]) / 2, (a[1] + b[1]) / 2); ecart = n; } return; }
      if (!glisse && Math.hypot(p[0] - depart[0], p[1] - depart[1]) < 5 * this.dpr) return;
      if (!glisse) { glisse = true; q[0] = depart[0]; q[1] = depart[1]; }
      if (this.entier) return;
      this.x -= (p[0] - q[0]) / this.T; this.y -= (p[1] - q[1]) / this.T; this._bouge();
    });
    c.addEventListener("pointerup", e => { if (doigts.delete(e.pointerId) && !glisse) this.clic(...this.case(...point(e))); });
    c.addEventListener("pointercancel", e => doigts.delete(e.pointerId));
    c.addEventListener("pointerleave", () => this.survol?.(null));
    c.addEventListener("wheel", e => { if ((e.ctrlKey || this.molette(e)) && this.zoomer(e.deltaY < 0 ? 1.2 : 1 / 1.2, ...point(e)) || e.ctrlKey) e.preventDefault(); }, {passive: false});
    c.addEventListener("keydown", e => {
      const pas = {ArrowLeft: [-3, 0], ArrowRight: [3, 0], ArrowUp: [0, -3], ArrowDown: [0, 3]}[e.key];
      if (pas && !this.entier) { this.x += pas[0]; this.y += pas[1]; this._bouge(); }
      else if (e.key === "+" || e.key === "=") this.zoomer(1.25); else if (e.key === "-") this.zoomer(.8); else if (e.key === "0") this.toutVoir(); else return;
      e.preventDefault();
    });
  }

  /* ---------- Décor ---------- */
  fond() {
    const {g, toile, T} = this; g.setTransform(1, 0, 0, 1, 0, 0);
    // La passerelle fournit son fond sous les deux toiles, sans recouvrir le plan.
    if (this.fondTransparent && this.style !== "tuiles") {
      g.clearRect(0, 0, toile.width, toile.height);
    } else {
      if (!this.ciel || this.ciel.style !== this.style) this.ciel = this._ciel();
      g.drawImage(this.ciel.image, 0, 0);
    }
    const N = Math.max(4, Math.round(512 / T)), [x0, y0] = this.case(0, 0), [x1, y1] = this.case(toile.width, toile.height), [a, b, c, d] = this.bornes;
    for (let j = Math.floor(Math.max(y0, b - 1) / N); j * N < Math.min(y1, d + 1); j++) for (let i = Math.floor(Math.max(x0, a - 1) / N); i * N < Math.min(x1, c + 1); i++)
      g.drawImage(this._morceau(i, j, N), this.px(i * N), this.py(j * N));
  }
  _ciel() {
    const image = document.createElement("canvas"), W = image.width = this.toile.width, H = image.height = this.toile.height, g = image.getContext("2d"), u = 18 * this.dpr;
    if (this.style === "tuiles") { carre(g, 0, 0, W, H, "#000"); g.font = `${u}px monospace`; g.fillStyle = "#77727f"; for (let i = 0; i < W * H / (u * u * 12); i++) g.fillText(bruit(i, 2) > .7 ? "*" : "·", bruit(i, 3) * W, bruit(i, 4) * H); }
    else { const c = g.createRadialGradient(W*.5, H*.48, 0, W*.5, H*.48, Math.max(W,H)*.65); c.addColorStop(0, "#24404a"); c.addColorStop(1, "#060e14"); g.fillStyle = c; g.fillRect(0, 0, W, H);
      for (let i = 0; i < 180; i++) disque(g, bruit(i, 1) * W, bruit(i, 2) * H, (.03 + bruit(i, 3) * .06) * u, `rgba(255,240,225,${.25 + bruit(i, 4) * .6})`); }
    return {image, style: this.style};
  }
  _morceau(i, j, N) {
    const cle = `${this.style} ${this.T} ${i} ${j}`; let m = this.morceaux.get(cle);
    if (m) { this.morceaux.delete(cle); this.morceaux.set(cle, m); return m; }
    m = document.createElement("canvas"); m.width = m.height = N * this.T; const g = m.getContext("2d"); g.translate(-i * N * this.T, -j * N * this.T);
    // On déborde de deux cases : ombres et coque passent d'un morceau à l'autre.
    const zone = [i * N - 2, j * N - 2, (i + 1) * N + 2, (j + 1) * N + 2];
    (this.style === "tuiles" ? this._tuiles : this.T < LOIN ? this._loin : this._leche).call(this, g, zone, this.T);
    this.morceaux.set(cle, m); if (this.morceaux.size > 140) this.morceaux.delete(this.morceaux.keys().next().value);
    return m;
  }
  *_cases([a, b, c, d]) { for (let y = b; y < d; y++) for (let x = a; x < c; x++) { const s = this.s(x, y), e = this.e(x, y); if (s || e) yield [x, y, s, e]; } }
  _contour(x, y, t) {
    const chemin = new Path2D();
    const points = carene.contours((a,b) => this.s(x+a, y+b))(0);
    points.forEach(([a,b],i) => chemin[i ? "lineTo" : "moveTo"]((x+.5+a)*t, (y+.5+b)*t));
    chemin.closePath();
    return chemin;
  }
  _coque(g, zone, t) {
    const bord = [...this._cases(zone)].filter(([x, y, s]) => s && (!this.s(x - 1, y) || !this.s(x + 1, y) || !this.s(x, y - 1) || !this.s(x, y + 1)));
    if (typeof carene !== "undefined") {
      const chemin = new Path2D();
      for (const [x,y] of bord) chemin.addPath(this._contour(x,y,t));
      g.save();
      g.lineJoin = "round";
      for (const [d,c] of [[.54,"#071216"],[.43,"#697a7a"],[.37,"#1d3039"],[.17,"#b7a16e"],[.11,"#192125"]]) {
        g.lineWidth = t*d;
        g.strokeStyle = c;
        g.stroke(chemin);
      }
      g.restore();
      return;
    }
    for (const [d, c] of [[.61, "#071216"], [.52, "#5e7a7c"], [.46, "#182c33"], [.24, "#a17f54"], [.18, "#24363a"]]) for (const [x, y] of bord) rond(g, (x - d) * t, (y - d) * t, (1 + 2 * d) * t, (1 + 2 * d) * t, d * t, c);
  }
  _sol(p, s) { return s.type === "chassis" ? "#2b2833" : p ? SOLS[p.modules[0]] || "#5a5562" : "#5a5562"; }
  _materiau(s) { return MATERIAUX[s.materiau] || {mur:["#63757a","#afc3c6","#36454b"], sol:null}; }

  _loin(g, zone, t) {
    this._coque(g, zone, t);
    for (const [x, y, s, e] of this._cases(zone)) {
      if (s) { const m = this._materiau(s); carre(g, x * t, y * t, t, t, SOL.has(s.type) ? this._sol(this.piece(x, y), s) : s.type === "porte" || s.type === "sas" ? "#e0a25a" : m.mur[0]); }
      if (s && (s.trappe || s.type === "echelle")) carre(g, x * t, y * t, t, t, "#e6c66a");
      if (e) { const r = Math.max(1, Math.floor(t * .14)); carre(g, x * t + r, y * t + r, t - 2 * r, t - 2 * r, (EQUIPEMENTS[e.type] || ["#c59b5f"])[0]); }
      if (((e || s).etat ?? 1000) < ABIME) carre(g, x * t, y * t, t, t, ((e || s).etat ?? 1000) < HORS_USAGE ? "#ff4a2ccc" : "#ff7d5c66");
    }
  }
  _tuiles(g, zone, t) {
    const signe = (c, x, y, couleur, gras) => glyphe(g, c, (x + .5) * t, (y + .54) * t, t, couleur, gras);
    for (const [x, y, s, e] of this._cases(zone)) {
      const p = this.piece(x, y), v = e || s, X = x * t, Y = y * t; carre(g, X, Y, t, t, "#000");
      if (p) { g.globalAlpha = .4; carre(g, X, Y, t, t, this._sol(p, s)); g.globalAlpha = 1; }
      const casse = (v.etat ?? 1000) < HORS_USAGE;
      if (e) signe((EQUIPEMENTS[e.type] || [0, "■"])[1], x, y, casse ? "#ff6a48" : (EQUIPEMENTS[e.type] || ["#c59b5f"])[0], true);
      else if (s.trappe && SOL.has(s.type)) signe("▼", x, y, casse ? "#ff6a48" : "#e6c66a", true);
      else if (SOL.has(s.type)) signe(casse ? "≈" : s.type === "chassis" ? "," : [".", ",", "·", "'"][Math.floor(bruit(x, y) * 4)], x, y, casse ? "#ff6a48" : "#8f8896", casse);
      else if (s.type === "echelle") signe("H", x, y, casse ? "#ff6a48" : "#e6c66a", true);
      else if (s.type === "porte" || s.type === "sas") signe(s.type === "sas" ? "╬" : "┼", x, y, casse ? "#ff6a48" : "#d9a066", true);
      else { carre(g, X, Y, t, t, this._materiau(s).mur[2]); signe("▓", x, y, casse ? "#ff6a48" : this._materiau(s).mur[0]); }
    }
  }
  _echelle(g, X, Y, t) {
    carre(g, X, Y, t, t, "#6c6a78"); rond(g, X + t * .12, Y + t * .1, t * .76, t * .8, t * .1, "#1b1822"); for (const u of [.28, .66]) carre(g, X + t * u, Y + t * .06, t * .06, t * .88, "#e6c66a"); for (let i = 0; i < 5; i++) carre(g, X + t * .28, Y + t * (.16 + i * .165), t * .44, t * .05, "#e6c66a");
  }
  /* Par où l'on change d'étage : redessiné par-dessus le voile, car on connaît son vaisseau même là où personne ne regarde */
  passages() {
    const {g, T: t} = this;
    for (const s of this.tuiles) {
      if (s.couche !== "structure" || (s.etat ?? 1000) < ABIME || this.e(s.x, s.y) || !(s.trappe || s.type === "echelle")) continue;
      const X = this.px(s.x), Y = this.py(s.y), monte = s.type === "echelle";
      if (t < LOIN * this.dpr) carre(g, X, Y, t, t, "#e6c66a");
      else if (this.style === "tuiles") glyphe(g, monte ? "H" : "▼", X + t * .5, Y + t * .54, t, "#e6c66a", true);
      else {
        g.save(); g.shadowColor = "#ffd76a"; g.shadowBlur = t * .5; rond(g, X - t * .04, Y - t * .04, t * 1.08, t * 1.08, t * .12, "#e6c66a"); g.restore();
        if (monte) this._echelle(g, X, Y, t); else this._trappe(g, X, Y, t);
        if (this.legendes !== false) this._mener(g, s, X, Y, t, monte);
      }
    }
  }
  /* Où mène cette échelle : écrit sur la paroi d'à côté */
  _mener(g, s, X, Y, t, monte) {
    const nom = this.noms?.[(s.z || 0) + (monte ? 1 : -1)], texte = (monte ? "▲ " : "▼ ") + (nom || "étage"), h = Math.min(13 * this.dpr, t * .42);
    if (h < 9 * this.dpr) return;
    g.font = `700 ${h}px "Segoe UI",system-ui,"Noto Sans",sans-serif`; g.textBaseline = "middle"; g.textAlign = "center";
    const l = g.measureText(texte).width + h, bas = this.mur(s.x, s.y + 1) || !this.s(s.x, s.y + 1), y = bas ? Y + t * 1.5 : Y - t * .5;
    rond(g, X + t / 2 - l / 2, y - h * .75, l, h * 1.5, h * .3, "#e6c66a"); g.fillStyle = "#1b1822"; g.fillText(texte, X + t / 2, y); g.textAlign = "left";
  }
  /* L'arrivée d'une échelle : un trou bordé de jaune, et le haut des montants qui en sort */
  _trappe(g, X, Y, t) {
    rond(g, X + t * .08, Y + t * .08, t * .84, t * .84, t * .1, "#e6c66a"); rond(g, X + t * .16, Y + t * .16, t * .68, t * .68, t * .06, "#1b1822");
    for (const u of [.32, .62]) carre(g, X + t * u, Y + t * .4, t * .06, t * .44, "#e6c66a");
    for (const v of [.5, .66]) carre(g, X + t * .32, Y + t * v, t * .36, t * .05, "#e6c66a");
  }
  _leche(g, zone, t) {
    this._coque(g, zone, t); const cases = [...this._cases(zone)];
    // Sols
    for (const [x, y, s] of cases) { if (!s || !SOL.has(s.type)) continue; const X = x * t, Y = y * t, p = this.piece(x, y), m = this._materiau(s);
      carre(g, X, Y, t, t, this._sol(p, s)); if (s.type === "chassis") { for (let i = 0; i < 3; i++) { carre(g, X, Y + t * (.1 + i * .33), t, t * .08, m.mur[2]); carre(g, X + t * (.1 + i * .33), Y, t * .08, t, m.mur[2]); } continue; }
      if (m.sol) carre(g, X, Y, t, t, m.sol);
      if (typeof carene !== "undefined") carre(g, X, Y, t, t, carene.finition(s).fond+"36");
      if (p?.modules[0] === "quartiers" && s.materiau !== "regolithe") { carre(g, X, Y + t * .47, t, t * .05, "#00000020"); carre(g, X + (y & 1 ? .3 : .75) * t, Y, t * .05, t * .5, "#00000020"); }
      else if (s.materiau === "regolithe") for (let i = 0; i < 4; i++) disque(g, X + bruit(x, y, i + 20) * t, Y + bruit(x, y, i + 30) * t, t * (.03 + bruit(x, y, i) * .05), i & 1 ? "#00000026" : "#ffe6c52b");
      else if (s.materiau === "composite") { g.strokeStyle = "#ffffff12"; g.lineWidth = t * .05; g.beginPath(); for (let i = 0; i < 4; i++) { g.moveTo(X + i * t / 4, Y + t); g.lineTo(X + (i + 1) * t / 4, Y); } g.stroke(); }
      else { carre(g, X, Y, t, t * .05, "#ffffff12"); carre(g, X, Y, t * .05, t, "#ffffff12"); carre(g, X, Y + t * .95, t, t * .05, "#00000024"); }
      if (bruit(x, y, 4) > .8) carre(g, X, Y, t, t, "#0000000f");
      if (typeof illustrations !== "undefined" && s.materiau !== "regolithe") {
        illustrations.plaque(g, illustrations.motif(s), X, Y, t, t, .36);
      }
      if (s.trappe) this._trappe(g, X, Y, t); }
    // Parois : dessus clair, face sombre, ombre portée sur le sol
    for (const [x, y, s] of cases) { if (!s || SOL.has(s.type)) continue; const X = x * t, Y = y * t, [haut, reflet, face] = this._materiau(s).mur, passe = s.type === "porte" || s.type === "sas";
      if (s.type === "echelle") { this._echelle(g, X, Y, t); continue; }
      if (passe) { const v = this.mur(x, y - 1) && this.mur(x, y + 1), c = s.type === "sas" ? "#f0c75e" : "#e0a25a"; carre(g, X, Y, t, t, "#37323d"); if (v) { carre(g, X, Y, t, t * .14, c); carre(g, X, Y + t * .86, t, t * .14, c); carre(g, X + t * .46, Y + t * .14, t * .08, t * .72, "#1f1b25"); } else { carre(g, X, Y, t * .14, t, c); carre(g, X + t * .86, Y, t * .14, t, c); if (s.type === "sas") carre(g, X + t * .14, Y + t * .46, t * .72, t * .08, "#1f1b25"); }
        if (s.type === "sas") { g.fillStyle = "#f0c75e"; for (let i = 0; i < 3; i++) g.fillRect(X + t * (.2 + i * .23), Y + t * .2, t * .12, t * .12); } continue; }
      if (typeof carene !== "undefined" && s.type === "coque") {
        const f = carene.finition(s);
        const vertical = !this.s(x-1,y) || !this.s(x+1,y);
        const contour = this._contour(x, y, t);
        g.save();
        g.clip(contour);
        g.translate(X, Y);
        g.scale(t, t);
        if (vertical) { g.translate(1,0); g.rotate(Math.PI/2); }
        carre(g, 0, 0, 1, 1, f.fond);
        illustrations.panneau(g, [((vertical ? y : x)%6)/6, 0, 1/6, 1, f.bande, f.voile]);
        carre(g, 0, .89, 1, .11, "#18263580");
        carre(g, 0, 0, 1, .05, "#ffffff55");
        g.restore();
        continue;
      }
      carre(g, X, Y, t, t, haut); if (!this.mur(x, y - 1)) carre(g, X, Y, t, t * .12, reflet);
      if (s.materiau === "composite") { g.strokeStyle = "#ffffff1c"; g.lineWidth = t * .06; g.beginPath(); for (let i = 0; i < 3; i++) { g.moveTo(X + i * t / 3, Y + t * .5); g.lineTo(X + (i + 1) * t / 3, Y + t * .12); } g.stroke(); }
      if (s.materiau === "regolithe") for (let i = 0; i < 3; i++) disque(g, X + bruit(x, y, i) * t, Y + (.15 + bruit(x, y, i + 5) * .3) * t, t * .06, "#7c5a3f66");
      if (typeof illustrations !== "undefined" && s.materiau !== "regolithe") {
        illustrations.plaque(g, illustrations.motif(s), X, Y, t, t, .42);
      }
      if (s.materiau === "titane" || s.materiau === "aluminium") disque(g, X + t * .5, Y + t * .3, t * .05, face);
      if (this.s(x, y + 1) && !this.mur(x, y + 1)) { carre(g, X, Y + t * .5, t, t * .5, face); carre(g, X, Y + t, t, t * .28, "#0000003d"); }
      if (this.s(x + 1, y) && !this.mur(x + 1, y)) carre(g, X + t, Y, t * .16, t, "#00000030"); }
    // Équipements ; un grand bloc peut commencer dans un autre morceau
    const faits = new Set();
    for (const [, , , e] of cases) if (e && !faits.has(e.tete)) { faits.add(e.tete); this._meuble(g, e.tete, t); }
    // Les dessus des meubles sont attachés à leur emprise, avant les dégâts et le voile.
    if (typeof illustrations !== "undefined") for (const e of faits) {
      const i = illustrations.motif(e);
      const [w,h] = e.bloc;
      if (i != null && (i !== 13 || e.type === "console") && (i !== 10 || e.type in FLAMMES && this.plan.axe?.[2])) {
        illustrations.plaque(g, i, (e.x+.045)*t, (e.y+.045)*t, (w-.09)*t, (h-.09)*t, .74);
      }
      const f = carene.finition(e);
      if (e.materiau && this.s(e.x,e.y)) {
        const X = (e.x+.06)*t, Y = (e.y+.06)*t;
        carre(g, X,Y, (w-.12)*t, (h-.12)*t, f.fond+"2b");
        carre(g, X,Y, (w-.12)*t, .055*t, f.trait);
      }
      carene.marquer(g, this.plan, e, e.x*t, e.y*t, w*t, h*t);
    }
    // Dégâts
    for (const [x, y, s, e] of cases) { const etat = ((e || s).etat ?? 1000); if (etat >= ABIME) continue; const a = (x + .5) * t, b = (y + .5) * t, grave = etat < HORS_USAGE;
      if (grave) { g.fillStyle = "#1a0f0c99"; g.beginPath(); g.ellipse(a, b, t * .46, t * .34, bruit(x, y) * 3, 0, 7); g.fill(); }
      g.strokeStyle = grave ? "#ff7d5c" : "#1a0f0ca0"; g.lineWidth = t * .07; g.beginPath(); g.moveTo(a - t * .3, b - t * .1); g.lineTo(a - t * .05, b + t * .08); g.lineTo(a + t * .06, b - t * .12); g.lineTo(a + t * .3, b + t * .12); g.stroke(); }
    // Lumière : elle baisse avec l'état de la pièce, et suit sa forme
    const [a, b, c, d] = zone;
    for (const p of this.pieces) { const q = p.boite; if (q[0] >= c || q[2] <= a || q[1] >= d || q[3] <= b) continue;
      const force = p.lumiere ?? (p.automatise ? .35 : 1); g.save(); g.beginPath();
      for (const k of p.cases) if (k.x >= a && k.x < c && k.y >= b && k.y < d) g.rect(k.x * t, k.y * t, t, t);
      g.clip(); if (force < 1) carre(g, a * t, b * t, (c - a) * t, (d - b) * t, `rgba(12,8,18,${(1 - force) * .6})`);
      const teinte = p.modules[0] === "reacteur" ? "255,150,90" : "255,236,205";
      for (const [x, y, r] of p.lampes) { if (x + r < a || x - r > c || y + r < b || y - r > d) continue; const l = g.createRadialGradient(x * t, y * t, t * .6, x * t, y * t, r * t); l.addColorStop(0, `rgba(${teinte},${.3 * force})`); l.addColorStop(1, `rgba(${teinte},0)`); carre(g, (x - r) * t, (y - r) * t, 2 * r * t, 2 * r * t, l); }
      g.restore(); }
  }

  _meuble(g, e, t) {
    const {x, y, type} = e, X = x * t, Y = y * t, a = X + t / 2, b = Y + t / 2, [w, h] = e.bloc, O = "#0000004d", metal = this._materiau(e).mur;
    const socle = (c, r = .06) => { rond(g, X + t * .06, Y + t * .12, t * .92, t * .88, t * r, O); rond(g, X + t * .06, Y + t * .04, t * .88, t * .88, t * r, c); };
    const ecran = (ex, ey, l, ht, c = "#79d0d6") => { rond(g, X + t * ex, Y + t * ey, t * l, t * ht, t * .05, c); carre(g, X + t * (ex + .06), Y + t * (ey + .07), t * l * (.3 + bruit(x, y) * .4), t * .05, "#e8fbf8"); };
    // Sens vers l'extérieur, pour ce qui est posé contre la coque
    const meme = j => j.case[0] === x && j.case[1] === y && (j.case[2] || 0) === (e.z || 0);
    const jet = this.plan.tuyeres?.find(meme)?.sens || this.plan.retrofusees?.find(meme)?.dir;
    const [dx, dy] = jet || [[1, 0], [-1, 0], [0, 1], [0, -1]].find(([i, j]) => this.s(x - i, y - j)) || [1, 0];
    const oriente = f => { g.save(); g.translate(a, b); g.rotate(Math.atan2(dy, dx)); f(); g.restore(); };
    switch (type in FLAMMES ? "moteur" : type) {
      case "console": rond(g, X + t * .02, Y + t * .22, t * .98, t * .74, t * .1, O); rond(g, X + t * .03, Y + t * .1, t * .94, t * .74, t * .1, "#37404d"); ecran(.12, .17, .76, .36); disque(g, X + t * .3, Y + t * .69, t * .06, "#ff7d5c"); disque(g, X + t * .5, Y + t * .69, t * .06, "#f0c75e"); break;
      case "pilotage": rond(g, X + t * .03, Y + t * .06, t * .94, t * .46, t * .1, "#37404d"); ecran(.1, .1, .8, .27); disque(g, a, b + t * .3, t * .24, O); rond(g, a - t * .22, b + t * .06, t * .44, t * .4, t * .14, "#8f74a3"); rond(g, a - t * .22, b + t * .34, t * .44, t * .13, t * .06, "#4a3d55"); break;
      case "commandement": rond(g, X + t * .03, Y + t * .06, t * .94, t * .4, t * .1, "#37404d"); ecran(.1, .1, .36, .24, "#e6c66a"); ecran(.54, .1, .36, .24); disque(g, a, b + t * .26, t * .28, O); rond(g, a - t * .27, b + t * .02, t * .54, t * .46, t * .14, "#8a6a2e"); rond(g, a - t * .18, b + t * .08, t * .36, t * .28, t * .08, "#e6c66a"); break;
      case "poste_drones": rond(g, X + t * .03, Y + t * .06, t * .94, t * .46, t * .1, "#2c3a35"); ecran(.1, .1, .8, .3, "#2f6b52"); g.strokeStyle = "#c8f0d8"; g.lineWidth = t * .04; for (const u of [.32, .68]) { const c = X + t * u, d = Y + t * .26; g.beginPath(); g.moveTo(c - t * .09, d - t * .07); g.lineTo(c + t * .09, d + t * .07); g.moveTo(c + t * .09, d - t * .07); g.lineTo(c - t * .09, d + t * .07); g.stroke(); } disque(g, a, b + t * .3, t * .24, O); rond(g, a - t * .22, b + t * .08, t * .44, t * .38, t * .14, "#3f6b58"); break;
      case "magasin_munitions": socle("#5a4038", .05); for (let i = 0; i < 4; i++) { const c = X + t * (.15 + i * .19); rond(g, c, Y + t * .26, t * .13, t * .56, t * .03, "#d8d2cc"); g.fillStyle = "#ff7d5c"; g.beginPath(); g.moveTo(c, Y + t * .27); g.lineTo(c + t * .065, Y + t * .1); g.lineTo(c + t * .13, Y + t * .27); g.fill(); carre(g, c, Y + t * .66, t * .13, t * .06, "#33292f"); } break;
      case "poste_tir": rond(g, X + t * .03, Y + t * .06, t * .94, t * .46, t * .1, "#3a2f33"); ecran(.1, .1, .8, .3, "#7a2f2a"); g.strokeStyle = "#ffb08a"; g.lineWidth = t * .035; g.beginPath(); g.arc(a, Y + t * .25, t * .1, 0, 7); g.moveTo(a - t * .16, Y + t * .25); g.lineTo(a + t * .16, Y + t * .25); g.moveTo(a, Y + t * .12); g.lineTo(a, Y + t * .38); g.stroke(); disque(g, a, b + t * .3, t * .24, O); rond(g, a - t * .22, b + t * .08, t * .44, t * .38, t * .14, "#7a4a3c"); break;
      case "salle_repos": rond(g, X + t * .06, Y + t * .12, t * .9, t * .84, t * .12, O); if ((x + y) % 2) { rond(g, X + t * .06, Y + t * .06, t * .86, t * .84, t * .14, "#6d4a63"); rond(g, X + t * .14, Y + t * .3, t * .32, t * .52, t * .08, "#c08fb0"); rond(g, X + t * .52, Y + t * .3, t * .32, t * .52, t * .08, "#c08fb0"); } else { rond(g, X + t * .08, Y + t * .08, t * .84, t * .8, t * .06, "#7a4a2c"); rond(g, X + t * .15, Y + t * .15, t * .7, t * .66, t * .04, "#3f7a55"); for (const [i, j, c] of [[.3, .32, "#f5f1e8"], [.42, .36, "#f5f1e8"], [.62, .6, "#d9583f"], [.5, .56, "#f0c75e"]]) rond(g, X + t * i, Y + t * j, t * .1, t * .14, t * .02, c); } break;
      case "chambre_commandant": rond(g, X + t * .04, Y + t * .06, t * .92, t * .9, t * .08, "#4b3a34"); rond(g, X + t * .1, Y + t * .1, t * .48, t * .78, t * .06, "#38506e"); rond(g, X + t * .15, Y + t * .14, t * .38, t * .2, t * .05, "#f5f1e8"); carre(g, X + t * .1, Y + t * .44, t * .48, t * .06, "#e6c66a"); rond(g, X + t * .64, Y + t * .12, t * .25, t * .46, t * .04, "#8a6a48"); rond(g, X + t * .68, Y + t * .17, t * .17, t * .18, t * .02, "#e6c66a"); disque(g, X + t * .76, Y + t * .74, t * .1, "#4a3d55"); break;
      case "vestiaire": socle("#4a5560", .06); for (const u of [.28, .7]) { rond(g, X + t * (u - .15), Y + t * .34, t * .3, t * .46, t * .08, "#e9e4d8"); disque(g, X + t * u, Y + t * .26, t * .14, "#f5f1e8"); rond(g, X + t * (u - .09), Y + t * .2, t * .18, t * .11, t * .05, "#d9a066"); carre(g, X + t * (u - .15), Y + t * .54, t * .3, t * .05, "#d2503f"); } break;
      case "reserve_eau": disque(g, a + t * .04, b + t * .12, t * .46, O); disque(g, a, b, t * .45, "#3d5f86"); disque(g, a, b, t * .36, "#5aa9e6"); g.strokeStyle = "#cfeaff"; g.lineWidth = t * .04; g.beginPath(); for (const j of [-.08, .08]) { g.moveTo(a - t * .22, b + t * j); g.quadraticCurveTo(a - t * .11, b + t * (j - .1), a, b + t * j); g.quadraticCurveTo(a + t * .11, b + t * (j + .1), a + t * .22, b + t * j); } g.stroke(); break;
      case "recycleur_eau": socle("#3f5870", .1); for (const [i, j] of [[.26, .3], [.26, .66]]) { disque(g, X + t * i, Y + t * j, t * .15, "#22303a"); disque(g, X + t * i, Y + t * j, t * .1, "#5aa9e6"); } rond(g, X + t * .5, Y + t * .14, t * .34, t * .68, t * .08, "#8d9aa6"); rond(g, X + t * .55, Y + t * .42, t * .24, t * .35, t * .04, "#5aa9e6"); carre(g, X + t * .38, Y + t * .27, t * .14, t * .06, "#cfeaff"); break;
      case "reserve_oxygene": socle("#4d5a66", .06); for (const [i, j] of [[.28, .28], [.68, .28], [.28, .66], [.68, .66]]) { disque(g, X + t * i, Y + t * j, t * .17, "#2c3844"); disque(g, X + t * i, Y + t * j, t * .14, "#e9f4ff"); disque(g, X + t * i, Y + t * j, t * .05, "#4f8fd0"); } break;
      case "reacteur_fission": { const C = X + w * t / 2, D = Y + h * t / 2, r = Math.min(w, h) * t * .48; rond(g, X + t * .04, Y + t * .08, w * t - t * .06, h * t - t * .08, t * .12, O); rond(g, X + t * .03, Y + t * .03, w * t - t * .06, h * t - t * .06, t * .12, "#5a5f58"); for (let i = 0; i < w; i++) for (let j = 0; j < h; j++) { const u = X + t * (i + .5), v = Y + t * (j + .5); disque(g, u, v, t * .36, "#33382f"); disque(g, u, v, t * .28, "#5f8f3c"); disque(g, u, v, t * .2, "#9be86a"); for (let k = 0; k < 6; k++) disque(g, u + Math.cos(k * 1.047) * t * .13, v + Math.sin(k * 1.047) * t * .13, t * .035, "#26331e"); disque(g, u, v, t * .05, "#f0ffe0"); } g.strokeStyle = "#f0c75e"; g.lineWidth = t * .05; g.strokeRect(X + t * .08, Y + t * .08, w * t - t * .16, h * t - t * .16); break; }
      case "antenne": case "transmissions": socle("#2f3a4b"); for (let i = 0; i < 3; i++) { carre(g, X + t * .15, Y + t * (.13 + i * .26), t * .68, t * .16, "#4d6382"); disque(g, X + t * .72, Y + t * (.21 + i * .26), t * .045, bruit(x, y, i) > .4 ? "#74e0b0" : "#ffb457"); } break;
      case "archive": socle("#3a3340", .1); rond(g, X + t * .16, Y + t * .14, t * .68, t * .68, t * .08, "#e6c66a"); rond(g, X + t * .23, Y + t * .21, t * .54, t * .54, t * .06, "#5a4a2a"); disque(g, a, b - t * .02, t * .16, "#c0392f"); disque(g, a, b - t * .02, t * .09, "#e8604f"); break;
      case "couchette": case "medical": { const soin = type === "medical", drap = soin ? "#e8efea" : ["#a4573f", "#4f7480", "#8a7a3c"][x % 3], H = h - .12; rond(g, X + t * .05, Y + t * .12, t * .94, t * H, t * .12, O); rond(g, X + t * .05, Y + t * .03, t * .9, t * H, t * .12, "#3f3a43"); rond(g, X + t * .13, Y + t * .1, t * .74, t * (H - .16), t * .1, drap); rond(g, X + t * .2, Y + t * .15, t * .6, t * (h > 1 ? .38 : .24), t * .1, "#f5f1e8");
        if (soin) { const m = Y + t * (h > 1 ? 1.17 : .62); carre(g, a - t * .05, m - t * .16, t * .1, t * .32, "#d9583f"); carre(g, a - t * .16, m - t * .05, t * .32, t * .1, "#d9583f"); } else carre(g, X + t * .13, Y + t * (h > 1 ? .68 : .46), t * .74, t * .07, "#00000022"); break; }
      case "dortoir": rond(g, X + t * .04, Y + t * .1, t * .94, t * .88, t * .08, O); rond(g, X + t * .04, Y + t * .04, t * .92, t * .88, t * .08, "#3f3a43"); for (let i = 0; i < 6; i++) { const u = X + t * (.09 + .29 * (i % 3)), v = Y + t * (.09 + .41 * (i > 2)); rond(g, u, v, t * .25, t * .37, t * .04, ["#a4573f", "#4f7480", "#8a7a3c"][(i + x) % 3]); rond(g, u + t * .03, v + t * .03, t * .19, t * .09, t * .03, "#f5f1e8"); } break;
      case "hangar": socle("#3d4a44", .08); carre(g, X + t * .12, Y + t * .1, t * .76, t * .06, "#f0c75e"); for (const u of [.31, .69]) { const c = X + t * u, d = Y + t * .52; g.strokeStyle = "#8fc7a0"; g.lineWidth = t * .06; g.beginPath(); g.moveTo(c - t * .13, d - t * .17); g.lineTo(c + t * .13, d + t * .17); g.moveTo(c + t * .13, d - t * .17); g.lineTo(c - t * .13, d + t * .17); g.stroke(); disque(g, c, d, t * .1, "#d9e6ee"); disque(g, c, d - t * .02, t * .04, "#ff7d5c"); } break;
      case "navette": socle("#37404d", .08); g.fillStyle = "#e9e4d8"; g.beginPath(); g.moveTo(a, Y + t * .1); g.lineTo(a + t * .2, Y + t * .42); g.lineTo(a + t * .36, Y + t * .82); g.lineTo(a - t * .36, Y + t * .82); g.lineTo(a - t * .2, Y + t * .42); g.fill(); rond(g, a - t * .09, Y + t * .28, t * .18, t * .16, t * .05, "#4f8fd0"); carre(g, a - t * .2, Y + t * .82, t * .12, t * .07, "#ff9d5c"); carre(g, a + t * .08, Y + t * .82, t * .12, t * .07, "#ff9d5c"); break;
      case "automate": socle("#2f3a4b", .1); ecran(.18, .14, .64, .28); carre(g, X + t * .24, Y + t * .56, t * .52, t * .06, "#74e0b0"); carre(g, X + t * .24, Y + t * .68, t * .34, t * .06, "#f0c75e"); break;
      case "armurerie": socle("#4a3a38", .06); carre(g, X + t * .12, Y + t * .1, t * .76, t * .07, "#c9705c"); for (const u of [.24, .42]) { rond(g, X + t * u, Y + t * .28, t * .1, t * .54, t * .04, "#9aa3ab"); carre(g, X + t * (u - .02), Y + t * .62, t * .14, t * .06, "#5b636b"); } for (const v of [.3, .6]) { rond(g, X + t * .6, Y + t * v, t * .24, t * .2, t * .05, "#d9e6ee"); disque(g, X + t * .72, Y + t * (v + .1), t * .05, "#ff7d5c"); } break;
      case "baie_intrusion": socle("#2a1c26", .06); ecran(.12, .1, .36, .3, "#ff5c7a"); ecran(.52, .1, .36, .3, "#ff5c7a"); rond(g, X + t * .16, Y + t * .5, t * .68, t * .14, t * .04, "#5a3a4c"); for (let i = 0; i < 5; i++) disque(g, X + t * (.22 + i * .14), Y + t * .76, t * .04, bruit(x, y, i) > .5 ? "#ff5c7a" : "#74e0b0"); break;
      case "cabine": rond(g, X + t * .04, Y + t * .06, t * .92, t * .9, t * .1, "#4b3a34"); rond(g, X + t * .1, Y + t * .12, t * .46, t * .76, t * .08, "#c98f7a"); rond(g, X + t * .15, Y + t * .16, t * .36, t * .2, t * .06, "#f5f1e8"); rond(g, X + t * .64, Y + t * .14, t * .24, t * .3, t * .04, "#8a6a48"); disque(g, X + t * .76, Y + t * .68, t * .1, "#ffe3a8"); break;
      case "cuisine": socle(metal[0]); rond(g, X + t * .12, Y + t * .1, t * .76, t * .76, t * .04, "#d8d2c6"); for (const [i, j] of [[.32, .3], [.68, .3]]) { disque(g, X + t * i, Y + t * j, t * .13, "#33292a"); disque(g, X + t * i, Y + t * j, t * .07, "#ff8a4c"); } rond(g, X + t * .2, Y + t * .52, t * .6, t * .24, t * .08, "#7f8b90"); break;
      case "centrale": socle("#3c4652", .08); for (const [i, j] of [[.28, .28], [.68, .28], [.28, .66], [.68, .66]]) { disque(g, X + t * i, Y + t * j, t * .15, "#22303a"); disque(g, X + t * i, Y + t * j, t * .1, "#7fd6e8"); disque(g, X + t * i, Y + t * j, t * .05, "#e8fbff"); } carre(g, X + t * .44, Y + t * .1, t * .08, t * .74, "#f0c75e"); carre(g, X + t * .1, Y + t * .43, t * .76, t * .08, "#f0c75e"); break;
      case "condensateurs": socle("#39424c", .06); for (let i = 0; i < 4; i++) { rond(g, X + t * (.12 + .19 * i), Y + t * .16, t * .15, t * .62, t * .05, "#8d9aa6"); carre(g, X + t * (.12 + .19 * i), Y + t * .26, t * .15, t * .1, "#5aa8ff"); carre(g, X + t * (.17 + .19 * i), Y + t * .1, t * .05, t * .07, "#e0a45c"); } break;
      case "coeur_antimatiere": { socle("#2b2738", .2); disque(g, a, b - t * .02, t * .37, "#4a4166"); disque(g, a, b - t * .02, t * .28, "#17131f"); const f = g.createRadialGradient(a, b - t * .02, 0, a, b - t * .02, t * .22); f.addColorStop(0, "#ffffff"); f.addColorStop(.4, "#d59bff"); f.addColorStop(1, "#5a2c8a00"); disque(g, a, b - t * .02, t * .22, f); for (let i = 0; i < 6; i++) disque(g, a + Math.cos(i * 1.047) * t * .33, b - t * .02 + Math.sin(i * 1.047) * t * .33, t * .045, "#c9bce6"); break; }
      case "sanitaires": socle("#5b7486", .08); rond(g, X + t * .1, Y + t * .1, t * .36, t * .72, t * .05, "#cfe4ea"); for (let i = 0; i < 6; i++) disque(g, X + t * (.19 + .18 * (i % 2)), Y + t * (.2 + .12 * (i >> 1)), t * .025, "#6fa8bd"); disque(g, X + t * .28, Y + t * .7, t * .05, "#4d6473"); rond(g, X + t * .56, Y + t * .1, t * .28, t * .16, t * .04, "#e9eef0"); rond(g, X + t * .54, Y + t * .28, t * .32, t * .42, t * .16, "#f7fafb"); rond(g, X + t * .61, Y + t * .36, t * .18, t * .26, t * .09, "#8fb9c8"); break;
      case "carre": disque(g, a, b + t * .06, t * .42, O); for (let i = 0; i < 4; i++) { const r = i * Math.PI / 2 + Math.PI / 4; disque(g, a + Math.cos(r) * t * .4, b + Math.sin(r) * t * .4, t * .12, "#7a4a3c"); } disque(g, a, b, t * .33, "#a87c4c"); disque(g, a, b, t * .27, "#c0935e"); disque(g, a - t * .1, b - t * .06, t * .06, "#e9e4d8"); disque(g, a + t * .12, b + t * .04, t * .05, "#4f7480"); carre(g, a - t * .04, b + t * .08, t * .12, t * .08, "#f5f1e8"); break;
      case "alcove": rond(g, X + t * .04, Y + t * .06, t * .92, t * .9, t * .08, "#3d2f3f"); rond(g, X + t * .12, Y + t * .14, t * .76, t * .5, t * .08, "#7b4f63"); rond(g, X + t * .18, Y + t * .19, t * .28, t * .18, t * .05, "#f1dfd2"); rond(g, X + t * .54, Y + t * .19, t * .28, t * .18, t * .05, "#f1dfd2"); for (let i = 0; i < 6; i++) rond(g, X + t * (.08 + i * .14), Y + t * .7, t * .12, t * .24, t * .05, i % 2 ? "#a3627a" : "#b8748c"); break;
      case "recycleur": socle("#4d6a5e", .1); disque(g, a, b - t * .02, t * .34, "#2c3f38"); g.strokeStyle = "#a5c9b4"; g.lineWidth = t * .09; g.lineCap = "round"; for (let i = 0; i < 4; i++) { const r = i * Math.PI / 2 + .3; g.beginPath(); g.moveTo(a + Math.cos(r) * t * .08, b + Math.sin(r) * t * .08); g.lineTo(a + Math.cos(r + .6) * t * .26, b + Math.sin(r + .6) * t * .26); g.stroke(); } break;
      case "atelier": socle("#6b5136"); rond(g, X + t * .1, Y + t * .08, t * .8, t * .56, t * .04, "#a87c4c"); carre(g, X + t * .2, Y + t * .2, t * .3, t * .08, "#d5d9dc"); carre(g, X + t * .3, Y + t * .28, t * .08, t * .22, "#7c4a2c"); disque(g, X + t * .7, Y + t * .32, t * .12, metal[1]); disque(g, X + t * .7, Y + t * .32, t * .05, "#33292a"); break;
      case "bouclier": disque(g, a + t * .04, b + t * .1, t * .46, O); disque(g, a, b, t * .45, "#3a3f66"); g.lineWidth = t * .08; for (const [r, c] of [[.36, "#c98a4a"], [.24, "#8f9dff"]]) { g.strokeStyle = c; g.beginPath(); g.arc(a, b, t * r, 0, 7); g.stroke(); } disque(g, a, b, t * .11, "#e4e8ff"); break;
      case "reacteur": { const C = X + w * t / 2, D = Y + h * t / 2, R = Math.min(w, h) * t / 2, r = R * .97; disque(g, C + R * .06, D + R * .12, r * 1.03, O); disque(g, C, D, r, "#4a4046"); disque(g, C, D, r * .86, metal[0]); disque(g, C, D, r * .72, "#33262a"); const f = g.createRadialGradient(C, D, 0, C, D, r * .62); f.addColorStop(0, "#fff3d0"); f.addColorStop(.45, "#ffab5e"); f.addColorStop(1, "#c84a2c"); disque(g, C, D, r * .58, f); for (let i = 0; i < 8; i++) disque(g, C + Math.cos(i * .785) * r * .93, D + Math.sin(i * .785) * r * .93, r * .05, "#c9bcc0"); break; }
      case "pompe": disque(g, a + t * .05, b + t * .12, t * .44, O); disque(g, a, b, t * .42, "#7a6a68"); disque(g, a, b, t * .28, "#c08a6a"); carre(g, a - t * .24, b - t * .04, t * .48, t * .08, "#4a3a36"); carre(g, a - t * .04, b - t * .24, t * .08, t * .48, "#4a3a36"); break;
      case "reservoir": disque(g, a + t * .04, b + t * .12, t * .46, O); disque(g, a, b, t * .45, "#5f8791"); disque(g, a, b, t * .34, "#9cc7cd"); disque(g, a - t * .1, b - t * .12, t * .1, "#e4f6f6"); break;
      case "serre": rond(g, X, Y + t * .14, t, t * .82, t * .04, "#2f2a20"); for (let i = 0; i < 6; i++) { const u = X + t * (.18 + .32 * (i % 3)), v = Y + t * (.36 + .32 * (i > 2)); disque(g, u, v + t * .05, t * .17, "#35502a"); disque(g, u, v, t * .15, bruit(x, y, i) > .4 ? "#86b84e" : "#6a9f45"); if (bruit(x, y, i + 9) > .8) disque(g, u, v, t * .06, "#ff7d5c"); } break;
      case "siege": disque(g, a, b + t * .1, t * .38, O); rond(g, a - t * .3, b - t * .3, t * .6, t * .6, t * .16, "#4a3d55"); rond(g, a - t * .22, b - t * .16, t * .44, t * .4, t * .12, "#8f74a3"); break;
      case "radiateur": oriente(() => { carre(g, -t * .62, -t * .1, t * .3, t * .2, "#4b4654"); rond(g, -t * .36, -t * .46, t * .84, t * .92, t * .05, metal[2]); for (let i = 0; i < 5; i++) carre(g, -t * .32, t * (-.42 + i * .175), t * .76, t * .11, i & 1 ? metal[0] : metal[1]); carre(g, -t * .06, -t * .46, t * .07, t * .92, "#c84a2c99"); }); break;
      case "capteur": oriente(() => { carre(g, -t * .62, -t * .06, t * .62, t * .12, "#6d6875"); disque(g, 0, 0, t * .36, metal[2]); disque(g, 0, 0, t * .29, "#d9e6ee"); disque(g, 0, 0, t * .1, "#4f8fd0"); }); break;
      case "moteur": case "moteur_plasma": {
        const c = FLAMMES[type];
        if (this.plan.axe?.[2]) {
          disque(g, a, b, t*.45, metal[2]);
          disque(g, a, b, t*.35, c[1]);
          disque(g, a, b, t*.29, "#1b1e26");
        } else oriente(() => {
          rond(g, -t*.58, -t*.3, t*.6, t*.6, t*.08, metal[2]);
          g.fillStyle = metal[0];
          g.beginPath();
          g.moveTo(-t*.1,-t*.24); g.lineTo(t*.46,-t*.46);
          g.lineTo(t*.46,t*.46); g.lineTo(-t*.1,t*.24); g.fill();
          rond(g, t*.36, -t*.42, t*.13, t*.84, t*.04, c[1]);
          rond(g, t*.39, -t*.3, t*.08, t*.6, t*.03, "#101c21");
        });
        break;
      }
      case "tuyeres_froides": case "tuyeres_liquides": case "tuyeres_electriques": oriente(() => {
        // Métal du bâti et liseré de la technologie. Pas de flamme sans observation.
        g.scale(t,t);
        rond(g,-.60,-.34,.66,.68,.07,"#121c27");
        rond(g,-.56,-.30,.57,.60,.05,metal[2]);
        for (const i of [-.18,.18]) {
          const acier = g.createLinearGradient(0,i-.15,0,i+.15);
          [metal[2],metal[1],metal[0],metal[2]].forEach((c,n) => acier.addColorStop(n/3,c));
          rond(g,-.43,i-.12,.53,.24,.04,acier);
          for (let k=0;k<4;k++) carre(g,-.34+k*.08,i-.12,.03,.24,"#131c2980");
          g.fillStyle = acier;
          g.beginPath();
          g.moveTo(.04,i-.09); g.lineTo(.36,i-.16);
          g.lineTo(.36,i+.16); g.lineTo(.04,i+.09); g.fill();
          carre(g,.28,i-.14,.035,.28,EQUIPEMENTS[type][0]);
          carre(g,.35,i-.14,.045,.28,"#192333");
        }
      }); break;
      case "reservoir_liquide": case "reservoir_hydrogene": case "reservoir_gaz": case "soute_charges": { const c = EQUIPEMENTS[type][0]; disque(g, a + t * .04, b + t * .12, t * .46, O); disque(g, a, b, t * .45, metal[2]); disque(g, a, b, t * .35, c); carre(g, a - t * .35, b - t * .05, t * .7, t * .1, metal[2]); disque(g, a - t * .1, b - t * .17, t * .08, "#ffffffb0"); break; }
      case "voile_solaire": case "voile_laser": case "voile_magnetique": case "voile_fragments": case "magnetovoile": case "miroir_photons": case "miroir_annihilation": oriente(() => { carre(g, -t * .62, -t * .05, t * .7, t * .1, "#6d6875"); g.fillStyle = VOILES[type]; g.beginPath(); g.moveTo(t * .02, -t * .48); g.quadraticCurveTo(t * .5, 0, t * .02, t * .48); g.lineTo(-t * .08, t * .48); g.quadraticCurveTo(t * .28, 0, -t * .08, -t * .48); g.fill(); g.strokeStyle = "#ffffff70"; g.lineWidth = t * .025; for (const i of [-.44, .44]) { g.beginPath(); g.moveTo(-t * .4, 0); g.lineTo(0, t * i); g.stroke(); } }); break;
      case "arme": oriente(() => { rond(g, -t * .6, -t * .42, t * .62, t * .84, t * .1, metal[2]); for (const i of [-.17, .07]) rond(g, 0, t * i, t * .62, t * .1, t * .03, "#33292f"); disque(g, 0, 0, t * .3, metal[0]); disque(g, 0, 0, t * .14, "#ffd05c"); }); break;
      case "affut_missiles": oriente(() => { rond(g, -t * .6, -t * .4, t * .7, t * .8, t * .1, metal[2]); disque(g, 0, 0, t * .38, metal[0]); for (const i of [-.17, .17]) { carre(g, -t * .28, t * (i - .11), t * .72, t * .22, metal[2]); disque(g, t * .42, t * i, t * .08, "#33292f"); disque(g, t * .42, t * i, t * .045, "#ffb08a"); } }); break;
      case "antimissile": oriente(() => { rond(g, -t * .6, -t * .4, t * .7, t * .8, t * .1, metal[2]); disque(g, 0, 0, t * .34, metal[0]); for (const i of [-.18, .06]) carre(g, 0, t * i, t * .48, t * .12, "#33292f"); disque(g, 0, 0, t * .1, "#ff7d5c"); }); break;
      case "lance_leurres": oriente(() => { rond(g, -t * .6, -t * .3, t * .8, t * .6, t * .08, metal[2]); for (const i of [-.15, .15]) for (const j of [-.1, .1]) { disque(g, t * j, t * i, t * .09, "#33292f"); disque(g, t * j, t * i, t * .05, "#ffd05c"); } }); break;
      case "lance_missiles": oriente(() => {
        g.scale(t,t);
        rond(g,-.58,-.48,1.04,.96,.11,"#141d2a");
        rond(g,-.54,-.44,.96,.88,.09,metal[2]);
        for (const cote of [-.44,.38]) carre(g,-.44,cote,.72,.06,metal[1]);
        for (const [i,j] of [[-.22,-.2],[-.22,.2],[.16,0]]) {
          disque(g,i,j,.206,"#101a23");
          disque(g,i,j,.176,metal[1]);
          disque(g,i,j,.135,metal[2]);
          disque(g,i,j,.107,"#09131d");
        }
      }); break;
      default: /* soute, et tout équipement à venir */ socle("#a27b47", .05); rond(g, X + t * .13, Y + t * .11, t * .74, t * .74, t * .03, "#c59b5f"); carre(g, X + t * .13, Y + t * .42, t * .74, t * .11, "#7d5c33");
    }
  }

  /* ---------- Par-dessus le décor ---------- */
  contour(p, couleur = "#ffe3b8") {
    const {g, T} = this; g.strokeStyle = couleur; g.lineWidth = Math.max(2, T * .1); g.lineCap = "square"; g.beginPath();
    for (const {x, y} of p.cases) for (const [i, j, a, b, c, d] of [[0, -1, 0, 0, 1, 0], [0, 1, 0, 1, 1, 1], [-1, 0, 0, 0, 0, 1], [1, 0, 1, 0, 1, 1]])
      if (this.piece(x + i, y + j) !== p) { g.moveTo(this.px(x + a), this.py(y + b)); g.lineTo(this.px(x + c), this.py(y + d)); }
    g.stroke();
  }
  etiquettesMateriel() {
    const {g,T}=this; if(T<33*this.dpr) return;
    const courts={arme:"Tourelle",antimissile:"Défense",lance_missiles:"Tubes missiles",affut_missiles:"Affût missiles",pilotage:"Navigation",reacteur:"Réacteur",transmissions:"Transmissions",capteur:"Capteurs",reserve_eau:"Eau",recycleur:"Air"};
    g.save();g.font=`${10*this.dpr}px system-ui,sans-serif`;g.textAlign="center";g.textBaseline="middle";
    const rectangles=[];
    for (const t of this.tuiles) {
      if (t.couche !== "equipement" || !courts[t.type] || t.tete !== t) continue;
      const lib=courts[t.type],w=g.measureText(lib).width+8*this.dpr,h=15*this.dpr,x=this.px(t.x+t.bloc[0]/2),y=this.py(t.y+t.bloc[1]-.05);
      const q=[x-w/2,y-h/2,w,h];
      if(rectangles.some(a=>q[0]<a[0]+a[2]+3 && q[0]+w>a[0]-3 && q[1]<a[1]+a[3]+3 && q[1]+h>a[1]-3))continue;
      rectangles.push(q);rond(g,...q,3*this.dpr,"#0d1829db");g.fillStyle="#c3d0da";g.fillText(lib,x,y);
    }
    g.restore();
  }
  /* Le nom va sur une paroi de la pièce. textes : du plus long au plus court ; rien si aucun ne tient. */
  etiquette(p, textes, alerte) {
    const {g, T} = this, [a, b, c, d] = p.boite, taille = Math.min(14 * this.dpr, Math.max(T * .38, 11 * this.dpr)), tuiles = this.style === "tuiles";
    g.font = `600 ${taille}px ${tuiles ? '"DejaVu Sans Mono",Menlo,Consolas,monospace' : '"Segoe UI",system-ui,"Noto Sans",sans-serif'}`; g.textBaseline = "middle"; g.textAlign = "left";
    const nom = textes.find(n => g.measureText(n).width + taille <= (c - a + 1) * T); if (!nom) return;
    // Du côté qui cache le moins de portes ; à égalité, vers l'extérieur du vaisseau
    const portes = y => { let n = 0; for (let x = a; x < a + (g.measureText(nom).width + taille) / T; x++) n += /porte|sas/.test(this.s(x, y)?.type); return n; };
    const haut = portes(b - 1) - portes(d) || ((b + d) < this.bornes[1] + this.bornes[3] ? -1 : 1), y = this.py(haut < 0 ? b - .6 : d + .6), x = this.px(a);
    rond(g, x, y - taille * .72, g.measureText(nom).width + taille * .9, taille * 1.44, tuiles ? 0 : taille * .3, tuiles ? "#000" : "#091522ee"); g.fillStyle = alerte ? "#ff8a68" : "#f1ece2"; g.fillText(nom, x + taille * .45, y);
  }
  signe(c, x, y, couleur, gras) { glyphe(this.g, c, this.px(x + .5), this.py(y + .54), this.T, couleur, gras); }
  /* Les six premières personnes ont leur allure ; les suivantes la tirent de leur numéro */
  personne(uid, x, y, choisie, marche, t) {
    const {g, T} = this, tire = (d, k) => d[uid] || d[1 + Math.floor(bruit(uid, k) * 6)], X = this.px(x + .5), Yb = this.py(y + .5);
    if (this.style === "tuiles") { carre(g, X - T / 2, Yb - T / 2, T, T, choisie ? "#f1ece2" : "#000"); this.signe("☺", x, y, choisie ? "#19171d" : tire(HABIT, 1), true); return; }
    if (T < LOIN) { disque(g, X, Yb, T * .45, choisie ? "#fff" : tire(HABIT, 1)); return; }
    const Y = Yb - (marche ? Math.abs(Math.sin(t / 90)) * T * .08 : 0), p = marche ? Math.sin(t / 90) * T * .1 : 0, cheveux = tire(CHEVEUX, 3);
    if (choisie) { g.strokeStyle = "#ffe3b8"; g.lineWidth = T * .09; g.beginPath(); g.ellipse(X, Y + T * .42, T * .5, T * .24, 0, 0, 7); g.stroke(); }
    g.fillStyle = "#0000005c"; g.beginPath(); g.ellipse(X, Y + T * .44, T * .36, T * .14, 0, 0, 7); g.fill();
    rond(g, X - T * .2 + p, Y + T * .18, T * .16, T * .28, T * .05, "#2a2630"); rond(g, X + T * .04 - p, Y + T * .18, T * .16, T * .28, T * .05, "#2a2630");
    rond(g, X - T * .31, Y - T * .2, T * .62, T * .5, T * .18, tire(HABIT, 1)); rond(g, X + T * .1, Y - T * .2, T * .21, T * .5, T * .12, "#0000002b");
    disque(g, X, Y - T * .38, T * .27, tire(PEAU, 2)); g.fillStyle = cheveux; g.beginPath(); g.arc(X, Y - T * .43, T * .28, Math.PI, 0); g.fill(); if (uid % 2) { g.fillRect(X - T * .28, Y - T * .44, T * .11, T * .22); g.fillRect(X + T * .17, Y - T * .44, T * .11, T * .22); }
    disque(g, X - T * .09, Y - T * .34, T * .035, "#1c1518"); disque(g, X + T * .09, Y - T * .34, T * .035, "#1c1518");
  }
}
function glyphe(g, c, x, y, t, couleur, gras) { g.fillStyle = couleur; g.font = `${gras ? 700 : 400} ${Math.round(t * .98)}px "DejaVu Sans Mono",Menlo,Consolas,"Courier New",monospace`; g.textAlign = "center"; g.textBaseline = "middle"; g.fillText(c, x, y); }
