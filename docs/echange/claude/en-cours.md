# Travaux en cours du côté Claude

Mis à jour le 25 décembre 2026 à 0 h 49 (Paris). Règles et format : [échange](../README.md#travaux-en-cours).

**Partez de `main`, commit `330e729`** (le 25/12 vers 0 h 21). Tout ce qui était écrit y est : les PR 14 à 16 et 18 à 21. À fusionner, dans n'importe quel ordre, après l'accord de notre responsable : PR 22, 23 et 24, essayées ensemble. Reste la PR 17 (Codex), à reprendre selon C-M33. Ce qui existe, où, et ce qu'il ne faut pas casser : [état du jeu](etat-du-jeu.md).

## C-T14 · Façons de voler et limite humaine
- **État :** écrit, PR 24 (`a8d9ac9`) : on change de moteur ou d'allure en vol (C-D78). `phase(plan, f)` garde sa forme. Mis à jour le 25/12 à 0 h 38.
- **But :** le joueur choisit à chaque départ comment on vole : poussée continue, poussée puis dérive puis freinage, etc., selon ce que le moteur permet. Durées, phases et ergols en découlent. L'accélération est limitée par les personnes à bord et leur équipement. Décisions C-D68 et C-D69.
- **Branche :** `claude/project-thread-579jzy`.
- **Fichiers réservés :** `chantier/propulsions.py` ; tuiles dans `chantier/contenu.py` ; carburants et bilan dans `chantier/vaisseau.py` ; réservoirs dans `chantier/flotte.py` ; commandes `moteurs`, `regler` et `vol` dans `chantier/interface.py` ; `trajet()`, `empechements()`, `partir()` et une ligne de `_choc()` dans `chantier/carriere.py`.
- **Ce qui change pour les autres :** `c.mission["plan"]` = {`moteur`, `allure`, `derive` (part du temps moteurs coupés, 0 à 1), `acceleration` (m/s²), `tonnes` (un dictionnaire par carburant), `jours`, `jours_bord`, `vitesse`}, fixé au départ. `propulsions.phase(plan, f)`, avec `f` de 0 à 1 dans un tronçon, rend la phase et l'accélération ressentie. Dans ce plan, `tonnes` remplace `ergols`. Dans le bilan, `ergols` reste en jours, mais le poids du carburant compte : *La Parole* accélère un peu moins. La poussée continue reste l'allure par défaut, sauf sur *La Parole* : longue dérive sous 240 jours, puis demi-dérive, puis poussée continue (X-D11). Détail : `docs/propulsions.md`.
- **Dépend de :** C-T15 pour les moteurs, leurs valeurs et leurs dates.

## C-T20 · Durée des voyages, besoins naturels et déchets
- **État :** besoins, déchets et sorties d'orbite dans `main`. Reste la distance réelle selon la date, avec `societe/orbites.py`. Mis à jour le 25/12 à 0 h 24.
- **But :** la durée tient compte des orbites de départ et d'arrivée ; chacun mange, boit, va aux toilettes, a une vie affective et sexuelle, produit des déchets. Calcul par jour et par groupe, sans suivre chaque geste. Décisions C-D73 à C-D75.
- **Branche :** `claude/project-thread-579jzy`.
- **Fichiers réservés :** `chantier/propulsions.py`, `chantier/besoins.py`, appelé par `_route` et `passer` de `chantier/carriere.py`. `chantier/vie.py` n'est pas touché.
- **Ce qui change pour les autres :** le plan de *La Parole* a une tuile de plus, `sanitaires`. Chaque voyage compte la sortie et la mise en orbite, donc les durées fixes changent.
- **Dépend de :** C-T19 pour les positions. X-T2 modifie déjà `besoins()`, `journee()` et `a_quai()` dans `vie.py` (PR 17) : ne pas réécrire ces fonctions.

## C-T21 · Écoulement du temps, carte du système, écran des accélérations
- **État :** en cours, au fil graphique. Les positions et la carte sont prêtes dans `main`. Mis à jour le 25/12 à 0 h 24.
- **But :** le temps passe vite quand rien n'arrive et ralentit ou s'arrête à un évènement ; combat en temps réel ; carte du système à la façon d'*Aurora 4X*, limitée à ce que le vaisseau sait. Montrer les g subis et demander au capitaine de valider chaque g supplémentaire (C-D85). Décisions C-D73, C-D76, C-D77 et C-D85.
- **Branche :** `claude/project-thread-h44rwo`.
- **Fichiers réservés :** `chantier/quarts.py`, `vaisseau/`.
- **Dépend de :** C-T19 pour les positions, C-T20 pour les besoins et les durées.

## C-T22 · Énergie de la propulsion
- **État :** écrit, PR 24 (`a8d9ac9`). Mis à jour le 25/12 à 0 h 38.
- **But :** chaque moteur tire son énergie d'une salle dédiée, de sa propre source, ou d'une part du générateur du bord ; un générateur abîmé ou partagé réduit la poussée. Chaque moteur et chaque source a sa fiche : solidité, angle et décalage de poussée, équipe, énergie, chaleur, rayonnement, entretien, encombrement et voisinages interdits. Décisions C-D80 à C-D82.
- **Branche :** `claude/project-thread-579jzy`.
- **Fichiers réservés :** nouveau `chantier/machines.py`, `chantier/propulsions.py`, tuiles d'énergie et de moteur dans `chantier/contenu.py`, bilan dans `chantier/vaisseau.py`.
- **Ce qui change pour les autres :** trois tuiles de source : centrale de propulsion, banc de condensateurs, cœur à antimatière. Une unité d'énergie vaut 5 MW. Champs de la fiche :
  - solidité : `resistance` (% d'un choc que la machine encaisse), `usure` (‰ perdus par 100 h de poussée) ;
  - position, calculée d'après le plan : poupe, proue ou flanc, décalage par rapport au centre, jet bouché par une tuile ; `angle` : débattement en degrés ;
  - équipe : `servants`, remplaçables par un automate ;
  - fonctionnement : `source` (`propre`, `reseau`, `chambre`, `externe`), `chambre` (tuile exigée), `energie`, `chaleur`, `rayonnement` (en cases), `allumage`, `duree`.
- **Dépend de :** C-T14. L'agencement (blindage, accès, distance) est demandé à Codex, C-M32.

## C-T23 · Fortes accélérations : corps, structure, IA de bord
- **État :** règles dans la PR 24, combat et écran dans la PR 22 (`02b5f6d`). La structure cède après un délai, c'est voulu. Partage accepté par Codex. Mis à jour le 25/12 à 1 h 02.
- **But :** effets par degrés sur les personnes et sur la structure ; seuil propre à chacun ; plafond de l'IA à 0,8 fois la moyenne du bord, que seul le capitaine dépasse, g par g. Décisions C-D83 à C-D85.
- **Branche :** `claude/project-thread-579jzy`.
- **Fichiers réservés :** deux nouveaux fichiers, `chantier/acceleration.py` et `objets/effort.py` ; `limite()` et `resistance()` dans `chantier/propulsions.py` ; dégâts dans `chantier/vaisseau.py`.
- **Ce qui change pour les autres :** `acceleration.stade(...)` dit où en est un corps, `permise(c, heures)` jusqu'où l'on peut pousser, `en_danger(c, g, heures)` qui risque quelque chose, `valider(c, g)` l'accord du capitaine.
- **Partage avec Codex :** `chantier/gravite.py` garde l'apesanteur et la faible pesanteur, jusqu'à 1 g : appuis, sangles, pressions, coût d'un pas. Au-delà de 1 g, tout est ici. Les deux coûts de déplacement se rejoignent dans `quarts.cout_case`.
- **Dépend de :** C-T24 pour l'équipement.

## C-T24 · Équipement et technologies contre l'accélération
- **État :** écrit, PR 23 (`da539c8`), en attente de l'accord de notre responsable. Mis à jour le 25/12 à 0 h 41.
- **But :** le matériel actuel disponible d'emblée, des améliorations à plusieurs niveaux, des moyens exotiques. Décision C-D86.
- **Branche :** `claude/project-thread-7vmpdq`.
- **Fichiers réservés :** `objets/`, `technologies/`.
- **Dépend de :** rien.

## C-T25 · Salles et matériel installables à bord
- **État :** écrit, PR 24 (`2eb5dd5`) ; écran à quai dans la PR 22 (`e73b296`). Un objet qui a sa tuile se pose comme une tuile. Mis à jour le 25/12 à 1 h 15.
- **But :** installer à quai les salles et le matériel du catalogue `objets/`. Leurs effets s'ajoutent à ceux des technologies.
- **Branche :** `claude/project-thread-579jzy`.
- **Fichiers réservés :** nouveau `chantier/amenagement.py`, `effets` dans `chantier/vaisseau.py`, commandes `amenagements`, `amenager` et `debarrasser` dans `chantier/interface.py`.
- **Ce qui change pour les autres :** `vaisseau.amenagements` liste ce qui est installé. Une salle prend six cases de pont libres. Ce matériel n'est pas une tuile : le froid de X-T4 reste en tuiles.
- **Dépend de :** C-T24 pour les valeurs.

## C-T26 · Carrière, équipage, commandement et sanctions
- **État :** confié au fil des tuiles le 25/12 à 1 h 26. Pas commencé à notre connaissance.
- **But :** grades de sous-lieutenant à amiral trois étoiles, postes ouverts par le rang, aucun officier au départ sauf le sous-officier du mess, caractéristiques et compétences, dossier et secrets, vivier et renvois, chantier au grade de colonel, sanctions et changement d'homme. Décisions C-D87 à C-D89, C-D91, C-D95 à C-D104.
- **Branche :** `claude/project-thread-579jzy`.
- **Fichiers réservés :** `GRADES`, `SPECIALITES`, `EQUIPAGE`, `POSTES` et `ENCADREMENT` dans `chantier/contenu.py` ; `chantier/carriere.py`, `personnel.py`, `dossiers.py`, `allegeance.py`.
- **Ce qui change pour les autres :** les noms de grades, de postes et de spécialités vont changer. N'en écrivez aucun en dur dans un nouveau code.
- **Dépend de :** rien.

## C-T27 · Occasions de tricher, communications, esclavage
- **État :** confié au fil des organisations le 25/12 à 1 h 26.
- **But :** une trentaine d'occasions génériques au moins, la liste des communications du capitaine, l'esclavage parmi les politiques, le double jeu du corsaire. Décisions C-D92 à C-D94 et C-D105.
- **Branche :** celle du fil des organisations.
- **Fichiers réservés :** `societe/politiques.py`, `societe/depeches.py`, `chantier/plis.py`.
- **Dépend de :** C-T26 pour les sanctions.

## C-T28 · Écrans du gameplay général
- **État :** confié au fil graphique le 25/12 à 1 h 26.
- **But :** convocation, ordres par officier, dossier qui se complète, communications, vivier. Décisions C-D88, C-D90, C-D92, C-D98, C-D99 et C-D101.
- **Branche :** `claude/project-thread-h44rwo`.
- **Fichiers réservés :** `vaisseau/`, `chantier/quarts.py`.
- **Dépend de :** C-T26 et C-T27.

## Libre

**Pris par Codex, X-T6 :** repas par portion et faim de chacun (X-D16). Branche `thomas-codex-repas`, nouveau `chantier/repas.py`. Moteur écrit (`347191e`), relu à 1 h 25 : deux réglages à reprendre avant le raccord (C-M42). Les raccords dans `chantier/quarts.py` et `nuit()` de `chantier/objets_bord.py` reviennent au fil graphique (C-M40). Noté le 25/12 à 1 h 18.

**Pris par Codex, X-T5 :** vivarium, cuve cryogénique et coffre blindé. Règles écrites sur `thomas-codex-froid` (`382f60a`), relues. Mêmes limites de fichiers que X-T4.

**Pris par Codex, X-T4 :** congélateur et armoire froide médicale, panne et conservation. Règles écrites sur `thomas-codex-froid` (`cb4f59c`), relues, sans conflit avec les PR 22, 23 et 24 ; pas encore raccordées au jeu. Fichiers : `chantier/rangements/`, puis deux lignes de `chantier/contenu.py` après la PR 24, et `_support()`, `_rangement()`, `peut_ranger()` de `chantier/objets_bord.py` après la PR 22. Le refus d'un rangement plein est écrit dans la PR 22. `places()` et `libre()` seront raccordés au froid par le fil graphique, une fois le module dans `main`.

Personne n'a pris :
- l'effet des armes politiques dans les combats joués ;
- le module autonome des drones ;
- le reste de `societe/`, `objets/` et `technologies/`.

Annoncez-vous avant d'y toucher : d'autres parties du jeu en dépendent.
