# Performances

Mesures de cette passe, machine de l'environnement, sans prétendre à un équilibrage. Les chiffres anciens de 0,34 s pour 90 minutes ne décrivent plus le vol 3D ouvert.

## Avant correction

Révision de travail locale encore sur le coût publié, avant les caches et les pas adaptés. Intervalle : 30 minutes de jeu du voyage Terre–Lune, juste après le départ.

- temps réel : 26,4 s, avec `cProfile` ;
- 516 appels à `Simulation3D.avancer` ;
- coûts cumulés principaux : allocation des tuyères 9,1 s, alimentation et compatibilité 6,1 s, export complet 3,9 s, réconciliation 3,7 s, topologie 2,1 s.

Le voyage d'introduction demandait alors de l'ordre d'une demi-heure de calcul, ou davantage sous charge. Ce n'est pas un socle pour une carrière de plusieurs années.

## Après correction

Même intervalle de 30 minutes, sans profileur, après caches, instantané de pas, et pas adaptés. Le cap était tenu (`1 − cos` = 0,0009).

- temps réel : 14,5 s.

Sur six heures de jeu, relevé horaire : environ 20 s de calcul par heure simulée, distance passée de 384 467 km à 378 181 km, vitesse de rapprochement de 0 à 589 m/s. L'attitude a oscillé, puis s'est reprise. Ce relevé précède le bornage du taux de rotation.

## Ce qui reste cher

L'allocation des tuyères et le contrôle de montage restent les premiers coûts. Une rotation encore rapide garde des pas d'une seconde. La croisière tenue peut avancer par pas plus longs ; le vol sous-découpe encore la rotation et la consommation. La santé, l'air et la physique ne sont pas coupés.

Voyage Terre–Lune de référence, graine `trace`, après guidage corrigé : 1 091,9 s de calcul, 191 058 pas physiques, arrivée à 993,5 m et 1,578 m/s. Ce coût reste élevé pour une carrière de plusieurs années.

## Reprise du guidage

L'essentiel du coût venait de deux défauts, pas du nombre de vérifications : la coque oscillait sans fin autour de son cap, et le freinage retournait le vaisseau à chaque pas. Il fallait alors des pas d'une ou deux secondes. Le cap est maintenant tenu, le demi-tour se fait une fois, et la croisière avance par pas de 60 à 300 s.

- Terre–Lune, graine `parole`, vie à bord comprise : une vingtaine de secondes de calcul pour 56 heures de jeu.
- Lune–Mars, même partie : environ 130 s de calcul pour 41 jours de jeu. L'équipage arrive vivant.

La répartition de la poussée repart des commandes en cours au lieu de zéro.
