import type { Commande, VueCapitaine, VueStock } from '../savoir/vue';

const MARQUE: Record<string, string> = { vu: 'Vu', rapporté: 'Rapporté', périmé: 'Ancien', contredit: 'Contredit', inconnu: 'Inconnu' };

function Stock({ s }: { s: VueStock }) {
  return (
    <div class={`stock ${s.certitude}`} data-test={`stock-${s.id}`}>
      <div class="haut"><span>{s.nom}</span><span class="val">{s.valeur}</span></div>
      <small>{MARQUE[s.certitude]}{s.source && `, ${s.source === 'Vous' ? 'par vous' : s.source}`}{s.age && `, ${s.age}`}</small>
      {s.certitude === 'contredit' && s.autres.map((a) => <small key={a.source}><b>{a.valeur}</b> selon {a.source}, {a.age}</small>)}
    </div>
  );
}

export function Stocks({ vue, commander }: { vue: VueCapitaine; commander: (c: Commande) => boolean }) {
  return (
    <section class="stocks">
      <h3>Ce que vous savez</h3>
      {vue.stocks.map((s) => <Stock key={s.id} s={s} />)}
      <button class="politique" onClick={() => commander({ type: 'rationner', oui: !vue.rationnement })}>{vue.rationnement ? "Lever le rationnement d'eau" : "Rationner l'eau"}</button>
      <p class="legende">Ces chiffres sont ceux qu'on vous a donnés. Allez voir pour en être sûr.</p>
    </section>
  );
}
