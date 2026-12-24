import { readFileSync, readdirSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { Partie } from '../src/partie';
import { LIEUX, chemin, dureeTrajet } from '../src/sim/plan';
import { creerEtat } from '../src/sim/generation';

const graines = Array.from({ length: 40 }, (_, i) => i * 7919 + 1);

describe('plan du vaisseau', () => {
  it('relie tous les lieux entre eux', () => {
    for (const a of LIEUX) for (const b of LIEUX) expect(chemin(a.id, b.id), `${a.id} -> ${b.id}`).not.toBeNull();
  });
  it('fait coûter du temps aux déplacements, sans excès', () => {
    const cap = creerEtat(1).personnes[0];
    expect(dureeTrajet(cap, 'reacteur')).toBeGreaterThan(300);
    expect(dureeTrajet(cap, 'reacteur')).toBeLessThan(1200);
  });
});

describe('partie rejouable', () => {
  const jouer = (g: number) => {
    const p = Partie.nouvelle(g);
    p.commander({ type: 'aller', lieu: 'reservoir' }); p.avancer(80);
    p.commander({ type: 'inspecter' }); p.avancer(80);
    const qui = p.vue().personnes[8].id;
    p.commander({ type: 'parler', avec: qui });
    p.commander({ type: 'dire', sujet: { type: 'rumeur' } });
    p.commander({ type: 'envoyer', qui: 3, lieu: 'hangar' }); p.avancer(400);
    return p;
  };
  it('même graine et mêmes commandes : même partie', () => {
    const a = jouer(42);
    expect(Partie.rejouer(42, a.journal, a.pas).sauver()).toBe(a.sauver());
  });
  it('une partie reprise continue comme si elle n\'avait pas été interrompue', () => {
    const a = jouer(7);
    const b = Partie.charger(a.sauver());
    a.avancer(500); b.avancer(500);
    expect(b.sauver()).toBe(a.sauver());
  });
  it('refuse une sauvegarde étrangère', () => {
    expect(() => Partie.charger('{"format":"autre"}')).toThrow(/sauvegarde/);
  });
});

describe('frontière du savoir', () => {
  it("l'interface n'importe jamais la simulation", () => {
    for (const f of readdirSync('src/ui', { recursive: true }) as string[]) {
      if (!/\.tsx?$/.test(f)) continue;
      expect(readFileSync(`src/ui/${f}`, 'utf8'), f).not.toMatch(/from\s+['"][^'"]*\/sim\//);
    }
  });
  it('la vue ne laisse fuiter ni mensonge, ni coupable, ni confiance, ni secret', () => {
    for (const g of graines) {
      const p = Partie.nouvelle(g);
      p.avancer(300);
      const cles = new Set<string>();
      JSON.stringify(p.vue(), (k, v) => { cles.add(k); return v; });
      for (const interdit of ['mensonge', 'mensonges', 'vraie', 'juste', 'confiance', 'secret', 'desseins', 'cachee', 'mutinerie', 'routeConnue', 'chronique', 'fluxEau', 'jaugeEau', 'relations']) {
        expect(cles.has(interdit), `${interdit} (graine ${g})`).toBe(false);
      }
    }
  });
});
