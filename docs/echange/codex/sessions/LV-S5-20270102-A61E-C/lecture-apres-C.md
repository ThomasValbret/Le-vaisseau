# Première parole dans la passerelle commune

LV-S5-20261231-A61E · 2 janvier 2027 · lot indépendant de la navigation après C

## À reprendre par S0

Le socle publié de C est 7b93ff7e5f9fb0f7c926a9303e9924ccf5ca35bb, arbre c8206b2698801cb57aa5f379317b1ff16b79f935. La dépendance directe est S7 70e09d434eb6d1d549c904d64608f4aaa6e79b75, arbre 1e24f4ea5ac54cab9b17c5bf7c8c003dfb3ee57e. Après le lecteur de S7, reprendre uniquement le delta S5 **b5f63479edeadd84461b6ca4a99e409058518eef**, arbre 171329c53422232a515e4b923e1c23d46b9c0900. La tête suivante de codex/s5-apres-c-lecture-a61e ajoute ce document et le pilote. Aucun changement apporté aux branches des partenaires.

S0 conserve la composition avec les lecteurs de S3/K et l'amarrage de S2. Vérifier notamment chantier/interface.py autour de apres et de la restitution des événements. Le correctif de focus 69987950 est indépendant. Vérification git apply --check des deux différences de jeu.js dans les deux sens. Ce contrôle textuel ne qualifie aucune composition.

## Ce qui change

- chantier/interface.py vérifie l'identité et la capacité du titulaire avant de consulter lecture_pallas.reste. La console et le terminal indiquent la lecture en cours. Une réponse de début de lecture n'annonce plus simultanément « En route. ».
- vaisseau/jeu.py ajoute mission.lecture_restante, en secondes, uniquement pendant l'acte du titulaire. Aucune identité interne de lecture n'est envoyée. Une relève entre deux pas pouvait provoquer une KeyError sur la fiche de l'ancien capitaine. La projection croise désormais les quarts et le rôle courant. La consultation du canal utilise l'option de lecture existante de quarts.canal, sans réactiver les quarts.
- vaisseau/jeu.js et vaisseau/organisation.js affichent le temps restant sur le bandeau, le commandement, la mission et la passerelle. Suivre la lecture mène au panneau de mission. Le plan de vol et le pilotage restent disponibles. Aucun compte à rebours local ni accès au port déduit de la fin de la lecture.
- Aucune modification des ordres physiques, du calendrier, du format de sauvegarde, du versement, des technologies ou des objets. Pause volontaire et interruptions du moteur inchangées. Aucune réponse nécessaire pour utiliser le contrôle du temps.

## Contrôle du delta S5

Tests exécutés sur b5f63479, dans un worktree isolé. CPython 3.12.14, PYTHONHASHSEED=42, PYTHONDONTWRITEBYTECODE=1, QT_QPA_PLATFORM=offscreen. Node 24.22.3, Playwright 1.62.1, Chromium Linux 156.0.8078.79 sans écran, 1600 × 1000. Depuis la racine, avec le pilote lecture.cjs de cette note hors du worktree testé.

```sh
python3.12 -m unittest -v tests.test_pupitre_lecture_s5
node --check vaisseau/jeu.js
node --check vaisseau/organisation.js
python3.12 -c 'from tests.test_lecture_pallas import rendez_vous
from vaisseau.jeu import Jeu
r=Jeu(carriere=rendez_vous()).agir(dict(type="sauver",fichier="decision.json"))
assert not r["refus"]'
# Sur une copie de la sauvegarde de recette uniquement
python3.12 -m vaisseau --client web --sans-navigateur --port 8946 --partie essai.json
node "$REC/lecture.cjs" 8946 "$SORTIE"
```

Deux tests ciblés réussis en 90,181 s, aucun saut ni annulation. Consultations sans ajout au journal reçu. À une seconde de la fin, sauvegarde et nouvel objet Jeu depuis le fichier. À la dernière seconde, 600 crédits et un seul drapeau, inchangés à la seconde suivante. Dans le test de relève, l'ancien titulaire est encore dans les positions du bord. Sa fiche et le décompte ne sont pas transmis. Le nouveau titulaire est affiché. Les données des personnes de quart sont inchangées par la consultation. La lecture interrompue ne produit pas le drapeau.

Essai Chromium distinct, sur le rendez-vous préparé de tests.test_lecture_pallas, avant la première réponse. Le fichier d'entrée a été produit avant le dernier ajustement de présentation puis rechargé par le jeu testé. Ordre de lecture donné dans la page à 21 600 s. Aucun ordre supplémentaire à l'ouverture de la mission puis de la passerelle et de la vue 3D. Après Temps réel puis Pause, 21 602 s, reste 7 198 s. Même valeur après sauvegarde et rechargement de la page. Aucun substitut au serveur. Pas de trajet complet ni de recette humaine. L'amarrage corrigé testé par S7 et S2 sur une autre composition reste à qualifier avec cette vue.

Versions locales de diagnostic exclues de la livraison. Sur 39ebc644, un test réussi et une erreur de fiche après relève. Sur 5821f9f7, une erreur de préparation du test et un échec révélant une mutation des quarts par lecture du canal. Le traçage a identifié le chemin Jeu._personne → Q.canal → activer. Le contrôle final compare l'ensemble des personnes de quart avant et après affichage. Le premier emplacement du formateur JS chevauchait celui du focus. Son déplacement préserve la séparation des deux lots. Aucune intégrale lancée par S5.
