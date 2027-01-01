# Les 26 familles de missions du Vaisseau

**Recette S5 du 1er janvier 2027 · LV-S5-20261231-A61E · pour S00, S0, S1, S4 et S7**

**La recette complète reste ouverte.** Le banc de campagne au jour a atteint les 194 enchaînements de décisions recensés dans les 48 versions. En temps continu, 24 familles sur 26 ont au moins une arrivée vérifiée après sauvegarde. Deux quêtes ont présenté une décision sans que le titulaire puisse alors donner l’ordre. Le blocage de Pavel a été corrigé dans #143 et vérifié sur le jeu publié.

| Niveau de preuve | Référence | Ce qui a été vérifié |
|---|---|---|
| Offres au port | #139 | 26 familles avec au moins une arrivée, 18 situations de départ préparées |
| Versions et choix | #139 puis B.2 | 194 chemins sur chaque arbre, avec deux relectures de chaque dénouement. Même série rejouée |
| Objectifs armés | #139 | 27 résultats textuels observés pour 6 objectifs, commandes et dénouements enregistrés |
| Contrôleur Jeu | #139 | 33 séquences de choix rechargées jusqu’à l’arrivée dans 23 familles, dont les trois choix de Fret urgent depuis une partie neuve |
| Contrôleur Jeu | B.2 | Une arrivée supplémentaire pour Sommet à bord sur une vedette et contrôle distinct du commandement |
| Navigateur | Candidat de #143 | Deux parcours automatisés sur la décision de Pavel, en refus puis en réussite. Le navigateur n’a pas servi à jouer les 26 missions |

**Pour examiner une mission**, chercher son titre dans [la matrice](matrice.csv), puis filtrer [le détail des 194 chemins](couverture.csv) par famille ou titre. Les deux dernières colonnes indiquent les essais du contrôleur en temps continu. 34 chemins distincts y ont atteint une arrivée rechargée, 160 restent sans cette preuve. L’arrivée après reddition figure parmi les arrivées. Le journal peut en donner un compte rendu trompeur. Une ligne sans essai en continu ne prouve aucune impossibilité.

## Décisions en vol et commandement

Les trois contrôles suivants commencent dans le générateur du jeu avec grade, coque et accès préparés. Le trajet, les interruptions, la décision, les heures et la relecture suivent le contrôleur normal. Les instants sont ceux de l’horloge du jeu en secondes, avec un départ à 21 600 s.

| Mission | Condition | Observation |
|---|---|---|
| Les voix de Pallas | #139, graine texte 1, aviso, Ceinture vers Mars | 94 avances. À 7 034 400 s, décision rechargée. « Le remettre intact, et dire que vous savez » refusé pour commandement indisponible |
| Essai d’un moteur | #139, graine texte 6, aviso, Mars vers Vénus | 80 avances. À 5 909 520 s, décision rechargée. « Couper à la limite prévue » refusé pour le même motif |
| Sommet à bord | #139, graine texte 2, modèle casques, Terre vers Lune | Choix 1 à 86 400 s. L’essai a consommé ses 31 itérations après 30 avances à 2 592 000 s. Le vol restait à vérifier. Cette borne appartient au script |
| Sommet à bord | B.2, même graine et trajet en vedette | Même choix à 86 400 s. Arrivée rechargée à 158 400 s. Indemnité 3 160 crédits, contact +15, service +14 |

### Ce que montrent les deux contrôles de disponibilité

Sur B.2, mêmes graines, même aviso et mêmes commandes. À chaque fin de pas jusqu’à la première indisponibilité, les instants concordent avec les vols de #139. L’instrumentation de recette observe l’état du titulaire à bord avant toute décision, puis le compare à une reprise. La mesure ne donne aucun droit de consulter un dossier médical en jeu.

| Trajet | Dernière mesure avec capacité de commander | Première mesure sans capacité | Après sauvegarde et reprise |
|---|---|---|---|
| Les voix de Pallas | 1 159 200 s | 1 245 600 s | Titulaire inconscient, présent, inscrit aux quarts, aucune décision ouverte |
| Essai d’un moteur | 1 675 920 s | 1 762 320 s | Même observation |

L’intervalle entre les deux mesures ne situe pas la seconde exacte du changement. L’inaptitude précède l’ouverture des choix. Le refus est conforme au contrôle des droits du titulaire. La cause de l’inconscience, les secours et la relève restent à instruire avec S4 et S7, séparément du choix de Pavel. On ne peut conclure ni à une impossibilité générale de ces deux quêtes, ni à leur achèvement par le contrôleur sur ces départs.

**Temps sans réponse confirmé sur Essai d’un moteur, B.2.** Le refus est reproduit à 5 909 520 s. L’export de la carrière est identique avant et après l’ordre refusé. Quatre demandes de 60, 3 540, 21 600 et 61 200 s donnent exactement 86 400 s simulées et aucun reliquat. À 5 995 920 s, après sauvegarde et reprise, la décision est identique, la réponse n’a produit aucune entrée de choix, aucun contrat n’est compté et le titulaire reste indisponible. Ce contrôle confirme la continuité sur la journée observée. Le même lendemain n’a pas été mesuré pour Pallas.

## Comment lire les preuves

Les 26 familles viennent de `chantier.travaux.TYPES`, avec 23 contrats ordinaires et trois quêtes uniques. Vingt-deux types ont deux versions selon le cadre. Le pli scellé et les trois quêtes donnent une seule version chacun. On obtient 48 versions. Les ordres scénarisés de l’ONU, les courriers et les missions liées à des événements du monde constituent des collections distinctes. Le cas de Pavel est un témoin séparé de continuité du commandement.

| Question | Preuve |
|---|---|
| Quelles missions ont atteint une arrivée ? | [Matrice des 26 familles](matrice.csv) |
| Quels choix successifs ont été essayés ? | [Les 194 chemins](parcours.csv) |
| Que deviennent le paiement, le contact, le service, le retard et les coques ? | [Conséquences des 174 chemins sans objectif armé](effets.csv) |
| Quels résultats de combat ont été obtenus ? | [Les 27 résultats par objectif](objectifs.csv) |
| Qu’a réellement chargé le contrôleur en temps continu ? | [Parcours avec Jeu](jeu.csv) et [Fret urgent](fret.csv) |
| Quelles branches ont été refusées au port de départ retenu ? | [Détail des offres acceptées et des décisions en cours de vol](port.csv) |
| Comment refaire les essais ? | [Protocole](Protocole.md) |

Une arrivée est le dénouement local du contrat et peut correspondre à un échec. Elle n’arrête pas la carrière. Les lignes sont des parcours alternatifs depuis une même décision sauvegardée. Les séries se recouvrent. On ne doit additionner ni les arrivées du port et celles du générateur ciblé, ni les parties tactiques et les chemins, ni les tests du dépôt et les contrôles de recette.

### Depuis les offres du port

Sur #139, `Carriere.offres` puis `accepter`, sauvegarde et reprise, `partir`, choix, règlement et deux relectures de la carrière au jour. Les 18 situations de départ sont préparées. Pour chacune des 26 familles, une offre a mené à au moins une arrivée. Les 82 arrivées, 14 refus et 3 passages au solveur armé couvrent les possibilités de ces départs. Aucun cas en erreur dans cette série. Les refus concernent dix familles. Onze refus correspondent à un poste vacant et trois à un équipement absent. Une branche refusée avant une deuxième étape compte une fois. Les trois engagements à engager séparément sont deux variantes du passage du blocus et l’assaut de la forteresse volante.

### Chemins et conséquences au banc de campagne

Le générateur du jeu fournit des contrats ciblés, avec des prérequis préparés avant le départ. On conserve une copie du contrat, puis on recharge la décision pour essayer chaque choix. La clé de décompte est la famille, le titre de la version et la séquence de choix. Les situations aléatoires de bord sont traitées à part. Les 174 chemins sans objectif armé et les 20 chemins qui en comportent un couvrent les 194 séquences recensées. Pour les deux versions de l’assaut, on obtient une reddition au cours des pourparlers, puis on essaie les trois réponses possibles. Aucun choix de bord extérieur à la reddition n’est compté à sa place.

Les mesures comparent le port atteint, la fin du contrat, l’unicité de l’arrivée et des choix journalisés, les crédits, la dette, le service, les relations, la confiance, les quêtes, les drapeaux et l’état agrégé des tuiles après deux cycles JSON. Le solveur historique passe par `campagne.tour` au jour. Seuls les parcours de la table Jeu attestent un passage par le contrôleur en temps continu.

| Observation sur les chemins sans objectif armé | Résultat |
|---|---|
| Indemnité | 53 chemins avec retenue attendue, deux avec prime. 149 comparaisons de retenue et quatre de prime à départ comparable ont le signe attendu. |
| Prime de témoignage | « Dire ce qu’il veut entendre » dans Aller voir et Boîte noire donne 80 % de plus. Le premier essai du vérificateur prenait toute valeur non nulle pour une perte. La comparaison vérifie désormais également le montant de la prime. |
| Service et client | Le service cumule les effets et trois points d’arrivée. La variation de contact est vérifiée avec le règlement final, y compris au seuil exact de 50 %. |
| Temps et avaries | Les 46 parcours prescrivant un délai durent au moins le temps supplémentaire annoncé. Les 60 chocs observés ont une trace d’impact et une augmentation de l’usure lors du choix. |
| Prises et butin | Quatre cas avec ajout d’une coque et quatre partages dont les montants se réconcilient. Ces contrôles ne prouvent pas la garde effective de personnes. |
| Éclats | 55 chemins comportent une action d’éclat, 51 ajoutent un éclat au compteur. L’attribution dépend aussi du niveau de mission, du grade et d’une éventuelle retenue. |
| Quêtes | Pallas, Essai d’un moteur et La flotte blanche. Les neuf issues inscrivent la résolution et empêchent immédiatement la reproposition. Les deux premiers choix de chacune inscrivent le drapeau de récompense, le troisième le laisse absent. |

La variation du solde inclut la vie du bord. Dans les situations de rang 3 ayant encore les versements de refonte à recevoir, l’ONU peut verser 4 000, 12 000 puis 30 000 crédits en plus. La colonne d’indemnité vient du journal d’arrivée. La confiance peut évoluer par d’autres causes que le seul choix. Les récits de sauvetages, de victimes ou de décisions politiques ne suffisent pas à certifier le devenir physique de chaque acteur sur plusieurs années.

### Résultats tactiques

Au banc de #139, les six objectifs ont donné 27 couples objectif et texte de dénouement. Quatre pour l’arraisonnement, quatre pour l’assaut, six pour l’escorte, six pour le bouclier, quatre pour le passage et trois pour la percée. La dispersion des convois, le nombre de cargos sans réponse, les passages avec ou sans tir et le sort de l’assaut sont séparés. Les ordres sont fournis aux calculateurs, sans prédéterminer les résultats. Les recherches supplémentaires de configurations peuvent inclure des ordres refusés. Les captures, dégâts, positions, trajectoires et réactions possibles ne se réduisent pas à ces 27 textes.

### Deux anomalies empêchent une validation générale

1. **Détention sans prise établie.** Sur #139 et B.2, contrat ciblé Chasse aux pirates, graine texte `0`, frégate, option 1, douze fins de tour. Le pirate s’échappe. Le paiement vaut 1 493 crédits et le nombre de détenus passe de zéro à un. Le détenu demeure après deux relectures. Même départ avec reddition du joueur, aucun détenu ajouté. [La condition de capture](https://github.com/ThomasValbret/Le-vaisseau/blob/f8005bfc44785e78641d05dc04824491166a3504/chantier/communications.py#L523-L528) laisse passer une perte de 50 % sans preuve d’abordage ou de transfert. La reproduction vient du solveur au jour. Le même défaut en combat continu reste à établir. S0 a confié à S7 la condition de prise réelle pour piraterie, assaut, reprise de vaisseau et otages, avec S2 pour l’accès physique, S5 pour la restitution et S1 pour le contrôle indépendant.
2. **Journal excessivement favorable.** Sur #139, le convoi n’a plus de cargo qui réponde. L’arrivée annonce « Mission accomplie » et 280 crédits. Le même libellé accompagne une voie du blocus où le port reste clos. Dans le contrôleur continu, un Couloir fermé repris en plein engagement puis suivi d’une reddition produit une arrivée à 491 400 s, un contact à −13 et 370 crédits, encore sous ce libellé. [Le journal](https://github.com/ThomasValbret/Le-vaisseau/blob/064042bc1f8351563442fe58009f8cb03ece8259/chantier/carriere.py#L1713) se fonde sur la perte totale de la prime, alors que le jeu distingue aussi [part reçue, contact et réponse du monde](https://github.com/ThomasValbret/Le-vaisseau/blob/064042bc1f8351563442fe58009f8cb03ece8259/chantier/travaux.py#L437-L461). Proposition transmise à S0 et S7, restituer séparément le résultat connu de l’objectif, le sort documenté des acteurs et le paiement.

### Une carrière sans préparation

Fret urgent, graine texte `2`, offre 11. Le contrôleur crée la partie, accepte, part et sauvegarde à 345 600 s. Chaque choix est ensuite joué dans un nouveau processus. Les trois arrivées sur la Lune sont sauvegardées puis rechargées. Un contrat compté dans chaque branche et promotion au grade de lieutenant.

| Décision | Arrivée en secondes | Indemnité | Solde final | Contact |
|---|---:|---:|---:|---:|
| Arrimer | 923 400 | 490 | 1 990 | +5 |
| Entrer dans la soute | 748 800 | 490 | 1 990 | +5 |
| Larguer | 748 800 | 318 | 1 818 | +2 |

Entrer dans la soute cause un impact sur cinq tuiles, la pire à 91 %. Arrimer aboutit 174 600 secondes plus tard dans ce vol. Le délai prescrit est d’un jour, l’écart d’arrivée mesuré inclut les conséquences de la conduite du voyage.

### Pavel à J234

La correction initiale S4 protégeait les quarts. Sur la projection S4 seule, la décision de carrière ajoutait encore confiance et journal avant un refus. Le complément du messager est passé par huit essais S4 ciblés. Le raccord de S0 applique le contrat de S7 avant les effets narratifs, conserve la décision au refus et reprend le retour client S5. La proposition est calculée avant les gains de confiance. Voir [la PR #143](https://github.com/ThomasValbret/Le-vaisseau/pull/143), [l’avis S7 sur les autres réponses](https://github.com/ThomasValbret/Le-vaisseau/pull/143#issuecomment-8276056086) et [l’avis indépendant S1](https://github.com/ThomasValbret/Le-vaisseau/pull/143#issuecomment-8275753514).

- À 20 131 200 s, deux refus sur copie préparée puis un autre après reprise en processus distinct laissent intacts l’export, la décision et les compteurs. Pavel reste à 361, le journal à 399 entrées, les reçus à 1 462. Un motif générique rend possible un nouvel essai. Aucun diagnostic privé n’est affiché.
- Après rétablissement puis indépendamment sur copie intacte, 17 affectations proposées et 17 émises. Le pilotage est attribué, la tâche de trajectoire reste sans titulaire capable. Un seul passage de l’étape 3 à 4, confiance de Pavel à 381, journal à 400, 18 reçus de consignes et un rapport. La copie intacte atteint 1 481 reçus. La session qui a déjà sauvegardé ajoute une notification de sauvegarde et atteint 1 482. Le succès résiste à la reprise sans double effet.
- Deux serveurs du candidat et Chromium automatisé ont confirmé l’affichage du refus réessayable et la sortie du choix en cas de succès. Le témoin privé initial est resté inchangé. Le correctif ne révoque pas rétroactivement les gains déjà inscrits par une version antérieure.

[Coordination S00, S0, S4 et S7 dans la boîte commune](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8274904141). Les autres anomalies, la perception au cours des voyages et les transferts de garde restent séparés de cette correction.

## Références et responsabilités

Branche documentaire `codex/s5-issues-26-a61e` ouverte sur #139. Aucun changement de règles, de tests historiques, de contrats ou de branches partagées. L’ensemble des contrôles utilise les moteurs du dépôt. Les versions d’exécution locales sont CPython 3.12.14, Node 24.22.3 et Chromium 156.0.8078.79. Les mesures de ce rapport sont des essais automatisés. La qualification indépendante revient à S1 et l’intégration à S0.

| Périmètre | Commit | Arbre Git |
|---|---|---|
| Début des essais, main après #139 | `064042bc1f8351563442fe58009f8cb03ece8259` | `8365db2842aa17d16866585fcc7a67722bfb7580` |
| Quarts S4 | `d69f19c9f4ff8190016c9ef00b1f590727cb83f1` | `55a19aa7ad0969fcd2e7116a3f9e9eabd2bdbe50` |
| Messager S4 | `0145cd73ec1378e83f536c6da6805407fc975eb6` | `021f06134d738c4b2646edfdf0419df1ae6d0414` |
| Raccord du contrat S7 par S0 | `e670910fe458d8b50a909343814243a84da3b15a` | `61d2d5e3ed38d332da6e8ee6bcf454d4b92eb0de` |
| Refus du client S5 | `e5f69d6d8a84b2c66d7f519d8dcb01623551ce5a` | `89b2ca339bc9a1be0305f9cc9232b858387e07eb` |
| Composition S0 de #143 | `f316813bfd919398febdc438d55d10ec328fee6c` | `84841c3b96637d07522b2e58dd1e165f383d25c9` |
| Contrôle GitHub de #143 | `34016b4e9513153ee1f5bbc80adfffd2f5743854` | `84841c3b96637d07522b2e58dd1e165f383d25c9` |
| Main après #143, B.2 | `f8005bfc44785e78641d05dc04824491166a3504` | `84841c3b96637d07522b2e58dd1e165f383d25c9` |
| Reddition S7, revue isolée | `5ec71098791bc4294c9b6fba557559a1714fe1c4` | `fec25d00df1934bfe3382e7d1341ec4d87e05a9d` |
| Prises S7, revue isolée | `1707f6f9be18362402e1a12422d263f1c12d8077` | `7f6673f65d34e74f1b0749cc15e8a74929e1fdf6` |
| Correction du contact S7, revue isolée | `97ebba152fd1e615eb1fd920829754b4cd3fb329` | `ddde89165a41c988faf26ff45416f51653c34d7d` |

### Essais distincts et limites

- Sur #139, `python -m unittest -v tests.test_flotte.Missions tests.test_campagne.Missions tests.test_assaut.EnCarriere` a réussi ses 20 tests en 5 150,950 s. Le contrôle complémentaire S4 `python -m unittest -v tests.test_quarts_j234` sur le messager a réussi ses huit tests en 75,293 s.
- Sur la composition de #143, `python -m unittest -v tests.test_quarts_j234 tests.test_refus_decision_s5 tests.test_choix_quarts` a réussi ses onze tests en 202,012 s. Les reprises de Pavel ont été rejouées sur B.2 publié. Les contrôles Chromium portent sur le candidat de même arbre. La source privée a gardé son empreinte et ne fait pas partie des preuves diffusées.
- [Intégrale GitHub de S0 sur #143](https://github.com/ThomasValbret/Le-vaisseau/actions/runs/53105803323). Les six journaux relus extraient le commit de contrôle ci-dessus avec CPython 3.12.16 et Qt hors écran. Le décompte par groupe est de 495, 462, 369, 342, 537 et 498, soit 2 703 tests dans 206 modules. Les 206 bilans sont OK, sans échec, saut ni annulation signalés. L’agrégateur `essais` est vert. Voir [le relevé par tâche](CI-143.csv). Cette intégrale appartient à #143. Les parcours S5, les propositions S7 ultérieures et le lot documentaire ont des preuves distinctes.
- Sur B.2, les 48 traces de contrats ciblés, neuf fichiers de combat et deux de reddition correspondent à #139 hors chronométrage. Les effets et le diagnostic de détention concordent octet pour octet. Les offres au port, les autres voyages et la recherche élargie des résultats tactiques restent attribués à #139.
- Sur la proposition de reddition S7, 53 tests de reddition, abordage, missions et combat réussis en 624,286 s. Le contrôle distinct de naufrage a réussi en 2,421 s. Le pilote du pli a échoué séparément, comme détaillé ci-dessous. Commandes dans [le protocole](Protocole.md).

### Contre-épreuves et actions demandées

1. **S7 et S2, garde effective.** Sur `1707f6f9`, le même pirate en fuite laisse zéro détenu après deux reprises. Le témoin de repli conserve aussi zéro détenu. Cette correction isolée ne qualifie ni le passage physique entre coques, ni une livraison à travers un sas fermé.
2. **S7 et S5, pli scellé.** Le [pilote de S0](https://github.com/ThomasValbret/Le-vaisseau/blob/d44a837aa95a3d6e0aaee6b2b8080cc98cbef403/docs/echange/codex/sessions/LV-S0-20270101-reddition-pli.py) sur `5ec71098` quitte avec le code 1. À 367 200 s, reddition à 60 000 km sans ancrage. Pour retarder, changer ou arrêter, les 1 500 crédits, le stock, le pli d362 intact et le registre sont préservés. Le contact monte de 0 à 4 sans transmission établie. La sauvegarde avant restitution est refusée par le dialogue. Une seconde plus tard, la sauvegarde et la reprise conservent le pli en route. Le [correctif S7](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8277614383) de `97ebba15` donne dix tests ciblés réussis en 118,683 s. Le même pilote sort à 0. Le contact reste à zéro dans les trois cas. Tous les autres champs enregistrés sont identiques, y compris le refus de sauvegarde. Le pilote ne conditionne pas son verdict à cette sauvegarde. S5 garde la sauvegarde intermédiaire à raccorder avec S0. Voir [la répartition](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8277512601).
3. **S0 et S1, suite de qualification.** Reprendre les missions sur la composition désignée après raccord. Confronter les comptes rendus aux observations accessibles, à la transmission effective et aux conséquences. Les trois parcours de Fret urgent offrent un témoin court en partie neuve. Les vols longs et les choix armés demandent une recette distincte des différentes issues en temps continu.
