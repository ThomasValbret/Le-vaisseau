import type { Commande, VueCapitaine, VueStock } from '../savoir/vue';

const MARQUE: Record<string, string> = { vu: 'Vu', rapporté: 'Rapporté', périmé: 'Ancien', contredit: 'Contredit', inconnu: 'Inconnu' };

function Stock({ s }: { s: VueStock }) {
  return (
    <div class={`stock ${s.certitude}`} data-test={`stock-${s.id}`}>
      <div class="haut"><span>{s.nom}</span><span class="val">{s.valeur}</span></div>
      <small title={s.source && `Source : ${s.source}`}>{MARQUE[s.certitude]}{s.certitude === 'contredit' ? `, selon ${s.source}` : s.source === 'Vous' ? ' par vous' : ''}{s.age && `, ${s.age}`}</small>
      {s.certitude === 'contredit' && s.autres.map((a) => <small key={a.source}><b>{a.valeur}</b> selon {a.source}, {a.age}</small>)}
    </div>
  );
}

export function Stocks({ vue, commander }: { vue: VueCapitaine; commander: (c: Commande) => boolean }) {
  return (
    <section class="stocks">
      <h3>Ce que vous savez</h3>
      {vue.stocks.map((s) => <Stock key={s.id} s={s} />)}
      <div class="energie">
        <h3>Énergie</h3>
        <small class={vue.energie.demande > vue.energie.production ? 'alerte' : 'sourd'}>{vue.energie.production} produits, {vue.energie.demande} demandés</small>
        {vue.energie.charges.map((c) => <label key={c.id} class={c.active ? '' : 'alerte'}><input type="checkbox" checked={!c.coupee} onChange={() => commander({ type: 'delester', charge: c.id, oui: !c.coupee })} /> {c.nom} ({c.demande}){!c.active && !c.coupee ? ', à court' : ''}</label>)}
        <small class={vue.air === 'sain' ? 'sourd' : 'alerte'}>Air du bord : {vue.air}</small>
      </div>
      <button class="politique" onClick={() => commander({ type: 'rationner', oui: !vue.rationnement })}>{vue.rationnement ? "Lever le rationnement d'eau" : "Rationner l'eau"}</button>
      <p class="legende">Ces chiffres sont ceux qu'on vous a donnés. Allez voir pour en être sûr.</p>
    </section>
  );
}
