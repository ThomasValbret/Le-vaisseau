# Protocole de playtest

Aucune séance humaine n'a été faite dans cet environnement. Les captures et les essais automatiques ne la remplacent pas.

Parcours automatique de cette séance, code courant, `python3 -m vaisseau --jouer` : accueil, prise de commandement, quai avec le panneau « Bord physique » (Zones 2), port, départ Terre–Lune, voyage jusqu'à 08 h 01 (temps propre 7 260 s), scénario d'abordage, combat de corsaire. Ce combat a fini en croisement (« Vous êtes passés ») : infirmerie 40 %, transmissions 58 %. L'abordage à bord n'a pas commencé, parce qu'il attend une défaite, pas un croisement.

## Parcours à jouer

1. `python3 -m vaisseau --jouer` : accueil, prendre le commandement, lire le prologue.
2. À quai : équipage, dossier, ordres, quarts, cale, infirmerie, technologies, monde.
3. Partir. Vérifier le panneau « Bord physique » et que le temps avance.
4. Laisser le voyage jusqu'à une décision. Noter si l'arrivée ressemble encore à un compte de jours.
5. `python3 -m vaisseau --desktop` : même carrière, coupe et orbite, un étage de tour si le vaisseau en a.
6. `python3 -m vaisseau.desktop` : client Qt 2D de la même carrière ; le bouton Atelier 3D ouvre le même bord, pas un banc à part.
7. Sauvegarder, reprendre, vérifier que le temps propre 3D n'est pas remis à zéro.

## À ne pas conclure

Un voyage calme est une partie valide. Une capture ne prouve pas le fonctionnement du système affiché. Un combat fini en croisement ne prouve pas l'abordage.
