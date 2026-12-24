import { describe, expect, it } from 'vitest';
import { VARIANTES_EAU, creerAffaireEau, conclure, fixerSort } from '../src/sim/affaires';
import { creerEtat } from '../src/sim/generation';
import { avancer } from '../src/sim/moteur';
import { inspecter, lireJauge, questionIA } from '../src/sim/rapports';
import { croyance } from '../src/savoir/vue';
import { executer } from '../src/sim/commandes';
import type { Etat } from '../src/sim/types';

/** Refait l'ouverture avec une variante imposée. */
function avecVariante(g: number, v: (typeof VARIANTES_EAU)[number]): Etat {
  const e = creerEtat(g);
  e.affaires = []; e.desseins = []; e.rapports = []; e.chronique.length = 1;
  e.fluxEau = { taux: 0, cause: null }; e.vaisseau.jaugeEau = { type: 'juste' }; e.malades = { nombre: 0, taux: 0, cause: null };
  creerAffaireEau(e, v);
  return e;
}

describe("affaire de l'eau", () => {
  it('les quatre vérités apparaissent selon les graines', () => {
    const vues = new Set(Array.from({ length: 80 }, (_, i) => {
      const e = creerEtat(i + 1), v = e.affaires[0].vraie;
      return v.startsWith('purge') ? 'purge' : v;
    }));
    expect([...vues].sort()).toEqual(['ing', 'med', 'panne', 'purge']);
  });

  it('équité : la vérité a toujours au moins deux traces découvrables, dont une sans témoin', () => {
    for (let g = 1; g <= 200; g++) {
      const a = creerEtat(g).affaires[0];
      const bonnes = a.traces.filter((t) => t.designe.includes(a.vraie));
      expect(bonnes.length, `graine ${g}`).toBeGreaterThanOrEqual(2);
      expect(bonnes.some((t) => t.genre !== 'temoin'), `graine ${g}`).toBe(true);
      const fausses = a.hypotheses.filter((h) => h.id !== a.vraie);
      for (const f of fausses) {
        const n = a.traces.filter((t) => t.designe.includes(f.id)).length;
        expect(n, `graine ${g}, ${f.id}`).toBeLessThan(bonnes.length);
      }
    }
  });

  it('tout rapport mensonger renvoie à un fait qui a des traces', () => {
    for (let g = 1; g <= 40; g++) {
      const e = creerEtat(g);
      avancer(e, 2000);
      for (const r of e.rapports) if (r.mensonge !== undefined) {
        expect(e.chronique[r.mensonge]).toBeDefined();
        expect(e.affaires.some((a) => a.traces.length >= 2)).toBe(true);
      }
    }
  });

  it("le doute s'affiche dès la première seconde", () => {
    for (let g = 1; g <= 50; g++) expect(croyance(creerEtat(g), 'eau').certitude).toBe('contredit');
  });

  it("la jauge ment dans le détournement et la panne, la sonde à main jamais", () => {
    for (const v of ['detournement', 'panne'] as const) {
      const e = avecVariante(3, v);
      expect(Math.abs(lireJauge(e, 'eau') - e.vaisseau.stocks.eau)).toBeGreaterThan(10);
      inspecter(e, 'reservoir', 0);
      const c = croyance(e, 'eau');
      expect(c.certitude).toBe('vu');
      expect(c.nombre).toBe(Math.round(e.vaisseau.stocks.eau));
    }
  });

  it('le coupable envoyé vérifier son propre méfait le tait', () => {
    const e = avecVariante(5, 'detournement');
    const ing = e.affaires[0].hypotheses[0].qui!;
    expect(executer(e, { type: 'envoyer', qui: ing, lieu: 'hangar' }).ok).toBe(true);
    avancer(e, 500);
    const r = e.rapports.filter((x) => x.auteur === ing && x.sujet === 'lieu.hangar').at(-1)!;
    expect(r.texte).toMatch(/rien à signaler/);
    expect(r.mensonge).toBeDefined();
  });

  it("une bonne conclusion arrête la perte, une mauvaise non et l'affaire rouvre", () => {
    for (const v of ['detournement', 'panne', 'purge'] as const) {
      const bon = avecVariante(11, v);
      conclure(bon, bon.affaires[0], bon.affaires[0].vraie);
      expect(bon.fluxEau.taux).toBe(0);
      const mauvais = avecVariante(11, v);
      mauvais.mode = 'voyage';
      conclure(mauvais, mauvais.affaires[0], 'med');
      const avant = mauvais.vaisseau.stocks.eau;
      avancer(mauvais, 900);
      expect(mauvais.vaisseau.stocks.eau).toBeLessThan(avant - 2);
      expect(mauvais.affaires[0].conclusion).toBeUndefined();
      expect(mauvais.affaires[0].erreurs).toBe(1);
    }
  });

  it('cacher la faute médicale finit par tuer', () => {
    const e = avecVariante(9, 'faute');
    e.mode = 'voyage';
    avancer(e, 25 * 360);
    expect(e.personnes.filter((p) => !p.vivant).length).toBeGreaterThan(0);
    const mort = e.chronique.find((f) => /succombe/.test(f.texte))!;
    expect(mort.causes).toContain(e.affaires[0].fait);
  });

  it('couvrir un coupable le lie au capitaine, le mettre en cellule le retourne', () => {
    const a = avecVariante(4, 'detournement'), b = avecVariante(4, 'detournement');
    for (const [e, s] of [[a, 'couvrir'], [b, 'cellule']] as const) { conclure(e, e.affaires[0], 'ing'); fixerSort(e, e.affaires[0], s); }
    const id = a.affaires[0].hypotheses[0].qui!;
    expect(a.personnes[id].confiance).toBeGreaterThan(b.personnes[id].confiance + 0.5);
    avancer(b, 200);
    expect(b.personnes[id].lieu).toBe('cellule');
  });

  it("un officier relevé est remplacé par quelqu'un d'autre de son service", () => {
    for (let g = 1; g <= 30; g++) {
      const e = avecVariante(g, 'detournement');
      const ancien = e.affaires[0].hypotheses[0].qui!;
      conclure(e, e.affaires[0], 'ing'); fixerSort(e, e.affaires[0], 'relever');
      const chefs = e.personnes.filter((p) => p.officier && !p.releve && p.dept === 'ing');
      expect(chefs).toHaveLength(1);
      expect(chefs[0].id).not.toBe(ancien);
    }
  });

  it("l'IA donne ses registres, qui sont une trace", () => {
    const e = avecVariante(8, 'purge');
    expect(questionIA(e, 'acces')).toMatch(/régulation à 02:12/);
  });
});
