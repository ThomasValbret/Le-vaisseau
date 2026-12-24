# La recherche et la société

Complète [l'arbre des technologies](technologies.md) et [populations et politiques](populations_et_politiques.md). Version 1, 24 décembre 2026. Code : `societe/recherche.py`.

L'arbre dit ce qui est possible : sans ses prérequis, une technique ne se découvre jamais. La société dit ce que l'on cherche, à quelle allure et où. Cela vaut pour toutes les techniques, armes, vaisseaux et équipements compris.

## 1. De la société vers les découvertes

| Influence | Ce qu'elle change |
|---|---|
| **Éducation** | l'allure générale, et les régions où l'on trouve |
| **Finances** | l'allure générale (un krach la fait chuter), et les domaines de ceux qui ont de l'argent |
| **Politiques** | l'allure (recherche publique, secret, censure) et les domaines : la conscription presse l'armement, le désarmement l'arrête presque |
| **Idéologies** | chaque technique : les camps qui financent poussent ce qui leur ressemble, les principes de ceux qui gouvernent freinent ce qui les heurte |
| **Besoins** | la peur de la guerre presse les armes, une pénurie presse l'extraction ou l'agronomie, la maladie presse la médecine |

Ce que l'on donne à un domaine, on le prend aux autres. Pour une même technique, la chance de découverte peut varier de 0,15 à 5 fois l'ordinaire. Deux parties ne suivent donc ni le même ordre ni le même rythme.

## 2. Des découvertes vers la société

- **Argent** : l'inventeur s'enrichit et gagne du poids, ses concurrents du même domaine perdent. Des licences ouvertes rapportent moins et plaisent davantage.
- **Gens** : la région où l'on trouve reprend espoir et gagne des outils. Les robots et l'IA y prennent aussi des emplois et creusent les écarts.
- **École** : ce qui aide à apprendre profite à tous, pour toujours.
- **Idées** : une découverte durcit chacun dans ce qu'il croyait. Les plus sensibles ouvrent une querelle.
- **Lois** : cinq politiques n'existent qu'une fois la technique trouvée.
- **Époque** : les effets lents (santé, inégalités, surveillance) continuent de passer par l'arbre.

La commande `recherche` montre l'allure, ses causes, les domaines les plus poussés et les plus freinés, et où l'on trouve.

## 3. Pour le code

`reseau.brancher` remplit deux crochets de `technologies.monde.Monde` : `elan(id)` multiplie la chance de découverte, `berceau(id, r)` choisit le lieu. `recherche.mesurer(s, m)` les prépare une fois par mois, `recherche.recolter(...)` applique le retour.
