"use strict";
/* La radio du bord, et ce que l'on vous propose à voix basse. */
const onde = {genre: "", sujet: null};
const surOnde = plus => demander({type: "radio", ...plus});
const GENRES = {port: "Ports", habitat: "Habitats", navire: "Vaisseaux", autres: "Organismes"};
const attenteRadio = m => m < 1 ? "sans délai" : `réponse en ${attente_(m)}`;
const genreDe = x => GENRES[x.genre] ? x.genre : ["adversaire", "equipage"].includes(x.genre) ? "" : "autres";
const refaireRadio = () => { vus.delete("panneau"); afficher(); };

function panneauRadio() {
  const r = etat.radio; if (!r) return [el("p", {className: "doux", textContent: "On cherche les fréquences…"})];
  const face = r.liste.find(x => x.id === r.qui), genres = [...new Set(r.liste.map(genreDe).filter(Boolean))], garde = r.liste.filter(x => !genreDe(x) || !onde.genre || genreDe(x) === onde.genre);
  return [el("h2", {textContent: "Radio"}),
    ...(face ? correspondant(face, r) : [
      el("div", {className: "ligne"}, bouton("Tous", () => { onde.genre = ""; refaireRadio(); }, {"aria-pressed": !onde.genre}), ...genres.map(g => bouton(GENRES[g], () => { onde.genre = g; refaireRadio(); }, {"aria-pressed": onde.genre === g}))),
      ...garde.map(x => bouton([el("b", {textContent: majuscule(x.nom)}), el("br"), el("span", {className: "doux", textContent: `${x.lieu}, humeur : ${x.humeur}, ${attenteRadio(2 * x.delai_min)}`})], () => { onde.sujet = null; surOnde({faire: "ouvrir", qui: x.id}); }, {style: "display:block;width:100%;text-align:left;margin:4px 0"}))]),
    ...(r.echanges.length ? [el("h3", {textContent: "Derniers échanges"}), ...r.echanges.slice(0, 6).map(x => el("div", {className: "prop plat"}, el("b", {textContent: majuscule(x.nom)}), el("span", {className: "doux", textContent: `Vous : ${x.dit}`}),
      x.dans ? el("span", {textContent: `Réponse dans ${attente_(x.dans)}.`}) : el("span", {textContent: x.reponse}), ...(x.suites || []).map(t => el("span", {textContent: t}))))] : []),
    ...(Object.keys(r.pretextes).length ? [el("h3", {textContent: "Sous quel nom parler"}), el("div", {className: "ligne"}, liste(r.pretexte || "rien", {rien: "le vôtre", ...r.pretextes}, v => surOnde({faire: "pretexter", pretexte: v}), "Nom donné à la radio")), r.pretexte ? el("p", {className: "doux", textContent: "Plus ce nom sert, plus il s'use."}) : null] : []),
    el("h3", {textContent: "Marchandises et détenus"}), el("p", {textContent: `Soute : ${nombre(r.soute.tonnes)} t sur ${r.soute.place}. ` + r.soute.quoi.map(([q, n]) => `${nombre(n)} t de ${q}`).join(", ")}),
    el("p", {textContent: `Cellules : ${r.detenus.gens.length} sur ${r.detenus.places}.`}), ...r.detenus.gens.map(d => el("p", {className: "doux", textContent: `${d.nom}, ${d.sorte}, depuis ${d.jours} jours. ${d.valeur} crédits à la remise.`}))];
}
const majuscule = t => t.charAt(0).toUpperCase() + t.slice(1);
function correspondant(x, r) {
  return [bouton("← Tous les correspondants", () => surOnde({faire: "ouvrir", qui: null})), el("h3", {textContent: majuscule(x.nom)}), el("p", {className: "doux", textContent: `${x.lieu}${x.camp ? ", " + x.camp : ""}. Humeur : ${x.humeur}, ${attenteRadio(2 * x.delai_min)}.`}),
    ...r.sujets.map(s => s.refus ? el("p", {className: "doux", textContent: `${s.nom} : ${s.refus}.`}) : el("details", {open: onde.sujet === s.cle, ontoggle: e => { if (e.target.open) onde.sujet = s.cle; else if (onde.sujet === s.cle) onde.sujet = null; }}, el("summary", {textContent: s.nom}), s.texte ? el("p", {className: "doux", textContent: s.texte}) : null,
      ...s.choix.map(o => el("div", {className: "prop plat"}, el("b", {textContent: o.nom}), o.texte ? el("span", {textContent: o.texte}) : null, o.refus ? el("span", {className: "mal", textContent: majuscule(o.refus) + "."}) : null,
        el("div", {className: "ligne"}, bouton("Dire", () => surOnde({faire: "dire", qui: x.id, sujet: s.cle, choix: o.cle}), {disabled: !!o.refus}), o.chance && !o.refus ? el("span", {className: "doux", textContent: majuscule(o.chance)}) : null)))))];
}

function panneauOccasions() {
  const o = etat.occasions;
  return [el("h2", {textContent: "Occasions"}), ...(o.ouvertes.length ? [] : [el("p", {className: "doux", textContent: "Personne ne vous propose rien pour le moment. Cela vient avec les voyages, les ports et les gens que l'on transporte."})]),
    ...o.ouvertes.map(x => el("div", {className: "prop plat"}, el("b", {textContent: x.titre}), el("span", {textContent: x.texte}), el("span", {className: "doux", textContent: `${x.devine} ${x.reste > 0 ? `Il vous reste ${x.reste} jour${x.reste > 1 ? "s" : ""}.` : "C'est aujourd'hui ou jamais."}`}),
      ...x.choix.map(y => el("div", {}, bouton(y.nom, () => surOnde({faire: "saisir", id: x.id, choix: y.cle}), {disabled: !!y.refus, style: "white-space:normal;text-align:left"}), y.refus || y.texte ? el("span", {className: y.refus ? "mal" : "doux", textContent: ` ${majuscule(y.refus || y.texte)}.`}) : null)))),
    ...(o.reponse ? [el("h3", {textContent: "Ce qui s'ensuit"}), ...o.reponse.split("\n").map(t => el("p", {textContent: t}))] : []),
    ...(o.secretes.length ? [el("h3", {textContent: "Ce que vous seul savez, ou presque"}), ...o.secretes.map(f => el("div", {className: "prop plat"}, el("b", {textContent: `Avoir ${f.texte}`}), el("span", {className: "doux", textContent: `${majuscule(f.sorte)}, faute ${f.palier}. À bord : ${f.bruit}.`}),
      el("div", {className: "ligne"}, bouton("Avouer", () => surOnde({faire: "avouer", id: f.id})), f.prix != null ? bouton(`Effacer les traces, ${f.prix.toLocaleString("fr")} crédits`, () => surOnde({faire: "etouffer", id: f.id}), {disabled: f.prix > etat.credits}) : null)))] : []),
    ...(o.sues.length ? [el("h3", {textContent: "Ce que l'on sait de vous"}), ...o.sues.map(f => el("p", {textContent: `Avoir ${f.texte}, appris par ${f.par}. ${f.peine ? majuscule(f.peine) : "Pas encore jugé"}.`}))] : [])];
}

/* Ce que l'on croit savoir : les notes du bord, ce qui se vend, et à qui revendre. */
function panneauRenseignement() {
  const r = etat.renseignement, cote = x => el("span", {className: "doux", title: x.sens, textContent: `${majuscule(x.source)}, ${x.age}, cote ${x.cote} : ${x.sens}.`});
  const verdict = n => n.juge === false ? "Démenti." : n.juge ? "Vérifié." : n.surete ? majuscule(n.surete) + "." : "";
  return [el("h2", {textContent: "Renseignement"}), el("p", {className: "doux", textContent: "Ce que l'on croit, jamais ce qui est. La lettre note la source, de A (sûre) à E (trompeuse) ; le chiffre note l'information, de 1 (confirmée) à 5 (douteuse)."}),
    ...(r.agents.length ? [el("h3", {textContent: "En place"}), ...r.agents.map(a => el("p", {className: a.danger ? "mal" : "", textContent: `${a.nom}, ${a.ou}${a.danger ? " : en danger, quelqu'un doit y aller" : ""}.`}))] : []),
    el("h3", {textContent: "Au dossier"}), ...(r.notes.length ? [] : [el("p", {className: "doux", textContent: "Rien. Vous savez ce que tout le monde sait."})]),
    ...r.notes.map(n => el("div", {className: "prop plat"}, el("b", {textContent: `${n.domaine} : ${n.texte}`}), cote(n), el("span", {className: n.juge === false || n.surete === "contredit" ? "mal" : "", textContent: [verdict(n), n.doute ? "Votre officier en doute." : "", n.secrete ? "On vous l'a confié." : ""].filter(Boolean).join(" ")}),
      n.acheteurs.length ? el("details", {}, el("summary", {textContent: `Vendre (${n.acheteurs.length})`}), ...n.acheteurs.map(a => el("div", {className: "ligne"}, el("span", {style: "flex:1"}, `${majuscule(a.nom)} : ${a.credits} crédits${a.influence ? `, ${a.influence} d'influence (${a.faction})` : ""}`, a.fuite ? el("span", {className: "mal", textContent: ". Ce serait une fuite."}) : ""), bouton("Vendre", () => taper(`renseignement vendre ${n.id} ${a.n}`))))) : null)),
    ...(etat.mission ? [] : [el("h3", {textContent: "À vendre dans ce port"}), ...(r.marche.length ? [] : [el("p", {className: "doux", textContent: "Rien ce mois-ci."})]),
      ...r.marche.map(x => el("div", {className: "prop plat"}, el("b", {textContent: `${x.domaine} : ${x.texte}`}), cote(x), el("div", {className: "ligne"}, bouton(`Acheter, ${x.prix}`, () => taper("renseignement acheter " + x.n), {disabled: !x.possible}))))]),
    ...(r.sources.length ? [el("h3", {textContent: "Sources éprouvées"}), ...r.sources.map(x => el("p", {className: "doux", textContent: `${majuscule(x.nom)} [${x.lettre}] : ${x.juste} fois juste, ${x.faux} fois faux.`}))] : [])];
}
