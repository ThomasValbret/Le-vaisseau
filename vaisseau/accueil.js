"use strict";
// Navigation locale. Seules les commandes explicites changent la carrière de Jeu.
const Salon = (() => {
  let page = "menu", nom = "partie.json", proposition = "", erreur = "", precedent;
  const ouvrir = cible => {
    page = cible;
    precedent = etat;
    erreur = "";
    afficherAccueil();
    $("accueil").scrollTop = 0;
    $("accueil").querySelector("h1")?.focus({preventScroll: true});
  };
  function afficherAccueil() {
    const e = etat, racine = $("accueil");
    const go = (texte, cible, classe = "") => bouton(texte, () => ouvrir(cible), {className: classe});
    const p = texte => el("p", {textContent: texte});
    const titre = texte => el("h1", {tabIndex: -1, id: "titre-accueil", textContent: texte});
    const action = (texte, fn) => bouton(texte, fn, {className: "fort"});
    const liste = (...items) => el("div", {className: "actions-salon"}, ...items);
    const retour = go("Retour", "menu");
    const fichier = el("input", {id: "fichier", value: nom, spellcheck: false, oninput: ev => nom = ev.target.value});
    const champ = el("label", {}, "Fichier de sauvegarde", fichier);
    function partie(faire, options = {}) {
      if (occupe) return;
      nom = fichier.value.trim() || "partie.json";
      racine.inert = true;
      return demander({type: "partie", faire, fichier: nom, ...options}).then(ok => {
        racine.inert = false;
        if (!ok) { erreur = etat.perimee ? etat.refus : "Le serveur ne répond plus."; afficherAccueil(); }
        else if (!etat.accueil) page = "menu";
      });
    }
    const son = el("div", {className: "reglage-son"},
      bouton("Musique", null, {"data-musique": ""}),
      el("input", {type: "range", min: 0, max: 100, "aria-label": "Volume musical", "data-volume-musique": ""}),
      el("span", {"data-piste": ""}));
    let contenu;
    const premier = e.premier_lancement && page === "menu";
    if (page === "menu" && !premier) {
      contenu = [titre("Le Vaisseau"), el("nav", {className: "destinations", "aria-label": "Menu principal"},
        e.en_cours && action("Continuer", () => partie("continuer")),
        go("Nouvelle partie", "nouvelle", e.en_cours ? "" : "fort"),
        go("Charger", "charger"), go("Histoire du monde", "histoire"),
        go("Générer un monde", "generer"), go("Paramètres", "parametres"), go("Quitter", "quitter")),
        el("div", {className: "options-salon"}, go("Exercices", "exercices"), go("Aide", "aide"))];
    } else if (page === "nouvelle") {
      const b = e.scenarios.find(s => s.id === "commandement")?.briefing;
      contenu = [titre("Nouvelle partie"), b && el("div", {className: "accueil-intro"},
        el("h2", {textContent: b.titre}), p(b.de + " → " + b.vers), p(b.ordre)),
        e.en_cours && p("Une nouvelle carrière remplace celle en mémoire. Sauvegardez-la d’abord si vous voulez la retrouver."),
        champ, liste(action("Prendre le commandement", () => partie("nouvelle", {graine: e.graine})), retour)];
    } else if (page === "charger") {
      contenu = [titre("Charger"), p("Reprenez la carrière enregistrée dans ce fichier JSON."),
        e.en_cours && p("La progression non sauvegardée sera perdue."),
        e.sauvegardes.length ? liste(...e.sauvegardes.map(n => bouton(n, () => {
          nom = fichier.value = n;
          fichier.focus();
        }))) : null, champ,
        liste(action("Reprendre", () => partie("reprendre")), retour)];
    } else if (page === "histoire") {
      contenu = [titre("Histoire du monde"), liste(!e.en_cours && go("Nouvelle partie", "nouvelle", "fort"), retour),
        ...e.prologue.split("\n\n").map(p), el("h2", {textContent: "Archives publiques du bord"}),
        ...e.chronique.map(f => el("article", {}, el("small", {textContent: f.date + " · Fiabilité " + f.fiabilite + " %"}), p(f.texte))),
        go("Retour au menu", "menu")];
    } else if (premier || page === "generer") {
      const hasard = () => crypto.randomUUID().slice(0, 12);
      if (!proposition) proposition = premier ? e.graine : hasard();
      const graine = el("input", {id: "graine", maxLength: 40, value: proposition, oninput: () => proposition = graine.value});
      const generer = action(premier ? "Générer un monde" : "Confirmer la génération", async () => {
          if (occupe) return;
          const valeur = graine.value.trim();
          if (!valeur) { graine.value = proposition = ""; graine.focus(); graine.required = true; graine.reportValidity(); return; }
          erreur = "Génération en cours…";
          afficherAccueil();
          await partie("generer", {graine: valeur, confirmation: true, premier_lancement: !!premier});
          if (!etat.accueil) return;
          if (etat.refus) { erreur = etat.refus; afficherAccueil(); }
          else if (erreur === "Génération en cours…" && etat.graine === valeur && !etat.en_cours) {
            proposition = "";
            nom = "partie-" + valeur.replace(/[^a-zA-Z0-9_-]/g, "-") + ".json";
            ouvrir("histoire");
          }
      });
      graine.onkeydown = ev => { if (ev.key === "Enter" && !ev.isComposing) generer.click(); };
      contenu = [titre(premier ? "Le Vaisseau" : "Générer un monde"),
        p(premier ? "Prenez le commandement de La Parole. Gardez « parole » pour le monde de référence, ou changez la graine pour découvrir une autre histoire."
          : "Une même graine reconstitue la même histoire initiale."),
        el("div", {className:"choix-graine"}, el("label", {}, "Graine du monde", graine),
          bouton("Au hasard", () => { proposition = graine.value = hasard(); graine.focus(); })),
        !premier && p("Le nouveau monde remplacera « " + e.graine + " » en mémoire. Toute progression non sauvegardée sera perdue. Vos fichiers de sauvegarde sont conservés."),
        premier ? el("nav", {className: "destinations", "aria-label": "Premier lancement"}, generer, go("Charger", "charger"), go("Paramètres", "parametres"), go("Quitter", "quitter"))
          : liste(generer, go("Annuler", "menu"))];
    } else if (page === "parametres") {
      const retourChoix = el("p", {role:"status", className:"doux"});
      const mode = el("select", {"aria-label":"Au prochain lancement"},
        [["choisir","Me demander à chaque ouverture"], ["web","Navigateur"], ["bureau","Bureau Qt"]].map(
          ([value, texte]) => el("option", {value, textContent:texte, selected:value === (e.ouverture || "choisir")})));
      mode.onchange = async () => {
        mode.disabled = true;
        try {
          const r = await fetch("/ouverture", {method:"POST", headers:{"X-Session-Jeu":e.session_temps, "X-Ouverture":mode.value}});
          const resultat = await r.json();
          if (!r.ok) throw Error(resultat.erreur);
          e.ouverture = resultat.ouverture;
          retourChoix.textContent = "Choix enregistré pour la prochaine ouverture.";
        } catch (erreur) {
          mode.value = e.ouverture || "choisir";
          retourChoix.textContent = "Choix inchangé. " + erreur.message;
        } finally { mode.disabled = false; }
      };
      contenu = [titre("Paramètres"), el("label", {}, "Au prochain lancement ", mode), retourChoix, son, p("Le thème change à l’escale et pendant les combats connus du bord. Le réglage est conservé dans ce navigateur."), retour];
    } else if (page === "quitter") {
      contenu = [titre("Quitter"), p("La partie locale sera fermée pour toutes les fenêtres. Toute progression non sauvegardée sera perdue."),
        liste(action("Fermer le jeu", async () => {
          try {
            const r = await fetch("/quitter", {method:"POST", headers:{"X-Session-Jeu":e.session_temps}});
            if (!r.ok) throw Error();
            racine.replaceChildren(el("section", {className: "cabine"}, titre("Le Vaisseau"), p("Partie fermée. Vous pouvez fermer cette fenêtre.")));
            Musique.arreter();
            window.close();
          } catch { erreur = "Impossible de fermer cette session. Rechargez la page."; afficherAccueil(); }
        }), go("Annuler", "menu"))];
    } else if (page === "exercices") {
      contenu = [titre("Exercices"), retour, p("Ces départs préparés remplacent la partie en mémoire. Utilisez un fichier distinct."), champ,
        ...e.scenarios.map(s => el("article", {}, el("h2", {textContent:s.nom}), p(s.texte),
          bouton("Ouvrir", () => partie("scenario", {scenario:s.id, graine:e.graine || s.graine}), {"aria-label":"Ouvrir : " + s.nom})))];
    } else {
      contenu = [titre("Aide de jeu"), p("Nouvelle partie ouvre la campagne à bord de La Parole. Depuis le commandement, préparez le départ pour la Lune ou examinez les offres dans Missions du port. Appareiller donne l’ordre de partir."),
        p("Sélectionnez un portrait pour consulter un dossier. Utilisez Ordres pour parler ou donner une consigne, Travail pour planifier un quart. Rapports permet de comparer les témoignages. Services regroupe toutes les rubriques, dont Monde connu et les nouvelles parvenues au bord. L’absence de rapport ne garantit pas que tout va bien."),
        p("La vue tactique montre les contacts connus. Une rencontre peut mener au combat. Le premier vol peut rester calme. Pour vous entraîner, utilisez les exercices sur une autre sauvegarde."),
        p("Espace met en pause. Les touches 1 à 6 règlent l’allure. Le champ de commande accepte aide, état, postes, repas et gravité."),
        p("Sauvegardez avant de quitter. Charger reprend le fichier indiqué, avec son monde et son équipage."), retour];
    }
    racine.dataset.page = page;
    racine.replaceChildren(el("section", {className:"cabine", "aria-labelledby":"titre-accueil"},
      el("div", {className:"repere"}, el("span",{textContent:"CAMPAGNE"}), el("span",{textContent:e.premier_lancement ? "PREMIER VOYAGE" : "MONDE  /  " + e.graine})),
      ...contenu, (erreur || (e !== precedent && e.refus)) && el("p", {role:"alert", className:"mal", textContent:erreur || e.refus}),
      el("footer", {}, page === "menu" && son, el("small",{textContent:e.version}))));
    Musique.afficher();
  }
  return {afficherAccueil};
})();
