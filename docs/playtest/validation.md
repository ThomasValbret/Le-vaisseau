# Validation du playtest

## Environnement

- Machine cloud Linux `6.12.120+`, 4 processeurs.
- Python 3.12.3.
- Les mesures ci-dessous valent pour cette machine. Elles ne décrivent pas tous les ordinateurs des joueurs.
- Le serveur du jeu écoute `127.0.0.1`. Aucune URL de prévisualisation Cursor n'a été établie.

## Références Git examinées

- `main` : `2a096bb`
- `claude/project-thread-ye4bgx` : `eafb550`
- `thomas-codex` : `f84c510`, puis `6fd8b50`
- PR 22 : `e73b296`
- PR 24 : `2eb5dd5`
- `thomas-codex-repas` : `b9a5486`
- `thomas-codex-froid` : `382f60a`
- `thomas-codex-rangements` : `4a06cba`
- `claude/gifted-brown-w0lj5n` : `6dbda60`

## Essais de référence

Sur `main` `2a096bb`, avant les fusions :

```sh
python3 -m unittest
```

685 essais, OK, 590,983 s.

## Essais finaux

Sur la branche de playtest, après les raccords :

```sh
python3 -m unittest
```

814 essais, OK, 648,647 s. Aucun essai n'a été retiré.

Les essais ajoutés portent sur les repas raccordés, le froid, l'accueil, la sauvegarde, les symboles des locaux, la recommandation de navigation, les commandes du monde, le scénario de suite, le patient du scénario médical et l'ouverture du combat.

## Parcours navigateur

Graine `parole`, serveur `http://127.0.0.1:8770/` puis `8771` pour les scénarios.

- Accueil, nouvelle partie, grade « Capitaine de liaison ».
- Port : le pilote propose la longue dérive, 4 jours ; Solène recommande la demi-dérive, 2 jours.
- Départ, voyage de 4 jours, arrivée à la Lune, 2 100 crédits, bilan.
- Sauvegarde et reprise.
- Reprise d'un fichier absent : refus affiché sur l'accueil, sans fuite dans la partie suivante.
- Scénario Incendie : feu en cuisine, temps en pause.
- Scénario Gestion médicale : Maud, 3 jours, 1 lit sur 1.
- Scénario Combat spatial : après une minute, « Combat : chasseur ». Temps réel jusqu'à T+5 s. Le combat n'a pas été mené jusqu'à la fin.
- Scénario Après le premier voyage : carrière à quai sur la Lune, mission suivante visible.

Ce parcours a été exécuté par l'agent. Ce n'est pas un playtest humain.

## Mesures

Sur `127.0.0.1:8771`, graine `parole` :

| Opération | Durée |
|---|---|
| Ouverture du port après lancement | 301 ms |
| Page | 19 ms |
| Nouvelle partie | 303 ms |
| Commande `postes` | 151 ms |
| 10 minutes de bord | 190 ms |
| Sauvegarde | 208 ms |
| Retour à l'accueil | 1 ms |

## Anomalies corrigées pendant la validation

- Symbole de tuile en double.
- Grade personnel affiché à la place du grade de carrière.
- Reprise manquée silencieuse.
- Scénario médical sans patient visible à l'infirmerie.

## Limites

- Pas de playtest humain.
- Combat ouvert, non achevé dans le navigateur.
- Abordage, sauvetage et assaut non rejoués de bout en bout dans cette passe navigateur.
- Les tableaux de commandes demandent un défilement horizontal.
- Recharger la page conserve la partie en mémoire du serveur.
