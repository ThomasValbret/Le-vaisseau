# Arbitrages

## Socle

Le `main` 3D n'est pas la référence. Il ouvrait `Partie3D`, une carrière parallèle sans `Carriere`. On repart du jeu historique le plus complet, puis on y branche la physique 3D.

## PR 33 à 36

Ordre : 33, 34, 36, 35. Taille JSON de `test_societe` : 1 000 000. `quai.chantier()` garde le refus de commandement, les étages et `de_tuile`.

## Bottes

C-D119 : les bottes magnétiques se découvrent. Elles ne sont plus données d'office au départ (X-D7 plus ancien).

## Montages

Le catalogue (`fixe`, `sanglee`, …) fait foi. Sur *La Parole*, qui vit en apesanteur et connaît déjà les sangles, les équipements `fixe` sont convertis en `sanglee` pour que recycleur et réacteurs tiennent à quai. Les autres vaisseaux gardent leur montage.

## La Parole à trois ponts

Le dossier `docs/a-faire` dit que les trois ponts conviennent, à condition de remettre cabine, capteur, soutes et masse du catalogue. Le plan `la_parole()` du banc 3D a une cabine, un capteur et quatre soutes. Recalculé avec `coque`, `cloison` et `pont`, sans les 100 kg par surface, il pèse 1 237,3 t à sec et 1 322,3 t avec les ergols. Il n'est pas adopté. Le départ historique reste 860,9 t.

Un pliage du plan historique en trois ponts a été mesuré. Déplacer les cases garde la masse, mais ouvre 21 cases de passage sur le vide. Sceller ces coupes ajoute 22 coques, soit 173 t : le bilan passe de 861 t à 1 034 t, et les dix durées de voyage changent. Une seule tonne de plus suffit déjà à changer une durée. Empiler des salles au-dessus du plan actuel ajoute des ponts et fait passer le bilan à 899 t. Aucun de ces accords ne garde à la fois la masse, les locaux et les durées. La flotte n'est pas redessinée. La carrière garde le plan historique de *La Parole*, jouable, converti sans l'aplatir.

## Santé

En quarts, `chantier/sante.py` porte la blessure. Une lésion de bord ne saigne pas : le repos se lit sur le dommage réversible, et le lit ou le soin accélèrent cette cicatrisation. La carrière jouable ouvre les quarts et suit les corps : le repos en jours n'y est pas l'autorité. Une carrière encore en jours, sans corps suivis, garde le repos historique. Une sanction peut encore écrire un repos sans lésion ; le corps sain reste la lecture de la blessure.

## TypeScript

La branche `claude/gifted-brown-w0lj5n` n'a pas de lien décidé avec le jeu. Elle n'est pas fusionnée.
