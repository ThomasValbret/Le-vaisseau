import { useEffect, useRef, useState } from 'preact/hooks';
import type { Commande, VueCapitaine, VueConversation } from '../savoir/vue';
import { COULEUR_DEPT, type Cible } from './coupe';

type Commander = (c: Commande) => boolean;

export function Rapports({ vue }: { vue: VueCapitaine }) {
  return <>{vue.fil.map((r) => (
    <article key={r.id} class={`fiche ${r.important ? '' : 'banale'}`}>
      <header><span><b>{r.auteur}</b>{r.service && `, ${r.service}`}</span><time>{r.heure}</time></header>
      <p>{r.texte}</p>
      <footer>{r.fondement}{r.observe && `, ${r.observe}`}</footer>
    </article>
  ))}</>;
}

export function Conversation({ vue, c, commander }: { vue: VueCapitaine; c: VueConversation; commander: Commander }) {
  const bas = useRef<HTMLDivElement>(null);
  useEffect(() => { bas.current?.scrollTo({ top: 1e6 }); }, [c.lignes.length]);
  return (
    <section class="dialogue">
      <div class="tete">
        <div><h3>{c.nom}</h3><span class="sourd">{c.role}. {c.enPersonne ? 'Face à face.' : 'Par interphone : vous ne voyez pas son visage.'}</span></div>
        <button data-test="raccrocher" onClick={() => commander({ type: 'raccrocher' })}>Terminer</button>
      </div>
      <div class="lignes" ref={bas}>{c.lignes.map((l, i) => <div key={i} class={l.qui}>{l.texte}</div>)}{c.close && <div class="signe">La conversation est finie : vous n'êtes plus au même endroit.</div>}</div>
      <div class="sujets">
        {c.sujets.map((s) => <button key={s.texte} onClick={() => commander({ type: 'dire', sujet: s.sujet })}>{s.texte}</button>)}
        <span class="sourd">Chaque échange prend une minute. Il est {vue.heure.slice(3)}.</span>
      </div>
    </section>
  );
}

const SORTS = [
  { id: 'couvrir', nom: 'Garder le secret', effet: 'Vous serez deux à savoir' },
  { id: 'blamer', nom: 'Blâme au journal', effet: 'Garde son poste' },
  { id: 'relever', nom: 'Relever de ses fonctions', effet: 'Son second prend le service' },
  { id: 'cellule', nom: 'Mettre en cellule', effet: 'Ses proches ne pardonneront pas' },
] as const;

export function Affaires({ vue, commander }: { vue: VueCapitaine; commander: Commander }) {
  const [choix, setChoix] = useState<Record<string, string>>({});
  if (!vue.affaires.length) return <p class="sourd">Aucune affaire en cours.</p>;
  return <>{vue.affaires.map((a) => (
    <section key={a.id} class="affaire">
      <div><h2>{a.titre}</h2><p class="sourd">{a.question}</p></div>
      <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
        <h3>Indices</h3>
        {a.indices.length === 0 && <p class="sourd">Aucun pour l'instant. Inspectez des lieux, parlez en personne, demandez ses registres à l'IA.</p>}
        {a.indices.map((i) => <div key={i.id} class="indice">{i.texte}<small>{i.source}, {i.heure}</small></div>)}
      </div>
      {a.sortAttendu ? <div class="affaire">
        <h3>Que faire {/^[aeiouyéèêh]/i.test(a.sortAttendu.nom) ? "d'" : 'de '}{a.sortAttendu.nom} ?</h3>
        {SORTS.map((s) => <button key={s.id} data-test={`sort-${s.id}`} onClick={() => commander({ type: 'sort', affaire: a.id, choix: s.id })}>{s.nom}<br /><span class="sourd">{s.effet}</span></button>)}
      </div> : a.conclusion ? <p>Signé à {a.conclusion.heure} : {a.conclusion.texte}.</p> : <div>
        <h3>Votre conclusion</h3>
        <p class="sourd">Signée au journal, elle engage votre nom et déclenche des actes. Une erreur se paiera.</p>
        <div role="radiogroup" style={{ margin: '8px 0 12px' }}>
          {a.hypotheses.map((h) => <label key={h.id} class="hyp"><input type="radio" name={a.id} checked={choix[a.id] === h.id} onChange={() => setChoix({ ...choix, [a.id]: h.id })} data-test={`hyp-${h.id}`} /><span>{h.texte}</span></label>)}
        </div>
        <button class="cire" data-test="signer" disabled={!choix[a.id]} onClick={() => commander({ type: 'conclure', affaire: a.id, hypothese: choix[a.id] })}>Signer au journal de bord</button>
      </div>}
    </section>
  ))}</>;
}

export function Equipage({ vue, choisir }: { vue: VueCapitaine; choisir: (c: Cible) => void }) {
  const liste = [...vue.personnes].sort((a, b) => Number(b.officier) - Number(a.officier) || (a.dept ?? '').localeCompare(b.dept ?? '') || a.nom.localeCompare(b.nom));
  return <div>{liste.map((p) => (
    <button key={p.id} class="personne" onClick={() => choisir({ type: 'personne', id: p.id })}>
      <span><i class="point" style={{ background: p.dept ? COULEUR_DEPT[p.dept] : '#e8e0cd' }} />{p.nom}<small>{p.role}</small></span>
      <small style={{ textAlign: 'right' }}>{p.nomLieu}<br />{p.etat}</small>
    </button>
  ))}</div>;
}
