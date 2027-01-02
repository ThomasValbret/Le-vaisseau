"use strict";

/* Pupitre commun au navigateur et à la fenêtre de bureau.
   Les seuls états locaux concernent l'affichage. Toutes les actions du bord
   empruntent les commandes existantes de jeu.js et quai.js. */
const Pupitre = (() => {
  const traces = {
    commandement: "M12 2 15 9 22 12 15 15 12 22 9 15 2 12 9 9Z M12 9v6M9 12h6M4 5l1 1m14 12 1 1M4 19l1-1M19 6l1-1",
    passerelle:"M12 2 21 21 12 16 3 21Z M12 2v14",
    travail:"M4 5h16v16H4zM8 3v5m8-5v5M4 10h16M9 15l2 2 4-4",
    vie:"M4 3v5q0 3 3 3t3-3V3M7 3v18M19 3q-5 4-5 11h5m0-11v18",
    equipage: "M3 20v-1a6 6 0 0 1 12 0v1H3ZM13 7a4 4 0 1 1-8 0 4 4 0 0 1 8 0ZM16 4a3.5 3.5 0 0 1 0 7m1 3q5 1 4 6h-3",
    rapports: "M5 3h10l4 4v14H5zM14 3v6h5M8 13h8m-8 4h6M8 8h2",
    port: "M12 2v3m-7 6V6h14v5M3 12l9-3 9 3-3 6m-12 0-3-6m9-3v8M2 21l5-2 5 2 5-2 5 2",
    mission: "M5 22V3m0 1q4-3 9 0t7 0v10q-4 2-8 0t-8 0",
    medical: "M9 3h6v6h6v6h-6v6H9v-6H3V9h6Z",
    radio: "M5 4a11 11 0 0 0 0 16M19 4a11 11 0 0 1 0 16M8 7a7 7 0 0 0 0 10M16 7a7 7 0 0 1 0 10M14 12a2 2 0 1 1-4 0 2 2 0 0 1 4 0ZM12 14v7",
    chantier:"M21 7a6 6 0 0 1-8 7L6 21a2 2 0 0 1-3-3l7-7A6 6 0 0 1 17 3l-4 4 4 4Z",
    autres:"M3 3h7v7H3zM14 3h7v7h-7zM3 14h7v7H3zM14 14h7v7h-7z",
    vue2d:"M12 2 1 8l11 6 11-6ZM2 12l10 6 10-6M2 16l10 6 10-6",
    vue3d:"M12 2 3 7v10l9 5 9-5V7ZM3 7l9 5 9-5m-9 5v10",
    versAlentours:"M21 12a9 9 0 1 1-9-9M17 12a5 5 0 1 1-5-5m0 5 9-9M5 18l1-1",
    versCarte:"M16 12a4 4 0 1 1-8 0 4 4 0 0 1 8 0ZM7 9C-4 18 2 24 15 16S24-1 10 7",
    accueilBouton:"M2 11 12 3l10 8M5 9v12h5v-6h4v6h5V9",
    sauver:"M4 3h12l4 4v14H4ZM8 3v6h8V3M8 21v-8h8v8",
    son:"M3 9h4l6-5v16l-6-5H3ZM16 9q3 3 0 6M19 6q6 6 0 12",
    fleche:"M3 12h17M13 5l7 7-7 7",
    journal:"M3 5h18v12H9l-5 4v-4H3ZM7 9h10M7 13h6",
    suite:"M3 12h3l3-7 5 14 3-7h4", ouvrir:"M5 14V5h9M5 5l13 13M19 10v9h-9",
    pause:"M8 5v14m8-14v14", ordre:"M3 10v4h4l12 5V5L7 10ZM7 14l2 6h3l-1-4",
    alerte:"M12 2 21 6v6q-1 6-9 10-8-4-9-10V6ZM12 7v6m0 3v.2",
    fermer:"M6 6l12 12M18 6 6 18"
  };
  function icone(nom) {
    const ns = "http://www.w3.org/2000/svg";
    const svg = document.createElementNS(ns, "svg"), ligne = document.createElementNS(ns, "path");
    svg.setAttribute("viewBox","0 0 24 24");
    svg.setAttribute("aria-hidden","true");
    svg.classList.add("signe");
    ligne.setAttribute("d",traces[nom]);
    svg.append(ligne);
    return svg;
  }
  async function naviguer(k) {
    if (occupe) return;
    await ouvrirOnglet(k);
    $("panneau").scrollTop = 0;
    if (matchMedia("(max-width:1000px)").matches) {
      $("panneau").scrollIntoView({block:"start"});
    }
  }
  function navigation(groupes, actif) {
    const rapides = ["commandement", "passerelle", "port", "equipage", "travail", "medical", "vie", "rapports"];
    const liste = groupes.flat();
    const rail = rapides.map(k => liste.find(([id]) => id === k)).filter(Boolean);
    const autre = !rapides.includes(actif);
    const volet = el("div", {id:"services", popover:"auto", "aria-label":"Tous les services"});
    const ouvrir = bouton([icone("autres"), "Services"], null, {
      "aria-pressed": autre, popovertarget:"services", title:"Tous les services du bord"
    });
    const fermer = () => volet.hidePopover();
    volet.append(el("div",{className:"ligne"},el("h2",{textContent:"Services du bord"}),
      bouton([icone("fermer")], fermer, {"aria-label":"Fermer les services"})));
    groupes.forEach((g,i) => {
      volet.append(el("h3",{textContent:["Commandement et navigation","Organisation du bord","Personnel et matériel","Informations et liaisons","Monde et escale"][i]}),
        el("div",{className:"acces"},g.map(([k,t]) => bouton(t, () => {
          fermer();
          naviguer(k);
        }, {"aria-pressed":k===actif}))));
    });
    return [...rail.map(([k,t]) => bouton([icone(k==="port" && t==="Mission" ? "mission" : k),
      el("span",{textContent:({commandement:"Ordres", travail:"Travail", medical:"Santé", vie:"Vie à bord"})[k] || t})], () => naviguer(k), {
        "aria-pressed": k===actif, title:t, "aria-label":t, "data-service":k
      })), ouvrir, volet];
  }

  function consoles(mode, atelier, carte, tactique, seule) {
    const bord = (mode==="bord" || mode==="bataille") && !atelier && !seule;
    $("onglets").hidden = !bord;
    $("titulaire").hidden = !bord;
    const support = $(carte ? "systeme" : tactique ? "alentours" : bord ? "bord" : "ecrans");
    const vues = $("vues");
    if (vues.parentElement !== support) support.prepend(vues);
    vues.hidden = mode === "scene";
    if ((carte || tactique) && $("reponse-navigation").parentElement !== support) {
      support.append($("reponse-navigation"));
    }
    for (const id of ["versCarte","versAlentours"]) {
      if (!$(id).querySelector("svg")) $(id).prepend(icone(id));
    }
  }

  function montrerFil(fil) {
    $("journal-bord").hidden = !fil;
    $("decision").hidden = fil;
    $("voie-reponse").setAttribute("aria-pressed", !fil);
    $("voie-fil").setAttribute("aria-pressed", fil);
    if (fil) {
      $("voie-fil").classList.remove("nouveau");
      $("journal-bord").scrollTop = $("journal-bord").scrollHeight;
    }
  }
  let dernierFil, derniereQuestion, reponse;
  function liaisons(e, lignes) {
    const question = e.decision?.texte, texte = e.console.at(-1);
    const change = question !== derniereQuestion;
    if (change || reponse !== texte) {
      montrerFil(false);
      $("decision").scrollTop = 0;
    }
    const fin = lignes.at(-1)?.[0];
    if (fin && fin !== dernierFil && $("journal-bord").hidden) $("voie-fil").classList.add("nouveau");
    if (!fin) $("voie-fil").classList.remove("nouveau");
    if (change) {
      $("voie-reponse").replaceChildren(icone("journal"),question ? "Votre décision" : "Dernière réponse");
      $("bord").classList.toggle("arbitrage",!!question);
    }
    $("journal-bord").classList.toggle("vide", !lignes.length);
    dernierFil = fin;
    derniereQuestion = question;
    reponse = texte;
  }
  function installer() {
    for (const id of ["vue2d","vue3d","son","sauver","accueilBouton"]) $(id).prepend(icone(id));
    $("voie-reponse").prepend(icone("journal"));
    $("voie-fil").prepend(icone("suite"));
    $("voie-reponse").onclick = () => montrerFil(false);
    $("voie-fil").onclick = () => montrerFil(true);
    const grand = $("agrandir-fil");
    grand.append(icone("ouvrir"));
    grand.onclick = () => {
      const actif = $("bord").classList.toggle("lecture");
      grand.setAttribute("aria-pressed",actif);
      grand.title = actif ? "Réduire les messages" : "Agrandir les messages";
      grand.setAttribute("aria-label",grand.title);
      grand.replaceChildren(icone(actif ? "fermer" : "ouvrir"));
    };
  }
  return {installer, navigation, consoles, icone, liaisons, montrerFil};
})();
