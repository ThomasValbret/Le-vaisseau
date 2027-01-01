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
  const initiale = [298, 43, 0];
  let orientation = [...initiale], zoom = 1, montrerParois = true, entier = false;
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

  // Pour les autres appareils, reprendre le pictogramme du plan 2D. Le
  // cache ne contient que le dessin nominal, jamais une observation.
  const dessusParType = new Map();
  function dessus(t) {
    const cle = [t.type, t.materiau].join();
    if (!dessusParType.has(cle)) {
      const toile = document.createElement("canvas");
      toile.width = toile.height = 64;
      const dessin = new Rendu(toile);
      dessin.plan = {largeur: 0, hauteur: 0};
      dessin._meuble(dessin.g, {type:t.type, materiau:t.materiau, x:0, y:0, bloc:[1,1]}, 64);
      dessusParType.set(cle, toile);
    }
    return dessusParType.get(cle);
  }

  function dessiner(plan, volumesPlan, personnes, feux, niveau) {
    const l = toile.clientWidth, h = toile.clientHeight;
    if (!l || !h) return;
    const dpr = devicePixelRatio || 1;
    const largeur = Math.round(l * dpr), hauteur = Math.round(h * dpr);
    if (toile.width !== largeur) toile.width = largeur;
    if (toile.height !== hauteur) toile.height = hauteur;
    contexte.setTransform(dpr, 0, 0, dpr, 0, 0);
    contexte.lineWidth = 1;
    const fond = contexte.createRadialGradient(l/2, h/2, 0, l/2, h/2, Math.max(l,h)*.6);
    fond.addColorStop(0, "#203d45");
    fond.addColorStop(1, "#071216");
    contexte.fillStyle = fond;
    contexte.fillRect(0, 0, l, h);
    contexte.beginPath();
    for (let x = (l / 2) % 28; x < l; x += 28) { contexte.moveTo(x, 0); contexte.lineTo(x, h); }
    for (let y = (h / 2) % 28; y < h; y += 28) { contexte.moveTo(0, y); contexte.lineTo(l, y); }
    contexte.strokeStyle = "#77adba14";
    contexte.stroke();

    const cases = new Map();
    for (const t of plan.tuiles) {
      const id = cle(t.x, t.y, t.z);
      const volume = volumesPlan[id];
      if (!volume || (niveau != null && (t.z || 0) !== niveau)) continue;
      // Repère de vue seulement. Pour une tour, la proue est en -X dans
      // le moteur (chantier.plan3d._Coque), et non en +Z. Conserver les
      // distances entre volumes, même si les ponts ne sont pas empilés.
      const [x,y,z] = volume;
      const repere = plan.axe?.[2] ? [-y, z, -x] : volume;
      const cellule = cases.get(id) || {case: [t.x, t.y, t.z || 0], volume: repere};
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
    function ajouter(cellule, sommets, couleur, options = {}) {
      const points = sommets.map(point);
      const profondeur = points.reduce((total, p) => total + p[2], 0) / points.length;
      aDessiner.push({points, profondeur, couleur, case:cellule.case, ...options});
    }
    const bati = carene.bati(plan, cases, entier, devant, ajouter);
    function ajouterPrisme(cellule, tuile, altitude, rayon, epaisseur, couleurNormale) {
      const [x, y, z] = cellule.volume;
      const coins = sommets([x, y, z + altitude], rayon, epaisseur).map(point);
      const dommage = tuile.etat != null && tuile.etat < ABIME;
      const couleur = dommage ? "#c15942" : couleurNormale;
      const motif = illustrations.motif(tuile);
      const opacite = dommage ? .22 : tuile.couche === "structure" ? .46 : .76;
      for (const face of facesVisibles) {
        const points = face.indices.map(i => coins[i]);
        const profondeur = points.reduce((total, p) => total + p[2], 0) / points.length;
        const haut = face.normale[2] > 0;
        const texture = haut || motif === 14 ? motif : parois.has(tuile.type) ? 1 : 6;
        aDessiner.push({points, profondeur, couleur, texture, opacite: haut ? opacite : opacite * .62,
          tuile: haut ? tuile : null,
          appareil: haut && tuile.couche === "equipement" && motif == null ? tuile : null,
          lumiere: face.lumiere, case: cellule.case});
      }
    }

    for (const [id, cellule] of cases) {
      const {structure, equipement} = cellule;
      const paroi = parois.has(structure?.type);
      const masquee = paroi && !montrerParois;
      const sol = paroi && !masquee ? .88 : .16;
      if (structure && (entier || (structure.type === "coque" && !masquee))) {
        bati.coque(cellule);
      } else if (structure && (!masquee || structure.franchissable)) {
        const teinte = paroi && !masquee ? (MATERIAUX[structure.materiau] || MATERIAUX.acier).mur[0] : carene.finition(structure).fond;
        ajouterPrisme(cellule, structure, 0, .5, sol, teinte);
      }
      const exterieur = equipement && !structure && bati.appareil(cellule);
      if (equipement && !exterieur && (!entier || !structure)) {
        ajouterPrisme(cellule, equipement, sol, .398, .55, carene.finition(equipement).fond);
      }
      const [x, y, z] = cellule.volume;
      positions.set(id, placer(point([x, y, z + sol + (equipement ? .55 : 0)])));
    }
    aDessiner.sort((a, b) => a.profondeur - b.profondeur);
    for (const face of aDessiner) {
      const forme = new Path2D();
      const points = face.points.map(placer);
      points.forEach((p, i) => forme[i ? "lineTo" : "moveTo"](...p));
      forme.closePath();
      contexte.fillStyle = face.couleur;
      contexte.fill(forme);
      // Chaque quadrilatère projeté est un parallélogramme. Le motif reste
      // solidaire de la face sous tous les angles, roulis compris.
      if (face.peau && echelle >= 5) {
        const [[x,y], [u,v], [a,b]] = face.support ? face.support.map(point).map(placer)
          : [points[0], points[1], points[3]];
        contexte.save();
        contexte.clip(forme);
        contexte.transform(u-x, v-y, a-x, b-y, x, y);
        illustrations.panneau(contexte, face.peau);
        contexte.restore();
      } else if (echelle >= 9 && (face.texture != null || face.appareil)) {
        const [[x,y], [u,v], , [a,b]] = points;
        contexte.save();
        contexte.transform(u-x, v-y, a-x, b-y, x, y);
        if (face.appareil) {
          contexte.globalAlpha = face.opacite;
          contexte.drawImage(dessus(face.appareil), 0, 0, 1, 1);
        } else {
          illustrations.plaque(contexte, face.texture, 0, 0, 1, 1, face.opacite);
        }
        if (face.tuile) carene.marquer(contexte, plan, face.tuile, 0, 0, 1, 1);
        contexte.restore();
      }
      if (face.lumiere) {
        contexte.fillStyle = face.lumiere;
        contexte.fill(forme);
      }
      if (face.joint !== false) {
        contexte.lineWidth = Math.min(1.25, echelle * .035);
        contexte.strokeStyle = "#09181ecc";
        contexte.stroke(forme);
      }
      formes.push({forme, case: face.case, exterieur: entier});
    }

    for (const f of feux) {
      const p = positions.get(cle(...f.slice(0, -1)));
      if (!p) continue;
      contexte.fillStyle = "#ff7d5c";
      contexte.beginPath();
      contexte.arc(...p, 4, 0, 2 * Math.PI);
      contexte.fill();
    }
    if (entier) return;
    const presents = new Map();
    for (const g of personnes) {
      if (!g.case) continue;
      const id = cle(...g.case);
      if (!positions.has(id)) continue;
      if (!presents.has(id)) presents.set(id, []);
      presents.get(id).push(g);
    }
    for (const [id, groupe] of presents) {
      const [cx, cy] = positions.get(id);
      const hauteur = Math.min(90, echelle * (groupe.length > 1 ? 1.04 : 1.28));
      // Repères ancrés sur la case connue, légers décalages entre cooccupants.
      groupe.forEach((g, i) => {
        const x = cx + (i-(groupe.length-1)/2) * Math.min(.47, 1/groupe.length) * hauteur;
        const y = cy - (i%2) * hauteur*.19;
        const forme = new Path2D();
        contexte.save();
        contexte.globalAlpha = g.vu ? .45 : 1;
        contexte.lineWidth = g.choisi ? 2 : 1;
        contexte.strokeStyle = g.choisi ? "#ffdd94" : "#102029";
        if (hauteur >= 22 && illustrations.personnage(contexte, g.nom, x, y, hauteur,
            g.couleur, {pose: g.couche ? "couche" : "debout"})) {
          forme.roundRect(x - hauteur*.26, y-hauteur, hauteur*.52, hauteur+3, 4);
        } else {
          forme.arc(x, y - 6, 6, 0, 2 * Math.PI);
          contexte.fillStyle = g.couleur;
          contexte.fill(forme);
        }
        if (g.choisi || hauteur < 22) contexte.stroke(forme);
        contexte.restore();
        occupees.push({forme, case: g.case, nom: g.nom});
      });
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
    dessus() { orientation = [270, 90, 0]; zoomer(0); },
    recadrer() { orientation = [...initiale]; zoomer(0); },
    habiller(masque, exterieur) { montrerParois = !masque; entier = exterieur; rafraichir(); }
  };
}
