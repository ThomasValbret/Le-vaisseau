# Aux postes de combat

Complète [La vie à bord](vie_a_bord.md). Tout ce qui suit est jouable, dans `chantier/branle_bas.py`.

« Aux postes de combat » est un ordre comme un autre. Il se donne à toute heure, à quai ou en route, qu'il y ait quelqu'un dehors ou non : dans l'onglet Commandement, ou par `branlebas sonner`. Il n'y a pas de mode à part : ce sont les mêmes gens, dans les mêmes couloirs.

## Ce qui se passe

1. Chacun lâche ce qu'il faisait. Un dormeur se lève et s'habille.
2. Chacun marche jusqu'à son poste. Les officiers prennent leur pupitre, les autres pupitres vont aux métiers les plus proches. Le reste forme les équipes d'infirmerie, de sas et d'avaries. Si un feu prend, les équipes d'avaries le combattent, puis reviennent.
3. On est averti quand tout le monde y est, avec le temps qu'il a fallu.
4. `branlebas rompre` rend à chacun ce qu'il faisait, ordres en attente compris.

Un officier peut aussi n'y envoyer que son service.

## Ce que cela coûte

| Durée | Effet |
|---|---|
| Tout de suite | le travail du jour attend, et prend du retard ; ni repas à table, ni sommeil |
| Après 1 h | la fatigue du bord monte |
| Après 4 h | la confiance baisse à chaque heure, trois fois plus vite si personne n'est en vue |

Une alerte sans personne en vue passe pour un exercice. Au-delà d'une en dix jours, l'équipage murmure et traîne : une minute de plus chacun, à chaque fois. Réveiller les gens pour rien fait perdre un peu de leur confiance.

## Ce que cela rapporte

La pratique va de 0 à 100. Un équipage neuf part de 20, chaque appel mené à son terme en ajoute 8, une fois par jour, et elle s'oublie de 0,3 par jour. Elle raccourcit le réveil, de 5 à 2 minutes, et fait courir plus vite.

## Un combat commence là où sont les gens

Il n'y a pas d'équipage apparu à ses pupitres. Au premier tir, le jeu regarde où est chacun :

- **déjà aux postes** : tous les pupitres sont tenus à la première seconde ;
- **quelqu'un a été vu venir** : l'officier de quart appelle cinq minutes avant, et presque tout le monde arrive à temps ;
- **personne n'a rien vu** : les consoles restent vides le temps de se réveiller et de courir. Un pupitre vide ne reçoit aucun ordre, sauf si l'IA de bord est assez capable pour le garder.

## S'exercer pour de vrai

`manoeuvres drones` ou `manoeuvres automate`, ou les boutons de l'onglet Commandement. Code : `vaisseau/exercices.py`.

| Contre | Il faut | En face |
|---|---|---|
| nos drones | au moins un drone en état de voler | jusqu'à trois des nôtres, réglés pour jouer l'ennemi |
| un vaisseau automatisé | être à quai, 180 crédits | un vaisseau sans personne à bord, qui se bat comme un corsaire |

C'est le moteur des vrais combats, sur une copie du bord : on commence là où sont les gens, sans les avoir prévenus, mais aucun coup ne porte. Des arbitres comptent ce qui aurait été perdu.

- **Le prix.** Deux heures aux postes, les propulseurs des missiles tirés (facturés au port, refaits en route avec nos pièces de rechange), et le sommeil de ceux que l'on réveille.
- **La leçon.** 14 points de pratique pour le bord. Ceux qui tenaient un pupitre progressent dans leur métier, une fois tous les trois jours.
- **Le risque.** Une charge en béton lancée à plusieurs kilomètres par seconde reste un projectile. Environ une séance sur quatre-vingts, l'une d'elles abîme la coque.

On ne s'exerce qu'une fois par jour, et jamais quand quelqu'un vient vraiment sur nous.
