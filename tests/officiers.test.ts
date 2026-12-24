import { describe, expect, it } from 'vitest';
import { creerEtat } from '../src/sim/generation';
import { avancer } from '../src/sim/moteur';
import { executer } from '../src/sim/commandes';
import { conclure } from '../src/sim/affaires';
import { demanderFaveur } from '../src/sim/desseins';
import { construireVue } from '../src/savoir/vue';
import type { Etat } from '../src/sim/types';

const H = 360;
const bord = (g: number): Etat => { const e = creerEtat(g); e.mode = 'voyage'; e.prochainIncident = Infinity; e.prochaineFaveur = Infinity; return e; };
const taupe = (e: Etat) => e.affaires.find((a) => a.id === 'taupe')!;

describe('desseins', () => {
  it('équité : pour chaque affaire, la vérité a plus de traces que chaque fausse piste, dont une hors témoin', () => {
    for (let g = 1; g <= 150; g++) for (const a of creerEtat(g).affaires) {
      const bonnes = a.traces.filter((t) => t.designe.includes(a.vraie));
      expect(bonnes.length, `${g} ${a.id}`).toBeGreaterThanOrEqual(2);
      expect(bonnes.some((t) => t.genre !== 'temoin'), `${g} ${a.id}`).toBe(true);
      for (const h of a.hypotheses) if (h.id !== a.vraie) expect(a.traces.filter((t) => t.designe.includes(h.id)).length, `${g} ${a.id} ${h.id}`).toBeLessThan(bonnes.length);
    }
  });
  it('la taupe change d\'une partie à l\'autre et n\'est jamais le coupable de l\'eau', () => {
    const depts = new Set<string>();
    for (let g = 1; g <= 60; g++) {
      const e = creerEtat(g), x = e.desseins[0].qui, eau = e.affaires[0];
      depts.add(e.personnes[x].dept!);
      expect(eau.hypotheses.find((h) => h.id === eau.vraie)?.qui).not.toBe(x);
    }
    expect(depts.size).toBeGreaterThanOrEqual(5);
  });
  it('une affaire cachée ne paraît pas dans la vue avant un signe', () => {
    const e = bord(3);
    expect(construireVue(e).affaires.map((a) => a.id)).toEqual(['eau']);
    avancer(e, 9 * H);
    expect(construireVue(e).affaires.map((a) => a.id)).toContain('taupe');
  });
  it('la taupe émet, sabote, et chaque sabotage laisse une trace de plus', () => {
    const e = bord(4); avancer(e, 27 * H);
    expect(e.routeConnue).toBe(true);
    expect(taupe(e).traces.some((t) => t.id.startsWith('sabotage'))).toBe(true);
    expect(e.chronique.filter((f) => /sabote/.test(f.texte)).length).toBeGreaterThan(0);
  });
  it('démasquée, elle s\'arrête ; un innocent accusé à sa place ne change rien', () => {
    const bon = bord(5); avancer(bon, 9 * H); conclure(bon, taupe(bon), taupe(bon).vraie); avancer(bon, 20 * H);
    expect(bon.chronique.some((f) => /sabote/.test(f.texte))).toBe(false);
    const faux = bord(5); avancer(faux, 9 * H);
    const autre = taupe(faux).hypotheses.find((h) => h.qui !== undefined && h.id !== taupe(faux).vraie)!;
    conclure(faux, taupe(faux), autre.id); avancer(faux, 20 * H);
    expect(faux.chronique.some((f) => /sabote/.test(f.texte))).toBe(true);
    expect(taupe(faux).erreurs).toBe(1);
  });
  it('retournée, elle donne une fausse route', () => {
    const e = bord(6); avancer(e, 9 * H); conclure(e, taupe(e), taupe(e).vraie);
    executer(e, { type: 'sort', affaire: 'taupe', choix: 'retourner' });
    expect(e.routeConnue).toBe('fausse');
  });
});

describe('enquêtes et secrets', () => {
  it('une enquête honnête révèle un secret, une enquête complaisante est un mensonge enregistré', () => {
    let revele = 0, enterre = 0;
    for (let g = 1; g <= 40; g++) {
      const e = bord(g);
      const par = e.personnes.find((p) => p.dept === 'ren' && !p.officier)!, cible = e.personnes.find((p) => p.officier && p.dept === 'nav')!;
      const ami = g % 2 === 0; par.relations[cible.id] = ami ? 0.9 : 0;
      par.activite = 'travaille';
      expect(executer(e, { type: 'enqueter', par: par.id, cible: cible.id }).ok).toBe(true);
      avancer(e, 4 * H);
      if (e.secretsConnus[cible.id]) revele++;
      if (e.rapports.some((r) => r.auteur === par.id && /Dossier propre/.test(r.texte) && r.mensonge !== undefined)) enterre++;
    }
    expect(revele).toBe(20); expect(enterre).toBe(20);
  });
});

describe('promesses', () => {
  it('une promesse revient toujours, et la trahir coûte plus que refuser', () => {
    const issue = (choix: string, suite?: string) => {
      const e = bord(12); demanderFaveur(e); const d = e.demandes.at(-1)!, p = e.personnes[d.de], avant = p.confiance;
      executer(e, { type: 'repondre', demande: d.id, choix });
      if (suite) { avancer(e, 11 * H); const r = e.demandes.find((x) => x.type === 'promesse')!; expect(r).toBeDefined(); if (r.reponse === undefined) executer(e, { type: 'repondre', demande: r.id, choix: suite }); }
      return p.confiance - avant;
    };
    expect(issue('promesse', 'manquer')).toBeLessThan(issue('non'));
    expect(issue('oui')).toBeGreaterThan(0);
  });
});

describe('mutinerie', () => {
  const fache = (g: number, v: number) => { const e = bord(g); for (const p of e.personnes) if (p.id) p.confiance = v; return e; };
  it('un équipage loyal ne se mutine pas', () => { const e = fache(1, 0.4); avancer(e, 24 * H); expect(e.mutinerie.etape).toBe(0); });
  it('un équipage à bout avertit, pose un ultimatum, puis renverse le capitaine', () => {
    const e = fache(2, -0.5); e.personnes[20].confiance = 0.6;
    avancer(e, H); expect(e.rapports.some((r) => r.sujet === 'mutinerie')).toBe(true);
    avancer(e, 3 * H); expect(e.demandes.some((d) => d.type === 'ultimatum')).toBe(true);
    avancer(e, 2 * H); expect(e.fin?.type).toBe('mutinerie');
  });
  it('céder désamorce la crise', () => {
    const e = fache(3, -0.4); avancer(e, 3 * H);
    executer(e, { type: 'repondre', demande: e.demandes.find((d) => d.type === 'ultimatum')!.id, choix: 'ceder' });
    avancer(e, 3 * H); expect(e.fin).toBeUndefined();
  });
});
