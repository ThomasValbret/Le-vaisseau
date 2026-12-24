# Habitats sur mesure et évènements du monde

Complète [système et volontés](systeme_et_volontes.md). Version 1, 24 décembre 2026. Code : `societe/plans.py`, `habitats.py`, `marches.py`, `evenements.py`.

## 1. Concevoir un habitat

Une seule recette sert à tous les habitats du monde, ceux de 2155 comme les suivants. Elle prend quatre choses.

| Paramètre | Ce qu'il change |
|---|---|
| **Origine** : le camp et le genre du fondateur | les valeurs du lieu, la part de la défense, les armes choisies |
| **Emplacement** : l'astre, et la menace alentour | les façons d'y vivre, les pièces vitales, le prix, la peur |
| **Objectif** | le partage du budget, le nombre de places, des pièces propres |
| **Budget** | tout le reste : places, équipements, défenses |

Dix objectifs :

| Objectif | Logement | Travail | Long séjour | Défense | Pièces propres |
|---|---|---|---|---|---|
| `peupler`, colonie | 56 % | 14 % | 24 % | 6 % | |
| `extraire`, ville minière | 36 % | 42 % | 10 % | 12 % | celles du gisement |
| `produire`, cité d'usines | 44 % | 36 % | 11 % | 9 % | grand atelier |
| `etudier`, base d'étude | 34 % | 38 % | 20 % | 8 % | laboratoire de terrain |
| `commercer`, comptoir franc | 42 % | 30 % | 13 % | 15 % | halle franche, comptoir |
| `garder`, place forte | 30 % | 14 % | 10 % | 46 % | arsenal, caserne, poste de contrôle |
| `accueillir`, ville refuge | 62 % | 8 % | 25 % | 5 % | dortoirs d'accueil |
| `prier`, retraite | 46 % | 8 % | 40 % | 6 % | cloître |
| `partir`, tremplin | 38 % | 36 % | 18 % | 8 % | cale de départ |
| `cacher`, cache | 32 % | 20 % | 8 % | 40 % | quai dérobé, arsenal |

La peur et l'origine déplacent la part de la défense, entre 1 % et 65 %.

`python3 -m societe 7 5 concevoir Compagnies extraire Cérès 80` montre un plan complet. La commande existe aussi en partie.

## 2. Se défendre

Onze genres : canon, laser, missiles, mines, brouilleur, antimissile, leurre, bouclier, blindage, durcissement, garde IA. S'y ajoutent des drones, des automates et des gens d'armes.

- Ceux qui refusent les machines n'ont ni drones, ni automates, ni garde IA. Ils tirent plus lentement, mais ne se piratent pas.
- Sous la roche ou la glace, on n'achète presque pas de blindage.
- Les défenses s'usent sans argent. On en rachète quand la guerre approche ou après une attaque, jusqu'à une limite qui dépend de l'objectif.
- `defense(s, id)` résume le tout, avec une force de 0 à 1000. `endommager(...)` inscrit le résultat d'un assaut.

**Caches et pillages.** Les réseaux clandestins tiennent des caches, absentes de tous les écrans. Chaque pillage risque de les faire repérer. Ils visent ce qui vaut la peine et se défend mal.

## 3. Les marchés

- La demande de chaque lieu monte et retombe. Un lieu bien pourvu commande moins, un lieu à sec paie plus cher.
- Un petit gisement s'épuise, d'autant plus vite que l'on creuse grand.
- Une organisation riche peut tout acheter et attendre : c'est un accaparement.
- La confiance gonfle pendant des années, puis un krach vide les caisses. Dans les essais, il y en a un tous les dix ans environ.

## 4. Les évènements

`evenements [LIEU]` dit ce qui se passe, qui paierait un vaisseau, pour quoi faire, et qui s'y oppose. Rien n'est écrit d'avance : chaque évènement vient d'un fait récent ou de l'état du monde.

| Famille | Exemples |
|---|---|
| Politique | élection proche, chute, embargo, indépendance, ville qui n'obéit plus |
| Finance | krach, dette, rachat, accaparement, faillite |
| Matières premières | pénurie, surplus, gisement, épuisement |
| Industrie | chantier, catastrophe, germe muet, défauts cachés |
| Sécurité | pillage, cache repérée, ligne écoutée |
| Vie des gens | réfugiés, grève, ville en détresse, abandon |

Il y en a 25 environ en cours en même temps, dont 2 à 6 par région.

**Pour le code.** `en_cours(s, m, lieu)` ne change rien. Chaque évènement porte : id, famille, type, lieu, habitat, corps, ressource, pour, contre, gravite, depuis, fin, texte, fait, besoins, besoins_contre. `resoudre(s, m, id, besoin, reussi, camp)` inscrit la suite dans le monde, et ne fait rien si l'évènement est passé.
