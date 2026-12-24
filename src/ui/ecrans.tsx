import type { VueCapitaine } from '../savoir/vue';

export function Ouverture({ vue, commencer, reprendre }: { vue: VueCapitaine; commencer: () => void; reprendre?: () => void }) {
  const [a, b] = vue.fil.filter((r) => r.important).slice(0, 2).reverse();
  return (
    <div class="voile"><article class="lettre">
      <h2>{vue.heure.slice(3)}. On frappe à votre porte.</h2>
      <p>Vous êtes {vue.capitaine}, capitaine du vaisseau « {vue.vaisseau} ». Vous êtes aussi garant. Dans un monde où toute image et tout chiffre se fabriquent, des gens vous confient des preuves parce que vous signez de votre nom, et que votre nom tient encore.</p>
      <p>Cette nuit, deux de vos officiers ne disent pas la même chose.</p>
      <div class="versus">{[a, b].map((r) => r && <div key={r.id}><b>{r.auteur}</b><span class="petit">{r.service}</span><p>{r.texte}</p></div>)}</div>
      <p>L'un des deux se trompe. Ou ment.</p>
      <div style={{ display: 'flex', gap: '10px', flexWrap: 'wrap' }}>
        <button data-test="commencer" onClick={commencer}>Se lever</button>
        {reprendre && <button class="discret" onClick={reprendre}>Reprendre la partie sauvegardée</button>}
      </div>
      <span class="petit">Cliquez un lieu ou une personne sur la coupe. Espace : pause. Partie n° {vue.graine}.</span>
    </article></div>
  );
}

export function Bilan({ vue, rejouer, nouvelle }: { vue: VueCapitaine; rejouer: () => void; nouvelle: () => void }) {
  const b = vue.bilan!;
  return (
    <div class="voile"><article class="lettre" data-test="bilan">
      <h2>{b.titre}</h2>
      <p>{b.intro}</p>
      {b.mensonges.length > 0 && <div><span class="petit">On vous a menti</span><ol>{b.mensonges.map((m, i) => <li key={i} class="cache"><time>{m.heure}</time><span><b>{m.auteur}</b> : {m.dit} En réalité : {m.verite}</span></li>)}</ol></div>}
      <div><span class="petit">Ce qui s'est vraiment passé (en rouge, ce qui était caché)</span>
        <ol>{b.verite.map((v, i) => <li key={i} class={`${v.cache ? 'cache' : ''} ${v.grave ? 'grave' : ''}`}><time>{v.heure}</time><span>{v.texte}</span></li>)}</ol></div>
      <div style={{ display: 'flex', gap: '10px' }}><button onClick={nouvelle}>Autre équipage, autre vérité</button><button class="discret" onClick={rejouer}>Rejouer celle-ci</button></div>
      <span class="petit">Partie n° {vue.graine}</span>
    </article></div>
  );
}
