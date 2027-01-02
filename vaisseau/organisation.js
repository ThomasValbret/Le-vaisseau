"use strict";
/* Aucune horloge dans le navigateur. Les cartes relisent les consignes datées
   du capitaine et les observations que le contrôleur lui restitue. */
const Organisation = (() => {
  const suivi = ["formation", "exercice", "visites"];
  const titre = texte => el("h3", {textContent: texte});
  const aide = texte => el("p", {className:"doux", textContent:texte});
  const rubrique = (texte, ...contenu) => el("details", {className:"detail-bord"}, el("summary", {textContent:texte}), contenu);
  const horaires = {matin:"Matin", soir:"Soir", nuit:"Nuit", permanent:"24 h / 24"};
  const hh = m => heure((m + 1440) % 1440);
  const plage = x => hh(x.minute) + " – " + hh(x.minute + x.duree) + (x.minute + x.duree >= 1440 ? " (+1 j)" : "");
  const cleQuart = m => ["matin", "soir", "nuit"][Math.floor(((m + 1080) % 1440) / 480)];
  const heureChamp = m => hh(m).replace(" h ", ":");
  function champ(texte, contenu) {
    return el("label", {}, el("span", {textContent:texte}), contenu);
  }
  function select(nom, items, valeur) {
    return el("select", {"aria-label":nom}, items.map(([k,t]) => el("option", {value:k, textContent:t, selected:k === valeur})));
  }
  function personnes(nom, initial, filtre = () => true) {
    return select(nom, etat.gens.filter(filtre).map(g => [g.nom, g.nom + " · " + dire(g.specialite)]), initial);
  }
  const action = (texte, fn, options = {}) => bouton(texte, fn, {className:"fort", ...options});
  const nomTache = x => x.medecin ? "Examen médical" : etat.taches[x.tache] || x.tache;
  function observation(x) {
    const g = personne(x.nom);
    return !g || g.vu ? "Activité non confirmée" : "En vue · " + g.fait;
  }
  function inscrits(x) {
    const date = "J" + (1 + Math.floor(x.date / 86400)) + " à " + hh(Math.floor(x.date / 60));
    const ligne = el("div", {className:"inscrit"}, el("div", {}, el("b", {textContent:x.nom}),
      " · " + nomTache(x), el("small", {textContent:plage(x) + " · " + x.etat + " · " + x.canal + " · " + date}),
      x.en_plage && el("small", {textContent:observation(x)})));
    if (x.etat === "Reçu") ligne.append(bouton("Retirer", () => homme("retirer_creneau", x.nom, {id:x.id}),
      {"aria-label":"Retirer " + x.nom + " · " + nomTache(x) + " · " + hh(x.minute)}));
    return ligne;
  }

  function horaire(g) {
    const o = etat.organisation;
    if (!o) return [];
    const liste = o.planning.filter(x => x.nom === g.nom);
    const h = o.heures[g.nom], depart = o.roulement[g.quart] ?? ({veille:1080, midi:720})[g.quart];
    const repos = depart == null ? "Lever non confirmé" :
      "Lever " + hh(depart) + " · service " + hh(depart + 30) + " – " + hh(depart + 60 + h * 60) + " avec pause";
    // La journée civile inclut la fin du quart de nuit commencé la veille.
    const minutes = liste.reduce((s,x) => {
      if (x.etat !== "Reçu") return s;
      if (x.jour == null) return s + x.duree;
      const debut = (x.jour - etat.jour) * 1440 + x.minute;
      return s + Math.max(0, Math.min(debut + x.duree, 1440) - Math.max(0, debut));
    }, 0);
    return [titre("Heures de service"), el("p", {textContent:"Horaire de base · " + h + " h · " + repos}),
      minutes > 0 && el("p", {className:minutes > h * 60 ? "mal" : "doux", textContent:
        "Créneaux confirmés aujourd’hui · " + heure(minutes) + (minutes > h * 60 ? " · au-delà de l’horaire de base" : "")}),
      ...liste.map(x => el("p", {textContent:(x.jour == null ? "Chaque jour" : "J" + x.jour) +
        " · " + plage(x) + " · " + nomTache(x) + " · " + x.etat})),
      bouton("Modifier dans Travail et corvées", () => ouvrirOnglet("travail"))];
  }

  // Les trois lignes sont indépendantes. La couleur confirme la consigne,
  // jamais la présence physique ou la fin du geste.
  const ouverts = new Set(["machines"]);
  function groupe(service, taches, planning) {
    const lignes = Object.entries(etat.organisation.roulement).map(([k, minute]) => {
      const liste = planning.filter(x => x.jour == null && cleQuart(x.minute) === k && taches.includes(x.tache));
      const recu = liste.some(x => x.etat === "Reçu");
      const nom = horaires[k] + " · " + dire(service);
      const ligne = el("section", {className:"quart-bord " + (recu ? "pourvu" : "vacant")},
        el("div", {className:"entete-quart"}, el("b", {textContent:horaires[k]}),
          el("span", {textContent:hh(minute) + " – " + hh(minute + 480)}),
          el("em", {textContent:recu ? "✓ Attribué" : liste.length ? "En route" : "À pourvoir"})),
        liste.map(inscrits));
      const qui = personnes("Personnel · " + nom, null);
      qui.prepend(el("option", {value:"", textContent:"Affecter…", selected:true}));
      const quoi = select("Occupation · " + nom, taches.map(t => [t, etat.taches[t]]));
      const duree = el("input", {type:"number", min:1, max:480, value:480, "aria-label":"Durée en minutes · " + nom});
      const envoyer = action("Affecter", () => {
        if (!qui.value || !duree.reportValidity() || !duree.value) return;
        homme("planifier", null, {noms:[qui.value], minute, duree:+duree.value, jour:null, tache:quoi.value});
      }, {disabled:true, "aria-label":"Affecter · " + nom});
      qui.onchange = () => { envoyer.disabled = !qui.value; };
      const detail = aide(etat.organisation.services[quoi.value].geste);
      quoi.onchange = () => { detail.textContent = etat.organisation.services[quoi.value].geste; };
      const champs = el("div", {className:"saisie-quart"}, champ("Personnel", qui), champ("Occupation", quoi),
        champ("Minutes", duree), envoyer);
      ligne.append(liste.length ? rubrique("Ajouter une personne", champs, detail) : champs);
      if (!liste.length) ligne.append(detail);
      return ligne;
    });
    const n = lignes.filter(x => x.classList.contains("pourvu")).length;
    const groupe = el("details", {className:"service-bord" + (n === lignes.length ? " complet" : ""), open:ouverts.has(service)},
      el("summary", {}, el("strong", {textContent:premiere(dire(service))}),
        el("span", {textContent:n + " / " + lignes.length + " quarts"})), lignes);
    groupe.ontoggle = () => {
      if (groupe.isConnected) groupe.open ? ouverts.add(service) : ouverts.delete(service);
    };
    return groupe;
  }

  function programmer(sante) {
    const o = etat.organisation;
    const offres = Object.entries(etat.taches).filter(([k]) => sante ? suivi.includes(k) : !suivi.includes(k));
    if (sante && etat.taches.visites) offres.push(["examen", "Examen médical individuel"]);
    const quoi = select("Activité à programmer", offres, sante ? "exercice" : "menage");
    const debut = el("input", {type:"time", lang:"fr", value:heureChamp(etat.minute + 15), required:true});
    const duree = el("input", {type:"number", min:1, max:1440, value:60, required:true});
    const jour = select("Jour de l’activité", [[0,"Aujourd’hui"], [1,"Demain"]], etat.minute + 15 >= 1440 ? 1 : 0);
    const soignant = personnes("Médecin", null, g => g.specialite === "medecine");
    const med = champ("Médecin", soignant);
    const personnesGroupe = etat.gens.map(g => champ(g.nom, el("input", {type:"checkbox", value:g.nom})));
    const legend = el("legend");
    const groupe = el("fieldset", {className:"participants"}, legend, personnesGroupe);
    const geste = aide("");
    const actualiser = () => {
      const examen = quoi.value === "examen";
      med.hidden = !examen;
      legend.textContent = examen ? "Patient" : "Participants";
      geste.textContent = examen ? "Un patient par visite. Prévoyez le trajet et dix minutes ensemble à l’infirmerie. Le dossier reste confidentiel." :
        premiere(o.services[quoi.value].geste) + ".";
      for (const p of groupe.querySelectorAll("input")) {
        p.type = examen ? "radio" : "checkbox";
        p.name = "participants";
        p.disabled = examen && p.value === soignant.value;
        if (p.disabled) p.checked = false;
      }
    };
    quoi.onchange = soignant.onchange = actualiser;
    actualiser();
    const envoyer = action("Programmer", () => {
      const noms = [...groupe.querySelectorAll("input:checked:not(:disabled)")].map(p => p.value);
      if (!noms.length) { geste.textContent = "Choisissez au moins une personne."; return; }
      if (!debut.reportValidity() || !duree.reportValidity()) return;
      const [h,m] = debut.value.split(":").map(Number);
      const examen = quoi.value === "examen";
      homme("planifier", null, {noms, jour:etat.jour + Number(jour.value), minute:h*60+m, duree:+duree.value,
        tache:examen ? "visites" : quoi.value, medecin:examen ? soignant.value : null});
    });
    return el("section", {className:"planifier-bord"}, champ("Activité", quoi), geste,
      el("div", {className:"horaire-bord"}, champ("Jour", jour), champ("Début", debut), champ("Minutes", duree)),
      med, groupe, envoyer);
  }

  function agenda(sante) {
    const liste = etat.organisation.planning.filter(x => (x.jour != null || sante) && suivi.includes(x.tache) === sante);
    return [titre(sante ? "Séances et examens" : "Corvées du jour"),
      ...(liste.length ? liste.map(x => el("div", {className:"agenda-bord" + (x.en_plage ? " maintenant" : "")},
        el("small", {textContent:x.en_plage ? "Créneau en cours" : x.jour == null ? "Chaque jour" :
          x.jour > etat.jour ? "Demain" : x.jour < etat.jour || x.minute + x.duree <= etat.minute ? "Créneau passé" : "Aujourd’hui"}),
        inscrits(x), aide(etat.organisation.services[x.tache]?.geste || "")))
        : [aide("Aucune activité programmée.")]),
      programmer(sante)];
  }
  function travailDuBord() {
    const o = etat.organisation, groupes = {};
    for (const [k,v] of Object.entries(o.services)) (groupes[v.service || "autres"] ||= []).push(k);
    const voir = (id, texte) => bouton(texte, () => $(id).scrollIntoView({block:"start"}));
    return [el("div", {className:"ligne"}, voir("quarts-services", "Quarts"), voir("corvees", "Corvées"),
      voir("besoins-travail","Heures et besoins")),
      el("section", {id:"quarts-services"}, titre("Roulement quotidien"),
        aide("Le quart revient chaque jour. Le vert confirme la réception de la consigne. La présence et le travail accompli sont indiqués séparément."),
        Object.entries(groupes).map(([s,t]) => groupe(s,t,o.planning))),
      el("section", {id:"corvees"}, agenda(false)),
      el("section", {id:"besoins-travail"}, titre("Heures et besoins"), travail()),
      rubrique("Tâches de fond et horaire de base", selecteurIndividuel(fond))];
  }

  function selecteurIndividuel(f) {
    const g = personne(choisi) || etat.gens[0];
    if (!g) return aide("Aucun membre joignable.");
    const qui = personnes("Membre de l’équipage", g.nom);
    const contenu = el("div", {}, f(g));
    qui.onchange = () => {
      choisi = qui.value;
      contenu.replaceChildren(...f(personne(qui.value)));
    };
    return el("div", {}, champ("Membre de l’équipage", qui), contenu);
  }

  function medical() {
    return [...agenda(true), titre("Formations individuelles"), selecteurIndividuel(formationIndividuelle),
      titre("Infirmerie et rapports"), ...panneauMedical()];
  }

  function vie() {
    const o = etat.organisation, r = etat.repas, p = etat.passerelle, v = etat.objets.vivres;
    const servicesMess = Object.entries(o.mess).map(([k,minute]) => {
      const ouvert = !r || r.ouverts.includes(k);
      const responsables = o.planning.filter(x => x.tache === "cuisine" && x.etat === "Reçu" &&
        (x.jour == null || x.jour === etat.jour) && (minute - x.minute + 1440) % 1440 < x.duree);
      const qui = personnes("Cuisine · " + k, null);
      return el("section", {className:"quart-bord " + (responsables.length && ouvert ? "pourvu" : "vacant")},
        el("div", {className:"entete-quart"}, el("b", {textContent:premiere(k)}), hh(minute),
          bouton(ouvert ? "Fermer" : "Ouvrir", () => taper("repas " + k + (ouvert ? " non" : " oui")))),
        aide(ouvert ? v.types[v.type]?.nom || "Ration du bord" : "Service fermé"),
        responsables.map(inscrits),
        el("div", {className:"ligne"}, qui, bouton("Affecter à la cuisine", () => homme("planifier",null,
          {noms:[qui.value],minute,duree:60,jour:null,tache:"cuisine"}), {disabled:!ouvert})));
    });
    return [titre("Mess"), aide("Menu du bord · " + (v.types[v.type]?.nom || v.type) + " · " + (r?.mode || "collectif")),
      ...servicesMess, el("div", {className:"ligne"}, bouton("Service collectif", () => taper("repas collectif")),
        bouton("Paquets individuels", () => taper("repas personnel"))),
      rubrique("Menu, réserve et distribution", ...vivres(etat.objets)),
      titre("Règlement et sanctions"), ...(o.sanctions.length ? o.sanctions.map(x => el("p",
        {textContent:x.nom + " · " + x.peine + " · du jour " + x.jour + " au jour " + x.fin})) :
        [aide("Aucune sanction en cours signalée.")]),
      ...p.manquements.map(m => el("div", {className:"ligne"}, m.texte, bouton("Examiner le dossier", () => choisir(m.nom)))),
      ...services(p), ...besoins()];
  }

  function postes() {
    const p = etat.postes, o = etat.organisation;
    const occupe = Object.entries(p.occupants || {});
    const cartes = Object.entries(o.postes).map(([k,nom]) => {
      const designe = o.veille[k] || {};
      const carte = el("details", {className:"service-bord" + (designe.permanent || Object.keys(o.roulement).every(q => designe[q]) ? " complet" : "")},
        el("summary", {}, el("strong", {textContent:premiere(nom)}),
          el("span", {textContent:designe.permanent || Object.values(designe).filter(Boolean).length + " / 3"})));
      if (p.tenus) {
        const present = occupe.find(([cle,n]) => cle === k && personne(n) && !personne(n).vu)?.[1];
        carte.append(aide(present ? "Présence au pupitre · " + present : "Présence non confirmée"));
        if (!["sas","avaries","infirmerie"].includes(k)) {
          const qui = personnes("Relève · " + nom, null, g => g.nom !== etat.capitaine);
          carte.append(el("div", {className:"ligne"}, qui, bouton("Ordonner la relève",
            () => homme("relever", qui.value, {poste:k}))));
        }
      } else {
        for (const periode of ["permanent", ...Object.keys(o.roulement)]) {
          const qui = personnes(horaires[periode] + " · " + nom, designe[periode], g => g.nom !== etat.capitaine);
          qui.prepend(el("option", {value:"", textContent:"Automatique", selected:!designe[periode]}));
          const ligne = el("div", {className:"ligne choix-veille"}, champ(horaires[periode], qui),
            bouton("Appliquer", () => homme("designation", qui.value, {poste:k,periode})));
          carte.append(ligne);
        }
      }
      return carte;
    });
    return [...auxPostes(), titre("Plan d’alerte"),
      aide("La désignation sert au prochain appel. Seule l’arrivée au pupitre vaut présence. Les horaires ne libèrent aucun poste."),
      aide("Passerelle · " + etat.capitaine + " · commandement"), ...cartes];
  }

  function dateDuVol(m) {
    const eta = etat.organisation.arrivee_estimee;
    if (eta == null) return m ? "Échéance du plan · J" + (etat.jour + m.duree - m.jours) : "Départ à préparer";
    const libelle = eta > etat.instant ? "Arrivée estimée" : "Estimation à réévaluer";
    const jour = 1 + Math.floor(eta / 86400);
    return libelle + " · J" + jour + " à " + hh(Math.floor(eta / 60)) + " " + String(eta % 60).padStart(2, "0") + " s";
  }

  function passerelle() {
    const m = etat.mission, b = etat.bord3d, o = m || etat.port.attend;
    if (!o) return [titre("Passerelle"), aide("Aucun plan de vol en cours."), ...reperesCommandement(),
      bouton("Rapports reçus", () => ouvrirOnglet("rapports"))];
    const alertes = [...(b?.alertes || []), ...(etat.port?.obstacles || [])];
    return [el("section", {className:"briefing"}, titre(o.titre),
      el("p", {textContent:(m ? m.de : etat.lieu) + " → " + o.vers}),
      el("p", {textContent:m?.phase || "À quai"}), el("b", {textContent:dateDuVol(m)})),
      el("div", {className:"ligne"}, action(m ? "Piloter" : "Préparer le départ", () => ouvrirOnglet("port")),
        bouton("Postes de combat", () => ouvrirOnglet("postes"))),
      titre("Nouvelles prioritaires"), ...(alertes.length ? alertes.map(t => el("p", {className:"mal", textContent:t})) :
        [aide("Aucune alerte reçue.")]), ...reperesCommandement(),
      titre("État du vaisseau"), aide(b?.rapport_machines?.rapport || "Aucun compte rendu des machines reçu."),
      aide(etat.gravite || "Pesanteur non mesurée"), titre("Plan de vol"), aide(m?.vol || o.ordre || "À établir"),
      ...(etat.navigation ? route() : []), bouton("Rapports reçus", () => ouvrirOnglet("rapports"))];
  }
  return {travail:travailDuBord, medical, postes, passerelle, vie, horaire, selecteurIndividuel};
})();
