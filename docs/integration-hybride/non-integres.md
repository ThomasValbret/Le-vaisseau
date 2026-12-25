# Registre de ce qui n'est pas encore intégré

Chaque ligne dit ce qui manque. Une présence de fichier ne suffit pas.

| Id | Nom | Source | État | Ce qui manque | Effet joueur |
|---|---|---|---|---|---|
| HY-01 | Arrivée par le vol 3D | `navigation3d.py`, `propulsions.py` | INCOMPLET | Le trajet de carrière compte encore des jours. Le vol 3D suit la poussée historique et consomme la même cale, mais l'arrivée n'est pas l'enveloppe 1 km / 2 m/s. | On arrive comme avant, sans accostage physique. |
| HY-02 | Marche par le chemin 3D | `quarts.py`, `Plan3D.chemin` | INCOMPLET | Les quarts déplacent encore sur la grille du chantier, puis les cases sont recopiées. | Les étages existent ; le moteur 3D ne décide pas encore chaque pas. |
| HY-03 | Feu unique | `objets_bord`, `simulation3d._incendies` | INCOMPLET | Les feux de carrière restent l'autorité et sont reportés sur le volume. La propagation 3D est coupée en carrière. Le feu 3D n'est pas encore la seule source, et un local non accessible est reporté sur la case praticable la plus proche. | On voit le feu sur le volume ; l'extinction reste celle des quarts. |
| HY-04 | *La Parole* trois ponts | `partie3d.la_parole`, a-faire | NON_INTEGRE | Cabine, capteur, soutes et masse non accordés. | Le départ reste le plan historique à un étage. |
| HY-05 | Combat lié au vol 3D | `combat.py`, `combat3d.py` | NON_INTEGRE | Le combat historique reste sur son tableau. `combat3d` n'est pas branché à `Carriere`. | Le combat se joue encore comme dans l'archive. |
| HY-06 | Abordage multi-étages | `abordage.py`, PR 35 | INCOMPLET | Les abordages historiques restent jouables ; les plans adverses ne sont pas tous convertis en volumes. Sur le scénario d'essai, un combat de corsaire fini en `croisement` ne lance pas l'abordage : celui-ci n'apparaît que si le combat finit `perdu`. | L'abordage n'utilise pas encore le plan 3D adverse. |
| HY-07 | Stocks 3D locaux | `simulation3d`, rangements | INCOMPLET | Les piles historiques restent l'autorité. Le moteur 3D n'a qu'un index. | Pas de second stock, mais pas encore de prélèvement 3D case par case. |
| HY-08 | Client Qt de commandement complet | `desktop_3d.py` | INCOMPLET | La vue 3D ouvre la carrière. On y achète, étudie et installe une technologie, on règle les repas, on ordonne une marche, on ouvre une porte, on chausse les bottes une fois sues, on achète un grade par influence. Le combat, les drones, le chantier, l'arrivée physique et le chemin 3D restent ceux de la page, ou ne sont pas encore ceux de la carrière. | Une partie entière se joue encore surtout sur `--jouer`. |
| HY-09 | Santé anatomique | `thomas-kimi-santé` | NON_INTEGRE | Pas d'implémentation distincte retenue. Décision : laisser de côté. | Blessures historiques seulement. |
| HY-10 | Playtest humain | mandat | NON_VERIFIE | Aucune séance humaine dans cet environnement. | Les captures et essais automatiques ne remplacent pas une partie jouée. |
| HY-11 | Comparaison monde 50 ans | mandat §78 | VERIFIE_PARTIEL | À quai, mode jour, trois graines, jusqu'à 50 ans, et 100 ans pour `parole` : monde, société, crédits et relations identiques à `b50399f`. Un voyage minute par minute de plusieurs années n'a pas été comparé. | Le monde à quai ne diverge pas. Un long voyage en quarts reste à mesurer. |
| HY-12 | *La Parole* dans le client, étages | PR 34/35 | INCOMPLET | La page montre un étage à la fois. La conversion 3D des 39 modèles est testée côté moteur. La coupe d'un aviso montre un pont, encore peu meublé. | Un modèle à tour peut encore mal se lire. |
