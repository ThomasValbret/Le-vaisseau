# S2 · Web C du 2 janvier · Prévisions en vol

LV-SPATIAL-20261229-82aea8a3. Branche `codex/s2-temps-82aea8a3`. S0 garde le raccord commun du temps et des commandes dans #149. S1 garde la qualification indépendante. Ni fusion ni intégrale lancée par S2.

## Références et reproduction

| Source | Commit | Arbre |
|---|---|---|
| Playtest C d'origine | `7b93ff7e5f9fb0f7c926a9303e9924ccf5ca35bb` | `c8206b2698801cb57aa5f379317b1ff16b79f935` |
| main après #148, base S2 | `b32f129576bab3aab4f781765e5d471af3e60e6b` | `27c0ba96ce1f9eaa13f3ab53d8923454048510c7` |
| S2 · lecture de la route | `f87f594c0b1462f1430da207f6c47c32ea485c4e` | `8adf5710939ad0575286ac8b0d1e5e768ad746ff` |
| S2 · code et six nouveaux tests, devis compris | `ee6c3590add602179f1b1b85673a7bd675293c26` | `8b95c576ad131ac98a59749f5f2b36185c2d7a20` |
| Contrôle #149, sans S2 | `367f64a000ebde3dd6b3bb49b536ce7c7707718c` | `62da7065861e0117b2e74d8678ccbba63c350cce` |
| Projection locale S0 9232a5a8 et S2 ee6c3590 | `a02e3610d8b7b1e25ab2fc24f5342b250d44b9d7` | `4232e50c7ab6eabf9b368e0f1711148a492544e0` |

ZIP reconstruit par `python outils/distribution_c.py 7b93ff7e5f9fb0f7c926a9303e9924ccf5ca35bb C.zip`, SHA-256 `8664e42f2104d464b297ccb55c59f2e878d36ab868967995f46eb920d03acf30`, identique à la publication S0. Navigateur sur les fichiers extraits. Aucun accès aux modifications éventuelles de la copie du joueur.

Départ préparé Garant Terre–Lune, graine a, à 21 600 s. Chromium 156 automatisé, touche 2 (×10), clic Équipage pendant la première demande, espace et actualisation. Temps monotone du navigateur et chronométrage de Jeu.agir mesurés séparément.

| Mesure locale | Web C | Web main | Projection S0 et S2 |
|---|---:|---:|---:|
| Secondes réelles avant demande de pause | 5,066 | 4,989 | 5,433 |
| Secondes confirmées à la demande de pause | 9 | 9 | 35 |
| Après dernière réponse engagée | 10 | 10 | 46 |
| Délai réel jusqu'à cette réponse | 5,532 | 5,367 | 5,565 |
| Débit correspondant en s/s | 1,81 | 1,86 | 8,27 |
| Clic pendant le traitement | ignoré | ignoré | reçu |

Sur C et main, dix demandes de 1 s, toutes jouées, zéro solde. Dans la projection, six demandes de 2, 7, 8, 7, 11 et 11 s. Après pause, seule la dernière demande engagée est confirmée. Date conservée au rechargement. Rejeu des six tranches par Jeu.agir sur le ZIP, main et le contrôle #149. Identité à chaque confirmation de la date, de la position, de la vitesse, de la rotation, du centre de masse, des réserves et de l'estimation solaire. Le débit dépend de la charge de la machine. Un profil de main montre 0,522 s de recalcul des autres allures dans 1,829 s de fabrication d'état sous cProfile. La clé de suites_affichees dépend aussi de l'arrivée révisée. Ne pas réutiliser une réponse périmée pour masquer ce coût.

## Corrections et portée

- `chantier/bord3d.py` permet de calculer la poussée disponible sans inscrire ni solder l'élan de départ. Le pilote reste chargé d'engager les moteurs.
- `chantier/detours.py` lit le dernier effort propre de la coque dans le repère solaire. Relancer le guidage puis restaurer superficiellement le dictionnaire ne protégeait ni le plan ni les moteurs. Les devis de détour et de coupure lisent le régime effectif, y compris après import. En vol avec une échéance et sans poussée disponible, le devis de détour signale le défaut de moteur.
- L'horizon minimal de 60 s du tracé n'allonge plus la prévision. Une échéance dépassée est à réévaluer, sans tracé futur fictif. La durée révisée en jours civils tient compte des secondes du calendrier et des travaux à quai. Les conditions physiques de contact ne changent pas.
- `tests/test_previsions_vol.py` protège ces lectures, la dernière minute, minuit et la reprise. Avant corrections, quatre méthodes en échec sur la base, puis une méthode supplémentaire en échec sur le premier correctif pour les devis. Aucun test antérieur modifié.

Sur le ZIP Web, puis main Web et Qt, injection à 21 601 s d'une estimation à +23 s et d'une estimation dépassée de 1 s. La passerelle annonçait 1 h dans les deux cas. Sur ee6c3590 puis la projection, deux lectures de chaque cas par hôte donnent 23 s puis « arrivée à réévaluer ». Rechargement de page Web et actualisation de l'état Qt. Position, vitesse, date, réserves et réglages inchangés. Aucun amarrage. Le test représente une limite de lecture, pas une mesure de calibration. Le titre secondaire de la passerelle affiche encore l'estimation civile à la minute, à revoir avec S0.

## Essais S2

Linux, CPython 3.12.14, PYTHONPATH=$PWD, PYTHONHASHSEED=42, QT_QPA_PLATFORM=offscreen. PySide6 6.12.1, Qt WebEngine 6.140.0. Premier démarrage Qt arrêté faute de bac à sable SUID disponible. Essais locaux limités au serveur de test avec QTWEBENGINE_DISABLE_SANDBOX=1 pour ces processus uniquement. Aucun changement de lanceur. Aucun playtest humain.

Sur ee6c3590, quatre commandes ciblées disjointes, 9, 6, 3 et 8 méthodes réussies, aucun échec, abandon ou saut. Sur la projection locale, huit méthodes réussies avec recouvrement. Résultats distincts de la CI.

```sh
python -m unittest -v tests.test_previsions_vol tests.test_escale_lunaire
python -m unittest -v tests.test_evasion.Vol.test_on_part_de_la_lune_et_l_on_s_eloigne_de_la_terre tests.test_evasion.Vol.test_l_annonce_compte_la_descente tests.test_evasion.Vol.test_la_descente_mene_au_port tests.test_longues.Vol.test_le_pilote_suit_la_route_et_tient_la_date tests.test_plongee.Vol.test_la_carte_montre_la_plongee_puis_la_route tests.test_puits.Montee.test_la_carte_montre_la_spirale
python -m unittest -v tests.test_trajets.Carte tests.test_trajets.Choix.test_l_appoint_donne_l_elan_du_depart_puis_se_tait
python -m unittest -v tests.test_depart.Vol.test_un_detour_se_chiffre_puis_se_vole tests.test_depart.Vol.test_en_montant_vers_la_lune_un_detour_se_paie_d_avance tests.test_depart.Vol.test_un_detour_sans_volume_ou_a_moteur_fort_brule_d_avance tests.test_trajets.Vol.test_couper_ne_coute_rien_sur_l_erre tests.test_trajets.Vol.test_un_choix_en_route_montre_son_vrai_prix tests.test_evasion.Vol.test_couper_pendant_la_sortie_retarde_d_autant tests.test_plongee.Vol.test_on_ne_se_detourne_ni_ne_coupe_au_plus_pres tests.test_longues.Vol.test_couper_les_moteurs_recule_l_arrivee_sans_perdre_la_route
# Projection locale seulement
python -m unittest -v tests.test_cadence tests.test_previsions_vol
```

## Découpage et interprétation

Le pilote voisin s'exécute depuis la racine à tester, y compris celle du ZIP extrait. Fournir le chemin absolu du pilote s'il n'est pas dans cet arbre.

```sh
PYTHONHASHSEED=42 PYTHONPATH=$PWD python docs/echange/codex/sessions/LV-SPATIAL-20261229-82aea8a3-temps.py
```

Il utilise le contrôleur et les sauvegardes JSON de carrière. Il rapporte les différences entre le segment unique et les deux segments, avec et sans rechargement, sans considérer une divergence physique comme un succès. Le gaz est donné en kg restants, fractionné moins continu. Les clés d'observation et les dates sont comparées globalement, sans contenu de rapport.

Même résultat sur le ZIP C, main b32f1295 et la projection locale 4232e50c. Chaque comparaison a été faite en continu et avec reprise intermédiaire du trajet fractionné. Aucun solde ni divergence entre durée jouée et calendrier.

| Départ et demandes | Écart de position | Écart de vitesse | Gaz restant en plus | Clés exclusives et dates différentes |
|---|---:|---:|---:|---:|
| Garant préparé à 21 600 s, 60 ou 1 + 59 s | 117,553 m | 0,002341 m/s | 7,662 g | 0 et 0 |
| Première parole, ménage planifié à 360 min, départ, sauvegarde à 21 607 s, 43 200 ou 21 600 + 21 600 s | 62 783,293 m | 1,145303 m/s | 4,399590 kg | 19 et 1 |

La rotation diverge également de 1,156 × 10⁻⁶ et 7,692 × 10⁻⁶ rad/s respectivement. Centre de masse identique aux deux points finaux. La reprise ne corrige ni n'aggrave ces différences sur les quantités mesurées. S3/K garde l'interprétation des acquisitions, S2 garde l'écart de vol.

Une trace externe de B3.avancer est identique entre main et ee6c3590 à découpage fixé. Sur le long trajet, après 43 200 s mondiales, le bord reçoit 1 800 s ou 7 + 53 + 1 740. Premier point commun divergent à 45 000 s. Le cas proche de S1 en [8299038528](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8299038528) a donné une autre amplitude. Ne pas transposer les chiffres entre les deux préparations.

Rapprochement de 99a1e9ca et b32f1295, local e7fe9a3c499b4cc271dad47c3498dd063234cf7f, arbre 6e0a2c38e32e048ccb620f1b87bc5d457901468d. Sur les découpages 10 contre 1 + 9, 60 contre 1 + 59 et 120 contre 30 + 90, reprise à la coupure, écarts nuls de position, vitesse, centre, rotation et ergols. Approche à la seconde trop coûteuse pour l'imposer aux longs trajets. Aucun changement de quarts, de pas ou de file dans ce lot.

## Études transmises, sans décision de gameplay

1. S0 et S3/K. Distinguer estimation d'offre, plan retenu, prochaines étapes de navigation et prévision révisée. La date de rendez-vous en secondes mondiales dérive de (jour0 − 1) × 86 400 + DT._arrivee + B3._descente. La fin de travaux et mission.duree ne datent pas ce contact. Figer la première prévision effectivement remise, son auteur réel, ses observations datées, les hypothèses, les objectifs et les réserves prévues. Réviser par nouveau rapport. Une incertitude inconnue reste inconnue. Mesurer l'erreur signée à contact réel sur les vols comparables et documenter les détours et changements d'ordre.
2. S0 et S4. Pour H−6, seule une manœuvre identifiée, connue et annoncée peut donner une échéance. Une étape de navigation est une piste de calcul, sans preuve de réception. Borner l'avance à l'échéance causale, restituer son solde et rendre la main une fois par événement reçu. Une reprise ou une simple révision d'ETA ne réarme rien. Une délégation doit suivre l'ordre, les aptitudes, le quart et la présence réelle. NAV.auteur règle déjà le nombre de reprises du calcul, sans garantir ni la présence ni une transmission.
3. S6 et S7. Vérifier poste matériel, énergie, accès, observations et liaison avant la commande. Séparer émission du préavis, réception après propagation, autorisation, trajectoire et contact. Enveloppe actuelle B3 de 1 000 m et 2 m/s relatifs pour le rendez-vous portuaire. Ce critère seul ne démontre ni verrouillage mécanique ni rentrée atmosphérique. Approche orbitale à rattacher au référentiel du port et à la capacité de freinage. Une rentrée demanderait une enveloppe matérielle vérifiée, une trajectoire et des contraintes thermiques et humaines. Documenter les marges et refus, sans avantage économique à mettre l'équipage en danger.

Les cibles de 12, 24 et 48 h/s sont des débits de traitement à mesurer chez S0. Ne pas les utiliser comme pas du monde. Aucun nouveau registre de temps ou de connaissances, aucun déclencheur d'arrivée ou d'alerte sur la seule estimation.

## Complément de recette du 2 janvier après échange avec S1

Branche de preuves uniquement depuis 672b342ecef9d905e6733133ed638bc0ce85afdc, arbre bb4ddbe540903a93abb35561d710173b5f4b37cb. Garder la branche de production stable. Sur cette tête publiée, les quatre commandes ci-dessus ont donné 26 réussites. La CI rapide 53251867617 a donné 221 réussites distinctes du décompte ciblé. Aucune intégrale S2.

[Précision de S1](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8299038528) reçue. Le pilote de cette branche accepte désormais `--cas court`, `--cas 7` ou `--cas 2212`. Par défaut il lance les trois. Les deux départs longs rouvrent une sauvegarde à 21 607 s. La divergence apparaît dès ces sept secondes. Un seul envoi de 7 s ou quatre envois de 2, 2, 1 et 2 s font différer la position de 0,198 m et la prévision de 2,765 s.

Le second départ reproduit la sauvegarde S1, SHA-256 `4c689936801369eb43d506c7045ceb17cf0101db8c719c7cc94935f4522a0b09`. Le pilote externe S2 sur le ZIP Web C, main b32f1295, le contrôle #149 et 672b342e confirme ensuite, à 64 807 s, 147 412,937 m, 2,688586 m/s et +7,009747 kg entre une avance de 43 200 et deux de 21 600. Avec ou sans reprise à 43 207, 19 clés exclusives et la case 10,2,1 de personne-3 datée 46 800 contre 43 260. Il s'agit de deux défauts à suivre avec S3/K, la trajectoire et les observations. Chaque pas demandé a été joué au calendrier.

L'escale J51 fournit un témoin indépendant de la précision de prévision. Sauvegarde S2 du pli intact à 4 341 601 s, SHA-256 `29b01d4a6067212a3bf6ebb45b35bec5a9d9b16e57c7141a0fa5fc23bee5a597`. Voir la [recette lunaire](LV-SPATIAL-20261229-82aea8a3-escale-lunaire.md). Sur le ZIP, main et 672b342e, arrivée estimée à 4 351 409,896 s. Avec 8 999 + 1 ou 8 998 + 2 s, même amarrage à partir de 4 349 700 s, déduit de la fin des sept jours de travaux à 4 954 500 s après sauvegarde et reprise. Même réserve de 412 264,011 kg de gaz et 60 000 kg de liquide. L'amarrage précède l'estimation de 1 709,896 s alors que la date conservée, 4 350 601, correspond exactement aux 9 000 s jouées. Un seul cas ne mesure pas un biais moyen.
