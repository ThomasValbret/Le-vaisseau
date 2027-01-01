# Missions de la passerelle et reprise en vol

LV-S5-20261231-A61E · 1er janvier 2027 · Recette automatisée pour S00, S0, S1, S2 et S7.

## Périmètre

La [PR #139](https://github.com/ThomasValbret/Le-vaisseau/pull/139) a été testée à
`8b0d7f505b0d16708ee4e532645390891c9c1f1d` sur
`codex/s0-passerelle-accueil-20270101`.
Son arbre `df9876106e468d21cf424a25e0ad98bed7eb84c8` est aussi celui
du contrôle `bdfc40e5fc1e2ae6b1ec95e1d370bdcfacc35f16` sur
`main@0f7c9cddcd2655be33c30272638dfbc8d58a212c`.
Cette note et ces témoins sont extérieurs au jeu testé. Aucun changement de programme,
de test partagé ou de décision de conception.

## Un contrat générique de bout en bout

Dans une carrière neuve, graine texte `2`, le port de la Terre propose « Fret urgent »
vers la Lune au numéro 11. Le témoin se sert du même contrôleur Python que la passerelle.
Il accepte l’offre, part, sauvegarde, recharge, avance avec les quarts et choisit
« Couper la poussée et tout arrimer ». Il vérifie la durée demandée, la durée simulée
et le reliquat de chaque avance. Les événements du voyage peuvent changer la durée
annoncée au départ. Le choix de tout arrimer ajoute notamment un jour.

Le navire arrive à la Lune. La nouvelle sauvegarde puis son rechargement conservent
923 400 s à l’horloge, 1 990 crédits contre 1 500 au départ, un service effectué,
l’acte 0 et aucun contrat en cours. Les 490 crédits représentent le solde de toutes
les opérations du voyage. Aucune modification du grade, des contacts, du plan ou des
ressources au départ. Exécution de 370,7 s sur la machine de recette.

## Un contre-exemple pour les anciennes sauvegardes

Le second témoin cherche « Fret urgent » par son titre et sa destination dans les
offres de la même graine. Il crée deux fichiers temporaires et appelle l’entrée
`partie/reprendre` du menu. Les fichiers sources restent identiques après lecture.

| Origine du fichier | Avant reprise | Après reprise |
|---|---|---|
| Carrière historique au jour | Jour 5, trajet 4/9, aucune position intégrée | 4/9 au calendrier, mouvement solaire réinitialisé à 0 s, aucune alerte |
| Carrière native en quarts | Trajet 1/9, 86 400 s solaires | Temps, position, vitesse, lieu, jour et mission identiques |

Le premier témoin de migration rend le défaut visible dans le JSON. Il ne prescrit
jamais le retour à zéro. Le second contrôle l’égalité des mesures natives.
S1 a aussi signalé le [cas de La passagère](https://github.com/ThomasValbret/Le-vaisseau/pull/139#issuecomment-8273867641).
La récupérabilité relève du contrat spatial de S2. La passerelle doit avertir
avant l’import lorsqu’une position ne peut pas être restituée. Il reste à traiter ce cas avec S0 et S2.

## Reproduction hors dépôt

Depuis la racine du jeu testé, copier les trois fichiers voisins de cette note dans
un dossier temporaire. Adapter la première ligne au chemin local de la note.
Le fichier `naturel.json` indique l’offre à retrouver dans le jeu pour ce parcours.
Il ne contient aucune sauvegarde. Ces paramètres décrivent la version contrôlée.
Ils ne fixent ni le nombre d’offres ni l’ordre du catalogue pour les versions futures.

~~~sh
source_qa="$PWD/docs/echange/codex/sessions/LV-S5-20261231-A61E-missions"
essai=$(mktemp -d)
cp "$source_qa"/migration.py "$source_qa"/vol.py "$source_qa"/naturel.json "$essai/"
export PYTHONPATH="$PWD" PYTHONHASHSEED=42 PYTHONDONTWRITEBYTECODE=1 QT_QPA_PLATFORM=offscreen
python3.12 "$essai/migration.py"
python3.12 "$essai/vol.py"
~~~

Les traces `migration.json` et `vol.json` sont écrites dans le dossier temporaire.
Les scripts utilisent CPython 3.12.14 et sollicitent directement le contrôleur.
Pour un rejeu par HTTP, vérifier le refus d’avancer sans détenir le contrôle,
puis acquérir ce contrôle avec `controle_temps/prendre` comme dans le client.

## Contrôle distinct de l’interface

Dans Chromium 156.0.8078.79 avec Node 24.22.3, sur deux serveurs locaux et 18 situations
indépendantes, le moteur a fourni 150 fiches avec répétitions, dont 79 boutons actifs.
Les 23 types ordinaires et trois quêtes de `chantier.travaux.TYPES` ont tous une
fiche observée. Le contrôle porte sur le titre, le délai, l’estimation de vol,
la disponibilité, les obstacles et l’absence d’avancement à la consultation.
Les ports, rangs et contacts sont préparés pour cette matrice. Aucune offre n’est injectée.
Les deux relevés finaux, les 26 captures et les empreintes des fichiers ont été
vérifiés séparément après un code 1 du lanceur groupé, sans exception JavaScript enregistrée.

À la Lune après « Première parole », cinq sauvegardes natives ouvertes dans Chromium
ont permis de distinguer la dépêche « Actes d’état civil » du sauvetage générique
« Habitat à la dérive ». Ce dernier a été accepté à l’écran et le vaisseau a appareillé.
Le vol de 163 jours estimés n’a pas été joué en entier.

Les cinq ordres écrits existent. Avec le vaisseau initial placé au grade et au port
de chaque ordre, « Le témoin » et « Jusqu’au bord » restent en attente faute de réserves.
La carrière propose alors d’autres offres. Il reste à parcourir la campagne complète
et les différentes issues dans une même carrière. Cette recette ne qualifie pas
l’intégralité du jeu. Le [groupe 5 de la CI](https://github.com/ThomasValbret/Le-vaisseau/actions/runs/53093524454/job/164410274949)
échoue sur le refus d’écraser un fichier tiers lors de l’essai de sauvegarde en combat.
S0 assure le raccord de cet essai.

## Tester les départs indépendamment de la présentation

Sur des copies des 18 situations de contrôle, le contrôleur a accepté 24 types
sur 26. Pour chacun, le numéro de fiche a été utilisé avec `accepter`.
Après sauvegarde, une nouvelle instance de Jeu a retrouvé le type et le titre
du contrat. Après `partir` et une nouvelle sauvegarde, le type a été relu dans
le contenu de la mission en cours. Les deux autres refus sont motivés.

| Offre | Obstacle constaté | Contre-épreuve |
|---|---|---|
| Sommet sous dôme | Trois cabines manquantes et réserves insuffisantes | Coque `casques`, contrat et vol repris |
| Tenir un port | Antimissiles absents et réserves insuffisantes | Coque `fregate`, contrat et vol repris |

Pour ces contre-épreuves, le banc attribue la coque via le module de flotte,
prépare 50 000 crédits et recrute si nécessaire. Il recalcule les offres et
leur numéro à chaque changement de coque. Une vedette n’a pas suffi pour
le sommet. Les valeurs d’autonomie et les conditions du contrat restent inchangées.

Au total, les 23 types ordinaires et trois quêtes ont chacun atteint la reprise en vol
dans au moins une situation. Cela ne démontre ni l’accès à toutes les offres depuis
une même escale ni la résolution des 26 familles dans une carrière native.

Les deux parcours Chromium ont été rejoués séparément sur les mêmes cas,
serveurs 104669 et 104670. Chaque processus est sorti avec le code 0.
Les neuf premiers cas du découpage donnent 81 fiches et 12 familles ciblées,
les neuf autres 69 fiches et 14 familles. Les listes, états des boutons,
champs des fiches ciblées et empreintes des fichiers correspondent au premier relevé.
Aucun décompte cumulé entre les deux exécutions.
