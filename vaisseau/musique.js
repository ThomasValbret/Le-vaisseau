"use strict";
// Ne lit que le tableau reçu. Aucun ordre et aucune avance du temps de jeu.
const Musique = (() => {
  const noms = {orbite: "Loin de la Terre", veille: "Escale", alerte: "En première ligne"};
  const pistes = new Map(), cle = "vaisseau.musique";
  let volume = 32, muet = false, pret = false, choix = "orbite", port = false;
  let fondu, contexte, avantVoyage = false, avantPort = false;
  try {
    const p = JSON.parse(localStorage.getItem(cle));
    if (p && Number.isFinite(p.volume)) volume = Math.max(0, Math.min(100, p.volume));
    muet = p?.muet === true;
  } catch {}

  function combatConnu(e) {
    const b = e.bataille;
    if (!e.commandement_disponible || !b || b.fin) return false;
    return b.adverses?.some(a => !a.fin && !a.perdu && ["hostile", "presume_hostile"].includes(a.avis))
      || !!b.salves?.some(s => s.camp === "hostile" || s.camp === "presume_hostile" || s.camp === "nous");
  }
  function afficher() {
    for (const bouton of document.querySelectorAll("[data-musique]")) {
      bouton.setAttribute("aria-pressed", String(!muet));
      bouton.textContent = muet ? "♪  Activer" : "♪  Musique";
      bouton.title = muet ? "Activer la musique" : "Couper la musique";
    }
    for (const curseur of document.querySelectorAll("[data-volume-musique]")) curseur.value = volume;
    for (const info of document.querySelectorAll("[data-piste]")) {
      info.textContent = muet ? "Musique coupée" : noms[choix] + "  ·  " + volume + " %";
    }
  }
  function regler() {
    try { localStorage.setItem(cle, JSON.stringify({volume, muet})); } catch {}
    afficher();
    for (const piste of pistes.values()) piste.son.volume = muet ? 0 : piste.gain * volume / 100;
    if (muet) {
      clearInterval(fondu);
      for (const piste of pistes.values()) piste.son.pause();
    } else jouer();
  }
  function jouer() {
    if (!pret || muet) return;
    if (!pistes.has(choix)) {
      const son = new Audio("/musique/" + choix + ".mp3");
      son.volume = 0;
      son.onended = () => {
        if (pistes.get(choix).son !== son || muet) return;
        // En escale, alterner les morceaux entiers. En route, le thème principal revient.
        changer(choix === "alerte" ? "alerte" : port && choix === "orbite" ? "veille" : "orbite", true);
      };
      pistes.set(choix, {son, gain: 0});
    }
    const cible = pistes.get(choix);
    if (cible.son.paused) cible.son.play().catch(() => { if (!muet && cible === pistes.get(choix)) pret = false; });
    clearInterval(fondu);
    const debut = performance.now(), gains = new Map([...pistes.values()].map(p => [p, p.gain]));
    fondu = setInterval(() => {
      const t = Math.min(1, (performance.now() - debut) / 1800);
      for (const [p, g] of gains) {
        p.gain = g * (1 - t) + (p === cible ? t : 0);
        p.son.volume = muet ? 0 : Math.min(1, p.gain * volume / 100);
        if (t === 1 && p !== cible) p.son.pause();
      }
      if (t === 1) clearInterval(fondu);
    }, 40);
  }
  function changer(nom, relancer = false) {
    if (nom === choix && !relancer) return;
    choix = nom;
    afficher();
    jouer();
  }
  function suivre(e) {
    const nouveau = contexte !== e.session_temps;
    contexte = e.session_temps;
    port = !!e.port && !e.en_route;
    if (combatConnu(e)) changer("alerte");
    else if (e.accueil || nouveau || e.en_route) changer("orbite");
    else if (avantVoyage || (port && !avantPort)) changer("veille");
    else if (choix === "alerte") changer("orbite");
    avantVoyage = !!e.en_route;
    avantPort = port;
  }
  function autoriser() { if (!pret) { pret = true; jouer(); } }
  document.addEventListener("click", e => {
    if (e.target.closest("[data-musique]")) { muet = !muet; regler(); }
    autoriser();
  });
  document.addEventListener("keydown", autoriser);
  document.addEventListener("input", e => {
    if (!e.target.matches("[data-volume-musique]")) return;
    volume = Number(e.target.value);
    muet = false;
    pret = true;
    regler();
  });
  function arreter() { muet = true; clearInterval(fondu); for (const p of pistes.values()) p.son.pause(); }
  return {suivre, afficher, combatConnu, arreter};
})();
