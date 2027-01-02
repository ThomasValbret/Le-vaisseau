"use strict";
// Une cible de débit en secondes de monde par seconde réelle. Seul le serveur
// confirme une durée. Le budget local non émis n'est jamais un solde de jeu.
class Cadence {
  constructor() { this.regler(0, 0); }
  regler(cible, maintenant) {
    this.cible = cible;
    this.debut = this.dernier = this.envoi = maintenant;
    this.budget = this.nonEmises = this.jouees = 0;
    this.tranche = 60;
  }
  prelever(maintenant, libre, maximum) {
    const dt = Math.max(0, maintenant - this.dernier);
    this.dernier = maintenant;
    if (!this.cible) return 0;
    // Compter aussi le traitement et les ordres. En saturation, ralentir
    // ouvertement au lieu de mettre en file des heures de rattrapage.
    const total = this.budget + dt * this.cible / 1000;
    const plafond = Math.min(maximum, this.tranche, 2 * this.cible);
    this.budget = Math.min(total, plafond);
    this.nonEmises += total - this.budget;
    if (!libre || this.budget < 1 || maintenant - this.envoi < 200) return 0;
    const n = Math.floor(this.budget);
    this.budget -= n;
    this.envoi = maintenant;
    return n;
  }
  confirmer(secondes, ms) {
    this.jouees += secondes;
    // Viser des réponses brèves. Diminuer une tranche lente, augmenter
    // progressivement une tranche saturée. Aucun changement de pas physique.
    if (ms > 900 && secondes >= 30) this.tranche = Math.max(15, Math.floor(secondes * 700 / ms));
    else if (ms < 600 && secondes >= this.tranche) this.tranche *= 2;
  }
  debit(maintenant) {
    return maintenant > this.debut ? 1000 * this.jouees / (maintenant - this.debut) : 0;
  }
}
if (typeof module !== "undefined") module.exports = Cadence;
