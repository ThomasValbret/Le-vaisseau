"use strict";

/* Décor local du plan. Aucune capacité, cible, portée ou direction de tir
   n'est tirée de ces silhouettes. Chaque face renvoie à sa case d'origine. */
const carene = (() => {
  const finitions = {
    aluminium: {fond:"#ded2b5", trait:"#b46c39", bande:0, voile:.92},
    acier: {fond:"#687986", trait:"#d58746", bande:1, voile:.57},
    titane: {fond:"#719ebe", trait:"#b0e6f4", bande:2, voile:.38},
    composite: {fond:"#353446", trait:"#a8a6ce", bande:3, voile:.23},
    regolithe: {fond:"#b87c57", trait:"#eebd8b", bande:2, voile:.18},
    magnetique: {fond:"#3e7275", trait:"#89cfbf", bande:3, voile:.56}
  };
  const neutre = {fond:"#63757a", trait:"#afc3c6", bande:0, voile:0};
  const finition = t => finitions[t.materiau] || neutre;
  // Liserés des familles de composants installés. Ce sont des codes
  // graphiques, sans indication de température, d'allumage ni d'usure.
  const accents = {
    aimants: {niobium:"#94adff", refroidis:"#94adff", haute_temperature:"#fb9950", nues:"#c37f51", ambiantes:"#97ebaf"},
    combustible: {tritium:"#85cee4", deuterium:"#b5a2ff", helium3:"#f1ca73", uranium:"#b0df78"},
    recuperation: {aucune:"#9fa8ad", gaz:"#ffa461", froide:"#56dcff", sillage:"#a4e797"},
    ergols: {methane:"#ffd46c", hydrogene:"#91cbff", monergol:"#98cd8c"},
    conversion: {turbine:"#8cb6c5", gaz:"#f3a955", potassium:"#c1a6ed", plasma:"#87c7f5", directe:"#70d3bf"}
  };
  function technologie(plan, t) {
    const procede = plan.procedes?.[t.type];
    const version = plan.versions?.[t.type] || {};
    const choix = Object.entries(version).sort(([a],[b]) => a < b ? -1 : a > b ? 1 : 0);
    const base = FLAMMES[t.type]?.[1] || EQUIPEMENTS[t.type]?.[0] || finition(t).trait;
    const variantes = [procede, ...choix.map(([axe, valeur]) => axe + "=" + valeur)].filter(Boolean);
    const composants = choix.map(([axe, valeur]) => ({axe, valeur, couleur:accents[axe]?.[valeur]}));
    const couleurs = composants.map(c => c.couleur).filter(Boolean);
    const signature = variantes.length ? graineDe(variantes.join("|")) : 0;
    const accent = couleurs[0] || (procede ? "hsl("+signature%360+",56%,66%)" : base);
    return {accent, base, variantes, signature, couleurs, composants, procede};
  }

  // Les légendes accompagnent toujours la couleur. Aucun diagnostic
  // ne découle d'une nuance ni du fait qu'une version est connue.
  function echantillon(materiau) {
    const f = finition({materiau});
    const c = document.createElement("canvas");
    c.width = 120; c.height = 52; c.className = "echantillon";
    c.setAttribute("aria-hidden", "true");
    const g = c.getContext("2d");
    g.scale(c.width, c.height);
    g.fillStyle = f.fond;
    g.fillRect(0,0,1,1);
    illustrations.panneau(g, [.28,0,.45,1,f.bande,f.voile]);
    g.fillStyle = f.trait;
    g.fillRect(.04,0,.06,1);
    return c;
  }

  function marquer(g, plan, t, x, y, w, h) {
    const {signature, variantes, accent, couleurs} = technologie(plan, t);
    if (!variantes.length) return;
    g.save();
    g.translate(x, y);
    g.scale(w, h);
    // Le montage entoure la machine, sans masquer le motif de sa famille.
    if (/^(reacteur|moteur)/.test(t.type)) {
      const arcs = couleurs.length ? couleurs : [accent];
      g.lineWidth = .062;
      for (let i=0; i<arcs.length; i++) {
        g.strokeStyle = arcs[i];
        g.beginPath();
        g.arc(.5,.47,.35, (i/arcs.length)*Math.PI*2+.08, ((i+1)/arcs.length)*Math.PI*2-.08);
        g.stroke();
      }
    }
    g.fillStyle = "#132126";
    g.fillRect(.09,.79,.82,.14);
    g.fillStyle = accent;
    for (let i=0; i<7; i++) {
      if ((signature >>> i) & 1 || i === 0) g.fillRect(.13+i*.11,.82,.065,.08);
    }
    g.restore();
  }

  // Biseaux uniquement aux coins exposés, sans combler les encoches.
  function contours(voisin) {
    const angles = [[-1,-1],[1,-1],[1,1],[-1,1]];
    const libres = angles.map(([x,y]) => !voisin(x,0) && !voisin(0,y));
    return retrait => {
      const points = [];
      for (const [i,[x,y]] of angles.entries()) {
        const a = x*(.5 - (voisin(x,0) ? 0 : retrait));
        const b = y*(.5 - (voisin(0,y) ? 0 : retrait));
        if (libres[i]) {
          const d = voisin(-x,0) && voisin(0,-y) ? .78 : .21;
          const p = [a-x*d,b], q = [a,b-y*d];
          points.push(...(i%2 ? [p,q] : [q,p]));
        } else points.push([a,b]);
      }
      return points;
    };
  }

  function bati(plan, cases, entier, devant, ajouter) {
    const parVolume = new Map(), jets = new Map();
    let gauche = Infinity, droite = -Infinity, basPlan = Infinity, hautPlan = -Infinity;
    for (const c of cases.values()) if (c.structure) {
      parVolume.set(c.volume.join(), c);
      const [x,y] = c.volume;
      gauche = Math.min(gauche,x); droite = Math.max(droite,x);
      basPlan = Math.min(basPlan,y); hautPlan = Math.max(hautPlan,y);
    }
    const largeur = droite-gauche+1, hauteur = hautPlan-basPlan+1;
    for (const t of [...(plan.tuyeres || []), ...(plan.retrofusees || [])]) {
      const [x,y,z=0] = t.case;
      const [a,b,d] = t.sens || t.dir;
      jets.set([x,y,z].join(), [a,-b,d]);
    }
    function coque(c) {
      const [x,y,z] = c.volume, t = c.structure, f = finition(t);
      const voisin = (a,b,h=0) => parVolume.has([x+a,y+b,z+h].join());
      const forme = contours(voisin);
      const niveau = (h, retrait) => forme(retrait).map(([a,b]) => [x+a,y+b,z+h]);
      const haut = niveau(.97, .16), bas = niveau(.01, .10);
      const lisse = niveau(.72, 0), pied = niveau(.16, 0);
      const dommage = t.etat != null && t.etat < ABIME;
      const teinte = dommage ? "#ac533d" : f.fond;
      const alpha = dommage ? .16 : f.voile;
      // Coordonnées de texture continues sur plusieurs cases.
      const uv = (u,v,largeur,hauteur,bande) => [u,v,largeur,hauteur,bande,alpha];
      const modulo = (u,n) => ((u%n)+n)%n;
      function plat(points, h, bande) {
        const origine = [x-.5,y+.5,z+h];
        const support = [origine, [x+.5,y+.5,z+h], [x-.5,y-.5,z+h]];
        ajouter(c, points, teinte, {support, peau:uv((x-gauche)/largeur,(hautPlan-y)/hauteur,1/largeur,1/hauteur,bande),
          lumiere:h < .5 ? "#07122187" : null, joint:false});
      }
      // Au bord d'un pont plus petit, ses biseaux laissent une partie
      // du pont inférieur visible. Ne retirer que les faces entièrement occultées.
      const couvert = h => entier && voisin(0,0,h) && voisin(1,0,h) && voisin(-1,0,h)
        && voisin(0,1,h) && voisin(0,-1,h);
      if (devant[2] > 0 && !couvert(1)) plat(haut, .97, f.bande);
      if (devant[2] < 0 && !couvert(-1)) plat(bas, .01, 3);
      for (let i=0; i<lisse.length; i++) {
        const j = (i+1)%lisse.length;
        const dx = lisse[j][0]-lisse[i][0], dy = lisse[j][1]-lisse[i][1];
        const nx = Math.sign(dy), ny = -Math.sign(dx);
        if (dy*devant[0] - dx*devant[1] <= 1e-8 && devant[2] <= 0) continue;
        const voisinDirect = parVolume.get([x+nx,y+ny,z].join());
        if ((!nx || !ny) && voisinDirect && (entier || voisinDirect.structure.type === "coque")) continue;
        const bord = (a,b) => [a[i],a[j],b[j],b[i]];
        const eclaire = dy*devant[0] - dx*devant[1];
        if (eclaire > 0) {
          const u = modulo(nx ? y*nx : -x*ny, 5)/5;
          ajouter(c, bord(lisse,pied), teinte, {peau:uv(u,0,.2,1,t.materiau === "aluminium" ? 1 : f.bande),
            lumiere:ny < 0 ? "#0e223535" : "#101a2875", joint:false});
          ajouter(c, bord(pied,bas), "#293840");
        }
        if (eclaire > 0 || devant[2] > 0) {
          ajouter(c, bord(haut,lisse), teinte, {lumiere:ny < 0 ? "#25180b22" : "#18283555", joint:false});
        }
      }
    }

    // Surfaces de révolution dans l'emprise de chaque appareil. Les buses
    // suivent le jet du plan. Les autres symboles suivent la face de montage.
    function appareil(c) {
      const t = c.equipement, [x,y,z] = c.volume;
      const jet = jets.get(c.case.join());
      const normale = jet || [[1,0,0],[-1,0,0],[0,1,0],[0,-1,0],[0,0,1],[0,0,-1]]
        .find(([a,b,d]) => parVolume.has([x-a,y-b,z-d].join()));
      if (!normale || !normale.some(Boolean)) return false;
      const [i,j,k] = normale;
      const f = finition(t), tech = technologie(plan,t);
      const metal = t.etat != null && t.etat < ABIME ? "#af513e" : f.fond;
      const noir = "#0e2028", bord = "#405464", cuivre = f.trait;
      const local = (a,b,d) => [x+i*d+(k ? a : -j*a),y+j*d+(k ? b : i*a),z+.5+k*d+(k ? 0 : b)];
      function tourner(profil, a=0, b=0, n=10) {
        let avant;
        for (const [d,r,couleur] of profil) {
          const anneau = Array.from({length:n}, (_,m) => {
            const angle = 2*Math.PI*(m+.5)/n;
            return local(a+r*Math.cos(angle), b+r*Math.sin(angle), d);
          });
          if (avant) for (let m=0;m<n;m++) {
            const q = (m+1)%n;
            const face = [avant[m],avant[q],anneau[q],anneau[m]];
            // Écarter les faces de dos, y compris au fond des tuyères.
            const u = face[1].map((v,n) => v-face[0][n]);
            const v = face[3].map((v,n) => v-face[0][n]);
            const produit = devant[0]*(u[1]*v[2]-u[2]*v[1]) + devant[1]*(u[2]*v[0]-u[0]*v[2])
              + devant[2]*(u[0]*v[1]-u[1]*v[0]);
            if ((k < 0 ? -produit : produit) <= 0 && u.some(Boolean)) continue;
            // La lumière dépend de la facette, jamais d'un état supposé actif.
            const ombre = Math.round(63-58*Math.sin(Math.PI*2*(m+1)/n));
            ajouter(c, face, couleur, {lumiere:"rgba(4,17,24,"+ombre/255+")", joint:false});
          }
          avant = anneau;
        }
      }
      function boite(a,b,d,l,h,p,couleur) {
        const face = v => [[-1,-1],[1,-1],[1,1],[-1,1]].map(([u,w]) => local(a+l*u,b+h*w,d+v));
        const dos = face(-p), front = face(p);
        ajouter(c,dos,bord);
        for(let m=0;m<4;m++) {
          const q = (m+1)%4;
          ajouter(c,[dos[m],dos[q],front[q],front[m]],couleur,{lumiere:["#0006","#0002","#fff2","#0004"][m]});
        }
        ajouter(c,front,couleur);
      }
      if (jet) {
        const fin = ({moteur_chimique:.42, moteur_ionique:.32, moteur_magnetoplasma:.38})[t.type] || .36;
        const col = plan.versions?.[t.type]?.recuperation === "gaz" ? .355 : .29;
        tourner([[-.5,0],[-.5,.4,bord],[-.31,.43,metal],[-.2,col,tech.accent],
          [.06,.26,bord],[.34,fin,metal],[.44,fin,tech.base],[.44,fin*.78,bord],
          [.25,0,noir]],0,0,8);
      } else if (t.type === "capteur" || t.type === "antenne") {
        tourner([[-.5,.25],[-.32,.19,metal],[0,.09,bord],[.16,.41,metal],[.22,.45,cuivre],
          [.23,.37,metal],[.09,.11,"#345f6a"],[.11,0,"#a3d8d5"]]);
        tourner([[.1,.035],[.44,.035,bord],[.45,0,cuivre]],0,0,5);
      } else if (["arme","antimissile"].includes(t.type)) {
        tourner([[-.5,.33],[-.36,.41,bord],[-.27,.41,cuivre],[-.03,.29,metal],[.05,.11,bord],
          [.41,.085,metal],[.47,.1,cuivre],[.48,0,noir]]);
      } else if (["lance_missiles","affut_missiles","lance_leurres"].includes(t.type)) {
        boite(0,0,-.17,.45,.37,.31,metal);
        const emplacements = t.type === "lance_missiles" ? [[-.23,-.12],[.23,-.12],[0,.17]]
          : t.type === "lance_leurres" ? [[-.2,-.18],[.2,-.18],[-.2,.18],[.2,.18]] : [[-.2,0],[.2,0]];
        for (const [a,b] of emplacements) tourner([[.12,.15],[.4,.15,bord],[.42,.12,cuivre],[.42,0,noir]],a,b,7);
      } else if (t.type === "radiateur") {
        boite(0,0,-.15,.49,.21,.33,bord);
        for (const a of [-.38,-.13,.13,.38]) boite(a,0,.06,.065,.28,.39,cuivre);
      } else return false;
      return true;
    }
    return {coque, appareil};
  }
  return {bati, contours, finition, technologie, marquer, echantillon};
})();
