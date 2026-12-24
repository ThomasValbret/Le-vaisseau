import type { Lieu, LieuId, Personne } from './types';

export const LARGEUR = 30;
export const PUITS_G = 14;
export const PUITS_D = 16;
export const CENTRE_PUITS = 15;

/** Le vaisseau est une tour : la poussée fait la gravité, la proue est en haut. */
const PONTS: [string, string, number, number][][] = [
  [['detection', 'Détection', 0, 14], ['leurres', 'Leurres et sondes', 16, 30]],
  [['renseignement', 'Renseignement', 0, 8], ['coffre', 'Pièces scellées', 8, 14], ['coeur_ia', "Cœur de l'IA", 16, 30]],
  [['passerelle', 'Passerelle', 0, 14], ['cabine', 'Votre cabine', 16, 22], ['salon', 'Salon', 22, 30]],
  [['q_officiers', 'Officiers', 0, 14], ['mess', 'Mess', 16, 30]],
  [['q_babord', 'Quartiers bâbord', 0, 14], ['cuisine', 'Cuisine', 16, 22], ['serre', 'Serre', 22, 30]],
  [['infirmerie', 'Infirmerie', 0, 14], ['q_tribord', 'Quartiers tribord', 16, 30]],
  [['securite', 'Sécurité', 0, 8], ['cellule', 'Cellule', 8, 14], ['regulation', 'Régulation air et eau', 16, 30]],
  [['reservoir', "Réservoir d'eau", 0, 14], ['magasin', 'Magasin', 16, 30]],
  [['missiles', 'Missiles', 0, 14], ['laser', 'Batterie laser', 16, 30]],
  [['atelier', 'Atelier', 0, 14], ['hangar', 'Hangar et sas', 16, 30]],
  [['machines', 'Machines', 0, 14], ['radiateurs', 'Pompes des radiateurs', 16, 30]],
  [['reacteur', 'Réacteur', 0, 14], ['moteur', 'Moteur', 16, 30]],
];

export const NB_PONTS = PONTS.length;

export const LIEUX: Lieu[] = PONTS.flatMap((pieces, pont) => [
  ...pieces.map(([id, nom, x0, x1]) => ({ id, nom, pont, x0, x1, puits: false })),
  { id: `puits_${pont}`, nom: `Puits, pont ${pont + 1}`, pont, x0: PUITS_G, x1: PUITS_D, puits: true },
]);

const PAR_ID = new Map(LIEUX.map((l) => [l.id, l]));

export function lieu(id: LieuId): Lieu {
  const l = PAR_ID.get(id);
  if (!l) throw new Error(`Lieu inconnu : ${id}`);
  return l;
}

/** Lieux d'un pont, de gauche à droite, puits compris. */
export const surPont = (pont: number) => LIEUX.filter((l) => l.pont === pont).sort((a, b) => a.x0 - b.x0);

/** Paires de lieux reliés par une porte ou une trappe. */
export const PASSAGES: [LieuId, LieuId][] = [];
for (let p = 0; p < NB_PONTS; p++) {
  const l = surPont(p);
  for (let i = 0; i + 1 < l.length; i++) PASSAGES.push([l[i].id, l[i + 1].id]);
  if (p + 1 < NB_PONTS) PASSAGES.push([`puits_${p}`, `puits_${p + 1}`]);
}

const VOISINS = new Map<LieuId, LieuId[]>(LIEUX.map((l) => [l.id, []]));
for (const [a, b] of PASSAGES) {
  VOISINS.get(a)!.push(b);
  VOISINS.get(b)!.push(a);
}
export const voisins = (id: LieuId) => VOISINS.get(id)!;

/** Plus court chemin, départ exclu. `franchissable` peut interdire un passage. */
export function chemin(
  de: LieuId, vers: LieuId, franchissable: (a: LieuId, b: LieuId) => boolean = () => true,
): LieuId[] | null {
  if (de === vers) return [];
  const venu = new Map<LieuId, LieuId>([[de, de]]);
  const file = [de];
  while (file.length) {
    const a = file.shift()!;
    for (const b of voisins(a)) {
      if (venu.has(b) || !franchissable(a, b)) continue;
      venu.set(b, a);
      if (b === vers) {
        const r = [b];
        let c = a;
        while (c !== de) { r.unshift(c); c = venu.get(c)!; }
        return r;
      }
      file.push(b);
    }
  }
  return null;
}

/** Unités par seconde. Lent à dessein : aller voir doit coûter (écart assumé, voir Notion). */
export const VITESSE_MARCHE = 0.15;
/** Secondes pour franchir une trappe et une échelle. */
export const DUREE_PONT = 45;

/** Avance une personne le long de son chemin. Renvoie vrai si elle est arrivée. */
export function avancerPersonne(p: Personne, dt: number, facteur = 1): boolean {
  let reste = dt * facteur;
  for (let garde = 0; garde < 64 && reste > 1e-9; garde++) {
    const ici = lieu(p.lieu);
    const suivant = p.chemin.length ? lieu(p.chemin[0]) : null;
    if (suivant && suivant.puits && ici.puits) {
      const d = Math.abs(p.x - CENTRE_PUITS) / VITESSE_MARCHE;
      if (d > 0 && p.montee === 0) {
        if (d > reste) { p.x += Math.sign(CENTRE_PUITS - p.x) * reste * VITESSE_MARCHE; return false; }
        p.x = CENTRE_PUITS; reste -= d;
      }
      const besoin = (1 - p.montee) * DUREE_PONT;
      if (besoin > reste) { p.montee += reste / DUREE_PONT; return false; }
      reste -= besoin; p.montee = 0; p.lieu = suivant.id; p.chemin.shift();
      continue;
    }
    const cible = suivant ? (suivant.x0 >= ici.x1 ? ici.x1 : ici.x0) : p.cibleX;
    const d = Math.abs(cible - p.x) / VITESSE_MARCHE;
    if (d > reste) { p.x += Math.sign(cible - p.x) * reste * VITESSE_MARCHE; return false; }
    p.x = cible; reste -= d;
    if (!suivant) return true;
    p.lieu = suivant.id; p.chemin.shift();
  }
  return p.chemin.length === 0 && Math.abs(p.x - p.cibleX) < 1e-6;
}

/** Durée du trajet en secondes, pour l'annoncer au joueur avant qu'il s'engage. */
export function dureeTrajet(p: Personne, vers: LieuId): number {
  const c = chemin(p.lieu, vers);
  if (!c) return Infinity;
  const l = lieu(vers);
  const fantome = { ...p, chemin: c, cibleX: (l.x0 + l.x1) / 2 };
  let t = 0;
  while (!avancerPersonne(fantome, 5) && t < 7200) t += 5;
  return t;
}
