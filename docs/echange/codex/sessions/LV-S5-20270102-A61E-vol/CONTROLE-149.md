# Contre-épreuve S5 de #149 · 2 janvier 2027

**Avis ciblé favorable sur les commandes et la conservation des durées testées.** Une réserve de formulation reste à traiter. Ces mesures n’impliquent aucune autorisation de fusion, de distribution ni de modification des règles de vol. S1 garde sa qualification.

## Référence réellement exécutée

Code de S0 sur `codex/s0-temps-vol-20270102`, tête `9232a5a8d9d2e5393029ba6ca723a72ca3ded07a`, arbre `62da7065861e0117b2e74d8678ccbba63c350cce`, sous-arbre vaisseau `ff269cce6d70e6c4808cc2408d34f0c4b81b5963`. Worktree détaché propre avant et après. Contrôle GitHub `367f64a000ebde3dd6b3bb49b536ce7c7707718c` de même arbre, parents main `b32f129576bab3aab4f781765e5d471af3e60e6b` et tête de #149. Exécution sur la tête, contrôle Git sur la fusion proposée.

Voir le [protocole de départ](README.md) et les pilotes initiaux à dc977dda5433c3e493cc03be76f74266ebe6e241. Même préparation, même départ SHA-256 `09c7d855d425ae3eb9b7bf0b6eb84a22d9bc857555f675d4e526856a3e9f4656`, CPython 3.12.14, Node 24.22.3, Playwright 1.62.1, Chromium 156.0.8078.79, Qt 6.12.1 WebEngine 6.140.0 Chromium 140.0.7339.264 hors écran. Les deux hôtes utilisent les mêmes pilotes, sans réponse simulée ni attente artificielle du moteur. Une première connexion CDP de mesure Qt a précédé l’ouverture du port et échoué avant tout geste. Même départ rejoué après disponibilité, avec succès.

## Résultats sur serveurs et copies séparés

Remplacer PORT et CDP dans chaque commande, CDP valant 0 sur Web. Lancer `tracer.py` dans le dossier du serveur, puis le pilote depuis le même dossier. Les lignes ok de [essais149.csv](essais149.csv) identifient les exécutions du candidat, les lignes ref reprennent le refus avant correction. [file149.csv](file149.csv) est un extrait des observations de window.mesuresVol, sans arguments, ticket ou données d’état privées. Ne pas additionner ces deux mesures du même événement.

| Série | Commande | Web | Bureau Qt |
|---|---|---|---|
| Ms | `node "$PILOTES/mesure.cjs" PORT CDP 60` | 93 s en 11,031 s, soit 8,43 s/s | 74 s en 13,190 s, soit 5,61 s/s |
| Obs | `node "$PILOTES/commandes.cjs" PORT CDP` | 60 puis 600 / 60 / 540 | 60 puis 600 / 60 / 540 |
| Pile | `node "$PILOTES/file.cjs" PORT CDP` | 2 en attente, 0 transmis | 2 en attente, 0 transmis |
| Ref | `node "$PILOTES/refus.cjs" PORT CDP` | 64 740 / 0 / 64 740, reprise masquée | Idem |
| Fix | `node "$PILOTES/recu.cjs" PORT CDP` | 10 puis 600 / 50 / 550 | 10 puis 600 / 50 / 550 |
| Reste | `node "$PILOTES/recu.cjs" PORT CDP --reprendre` | +550, total 600 / 600 / 0 | Idem |

Les triplets signifient demandées, jouées et restantes en secondes. Les six parcours automatisés ont réussi sur chacun des deux hôtes. Mesure ponctuelle sous charge, distribution de charge et découpages différents. La cible de 60 s/s n’est pas atteinte ici. L’animation ne sert à compter aucune durée. Pas de validation des objectifs 12, 24 ou 48 h/s.

- Ms. Touche 3 puis espace après 6,543 s Web ou 7,109 s Qt, temps total jusqu’à la fin des réponses dans le tableau. La demande distincte de 600 s permet désormais le clic Passerelle et la commande aide en plein traitement. Le calendrier correspond aux durées confirmées.
- Obs. Touche 4, convocation Machines à la souris puis Entrée sur etat pendant le premier traitement. Saisie sur l’instant 21 600, traitement à 21 660, convocation unique et commande suivante dans l’ordre. Le temps passé à attendre la file est distinct du délai physique de l’entretien. Refus de jours 1 en mission. Actualisation pendant la demande de 600 s, rencontre à 21 720, restitution du solde 540, sans ticket ni nouvel envoi. Sauvegarde périmée refusée, écriture courante acceptée une fois.
- Pile. Écoulement manuel de 600 s, deux ordres encore dans la file quand le document est rechargé. Les deux hôtes annoncent les deux ordres non envoyés et l’absence de renvoi. Le serveur n’a traité que l’avance. Fermer l’avis n’avance pas le monde.
- Ref. Pendant la marche sans pause préalable, après la convocation, jours 1 est refusé. Sur C et main antérieur, le bouton Jouer le reste convertissait ce refus de commande à quai en avance de 64 790 ou 64 789 s. Un clic réel avançait de 50 ou 49 s avant la rencontre. Trois échecs de référence. Sur #149, aucun bouton de reprise pour la commande refusée, le solde reste expliqué.
- Fix. Découpage identique à la référence obs de main, 10 s avant la convocation, puis 600 s demandées. Après actualisation, la révision 5 retrouve 50 jouées et 550 à jouer, sans ticket. GET sans clé ne retrouve aucun reçu. Sauvegarder puis actualiser avant la confirmation. Le compteur signale un envoi, le serveur enregistre une écriture et la révision 6 ne réutilise plus le reçu. Aucun renvoi ni progression. Avis d’envoi non confirmé visible.
- **Réserve** sur Fix. Une seconde ligne dit « Avance sans confirmation (actualisation en cours d’avance) » alors que l’actualisation concernait une sauvegarde et que l’avance avait été confirmée à la révision 5. La protection de révision est correcte. Proposer « Dernier reçu d’avance indisponible pour cette révision » quand le reçu est devenu périmé. Le pilote vérifie l’incertitude et le verrou de reprise, il ne consacre pas le libellé.
- Reste. Même départ et même interruption. Cette fois le capitaine clique Jouer le reste à la révision 5 sans répondre au dialogue. Une seule nouvelle avance de 550 s est traitée. L’heure finale est 22 210 s et l’interface est en pause.
- Quatre relectures `python "$PILOTES/relire.py"` en processus distincts sur Obs et Fix. Calendrier, physique et JSON cohérents à 21 720 s ou 21 660 s, une seule convocation, rapport encore inconnu. Pas de reprise testée sur stockage de session désactivé.
- Isolé sur cette tête, `python -m unittest -v tests.test_cadence` réussit deux tests, sans échec, annulation ni omission. Le témoin `node tests/cadence.cjs` également exécuté est couvert par le premier test. Aucune intégrale lancée par S5. Aucun verdict transféré d’une autre branche. Aucune recette humaine.

Les essais ne prouvent ni l’invariance physique à des découpages différents, ni la précision des prévisions. S2 et S3/K gardent la qualification de la trajectoire, des réserves et des observations. L’échéance grossière mission.duree au départ et la date issue de DT.position une fois en vol ont des sources distinctes dans les mesures. Les propositions de plan, H−6 et de délégation restent hors de cette qualification.
