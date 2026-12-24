import type { VueCapitaine, VueLieu } from '../savoir/vue';

export const COULEUR_DEPT: Record<string, string> = {
  nav: '#8fb4d6', ing: '#d9a05b', arm: '#cf6f5c', ren: '#a99bd0', med: '#7fb69c', sec: '#c9c27a',
};
const NB_PONTS = 12, LARG = 30;
type Point = { x: number; y: number };
export type Calque = 'aucun' | 'energie' | 'air' | 'eau' | 'donnees';
const COULEUR_RESEAU = { energie: '#e2c04a', air: '#a9cfe0', eau: '#5f9fd0', donnees: '#a99bd0' } as const;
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

  dessiner(c: CanvasRenderingContext2D, w: number, h: number, vue: VueCapitaine, survol: Cible, choix: Cible, temps: number, calque: Calque = 'aucun') {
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
      this.#milieu(c, l, x, y, lw, lh, temps);
      if (calque !== 'aucun') {
        c.fillStyle = l.reseaux[calque] ? COULEUR_RESEAU[calque] : '#c1452f';
        c.globalAlpha = l.reseaux[calque] ? 0.13 : 0.4; c.fillRect(x + 1, y + 1, lw - 2, lh - 2); c.globalAlpha = 1;
        if (l.puits && l.pont < NB_PONTS - 1) {
          const ok = vue.troncons[calque][l.pont];
          c.strokeStyle = ok ? COULEUR_RESEAU[calque] : '#c1452f'; c.lineWidth = 3; c.setLineDash(ok ? [] : [3, 5]);
          c.beginPath(); c.moveTo(x + lw / 2, y + lh / 2); c.lineTo(x + lw / 2, y + lh * 1.5); c.stroke(); c.setLineDash([]);
        }
      }
      if (pris) { c.strokeStyle = '#e8e0cd'; c.lineWidth = 1.5; c.strokeRect(x + 2, y + 2, lw - 4, lh - 4); }
    }
    this.#gens(c, vue, survol, choix, temps);
  }

  #milieu(c: CanvasRenderingContext2D, l: VueLieu, x: number, y: number, lw: number, lh: number, temps: number) {
    const bas = y + lh - 5;
    let mx = x + lw - 12;
    for (const m of [...l.machines].reverse()) {
      const large = 26, haut = lh * 0.42;
      mx -= large + 5;
      c.strokeStyle = m.niveau <= 0.15 ? '#c1452f' : m.niveau < 0.55 ? '#e2a240' : '#55707b';
      c.fillStyle = m.tourne ? '#2f4048' : '#161e22'; c.lineWidth = 1.2;
      c.beginPath(); c.roundRect(mx, bas - haut, large, haut, 3); c.fill(); c.stroke();
      c.fillStyle = m.niveau <= 0.15 ? '#c1452f' : m.niveau < 0.55 ? '#e2a240' : '#7fb69c';
      c.fillRect(mx + 4, bas - 6, (large - 8) * m.niveau, 2.5);
      if (m.tourne) { c.fillStyle = '#d9cfb6'; c.beginPath(); c.arc(mx + 6, bas - haut + 6, 1.8, 0, 7); c.fill(); }
    }
    const k = l.connu;
    if (!k) return;
    if (k.fumee > 0.02) { c.fillStyle = `rgb(150 150 145 / ${Math.min(0.6, k.fumee * 0.7)})`; c.fillRect(x + 1, y + 1, lw - 2, lh - 2); }
    if (k.pression < 0.95) { c.fillStyle = `rgb(4 7 10 / ${(1 - k.pression) * 0.8})`; c.fillRect(x + 1, y + 1, lw - 2, lh - 2); }
    if (k.feu > 0.02) {
      const n = Math.ceil(lw / 13);
      for (let i = 0; i < n; i++) {
        const fx = x + 6 + (i + 0.5) * (lw - 12) / n;
        const f = lh * 0.85 * k.feu * (0.65 + 0.35 * Math.sin(temps / 130 + i * 2.4 + l.pont));
        for (const [r, coul] of [[1, '#c1452f'], [0.6, '#e9963a'], [0.3, '#f6dd8e']] as const) {
          c.fillStyle = coul; c.beginPath(); c.moveTo(fx - 6 * r, bas + 3); c.quadraticCurveTo(fx - 4 * r, bas - f * r * 0.5, fx, bas + 3 - f * r); c.quadraticCurveTo(fx + 4 * r, bas - f * r * 0.5, fx + 6 * r, bas + 3); c.fill();
        }
      }
    }
    if (k.breche) { const g = x < 400 ? x + 2 : x + lw - 2; c.strokeStyle = '#8fb4d6'; c.lineWidth = 2; c.beginPath(); for (let i = 0; i < 3; i++) { const yy = y + lh * (0.35 + i * 0.2); c.moveTo(x + lw / 2, yy); c.lineTo(g, yy + Math.sin(temps / 90 + i) * 3); } c.globalAlpha = 0.5; c.stroke(); c.globalAlpha = 1; }
    if (!k.frais) {
      c.fillStyle = 'rgb(17 23 27 / .55)'; c.fillRect(x + 1, y + 1, lw - 2, lh - 2);
      c.fillStyle = '#93a0a4'; c.font = '400 12px PlexC, sans-serif'; c.textAlign = 'left'; c.fillText(l.puits ? '?' : `Sans nouvelles, ${k.age}`, x + 7, y + 21, lw - 12);
    }
    if (l.scelle) { c.strokeStyle = '#e2a240'; c.lineWidth = 3; c.strokeRect(x + 2.5, y + 2.5, lw - 5, lh - 5); }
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
