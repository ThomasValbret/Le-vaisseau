# Anomalies connues

- L'arrivée exige l'enveloppe de 1 km et 2 m/s. Les jours du contrat restent une estimation : le voyage continue tant que le rendez-vous n'est pas tenu.
- En voyage, `Vol3D` et la position solaire décrivent le même mouvement. L'arrivée lit cette position. Sans volume, l'ancien calcul de trajet reste.
- En croisière, la poussée 3D vient des propulseurs placés et de leur fiche. En combat, seuls les moteurs à `poussee` prennent le facteur historique. Un `jet` et un propulseur latéral gardent leur fiche. La consommation et la chaleur suivent la poussée obtenue. Une durée courte borne le fonctionnement. La surchauffe reste une protection. L'attitude de voyage est une rotation à taux borné : les tuyères converties ne tiennent pas le couple.
- Les rétrofusées historiques n'ont pas encore d'éjection ni de carburant sur leur fiche. Dès que ces champs sont écrits, le même lecteur en fait des propulseurs. Les voiles et miroirs sans éjection restent hors du modèle de fusée. Un système qui n'est pas un jet se déclare par un effort, ou par une fiche `effort` ; le moteur l'additionne sans devenir un propulseur.
- Avec le volume ouvert, le trajet des quarts suit le chemin 3D et le coût des prises. Le budget de marche non employé s'accumule. Les poignées se posent et se retirent par la commande `poignee`. Pas de bottes au départ. Sans volume, la grille historique demeure.
- Un feu sur une case non praticable est montré sur la case accessible la plus proche.
- `python3 -m vaisseau` sans option ouvre la carrière hybride. `--combat`, `--abordage`, `--assaut` et `--plan` restent des exercices hors carrière. L'ancienne partie au clavier n'est plus un lancement du jeu.
- La vue 3D de carrière ne dessine une personne que si le capitaine la voit. Hors de vue, la page garde le dernier repos connu, pas l'état actuel. Le banc `Partie3D` montre encore tout l'équipage du volume.
- Pendant un combat non clos, l'accueil refuse : « Pas maintenant : on se bat. » Il faut d'abord reprendre la route.
- Le scénario d'abordage d'essai peut finir en croisement. L'abordage à bord ne commence que si le corsaire l'emporte.
- *La Parole* de départ reste le plan historique à un étage. Le bilan des tuiles reste 860,9 t. La masse à sec est 1 981,525 t ; la masse chargée est 2 041,525 t, avec 60 t d'ergols de fusion. Les parois créées sans tuile pèsent 1 177,5 t. Le banc à trois ponts, recalculé par surface et épaisseur, pèse 1 400,575 t à sec et 1 485,575 t avec 85 t d'ergols : il n'est pas adopté.
- Le réacteur sanglé peut passer hors tenue sous poussée. Le délestage et le recycleur suivent. L'attitude de voyage oscille encore par moments.
- `test_un_pas_trop_cher_finit_par_passer` attend qu'un pas vers une case sans air finisse par passer. La règle actuelle refuse ce pas tant que le marcheur respire encore. Ce n'est pas une régression de la grille : le même échec existe au point de reprise `7fdac0c`.
