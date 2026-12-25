# Performances

Mesures de cette séance, machine de l'environnement, sans prétendre à un équilibrage.

- 90 minutes de carrière après le départ : environ 0,34 s.
- 90 avances d'une minute : environ 0,9 s.
- `tests.test_hybride` et `tests.test_desktop_3d` : 18 essais, environ 5,5 s.
- Une passe de 79 essais (hybride, quarts, jeu, moteurs 3D) avait pris environ 418 s, surtout à cause des voyages longs de `test_jeu` et `test_quarts`.

La répartition de croisière est mise en cache tant que la force demandée ne change pas et que la rotation reste faible. Recalculer à chaque minute rendait les essais historiques trop lents. Ouvrir les portes de coursive évite aussi qu'un passage fermé force des pas de fuite.
