"use strict";
/* La carte du système en trois dimensions : ce que notre vaisseau sait, à l'heure du bord. Distances en unités astronomiques.
   x et y sont dans le plan de l'écliptique, h (le z du moteur) au-dessus. On tourne avec le bouton droit. C.z est l'échelle, en points par ua. */
let surCarte = false, dansJours = 0, choixCarte = null, filtre = "";
const C = {x: 0, y: 0, h: 0, z: 0, tour: -.5, penche: .95, g: null, but: null, vues: new Map(), couches: {orbites: true, noms: true, habitats: true, ports: true, navires: true, trajets: true, gisements: false, hauteurs: true}};
const COULEUR_ASTRE = {etoile: "#ffd98a", "planète": "#8fb4d9", "géante": "#d9bf96", lune: "#a9a6b3", "astéroïde": "#a48f72", naine: "#c5a98a", "comète": "#9fe0e6"}, COULEUR_NAVIRE = {cargo: "#d9b26a", passagers: "#9fd38a", exil: "#c9a4e0", patrouille: "#ff7d5c", navette: "#7fc6d9", taxi: "#e6d66b", yacht: "#f0f0ff"};
const grande = a => a.genre === "planète" || a.genre === "géante";
const ua = v => v < .01 ? `${(v * 149597870 < 9500 ? Math.round(v * 14959787) * 10 : Math.round(v * 149597.87) * 1000).toLocaleString("fr")} km` : `${v.toLocaleString("fr", {maximumFractionDigits: v < 1 ? 3 : 2})} ua`;
const dater = j => { const n = Math.round(j - etat.jour); return n > 0 ? `dans ${n} jour${n > 1 ? "s" : ""}` : n < 0 ? `il y a ${-n} jour${n < -1 ? "s" : ""}` : "aujourd'hui"; };
const attente_ = d => d < 60 ? `${Math.round(d)} min` : `${Math.floor(d / 60)} h ${String(Math.round(d % 60)).padStart(2, "0")}`;
function basculerCarte(oui) { surCarte = oui; ouvert = false; if (oui) surAlentours = false; C.z = oui ? C.z : 0; demander({type: "carte", ouvrir: oui, dans: dansJours}); }

/* Tout ce que l'on peut choisir, sous une même forme */
function objetsCarte() {
  const c = etat.carte, r = [];
  for (const a of c.astres) r.push({cle: "a:" + a.id, sorte: "astre", nom: a.nom, x: a.x, y: a.y, h: a.z || 0, o: a});
  for (const h of c.habitats) r.push({cle: "h:" + h.id, sorte: "habitat", nom: h.nom, x: h.x, y: h.y, h: h.z || 0, o: h});
  for (const p of c.ports) r.push({cle: "p:" + p.nom, sorte: "port", nom: p.nom, x: p.x, y: p.y, h: p.z || 0, o: p});
  for (const n of c.navires) r.push({cle: "n:" + n.id, sorte: "navire", nom: n.nom, x: n.x, y: n.y, h: n.z || 0, o: n});
  for (const t of c.tirs || []) r.push({cle: "t:" + t.id, sorte: "tir", nom: `Salve ${t.id}`, x: t.x, y: t.y, h: t.z || 0, o: t});
  for (const t of c.recus || []) r.push({cle: "r:" + t.id, sorte: "recu", nom: `Salve ennemie ${t.id}`, x: t.x, y: t.y, h: t.z || 0, o: t});
  r.push({cle: "bord", sorte: "bord", nom: etat.vaisseau, x: c.bord.x, y: c.bord.y, h: c.bord.z || 0, o: c.bord}); return r;
}
/* Les positions glissent d'une réponse à l'autre : rien ne saute. */
function placeCarte(q) { let v = C.vues.get(q.cle); if (!v) C.vues.set(q.cle, v = {x: q.x, y: q.y, h: q.h}); v.bx = q.x; v.by = q.y; v.bh = q.h; return v; }

function afficherCarte() {
  const c = etat.carte, tous = objetsCarte(), b = c.bord; C.tous = tous; tous.forEach(placeCarte); C.sale = true;
  $("titre").textContent = "Carte du système"; $("heure").textContent = `${c.date}, ${heure(etat.minute)}`;
  $("resume").textContent = dansJours ? `Ce qui est prévu dans ${dansJours} jours` : b.vers && !b.port ? `${b.de} vers ${b.vers}` : `À quai : ${b.port || etat.lieu}`;
  maj("cartePlus", [C.couches, dansJours, !etat.mission], () => [
    ...Object.entries({orbites: "Orbites", noms: "Noms", habitats: "Habitats", ports: "Ports", navires: "Vaisseaux", trajets: "Trajets", gisements: "Gisements", hauteurs: "Hauteurs"}).map(([k, t]) => bouton(t, () => { C.couches[k] = !C.couches[k]; C.sale = true; vus.delete("cartePlus"); afficher(); }, {"aria-pressed": C.couches[k]})),
    ...[["De dessus", 0], ["Inclinée", .95], ["De côté", 1.5]].map(([t, a]) => bouton(t, () => { C.penche = a; C.sale = true; vus.delete("cartePlus"); afficher(); }, {"aria-pressed": Math.abs(C.penche - a) < .02, title: "Bouton droit enfoncé : tourner librement"})),
    el("label", {className: "ligne"}, "Prévoir", el("input", {type: "range", min: 0, max: 400, step: 5, value: dansJours, "aria-label": "Voir le système dans tant de jours", onchange: e => { dansJours = +e.target.value; e.target.blur(); demander({type: "carte", ouvrir: true, dans: dansJours}); }}), dansJours ? `${dansJours} jours` : "maintenant")]);
  const q = tous.find(x => x.cle === choixCarte);
  maj("carteFiche", [choixCarte, C.vise, c.approches, etat.navigation, q && {...q.o, x: 0, y: 0}, dansJours, q?.sorte === "navire" && etat.console.at(-1)], () => ficheCarte(q));
  maj("carteListe", [filtre, choixCarte, c.navires.map(n => [n.id, Math.round(n.distance * 200), n.vu]), [...c.tirs || [], ...c.recus || []].map(t => t.id)], () => listeCarte(tous));
}
const nomAstre = id => etat.carte.astres.find(a => a.id === id)?.nom || id;
function ficheCarte(q) {
  if (!q && C.vise) return pointVise();
  if (!q) return [el("h2", {textContent: "Rien de choisi"}), el("p", {className: "doux", textContent: "Cliquez un astre, un port ou un vaisseau. La molette rapproche, la souris fait glisser la carte, et le bouton droit la fait tourner."})];
  const o = q.o, r = [el("div", {className: "ligne"}, el("h2", {style: "flex:1", textContent: q.nom}), bouton("Centrer", () => { C.but = q.cle; C.sale = true; }))], l = [], v = (a, b) => b == null || b === "" || l.push(ligne(a, String(b))), ici = etat.carte.bord;
  if (q.sorte !== "bord") v("Distance", ua(Math.hypot(o.x - ici.x, o.y - ici.y, (o.z || 0) - (ici.z || 0))));
  if (Math.abs(o.z || 0) > 5e-4) v("Hauteur", `${ua(Math.abs(o.z))} ${o.z > 0 ? "au-dessus" : "au-dessous"} de l'écliptique`);
  if (q.sorte === "astre") { v("Genre", o.genre); v("Région", o.region); const p = Math.abs(o.orbite?.periode || 0); v(o.parent ? "Tourne en" : "Année", p && (p >= 2 ? `${p.toLocaleString("fr", {maximumFractionDigits: 1})} ans` : `${(p * 360).toLocaleString("fr", {maximumFractionDigits: p < .1 ? 1 : 0})} jours`)); v("Inclinaison", o.orbite?.i && `${(o.orbite.i * 180 / Math.PI).toLocaleString("fr", {maximumFractionDigits: 1})} degrés${o.orbite.i > Math.PI / 2 || o.orbite.periode < 0 ? ", à rebours" : ""}`); v("Sonde", o.sonde ? "envoyée" : ""); v("Gisements annoncés", (Array.isArray(o.gisements) ? o.gisements.map(g => g.nom || g) : Object.keys(o.gisements || {})).join(", ")); }
  if (q.sorte === "habitat") { v("Nature", o.nature); v("Population", o.population && `${o.population.toLocaleString("fr")} milliers`); v("Tenu par", o.nom_proprio); v("Sur", nomAstre(o.corps)); }
  if (q.sorte === "port") { v("Sur", nomAstre(o.corps)); v("État", o.ferme ? "fermé" : "ouvert"); }
  if (q.sorte === "navire") { v("Genre", o.nom_genre); v("Tenu par", o.nom_proprio); v("Annonce", o.trajet || o.de && `${o.de} vers ${o.vers}`); v("Cargaison", o.charge); v("Vitesse", o.vitesse != null && `${o.vitesse.toLocaleString("fr")} km/s`); v("Arrivée", o.arrivee == null ? "" : dater(o.arrivee)); v("Vu par", {transpondeur: "son transpondeur", capteurs: "nos capteurs"}[o.vu] || "un allié"); v("Fiabilité", o.fiabilite + " %"); v("Âge de l'information", o.delai != null && attente_(o.delai)); }
  if (q.sorte === "tir") { v("Missiles", `${o.nombre} × ${o.modele.toLowerCase()}`); v("But", o.nom + (o.alerte ? ", qui s'écarte" : "")); v("Impact", dater(o.arrive)); v("Réserve", `${o.reste.toLocaleString("fr")} km/s`); v("Erreur attendue", `${o.ecart.toLocaleString("fr")} km`); v("Chance de chaque missile", o.chance + " %"); }
  if (q.sorte === "recu") { v("Missiles", o.nombre); v("But", "nous"); v("Impact", dater(o.arrive)); v("Tiré par", o.tireur || "on ne sait pas"); v("Pourquoi", o.raison ? `sans doute parce que : ${o.raison}` : "on ne sait pas"); v("Passerait à", `${o.ecart.toLocaleString("fr")} km`); v("Risque par missile", o.risque + " %"); v("S'écarter coûte", o.esquive); }
  if (q.sorte === "bord") { v("Route", o.vers ? `${o.de} vers ${o.vers}` : `à quai, ${o.port}`); if (o.vers) v("Vitesse", `${o.vitesse.toLocaleString("fr")} km/s`); v("Arrivée", o.arrivee != null && o.vers ? dater(o.arrivee) : ""); if (o.vol) { v("Distance", `${o.vol.distance >= 1e6 ? (o.vol.distance / 1e6).toLocaleString("fr", {maximumFractionDigits: 1}) + " millions de km" : Math.round(o.vol.distance).toLocaleString("fr") + " km"}`); v("Par rapport au port", `${o.vol.vitesse.toLocaleString("fr")} km/s`); for (const [k, n] of Object.entries(o.vol.ergols)) v("Reste", `${n.toLocaleString("fr")} t ${k}`); } v("Vol", etat.mission?.vol); v("Phase", etat.mission?.phase); v("Portée des capteurs", ua(o.portee)); }
  r.push(table(["", ""], l)); if (q.sorte === "astre" && !o.parent && Math.hypot(o.x, o.y) > .01) r.push(...passerPar(`route etape ${o.nom}`)); if (etat.mode === "bataille") return [...r, ...(q.sorte === "bord" ? enCombat() : [el("p", {className: "doux", textContent: "Un combat est en cours : les ordres de route attendent sa fin."})])]; if (q.sorte === "navire" && etat.mission) r.push(...tirerDeLoin(o)); if (q.sorte === "recu") r.push(...seDefendre(o)); if (q.sorte === "bord" && etat.mission) r.push(...presence()); if (q.sorte === "navire" && etat.carte.approches?.vient?.navire === o.id) r.push(...ilVient(etat.carte.approches.vient)); if (q.sorte === "tir") r.push(el("div", {className: "ligne"}, bouton("Corriger sa route", () => taper(`tirs corriger ${o.id}`), {disabled: !o.liaison, title: o.liaison === "faisceau" ? "Par un faisceau étroit : presque personne ne l'entend." : o.liaison ? "Par radio : la cible peut l'entendre." : "Nos transmissions sont muettes."}), bouton("La détruire", () => taper(`tirs detruire ${o.id}`), {disabled: !o.liaison})));
  if (o.douteux) r.push(el("p", {className: "mal", textContent: "Nos capteurs ne confirment pas ce qu'il annonce."})); return r;
}
/* Le combat tient dans ce point : la carte et la vue tactique montrent le même espace. */
function enCombat() {
  const b = etat.bataille; return [el("h3", {textContent: b.fin ? FINS[b.fin] : "En combat, ici même"}), table(["Contact", "Distance"], b.adverses.map(a => ligne(el("span", {style: `color:var(--${CAMP[a.avis][0]})`, textContent: a.nom}), a.fin ? SORTIS[a.fin] : km(a.distance)))), bouton("Vue tactique", () => basculerCarte(false), {className: "fort"})];
}
/* Un tir qui arrivera dans des jours. « Étudier » répond sous les boutons ; les trois façons partent avec l'élan du vaisseau. */
function tirerDeLoin(o) {
  const reponse = etat.console.at(-1) || "", n = el("input", {type: "number", min: 1, max: 12, value: 2, style: "width:4em", "aria-label": "Nombre de missiles"});
  return [el("h3", {textContent: "Tirer de très loin"}), el("div", {className: "ligne"}, bouton("Étudier le tir", () => taper(`tirs viser ${o.id}`)), el("label", {}, "Missiles ", n)),
    el("div", {className: "ligne"}, ...[["vite", "Au plus vite"], ["sobre", "Au plus sobre"], ["froid", "À froid"]].map(([k, t]) => bouton(t, () => taper(`tirs lancer ${o.id} ${k} ${Math.max(1, Math.round(+n.value || 1))}`), {title: k === "froid" ? "Sans rien allumer : personne ne voit partir la salve." : "Son moteur se voit de loin quand il s'allume."}))),
    ...(reponse.startsWith(o.nom + " (") ? reponse.split("\n").filter(t => !t.includes("Tapez")).map(t => el("p", {className: "prose", textContent: t.trim().replace(/ +/g, " ")})) : [])];
}
/* Ce que nous montrons à ceux qui passent, et ce que nous voyons d'eux. */
function presence(a = etat.carte.approches) {
  const noms = {annonce: "S'annoncer", silence: "Se taire", eclaire: "Éclairer"};
  return [el("h3", {textContent: "Voir et être vu"}), el("div", {className: "ligne"}, ...Object.entries(noms).map(([k, t]) => bouton(t, () => taper(`approches ${k}`), {"aria-pressed": a.presence === k, title: a.consignes[k]}))),
    el("p", {className: "prose", textContent: `${a.consignes[a.presence][0].toUpperCase()}${a.consignes[a.presence].slice(1)}. Nos capteurs écoutent jusqu'à ${ua(a.passive)}${a.active ? `, le radar éclaire jusqu'à ${ua(a.active)}` : ""}. ${a.vus_de == null ? "Tout le monde sait où nous sommes." : `Un bon patrouilleur nous remarquerait à ${ua(a.vus_de)}.`}`})];
}
/* Un vaisseau a quitté sa route pour couper la nôtre. */
function ilVient(p) {
  return [el("h3", {textContent: "Il vient sur nous"}), el("p", {className: "mal", textContent: `Il coupera notre route ${dater(p.arrive)}, à ${p.vitesse.toLocaleString("fr")} km/s. ${p.raison ? `Sans doute parce que : ${p.raison}` : "Nous ne savons pas pourquoi"}.`}),
    el("div", {className: "ligne"}, bouton("Changer d'élan", () => taper(`approches fuir ${p.navire}`), {disabled: !p.fuite || p.fuit, title: "S'il nous voit encore, il devra refaire son calcul, et renoncer si ses moteurs n'y suffisent plus."}), p.fuite ? el("span", {className: "doux", textContent: p.fuite}) : "Rien à brûler pour cela"),
    ...(p.fuit ? [el("p", {className: "doux", textContent: "Nous changeons déjà d'élan."})] : [])];
}
/* Une salve qui vient sur nous. S'écarter trop tôt laisse au tireur le temps de la recaler ; l'intercepter coûte des missiles. */
function seDefendre(o) {
  const n = el("input", {type: "number", min: 1, max: 12, value: 2, style: "width:4em", "aria-label": "Nombre de missiles"});
  return [el("div", {className: "ligne"}, bouton("S'écarter", () => taper(`tirs esquiver ${o.id}`), {disabled: !o.esquive, title: "Plus on attend, moins le tireur a de temps pour recaler sa salve, et plus l'écart est petit."}), bouton("Envoyer des missiles à sa rencontre", () => taper(`tirs intercepter ${o.id} ${Math.max(1, Math.round(+n.value || 1))}`)), n),
    ...(o.ecarte ? [el("p", {className: "doux", textContent: "Nous nous écartons déjà de la route qu'elle a apprise."})] : [])];
}
const menace = q => q.sorte === "recu" ? 2 : q.sorte === "navire" && q.o.id === etat.carte.approches?.vient?.navire ? 1 : 0;
function listeCarte(tous) {
  const champ = el("input", {placeholder: "Chercher un astre, un port, un vaisseau", value: filtre, style: "width:100%", "aria-label": "Chercher", oninput: e => { filtre = e.target.value; remplir(); }}), corps = el("div"), ici = etat.carte.bord;
  const remplir = () => { const f = filtre.trim().toLowerCase(), l = tous.filter(q => q.cle !== "bord" && (f ? q.nom.toLowerCase().includes(f) : ["navire", "tir", "recu"].includes(q.sorte))).map(q => [q, Math.hypot(q.x - ici.x, q.y - ici.y, q.h - (ici.z || 0))]).sort((a, b) => menace(b[0]) - menace(a[0]) || a[1] - b[1]).slice(0, 60);
    corps.replaceChildren(l.length ? table(["Nom", "Genre", "Distance"], l.map(([q, d]) => { const t = ligne(q.nom, q.sorte === "navire" ? q.o.nom_genre : q.o.nature || q.o.genre || (q.sorte === "recu" ? "vient sur nous" : q.sorte), ua(d)); t.className = "clic" + (q.o.douteux ? " mal" : ""); t.tabIndex = 0; t.setAttribute("aria-selected", q.cle === choixCarte); t.onclick = () => choisirCarte(q.cle, true); t.onkeydown = e => { if (e.key === "Enter") choisirCarte(q.cle, true); }; return t; })) : el("p", {className: "doux", textContent: f ? "Rien de ce nom." : "Aucun vaisseau en vue."})); };
  remplir(); return [el("h2", {textContent: "Vaisseaux connus"}), champ, corps];
}
function choisirCarte(cle, centrer) { choixCarte = cle; if (centrer) C.but = cle; vus.delete("carteFiche"); afficher(); }

/* ---------- Dessin ---------- */
const toileCarte = document.getElementById("systeme-toile"), dprC = () => Math.min(3, devicePixelRatio || 1);
/* Projection sans fuite : les distances se comparent d'un bout à l'autre de l'écran. droite et bas : les deux axes de l'écran dans l'espace. */
const axes = () => { const c = Math.cos(C.tour), s = Math.sin(C.tour), k = Math.cos(C.penche); return {droite: [c, -s, 0], bas: [s * k, c * k, -Math.sin(C.penche)]}; };
let A3 = axes();
const surX = (x, y, h = 0) => toileCarte.width / 2 + ((x - C.x) * A3.droite[0] + (y - C.y) * A3.droite[1]) * C.z;
const surY = (x, y, h = 0) => toileCarte.height / 2 + ((x - C.x) * A3.bas[0] + (y - C.y) * A3.bas[1] + (h - C.h) * A3.bas[2]) * C.z;
function glisser(dx, dy) { A3 = axes(); const {droite: d, bas: b} = A3; C.x += (d[0] * dx + b[0] * dy) / C.z; C.y += (d[1] * dx + b[1] * dy) / C.z; C.h += b[2] * dy / C.z; C.sale = true; }
function cadrer(points, part = .8) {
  A3 = axes(); const bornes = k => { const l = points.map(p => p[k] || 0); return [Math.min(...l), Math.max(...l)]; }, [x, y, h] = [0, 1, 2].map(k => (bornes(k)[0] + bornes(k)[1]) / 2);
  const etendue = v => { const l = points.map(p => (p[0] - x) * v[0] + (p[1] - y) * v[1] + ((p[2] || 0) - h) * v[2]); return Math.max(.02, Math.max(...l) - Math.min(...l)); };
  Object.assign(C, {x, y, h, but: null}); C.z = Math.min(toileCarte.width / etendue(A3.droite), (toileCarte.height - 50 * dprC()) / etendue(A3.bas)) * part; glisser(0, -25 * dprC());
}
/* L'orbite vraie : une ellipse, le Soleil ou la planète à l'un des foyers, inclinée autour de sa ligne des nœuds. */
const ellipses = new Map();
function ellipse(id, o) {
  let q = ellipses.get(id); if (q?.o === o) return q.p; const {a, e = 0, angle = 0, i = 0, noeud = 0} = o, w = angle - noeud, cn = Math.cos(noeud), sn = Math.sin(noeud), ci = Math.cos(i), si = Math.sin(i), p = [];
  for (let k = 0; k <= 120; k++) { const E = k / 120 * 2 * Math.PI, u = a * (Math.cos(E) - e), v = a * Math.sqrt(1 - e * e) * Math.sin(E), x = u * Math.cos(w) - v * Math.sin(w), y = u * Math.sin(w) + v * Math.cos(w); p.push([x * cn - y * ci * sn, x * sn + y * ci * cn, y * si]); }
  ellipses.set(id, {o, p}); return p;
}
function cadrerVoyage() { const b = etat.carte.bord; b.trace?.length ? cadrer(b.trace, .6) : cadrerProche(); }
function cadrerProche() { cadrer([[-1.7, -1.7], [1.7, 1.7], [-1.7, 1.7], [1.7, -1.7]]); }
function cadrerTout() { const m = Math.max(2, ...etat.carte.astres.filter(grande).map(a => Math.hypot(a.x, a.y))); cadrer([[-m, -m], [m, m], [-m, m], [m, -m]], .92); }
function zoomerCarte(f, px = toileCarte.width / 2, py = toileCarte.height / 2) { const z = Math.max(3, Math.min(4e6, C.z * f)), k = 1 - C.z / z, dx = px - toileCarte.width / 2, dy = py - toileCarte.height / 2; glisser(dx * k, dy * k); C.z = z; }
function animerCarte(dt) {
  const l = Math.round(toileCarte.parentElement.clientWidth * dprC()), h = Math.round(toileCarte.parentElement.clientHeight * dprC()); if (!l || !h) return;
  if (toileCarte.width !== l || toileCarte.height !== h) { toileCarte.width = l; toileCarte.height = h; C.sale = true; }
  if (!C.z) cadrerVoyage();
  const f = calme ? 1 : 1 - Math.exp(-dt / 180);
  for (const v of C.vues.values()) if (v.x !== v.bx || v.y !== v.by || v.h !== v.bh) { v.x += (v.bx - v.x) * f; v.y += (v.by - v.y) * f; v.h += (v.bh - v.h) * f; if (Math.hypot(v.bx - v.x, v.by - v.y, v.bh - v.h) * C.z < .2) { v.x = v.bx; v.y = v.by; v.h = v.bh; } C.sale = true; }
  if (C.but) { const v = C.vues.get(C.but); if (v) { C.x += (v.x - C.x) * Math.min(1, f * 2); C.y += (v.y - C.y) * Math.min(1, f * 2); C.h += (v.h - C.h) * Math.min(1, f * 2); C.sale = true; if (Math.hypot(v.x - C.x, v.y - C.y, v.h - C.h) * C.z < 1) C.but = null; } }
  if (C.sale) { C.sale = false; dessinerCarte(); }
}
function dessinerCarte() {
  const g = toileCarte.getContext("2d"), W = toileCarte.width, H = toileCarte.height, d = dprC(), c = etat.carte, pris = []; A3 = axes(); carre(g, 0, 0, W, H, "#0b0c12");
  const pos = cle => C.vues.get(cle), dedans = (x, y, m = 40 * d) => x > -m && y > -m && x < W + m && y < H + m;
  const ecrire = (t, x, y, couleur, gras, force) => { const s = (gras ? 13 : 11.5) * d; g.font = `${gras ? 650 : 450} ${s}px system-ui,sans-serif`; const l = g.measureText(t).width; for (const [dx, dy] of [[9 * d, 0], [-9 * d - l, 0], [-l / 2, -14 * d], [-l / 2, 14 * d]]) { const q = [x + dx, y + dy - s * .6, l, s * 1.2]; if (!force && pris.some(p => q[0] < p[0] + p[2] && p[0] < q[0] + q[2] && q[1] < p[1] + p[3] && p[1] < q[1] + q[3])) continue; pris.push(q); g.fillStyle = couleur; g.textAlign = "left"; g.textBaseline = "middle"; g.fillText(t, x + dx, y + dy); return; } };
  const pasC = 10 ** Math.floor(Math.log10(Math.min(W, H) / C.z / 1.5)), trait = (p, X = 0, Y = 0, Z = 0) => { g.beginPath(); p.forEach(([x, y, h = 0], i) => { const u = surX(X + x, Y + y, Z + h), v = surY(X + x, Y + y, Z + h); i ? g.lineTo(u, v) : g.moveTo(u, v); }); g.stroke(); };
  // Le plan de l'écliptique : des cercles autour du Soleil, sans lesquels une hauteur ne se lit pas
  if (C.couches.hauteurs && C.penche > .05) { g.lineWidth = d * .6; g.strokeStyle = "#1b2130"; const loin = Math.hypot(C.x, C.y) + Math.max(W, H) / C.z, pas = [1, 2, 5, 10].map(k => k * pasC).find(k => loin / k < 14) || pasC * 10; if (loin / pas < 40) for (let k = 1; k * pas < loin; k++) trait(ellipse("cercle", {a: 1}).map(([x, y]) => [x * k * pas, y * k * pas, 0])); }
  g.lineWidth = d * .7;
  if (C.couches.orbites) for (const a of c.astres) { const o = a.orbite; if (!o || !o.a) continue; const centre = a.parent ? pos("a:" + a.parent) : {x: 0, y: 0, h: 0}; if (!centre) continue; const R = o.a * C.z; if (R < 7 * d || R > 60 * Math.max(W, H)) continue; g.strokeStyle = "a:" + a.id === choixCarte ? "#8fb4d9" : grande(a) ? "#3a4560" : "#262b3a"; trait(ellipse(a.id, o), centre.x, centre.y, centre.h); }
  const chemin = (t, couleur, l, tirets) => { if (!t?.length) return; g.strokeStyle = couleur; g.lineWidth = l * d; g.setLineDash(tirets ? [5 * d, 5 * d] : []); trait(t); g.setLineDash([]); };
  if (C.couches.navires) for (const n of c.navires) if (C.couches.trajets && C.z > 25 || "n:" + n.id === choixCarte) chemin(n.trace, "n:" + n.id === choixCarte ? COULEUR_NAVIRE[n.genre] || "#fff" : (COULEUR_NAVIRE[n.genre] || "#ffffff") + "2e", "n:" + n.id === choixCarte ? 1.6 : .8);
  chemin(c.bord.trace, "#f0c75e", 1.6, true); for (const t of c.tirs || []) chemin(t.trace, "#ff5c5c", 1.2, true); for (const t of c.recus || []) chemin(t.trace, "#ff9d2e", 1.8); const vient = c.navires.find(n => n.id === c.approches?.vient?.navire); if (vient) chemin([[vient.x, vient.y, vient.z || 0], [c.bord.x, c.bord.y, c.bord.z || 0]], "#ff9d2e", 1.8, true);
  const losange = (o, couleur) => { const x = surX(o.x, o.y, o.z), y = surY(o.x, o.y, o.z), r = 6 * d; g.strokeStyle = couleur; g.lineWidth = 1.8 * d; g.beginPath(); g.moveTo(x, y - r); g.lineTo(x + r, y); g.lineTo(x, y + r); g.lineTo(x - r, y); g.closePath(); g.stroke(); return [x, y]; };
  (c.etapes || []).forEach((o, i) => ecrire(`étape ${i + 1}`, ...losange(o, "#f0c75e"), "#f0c75e", true)); if (C.vise) losange(C.vise, "#f5f1e8");
  const b = pos("bord"); if (b && c.bord.portee * C.z > 6 * d) { g.fillStyle = "#79d0d610"; g.strokeStyle = "#79d0d650"; g.lineWidth = d; g.beginPath(); g.arc(surX(b.x, b.y, b.h), surY(b.x, b.y, b.h), c.bord.portee * C.z, 0, 7); g.fill(); g.stroke(); }
  disque(g, surX(0, 0), surY(0, 0), Math.max(5 * d, .00465 * C.z), "#ffd98a");
  if (b) { const x = surX(b.x, b.y, b.h), y = surY(b.x, b.y, b.h); pris.push([x - 8 * d, y - 8 * d, 16 * d, 16 * d]); }
  const ordre = {bord: 0, recu: 0, tir: 1, astre: 1, port: 2, navire: 3, habitat: 4}, tous = [...C.tous].sort((p, q) => (q.cle === choixCarte) - (p.cle === choixCarte) || ordre[p.sorte] - ordre[q.sorte] || (q.o.rayon || 0) - (p.o.rayon || 0)); C.visibles = [];
  for (const q of tous) { const v = pos(q.cle); if (!v) continue; const x = surX(v.x, v.y, v.h), y = surY(v.x, v.y, v.h), o = q.o, choisi_ = q.cle === choixCarte; if (!dedans(x, y)) continue;
    if (q.sorte === "astre" && o.parent && !choisi_ && (o.orbite?.a || .003) * C.z < 9 * d || q.sorte === "habitat" && (!C.couches.habitats || C.z < 90) && !choisi_ || q.sorte === "port" && !C.couches.ports || q.sorte === "navire" && !C.couches.navires) continue;
    if (C.couches.hauteurs && q.sorte !== "habitat" && q.sorte !== "port" && !(q.sorte === "astre" && o.parent)) { const pied = surY(v.x, v.y, 0); if (Math.abs(pied - y) > 5 * d && Math.abs(pied) < 8 * H) { g.strokeStyle = q.sorte === "bord" ? "#f0c75e70" : "#6f7c9a48"; g.lineWidth = d * .8; g.beginPath(); g.moveTo(x, y); g.lineTo(x, pied); g.stroke(); g.beginPath(); g.ellipse(x, pied, 3 * d, 3 * d * Math.max(.15, Math.cos(C.penche)), 0, 0, 7); g.stroke(); } }
    C.visibles.push([x, y, q.cle]); let nomme = C.couches.noms;
    if (q.sorte === "astre") { if (o.id === "soleil" || o.genre === "etoile") continue; const R = Math.max((grande(o) ? 4 : o.parent ? 2.5 : 1.8) * d, (o.rayon || 0) / 149597870.7 * C.z); disque(g, x, y, R, COULEUR_ASTRE[o.genre] || "#a9a6b3"); if (C.couches.gisements && (o.gisements?.length || Object.keys(o.gisements || {}).length)) { g.strokeStyle = "#74c9b4"; g.lineWidth = 1.2 * d; g.strokeRect(x - R - 3 * d, y - R - 3 * d, 2 * R + 6 * d, 2 * R + 6 * d); } nomme &&= grande(o) || C.z > 120 || choisi_; }
    else if (q.sorte === "port") { g.strokeStyle = o.ferme ? "#ff7d5c" : "#6bbfae"; g.lineWidth = 1.5 * d; g.beginPath(); g.arc(x, y, 7.5 * d, 0, 7); g.stroke(); nomme &&= C.z > 60 && !etat.carte.astres.some(a => a.nom === o.nom); }
    else if (q.sorte === "habitat") { carre(g, x - 2 * d, y - 2 * d, 4 * d, 4 * d, "#c9a4e0"); nomme &&= C.z > 2000 || choisi_; }
    else if (q.sorte === "navire") { const [u, w] = cap(o); fleche(g, x, y, 4.5 * d, Math.atan2(w, u), COULEUR_NAVIRE[o.genre] || "#fff", o.vu === "transpondeur"); nomme &&= C.z > 220 || o.douteux || o.genre === "patrouille" || choisi_; }
    else if (q.sorte === "tir" || q.sorte === "recu") { const [u, w] = cap(o); fleche(g, x, y, 4 * d, Math.atan2(w, u), q.sorte === "tir" ? "#ff5c5c" : "#ff9d2e"); }
    else { const [u, w] = cap(o); fleche(g, x, y, 8 * d, Math.atan2(w, u), "#f0c75e"); }
    if (choisi_) { g.strokeStyle = "#f5f1e8"; g.lineWidth = 1.5 * d; g.strokeRect(x - 11 * d, y - 11 * d, 22 * d, 22 * d); }
    if (nomme || q.sorte === "bord") ecrire(q.nom + (q.sorte === "navire" && o.vitesse ? `, ${Math.round(o.vitesse)} km/s` : ""), x, y, q.sorte === "bord" ? "#f0c75e" : q.sorte === "tir" ? "#ff8a68" : q.sorte === "recu" ? "#ffb35c" : o.douteux ? "#ff8a68" : q.sorte === "navire" ? "#cfc6b4" : q.sorte === "port" ? "#8fd6c6" : "#b9c3d6", q.sorte === "bord" || grande(o), choisi_); }
  // Échelle
  const e = [1, 2, 5].map(k => k * pasC).filter(k => k * C.z < W * .3).at(-1) || pasC, X = 14 * d, Y = H - 16 * d; g.strokeStyle = "#b9c3d6"; g.lineWidth = 1.5 * d; g.beginPath(); g.moveTo(X, Y - 5 * d); g.lineTo(X, Y); g.lineTo(X + e * C.z, Y); g.lineTo(X + e * C.z, Y - 5 * d); g.stroke(); g.font = `${11.5 * d}px system-ui,sans-serif`; g.fillStyle = "#b9c3d6"; g.textAlign = "left"; g.textBaseline = "alphabetic"; g.fillText(ua(e), X + 5 * d, Y - 6 * d);
}
function cap(o) { const t = o.trace; if (!t?.length) return [0, -1]; let k = 0, m = Infinity; t.forEach(([x, y, h = 0], i) => { const q = Math.hypot(x - o.x, y - o.y, h - (o.z || 0)); if (q < m) { m = q; k = i; } }); const a = t[Math.max(0, k - 1)], b = t[Math.min(t.length - 1, k + 1)]; return [surX(...b) - surX(...a), surY(...b) - surY(...a)]; }
function fleche(g, x, y, r, a, c, creux) { g.save(); g.translate(x, y); g.rotate(a); g.beginPath(); g.moveTo(r * 1.4, 0); g.lineTo(-r, r * .85); g.lineTo(-r * .5, 0); g.lineTo(-r, -r * .85); g.closePath(); g.lineWidth = Math.max(1, r * .28); g.strokeStyle = c; g.fillStyle = creux ? "#0b0c12" : c; g.fill(); g.stroke(); g.restore(); }
{ let prise = null, bouge = false, droit = false; toileCarte.addEventListener("contextmenu", e => e.preventDefault()); const point = e => { const r = toileCarte.getBoundingClientRect(); return [(e.clientX - r.left) * toileCarte.width / r.width, (e.clientY - r.top) * toileCarte.height / r.height]; };
  toileCarte.addEventListener("pointerdown", e => { prise = point(e); droit = e.button === 2; bouge = false; try { toileCarte.setPointerCapture(e.pointerId); } catch {} });
  toileCarte.addEventListener("pointermove", e => { if (!prise) return; const p = point(e); if (!bouge && Math.hypot(p[0] - prise[0], p[1] - prise[1]) < 5 * dprC()) return; bouge = true; const dx = p[0] - prise[0], dy = p[1] - prise[1]; prise = p; if (droit) { C.tour += dx / dprC() * .007; C.penche = Math.max(0, Math.min(Math.PI, C.penche - dy / dprC() * .007)); C.sale = true; } else { C.but = null; glisser(-dx, -dy); } });
  toileCarte.addEventListener("pointerup", e => { if (droit) { if (bouge) { vus.delete("cartePlus"); afficher(); } } else if (prise && !bouge) { const [x, y] = point(e), l = (C.visibles || []).map(([a, b, k]) => [Math.hypot(a - x, b - y), k]).filter(q => q[0] < 16 * dprC()).sort((a, b) => a[0] - b[0]); if (l.length) { const i = l.findIndex(q => q[1] === choixCarte); C.vise = null; choisirCarte(l[(i + 1) % l.length][1]); } else { C.vise = viser(x, y); choisirCarte(null); } } prise = null; });
  toileCarte.addEventListener("pointercancel", () => prise = null);
  toileCarte.addEventListener("wheel", e => { e.preventDefault(); zoomerCarte(e.deltaY < 0 ? 1.25 : .8, ...point(e)); }, {passive: false});
  toileCarte.addEventListener("keydown", e => { const p = {ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1]}[e.key]; if (p) { C.but = null; glisser(p[0] * 60, p[1] * 60); } else if (e.key === "+" || e.key === "=") zoomerCarte(1.3); else if (e.key === "-") zoomerCarte(.77); else return; e.preventDefault(); });
}
