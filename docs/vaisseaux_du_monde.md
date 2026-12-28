# Les vaisseaux du monde

Des centaines de vaisseaux circulent. Le jeu n'en simule aucun tuile par tuile : chacun est un abrégé de quelques nombres, à qui il arrive des choses. Le vaisseau entier est dessiné quand on doit le voir de près, puis oublié. Ce qu'on lui a fait revient dans l'abrégé.

Tous les camps suivent les mêmes règles. Deux vaisseaux diffèrent par leur métier, les idées et la richesse de leur propriétaire, l'époque, et ce qu'ils ont vécu.

## 1. L'abrégé : `societe/coques.py`

| Champ | Contenu |
|---|---|
| `id`, `nom`, `metier`, `proprio`, `chantier` | qui il est ; `metier` : cargo, passagers, patrouille, rodeur, navette, taxi, yacht |
| `ne`, `refonte` | mois de construction, et du dernier passage au chantier |
| `lieu`, `depuis` | son port ; `lieu` vaut `None` en route |
| `taille`, `etat` | 1 pour l'ordinaire ; 0 à 1000 |
| `axes` | les huit critères, de 0 à 100, dans l'ordre d'`AXES`. À lire avec `axe(coque, nom)` ou `axes(coque)` |
| `vecu` | ses dix derniers faits : `[mois, type, qui]` |
| `interdits`, `traces`, `fin`, `connue` | s'il y a lieu : armes hors la loi à bord, tuiles que nous avons changées, sa perte, le mois où nous l'avons croisé |

**Les critères** : technique, armement, goût des interdits, automatisation, soins, confort, endurance, discrétion. Ils partent du métier, puis suivent les lignes de conduite du propriétaire, ses valeurs, son influence et ses peurs. Un propriétaire qui aime l'IA envoie des cargos sans personne à bord ; un voisin hostile fait armer.

**Ce qui arrive** dépend de la route, de l'état, du passé et des autres : pillage, combat, panne, épidémie, mutinerie, fouille, naufragés recueillis, capture, perte. Un vaisseau en mauvais état tombe plus souvent en panne ; un équipage qui vient de souffrir se mutine plus facilement. L'issue d'une attaque compare les deux vaisseaux, sans regarder leur camp.

**La refonte** tire les leçons : un cargo pillé revient mieux armé, un paquebot frappé par une épidémie revient avec plus de lits.

Un vaisseau oublié plus de deux mois au port sort du registre, sauf si nous l'avons croisé. Au bout de vingt ans simulés, il en reste environ 200, soit environ 65 ko dans la sauvegarde.

## 2. Le vaisseau entier : `chantier/chantier_naval.py`

`dessiner(s, monde, coque)` rend un `Vaisseau` ordinaire, qui obéit aux mêmes règles que le nôtre.

1. `sues` : les technologies connues à son port le mois de sa refonte. Une invention sert d'abord où elle est née ; un propriétaire peu technique attend encore.
2. `cahier` : les critères deviennent une fiche, écrite comme celles de `modeles.py` : équipage, poussée, autonomie, parois, tuiles.
3. `flotte.batir` : la fiche devient un plan complet. La même fonction sert aux modèles du catalogue.
4. L'usure, les coques marquées par les combats, puis nos propres traces.

Même graine et même histoire donnent le même vaisseau, tuile pour tuile. Un dessin demande de 0,05 à 0,6 seconde ; les 24 derniers restent en mémoire.

`rendre(...)` range ce qui a changé : les tuiles touchées, l'état, une ligne d'histoire, une perte.

## 3. En bataille : `vaisseau/rencontres.py`

`dictionnaire(s, monde, coque, etape)` compte les armes, les munitions, la masse, la poussée et les capteurs du vaisseau dessiné, avec les fonctions qui servent à la Parole. `etape` est celle de la détection à notre bord : l'autre n'a jamais plus d'une étape d'avance.

`face_a(c, genre)` choisit qui coupe notre route : d'abord un vaisseau en voyage vers l'un de nos deux ports, ou parti de là, puis un vaisseau de course où qu'il soit, puis ceux qui attendent dans ces ports. Un vaisseau de course s'en prend à tous sauf aux siens ; une patrouille, à ceux que son camp n'aime pas. S'il n'y a personne, un vaisseau de course inconnu sort d'un réseau clandestin.

`solder(c, combat)` rend au registre chacun de ceux qui se sont battus : état, ligne d'histoire, perte. Un vaisseau abîmé par nous le reste jusqu'à son passage au chantier, et peut nous recroiser. Un passant que rien n'a touché n'est pas noté.

## 4. Ce que le joueur en voit

`navire NOM` : le propriétaire, l'âge, et l'histoire que l'on raconte. Un propriétaire peu franc tait ce qui le gêne ; un ami dit tout. À portée des capteurs s'ajoutent la masse, les parois, l'usure et ce qui dépasse de la coque. Ce que les parois cachent n'est pas dit.

## 5. Dans les missions

L'histoire de la mission impose un métier, et dit s'il y a quelqu'un à bord (`objectifs.OBJECTIFS`). `rencontres.vis_a_vis` cherche dans le registre qui convient.

| Combat | En face | À qui, si la mission le dit |
| --- | --- | --- |
| escorter un convoi | un vaisseau de course sans équipage | l'autre camp de l'évènement |
| arraisonner | un vaisseau de course habité, qui se rend avant d'être détruit | l'autre camp de l'évènement |
| défendre la soute | un vaisseau de course habité | celui qui convoite la cargaison |
| intercepté avec un pli | un vaisseau de course sans équipage | l'opposant de la dépêche |
| forcer un blocus | un patrouilleur sans équipage | un gouvernement du lieu |
| quitter un pavillon | un patrouilleur habité | le maître des lieux |

Ce n'est jamais le client, ni l'ONU, ni le camp que l'on sert, sauf si la mission les nomme. Une offre plus rude met en face une coque plus forte ; en temps réel, sa suite ne porte plus que la moitié de cette force. Si personne ne convient, le propriétaire en sort un nouveau, bâti selon ses critères et à la taille de l'affaire. Le combat fini, il garde ses dégâts et son histoire, comme après une rencontre.

## 6. Limites actuelles

- Les suiveurs, l'escorte, les cargos d'un convoi et les drones d'une station gardent des fiches écrites (`batiments.GABARITS`, `combat.ADVERSAIRES`).
- Couler le vaisseau d'une organisation ne la fâche pas encore.
- Une charge déclarée résume tout le trafic du mois sur une route : des milliers de personnes pour un paquebot qui a une vingtaine de cabines.
- Une cargaison compte dans les stocks dès son départ : un cargo pillé ou perdu ne prive encore personne.
- Tous poussent avec des moteurs à fusion ou à plasma dense, et des moteurs chimiques s'ils sont armés.
