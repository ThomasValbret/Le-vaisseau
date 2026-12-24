# Annexe : ce que nimGen_pyGen peut apporter

[nimGen_pyGen](https://github.com/ThomasValbret/nimGen_pyGen) est **une aide, pas une contrainte**. Les règles du jeu ne dépendent pas de lui. On peut en reprendre du code, une idée, ou rien.

« Repris » signifie ici « réutilisable tel quel », « à adapter » qu'une base existe, « à créer » que rien n'existe.

Les besoins, les soins et les choix sont dans `worldfit/game_core.py` ; les observations, déclarations et enquêtes dans `worldfit/social_life.py`. Ces deux modes ne tournent pas ensemble : le second remplace le libre choix des actes par des routines et refuse les ordres.

## Règles du jeu

**1. Déroulement**

Repris : pas d'une heure, ordres (`assign`), choix pondéré des actes, même graine et mêmes ordres donnant la même partie. À adapter : dans le moteur, un ordre faisable est toujours suivi ; le refus d'obéir est à créer.

**2. Modules**

Repris : lieux ayant leur propre pression, oxygène, température et bruit ; stocks où rien n'apparaît ni ne disparaît sans trace ; règle du facteur le plus faible. À créer : modules, réseaux, chaleur, pannes et réparations.

**3. Équipage**

Repris : besoins, fatigue, stress, compétences, relations dirigées, promesses, vol. À adapter : le moteur calcule la compétence et la capacité séparément ; aujourd'hui, ni la fatigue ni le stress ne réduisent la qualité du travail. À créer : attentes, refus, départ, mutinerie.

**4. Dégâts**

Repris : infection, contagion, soins, doses, refus de soin, mort et deuil des proches. À adapter : le corps n'a qu'une intégrité globale et quelques fonctions d'organes, sans plaie localisée ; dans le vide total, un habitant du moteur survit 138 heures, il faut une règle d'asphyxie en minutes. À créer : tous les dégâts matériels.

**5. Combat**

À créer entièrement : mouvement, armes, IA de bord et passage de l'heure à la minute. Repris : l'état des personnes que le combat lira.

**6. Information et guerre électronique**

Repris : causes enregistrées pour chaque événement, choix pesant gains, liens et risques ; observations avec source, date et fiabilité ; témoins ; questions et enquêtes ; identité prétendue. À adapter : le mensonge n'existe que pour cacher une liaison, il faut l'étendre à tout sujet ; répéter un message finit par convaincre (croyance de 529 après un envoi, 791 après dix, sur 1000) ; il faudra remonter à la source d'origine pour ne la compter qu'une fois. À créer : mobiles, indices, capteurs, brouillage, leurres, piratage.

**7. Commerce et diplomatie**

Repris : monnaie, transferts, prêts, contrats d'embauche, institution avec succession et légitimité. À créer : escales, marchés, factions, réputation, installation de modules.

## Équipage et histoires

| | Éléments |
|---|---|
| **Repris** | dix valeurs pondérées, relations dirigées, promesses, souvenirs récents, projets personnels, secrets, deuil, rupture de coopération quand la confiance tombe, causes enregistrées |
| **À adapter** | attirance, témoignage, soupçon, enquête et confrontation, écrits pour un couple, à étendre à tout sujet ; journal limité à ce que chacun a vu ; souvenirs effacés après 96 événements, alors qu'un acte marquant doit rester |
| **À créer** | dette morale, rivalité, autorité, clans, passé, situations de départ, gestes du joueur, lien avec les modules |

**Preuve que cela fonctionne.** Dans nimGen_pyGen, une simulation de 30 jours part d'un couple et d'un nouveau collègue. Au jour 5 naît une attirance, au jour 8 un premier rendez-vous, au jour 11 un témoin parle, au jour 12 la personne ment sur ses horaires. En tout, 17 rendez-vous et 5 confrontations. Si le collègue refuse la relation au départ, il n'y a ni rendez-vous ni confrontation : l'histoire venait bien de ses causes.

**Sa limite.** Les trois graines essayées donnent presque la même histoire, limitée au couple. Il faut plus de types de situations, de personnes et de contraintes pour approcher la richesse de *Dwarf Fortress*.

## Le monde

| | Éléments |
|---|---|
| **Repris** | une institution avec caisse, règles modifiables, légitimité et dirigeant ; succession selon la confiance reçue, le sens du devoir et la compétence ; seuils d'entrée et de sortie ; délais de message |
| **À adapter** | il n'existe qu'une institution, un village ; il en faut plusieurs, qui négocient entre elles |
| **À créer** | lieux, trajets, factions, marchés, traités, Alpha du Centaure |

Le catalogue du dépôt décrit déjà un monde bien plus vaste : 71 variables pour les colonies et 76 pour l'espèce. **Ce sont des noms, sans règles de calcul.** Ils donnent un plan pour plus tard. Cette version n'en retient que l'utile :

- traités actifs, dettes, tarifs douaniers ;
- âge des ordres reçus, écart entre loi et application ;
- soutien à la succession, dépendances extérieures ;
- fenêtres de transfert, carburant embarqué.

## Évolution

| | Éléments |
|---|---|
| **Repris** | étude, formation par une personne présente, oubli ; protections contre radiations, toxines et chaleur ; consentement daté |
| **À adapter** | la pratique : un arrondi annule presque toujours son gain, si bien que travailler ne fait souvent pas progresser et que l'oubli l'emporte |
| **À créer** | évolution du vaisseau, états d'une technologie, styles, modifications du corps, IA, tensions du monde, missions |

**À corriger avant toute partie longue.** Laissés seuls avec les réglages d'origine, la plupart des habitants meurent de privation en moins de 20 jours : sur dix essais de 30 jours à 4 ou 8 personnes, 11 survivants sur 60. L'argent leur manque alors que la réserve de nourriture reste pleine. À bord, la nourriture doit être un droit de l'équipage, pas un achat.
