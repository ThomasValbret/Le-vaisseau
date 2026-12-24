import type { VueCapitaine } from '../savoir/vue';

export const COULEUR_DEPT: Record<string, string> = {
  nav: '#8fb4d6', ing: '#d9a05b', arm: '#cf6f5c', ren: '#a99bd0', med: '#7fb69c', sec: '#c9c27a',
};
const NB_PONTS = 12, LARG = 30;
type Point = { x: number; y: number };
export type Cible = { type: 'lieu'; id: string } | { type: 'personne'; id: number } | null;

/** Dessine le vaisseau en coupe. Ne connaît que la vue du capitaine. */
export class Coupe {
  #lisse = new Map<number, Point>();
  #ex = 1; #ey = 1; #ox = 0; #oy = 0;

  #geo(w: number, h: number) {
    this.#ey = Math.max(34, (h - 96) / NB_PONTS);
    this.#ex = Math.min((w - 70) / LARG, this.#ey * 0.62);
    this.#ox = (w - this.#ex * LARG) / 2;
    this.#oy = 46;
  }
  #x = (x: number) => this.#ox + x * this.#ex;
  #y = (pont: number) => this.#oy + pont * this.#ey;

  viser(px: number, py: number, w: number, h: number, vue: VueCapitaine): Cible {
    this.#geo(w, h);
    let mieux: { id: number; d: number } | null = null;
    for (const [id, p] of this.#lisse) {
      if (id === 0) continue;
      const d = Math.hypot(p.x - px, p.y - 7 - py);
      if (d < 11 && (!mieux || d < mieux.d)) mieux = { id, d };
    }
    if (mieux) return { type: 'personne', id: mieux.id };
    const x = (px - this.#ox) / this.#ex, pont = Math.floor((py - this.#oy) / this.#ey);
    const l = vue.lieux.find((k) => k.pont === pont && x >= k.x0 && x < k.x1);
    return l ? { type: 'lieu', id: l.id } : null;
  }

  dessiner(c: CanvasRenderingContext2D, w: number, h: number, vue: VueCapitaine, survol: Cible, choix: Cible, temps: number) {
    this.#geo(w, h);
    c.clearRect(0, 0, w, h);
    this.#coque(c);
    for (const l of vue.lieux) {
      const x = this.#x(l.x0), y = this.#y(l.pont), lw = (l.x1 - l.x0) * this.#ex, lh = this.#ey;
      const ici = l.id === vue.position.lieu;
      const vise = (survol?.type === 'lieu' && survol.id === l.id), pris = choix?.type === 'lieu' && choix.id === l.id;
      c.fillStyle = l.puits ? '#0e1417' : ici ? '#2c3b42' : vise ? '#25333a' : '#1b252a';
      c.fillRect(x + 1, y + 1, lw - 2, lh - 2);
      if (l.puits) {
        c.strokeStyle = '#2c3a41'; c.lineWidth = 1; c.beginPath();
        for (let k = 0; k < 5; k++) { const yy = y + lh * (k + 0.5) / 5; c.moveTo(x + lw * 0.3, yy); c.lineTo(x + lw * 0.7, yy); }
        c.moveTo(x + lw * 0.3, y); c.lineTo(x + lw * 0.3, y + lh); c.moveTo(x + lw * 0.7, y); c.lineTo(x + lw * 0.7, y + lh); c.stroke();
      } else {
        c.fillStyle = ici ? '#e8e0cd' : '#93a0a4';
        c.font = `${ici ? 600 : 400} ${lw < 110 ? 12 : 13}px PlexC, sans-serif`;
        c.textBaseline = 'top'; c.textAlign = 'left';
        c.fillText(l.nom, x + 7, y + 5, lw - 12);
      }
      if (pris) { c.strokeStyle = '#e8e0cd'; c.lineWidth = 1.5; c.strokeRect(x + 2, y + 2, lw - 4, lh - 4); }
    }
    this.#gens(c, vue, survol, choix, temps);
  }

  #coque(c: CanvasRenderingContext2D) {
    const g = this.#x(0) - 7, d = this.#x(LARG) + 7, h = this.#y(0) - 4, b = this.#y(NB_PONTS) + 4, m = (g + d) / 2;
    c.strokeStyle = '#4a5d66'; c.lineWidth = 2; c.fillStyle = '#151d21';
    c.beginPath();
    c.moveTo(g, h + 26); c.quadraticCurveTo(g + 4, h - 26, m, h - 36); c.quadraticCurveTo(d - 4, h - 26, d, h + 26);
    c.lineTo(d, b - 8); c.lineTo(m + 34, b + 10); c.lineTo(m + 52, b + 36); c.lineTo(m - 52, b + 36); c.lineTo(m - 34, b + 10); c.lineTo(g, b - 8);
    c.closePath(); c.fill(); c.stroke();
  }

  #gens(c: CanvasRenderingContext2D, vue: VueCapitaine, survol: Cible, choix: Cible, temps: number) {
    const vus = new Set<number>([0]);
    const poser = (id: number, x: number, pont: number, vers: number, montee: number): Point => {
      vus.add(id);
      const but = { x: this.#x(x), y: this.#y(pont + (vers - pont) * montee) + this.#ey - 5 };
      const p = this.#lisse.get(id);
      if (!p || Math.hypot(but.x - p.x, but.y - p.y) > this.#ey * 3) { this.#lisse.set(id, but); return but; }
      p.x += (but.x - p.x) * 0.22; p.y += (but.y - p.y) * 0.22;
      return p;
    };
    for (const p of vue.personnes) {
      const q = poser(p.id, p.x, p.pont, p.versPont, p.montee);
      const vise = (survol?.type === 'personne' && survol.id === p.id) || (choix?.type === 'personne' && choix.id === p.id);
      const haut = p.officier ? 14 : 11, large = p.officier ? 6 : 5;
      c.globalAlpha = p.ici || vise ? 1 : 0.78;
      c.fillStyle = p.dept ? COULEUR_DEPT[p.dept] : '#e8e0cd';
      c.beginPath(); c.roundRect(q.x - large / 2, q.y - haut, large, haut, 2.4); c.fill();
      c.globalAlpha = 1;
      if (vise) { c.strokeStyle = '#e8e0cd'; c.lineWidth = 1.4; c.beginPath(); c.roundRect(q.x - large / 2 - 3, q.y - haut - 3, large + 6, haut + 6, 4); c.stroke(); this.#etiquette(c, p.nom, q.x, q.y - haut - 8); }
    }
    const v = vue.position, q = poser(0, v.x, v.pont, v.versPont, v.montee);
    c.fillStyle = '#e8e0cd'; c.beginPath(); c.roundRect(q.x - 3.5, q.y - 16, 7, 16, 3); c.fill();
    c.strokeStyle = '#c1452f'; c.lineWidth = 2; c.beginPath(); c.ellipse(q.x, q.y, 9 + Math.sin(temps / 500), 3, 0, 0, Math.PI * 2); c.stroke();
    this.#etiquette(c, 'Vous', q.x, q.y - 22);
    for (const id of this.#lisse.keys()) if (!vus.has(id)) this.#lisse.delete(id);
  }

  #etiquette(c: CanvasRenderingContext2D, t: string, x: number, y: number) {
    c.font = '600 13px PlexC, sans-serif'; c.textAlign = 'center'; c.textBaseline = 'alphabetic';
    const w = c.measureText(t).width + 10;
    c.fillStyle = 'rgb(17 23 27 / .88)'; c.fillRect(x - w / 2, y - 12, w, 16);
    c.fillStyle = '#e8e0cd'; c.fillText(t, x, y);
  }
}
