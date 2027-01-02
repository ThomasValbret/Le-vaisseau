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
