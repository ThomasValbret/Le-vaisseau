import { useEffect, useRef, useState } from 'preact/hooks';
import type { VueCapitaine } from '../savoir/vue';
import { Coupe, type Calque, type Cible } from './coupe';

export function Scene({ vue, choix, choisir, calque }: { vue: VueCapitaine; choix: Cible; calque: Calque; choisir: (c: Cible) => void }) {
  const toile = useRef<HTMLCanvasElement>(null);
  const coupe = useRef(new Coupe());
  const [survol, setSurvol] = useState<Cible>(null);
  const etat = useRef({ vue, choix, survol, calque });
  etat.current = { vue, choix, survol, calque };

  useEffect(() => {
    let image = 0;
    const tour = (n: number) => {
      const t = toile.current!, w = t.clientWidth, h = t.clientHeight, k = devicePixelRatio || 1;
      if (t.width !== Math.round(w * k) || t.height !== Math.round(h * k)) { t.width = Math.round(w * k); t.height = Math.round(h * k); }
      const c = t.getContext('2d')!;
      c.setTransform(k, 0, 0, k, 0, 0);
      const s = etat.current;
      coupe.current.dessiner(c, w, h, s.vue, s.survol, s.choix, n, s.calque);
      image = requestAnimationFrame(tour);
    };
    image = requestAnimationFrame(tour);
    return () => cancelAnimationFrame(image);
  }, []);

  const viser = (e: MouseEvent) => {
    const r = toile.current!.getBoundingClientRect();
    return coupe.current.viser(e.clientX - r.left, e.clientY - r.top, r.width, r.height, vue);
  };
  return <canvas ref={toile} aria-label="Coupe du vaisseau" style={{ cursor: survol ? 'pointer' : 'default' }}
    onMouseMove={(e) => { const c = viser(e); if (c?.type !== survol?.type || c?.id !== survol?.id) setSurvol(c); }}
    onMouseLeave={() => setSurvol(null)} onClick={(e) => choisir(viser(e))} />;
}
