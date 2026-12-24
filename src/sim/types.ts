/** Types de la VÉRITÉ. L'interface ne doit jamais importer ce fichier. */

export const DEPTS = ['nav', 'ing', 'arm', 'ren', 'med', 'sec'] as const;
export type Dept = (typeof DEPTS)[number];

export type LieuId = string;
export type PersonneId = number;
export const CAPITAINE: PersonneId = 0;

export interface Lieu {
  id: LieuId; nom: string; pont: number; x0: number; x1: number; puits: boolean;
}

export type Trait =
  | 'scrupuleux' | 'orgueilleux' | 'anxieux' | 'loyal' | 'ambitieux'
  | 'sec' | 'chaleureux' | 'cynique' | 'pieux' | 'joueur';

export type Activite = 'travaille' | 'mange' | 'dort' | 'flâne' | 'marche' | 'ordre' | 'alité' | 'détenu';

export interface Personne {
  id: PersonneId; prenom: string; nom: string; g: 'f' | 'm';
  dept: Dept | null; officier: boolean;
  traits: Trait[]; competence: number;
  quart: 0 | 1 | 2;
  lieu: LieuId; x: number; chemin: LieuId[]; cibleX: number;
  /** Progression entre deux ponts, de 0 à 1. */
  montee: number;
  activite: Activite; prochainChoix: number;
  fatigue: number; sante: number; moral: number;
  /** Confiance envers le capitaine, de -1 à 1. Jamais montrée telle quelle. */
  confiance: number;
  relations: Record<number, number>;
  vivant: boolean; releve: boolean;
  secret?: string;
  ordre?: number;
  /** Travail en cours, et secondes restantes pour enfiler la combinaison. */
  malade?: boolean;
  travail?: number; preparation?: number; combinaison?: boolean;
  dernierMot?: number; dernierEgard?: number;
  /** Coup de fouet passager après une réprimande. */
  zele?: number;
}

export interface Stocks {
  eau: number; propergol: number; nourriture: number; medicaments: number;
  pieces: number; metal: number; missiles: number; leurres: number; oxygene: number;
}
export type StockId = keyof Stocks;

export const RESEAUX = ['energie', 'air', 'eau', 'donnees'] as const;
export type ReseauId = (typeof RESEAUX)[number];
/** Colonne montante coupée en tronçons entre ponts, plus une branche par lieu. */
export interface Reseau { troncons: boolean[]; coupees: LieuId[] }

export type Charge = 'vie' | 'propulsion' | 'capteurs' | 'armes' | 'confort';
export interface Machine {
  id: string; nom: string; lieu: LieuId; charge: Charge; demande: number;
  /** 1 : neuve. Sous 0.15, elle ne tourne plus. */
  etat: number;
  /** Dernier fait qui explique son état, pour remonter la chaîne des causes. */
  cause: number | null;
  prevenue?: boolean;
}
export interface Milieu {
  pression: number; fumee: number; feu: number; breche: number; cause: number | null;
}

export type TravailType = 'reparer' | 'raccorder' | 'colmater' | 'eteindre' | 'entretenir' | 'fabriquer' | 'secourir';
export interface Travail {
  id: number; type: TravailType; lieu: LieuId; cible: string;
  priorite: 0 | 1 | 2; reste: number; total: number; places: number;
  pieces: number; paye: boolean; creeLe: number; blocage?: string;
}

/** Une décision demandée au capitaine. Ne pas répondre est aussi une réponse. */
export interface Demande {
  id: number; de: PersonneId; t: number; echeance: number; type: string; cible: string;
  texte: string; choix: { id: string; texte: string }[]; defaut: string; reponse?: string;
}

/** Dernier état connu d'un lieu, tel que rapporté par un capteur ou un témoin. */
export interface EtatConnu { t: number; pression: number; fumee: number; feu: number; breche: boolean; source: number }

export interface Vaisseau {
  nom: string;
  machines: Machine[];
  reseaux: Record<ReseauId, Reseau>;
  milieux: Record<LieuId, Milieu>;
  /** Passages scellés, sous la forme "a|b". */
  scelles: string[];
  delestage: Charge[];
  /** Gaz carbonique de tout le bord : 0 sain, 1 mortel. */
  airVicie: number;
  stocks: Stocks;
  /** Ce qu'affichent les capteurs. Peut différer du réel : valeur figée ou trafiquée. */
  jaugeEau: { type: 'juste' } | { type: 'figée'; valeur: number };
  rationnement: boolean;
}

export type Fondement = 'vu' | 'capteur' | 'ouï-dire';
/** Auteur d'un rapport : une personne, le capitaine (0) ou l'IA (-1). */
export const IA_AUTEUR = -1;

export interface Rapport {
  id: number; t: number; tObs: number;
  sujet: string; valeur: number | null; texte: string;
  auteur: number; fondement: Fondement;
  /** Fait qui explique la fausseté, si le rapport est mensonger. Jamais transmis à l'interface. */
  mensonge?: number;
  important?: boolean;
}

/** Entrée de la chronique causale : ce qui s'est vraiment passé, et pourquoi. */
export interface Fait {
  id: number; t: number; texte: string; causes: number[];
  acteurs: PersonneId[]; secret: boolean; grave?: boolean;
}

export interface Hypothese { id: string; quoi: string; qui?: PersonneId }

export interface Trace {
  id: string; genre: 'lieu' | 'temoin' | 'capteur';
  lieu?: LieuId; temoin?: PersonneId;
  texte: string;
  /** Hypothèses que la trace soutient. */
  designe: string[];
  trouvee?: number; via?: number;
}

export interface Affaire {
  id: string; titre: string; question: string; ouverteLe: number;
  hypotheses: Hypothese[]; vraie: string;
  traces: Trace[];
  fait: number;
  conclusion?: { hypothese: string; t: number; juste: boolean };
  erreurs: number;
  aveu?: number;
}

export type OrdreType = 'verifier';
export interface Ordre {
  id: number; type: OrdreType; cible: LieuId;
  executant: PersonneId; donneLe: number; reste: number; fini: boolean;
}

export type ActiviteCapitaine =
  | { type: 'marche' }
  | { type: 'inspecte'; lieu: LieuId; reste: number; total: number }
  | { type: 'equipe'; reste: number; total: number };

export interface LigneDialogue { qui: number; texte: string; ton?: 'signe' }
export interface Conversation { avec: number; enPersonne: boolean; lignes: LigneDialogue[]; close?: boolean }

export interface Fin { type: string; titre: string; t: number; cause: number }

export interface Etat {
  version: number; graine: number; alea: number;
  t: number; pas: number;
  /** 'quart' : une matinée, avec bilan. 'voyage' : la traversée complète. */
  mode: 'quart' | 'voyage';
  vaisseau: Vaisseau;
  personnes: Personne[];
  capitaine: { activite?: ActiviteCapitaine };
  chronique: Fait[]; rapports: Rapport[]; affaires: Affaire[]; ordres: Ordre[];
  travaux: Travail[]; demandes: Demande[];
  connus: Record<LieuId, EtatConnu>;
  machinesConnues: Record<string, { t: number; etat: number; source: number }>;
  prochainIncident: number; incidents: number;
  conversation?: Conversation;
  prochainsRapports: Record<Dept, number>;
  fluxEau: { taux: number; cause: number | null };
  malades: { nombre: number; taux: number; cause: number | null };
  derniereInspection?: { lieu: LieuId; t: number; textes: string[] };
  fin?: Fin;
}
