# Le vaisseau : règles du jeu

Version 0.1, 24 décembre 2026. Ce sont des propositions à discuter ; rien n'est encore codé.

En 2155, vous commandez un vaisseau et son équipage. Les machines savent fabriquer n'importe quelle nouvelle, image ou voix. Ce qu'un humain a vu lui-même, et accepte de répéter devant vous, est donc devenu rare et cher. Vous gardez le vaisseau en état, vous gagnez de quoi le faire évoluer, et vous décidez qui croire.

**Origine des règles.** Chaque section indique ce qui vient du moteur [nimGen_pyGen](https://github.com/ThomasValbret/nimGen_pyGen) :

- **Repris** : la règle existe et sert telle quelle.
- **À adapter** : la base existe, mais elle ne suffit pas.
- **À créer** : rien n'existe.

Les besoins, les soins et les choix viennent de `worldfit/game_core.py` ; les observations, déclarations et enquêtes de `worldfit/social_life.py`. Ces deux modes ne tournent pas encore ensemble : le second remplace le libre choix des actes par des routines et refuse les ordres. Les réunir est le premier travail technique.

## 1. Déroulement

Le temps avance par heures. Le joueur donne des ordres et des priorités ; les membres d'équipage décident ensuite de leurs actes selon leurs besoins, leurs liens et leur devoir. Un ordre peut échouer si la personne n'est pas en état ou pas sur place.

La partie s'arrête quand plus personne ne peut piloter le vaisseau. Il n'y a pas de victoire imposée.

*Repris : pas d'une heure, ordres (`assign`), choix pondéré des actes, même graine et mêmes ordres donnant la même partie. À adapter : dans le moteur, un ordre faisable est toujours suivi ; le refus d'obéir est à créer.*

## 2. Modules

Le vaisseau est un ensemble de modules reliés par des portes et des réseaux (énergie, air, eau, données).

| Module | Sert à | S'il tombe |
|---|---|---|
| Passerelle | piloter, commander | ordres retardés |
| Réacteur | fournir l'énergie | il faut choisir quoi alimenter |
| Survie | air, eau, température | l'équipage s'affaiblit |
| Propulsion | manœuvrer, fuir | trajectoire subie |
| Radiateurs | évacuer la chaleur | armes et réacteur bridés |
| Capteurs et transmissions | voir, parler, brouiller | on décide sans savoir |
| Infirmerie | soigner | les blessures durent |
| Atelier | réparer, fabriquer | les dégâts s'accumulent |
| Quartiers | dormir, se retrouver | fatigue et tensions |
| Soute | cargaison, réserves | moins de commerce |

Chaque module a un **état** (0 à 1000), une **consommation**, une **chaleur** produite et des **postes** à tenir. Son rendement est celui de son facteur le plus faible : état, énergie reçue ou compétence de l'opérateur.

*Repris : lieux ayant leur propre pression, oxygène, température et bruit ; stocks où rien n'apparaît ni ne disparaît sans trace ; règle du facteur le plus faible. À créer : modules, réseaux, chaleur, pannes et réparations.*

## 3. Équipage

**Besoins.** Boire, manger, dormir. Un besoin non satisfait pèse sur les décisions, puis abîme le corps.

**Efficacité.** Une personne vaut sa compétence multipliée par sa capacité du moment, limitée par le pire de ces éléments : blessures, fatigue, eau, oxygène. Le stress réduit l'attention et l'apprentissage, et rallonge la réflexion.

**Attentes.** Chacun attend quelque chose du bord : une paie, du repos, de la sécurité, la vérité, une escale, un proche à protéger. Une promesse du capitaine est datée. Tenue, elle renforce la confiance ; rompue, elle l'abîme. Les attentes déçues mènent, dans l'ordre, à la plainte, au travail bâclé, au refus, puis au départ ou à la mutinerie.

**Liens.** Confiance et attachement vont d'une personne vers une autre et ne sont pas forcément réciproques.

*Repris : besoins, fatigue, stress, compétences, relations dirigées, promesses, vol. À adapter : le moteur calcule la compétence et la capacité séparément ; aujourd'hui, ni la fatigue ni le stress ne réduisent la qualité du travail. À créer : attentes, refus, départ, mutinerie.*

## 4. Dégâts

**Matériels.** Un impact touche un module précis. Il peut percer la coque, couper un réseau, déclencher un incendie ou détruire un équipement. Réparer demande une personne, du temps et des pièces.

**Organiques.** Une blessure a un endroit, une gravité et une évolution : saignement, brûlure, fracture, infection. Soigner demande un soignant présent, du temps et des doses. Un patient conscient peut refuser.

**Les deux se répondent.** Une brèche vide le module de son air ; fermer la porte sauve le vaisseau et condamne peut-être ceux qui restent derrière.

*Repris : infection, contagion, soins, doses, refus de soin, mort et deuil des proches. À adapter : le corps n'a qu'une intégrité globale et quelques fonctions d'organes, sans plaie localisée ; dans le vide total, un habitant du moteur survit 138 heures, il faut une règle d'asphyxie en minutes. À créer : tous les dégâts matériels.*

## 5. Combat

Le combat est lent à préparer et bref à subir. Il se joue sur les distances, la chaleur et l'incertitude.

1. **Détecter.** Un vaisseau chaud se voit de loin. On connaît d'abord une direction, puis une distance, puis une identité probable.
2. **Décider.** Fuir, parler, brouiller, leurrer ou tirer. Chaque choix coûte de l'énergie et de la chaleur.
3. **Subir.** Pas de barre de vie : un tir touche un module et ceux qui s'y trouvent.
4. **Tenir.** L'issue dépend souvent des réparations, des soins et du sang-froid.

Pendant un combat, le temps passe à la minute et s'arrête à chaque décision. L'interface tient sur un écran de texte :

```
T+14 min   CONTACT 1   cap 042   distance 8 000 à 11 000 km
           cargo civil ? (confiance 55 %, source : capteurs)
CHALEUR ######----   ÉNERGIE ########--   COQUE : brèche en soute
Équipage : 7 aptes, 1 blessé (Ines, atelier)
> [1] fuir  [2] appeler  [3] brouiller  [4] leurrer  [5] tirer
```

*À créer entièrement, y compris le passage de l'heure à la minute.*

## 6. Information et guerre électronique

Le jeu sépare trois choses :

- **le fait** : ce qui s'est passé, que le joueur ne voit jamais directement ;
- **la déclaration** : ce que quelqu'un en dit, vrai ou faux ;
- **la croyance** : ce qu'une personne en retient, selon sa confiance dans la source.

Toute information affichée porte sa source et sa date. L'écran montre ce que le bord croit, pas la vérité.

**Attaquer l'information.** Brouiller cache, leurrer invente, usurper fait parler un faux interlocuteur, pirater modifie ce qu'affichent vos instruments. Se défendre, c'est recouper, couper une liaison ou envoyer quelqu'un voir.

**La valeur de l'humain.** Un témoin direct vaut plus qu'un message, quel que soit le nombre de copies de ce message. Le témoignage s'achète, se protège et se perd avec la personne. Un témoin peut aussi mentir, se tromper ou être acheté.

*Repris : observations avec source, date et fiabilité ; témoins ; questions et enquêtes ; identité prétendue. À adapter : le mensonge n'existe que pour cacher une liaison, il faut l'étendre à tout sujet ; répéter un message finit par convaincre (croyance de 529 après un envoi, 791 après dix, sur 1000) ; il faudra remonter à la source d'origine pour ne la compter qu'une fois. À créer : capteurs, brouillage, leurres, piratage.*

## 7. Commerce et diplomatie

On gagne sa vie en transportant du fret, des passagers et des **témoignages**. Les prix dépendent de ce que chaque escale croit manquer : une fausse pénurie rapporte, jusqu'à ce qu'elle soit découverte.

Chaque faction garde la mémoire de vos actes, ou de ce qu'on lui en a rapporté. Elle peut ouvrir un port, un crédit, une technologie, ou les fermer.

**Faire évoluer le vaisseau.** Un module s'obtient par achat, récupération, alliance ou dette. Il prend de la place, de l'énergie et des postes. Accepter celui d'une faction, c'est aussi accepter ses techniciens, ses conditions ou ses portes dérobées.

*Repris : monnaie, transferts, prêts, contrats d'embauche. À créer : escales, marchés, factions, réputation, installation de modules.*

## 8. Choix ouverts

1. **« Jeu double »** : double jeu (hypothèse de cette version), deux joueurs, ou deux jeux en un ?
2. **Durée** : le README annonce 2155-2255. Un siècle suppose plusieurs générations d'équipage ; sinon 2155 est seulement la date de départ.
3. **Taille de l'équipage** : proposition, 8 personnes au départ et 30 au plus.
4. **Lieu** : proposition, le système solaire, sans voyage plus rapide que la lumière.
5. **Autorité** : proposition, le joueur incarne le capitaine, qui peut être trompé, blessé ou destitué.
6. **Mort** : proposition, définitive, sans retour à une sauvegarde antérieure.
7. **Technique** : proposition, partir du moteur Python existant et n'envisager Nim que si la vitesse l'exige.

## Premier prototype proposé

Quatre modules, quatre personnes, une brèche et un message peut-être faux. S'il est déjà intéressant de choisir qui envoyer et qui croire, le reste peut suivre.
