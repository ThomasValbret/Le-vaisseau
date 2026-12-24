import { construireVue, type VueCapitaine } from './savoir/vue';
import { executer, type Commande, type Resultat } from './sim/commandes';
import { VERSION, creerEtat } from './sim/generation';
import { avancer } from './sim/moteur';
import type { Etat } from './sim/types';

interface Trace { pas: number; commande: Commande }
interface Sauvegarde { format: 'le-vaisseau'; version: number; etat: Etat; journal: Trace[] }

/** Façade unique entre l'interface et la simulation. L'interface ne touche rien d'autre. */
export class Partie {
  #etat: Etat;
  #journal: Trace[];

  private constructor(etat: Etat, journal: Trace[]) { this.#etat = etat; this.#journal = journal; }

  static nouvelle(graine: number) { return new Partie(creerEtat(graine), []); }

  static charger(texte: string): Partie {
    const s = JSON.parse(texte) as Sauvegarde;
    if (s.format !== 'le-vaisseau') throw new Error("Ce fichier n'est pas une sauvegarde du Vaisseau.");
    if (s.version !== VERSION) throw new Error(`Sauvegarde de version ${s.version}, version attendue : ${VERSION}.`);
    return new Partie(s.etat, s.journal);
  }

  /** Rejoue une partie depuis sa graine et son journal de commandes. */
  static rejouer(graine: number, journal: readonly Trace[], pasFinal: number): Partie {
    const p = Partie.nouvelle(graine);
    for (const { pas, commande } of journal) { p.avancer(pas - p.#etat.pas); p.commander(commande); }
    p.avancer(pasFinal - p.#etat.pas);
    return p;
  }

  commander(commande: Commande): Resultat {
    this.#journal.push({ pas: this.#etat.pas, commande: structuredClone(commande) });
    return executer(this.#etat, commande);
  }
  avancer(pas: number) { avancer(this.#etat, pas); }
  vue(): VueCapitaine { return construireVue(this.#etat); }
  sauver(): string {
    return JSON.stringify({ format: 'le-vaisseau', version: VERSION, etat: this.#etat, journal: this.#journal } satisfies Sauvegarde);
  }
  get journal(): readonly Trace[] { return this.#journal; }
  get pas() { return this.#etat.pas; }
}
export type { Commande, Resultat, VueCapitaine };
