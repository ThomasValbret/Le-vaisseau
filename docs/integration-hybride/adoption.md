# Fiches d'adoption future

Le noyau `ThomasValbret/noyau-universel` à `1818e764` est documentaire. Aucune API n'est importée. Un fournisseur futur devra démontrer contrat, domaine, licence, vecteurs, migration, comparaison, retour et recette des raccordements.

## Espace et interfaces — M3

- Responsabilité : régions, adresses de placement, positions métriques.
- Fournisseur actuel : `Plan3D` + `chantier/espace.py`.
- Contrat : `pas` paramètre du plan ; région 2 m ; placement 0,5 m.
- Données : cases, surfaces, origine, `migration_grille`.
- Dépendances : aucune carrière.
- Migration : une case 2 m devient 64 adresses, sans copie de matière.
- Tests : `tests.test_construction.Grille`.
- Un remplaçant devra conserver les mètres, les identités et la distinction absente / inconnue / vide.

## Matière et masses — M2

- Fournisseur actuel : `parois`, `capacites3d`.
- Autorité des ergols : `vie["reserves"]["ergols"]`.
- Lecture sans écriture.
- Un remplaçant ne devra pas fusionner capacité et contenu.

## Réseaux — M2

- Fournisseur actuel : `chantier/reseaux.py`, bilan réduit déclaré.
- Sans segment, le bus historique reste le modèle simple.
- Un remplaçant devra typer les ports, refuser un raccord implicite, compter les fuites comme rejets.

## Vol — M2

- Fournisseur actuel : `Vol3D`.
- Force demandée ≠ force obtenue.
- Un remplaçant devra garder `Effort` et la consommation réelle d'ergols.

## Travail et pose — M2

- La pose consomme composants, matière et crédits, ou refuse sans effet partiel.
- Au port, le segment est posé. En mission, le travail reste dans `vie["travaux_reseau"]`.
- Une coque exige une traversée. `raccorder` enregistre un port sans liaison automatique.

## Santé — non migrée

- Fournisseur : `chantier/sante.py`. Hors de cette adoption.
