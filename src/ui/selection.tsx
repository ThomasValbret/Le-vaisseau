import { useState } from 'preact/hooks';
import type { Commande, VueCapitaine } from '../savoir/vue';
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

function Personne({ vue, id, commander }: { vue: VueCapitaine; id: number; commander: Props['commander'] }) {
  const p = vue.personnes.find((x) => x.id === id);
  if (!p) return <section class="selection"><span class="sourd">Cette personne n'est plus.</span></section>;
  return (
    <section class="selection">
      <div><h3>{p.nom}</h3><span class="sourd">{p.role}. {p.ici ? 'Avec vous.' : `Badge : ${p.nomLieu}.`} {p.etat}</span></div>
      {p.traits.length > 0 && <span class="sourd">On dit : {p.traits.join(', ')}.</span>}
      <div class="actions">
        <button data-test="parler" onClick={() => commander({ type: 'parler', avec: id })}>{p.ici ? 'Parler' : 'Appeler (interphone)'}</button>
        {!p.ici && <button onClick={() => commander({ type: 'aller', lieu: p.lieu })}>Aller à sa rencontre</button>}
        {!p.ici && p.peutAgir && <button onClick={() => commander({ type: 'convoquer', qui: id })}>Convoquer</button>}
      </div>
    </section>
  );
}
