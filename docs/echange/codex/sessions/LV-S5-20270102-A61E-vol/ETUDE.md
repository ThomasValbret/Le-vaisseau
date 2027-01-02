# Étude séparée · Débit de la passerelle à forte accélération

LV-S5-20261231-A61E · 2 janvier 2027 · Cette expérience ne crée ni mode de jeu ni règle de simulation. Le menu de #149 s'arrête à 6 h/s.

Le pilote S5 appelle le réglage existant de la page avec une cible de 43 200, 86 400 ou 172 800 s/s. Il ne modifie ni le sélecteur, ni la boucle, ni le serveur. Il ne demande jamais au moteur de jouer 12, 24 ou 48 heures en un seul pas. Chaque hôte utilise une copie neuve de Première parole à 21 600 s. Les mesures de ce banc ne remplacent ni les études de S0 ni une recette des commandes du menu.

Référence et environnement identiques au [contrôle de #149](CONTROLE-149.md). Les six essais portent sur la tête 9232a5a8d9d2e5393029ba6ca723a72ca3ded07a, arbre 62da7065861e0117b2e74d8678ccbba63c350cce. Une file Web et une file Qt tournent en parallèle sur machine partagée. Une seule fenêtre par cible et hôte. Aucun classement de machines ou de cadences à partir de ces observations.

Depuis un dossier d’essai neuf par parcours, lancer tracer.py comme dans le [protocole](README.md), puis `node "$PILOTES/objectifs.cjs" PORT CDP HEURES`, avec le port du jeu, le port d’inspection Qt ou 0 pour Chromium, puis 12, 24 ou 48. Après 5 s nominales, lire l'indication de la page, prendre une capture réelle et cliquer Pause. Attendre la fin de la file, puis vérifier encore 1,3 s que le calendrier et les envois restent stables. La capture elle-même prend du temps.

[Mesures](objectifs.csv) · Le débit obtenu est le rapport entre les secondes jouées et le temps réel mesuré depuis la prise de contrôle jusqu’à la fin des réponses. L’indication prélevée avant la capture porte sur une fenêtre plus courte, donc son chiffre peut différer. Le temps de traitement provient de la mesure de l’hôte. La somme des demandes émises est contrôlée par le navigateur et la sonde Python. Le temps que la machine n’a pas réussi à demander n’est pas une dette à jouer au retour de pause.

La tranche initiale est de 60 s de monde, ensuite ajustée au coût du traitement. Une cible plus élevée ne rend pas les projections ni les calculs plus rapides. La prochaine mesure utile consiste à séparer les coûts du calcul et de la projection de lecture à découpage identique. Un changement de granularité nécessite une confrontation indépendante des échéances, trajectoires, tiers, consommations et observations. Les essais ne certifient pas ces invariants ni l’équivalence physique de pas différents. Aucune recommandation d’augmenter les plafonds de requête ou d’afficher une date non confirmée.

## Résultat

| Cible en heures de jeu par seconde réelle | Web en secondes de jeu par seconde réelle | Qt en secondes de jeu par seconde réelle |
|---|---:|---:|
| 12 | 11,438 | 12,286 |
| 24 | 12,198 | 12,915 |
| 48 | 12,164 | 11,826 |

Six exécutions réussies pour les contrôles de durée et d’arrêt, aucune cible atteinte. L’indication « débit limité » apparaît à chaque fois. De 92 à 129 secondes de monde ont été demandées et jouées selon la copie, aucun solde ni rattrapage après pause. Ce sont des essais de saturation du raccord, sans ajout de vitesse jouable. La durée totale inclut l’attente de la dernière réponse et la libération du contrôle.
