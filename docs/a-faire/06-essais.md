# 06 · Essais et équilibrage

**Le plus gros manque : aucun humain n'a encore réglé l'équilibre.** Prix, durées, risques, fatigue et progression viennent de conventions et de parties automatiques.

## 1. Avant chaque fusion (C-D79)

1. Repartir du dernier `main`, lancer tous les essais : `python3 -m unittest`. Avec Qt : `python -m unittest tests.test_spatial3d tests.test_desktop_3d tests.test_desktop`.
2. Jouer à la main un départ, une dérive, une arrivée, un achat, puis sauver et rouvrir. Les essais ne voient pas un système que plus rien n'appelle.
3. Comparer écrans et valeurs avec `main`.
4. Écrire dans la pull request chaque comportement retiré ou remplacé, et pourquoi.

## 2. Essais à ajouter

| Sujet | Vérifier |
|---|---|
| Lancement | une nouvelle partie, dans chaque interface, donne accès à la carrière, au monde, à la radio, au combat et au chantier |
| Conversion 3D | les 39 modèles et variantes : masse, pièces, accès, étanchéité, orientation, jets |
| Conservation | carburant, gaz, eau, argent et cargaison : rien n'apparaît ni ne disparaît sans cause |
| Physique | dérive sans force ; couple nul pour deux poussées symétriques ; g d'un anneau ; vitesse sous la lumière |
| Échelles de temps | mêmes stocks, faim, usure et évènements, à toute vitesse |
| Graine | deux parties identiques avec les mêmes choix, une différente avec un autre choix |
| Savoir | aucune interface ne montre un trait caché, un habitat secret, une position non observée |
| Magnétisme | sans bottes, bottes sur composite, porte, acier, sol dédié, sol en panne |
| Manœuvre | personne sans fauteuil, blessé, objet mal fixé, anneau en marche |
| Dégâts | un impact blesse une seule fois et touche la bonne case |
| Compétences | chaque attribut, compétence et trait change au moins un résultat |
| Politique | un cran change une loi, une vie, un prix ou une offre |
| Recherche | un budget coupé, une loi, une ressource absente bloquent ou déplacent une découverte |
| Sauvegarde | en vol, en scène, pendant une occasion, avec anneau, après changement de pavillon |

## 3. Mesures automatiques

Vingt graines et quatre conduites : prudente, avide, loyale, traîtresse. Relever après 1, 5, 20 et 100 ans :

- crédits, dette, influence, grade, départs, morts, mutineries, temps sans décision ;
- part des missions offertes, prises, réussies, impossibles, et leur cause ;
- technologies trouvées par lieu et filière, dont les 45 à conditions. Repère actuel sur 100 ans : 31 à 38 trouvées, sur huit parties ;
- lieux peuplés, abandonnés, esclavagistes, indépendants ; guerres et paix ;
- prix extrêmes, jours de pénurie, livraisons perdues ;
- temps de calcul et taille de la sauvegarde.

**Signaux d'alerte :** tous les mondes finissent pareils ; un bord soigneux se mutine ; un choix gagne toujours ; plus de 100 000 crédits sans rien d'utile à acheter ; une dette sans issue ; dix minutes sans rien à décider ni à regarder.

À surveiller d'abord : le prix des tours et des montages, la dette de 42 000 et 78 000 crédits de deux carrières pirates avec les tours, et les mutineries de la troisième année.

## 4. Séances avec des humains

Le protocole et les questions sont dans [playtest/protocole-humain.md](../playtest/protocole-humain.md). Proposé, avec trois à cinq personnes qui n'ont pas lu la conception :

1. **Première heure** : premier voyage sans aide. Où la personne s'arrête-t-elle ? Que croit-elle devoir faire ?
2. **Une crise** : incendie ou témoin douteux. Peut-elle dire pourquoi c'est arrivé ?
3. **Vue 3D** : trouver une personne à un autre étage, atteindre l'infirmerie, voir où est le bas.
4. **Combat** : décrire l'ennemi, le risque et l'ordre donné sans regarder l'aide.
5. **Cinq heures** : de quoi se souvient-elle le lendemain ? Une personne, une décision ou un tableau ?

Noter durée, graine, hésitations, commandes cherchées, phrases exactes. Corriger d'abord ce qui bloque, puis ce qui n'est pas compris, puis les chiffres.

## 5. Règles pour équilibrer

- Changer un seul groupe de valeurs à la fois, noter avant et après.
- Rendre une perte compréhensible avant de la rendre plus rare.
- Un choix prudent doit coûter du temps ou une occasion, un choix risqué doit parfois réussir.
- Préférer peu de crises qui se croisent à beaucoup d'alertes séparées.
- Un échec ouvre une suite : dette, sauvetage, autre pavillon, successeur.

## 6. Objectifs de confort, proposés

| Mesure | Cible |
|---|---|
| ouverture d'une partie | moins de 5 s |
| réponse à un ordre en pause | moins de 100 ms |
| image 3D d'un vaisseau de 200 personnes | 30 images par seconde |
| un mois du monde | moins d'une seconde |
| un mois de croisière, 10 personnes | moins de 30 s |
| première décision intéressante | moins de 5 minutes |
