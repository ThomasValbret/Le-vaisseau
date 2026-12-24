import { useState } from 'preact/hooks';
import type { Commande, VueCapitaine, VueLieu } from '../savoir/vue';
import type { Cible } from './coupe';

interface Props { vue: VueCapitaine; choix: Cible; commander: (c: Commande) => boolean }

export function Selection({ vue, choix, commander }: Props) {
  if (choix?.type === 'personne') return <Personne vue={vue} id={choix.id} commander={commander} />;
  return <Lieu vue={vue} id={choix?.type === 'lieu' ? choix.id : vue.position.lieu} commander={commander} />;
}

function Lieu({ vue, id, commander }: { vue: VueCapitaine; id: string; commander: Props['commander'] }) {
  const [qui, setQui] = useState('');
  const l = vue.lieux.find((x) => x.id === id)!;
  const ici = id === vue.position.lieu;
  const presents = vue.personnes.filter((p) => p.lieu === id);
  const libres = vue.personnes.filter((p) => p.peutAgir).sort((a, b) => Number(b.officier) - Number(a.officier) || a.nom.localeCompare(b.nom));
  const occupe = !!vue.activite;
  return (
    <section class="selection">
      <div><h3>{l.nom}</h3><span class="sourd">Pont {l.pont + 1}{ici ? ', vous y êtes' : `, à ${l.trajet} de marche`}</span></div>
      {ici && vue.inspection?.lieu === l.nom && <div class="trouvailles">{vue.inspection.textes.length ? vue.inspection.textes.map((t) => <p key={t}>{t}</p>) : <p>Vous avez tout regardé. Rien d'anormal.</p>}</div>}
      {presents.length > 0 && <span class="sourd">{ici ? 'Avec vous' : 'Badges présents'} : {presents.map((p) => p.nom).join(', ')}</span>}
      <div class="actions">
        {!ici && <button data-test="aller" onClick={() => commander({ type: 'aller', lieu: id })}>Y aller</button>}
        {ici && !l.puits && <button data-test="inspecter" disabled={occupe} onClick={() => commander({ type: 'inspecter' })}>Inspecter (12 min)</button>}
        {id === 'coeur_ia' && <button onClick={() => commander({ type: 'parler', avec: -1 })}>Parler à l'IA</button>}
      </div>
      <Etat l={l} />
      <div class="actions">
        {ici && <button disabled={occupe} onClick={() => commander({ type: 'equiper' })}>{vue.combinaison ? 'Retirer la combinaison' : 'Enfiler une combinaison (3 min)'}</button>}
        <button onClick={() => commander({ type: 'sceller', lieu: id, oui: !l.scelle })}>{l.scelle ? 'Rouvrir les portes' : 'Sceller les portes'}</button>
        {!l.puits && (l.connu?.feu ?? 0) > 0.02 && <button class="cire" onClick={() => { if (!presents.length || confirm(`${presents.map((p) => p.nom).join(', ')} : à l'intérieur selon les badges. Vider l'air quand même ?`)) commander({ type: 'vider', lieu: id }); }}>Vider l'air dans l'espace</button>}
      </div>
      {!l.puits && !ici && <div class="rangee">
        <select value={qui} onChange={(e) => setQui(e.currentTarget.value)} aria-label="Personne à envoyer">
          <option value="">Envoyer quelqu'un vérifier...</option>
          {libres.map((p) => <option key={p.id} value={p.id}>{p.nom} ({p.role})</option>)}
        </select>
        <button disabled={!qui} onClick={() => { if (commander({ type: 'envoyer', qui: Number(qui), lieu: id })) setQui(''); }}>Envoyer</button>
      </div>}
    </section>
  );
}

function Etat({ l }: { l: VueLieu }) {
  const k = l.connu, lignes: string[] = [];
  if (k) {
    if (k.feu > 0.02) lignes.push(k.feu > 0.6 ? 'Brasier' : k.feu > 0.25 ? 'Incendie' : 'Départ de feu');
    if (k.breche) lignes.push('Brèche');
    if (k.pression < 0.95) lignes.push(`Pression ${Math.round(k.pression * 100)}\u00a0%`);
    if (k.fumee > 0.1) lignes.push(k.fumee > 0.45 ? 'Fumée toxique' : 'Fumée');
  }
  const manque = (['energie', 'air', 'eau', 'donnees'] as const).filter((r) => !l.reseaux[r]).map((r) => ({ energie: 'énergie', air: 'air', eau: 'eau', donnees: 'données' })[r]);
  return <>
    {l.machines.map((m) => <span key={m.id} class={m.niveau < 0.55 ? 'alerte' : 'sourd'}>{m.nom} : {m.etat}{!m.tourne && m.niveau > 0.15 ? ', sans courant' : ''}{m.age && ` (${m.age})`}</span>)}
    {lignes.length > 0 && <span class="alerte">{lignes.join('. ')}. {!k!.frais && `Dernières nouvelles ${k!.age}.`}</span>}
    {manque.length > 0 && <span class="alerte">Réseau coupé : {manque.join(', ')}.</span>}
  </>;
}

function Personne({ vue, id, commander }: { vue: VueCapitaine; id: number; commander: Props['commander'] }) {
  const [par, setPar] = useState('');
  const p = vue.personnes.find((x) => x.id === id);
  if (!p) return <section class="selection"><span class="sourd">Cette personne n'est plus.</span></section>;
  return (
    <section class="selection">
      <div><h3>{p.nom}</h3><span class="sourd">{p.role}. {p.ici ? 'Avec vous.' : `Badge : ${p.nomLieu}.`} {p.etat}</span></div>
      {p.secretConnu && <span class="alerte">Vous savez : {p.nom} {p.secretConnu}.</span>}
      {p.traits.length > 0 && <span class="sourd">On dit : {p.traits.join(', ')}.</span>}
      <div class="actions">
        <button data-test="parler" onClick={() => commander({ type: 'parler', avec: id })}>{p.ici ? 'Parler' : 'Appeler (interphone)'}</button>
        {!p.ici && <button onClick={() => commander({ type: 'aller', lieu: p.lieu })}>Aller à sa rencontre</button>}
        {!p.ici && p.peutAgir && <button onClick={() => commander({ type: 'convoquer', qui: id })}>Convoquer</button>}
        {p.detenu && <button onClick={() => commander({ type: 'liberer', qui: id })}>Libérer</button>}
      </div>
      {p.officier && !p.secretConnu && <div class="rangee">
        <select value={par} onChange={(e) => setPar(e.currentTarget.value)} aria-label="Enquêteur">
          <option value="">Faire enquêter par...</option>
          {vue.personnes.filter((x) => x.peutAgir && x.id !== id && (x.dept === 'ren' || x.dept === 'sec')).map((x) => <option key={x.id} value={x.id}>{x.nom} ({x.role})</option>)}
        </select>
        <button disabled={!par} onClick={() => { if (commander({ type: 'enqueter', par: Number(par), cible: id })) setPar(''); }}>Enquêter (2 à 3 h)</button>
      </div>}
    </section>
  );
}
