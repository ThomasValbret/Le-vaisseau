# Où en est le jeu

État de `main` au commit `355c3e5`, le 25 décembre 2026 à 4 h 44 (Paris) : 827 essais réussis. Ce qui est en cours est dans [en-cours](en-cours.md), les décisions dans [decisions](decisions.md).

## 1. L'essayer

| Commande | Ce que l'on voit |
|---|---|
| `python3 -m vaisseau --jouer partie.json` | **le jeu lui-même**, dans une page : le vaisseau en tuiles, minute par minute, avec pause active, et ses combats |
| `python3 -m chantier` | la même carrière au terminal, plus vite ; `aide` donne les commandes |
| `python3 -m societe 7 5` | le système solaire seul, graine 7, après 5 ans |
| `python3 -m objets`, `python3 -m technologies` | les deux catalogues |
| `python3 -m unittest` | tous les essais, quelques minutes |

## 2. Ce qui existe, et où

| Sujet | Code | À lire |
|---|---|---|
| Vaisseau en tuiles : pose, étanchéité, bilans, dégâts | `chantier/vaisseau.py`, `contenu.py` | [chantier](../../carriere_et_chantier.md) |
| Carrière, grades, 39 modèles de vaisseaux | `chantier/carriere.py`, `flotte.py`, `modeles.py` | [missions et vaisseaux](../../missions_et_vaisseaux.md) |
| Missions : écrites, dépêches officielles, nées du monde | `chantier/missions.py`, `plis.py`, `travaux.py`, `evenements.py`, `conversions.py` | [dépêches](../../depeches.md) |
| Vingt moteurs et sept façons de voler | `chantier/propulsions.py` | [propulsions](../../propulsions.md) |
| Temps à bord, déplacements, ordres, pause active | `chantier/quarts.py`, `vaisseau/jeu.py` | [jouer à bord](../../../vaisseau/README.md) |
| Repas et faim de chacun, reliés au stock et aux quarts | `chantier/repas.py`, `intendance.py` | [repas](../../repas.md) |
| Vie en apesanteur, bottes, sangles, pression | `chantier/gravite.py` | [gravité](../../gravite.md) |
| Fortes accélérations, salles installées à quai | `chantier/acceleration.py`, `amenagement.py` | [propulsions](../../propulsions.md) |
| Accueil et douze scénarios d'essai | `vaisseau/scenarios.py` | [playtest](../../../PLAYTEST.md) |
| Travail quotidien, besoins, déchets | `chantier/vie.py`, `besoins.py` | [vie à bord](../../vie_a_bord.md) |
| Soins selon les lits, objets à bord, feu | `chantier/infirmerie.py`, `objets_bord.py` | [jouer à bord](../../../vaisseau/README.md) |
| Règles de rangement (les vôtres, X-T3) | `chantier/rangements/` | [rangements](../../rangements.md) |
| Équipage : histoires, dossiers, études, implants, révoltes | `chantier/histoire.py`, `dossiers.py`, `personnel.py`, `allegeance.py` | [équipage](../../equipage_et_histoires.md), [vie personnelle](../../vie_personnelle.md), [commandement](../../commandement.md) |
| Combat spatial en temps réel, détection, leurres, drones | `vaisseau/espace.py`, `regards.py`, `arsenal.py`, `escadrille.py` | [objets](../../objets.md) |
| Abordages et assauts de stations | `vaisseau/abordage.py`, `approche.py`, `assaut.py`, `section.py` | [jouer à bord](../../../vaisseau/README.md) |
| Organisations, flux, politiques, populations, recherche | `societe/` | [organisations](../../organisations_et_flux.md), [populations](../../populations_et_politiques.md), [recherche](../../recherche_et_societe.md) |
| Information, habitats, évènements du monde | `societe/ondes.py`, `depeches.py`, `habitats.py`, `plans.py`, `evenements.py` | [information](../../information.md), [habitats](../../habitats_et_evenements.md) |
| Orbites, vaisseaux des autres, carte du système | `societe/orbites.py`, `navires.py`, `chantier/carte.py` | [carte](../../carte.md) |
| Armes politiques du joueur | `societe/arsenal.py`, `chantier/armurerie.py` | [armurerie](../../armurerie.md) |
| 705 objets et leurs propriétés physiques | `objets/`, dont `physique.py` | [objets](../../objets.md) |
| 1 400 technologies, un arbre différent par partie | `technologies/` | [technologies](../../technologies.md) |

## 3. Ce qu'il ne faut pas casser

**Règles du jeu**
- Le joueur choisit. Une allure, un ordre ou un rangement par défaut cède toujours à son choix.
- Une mission de l'ONU est toujours faisable avec le vaisseau du joueur.
- Le vrai caractère de chacun reste caché. Une interface ne montre d'une personne que `c.dossier(nom)`.
- Rien ne dépasse la vitesse de la lumière.
- Certains habitats sont secrets : lisez `habitats.escales(s)`, jamais la liste brute.

**Une seule source par sujet**
- Objets, salles et technologies : les fichiers `donnees/` des deux catalogues. Pas de second catalogue.
- Propriétés d'un objet : `objets.physique.physique(id)`.
- Positions et distances : `societe/orbites.py`.
- Vol en cours : `c.mission["plan"]` et `propulsions.phase(plan, f)`. Relisez-les à chaque appel : le plan peut changer en route.
- Organismes : `societe.catalogue.org(s, id)`, car ils naissent et disparaissent.

**Code**
- `c.vaisseau` peut changer en cours de partie : n'en gardez pas de copie.
- Tout tirage au sort part de la graine de la partie (`histoire.tirage`, ou `Random` avec la graine dans sa clé), pour qu'une même graine donne la même partie.
- Aucune dépendance hors de la bibliothèque standard.
- Une fonction appelée ailleurs garde son nom et ce qu'elle rend. Sinon, prévenez d'abord par message.
- Les anciennes sauvegardes, elles, peuvent cesser de fonctionner : ce n'est pas une priorité pour l'instant.

## 4. Avant de proposer une fusion

1. Repartez du dernier `main`.
2. Lancez tous les essais.
3. Jouez un départ, un vol avec dérive et une arrivée. Comparez les écrans et les valeurs avec `main`.
4. Dites dans la pull request chaque ligne existante retirée ou remplacée, et pourquoi.
