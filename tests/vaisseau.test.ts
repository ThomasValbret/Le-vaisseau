import { describe, expect, it } from 'vitest';
import { creerEtat } from '../src/sim/generation';
import { avancer } from '../src/sim/moteur';
import { executer } from '../src/sim/commandes';
import { allumer, percer, milieu } from '../src/sim/milieu';
import { chargesActives, desservi, machine, tourne } from '../src/sim/machines';
import { fragiliser } from '../src/sim/incidents';
import { LIEUX } from '../src/sim/plan';
import type { Etat } from '../src/sim/types';

function bord(g: number): Etat {
  const e = creerEtat(g);
  e.mode = 'voyage'; e.prochainIncident = Infinity;
  return e;
}
const H = 360;

describe('feu et air', () => {
  it("l'équipage éteint seul un départ de feu, dans la plupart des cas", () => {
    let eteints = 0;
    for (let g = 1; g <= 20; g++) {
      const e = bord(g); allumer(e, 'magasin', 0.15, null);
      avancer(e, 3 * H);
      if (LIEUX.every((l) => milieu(e, l.id).feu === 0)) eteints++;
    }
    expect(eteints).toBeGreaterThanOrEqual(16);
  });
  it("vider l'air éteint le feu, et tue qui reste dedans", () => {
    const e = bord(2); allumer(e, 'magasin', 0.6, null);
    const p = e.personnes[12]; Object.assign(p, { lieu: 'magasin', x: 22, cibleX: 22, chemin: [], montee: 0, activite: 'détenu' });
    executer(e, { type: 'vider', lieu: 'magasin' });
    executer(e, { type: 'sceller', lieu: 'magasin', oui: true });
    avancer(e, 18);
    expect(milieu(e, 'magasin').feu).toBeLessThan(0.05);
    expect(p.vivant).toBe(false);
    const mort = e.chronique.find((f) => f.acteurs.includes(p.id) && /asphyxié/.test(f.texte))!;
    expect(e.chronique[mort.causes[0]].texte).toMatch(/capitaine vide l'air/);
  });
  it('un lieu scellé garde le feu et la fumée pour lui', () => {
    const e = bord(3); e.personnes.forEach((p) => { if (p.id && p.lieu === 'magasin') p.lieu = 'mess'; });
    allumer(e, 'magasin', 0.5, null);
    executer(e, { type: 'sceller', lieu: 'magasin', oui: true });
    avancer(e, 2 * H);
    for (const l of LIEUX) if (l.id !== 'magasin') expect(milieu(e, l.id).feu + milieu(e, l.id).fumee, l.id).toBe(0);
  });
  it("une brèche vide le compartiment, l'équipage colmate, la pression revient", () => {
    const e = bord(4); percer(e, 'atelier', 0.5, null);
    avancer(e, 30); expect(milieu(e, 'atelier').pression).toBeLessThan(0.5);
    avancer(e, 5 * H); expect(milieu(e, 'atelier').breche).toBe(0);
    expect(milieu(e, 'atelier').pression).toBeGreaterThan(0.9);
  });
});

describe('réseaux et énergie', () => {
  it('couper la colonne montante isole les ponts au-delà', () => {
    const e = bord(5); e.vaisseau.reseaux.energie.troncons[5] = false;
    expect(desservi(e, 'energie', 'regulation')).toBe(true);
    expect(desservi(e, 'energie', 'coeur_ia')).toBe(false);
    expect(tourne(e, 'coeur')).toBe(false);
  });
  it('un réacteur mourant déleste les charges les moins vitales', () => {
    const e = bord(6); machine(e, 'reacteur').etat = 0.05;
    const c = chargesActives(e);
    expect(c.has('vie')).toBe(true); expect(c.has('propulsion')).toBe(false);
  });
  it("sans recycleur d'air, le bord s'asphyxie lentement ; avec, il respire", () => {
    const a = bord(7), b = bord(7);
    executer(a, { type: 'delester', charge: 'vie', oui: true });
    avancer(a, 4 * H); avancer(b, 4 * H);
    expect(a.vaisseau.airVicie).toBeGreaterThan(b.vaisseau.airVicie + 0.3);
  });
  it('capteurs coupés : le capitaine garde une vieille image du lieu', () => {
    const e = bord(8); e.vaisseau.reseaux.donnees.coupees.push('laser');
    e.personnes.forEach((p) => { if (p.lieu === 'laser') p.lieu = 'mess'; });
    const avant = e.connus.laser.t; allumer(e, 'laser', 0.3, null);
    avancer(e, 6);
    expect(e.connus.laser.t).toBe(avant); expect(e.connus.laser.feu).toBe(0);
  });
});

describe('incidents lisibles', () => {
  it("aucun incendie spontané sans avertissement préalable", () => {
    for (let g = 1; g <= 25; g++) {
      const e = creerEtat(g); e.mode = 'voyage';
      avancer(e, 24 * H);
      for (const f of e.chronique.filter((x) => /prend feu/.test(x.texte))) {
        const nomMachine = f.texte.split(' : ')[0];
        const k = e.vaisseau.machines.find((x) => x.nom === nomMachine)!;
        expect(e.demandes.some((d) => d.type === 'revision' && d.cible === k.id && d.t < f.t), `graine ${g} : ${f.texte}`).toBe(true);
        expect(f.causes.length).toBeGreaterThan(0);
      }
    }
  });
  it('réviser à temps évite la panne, repousser finit mal', () => {
    let evites = 0, casses = 0;
    for (let g = 1; g <= 15; g++) for (const choix of ['reviser', 'attendre']) {
      const e = bord(g); fragiliser(e, 'cuisine');
      executer(e, { type: 'repondre', demande: 0, choix }); avancer(e, 8 * H);
      const feu = e.chronique.some((f) => /Cuisine : la pièce usée/.test(f.texte));
      if (choix === 'reviser' && !feu) evites++;
      if (choix === 'attendre' && feu) { casses++; expect(e.chronique.some((f) => /a été repoussée/.test(f.texte))).toBe(true); }
    }
    expect(evites).toBeGreaterThanOrEqual(13); expect(casses).toBeGreaterThanOrEqual(13);
  });
  it('les stocks et les jauges restent dans leurs bornes', () => {
    for (let g = 1; g <= 10; g++) {
      const e = creerEtat(g); e.mode = 'voyage'; avancer(e, 30 * H);
      for (const [k, v] of Object.entries(e.vaisseau.stocks)) expect(v, k).toBeGreaterThanOrEqual(0);
      for (const l of LIEUX) { const m = milieu(e, l.id); for (const v of [m.feu, m.fumee, m.pression]) { expect(v).toBeGreaterThanOrEqual(0); expect(v).toBeLessThanOrEqual(1.0001); } }
    }
  });
});

describe('capitaine en danger', () => {
  it('meurt s\'il reste dans un brasier, et la partie finit', () => {
    const e = bord(9); allumer(e, 'cabine', 0.9, null);
    avancer(e, 200);
    expect(e.fin?.type).toBe('mort');
  });
  it('une combinaison le protège', () => {
    const e = bord(9); executer(e, { type: 'equiper' }); avancer(e, 20);
    expect(e.personnes[0].combinaison).toBe(true);
    allumer(e, 'cabine', 0.9, null); avancer(e, 40);
    expect(e.fin).toBeUndefined();
  });
});
