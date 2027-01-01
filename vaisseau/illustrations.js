"use strict";

/* Planches locales. Les indices ne sont ni des identités ni des états du jeu.
   Aucune requête par personne, position, objet ou compartiment. */
const illustrations = (() => {
  const equipage = new Image(), materiel = new Image(), ponts = new Image(), coque = new Image();
  let miniatures;
  const pret = image => image.complete && image.naturalWidth > 0;
  // Centres, premier et dernier pixels utiles de chaque silhouette sur la planche.
  const cadres = [
    [177, 8, 413], [466, 8, 413], [779, 10, 413], [1088, 8, 413],
    [161, 423, 831], [479, 423, 831], [775, 423, 831], [1104, 423, 831],
    [163, 842, 1253], [470, 833, 1253], [781, 842, 1253], [1099, 842, 1253]
  ];
  // Distribution graphique de départ. Le grade, la présence et les mutations
  // de l'équipage ne doivent jamais changer la tête d'une personne.
  const roles = new Map([
    ["Farah Moreau", 0], ["Maud", 7], ["Idriss", 8], ["Solène", 2], ["Tomas", 1],
    ["Awa", 5], ["Jun", 6], ["Pavel", 9], ["Nour", 11], ["Lin", 10]
  ]);
  const variante = nom => roles.get(nom) ?? graineDe(nom) % cadres.length;
  const objets = new Map([
    ["rations", [0, 9]], ["medicaments", [1, 10]], ["composants", [2, 11]],
    ["outils", [3]], ["extincteur", [4]], ["combinaison", [5]], ["livres", [6]],
    ["tissus", [7]], ["dechets", [8]], ["boite_pansements", [1]],
    ...["antibiotiques", "antalgiques", "antiviraux", "antifongiques"].map(n => [n, [10]])
  ]);
  const installations = new Map([
    ["moteur", 12], ["pilotage", 13], ["console", 13], ["commandement", 13],
    ["transmissions", 13], ["poste_tir", 13], ["poste_drones", 13],
    ["couchette", 14], ["soute", 15], ["coffre_blinde", 15]
  ]);
  function numero(objet, id = 0) {
    const variantes = objets.get(objet);
    return variantes?.[id % variantes.length] ?? installations.get(objet);
  }

  function charger(invalider) {
    for (const [image, nom] of [[equipage, "equipage"], [materiel, "materiel"], [ponts, "ponts"], [coque, "carene"]]) {
      image.onload = () => {
        if (image === ponts) {
          // Réduire une seule fois les plaques pour la rotation sans GPU.
          miniatures = document.createElement("canvas");
          miniatures.width = miniatures.height = 256;
          const g = miniatures.getContext("2d");
          g.imageSmoothingQuality = "high";
          g.drawImage(ponts, 0, 0, 256, 256);
        }
        invalider();
      };
      image.src = "/illustrations/" + nom + ".webp";
    }
  }

  function visage(c, nom) {
    function tracer() {
      const [x, y] = cadres[variante(nom)];
      c.width = c.height = 120;
      const g = c.getContext("2d");
      g.imageSmoothingQuality = "high";
      g.drawImage(equipage, x - 80, y, 160, 160, 0, 0, 120, 120);
      c.classList.add("illustre");
    }
    if (pret(equipage)) tracer();
    else equipage.addEventListener("load", tracer, {once: true});
  }

  function personnage(g, nom, x, y, hauteur, couleur, options = {}) {
    if (!pret(equipage)) return false;
    const [cx, haut, bas] = cadres[variante(nom)];
    const largeur = hauteur * 196 / (bas - haut);
    g.save();
    g.translate(x, y);
    if (options.sens === "gauche") g.scale(-1, 1);
    g.imageSmoothingEnabled = true;
    g.imageSmoothingQuality = "high";
    g.fillStyle = "#050b10b0";
    g.beginPath();
    g.ellipse(0, -hauteur * .025, largeur * .58, hauteur * .075, 0, 0, 7);
    g.fill();
    g.fillStyle = couleur;
    g.fillRect(-largeur * .38, 0, largeur * .76, Math.max(2, hauteur * .045));
    if (options.pose === "couche") {
      g.drawImage(equipage, cx - 98, haut, 196, 146, -largeur/2, -hauteur, largeur, hauteur * .37);
      g.fillStyle = options.lit ? "#dfe8e4" : "#507f86";
      g.fillRect(-largeur/2, -hauteur * .65, largeur, hauteur * .65);
      g.fillStyle = "#ffffff65";
      g.fillRect(-largeur/2, -hauteur * .6, largeur, hauteur * .055);
    } else {
      const pas = options.pose === "marche1" ? hauteur * .06 : 0;
      g.drawImage(equipage, cx - 98, haut, 196, bas - haut, -largeur/2, -hauteur - pas, largeur, hauteur);
    }
    g.restore();
    return true;
  }

  function objet(g, objet, id, x, y, taille) {
    const i = numero(objet, id);
    if (i == null || !pret(materiel)) return false;
    const cellule = materiel.naturalWidth / 4;
    g.save();
    g.imageSmoothingEnabled = true;
    g.imageSmoothingQuality = "high";
    g.drawImage(materiel, Math.floor((i%4)*cellule), Math.floor((i>>2)*cellule),
      Math.floor(cellule), Math.floor(cellule), x - taille/2, y - taille, taille, taille);
    g.restore();
    return true;
  }

  function vignette(type, id) {
    if (numero(type, id) == null) return null;
    const c = document.createElement("canvas");
    c.width = c.height = 96;
    c.className = "vignette";
    c.setAttribute("aria-hidden", "true");
    const tracer = () => objet(c.getContext("2d"), type, id, 48, 96, 96);
    if (!tracer()) materiel.addEventListener("load", tracer, {once: true});
    return c;
  }

  function motif(t) {
    const k = Math.floor(bruit(t.x, t.y, t.z || 0) * 4);
    if (t.type === "coque" || t.type === "cloison") return k;
    if (t.type === "pont") return k + 4;
    if (/^reacteur/.test(t.type)) return 8;
    if (/^(reservoir|reserve_)/.test(t.type)) return 9;
    if (/^(moteur|tuyeres)/.test(t.type)) return 10;
    if (t.type === "radiateur") return 11;
    if (/^(soute|coffre_blinde|magasin_munitions)$/.test(t.type)) return 12;
    if (/^(pilotage|console|commandement|transmissions|poste_)/.test(t.type)) return 13;
    if (t.type === "porte" || t.type === "sas") return 14;
    if (/^recycleur/.test(t.type)) return 15;
    return null;
  }

  function plaque(g, i, x, y, l, h, opacite) {
    if (i == null || !pret(ponts)) return;
    const m = g.getTransform();
    const petit = miniatures && Math.max(Math.hypot(m.a,m.b)*l, Math.hypot(m.c,m.d)*h) < 70;
    const source = petit ? miniatures : ponts;
    const t = source.width / 4, bord = t * .016;
    const alpha = g.globalAlpha;
    g.globalAlpha *= opacite;
    g.drawImage(source, t * (i%4) + bord, t * (i>>2) + bord, t-2*bord, t-2*bord, x, y, l, h);
    g.globalAlpha = alpha;
  }
  function panneau(g, [x, y, w, h, bande, opacite]) {
    if (!pret(coque) || !opacite) return;
    const l = coque.naturalWidth, hauteur = coque.naturalHeight / 4;
    const alpha = g.globalAlpha;
    g.globalAlpha *= opacite;
    g.drawImage(coque, x*l, bande*hauteur+4+y*(hauteur-8), w*l, h*(hauteur-8), 0, 0, 1, 1);
    g.globalAlpha = alpha;
  }
  return {charger, variante, visage, personnage, objet, vignette, motif, plaque, panneau};
})();
