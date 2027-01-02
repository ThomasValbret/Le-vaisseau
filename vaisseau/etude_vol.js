"use strict";
// Étude S0. Lecture des projections déjà reçues. Aucun accès au moteur,
// aucun calcul d'échéance physique, aucune commande réseau.
const EtudeVol = (() => {
  const jour = 86400;
  function date(t) {
    if (!Number.isFinite(t)) return "Non communiquée";
    t = Math.floor(t);
    const hh = n => String(n).padStart(2, "0");
    return "J" + (1 + Math.floor(t / jour)) + " · " + hh(Math.floor(t / 3600) % 24)
      + " h " + hh(Math.floor(t / 60) % 60) + " min " + hh(t % 60) + " s";
  }
  function fiche(e) {
    const m = e.mission, n = e.navigation, h = e.organisation?.arrivee;
    if (!m || e.accueil || e.commandement_disponible === false) return null;
    const choix = m.suites?.find(s => s.actuel && !s.refus);
    return Object.freeze({
      instant:e.instant, de:m.de, vers:m.vers, titre:m.titre, phase:m.phase,
      equipe:n?.par || "Équipe non communiquée",
      etapes:Object.freeze((n?.etapes || []).map(x => x.nom + (x.jours ? " · séjour de " + x.jours + " j" : ""))),
      eta:Number.isFinite(h) ? Math.floor((h - 1) * jour) : null,
      terme:e.jour + m.duree - m.jours, propulsion:m.vol,
      besoin:choix?.tonnes ?? null
    });
  }
  let premiere, courante, contexte, cadre;
  function suivre(e, relecture = false) {
    const cle = JSON.stringify([e.session_temps,e.mandat,e.mission?.titre,e.mission?.de,e.mission?.vers]);
    const f = fiche(e);
    // Le contexte protège l'étude de fenêtre. Il ne prétend pas identifier une
    // occurrence de mission persistante. Aucun historique déduit d'une sauvegarde.
    if (!f || contexte !== cle || (f.instant < courante?.instant && !relecture)) {
      premiere = null;
      cadre?.remove();
      cadre = null;
    }
    contexte = cle;
    courante = f;
    if (!premiere && f?.eta != null) premiere = f;
    if (cadre && !cadre.hidden) peindre();
  }
  function peindre() {
    const v = courante, root = cadre.shadowRoot;
    const poser = (id,valeur) => {const e=root.getElementById(id);if(e.textContent!==valeur)e.textContent=valeur;};
    poser("trajet", v.de + " → " + v.vers);
    poser("date", date(v.instant));
    poser("titre", v.titre);
    poser("phase", v.phase || "En attente d’un rapport");
    poser("equipe",v.equipe);
    poser("date-revision","Projection reçue " + date(v.instant));
    poser("terme", "Échéance du plan · J" + v.terme);
    poser("manoeuvre", v.etapes[0] || "Aucune étape intermédiaire communiquée");
    poser("suite", [...v.etapes,v.vers + " · approche à confirmer"].join("   →   "));
    poser("initiale", date(premiere?.eta));
    poser("initiale-date", premiere ? "Reçue " + date(premiere.instant) : "Pas encore de rendez-vous chiffré");
    poser("actuelle", date(v.eta));
    const delta = v.eta != null && premiere ? v.eta - premiere.eta : null;
    poser("variation", delta === null ? "Estimation indisponible" : delta === 0 ? "Estimation inchangée"
      : (delta>0 ? "+ " : "− ") + Math.abs(delta) + " s depuis la première estimation");
    poser("propulsion", v.propulsion || "Propulsion non renseignée");
    poser("besoin", v.besoin == null ? "Devis indisponible" : v.besoin.toLocaleString("fr") + " t à consommer selon le devis actuel");
    poser("dest", "Écrire à " + v.vers);
  }
  function ouvrir() {
    if (!courante) return;
    if (!cadre) {
      cadre = document.createElement("section");
      document.body.append(cadre);
      const root = cadre.attachShadow({mode:"open"});
      root.innerHTML = `
      <style>
      :host{position:fixed;inset:0;z-index:44;overflow:auto;background:#091621;color:#ecf0ea;font:15px/1.5 system-ui,sans-serif;--menthe:#8fe0ce;--or:#f3c583;--fin:#28414d}
      *{box-sizing:border-box}main{max-width:1130px;margin:auto;padding:28px clamp(18px,4vw,60px) 50px}
      header,.barre,.ligne{display:flex;align-items:center;justify-content:space-between;gap:14px;flex-wrap:wrap}
      header{padding-bottom:18px;border-bottom:1px solid var(--fin)}
      small,label{color:#99b2bf;font:600 11px/1.6 system-ui;letter-spacing:1.55px;text-transform:uppercase}
      header small,.accent,#variation{color:var(--menthe)}
      h1{font:normal clamp(35px,5vw,62px)/1.1 Georgia,serif;margin:12px 0}
      h2{font-size:19px;font-weight:550;margin:0 0 11px}
      .barre{padding:27px 0}.barre time{font:15px monospace;color:#c7d7dc}
      p{margin:5px 0 11px;color:#c0d0da}
      .route{background:linear-gradient(112deg,#102d39,#112432);border:1px solid #335360;border-radius:12px;padding:20px 24px}
      .route svg{max-width:100%;display:block;margin:6px auto}
      .double{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:26px;margin:26px 0}
      article{border-top:1px solid var(--fin);padding-top:17px}
      article strong{display:block;color:var(--or);font:500 clamp(18px,2.1vw,25px)/1.5 ui-monospace,monospace}
      button,textarea{font:inherit;background:#132b3a;border:1px solid #385464;border-radius:7px;color:inherit;padding:9px 14px}
      button{cursor:pointer}button:hover,button:focus-visible{border-color:var(--menthe);background:#193946}
      button[aria-pressed=true]{color:var(--menthe);border-color:var(--menthe)}.outils{display:flex;flex-wrap:wrap;gap:10px;margin:14px 0}
      textarea{width:100%;min-height:110px;resize:vertical;display:block;margin:8px 0}
      .note{font-size:13px;color:#95b0c1}#fermer[hidden]{display:none}
      @media(max-width:680px){.double{grid-template-columns:1fr}.route{padding:14px}}
      </style>
      <main>
        <header><small>Le Vaisseau　 /　 Passerelle　 /　 Étude de vol</small><button id="fermer">Revenir au bord</button></header>
        <div class="barre"><div><small id="titre"></small><h1 id="trajet"></h1></div><div><small>Heure du monde</small><br><time id="date"></time></div></div>
        <section class="route">
          <div class="ligne"><h2>Situation du vol</h2><span id="terme"></span></div>
          <p id="phase"></p>
          <svg aria-hidden="true" viewBox="0 0 920 40" fill="none"><path d="M17 25Q485 -7 900 25" stroke="#75c5ba" stroke-width="1.5" stroke-dasharray="5 6"/><circle cx="17" cy="25" r="8" fill="#87c4de"/><circle cx="900" cy="25" r="7" stroke="#efcc8d" stroke-width="2"/></svg>
          <small>Étapes prévues · schéma sans échelle</small><p id="suite"></p>
          <small>Prochaine manœuvre</small><p id="manoeuvre"></p>
          <span class="note">Horaire de manœuvre non communiqué. Une prévision d’arrivée ne vaut pas ordre.</span>
        </section>
        <div class="double">
          <article><small>Première estimation observée</small><strong id="initiale"></strong><p id="initiale-date"></p>
          <span class="note">Conservée pendant cette ouverture. Aucun historique antérieur reconstitué.</span></article>
          <article><small>Arrivée estimée · dernière projection</small><strong id="actuelle"></strong><p id="variation"></p><p id="date-revision" class="note"></p>
          <span class="note">Calcul de rendez-vous de la navigation · incertitude non étalonnée. Contact à confirmer.</span></article>
          <article><h2>Route et conduite</h2><small>Équipe indiquée à la lecture</small><p id="equipe"></p><p class="note">Auteur de la prévision et de ses révisions non établi.</p><span id="propulsion"></span></article>
          <article><h2>Réserves prévues</h2><p id="besoin"></p><span class="note">Solde à l’arrivée inconnu. Le devis total ne renseigne pas les stocks vérifiés par ergol.</span></article>
        </div>
        <article><h2>Préparer une demande</h2><p>Choisissez un modèle et adaptez-le. Brouillon local, sans émission ni changement de trajectoire.</p>
         <div class="outils"><button id="expliquer">Demander une explication</button><button id="modifier">Proposer une modification</button><button id="dest"></button></div>
         <label for="texte">Brouillon du capitaine</label><textarea id="texte" placeholder="Décrire la demande…" rows="3"></textarea>
         <div class="ligne"><span class="note">Étude sans effet sur la campagne. Les alertes H−6 restent au banc.</span><button id="effacer">Effacer</button></div>
        </article>
      </main>`;
      const champ = root.getElementById("texte");
      const ajouter = t => { champ.value += (champ.value ? "\n" : "") + t; champ.focus(); };
      root.getElementById("expliquer").onclick = () => ajouter("Navigation, expliquez les hypothèses du rendez-vous, les observations utilisées et les causes de la révision.");
      root.getElementById("modifier").onclick = () => ajouter("Navigation, proposez une variante vers " + courante.vers + " avec le coût par ergol, la marge de sécurité et les contraintes de l’équipage.");
      root.getElementById("dest").onclick = () => ajouter("À " + courante.vers + " — " + (courante.eta == null ? "Arrivée encore indéterminée." : "Arrivée estimée " + date(courante.eta) + ".") + " Merci de confirmer les conditions d’approche.");
      root.getElementById("effacer").onclick = () => { champ.value = ""; };
      root.getElementById("fermer").onclick = () => { cadre.hidden = true; };
      // Le clavier de saisie du brouillon ne pilote jamais l'allure.
      root.addEventListener("keydown", ev => {
        if (ev.key === "Escape" && !root.getElementById("fermer").hidden) cadre.hidden = true;
        ev.stopPropagation();
      });
    }
    cadre.hidden = false;
    peindre();
    return cadre;
  }
  return {suivre, ouvrir, fiche, date};
})();
if (typeof module !== "undefined") module.exports = EtudeVol;
