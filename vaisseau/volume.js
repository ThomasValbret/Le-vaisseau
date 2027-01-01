"use strict";

/* Projection des volumes installés, avec les mêmes cases et observations que le plan. */
function creerVueVolume(toile, selectionner) {
  const contexte = toile.getContext("2d");
  let angle = 0, zoom = 1, formes = [], occupees = [];
  const faces = [
    {sommets: [[0, 0, 1], [1, 0, 1], [1, 1, 1], [0, 1, 1]], lumiere: "#ffffff12"},
    {sommets: [[1, 0, 0], [1, 0, 1], [1, 1, 1], [1, 1, 0]], lumiere: "#00000039"},
    {sommets: [[0, 1, 0], [0, 1, 1], [1, 1, 1], [1, 1, 0]], lumiere: "#00000063"}
  ];
  const rotations = [
    (x, y) => [x, y], (x, y) => [-y, x], (x, y) => [-x, -y], (x, y) => [y, -x]
  ];
  const projeter = (x, y, z) => [x - y, (x + y) * .48 - z * 1.16];
  const cle = (x, y, z = 0) => [x, y, z].join();

  function dessiner(plan, volumesPlan, personnes, feux, niveau) {
    const l = toile.clientWidth, h = toile.clientHeight;
    if (!l || !h) return;
    const dpr = devicePixelRatio || 1;
    toile.width = Math.round(l * dpr);
    toile.height = Math.round(h * dpr);
    contexte.setTransform(dpr, 0, 0, dpr, 0, 0);
    contexte.fillStyle = "#0a0b0f";
    contexte.fillRect(0, 0, l, h);
    const cases = new Map();
    for (const t of plan.tuiles) {
      const id = cle(t.x, t.y, t.z);
      const volume = volumesPlan[id];
      if (!volume || (niveau != null && (t.z || 0) !== niveau)) continue;
      const caseVolume = cases.get(id) || {case: [t.x, t.y, t.z || 0], volume};
      caseVolume[t.couche] = t;
      cases.set(id, caseVolume);
    }
    const volumes = [...cases.values()].map(cellule => {
      const [x, y, z] = cellule.volume;
      return {...cellule, xyz: [...rotations[angle](x, y), z]};
    });
    formes = [];
    occupees = [];
    if (!volumes.length) return;
    volumes.sort((a, b) => a.xyz[0] + a.xyz[1] + a.xyz[2] - b.xyz[0] - b.xyz[1] - b.xyz[2]);
    let minX = Infinity, maxX = -Infinity, minY = Infinity, maxY = -Infinity;
    for (const {xyz: [x, y, z]} of volumes) {
      minX = Math.min(minX, x - y - 1);
      maxX = Math.max(maxX, x - y + 1);
      minY = Math.min(minY, (x + y - 1) * .48 - (z + 1) * 1.16);
      maxY = Math.max(maxY, (x + y + 1) * .48 - z * 1.16);
    }
    const echelle = Math.max(1, Math.min((l - 40) / (maxX - minX), (h - 104) / (maxY - minY))) * zoom;
    const point = (x, y, z) => {
      const [u, v] = projeter(x, y, z);
      return [l / 2 + (u - (minX + maxX) / 2) * echelle, h / 2 + (v - (minY + maxY) / 2) * echelle];
    };
    const positionner = new Map();
    for (const cellule of volumes) {
      const t = cellule.equipement || cellule.structure;
      const [x, y, z] = cellule.xyz, hauteur = cellule.equipement ? .58 : cellule.structure?.franchissable ? .22 : .8;
      const couleur = t.etat == null ? "#3d495b" : t.etat < 600 ? "#a7624d" : cellule.equipement ? "#65867f" : "#596e88";
      for (const face of faces) {
        const forme = new Path2D();
        face.sommets.forEach(([u, v, w], i) => forme[i ? "lineTo" : "moveTo"](...point(x + (u - .5) * .97, y + (v - .5) * .97, z + w * hauteur)));
        forme.closePath();
        contexte.fillStyle = couleur;
        contexte.fill(forme);
        contexte.fillStyle = face.lumiere;
        contexte.fill(forme);
        contexte.strokeStyle = "#1c2633";
        contexte.stroke(forme);
        formes.push({forme, case: cellule.case});
      }
      positionner.set(cle(...cellule.case), point(x, y, z + hauteur));
    }

    for (const f of feux) {
      const caseFeu = f.length === 4 ? f.slice(0, 3) : f.slice(0, 2);
      const p = positionner.get(cle(...caseFeu));
      if (!p) continue;
      const [x, y] = p;
      contexte.fillStyle = "#ff7d5c";
      contexte.beginPath();
      contexte.arc(x, y, 4, 0, 2 * Math.PI);
      contexte.fill();
    }
    for (const g of personnes) {
      const p = g.case && positionner.get(cle(...g.case));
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

  toile.addEventListener("click", e => {
    const visee = [...occupees].reverse().find(x => contexte.isPointInPath(x.forme, e.offsetX * (devicePixelRatio || 1), e.offsetY * (devicePixelRatio || 1)))
      || [...formes].reverse().find(x => contexte.isPointInPath(x.forme, e.offsetX * (devicePixelRatio || 1), e.offsetY * (devicePixelRatio || 1)));
    selectionner(visee, [e.offsetX, e.offsetY]);
  });
  return {dessiner, pivoter: sens => { angle = (angle + sens + 4) % 4; },
    zoomer: facteur => { zoom = facteur ? Math.max(.5, Math.min(4, zoom * facteur)) : 1; }};
}
