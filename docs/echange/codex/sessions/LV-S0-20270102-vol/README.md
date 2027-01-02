# Plan de vol · étude séparée du P0

**Propositions à évaluer, sans arbitrage de gameplay.** Base du banc 9232a5a8, #149. Dans une carrière en voyage, ouvrir Passerelle puis « Plan de vol · étude ». Les deux hôtes utilisent le même composant. La page écoute les projections reçues. Elle n’émet pas de demande de temps, n'appelle aucun pilote et n’écrit pas de commande. Les brouillons restent locaux. Pour revenir au bord, utiliser le bouton de retour ou Échap dans le panneau. Le monde conserve son allure, y compris si le panneau est ouvert.

## Ce que l’on sait et ce qui reste à produire

- L’offre chiffre un trajet possible. Le plan de propulsion retenu et son devis viennent de la mission. Son terme en jours peut comprendre la descente et les travaux. L’estimation de rendez-vous vient de la projection de navigation (DT.position). Seul un contact physique effectif puis l’amarrage autorisent leurs conséquences. Aucune estimation n'est une consigne.
- Les étapes et l’équipe indiquée aujourd’hui proviennent de navigation.vue. [S2](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8299563101) a vérifié que le champ par est recalculé à la lecture. Il n’atteste aucun auteur historique. L’auteur d’une révision particulière, le prochain ordre daté et les quantités vérifiées par ergol à destination manquent souvent. Montrer l’inconnu. Ne pas soustraire la consommation totale de plusieurs ergols à une seule réserve.
- La première prévision **observée dans cette ouverture** est figée. La date de réception et la révision restent consultables. Pour la persistance, S3/K et S2 doivent rattacher chaque version reçue à l’occurrence du vol, à l’ordre et à son auteur. Ne pas reconstruire un original depuis le dernier état. Sur une relève ou une nouvelle session, ne rien transporter sans droit de lecture. Une identité de mission persistante n’est pas encore fournie au banc.
- Sur Première parole, départ Terre–Lune à 21 600 s. Après 60 puis 540 s, l’estimation de rendez-vous est passée de J9 18 h 56 min 40 s à J9 18 h 58 min 07 s. Révision de 87 s. Le terme courant reste J10. Aucun contact observé pendant cet échantillon. Web et Qt WebEngine sous Linux, consultation et trois brouillons exercés sans changement de révision ni d’instant. Les versions, les incertitudes et les communications restent à étudier avant toute intégration.

## Protocole proposé aux propriétaires

| Responsable | Entrée et résultat attendus | Contre-épreuve |
|---|---|---|
| S2 et S3/K | Prévision centrale datée, calculée depuis les mesures effectivement reçues, masse estimée, poussée disponible, route ordonnée, incertitudes et réserves connaissables. Conserver source, version, unités et hypothèses. | Faire varier une vérité cachée sans modifier les observations. La prévision publiée doit rester identique. Un nouveau relevé reçu peut la réviser. |
| S4 | Délégation révocable pour un titulaire identifié, quart tenu, formation, fatigue, délai de préparation et de contrôle. Soumettre une modification importante au capitaine selon le mandat, garder une trajectoire physiquement permise si personne ne répond. | Absence, relève, indisponibilité, préparation inachevée. Aucun bonus de chance ni approbation inventée. |
| S6 avec S2 | Poste réel installé, alimenté, joignable, instruments en état, opérateur présent ou relais autorisé. Devis par ressource avec marges annoncées. | Poste détruit ou occupé, perte de puissance ou de données. Comparer les options réalisables selon la priorité déclarée. Écarter d'abord celles qui mettent en danger l’équipage, même si elles consomment moins. |
| S7 avec S2 et S4 | Préavis émis, reçu et traité par le port avec ses dispositions et ses propres délais. Séparer accord, créneau, interception, orbite, rentrée éventuelle, freinage et accès effectif. | Port indisponible, réponse tardive, atmosphère incompatible, carburant insuffisant. Un accord n’atteste aucune arrivée. Les autres acteurs continuent. |
| S1 | Mesurer séparément la conservation du calendrier, les écarts physiques à découpage différent et la calibration. | Par route, horizon et régime, conserver toutes les prévisions datées. Comparer au premier événement de même nature réellement observé, mesurer erreur signée, médiane absolue, quantile 90 et couverture des intervalles. Signaler déroutements et non-arrivées séparément. |

## Alerte reçue H−6

Le banc `python3.12 essai.py` vérifie le bornage d’une avance à partir des avis déjà reçus, la confirmation partielle, la réception tardive, l’annulation, la déduplication et la reprise libre. À l’échéance confirmée, une seule notification reçue interrompt l’accélération. La pause est l’option simulée au banc. Le solde reste manuel. Une nouvelle action ou une modification pertinente de l’ordre peut réarmer l’alerte. L’ETA en est absente. La réception ou l’annulation survenant pendant une avance doit d’abord être une échéance du contrôleur commun. Ce raccord et le stockage des clés dans les reçus restent à qualifier. Aucun changement dans la marche de carrière.

### Réception en cours de demande

À la suite de la [contre-épreuve S1](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8299038528), le banc prend en compte la prochaine échéance technique de remise ou de retrait. Le contrôleur coupe son calcul à cette date, traite les remises et les retraits puis relit les droits. Il ne révèle au joueur ni la coupure interne ni un message à venir. En cas d’échec de la remise, il poursuit le solde. Une demande de 172 800 s à t = 20 s avec seuil à 100 et remise à 125 est examinée après 105 s jouées. L’alerte tardive reçue interrompt alors l’accélération une seule fois. Le joueur peut reprendre les 172 695 s restantes. Le banc couvre aussi le retrait à égalité et le remplacement de l’ordre. Six tests isolés. Le calendrier de carrière et la persistance ne sont pas modifiés.

## Débit observé, sans promesse de vitesse

Entrée expérimentale par la fonction de régulation, sans nouveau bouton de carrière. Mesures Chromium Linux sous charge sur une copie du départ Terre–Lune, variante locale du P0 avant la dernière garde de refus. Cible en heures de jeu par seconde réelle. Chaque ligne part de la même sauvegarde. Le débit est celui des confirmations à la demande de pause. La colonne finale inclut l’unique réponse déjà engagée.

| Objectif | Temps actif réel | Confirmé à la pause | Débit acquis | Après réponse | Temps total réel |
|---|---:|---:|---:|---:|---:|
| 12 h/s | 5,435 s | 1 020 s | 188 s/s | 1 260 s | 6,592 s |
| 24 h/s | 5,407 s | 432 s | 80 s/s | 558 s | 6,018 s |
| 48 h/s | 5,412 s | 1 020 s | 188 s/s | 1 260 s | 5,999 s |

Aucune cible atteinte. Échantillons brefs et charge variable. Aucune extrapolation à la journée, aucun classement des machines. Les requêtes réelles font 60 à 240 s dans ces essais. Le serveur fixe les pas. Avant de viser ces débits, résoudre avec S2 et S3/K les divergences de trajectoire, d’ergols et de datation des observations. Comparer aussi les événements des tiers et les échéances. Ne pas augmenter le pas pour atteindre un débit affiché.

## Contre-épreuve sur une autre trajectoire

Le [témoin d’escale J51 de S2](https://github.com/ThomasValbret/Le-vaisseau/blob/5ba1ab14e2f2abad58416e2ed88d2c31f930d25d/docs/echange/codex/sessions/LV-SPATIAL-20261229-82aea8a3-temps.md) porte sur un pli intact et une autre sauvegarde. Prévision à 4 351 409,896 s. Amarrage à 4 349 700 s, déduit de la fin des travaux, soit 1 709,896 s avant cette prévision pour deux découpages. Les 9 000 s de calendrier sont jouées dans les deux cas. Un seul exemple ne calibre pas les prévisions.

Pour chaque passage routé, la cible du passage vient de l’origine solaire et de passage.quand. Une cible de passage ne date pas automatiquement une poussée. Proposer à S2 et S3/K de relier l’acte d’ordre à l’occurrence et à sa version à l’émission, puis à la réception individuelle effective. Aucun identifiant persistant ne doit être forgé depuis un titre, une destination ou la session du navigateur.

## Régulation et prévision en fin de spirale lunaire

[Anomalie S0 transmise à S2 et S1](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8299850291). Rejeu moteur sous Linux, CPython 3.12.14, PYTHONHASHSEED=42. Même résultat pour chaque séquence sur les trois versions testées, en comparant dates, estimation, décision, état de contact et réserves.

| Version | Commit | Arbre |
|---|---|---|
| Playtest C extrait | 7b93ff7e5f9fb0f7c926a9303e9924ccf5ca35bb | c8206b2698801cb57aa5f379317b1ff16b79f935 |
| #149 | 9232a5a8d9d2e5393029ba6ca723a72ca3ded07a | 62da7065861e0117b2e74d8678ccbba63c350cce |
| #150 | a44128ff1badc6d8f30757b07991c8680322cbe9 | bc2b958aab89f7c799ea1c52a8d79a5436b426cf |

### Préparer le témoin

Reprendre la carrière de test C standard, graine parole, Première parole Terre–Lune. À 21 600 s, programmation du réacteur pour Maud (60 min) et permanence de manœuvre pour Idriss. Départ, sauvegarde puis reprise, 1 801 s et neuf fois 86 400 s avec sauvegarde. La copie de la recette S0 à 801 001 s a pour SHA-256 `84ca40586c53ce7735dddac3e960a04f1bed6dd771b1cc7b7b406783e6c2a452`. Un autre encodage JSON peut produire une empreinte différente. Aucun fichier de partie distribué.

Sur cette copie, le rendez-vous est prévu à 832 814,472 s. Une demande de 86 400 s aboutit à la proposition de lecture à 833 400 s après 32 399 s jouées (54 001 s restantes). Les demandes de 21 600, 7 200 et 3 600 s l’obtiennent à 832 800 s. Dans les deux cas, le contrôleur rend le solde de la dernière demande sans réponse obligatoire au moment du constat. Aucun choix n’a été joué. Le port est physiquement détecté, le lieu de carrière indique encore Terre et aucun travail à quai n’est engagé.

### Réduire la différence à une seconde de demande

Après les deux premières tranches de 21 600 et 7 200 s, exporter à 829 801 s. La copie S0 d’essai, JSON en UTF-8 sans conversion ASCII, donne `ff43d38f46891a3743754b472390efab0696eeeb53dfad8cf59b4e7a916f6e43`. Il reste 3,950989 m/s à fournir sur la spirale. L’estimation de rendez-vous lue à cet instant est 832 697,547 s. Dans deux processus neufs, depuis la racine à tester, avec le chemin absolu de ce pilote si nécessaire, exécuter les deux commandes sur la même copie.

```sh
PYTHONHASHSEED=42 PYTHONPATH=$PWD python3.12 "$PILOTE" "$COPIE" 7200
PYTHONHASHSEED=42 PYTHONPATH=$PWD python3.12 "$PILOTE" "$COPIE" 7201
```

`PILOTE` désigne `rendez_vous.py` dans ce dossier. `COPIE` désigne la sauvegarde à 829 801 s. Pour le départ à 801 001 s, fournir les demandes en arguments séparés. Chaque exécution prend une copie temporaire. Comparer les résultats entre eux. La réussite des assertions comptables ne certifie pas la trajectoire.

| Demande | Pas maximal choisi | Jouées | Restantes | Reconnaissance du port | Décalage sur la prévision | Gaz restant |
|---|---|---|---|---|---|---|
| 7 200 s | 10 min | 2 999 s | 4 201 s | 832 800 s | +102,453 s | 582 529,733848 kg |
| 7 201 s | 30 min | 3 599 s | 3 602 s | 833 400 s | +702,453 s | 582 529,681294 kg |

La frontière vient de `Jeu._avancer_monde`. Au même départ, les deux derniers contrôles du port ont lieu à 832 200 puis 832 800 s, ou à 831 600 puis 833 400 s. Distances constatées à l’entrée respectivement 0,828 m et 5,117 m. Les 600 s d’écart concernent l’observation du rendez-vous, sans preuve de l’instant exact du franchissement continu. À date finale différente, le gaz diffère de 52,55 g. Les 60 000 kg de liquide restent identiques. Ne pas conclure à une destruction de carburant. Ce voyage unique ne constitue pas un échantillon de calibration.

Le calcul de proximité de `B3.surveiller_escale` ignore les arrivées sans travaux. Sur une extraction jetable de #150, enlever seulement ce filtre ne corrige aucun des deux résultats. La spirale est pilotée par l’impulsion restante dans `B3._tourner`. S2 garde la correction de la granularité. Ne pas dater le contact par l’ETA, déplacer artificiellement le vaisseau, changer les propriétés de propulsion ni traiter chaque seconde de tout le voyage par défaut.

Sur une seconde extraction jetable de #150, essai de localisation seul. Déclencher aussi la vérification à la minute quand l’impulsion restant à fournir sur la spirale devient inférieure ou égale à la poussée disponible par unité de masse multipliée par l’horizon de contrôle. Les deux demandes rencontrent le port à **832 740 s** après 2 939 s, soit 42,453 s après l’estimation de départ. Elles conservent 582 529,762270 et 582 529,763525 kg de gaz. À date égale, il reste donc **1,26 g d’écart**. Une date commune ne garantit pas la conservation de la trajectoire, des ressources ni des observations. Aucune des deux variantes de diagnostic n’est livrée dans le jeu.

## Débit sur les deux arbres P0

Rejeu S0 automatisé de Première parole au départ de 21 600 s. Demande à la fonction de régulation pendant environ 5,4 s, puis pause. Mesures des durées déjà confirmées au clic, divisées par la durée réelle. CPython 3.12.14, Chromium 156 et Qt WebEngine sous Linux. Une mesure par configuration, charge de la machine variable. Les débits ne sont pas un classement des hôtes ou des versions.

| Cible en h/s | #149 Web (s/s) | #149 Qt (s/s) | #150 Web (s/s) | #150 Qt (s/s) |
|---|---|---|---|---|
| 12 | 155,3 | 112,1 | 178,1 | 83,6 |
| 24 | 232,9 | 149,9 | 59,6 | 183,2 |
| 48 | 188,7 | 143,6 | 155,2 | 61,0 |

La plus petite cible demande 43 200 s/s. Aucune cible atteinte. Après retour de la requête en cours, les douze séries concordent avec la somme des secondes demandées au serveur et confirmées. La cible inaccomplie ne devient jamais une dette de calendrier.
