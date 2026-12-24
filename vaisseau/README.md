# Mode d'emploi du prototype

Vous commandez un cargo qui doit freiner pour se mettre en orbite de Cérès, en 2155. Un module tombe en panne, puis un message arrive. Il est peut-être faux. Une partie dure de 8 à 10 quarts de 6 heures.

## Lancer

Il faut Python 3.11 ou plus récent, et rien d'autre. Depuis la racine du dépôt :

```sh
python3 -m vaisseau              # situation tirée au sort
python3 -m vaisseau --graine 2   # rejoue toujours la même situation
```

Sous Windows, remplacez `python3` par `py`.

## Jouer un quart

1. Lisez l'écran. `->` indique la valeur prévue à la fin du quart avec vos ordres actuels.
2. Donnez vos ordres. Chaque ordre affiche aussitôt son effet : `1 reparer vie`.
3. Tapez `fin`. Le rapport dit ce que chacun a réellement fait, et pourquoi.

| Commande | Effet |
|---|---|
| `1 reparer vie` | Maud répare la survie. Modules : `reacteur`, `vie`, `passerelle`, `com`, `infirmerie` |
| `1 reparer vie piece` | pareil, avec une des trois pièces de rechange |
| `3 tenir passerelle` | Solène pilote, le freinage avance plus vite |
| `5 soigner 2` | Awa soigne Idriss |
| `4 verifier` | Tomas contrôle le message : immédiat, mais il peut se tromper |
| `4 confirmer` | Tomas interroge le vrai expéditeur : sûr, réponse deux quarts plus tard |
| `2 repos` | Idriss dort |
| `suivre`, `ignorer`, `attendre` | votre décision sur le message, modifiable jusqu'à `fin` |
| `fin`, `aide`, `quitter` | |

Raccourcis : `r`, `t`, `v`, `c`, `s`, `d` (dormir). Exemple : `1 r vie p`. Les accents sont facultatifs. Les ordres restent d'un quart à l'autre, sauf la pièce de rechange. Il n'y a pas de sauvegarde.

## Gagner ou perdre

- **Arrivée** : le freinage est terminé avant la fin du quart 10.
- **Dérive** : le quart 10 s'achève trop tôt, Cérès est manquée.
- **Silence** : tout l'équipage est mort.

L'épilogue révèle si le message était vrai. Il rejoue aussi vos mêmes ordres avec la décision inverse, pour comparer les deux issues.

## Ce qu'il faut savoir

- **Air.** Il dépend de la survie, qui a besoin du réacteur. Sous 25 %, on suffoque. À zéro, on meurt en un quart.
- **Panne.** Le module perd 9 % par quart tant qu'il n'est pas remonté à 60 %.
- **Fatigue.** Elle réduit le travail. À 85 %, la personne refuse et va dormir.
- **Confiance.** Sous 40 %, le travail est bâclé. Sous 20 %, vos ordres sont refusés.
- **Attentes.** Chacun attend quelque chose avant une date. La tenir ou la décevoir change la confiance.
- **Liens.** Deux personnes en froid qui réparent le même module se disputent et avancent moins vite, mais finissent par vider leur querelle. Deux proches travaillent mieux ensemble. Un proche quitte son poste pour veiller un blessé grave.
- **Message.** L'écran sépare ce qu'une personne *déclare*, avec sa fiabilité, et ce qui est *confirmé*. Attendre augmente le freinage à faire si vous suivez ensuite. Sans décision à la fin du quart 4, le message est ignoré.
- **Mensonge.** Un faux a toujours un auteur, un mobile, une occasion et un calcul, fixés avant l'envoi et révélés après votre décision.

## Pour développer

- `scenario.py` : équipage, liens, pannes, messages et réglages. C'est ici qu'on ajoute du contenu.
- `moteur.py` : les règles, sans affichage.
- `interface.py` : l'écran et les commandes.

```sh
python3 -m unittest
```

Même graine et mêmes ordres donnent la même partie. Les valeurs sont des conventions de jeu, pas des mesures.

**Origine.** Le besoin de repos, la capacité, le stress et le hasard reproductible sont adaptés de `worldfit/game_core.py` ; la séparation entre fait, déclaration et croyance vient de `worldfit/social_life.py`. Les deux fichiers sont dans [nimGen_pyGen](https://github.com/ThomasValbret/nimGen_pyGen), branche `product/lost-humanity`, licence MIT.

**Absent de ce prototype.** Le combat, l'IA de bord, le commerce, et un membre d'équipage qui ment. Un équipier peut se tromper, mais de bonne foi.
