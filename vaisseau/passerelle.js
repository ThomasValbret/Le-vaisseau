"use strict";
/* Commander : le vivier du port, ce que l'on fait pour chacun ou contre, le grade, et qui relaie les ordres. */
const vouloir = {metier: "", renvoi: null, peine: "blame", quoi: "spatial", sentence: "fers", specialite: "machines"};
const commander = (faire, plus = {}) => demander({type: "commander", faire, ...plus});
const refairePanneau = () => { vus.delete("panneau"); afficher(); };
const enCredits = n => `${n.toLocaleString("fr")} crédits`;

function panneauVivier() {
  const p = etat.passerelle, tous = p.vivier || [], metiers = [...new Set(tous.map(x => x.specialite))].sort(), garde = tous.filter(x => !vouloir.metier || x.specialite === vouloir.metier);
  return [el("h2", {textContent: `Recruter, ${etat.lieu}`}), el("p", {textContent: `${p.engagements} engagement${p.engagements > 1 ? "s" : ""} encore possible${p.engagements > 1 ? "s" : ""} pendant cette escale. ${enCredits(etat.credits)}, ${p.influence} d'influence (${p.grades.aupres}).`}),
    el("div", {className: "ligne"}, liste(vouloir.metier, {"": "Tous les métiers", ...Object.fromEntries(metiers.map(m => [m, dire(m)]))}, v => { vouloir.metier = v; refairePanneau(); }, "Métier")),
    ...attendus(p), el("h3", {textContent: "Le vivier du port"}),
    ...(garde.length ? garde.map(candidat) : [el("p", {className: "doux", textContent: "Personne ne cherche de bord ici pour le moment."})])];
}
function candidat(x) {
  const p = etat.passerelle, cout = [x.prix.influence && `${x.prix.influence} d'influence`, x.prix.credits && enCredits(x.prix.credits)].filter(Boolean).join(" et ") || "sans frais", plein = p.engagements < 1, poste = Object.keys(x.postes).length ? el("select", {"aria-label": "Poste"}, el("option", {value: "", textContent: "sans poste"}), Object.entries(x.postes).map(([k, t]) => el("option", {value: k, textContent: t}))) : null;
  return el("div", {className: "prop plat"}, el("b", {textContent: `${x.nom}, ${x.age} ans`}), el("span", {textContent: `${majuscule(dire(x.specialite))}, ${x.grade}. ${x.appreciation}.`}), el("span", {className: "doux", textContent: x.formations.map(t => t + ".").join(" ")}),
    el("div", {className: "ligne"}, poste, bouton(`Engager, ${cout}`, () => commander("engager", {id: x.id, poste: poste?.value}), {disabled: plein || x.prix.influence > p.influence || x.prix.credits > etat.credits}),
      x.prix.influence ? bouton(`Ou ${enCredits(x.prix.sans_influence)}`, () => commander("engager", {id: x.id, poste: poste?.value, payer: "credits"}), {disabled: plein || x.prix.sans_influence > etat.credits}) : null));
}

function attendus(p) {   // les rendez-vous, et ceux que l'on fait chercher
  const x = p.effectifs, metiers = Object.fromEntries(p.metiers.map(m => [m, dire(m)]));
  return [el("h3", {textContent: "Rendez-vous"}), ...(x.rendezvous.length ? x.rendezvous.map(rendezvous) : [el("p", {className: "doux", textContent: "Personne ne vous attend."})]),
    el("div", {className: "ligne"}, liste(vouloir.specialite, metiers, v => { vouloir.specialite = v; refairePanneau(); }, "Spécialité cherchée"), bouton(`Faire chercher, ${x.demande} d'influence`, () => commander("demander", {specialite: vouloir.specialite}), {disabled: x.demande > p.influence}))];
}
function rendezvous(r) {
  const p = etat.passerelle, quand = `${r.lieu}, du jour ${r.du} au jour ${r.au}`;
  if (!r.vu) return el("div", {className: "prop plat"}, el("b", {textContent: quand}), el("span", {textContent: `${majuscule(dire(r.specialite))}, ${r.motif}.`}), el("div", {className: "ligne"}, r.ici ? bouton("Y aller", () => commander("rencontrer", {id: r.id})) : el("span", {className: "doux", textContent: "Pas ici, ou pas aujourd'hui."})));
  const cout = [r.prix.influence && `${r.prix.influence} d'influence`, r.prix.credits && enCredits(r.prix.credits)].filter(Boolean).join(" et ") || "sans frais";
  return el("div", {className: "prop plat"}, el("b", {textContent: `${r.nom}, ${r.age} ans`}), el("span", {textContent: `${majuscule(dire(r.specialite))}, ${r.grade}. ${r.appreciation}. ${majuscule(r.motif)}.`}), el("span", {className: "doux", textContent: r.formations.map(t => t + ".").join(" ")}), el("span", {className: "doux", textContent: quand}),
    el("div", {className: "ligne"}, bouton(`Engager, ${cout}`, () => commander("signer", {id: r.id}), {disabled: !r.ici || r.prix.influence > p.influence || r.prix.credits > etat.credits})));
}

/* Un geste grave se confirme : le premier appui prévient, le second agit. */
function grave(cle, texte, sur, faire, plus = {}) {
  const pret = vouloir.renvoi === cle;
  return bouton(pret ? sur : texte, () => { if (pret) { vouloir.renvoi = null; faire(); } else { vouloir.renvoi = cle; refairePanneau(); } }, {className: pret ? "fort" : "", ...plus});
}
function ecarter(g, x, p) {   // le faire partir sans se montrer, le faire juger, ou le juger
  const s = p.effectifs.sentences, r = [];
  if (x.mutation !== null) r.push(el("div", {className: "ligne"}, grave("mutation " + g.nom, "Faire muter", "Confirmer la mutation", () => commander("muter", {nom: g.nom}), {disabled: x.mutation > p.influence}), el("span", {className: "doux", textContent: `${x.mutation} d'influence. L'ordre ne portera pas votre nom, mais quelqu'un saura.`})));
  if (x.tribunal) r.push(el("div", {className: "ligne"}, grave("tribunal " + g.nom, "Saisir le tribunal militaire", "Confirmer les poursuites", () => commander("poursuivre", {nom: g.nom}), {disabled: p.influence < 1}), el("span", {className: "doux", textContent: "1 d'influence. Il faudra être à l'audience, et l'accusé parlera aussi."})));
  r.push(el("h3", {textContent: "La loi du bord"}), el("div", {className: "ligne"}, liste(vouloir.sentence, s, v => { vouloir.sentence = v; refairePanneau(); }, "Sentence"),
    grave("seul " + g.nom + vouloir.sentence, "Juger seul", "Confirmer la sentence", () => commander("juger", {nom: g.nom, sentence: vouloir.sentence})), grave("vote " + g.nom + vouloir.sentence, "Faire voter le bord", "Confirmer le vote", () => commander("juger", {nom: g.nom, sentence: vouloir.sentence, vote: true}), {disabled: !x.motif})),
    el("p", {className: p.effectifs.drapeau ? "mal" : "doux", textContent: s[vouloir.sentence].texte + (p.effectifs.drapeau ? " Sous les drapeaux, vous n'en avez pas le droit, et le bord a des yeux." : "")}));
  return r;
}
function effectif(p) {   // dans l'onglet Commandement
  const x = p.effectifs, quai = !etat.mission, r = [el("h3", {textContent: "Effectif"})];
  r.push(el("p", {textContent: x.drapeau ? `${x.personnes} à bord. Au moins ${x.minimum}, au plus ${x.maximum}. ${p.service.femmes} femmes et ${p.service.hommes} hommes sous vos ordres.` : `${x.personnes} à bord. Aucun drapeau ne vous impose de plafond.`}));
  if (quai && x.personnes < x.minimum && x.drapeau) r.push(el("div", {className: "ligne"}, el("span", {className: "mal", style: "flex:1", textContent: "On ne vous laissera pas partir ainsi."}), bouton("Prendre ceux que le port désigne", () => commander("completer"))));
  if (x.surnombre) r.push(el("p", {className: "mal", textContent: `${x.surnombre} de trop. ` + (x.decouvert ? "Le port le sait." : `Personne ne le sait encore. Risque au prochain contrôle : ${x.risque}.`)}), el("div", {className: "ligne"}, bouton(`Dérogation d'un an, ${x.derogation} d'influence`, () => commander("derogation")), quai && x.decouvert ? grave("delester", "Laisser le port les débarquer", "Confirmer", () => commander("delester")) : null));
  for (const d of x.departs) r.push(el("div", {className: "ligne"}, el("span", {style: "flex:1 1 100%", textContent: `${d.nom} ${d.raison}, jour ${d.jour}.`}), ...(d.retenir ? [bouton(`Prime, ${enCredits(d.prime)}`, () => commander("retenir", {nom: d.nom, moyen: "prime"}), {disabled: d.prime > etat.credits}), x.drapeau ? grave("ordre " + d.nom, `Retenir sur ordre, ${d.ordre} d'influence`, "Confirmer l'ordre", () => commander("retenir", {nom: d.nom, moyen: "ordre"})) : null] : [])));
  for (const v of x.rendezvous) if (!v.vu) r.push(el("p", {textContent: `Rendez-vous : ${v.lieu}, du jour ${v.du} au jour ${v.au}, ${dire(v.specialite)}.`}));
  for (const a of x.proces) r.push(el("div", {className: "ligne"}, el("span", {style: "flex:1 1 100%", textContent: `Cour militaire (${a.lieu}), du jour ${a.du} au jour ${a.au} : ${a.texte}.`}), a.ici ? bouton("Aller à l'audience", () => commander("audience", {nom: a.nom})) : null));
  return r;
}

function services(p) {   // quarts, repos, loisirs : ce que chacun donne, et ce que l'on peut y faire
  const v = p.service, r = [el("h3", {textContent: "Quarts, repos et loisirs"}), el("p", {textContent: v.place})], h = n => `${String(n).replace(".", ",")} h`;
  for (const s of v.services) {
    const lignes = [`${s.noms.length > 1 ? s.noms.length + " personnes" : s.noms[0]}, en ${s.quart}. Par jour : ${h(s.heures)} de service, ${h(s.sommeil)} de sommeil, ${h(s.loisirs)} à soi.`];
    if (s.chef) lignes.push(`${s.chef} répartit le travail.`);
    r.push(el("div", {className: "prop plat"}, el("b", {textContent: majuscule(dire(s.service))}), el("span", {textContent: lignes.join(" ")}), s.manque ? el("span", {className: "mal", textContent: "Il manque des bras."}) : null, s.vide ? el("span", {className: "mal", textContent: s.vide}) : null,
      el("div", {className: "ligne"}, liste(s.consigne, v.consignes, x => commander("consigne", {service: s.service, consigne: x}), "Consigne"), s.avec_vous ? bouton("Remonter à la passerelle", () => commander("passerelle")) : bouton("Aller y travailler", () => commander("rejoindre", {service: s.service})))));
  }
  r.push(el("div", {className: "ligne"}, el("span", {textContent: "Couchages"}), liste(v.dortoir, v.dortoirs, x => commander("dortoirs", {dortoirs: x}), "Couchages"), etat.mission ? bouton("Un jour de relâche", () => commander("relache"), {disabled: !v.relache}) : null));
  return r;
}

function gerer(g) {   // dans le dossier de quelqu'un
  const x = g.gestion, p = etat.passerelle, malade = g.repos > 0; if (!x) return [];
  const offres = {...p.entrainements}; if (g.dossier.formations.includes("Vol spatial")) delete offres.spatial; const quoi = offres[vouloir.quoi] ? vouloir.quoi : Object.keys(offres)[0];
  const r = [el("h3", {textContent: "Le former"})];
  if (x.entraine) r.push(el("div", {className: "ligne"}, el("span", {style: "flex:1", textContent: `${x.entraine.nom}, encore ${x.entraine.reste} jour${x.entraine.reste > 1 ? "s" : ""}.`}), bouton("Arrêter", () => commander("cesser", {nom: g.nom}))));
  else r.push(el("div", {className: "ligne"}, liste(quoi, offres, v => { vouloir.quoi = v; refairePanneau(); }, "Entraînement"), bouton("Entraîner", () => commander("entrainer", {nom: g.nom, quoi}), {disabled: malade || p.inscrits >= p.places}), el("span", {className: "doux", textContent: `${p.inscrits} sur ${p.places} places`})));
  if (x.pretable) { const m = Object.fromEntries(p.metiers.filter(k => k !== g.specialite).map(k => [k, dire(k)])), vers = x.prete || (m[vouloir.vers] ? vouloir.vers : Object.keys(m)[0]);
    r.push(el("h3", {textContent: "Où travaille cette personne"}), el("div", {className: "ligne"}, x.prete ? el("span", {style: "flex:1", textContent: `Prêt : ${dire(x.prete)}.`}) : liste(vers, m, v => { vouloir.vers = v; refairePanneau(); }, "Service"),
      x.prete ? bouton("Faire revenir", () => commander("preter", {nom: g.nom, service: null})) : bouton("L'y envoyer", () => commander("preter", {nom: g.nom, service: vers})))); }
  const postes = Object.entries(x.postes);
  if (postes.length) r.push(el("h3", {textContent: "Lui confier un poste"}), el("div", {className: "ligne"}, ...postes.map(([k, t]) => bouton(t, () => commander("nommer", {nom: g.nom, poste: k})))));
  const s = x.esprit;
  if (x.histoire.length) r.push(el("h3", {textContent: "Son histoire"}), ...x.histoire.map(t => el("p", {textContent: t})));
  r.push(el("h3", {textContent: "Comment va cette personne"}), ...(s.allure || s.remarques.length ? [s.allure, ...s.remarques].filter(Boolean).map(t => el("p", {textContent: majuscule(t) + "."})) : [el("p", {className: "doux", textContent: "Personne n'a rien remarqué. Cela ne prouve rien."})]),
    s.avis ? el("p", {textContent: s.avis}) : null, el("div", {className: "ligne"}, bouton("L'envoyer parler au médecin", () => commander("ecouter", {nom: g.nom})), bouton(s.suivi ? "Arrêter le suivi" : "Faire suivre par le médecin", () => commander("suivre", {nom: g.nom})), bouton(s.menage ? "Reprendre à plein temps" : "Passer à mi-service", () => commander("menager", {nom: g.nom}))));
  r.push(el("h3", {textContent: "Discipline"}), ...(x.manquements.length ? x.manquements.map(t => el("p", {className: "mal", textContent: t + "."})) : [el("p", {className: "doux", textContent: "Rien à lui reprocher. Une peine sans motif choque tout le bord."})]),
    el("div", {className: "ligne"}, liste(vouloir.peine, p.peines, v => { vouloir.peine = v; refairePanneau(); }, "Peine"), bouton("Punir", () => commander("punir", {nom: g.nom, peine: vouloir.peine}))),
    el("p", {className: "doux", textContent: p.peines[vouloir.peine].texte}));
  if (x.renvoi) r.push(el("div", {className: "ligne"}, bouton(vouloir.renvoi === g.nom ? "Confirmer le départ" : "Renvoyer", () => { if (vouloir.renvoi === g.nom) { vouloir.renvoi = null; commander("renvoyer", {nom: g.nom}); } else { vouloir.renvoi = g.nom; refairePanneau(); } }, {className: vouloir.renvoi === g.nom ? "fort" : "", disabled: x.renvoi.influence > p.influence}),
    el("span", {className: x.renvoi.influence > p.influence ? "mal" : "doux", textContent: `${x.renvoi.influence} d'influence et ${enCredits(x.renvoi.credits)}. Vous l'assumez devant tous.`})));
  r.push(...ecarter(g, x, p));
  return r;
}

function carriere() {   // dans l'onglet Commandement
  const p = etat.passerelle, g = p.grades, relais = p.domaines.filter(d => d.officier || d.sous_officier);
  return [...(p.manquements.length ? [el("h3", {textContent: "À punir, ou à laisser passer"}), ...p.manquements.map(m => el("div", {className: "ligne"}, el("span", {className: "mal", style: "flex:1", textContent: `Jour ${m.jour} : ${m.texte}.`}), bouton("Dossier", () => choisir(m.nom))))] : []),
    ...effectif(p), ...services(p), el("h3", {textContent: "Votre carrière"}), el("p", {textContent: `${g.grade}. Réputation (${g.aupres}) : ${g.reputation}. Missions d'éclat : ${g.eclats}.` + (p.masque ? " L'ONU vous croit encore des siens." : "")}),
    ...(g.suivant ? [el("p", {textContent: `Pour devenir ${g.suivant.toLowerCase()} : ${g.manque.join(" ; ")}.`}), g.debloque.length ? el("p", {className: "doux", textContent: `Ce grade ouvre : ${g.debloque.join(", ")}.`}) : null] : []),
    ...p.passes.demandes.length ? [el("h3", {textContent: "On demande à vous parler"}), ...p.passes.demandes.map(d => el("div", {className: "prop plat"}, el("b", {textContent: d.nom}), el("span", {textContent: `« ${d.texte} »`}), el("div", {className: "ligne"}, bouton(d.oui, () => commander("repondre", {nom: d.nom, cle: d.cle, oui: true})), bouton("Refuser", () => commander("repondre", {nom: d.nom, cle: d.cle, oui: false})))))] : [],
    ...p.passes.promesses.length ? [el("h3", {textContent: "Vos promesses"}), ...p.passes.promesses.map(t => el("p", {textContent: t + "."}))] : [],
    el("h3", {textContent: "Votre porte"}), el("div", {className: "ligne"}, ...Object.entries(p.passes.portes).map(([k, t]) => bouton({ouverte: "Ouverte", second: "Le second filtre", fermee: "Fermée"}[k], () => commander("porte", {comment: k}), {className: k === p.passes.porte ? "fort" : "", title: t}))), el("p", {className: "doux", textContent: majuscule(p.passes.portes[p.passes.porte]) + "."}),
    el("h3", {textContent: "Messages des proches"}), el("div", {className: "ligne"}, ...Object.entries(p.courriers).map(([k, t]) => bouton(majuscule(t), () => commander("courrier", {combien: k}), {className: k === p.courrier ? "fort" : ""}))), el("p", {className: "doux", textContent: "Ils soutiennent l'équipage en route, surtout près de la Terre, et prennent un peu de temps de travail."}),
    el("h3", {textContent: "Qui relaie vos ordres"}), ...(relais.length ? relais.map(d => el("p", {textContent: `${d.nom} : ${[d.officier, d.sous_officier].filter(Boolean).join(", avec ")}. ${majuscule(d.effet)}.`})) : []), relais.length < p.domaines.length ? el("p", {className: "doux", textContent: "Ailleurs, vous donnez les ordres vous-même. Un poste se confie depuis le dossier de quelqu'un, quand votre grade l'ouvre."}) : null];
}
