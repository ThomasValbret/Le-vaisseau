"use strict";

/* Projection des volumes installés, avec les mêmes cases et observations que le plan. */
function creerVueVolume(toile, selectionner, rafraichir) {
  const contexte = toile.getContext("2d");
  const parois = new Set(["coque", "cloison", "porte", "sas"]);
  const faces = [
    {indices: [0, 1, 2, 3], normale: [0, 0, -1], lumiere: "#00000063"},
    {indices: [4, 5, 6, 7], normale: [0, 0, 1], lumiere: "#ffffff12"},
    {indices: [0, 3, 7, 4], normale: [-1, 0, 0], lumiere: "#00000039"},
    {indices: [1, 2, 6, 5], normale: [1, 0, 0], lumiere: "#00000025"},
    {indices: [0, 1, 5, 4], normale: [0, -1, 0], lumiere: "#00000025"},
    {indices: [3, 2, 6, 7], normale: [0, 1, 0], lumiere: "#00000053"}
  ];
  const initiale = [318, 52, 0];
  let orientation = [...initiale], zoom = 1, montrerParois = true;
  let formes = [], occupees = [], geste = null;
  const cle = (x, y, z = 0) => [x, y, z].join();
  const scalaire = (a, b) => a[0]*b[0] + a[1]*b[1] + a[2]*b[2];

  function tourner(azimut, elevation, roulis = 0) {
    orientation = orientation.map((angle, axe) => ((angle + [azimut, elevation, roulis][axe]) % 360 + 360) % 360);
    rafraichir();
  }

  function projection() {
    const [a, e, r] = orientation.map(angle => angle * Math.PI / 180);
    const ca = Math.cos(a), sa = Math.sin(a), ce = Math.cos(e), se = Math.sin(e);
    const droite = [-sa, ca, 0], haut = [-se * ca, -se * sa, ce];
    const devant = [ce * ca, ce * sa, se];
    const cr = Math.cos(r), sr = Math.sin(r);
    return {
      devant,
      point: v => {
        const x = scalaire(v, droite), y = scalaire(v, haut);
        return [x * cr + y * sr, x * sr - y * cr, scalaire(v, devant)];
      }
    };
  }

  function sommets([x, y, z], rayon, haut) {
    return [[x-rayon,y-rayon,z], [x+rayon,y-rayon,z], [x+rayon,y+rayon,z], [x-rayon,y+rayon,z],
      [x-rayon,y-rayon,z+haut], [x+rayon,y-rayon,z+haut], [x+rayon,y+rayon,z+haut], [x-rayon,y+rayon,z+haut]];
  }

  function dessiner(plan, volumesPlan, personnes, feux, niveau) {
    const l = toile.clientWidth, h = toile.clientHeight;
    if (!l || !h) return;
    const dpr = devicePixelRatio || 1;
    const largeur = Math.round(l * dpr), hauteur = Math.round(h * dpr);
    if (toile.width !== largeur) toile.width = largeur;
    if (toile.height !== hauteur) toile.height = hauteur;
    contexte.setTransform(dpr, 0, 0, dpr, 0, 0);
    contexte.fillStyle = "#101b21";
    contexte.fillRect(0, 0, l, h);
    contexte.beginPath();
    for (let x = (l / 2) % 28; x < l; x += 28) { contexte.moveTo(x, 0); contexte.lineTo(x, h); }
    for (let y = (h / 2) % 28; y < h; y += 28) { contexte.moveTo(0, y); contexte.lineTo(l, y); }
    contexte.strokeStyle = "#213339";
    contexte.stroke();

    const cases = new Map();
    for (const t of plan.tuiles) {
      const id = cle(t.x, t.y, t.z);
      const volume = volumesPlan[id];
      if (!volume || (niveau != null && (t.z || 0) !== niveau)) continue;
      const cellule = cases.get(id) || {case: [t.x, t.y, t.z || 0], volume};
      cellule[t.couche] = t;
      cases.set(id, cellule);
    }
    formes = [];
    occupees = [];
    if (!cases.size) return;

    const {devant, point} = projection();
    const facesVisibles = faces.filter(f => scalaire(f.normale, devant) > 1e-9);
    let minX = Infinity, maxX = -Infinity, minY = Infinity, maxY = -Infinity;
    for (const {volume} of cases.values()) {
      // Le cadrage reste identique lorsque des parois sont masquées.
      for (const sommet of sommets(volume, .5, 1)) {
        const [x, y] = point(sommet);
        minX = Math.min(minX, x); maxX = Math.max(maxX, x);
        minY = Math.min(minY, y); maxY = Math.max(maxY, y);
      }
    }
    const echelle = Math.max(1, Math.min((l - 40) / (maxX - minX), (h - 104) / (maxY - minY))) * zoom;
    const placer = ([x, y]) => [l / 2 + (x - (minX + maxX) / 2) * echelle, h / 2 + (y - (minY + maxY) / 2) * echelle];

    const aDessiner = [], positions = new Map();
    function ajouterPrisme(cellule, tuile, altitude, rayon, epaisseur, couleurNormale) {
      const [x, y, z] = cellule.volume;
      const coins = sommets([x, y, z + altitude], rayon, epaisseur).map(point);
      const couleur = tuile.etat == null ? "#3d495b" : tuile.etat < 600 ? "#a7624d" : couleurNormale;
      for (const face of facesVisibles) {
        const points = face.indices.map(i => coins[i]);
        const profondeur = points.reduce((total, p) => total + p[2], 0) / points.length;
        aDessiner.push({points, profondeur, couleur, lumiere: face.lumiere, case: cellule.case});
      }
    }

    for (const [id, cellule] of cases) {
      const {structure, equipement} = cellule;
      const paroi = parois.has(structure?.type);
      const masquee = paroi && !montrerParois;
      const sol = paroi && !masquee ? .84 : .19;
      if (structure && (!masquee || structure.franchissable)) {
        ajouterPrisme(cellule, structure, 0, .48, sol, paroi && !masquee ? "#596e88" : "#4f6571");
      }
      if (equipement) {
        ajouterPrisme(cellule, equipement, sol, .32, .55, "#65867f");
      }
      const [x, y, z] = cellule.volume;
      positions.set(id, placer(point([x, y, z + sol + (equipement ? .55 : 0)])));
    }
    aDessiner.sort((a, b) => a.profondeur - b.profondeur);
    for (const face of aDessiner) {
      const forme = new Path2D();
      face.points.forEach((p, i) => forme[i ? "lineTo" : "moveTo"](...placer(p)));
      forme.closePath();
      contexte.fillStyle = face.couleur;
      contexte.fill(forme);
      contexte.fillStyle = face.lumiere;
      contexte.fill(forme);
      contexte.strokeStyle = "#1c2633";
      contexte.stroke(forme);
      formes.push({forme, case: face.case});
    }

    for (const f of feux) {
      const p = positions.get(cle(...f.slice(0, -1)));
      if (!p) continue;
      contexte.fillStyle = "#ff7d5c";
      contexte.beginPath();
      contexte.arc(...p, 4, 0, 2 * Math.PI);
      contexte.fill();
    }
    for (const g of personnes) {
      const p = g.case && positions.get(cle(...g.case));
      if (!p) continue;
      const [x, y] = p;
      const forme = new Path2D();
      forme.arc(x, y - 6, 6, 0, 2 * Math.PI);
      contexte.globalAlpha = g.vu ? .45 : 1;
      contexte.fillStyle = g.couleur;
      contexte.fill(forme);
      contexte.strokeStyle = g.choisi ? "#f0e9db" : "#121923";
      contexte.stroke(forme);
      contexte.globalAlpha = 1;
      occupees.push({forme, case: g.case, nom: g.nom});
    }
  }

  toile.addEventListener("pointerdown", e => {
    if (geste || ![0, 2].includes(e.button)) return;
    toile.focus({preventScroll: true});
    toile.setPointerCapture(e.pointerId);
    geste = {id: e.pointerId, x: e.clientX, y: e.clientY, tourne: false};
  });
  toile.addEventListener("pointermove", e => {
    if (geste?.id !== e.pointerId) return;
    const dx = e.clientX - geste.x, dy = e.clientY - geste.y;
    if (!geste.tourne && Math.hypot(dx, dy) < 4) return;
    geste.x = e.clientX;
    geste.y = e.clientY;
    geste.tourne = true;
    if (e.shiftKey) tourner(0, 0, dx * .5);
    else tourner(dx * .5, dy * .5);
  });
  toile.addEventListener("pointerup", e => {
    if (geste?.id !== e.pointerId) return;
    const clic = !geste.tourne && e.button === 0;
    geste = null;
    if (!clic) return;
    const rect = toile.getBoundingClientRect();
    const point = [e.clientX - rect.left, e.clientY - rect.top];
    const [x, y] = point.map(v => v * (devicePixelRatio || 1));
    const contient = objet => contexte.isPointInPath(objet.forme, x, y);
    const visee = occupees.findLast(contient) || formes.findLast(contient);
    selectionner(visee, point);
  });
  toile.addEventListener("lostpointercapture", e => {
    if (geste?.id === e.pointerId) geste = null;
  });
  toile.addEventListener("contextmenu", e => e.preventDefault());
  toile.addEventListener("keydown", e => {
    const touche = {ArrowLeft: [-15, 0], ArrowRight: [15, 0], ArrowUp: [0, -15], ArrowDown: [0, 15]}[e.key];
    if (!touche) return;
    e.preventDefault();
    if (e.shiftKey && touche[0]) tourner(0, 0, touche[0]);
    else tourner(...touche);
  });

  function zoomer(facteur) {
    zoom = facteur ? Math.max(.5, Math.min(4, zoom * facteur)) : 1;
    rafraichir();
  }
  toile.addEventListener("wheel", e => {
    e.preventDefault();
    zoomer(e.deltaY < 0 ? 1.15 : 1 / 1.15);
  }, {passive: false});

  return {dessiner, tourner, zoomer,
    recadrer() { orientation = [...initiale]; zoomer(0); },
    masquer(masque) { montrerParois = !masque; rafraichir(); }
  };
}
