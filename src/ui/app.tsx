import { useEffect, useRef, useState } from 'preact/hooks';
import { Partie, type Commande, type VueCapitaine } from '../partie';
import { Bilan, Ouverture } from './ecrans';
import { Scene } from './scene';
import { Selection } from './selection';
import { Affaires, Conversation, Equipage, Rapports } from './panneaux';
import { Stocks } from './stocks';
import type { Cible } from './coupe';

const VITESSES = [{ nom: '×1', pas: 6 }, { nom: '×4', pas: 24 }, { nom: '×12', pas: 72 }];
const CLE = 'le-vaisseau';
type Onglet = 'rapports' | 'affaires' | 'equipage';

const graineInitiale = () => {
  const g = Number(new URLSearchParams(location.search).get('graine'));
  return Number.isInteger(g) && g > 0 ? g : 1 + Math.floor(Math.random() * 999_999);
};
/** Le stockage peut être refusé (fichier local, navigation privée) : le jeu continue sans. */
const memoire = {
  lire: () => { try { return localStorage.getItem(CLE); } catch { return null; } },
  ecrire: (s: string) => { try { localStorage.setItem(CLE, s); return true; } catch { return false; } },
};

export function App() {
  const partie = useRef<Partie>(null as unknown as Partie);
  partie.current ??= Partie.nouvelle(graineInitiale());
  const [vue, setVue] = useState<VueCapitaine>(() => partie.current.vue());
  const [vitesse, setVitesse] = useState(-1);
  const derniere = useRef(0);
  const [onglet, setOnglet] = useState<Onglet>('rapports');
  const [choix, setChoix] = useState<Cible>(null);
  const [avis, setAvis] = useState('');
  const [accueil, setAccueil] = useState(true);
  const [luJusque, setLu] = useState(-1);
  const minuteur = useRef(0);

  const rafraichir = () => setVue(partie.current.vue());
  const dire = (m: string) => { setAvis(m); clearTimeout(minuteur.current); minuteur.current = window.setTimeout(() => setAvis(''), 5000); };
  const commander = (c: Commande) => {
    const r = partie.current.commander(c);
    if (r.message) dire(r.message);
    rafraichir();
    return r.ok;
  };
  const regler = (v: number) => { if (v >= 0) derniere.current = v; setVitesse(v); };
  const recommencer = (g: number) => {
    partie.current = Partie.nouvelle(g);
    setChoix(null); setLu(-1); setOnglet('rapports'); setVitesse(-1); setAccueil(true); setAvis(''); rafraichir();
  };

  // Horloge : le temps du jeu avance par pas fixes, quel que soit l'affichage.
  useEffect(() => {
    if (vitesse < 0 || accueil || vue.bilan) return;
    let dernier = performance.now(), dette = 0, image = 0, affiche = 0;
    let important = partie.current.vue().fil.find((r) => r.important)?.id ?? -1;
    const tour = (n: number) => {
      dette = Math.min(dette + ((n - dernier) / 1000) * VITESSES[vitesse].pas, 40);
      dernier = n;
      const pas = Math.floor(dette);
      if (pas > 0) { partie.current.avancer(pas); dette -= pas; }
      if (n - affiche > 60) {
        affiche = n;
        const v = partie.current.vue();
        setVue(v);
        const i = v.fil.find((r) => r.important)?.id ?? -1;
        if (i > important) { important = i; setVitesse(-1); dire('Du nouveau : le temps est en pause.'); }
      }
      image = requestAnimationFrame(tour);
    };
    image = requestAnimationFrame(tour);
    return () => cancelAnimationFrame(image);
  }, [vitesse, accueil, !!vue.bilan]);

  useEffect(() => {
    const touche = (ev: KeyboardEvent) => {
      if (accueil || (ev.target as HTMLElement).closest('select, input')) return;
      if (ev.code === 'Space') { ev.preventDefault(); regler(vitesse < 0 ? derniere.current : -1); }
      else if (['1', '2', '3'].includes(ev.key)) regler(Number(ev.key) - 1);
      else if (ev.key === 'Escape') { if (vue.conversation) commander({ type: 'raccrocher' }); else setChoix(null); }
    };
    addEventListener('keydown', touche);
    return () => removeEventListener('keydown', touche);
  });

  const nouveaux = vue.fil.filter((r) => r.id > luJusque && r.important).length;
  useEffect(() => { if (onglet === 'rapports' && !vue.conversation && vue.fil.length) setLu(vue.fil[0].id); }, [onglet, vue.fil[0]?.id, !vue.conversation]);

  const indices = vue.affaires.reduce((n, a) => n + (a.conclusion ? 0 : a.indices.length), 0);
  return (
    <div class="jeu">
      <header class="entete">
        <span class="nom">{vue.vaisseau}</span>
        <span class="heure" data-test="heure">{vue.heure}</span>
        <div class="vitesses" role="group" aria-label="Vitesse du temps">
          <button class={vitesse < 0 ? 'actif' : ''} onClick={() => regler(-1)} title="Espace">Pause</button>
          {VITESSES.map((v, i) => <button key={v.nom} class={vitesse === i ? 'actif' : ''} onClick={() => regler(i)} title={`Touche ${i + 1}`}>{v.nom}</button>)}
        </div>
        <span class="activite">
          {vue.activite ? <><b>{vue.activite.texte}</b>{vue.activite.progres !== null && ` (${Math.round(vue.activite.progres * 100)} %)`}</> : <>Vous êtes ici : <b>{vue.position.nomLieu}</b></>}
        </span>
        {vue.activite && <button onClick={() => commander({ type: 'arreter' })}>Interrompre</button>}
        <button onClick={() => dire(memoire.ecrire(partie.current.sauver()) ? 'Partie sauvegardée dans ce navigateur.' : 'Ce navigateur refuse la sauvegarde.')}>Sauver</button>
      </header>

      <Stocks vue={vue} commander={commander} />
      <main class="scene">
        <Scene vue={vue} choix={choix} choisir={setChoix} />
        {avis && <div class="avis" role="status">{avis}</div>}
      </main>
      <aside class="panneau">
        {vue.conversation ? <Conversation vue={vue} c={vue.conversation} commander={commander} /> : <>
          <Selection vue={vue} choix={choix} commander={(c) => { const ok = commander(c); if (ok && vitesse < 0 && ['aller', 'inspecter', 'convoquer', 'envoyer'].includes(c.type)) regler(derniere.current); return ok; }} />
          <nav class="onglets">
            <button class={onglet === 'rapports' ? 'actif' : ''} onClick={() => setOnglet('rapports')}>Rapports{nouveaux > 0 && <span class="pastille">{nouveaux}</span>}</button>
            <button class={onglet === 'affaires' ? 'actif' : ''} onClick={() => setOnglet('affaires')}>Affaires{indices > 0 && <span class="pastille">{indices}</span>}</button>
            <button class={onglet === 'equipage' ? 'actif' : ''} onClick={() => setOnglet('equipage')}>Équipage</button>
          </nav>
          <div class="corps">
            {onglet === 'rapports' && <Rapports vue={vue} />}
            {onglet === 'affaires' && <Affaires vue={vue} commander={commander} />}
            {onglet === 'equipage' && <Equipage vue={vue} choisir={setChoix} />}
          </div>
        </>}
      </aside>

      {accueil && <Ouverture vue={vue} commencer={() => setAccueil(false)} reprendre={memoire.lire() ? () => {
        try { partie.current = Partie.charger(memoire.lire()!); setAccueil(false); rafraichir(); } catch (err) { dire(String((err as Error).message)); }
      } : undefined} />}
      {vue.bilan && <Bilan vue={vue} rejouer={() => recommencer(vue.graine)} nouvelle={() => recommencer(1 + Math.floor(Math.random() * 999_999))} />}
    </div>
  );
}
