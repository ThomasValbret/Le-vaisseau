import type { Partie, VueCapitaine } from '../partie';

/** Un robot joue avec les mêmes droits qu'un humain : la vue du capitaine et les commandes. */
export type Robot = (p: Partie) => void;
export interface Bilan { robot: string; graine: number; fin: string | null; heures: number; morts: number; pas: number }

/** Accorde à chaque officier la première réponse proposée : la plus prudente. */
const repondre = (p: Partie) => { for (const d of p.vue().demandes) p.commander({ type: 'repondre', demande: d.id, choix: d.choix[0].id }); };
const attendre = (p: Partie, quand: (v: VueCapitaine) => boolean, max = 1200) => {
  for (let i = 0; i < max; i += 3) { if (p.vue().bilan || quand(p.vue())) return; repondre(p); p.avancer(3); }
};
const visiter = (p: Partie, lieu: string) => {
  if (p.vue().position.lieu !== lieu) { p.commander({ type: 'aller', lieu }); attendre(p, (v) => !v.activite); }
  p.commander({ type: 'inspecter' }); attendre(p, (v) => !v.activite);
};

/** Lit les indices comme un joueur : par les mots, sans accès à la vérité. */
function deduire(v: VueCapitaine, id: string): { hypothese: string; points: number; marge: number } {
  const a = v.affaires.find((x) => x.id === id)!;
  const texte = a.indices.map((i) => i.texte).join(' ');
  const notes = a.hypotheses.map((h) => {
    const qui = h.qui === undefined ? undefined : v.personnes.find((p) => p.id === h.qui)?.nom;
    let points = qui ? texte.split(qui).length - 1 : 0;
    if (h.id === 'panne' && /tartre|cloison/.test(texte)) points += 2;
    if (h.id === 'med' && /périmé|conforme/.test(texte)) points += 2;
    if (h.id === 'ing' && /citerne|scellé du compteur/.test(texte)) points += 1;
    return { hypothese: h.id, points };
  });
  notes.sort((x, y) => y.points - x.points);
  return { ...notes[0], marge: notes[0].points - (notes[1]?.points ?? 0) };
}

/** Signe quand deux indices concordent et devancent nettement les autres pistes. */
function trancher(p: Partie) {
  for (const a of p.vue().affaires) {
    if (a.conclusion) continue;
    const d = deduire(p.vue(), a.id);
    if (d.points < 2 || d.marge < 1) continue;
    p.commander({ type: 'conclure', affaire: a.id, hypothese: d.hypothese });
    const s = p.vue().affaires.find((x) => x.id === a.id)!.sortAttendu;
    if (s) p.commander({ type: 'sort', affaire: a.id, choix: s.retournable ? 'retourner' : 'relever' });
  }
}

/** Fait sa ronde, interroge, et ne signe que ce qu'il a recoupé. */
export const prudent: Robot = (p) => {
  const registres = () => { p.commander({ type: 'parler', avec: -1 }); p.commander({ type: 'dire', sujet: { type: 'ia_acces' } }); p.commander({ type: 'raccrocher' }); };
  registres();
  for (let tour = 0; tour < 4; tour++) {
    for (const l of ['infirmerie', 'regulation', 'reservoir', 'hangar', 'serre', 'detection', 'missiles', 'securite', 'q_officiers']) {
      if (p.vue().bilan) return;
      visiter(p, l); trancher(p);
    }
    registres();
    for (const q of p.vue().personnes) {
      if (p.vue().bilan) return;
      p.commander({ type: 'parler', avec: q.id }); p.commander({ type: 'dire', sujet: { type: 'remarque' } }); p.commander({ type: 'raccrocher' });
    }
    trancher(p);
    attendre(p, (v) => !!v.bilan, 1500);
  }
};

/** Croit le premier venu, signe tout de suite, ne vérifie rien. */
export const negligent: Robot = (p) => {
  p.commander({ type: 'conclure', affaire: 'eau', hypothese: 'med' });
  if (p.vue().affaires[0].sortAttendu) p.commander({ type: 'sort', affaire: 'eau', choix: 'cellule' });
};

/** Fait n'importe quoi. Sert à débusquer les plantages. */
export const hasardeux = (graine: number): Robot => (p) => {
  let x = graine >>> 0 || 1;
  const de = (n: number) => { x = (Math.imul(x, 1103515245) + 12345) >>> 0; return (x >>> 8) % n; };
  for (let i = 0; i < 120; i++) {
    const v = p.vue();
    if (v.bilan) return;
    const lieu = v.lieux[de(v.lieux.length)].id, qui = v.personnes[de(v.personnes.length)].id;
    switch (de(18)) {
      case 0: p.commander({ type: 'aller', lieu }); break;
      case 1: p.commander({ type: 'inspecter' }); break;
      case 2: p.commander({ type: 'parler', avec: de(8) ? qui : -1 }); break;
      case 3: case 4: { const s = v.conversation?.sujets; if (s?.length) p.commander({ type: 'dire', sujet: s[de(s.length)].sujet }); break; }
      case 5: p.commander({ type: 'envoyer', qui, lieu }); break;
      case 6: p.commander({ type: 'convoquer', qui }); break;
      case 7: p.commander({ type: 'rationner', oui: !!de(2) }); break;
      case 9: p.commander({ type: 'sceller', lieu, oui: !!de(2) }); break;
      case 10: if (!de(6)) p.commander({ type: 'vider', lieu }); break;
      case 11: p.commander({ type: 'equiper' }); break;
      case 12: if (v.travaux.length) { const t = v.travaux[de(v.travaux.length)]; p.commander(de(2) ? { type: 'aider', travail: t.id } : { type: 'priorite', travail: t.id, priorite: de(3) as 0 | 1 | 2 }); } break;
      case 13: p.commander({ type: 'fabriquer' }); break;
      case 14: { const c = v.energie.charges[de(5)]; p.commander({ type: 'delester', charge: c.id, oui: !c.coupee }); break; }
      case 15: for (const d of v.demandes) p.commander({ type: 'repondre', demande: d.id, choix: d.choix[de(d.choix.length)].id }); break;
      case 16: p.commander({ type: 'enqueter', par: v.personnes[de(v.personnes.length)].id, cible: qui }); break;
      case 17: { const d = v.personnes.find((x) => x.detenu); if (d) p.commander({ type: 'liberer', qui: d.id }); break; }
      case 8: {
        const a = v.affaires[de(v.affaires.length)];
        if (a.sortAttendu) p.commander({ type: 'sort', affaire: a.id, choix: (['couvrir', 'blamer', 'relever', 'cellule', 'retourner'] as const)[de(5)] });
        else if (!a.conclusion && !de(4)) p.commander({ type: 'conclure', affaire: a.id, hypothese: a.hypotheses[de(a.hypotheses.length)].id });
      }
    }
    p.avancer(de(90));
  }
};

export const ROBOTS: Record<string, (g: number) => Robot> = { prudent: () => prudent, négligent: () => negligent, hasardeux };
