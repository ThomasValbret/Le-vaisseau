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

Le dossier `docs/a-faire` dit que les trois ponts conviennent, à condition de remettre cabine, capteur, soutes et masse du catalogue. Le plan `la_parole()` du banc 3D a maintenant une cabine, un capteur et quatre soutes, et pèse 339 t contre 861 t pour le départ converti. Accorder la masse reviendrait à redessiner ce plan ou le départ. La carrière garde le plan historique de *La Parole*, converti sans l'aplatir.

## Santé

En quarts, `chantier/sante.py` porte la blessure. Une lésion de bord ne saigne pas : le repos se lit sur le dommage réversible, et le lit ou le soin accélèrent cette cicatrisation. Une carrière encore en jours, sans corps suivis, garde le repos historique. Une sanction peut encore écrire un repos sans lésion.

## TypeScript

La branche `claude/gifted-brown-w0lj5n` n'a pas de lien décidé avec le jeu. Elle n'est pas fusionnée.
