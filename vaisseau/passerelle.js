"use strict";
/* Commander : le vivier du port, ce que l'on fait pour chacun ou contre, le grade, et qui relaie les ordres. */
const vouloir = {metier: "", renvoi: null, peine: "blame", quoi: "spatial"};
const commander = (faire, plus = {}) => demander({type: "commander", faire, ...plus});
const refairePanneau = () => { vus.delete("panneau"); afficher(); };
const enCredits = n => `${n.toLocaleString("fr")} crédits`;

function panneauVivier() {
  const p = etat.passerelle, tous = p.vivier || [], metiers = [...new Set(tous.map(x => x.specialite))].sort(), garde = tous.filter(x => !vouloir.metier || x.specialite === vouloir.metier);
  return [el("h2", {textContent: `Recruter, ${etat.lieu}`}), el("p", {textContent: `${p.engagements} engagement${p.engagements > 1 ? "s" : ""} encore possible${p.engagements > 1 ? "s" : ""} pendant cette escale. ${enCredits(etat.credits)}, ${p.influence} d'influence (${p.grades.aupres}).`}),
    el("div", {className: "ligne"}, liste(vouloir.metier, {"": "Tous les métiers", ...Object.fromEntries(metiers.map(m => [m, dire(m)]))}, v => { vouloir.metier = v; refairePanneau(); }, "Métier")),
    ...(garde.length ? garde.map(candidat) : [el("p", {className: "doux", textContent: "Personne ne cherche de bord ici pour le moment."})])];
}
function candidat(x) {
  const p = etat.passerelle, cout = [x.prix.influence && `${x.prix.influence} d'influence`, x.prix.credits && enCredits(x.prix.credits)].filter(Boolean).join(" et ") || "sans frais", plein = p.engagements < 1, poste = Object.keys(x.postes).length ? el("select", {"aria-label": "Poste"}, el("option", {value: "", textContent: "sans poste"}), Object.entries(x.postes).map(([k, t]) => el("option", {value: k, textContent: t}))) : null;
  return el("div", {className: "prop plat"}, el("b", {textContent: `${x.nom}, ${x.age} ans`}), el("span", {textContent: `${majuscule(dire(x.specialite))}, ${x.grade}. ${x.appreciation}.`}), el("span", {className: "doux", textContent: x.formations.map(t => t + ".").join(" ")}),
    el("div", {className: "ligne"}, poste, bouton(`Engager, ${cout}`, () => commander("engager", {id: x.id, poste: poste?.value}), {disabled: plein || x.prix.influence > p.influence || x.prix.credits > etat.credits}),
      x.prix.influence ? bouton(`Ou ${enCredits(x.prix.sans_influence)}`, () => commander("engager", {id: x.id, poste: poste?.value, payer: "credits"}), {disabled: plein || x.prix.sans_influence > etat.credits}) : null));
}

function gerer(g) {   // dans le dossier de quelqu'un
  const x = g.gestion, p = etat.passerelle, malade = g.repos > 0; if (!x) return [];
  const offres = {...p.entrainements}; if (g.dossier.formations.includes("Vol spatial")) delete offres.spatial; const quoi = offres[vouloir.quoi] ? vouloir.quoi : Object.keys(offres)[0];
  const r = [el("h3", {textContent: "Le former"})];
  if (x.entraine) r.push(el("div", {className: "ligne"}, el("span", {style: "flex:1", textContent: `${x.entraine.nom}, encore ${x.entraine.reste} jour${x.entraine.reste > 1 ? "s" : ""}.`}), bouton("Arrêter", () => commander("cesser", {nom: g.nom}))));
  else r.push(el("div", {className: "ligne"}, liste(quoi, offres, v => { vouloir.quoi = v; refairePanneau(); }, "Entraînement"), bouton("Entraîner", () => commander("entrainer", {nom: g.nom, quoi}), {disabled: malade || p.inscrits >= p.places}), el("span", {className: "doux", textContent: `${p.inscrits} sur ${p.places} places`})));
  const postes = Object.entries(x.postes);
  if (postes.length) r.push(el("h3", {textContent: "Lui confier un poste"}), el("div", {className: "ligne"}, ...postes.map(([k, t]) => bouton(t, () => commander("nommer", {nom: g.nom, poste: k})))));
  const s = x.esprit;
  r.push(el("h3", {textContent: "Comment va cette personne"}), ...(s.allure || s.remarques.length ? [s.allure, ...s.remarques].filter(Boolean).map(t => el("p", {textContent: majuscule(t) + "."})) : [el("p", {className: "doux", textContent: "Personne n'a rien remarqué. Cela ne prouve rien."})]),
    s.avis ? el("p", {textContent: s.avis}) : null, el("div", {className: "ligne"}, bouton("L'envoyer parler au médecin", () => commander("ecouter", {nom: g.nom})), bouton(s.suivi ? "Arrêter le suivi" : "Faire suivre par le médecin", () => commander("suivre", {nom: g.nom})), bouton(s.menage ? "Reprendre à plein temps" : "Passer à mi-service", () => commander("menager", {nom: g.nom}))));
  r.push(el("h3", {textContent: "Discipline"}), ...(x.manquements.length ? x.manquements.map(t => el("p", {className: "mal", textContent: t + "."})) : [el("p", {className: "doux", textContent: "Rien à lui reprocher. Une peine sans motif choque tout le bord."})]),
    el("div", {className: "ligne"}, liste(vouloir.peine, p.peines, v => { vouloir.peine = v; refairePanneau(); }, "Peine"), bouton("Punir", () => commander("punir", {nom: g.nom, peine: vouloir.peine}))),
    el("p", {className: "doux", textContent: p.peines[vouloir.peine].texte}));
  if (x.renvoi) r.push(el("div", {className: "ligne"}, bouton(vouloir.renvoi === g.nom ? "Confirmer le départ" : "Renvoyer", () => { if (vouloir.renvoi === g.nom) { vouloir.renvoi = null; commander("renvoyer", {nom: g.nom}); } else { vouloir.renvoi = g.nom; refairePanneau(); } }, {className: vouloir.renvoi === g.nom ? "fort" : "", disabled: x.renvoi.influence > p.influence}),
    el("span", {className: x.renvoi.influence > p.influence ? "mal" : "doux", textContent: `${x.renvoi.influence} d'influence et ${enCredits(x.renvoi.credits)}`})));
  return r;
}

function carriere() {   // dans l'onglet Commandement
  const p = etat.passerelle, g = p.grades, relais = p.domaines.filter(d => d.officier || d.sous_officier);
  return [...(p.manquements.length ? [el("h3", {textContent: "À punir, ou à laisser passer"}), ...p.manquements.map(m => el("div", {className: "ligne"}, el("span", {className: "mal", style: "flex:1", textContent: `Jour ${m.jour} : ${m.texte}.`}), bouton("Dossier", () => choisir(m.nom))))] : []),
    el("h3", {textContent: "Votre carrière"}), el("p", {textContent: `${g.grade}. Réputation (${g.aupres}) : ${g.reputation}. Missions d'éclat : ${g.eclats}.` + (p.masque ? " L'ONU vous croit encore des siens." : "")}),
    ...(g.suivant ? [el("p", {textContent: `Pour devenir ${g.suivant.toLowerCase()} : ${g.manque.join(" ; ")}.`}), g.debloque.length ? el("p", {className: "doux", textContent: `Ce grade ouvre : ${g.debloque.join(", ")}.`}) : null] : []),
    el("h3", {textContent: "Messages des proches"}), el("div", {className: "ligne"}, ...Object.entries(p.courriers).map(([k, t]) => bouton(majuscule(t), () => commander("courrier", {combien: k}), {className: k === p.courrier ? "fort" : ""}))), el("p", {className: "doux", textContent: "Ils soutiennent l'équipage en route, surtout près de la Terre, et prennent un peu de temps de travail."}),
    el("h3", {textContent: "Qui relaie vos ordres"}), ...(relais.length ? relais.map(d => el("p", {textContent: `${d.nom} : ${[d.officier, d.sous_officier].filter(Boolean).join(", avec ")}. ${majuscule(d.effet)}.`})) : []), relais.length < p.domaines.length ? el("p", {className: "doux", textContent: "Ailleurs, vous donnez les ordres vous-même. Un poste se confie depuis le dossier de quelqu'un, quand votre grade l'ouvre."}) : null];
}
