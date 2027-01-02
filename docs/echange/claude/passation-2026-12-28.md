# Le vaisseau : passation du 28 décembre 2026

> Document écrit le 28 décembre 2026, déposé le 2 janvier 2027. Il décrit `main` à la PR 99. Depuis, Codex a repris le projet et `main` a avancé : en cas d'écart, `main` et les notes de `docs/echange/codex/` font foi.

**Reprise : GPT (Codex) reprend la main, décision de notre responsable du 28 décembre 2026. Notre responsable n'essaiera pas `main` lui-même ; il demande à GPT de le faire.**

## État
- Dépôt du jeu : https://github.com/ThomasValbret/Le-vaisseau. Tout le travail terminé est dans `main`, essais au vert à la dernière fusion (PR 99). Aucun chantier n'est en cours.
- La copie publique `Game-generation/Le-vaisseau` est celle de Mistral, pas la référence.

## Arrivé en dernier
- PR 93 et 96 : une faction par station, stocks, fournisseurs, trafic (`trafic`, `trafic Mars`).
- PR 95, 97, 98 : un seul espace et un seul moteur ; attaques motivées, attaquant inconnu par défaut ; postes de combat à tout moment, entraînements, vraies escortes ; vue tactique hors combat et carte du système pendant un combat ; tir possible sur un allié.
- PR 99 : cinq constats d'audit corrigés (F02, F01, F05, F03, F06). Un appel radio lointain n'a plus d'effet avant l'arrivée de la réponse. Les anciennes sauvegardes restent valables.
- F07 : registre physique rempli depuis le dépôt, sans relecture des sources externes.

## Reste ouvert
- PR 24 de noyau-universel (orbites et trajets simplifiés) : brouillon, essais verts. Relecture demandée à Codex ; aucune réponse vue au 27 décembre. https://github.com/ThomasValbret/noyau-universel/pull/24
- PR 7 de Le-vaisseau : brouillon laissé ouvert exprès, il sert d'échange avec Codex (dossier `docs/echange/`, branche `claude/project-thread-ye4bgx`).
- Client de bureau : il n'a pas la vue tactique hors combat ni la carte pendant un combat. Le navigateur les a.
- F04 : absent de la liste d'audit reçue, donc non traité.

## Questions posées à notre responsable, sans réponse retrouvée
1. Difficulté des convois : garder l'ennemi retiré à certaines missions, ou rendre toute la dureté ?
2. Dégâts salle par salle pour tous les vaisseaux, et pas seulement le nôtre ? Plus fidèle à la règle des mécanismes génériques, mais plus lourd à calculer.

## Règles de conception de notre responsable
- Mécanismes génériques : alliés et ennemis ont la même nature et les mêmes lois, avec des équipements différents.
- Vaisseaux du monde en abrégé, générés en entier seulement au besoin.
- Durées et consommations calculées par la physique, jamais imposées. Orbites simplifiées, pas de problème à N corps.
- Simulation en 3D, affichage en 2D sous plusieurs vues.
- Toute attaque a une raison dans le contexte. Tout interdit peut être enfreint, à la marge.

## Pièges connus
- La suite d'essais complète prend environ 19 minutes, avec un processus par fichier et quatre à la fois.
- Une PR en conflit avec `main` ne lance pas la suite complète, sans le signaler.
- Deux PR vertes séparément peuvent casser ensemble.
- Une sauvegarde de vingt ans est proche de la limite de 1 Mo fixée par les essais.
- `Jeu(x)` prend un nom de fichier ; pour une graine, écrire `graine=`.
- Deux audits emploient les numéros F01, F02, etc. : préciser lequel.

## Arbitrages déjà faits par notre responsable
- 26/12 : simulation 3D, jeu en 2D avec plusieurs vues ; la 3D de quelques pièces vient avec l'abordage. Le modèle 3D réaliste reste secondaire.
- 26/12 : PR créées, poussées et fusionnées par Claude dès que les essais passent.
- 26/12 : pas de licence pour le noyau universel ; les briques sont réécrites, sans copie de code entre dépôts.
- 26/12 : fission à sa puissance réelle ; fusion à la puissance des projets publiés.
- 26/12 : bidouillage et piratage des pièces validés, avec la variante du génie à bord.
- 27/12 : La Parole a un générateur à fusion et une propulsion à plasma, au niveau technologique le plus bas raisonnable. Départ en 2156.
- 27/12 : propulsion nucléaire explosive proscrite sur et entre la Terre, la Lune et Mars, avec dérogation éventuelle pour l'armée martienne dans sa zone.
- 27/12 : missiles à propulsion chimique avant le nucléaire ; tirs de plusieurs semaines possibles.
- 27/12 : la défaite peut être très punitive ; l'univers garde la blessure et un nouveau commandant prend la relève ailleurs.
- 28/12 : un seul moteur, avec ou sans escortes ; « aux postes de combat » à tout moment ; attaquant et raison inconnus par défaut.

## Choix faits par Claude, que notre responsable peut revoir
- Un ennemi retiré à certaines missions pour compenser les vrais missiles.
- F05 : un appel radio lointain n'agit qu'à l'arrivée de la réponse.
- Documents de conception et protocole d'essais modifiés pour désigner `main`.

## Décisions à prendre
1. Difficulté des convois (question 1 plus haut).
2. Dégâts salle par salle pour tous (question 2 plus haut).
3. Client de bureau : y ajouter les deux vues, ou jouer seulement dans le navigateur ?
4. PR 24 du noyau universel : la fusionner, ou attendre la relecture de Codex ?

## Ordre d'avancement
Fait, dans l'ordre : version jouable 2D ; effectifs, justice et santé psychique ; vaisseau de départ ; catalogue des pièces ; combat spatial et capteurs ; propulsion et routes ; renseignement ; interdits et transport d'armes ; identification et communications ; vaisseaux du monde ; factions et trafic ; moteur unique ; constats d'audit.

Suite proposée par Claude, non validée par notre responsable :
1. GPT essaie `main` à la place de notre responsable et rend compte, notamment sur la difficulté des convois ; notre responsable tranche.
2. Dégâts salle par salle, s'il les retient.
3. Les deux vues dans le client de bureau, s'il l'utilise.
4. PR 24 du noyau universel.
5. Abordage, avec la 3D de quelques pièces.
