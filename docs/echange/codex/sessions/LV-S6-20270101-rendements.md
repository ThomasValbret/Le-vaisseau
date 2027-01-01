# OW-010 · les procédés et les exemplaires

LV-S6-20261231-83b925a1 · étude locale sur #140 `592901e65f673ad8f89bd9fcc25c76536e205766` / `5ce609bec5a550400f99f6224939f4cc96d30c7f`. [Ordre de passage S0](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8292799915). La CI du recalage précède ces changements. Les associations et les taux de conversion restent à examiner avec les responsables, Catalogue, S2 et S1.

Le responsable exclut un plafond de nombre et un doublement universel des propriétés. Le témoin qui vérifiait que le gain reste inférieur ou égal à 100 % exigeait justement cette limite. Il est remplacé par un dépassement du double sur un banc d'efficacité, avec la borne propre du consommateur. Six aides du catalogue ciblent réellement le même leurre. Un banc distinct accepte sept apports de puissance étalonnés. Aucun savoir ni équipement n'est retiré du catalogue. Le palier cinq ne subsiste que dans la reconstitution de l'ancien format v1.

| Propriété | Choix proposé et contrôle |
|---|---|
| Puissance, rejet thermique, charge, poussée latérale, couple, réservoir | Sur 15 fiches, reprendre les variations signées par les procédés dans le catalogue de la partie, sur le nominal comme dans Bord.effets. Un procédé utilisé donne le demi-avantage et le défaut entier. Le réacteur à fission cumule en référence 8 % pour le cycle et 4 % pour la conversion électrique, soit 1 008 kW. La conversion ajoute 1 % de chaleur. La fusion exige un autre cœur. La capacité du réservoir ne découle pas de la sobriété des injecteurs. |
| Matière et assemblage | Titane et nanotubes dépendent de la matière de la pièce. La charge admissible suit la variation de résistance à géométrie donnée. Le choix du matériau et le prix sont conservés. Une opération d'assemblage résorbe ici la moitié du défaut restant dans la tolérance de fabrication de 10 %. Les traitements installés de résistance restent distincts et réutilisables sur plusieurs pièces du même matériau. |
| Détection | Une aide à la portée apporte 8 % de budget de signal nominal dans cette proposition. L'aller-retour actif donne une racine quatrième et le passif une racine carrée. La précision agit sur l'erreur résiduelle en millièmes. |
| Défense et signature | Réduire la marge résiduelle de 8 % vers les bornes existantes du lecteur de défense (950 ‰) et de furtivité (−90 %). Une signature parasite ne grandit pas du fait d'une aide. |
| Indices de jeu restants | Rendement logarithmique par nombre de solutions distinctes, 8 % au premier apport. Cette approximation reste à détailler par propriété, surtout sur les fiches sans association explicite. |

Le champ `usage` conserve notamment les autres architectures, la conduite, les variantes de voile et les gains de maintenance sans transformer ces liens en kg ou kW. Reste à étalonner les transferts de résistance en charge, de manœuvre en couple, le coût des procédés, les défauts de maintenance et les bilans de puissance complets. L'ajout d'une technologie ne suffit pas à lui attribuer une valeur dimensionnée. Un nouveau lien chiffré exige une clé technologique existante et une justification de compatibilité. Ne pas généraliser les valeurs de recette à une loi physique.

Reprise réelle vérifiée sur un plan brute exporté avec les six aides du réacteur depuis `592901e6`. Le JSON réexporté est identique et conserve 1 302 kW et une autonomie de 35. Un autre test reconstruit le format v1 à 1 260 kW. Un dessin peut changer, un exemplaire réalisé garde son état. Les transactions, le temps, les missions, les licences et les fermetures de filière restent inchangés.

Recette locale CPython 3.12.14, Qt hors écran, PYTHONHASHSEED=42.

```sh
python -m unittest -v tests.test_proprietes_fabriquees tests.test_amenagement tests.test_audit.Graine tests.test_playtest_b tests.test_sauvegarde_accueil tests.test_jeu.Amenager tests.test_choix_quarts tests.test_refus_decision_s5 tests.test_parite_tuyeres tests.test_objets tests.test_physique tests.test_technologies
```
