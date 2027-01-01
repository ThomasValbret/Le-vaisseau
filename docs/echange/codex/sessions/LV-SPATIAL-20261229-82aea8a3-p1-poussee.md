# LV-SPATIAL-20261229-82aea8a3 — P1 · Consigne et poussée disponible

## Références et périmètre

Base `main@393aa9ca7c4d3b20e2ead865a57563beea3709c4`, arbre `26832ab8f3a7f5b564d0c14dba5cc2a9f94a2fb3`, après #131 et #130. Branche `codex/s2-limites-poussees-82aea8a3`. Commit de code et de tests `320c102c381f576eaf1b50960d5551d8e35aaacf`, arbre `3a7ae5932b6be43f175c1f6ca4c7c0d3c281b889`. L’intégration de #134 suit sa propre CI et l’avis indépendant S1. [Coordination](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8269499876)

`Combat3D._mouvement_bord` transmet la translation autorisée à `Simulation3D.tenir()`. Le simulateur garde la validation numérique et la borne de la consigne de rotation. L’allocateur commun sature la force aux capacités des propulseurs en service. Les réserves, l’alimentation, la masse, l’attitude et la structure restent évaluées par le vol et le plan réels. La limite physiologique et l’autorisation du capitaine interviennent en amont via `VueAcceleration`. La restitution du maximum matériel du banc lit désormais la même accélération que son moteur. Les quatre fichiers modifiés sont `chantier/simulation3d.py`, `vaisseau/combat3d.py`, `tests/test_simulation3d.py` et `tests/test_registre_combat.py`. #42 touche d’autres passages de `simulation3d.py`.

## Essais

CPython 3.12.14, PySide6 6.12.1, `QT_QPA_PLATFORM=offscreen` et `PYTHONHASHSEED=42`. Sur la base `393aa9ca` avec les deux premiers témoins ajoutés, la simulation refuse 14 g et le raccord tactique transmet 12 g au lieu de 14 g. Sur le commit `320c102`, 33 essais réussissent sans échec ni cas ignoré avec la commande ci-dessous.

```sh
QT_QPA_PLATFORM=offscreen PYTHONHASHSEED=42 python -m unittest -v \
  tests.test_simulation3d tests.test_registre_combat tests.test_acceleration
```

Le témoin sans équipage dispose d’un moteur et de ses ergols. Il compare une avance demandée d’une seconde à quatre avances de 0,25 s après sauvegarde et reprise, à même cadence de calcul interne. Les deux parcours obtiennent 14 g, la même vitesse et le même prélèvement d’ergols. Avec le réservoir vide, la propulsion s’arrête. Le témoin en carrière autorise la demande de 14 g avec les règles de bord, vérifie son passage au simulateur et constate la poussée inférieure du matériel effectivement monté. Les autres essais vérifient les protections de l’équipage et les conséquences de la poussée.

Le commit `66f83308829988634da3af86bc0fff156bfb705c`, arbre `9348ef6ae789210abbb6331cd277eb314312b27a`, conserve une accélération de matériel explicitement renseignée à zéro. L’estimation à partir des tuiles sert aux données historiques dépourvues de mesure. Le pas inertiel de `Bataille` conserve la poussée faible réellement disponible, avec l’état du réacteur et les limites existantes. Sur le parent, le témoin échoue pour une disponibilité de 0 et de 0,005 m/s². Sur le correctif, les 95 essais de `tests.test_espace`, `tests.test_engins`, `tests.test_missiles` et `tests.test_munitions` réussissent sous le même environnement, zéro échec ou cas ignoré.

La composition locale de ce delta avec #134, `30795b02d0a579927b8872fd7a825fb7e40cabb9` / `7d3fd0860e5a3a370ef726f468ad58dff5ce7c3c`, réussit les deux méthodes de la recette Qt du seuil et la méthode `test_poussee_nulle_ou_faible_suit_la_capacite_reelle`. La composition sert à vérifier la compatibilité des deux deltas. L’intégrale de #134 porte sur sa propre fusion de contrôle.

## Sortie d’engagement et autres seuils

| Phénomène | Autorité constatée | Suite à qualifier |
| --- | --- | --- |
| Croisement tactique | `Bataille._au_large()` applique `ECART = 30 000 km` et un plus proche passage calculé à élan constant. `_juger()` en déduit une issue, avec une exception pour certaines salves adverses. | Une trajectoire diverge à cet instant. Pour conclure sur l’interaction, il reste à établir la capacité d’observer, de tirer, de continuer une poursuite ou de reprendre contact. |
| Veille et tir | `pistes_spatiales` porte les mesures et leurs dates. `veille_monde` vérifie les capteurs, le signal et le poste. `tirs_directs.preparer()` applique la portée de l’arme à la solution tirée de la piste. `liaisons_salves` vérifie le transport à la vitesse de la lumière. | À traiter ensemble lors du choix de rendre le calcul détaillé, avec témoins distincts de perte de piste, écart d’arme et reprise de contact. |
| Salve froide | La branche sans fiche mondiale de `Bataille._voler_salve()` emploie `2 * ECART`. Une fiche mondiale emprunte `projectiles.avancer()` et les contacts du registre. | Comparer les chemins d’essai et de carrière avant de retirer la condition historique. |
| Restitution | `Jeu._calcul_restituable()` exige une issue et un vol mondial pour les drones détachables. `Jeu._restituer_calcul()` consomme une continuation et `registre_spatial.pas_detail()` suit les objets actifs selon leurs besoins propres. | Il faut pouvoir rendre la granularité détaillée alors que les ordres, la poursuite, les trajectoires et les échéances restent valides. Une issue locale demande son propre fait et une application unique. Raccord S0/S5/S7. |
| Approche et vitesse relative | `chantier.approches._joindre()` annonce 60 000 km ou 25 000 km selon la surprise et borne la vitesse de rencontre à 4–40 km/s. `vaisseau.ancrage` peut obtenir la position et la vitesse du voyage à la date du monde. | Vérifier les chemins où les chiffres de scénario sont consommés et passer les états de voyage et leurs vitesses relatives aux interactions réelles. |
| Poussées faibles et repli | La base initialise l’accélération du lecteur historique avec un plancher de 0,5 m/s², corrigé dans ce lot. `bord3d.poussee_mini()` coupe des demandes faibles selon un seuil générique. Les manœuvres des adversaires emploient une accélération de fiche, une fraction plancher en cas d’avarie et des coefficients de repli. | Mesurer séparément la résolution de l’allocateur, la puissance minimale propre au moteur, l’épuisement réel, le vol balistique et les capacités d’un repli. La durée de retournement, les réglages de banque et les vitesses de guidage ont leur propre recette. |
| Suites d'une sortie | `campagne._suite_attaque()` efface une poursuite concernant la coque visée. `Adversaires._retirer()` et `_reorienter()` peuvent retirer immédiatement des salves. | Préserver une poursuite encore possible et représenter un rappel, une redirection ou une destruction par un ordre attesté et un effet du programme embarqué. Vérifier la dégradation du contact, le délai de transmission et l’onde en transit après reprise. |

Sur la fusion de contrôle #134 `7760d90df75299270ef068fe215b241ac9b4d3e9` / `c58051b13a7dec5cffaa3f673171721a7c313525`, le témoin `Continuations.engagement_au_seuil()` initialisé à 29 999 km reste ouvert à 5 999 s. Initialisé à 31 000 km avec le même écart d’élan, il donne `croisement` à 5 999 s. La chance de détection passive calculée par `_chance` vaut encore 463 sur 1 000 à 31 000 km. Dans les deux cas, la physique mondiale conserve la coque et la salve en vol après ce pas. Ce relevé mesure une capacité instrumentale, pas une acquisition constatée.

L’intégration de ce lot demande une relecture S0 des raccords de simulation et une CI sur l’arbre retenu. La sortie liée à `ECART` reste l’objet d’un lot distinct sur la suite de #134. La preuve attendue couvre deux trajectoires qui s’écartent avec possibilité de retour, un capteur ou une arme encore capable d’agir, des phénomènes en vol pendant la restitution et une sauvegarde à cet instant.
