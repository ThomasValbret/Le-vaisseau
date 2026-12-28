"use strict";
/* La vue tactique hors combat : les mêmes vaisseaux que sur la carte du système, vus en kilomètres. On peut y ouvrir le feu ; le combat commence là. */
let surAlentours = false, choixProche = null, echelleProche = 0, armeProche = false;
const toileProche = document.getElementById("proche-toile"), AVIS_PROCHE = {ami: ["ami", "+", "#7fd68c", "voyage avec nous"], neutre: ["neutre", "=", "#c9b98a", "neutre"], hostile: ["eux", "!", "#ff6b57", "nous est hostile"], poursuivant: ["eux", "!?", "#ff6b57", "vient sur nous"], inconnu: ["inconnu", "?", "#e3c1ff", "personne ne sait qui c'est"]};
const loinDe = v => v >= 1e6 ? `${(v / 1e6).toLocaleString("fr", {maximumFractionDigits: 2})} millions de km` : km(v);
function basculerAlentours(oui) { surAlentours = oui; ouvert = false; armeProche = false; if (oui && surCarte) surCarte = false; demander({type: "alentours", ouvrir: oui}); }
function afficherAlentours() {
  const a = etat.alentours, l = a.contacts, q = l.find(n => n.id === choixProche); sale = true;
  $("titre").textContent = "Vue tactique"; $("heure").textContent = heure(etat.minute); $("resume").textContent = l.length ? `${l.length} contact${l.length > 1 ? "s" : ""} à moins de ${loinDe(a.champ)}` : "Personne autour de nous";
  $("procheAlerte").hidden = !etat.decision; maj("procheAlerte", [etat.decision], () => [el("p", {textContent: etat.decision?.texte || ""}), bouton("Décider", () => basculerAlentours(false), {className: "fort"})]);
  maj("procheListe", [l, choixProche], () => [el("h2", {textContent: "Autour de nous"}), l.length ? table(["", "Distance", "Vitesse", "Avis"], l.map(n => { const v = AVIS_PROCHE[n.avis]; return ligne(bouton(n.nom, () => { choixProche = n.id; armeProche = false; afficher(); }, {"aria-pressed": n.id === choixProche, style: n.id === choixProche ? "" : `color:var(--${v[0]})`}), loinDe(n.distance), `${n.vitesse.toLocaleString("fr")} km/s`, `${v[1]} ${v[3]}`); }))
    : el("p", {className: "doux", textContent: "Rien que nos capteurs ou un transpondeur nous montrent. Le système entier est sur la carte."})]);
  maj("procheFiche", [q, a.a_quai, a.a_vue, armeProche, etat.postes?.etat, etat.console.at(-1)], () => ficheProche(q, a));
  maj("procheVoir", [a.approches], () => presence(a.approches));
  fil("procheFil", [...etat.journal.slice(-8).map(t => [t, "doux"]), ...notes.slice(-30)]);
}
function ficheProche(q, a) {
  if (!q) return [el("h2", {textContent: "Personne de désigné"}), el("p", {className: "doux", textContent: "Cliquez un contact. Un vaisseau d'escorte, un marchand ou un ennemi se désignent de la même façon."})];
  const r = [el("h2", {textContent: q.nom}), table(["", ""], [ligne("Genre", q.genre), q.proprio && ligne("Tenu par", q.proprio), q.trajet && ligne("Annonce", q.trajet), ligne("Distance", loinDe(q.distance)), ligne("Par rapport à nous", `${q.vitesse.toLocaleString("fr")} km/s`), ligne("Vu par", {transpondeur: "son transpondeur", capteurs: "nos capteurs"}[q.vu] || "un allié")].filter(Boolean))];
  const mal = {ami: "Il voyage avec nous. Les siens s'en souviendront, et vous en répondrez.", neutre: "Il ne nous a rien fait. Cela se saura.", inconnu: "Nous ne savons pas sur qui nous tirerions."}[q.avis];
  const refus = a.a_quai ? "On ne tire pas depuis un quai." : etat.decision ? "On attend votre décision." : !q.a_vue ? `Il est au-delà de ${loinDe(a.a_vue)} : un tir lointain se prépare depuis la carte du système.` : null;
  if (refus) r.push(el("p", {className: "doux", textContent: refus})); else if (armeProche) r.push(el("p", {className: "mal", textContent: mal}));
  r.push(el("div", {className: "ligne", style: "margin-top:8px"}, bouton(armeProche ? "Confirmer : ouvrir le feu" : "Ouvrir le feu", () => { if (armeProche || !mal) { armeProche = false; taper(`attaquer ${q.id}`); } else { armeProche = true; afficher(); } }, {className: armeProche ? "fort" : "", disabled: !!refus}),
    bouton("Voir sur la carte", () => { choixCarte = "n:" + q.id; basculerCarte(true); })));
  return r;
}
addEventListener("load", () => new ResizeObserver(() => sale = true).observe(toileProche));
document.querySelectorAll("[data-proche]").forEach(b => b.onclick = () => { const k = b.dataset.proche; echelleProche = k === "0" ? 0 : echelleProche * (k === "+" ? .6 : 1.6); sale = true; });
toileProche.addEventListener("wheel", e => { e.preventDefault(); echelleProche *= e.deltaY < 0 ? .8 : 1.25; sale = true; }, {passive: false});
let visiblesProche = [];
toileProche.addEventListener("click", e => { const f = dprC(), r = toileProche.getBoundingClientRect(), x = (e.clientX - r.left) * f, y = (e.clientY - r.top) * f, p = visiblesProche.map(([a, b, id]) => [Math.hypot(a - x, b - y), id]).filter(q => q[0] < 18 * f).sort((a, b) => a[0] - b[0])[0]; choixProche = p ? p[1] : null; armeProche = false; afficher(); });
function dessinerAlentours() {
  const a = etat.alentours, f = dprC(), W = toileProche.width = Math.round(toileProche.clientWidth * f), H = toileProche.height = Math.round(toileProche.clientHeight * f), g = toileProche.getContext("2d"); if (!W || !H) return;
  const cadre = Math.max(2000, ...a.contacts.filter(n => n.avis === "ami" || n.avis === "poursuivant" || n.id === choixProche).map(n => n.distance), a.contacts[Math.min(7, a.contacts.length - 1)]?.distance || 0);
  if (!echelleProche || !isFinite(echelleProche)) echelleProche = cadre * 2.6 / Math.min(W, H); echelleProche = Math.max(.5, Math.min(a.champ * 2.4 / Math.min(W, H), echelleProche));
  const k = echelleProche, X = x => W / 2 + x / k, Y = y => H / 2 - y / k, texte = (t, x, y, c, cote = "left") => { g.fillStyle = c; g.font = `${12 * f}px system-ui,sans-serif`; g.textAlign = cote; g.textBaseline = "middle"; g.fillText(t, x, y); };
  carre(g, 0, 0, W, H, "#070a12"); visiblesProche = []; const pris = [];
  const pas = 10 ** Math.ceil(Math.log10(70 * f * k)); g.strokeStyle = "#141b2c"; g.lineWidth = f;
  for (let r = pas; r < Math.hypot(W, H) / 2 * k; r += pas) { g.beginPath(); g.arc(X(0), Y(0), r / k, 0, 7); g.stroke(); texte(loinDe(r), X(0), Y(0) - r / k - 8 * f, "#56617c", "center"); }
  if (a.a_vue / k > 20 * f) { g.strokeStyle = "#8a3a30"; g.setLineDash([5 * f, 5 * f]); g.beginPath(); g.arc(X(0), Y(0), a.a_vue / k, 0, 7); g.stroke(); g.setLineDash([]); texte("à portée d'un tir à vue", X(0), Y(0) + a.a_vue / k + 10 * f, "#c26a5c", "center"); }
  for (const c of a.corps) { const r = Math.max(3 * f, c.rayon / k); disque(g, X(c.x), Y(c.y), r, "#39465f"); texte(c.nom, X(c.x) + Math.min(r, W) + 6 * f, Y(c.y), "#8fb4d9"); }
  g.font = `${12 * f}px system-ui,sans-serif`;
  for (const n of [...a.contacts].sort((p, q) => (q.id === choixProche) - (p.id === choixProche) || p.distance - q.distance)) { const v = AVIS_PROCHE[n.avis], x = X(n.x), y = Y(n.y); if (x < -50 || y < -50 || x > W + 50 || y > H + 50) continue;
    visiblesProche.push([x, y, n.id]); const s = Math.hypot(n.vx, n.vy);
    if (s > .02) { g.strokeStyle = v[2] + "77"; g.setLineDash([2 * f, 5 * f]); g.lineWidth = 1.5 * f; g.beginPath(); g.moveTo(x, y); g.lineTo(x + n.vx / s * 40 * f, y - n.vy / s * 40 * f); g.stroke(); g.setLineDash([]); }
    fleche(g, x, y, 6 * f, s > .02 ? Math.atan2(-n.vy, n.vx) : 0, v[2]); if (n.id === choixProche) { g.strokeStyle = "#f5f1e8"; g.lineWidth = 1.5 * f; g.strokeRect(x - 11 * f, y - 11 * f, 22 * f, 22 * f); }
    const t = `${v[1]} ${n.nom}, ${loinDe(n.distance)}`, l = g.measureText(t).width; if (n.id !== choixProche && pris.some(p => Math.abs(p[1] - y) < 15 * f && x < p[0] + p[2] + 20 * f && x + l + 20 * f > p[0])) continue; pris.push([x, y, l]); texte(t, x + 14 * f, y, v[2]); }
  fleche(g, X(0), Y(0), 9 * f, 0, "#6fb7ff"); texte(etat.vaisseau, X(0), Y(0) + 18 * f, "#6fb7ff", "center");
}
document.getElementById("versAlentours").onclick = () => basculerAlentours(!surAlentours);
