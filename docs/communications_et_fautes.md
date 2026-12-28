# Communications, occasions de tricher et fautes

Version 1, 25 décembre 2026. Code : `chantier/communications.py`, `occasions.py`, `fautes.py`, et `societe/servitude.py`.

L'idée : le capitaine n'a que sa parole. Il s'en sert pour ouvrir un port, vider une salle pleine d'otages ou vendre un prisonnier. Ce qu'il a dit de faux finit souvent par se savoir.

## 1. Ce que l'on peut dire

`radio` liste ceux que l'on peut joindre, `radio N` ce que l'on peut leur dire, `dire N SUJET CHOIX` parle. La réponse met le temps de la lumière à revenir : de rien, à quai, à plus d'une heure pour la Ceinture au plus loin. Ce que l'on a demandé attend ce temps-là aussi : ni crédits, ni droit de quai, ni réputation ne changent avant la réponse. Si la caisse s'est vidée ou si l'interlocuteur a disparu entre-temps, la réponse le dit et rien d'autre ne bouge. Un message en route est gardé dans la sauvegarde.

| Sujet | Condition | Ce que cela change |
|---|---|---|
| accostage | un port ou un habitat | six mois de droit de quai, même là où l'on ne veut plus de vous |
| donnees | personne d'hostile | la région sait mieux ce qui est vrai ; ou vous lisez ses registres |
| acheter, vendre | à quai, de la place en soute | les stocks du port ; forcer un embargo est une faute |
| acheter_techno, vendre_techno | l'un sait, l'autre non | qui maîtrise quoi, et ceux qui en ont peur |
| prendre_detenus, remettre_detenus | à quai, une cellule libre | la prime, l'estime de ceux qui attendaient cette personne |
| otages, reddition | un adversaire en face | l'assaut qui suit est plus ou moins dur |
| abordage | juste avant | la confiance de l'équipage, et la violence du choc |
| discours | un port ou un habitat | les gens du lieu, l'influence des organismes d'accord ou non |

Les chances sont données en mots : peu probable, incertain, probable, presque acquis. Elles viennent de l'estime de l'interlocuteur, puis du charisme, de la négociation, de la politique ou de la communication à bord.

## 2. Le double jeu

Un corsaire, un pirate ou un vaisseau détesté n'est pas reçu par ses ennemis. Il peut leur parler de loin, sous un `pretexte` : avarie, navire-hôpital, garant de l'ONU, marchand. Plus le nom sert, plus il s'use. Le jour où l'on reconnaît la voix, c'est une faute de plus.

## 3. Cinquante-deux occasions

`occasions` montre ce que l'on vous propose, `saisir N CHOIX` répond. Une occasion ne s'ouvre que si le monde s'y prête : il faut un embargo pour le forcer, une station qui achète des gens pour y vendre un otage, un programme secret pour le taire. Les noms, les lieux, les sommes et les suites viennent du monde.

- Des gens : otage, prisonnier, réfugié, témoin, faux mort, dette d'un membre de l'équipage.
- Ce que l'on certifie : relevé, brevet, vote, témoignage, journal de bord, archive.
- Ce que l'on porte : pli, cargaison, remède, échantillon, argent.
- Ce que l'on sait : plan, cours, rumeur, position d'un convoi, quarantaine, arme cachée.
- Sept moments où l'on vous achète : une rente, l'échec d'une mission, vos dettes, un grade, un pavillon, une cale payée, et le service que l'on réclame un jour à ceux qui ont accepté une rente.

On peut toujours refuser. On peut souvent rendre l'offre publique : on y gagne en estime ce que l'on perd en tranquillité.

À l'ONU, un officier ne change pas une nouvelle officielle de lui-même. Ce choix n'existe que si quelqu'un est venu le lui demander.

## 4. Les fautes

Une faute est d'abord secrète. Elle se sait par un témoin déçu ou débarqué, par le complice fâché, par la victime qui cherche, ou par un registre. Le risque baisse avec les années. `fautes` montre les siennes, `avouer N` et `etouffer N` existent.

| Gravité | Palier |
|---|---|
| 1 à 24 | légère |
| 25 à 49 | sérieuse |
| 50 à 74 | grave |
| 75 à 100 | impardonnable |

Une faute sue coûte l'estime de la victime, celle de sa faction, celle de l'ONU et la confiance de ceux du bord qui l'ignoraient. Pour la sanction : `fautes.apprises(c)` donne ce qui reste à juger, `fautes.juger(c, id, peine)` clôt l'affaire.

## 5. L'esclavage

Une branche de l'arbre des politiques : travail des prisonniers, contrats de servitude, vente des personnes ; une entreprise peut revendre une dette avec celui qui la doit. Personne ne dit le mot. `servitude` montre qui le pratique, où, et chez qui l'on est libre en arrivant.

Dans les essais, 3 à 6 organismes le pratiquent au départ. Des révoltes, des recrutements et des abolitions suivent, avec ou sans le capitaine.

## Pour le code

- `communications` : `interlocuteurs(c)`, `sujets(c, id)`, `parler(c, id, cle, choix)` qui rend `{reponse, suites, attend}`, avec `attend` en minutes. De loin, `reponse` vaut `None` et rien n'est appliqué : `recevoir(c)`, appelé par l'horloge (`quarts.avancer`, `_un_jour`), tire la réponse et applique ses effets à l'arrivée. Aussi `ecrouer`, `pretexter`, `risque_pretexte`.
- `occasions` : `occasions(c)`, `saisir(c, id, choix)`, `proposer(c, modele)`.
- `fautes` : `commettre`, `apprendre`, `apprises`, `juger`, `avouer`, `etouffer`, `aptitude`.
- `servitude` : `degre(s, o)`, `comptoirs(s)`, `abolir(...)`.
