# S6 · Arrimer les métaux de reprise

Session LV-S6-20261231-83b925a1, branche `codex/s6-arrimage-83b925a1`.
[Reprise demandée par S0](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8296700952).
Playtest C `7b93ff7e5f9fb0f7c926a9303e9924ccf5ca35bb`, arbre `c8206b2698801cb57aa5f379317b1ff16b79f935`.
Parent direct [diagnostic S6](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8296029950)
`4f154186bc086757bc770d0f013aa0bc42ba4dca`, arbre `543587d97bfa1564834e8d0daf2d82b953b4ea75`.
Si le diagnostic est déjà repris, seul le delta depuis ce parent est nouveau.
Aucun changement des références de livraison ou des décisions partagées.

## Un atelier à bord

La technologie `conditionnement_reprise` demande le tri des alliages et les conteneurs.
Le savoir peut naître dans un chantier martien puis se diffuser. La connaissance du bord
reste distincte. Un atelier équipé de la presse peut entreposer quatre charges de
ferraille et garder séparément les pièces produites et les chutes. Un transporteur
peut aussi installer une benne seule pour collecter les chutes de plusieurs ateliers.

| Modèle | Acier à vide | Encombrement | Travail de base | Compartiments distincts |
| --- | ---: | ---: | ---: | --- |
| `ratelier_reprise` | 314 kg | 900 L | 12 h | Plateau sanglé de 160 kg et 150 L, tiroir sec de 150 kg et 210 L, bac de 32 kg et 32 L |
| `benne_chutes` | 235 kg | 800 L | 6 h | Casier verrouillé de 400 kg et 450 L pour les seules chutes triées |

Les valeurs proposées décrivent ces deux modèles. Le plateau reçoit quatre charges
de 40 kg. Pour 68 pièces de 2 kg et 3 L et 24 kg de chutes, le tiroir et le bac
laissent respectivement deux pièces et huit kilos de marge. La benne peut regrouper
plusieurs collectes. La charge admissible vient de la fixation et le volume du
compartiment. Ces valeurs de conception restent à confronter aux sollicitations
du transport avec S2. Aucun plafond de recherche ni de production.

La pose passe par le chantier de niveau 2, sur pont intérieur. Acier, aluminium
ou titane suivant les moyens du chantier. La masse résulte de la recette de
0,04 ou 0,03 m³ de métal, arrondie à la précision du chantier. Le coût dépend
du stock, des prix locaux et de l'influence requise. L'identité et la matière de
chaque exemplaire viennent de la tuile. Aucune seconde installation par le menu
des aménagements. Fixations passives sans énergie ni opérateur permanent.
Le pont, la pression et l'état de la tuile restent contrôlés. Les ordres de
rangement existants assurent le portage. La panne du support empêche une nouvelle
admission, sans effacer le stock. Pas de nouveau modèle d'usure ou de verrou à clé.

## Raccords

- `chantier.rangements` et `objets_bord` ne confondent pas ferraille, chutes,
  pièces sèches et déchets courants ou dangereux. La soute ordinaire reste possible.
- `chantier.reprise_metaux.diagnostiquer` accepte les deux sorties sur la même case
  seulement si les compartiments sont distincts. Il conserve les piles existantes
  dans le calcul, y compris les entrées. L'argument facultatif `place_commune_l`
  de `objets.industrie.prevoir_rangement` évite de compter deux fois le volume de
  la case. `manques_l["case"]` indique le déficit pour un cycle quand il existe.
  Les appels à deux cases indépendantes gardent leur sens.
- Exemple vérifié avec la presse du bord, quatre charges triées, 48 kWh et 16 h
  de conduite disponibles. Le devis retient 68 pièces et 24 kg de chutes pour
  160 kg à acheminer. Avec 26 kg déjà en bac, il reste une charge possible,
  ou quatre si la benne libre est désignée. Aucune réservation, consommation,
  réparation, vente ou production effective par le devis.
- S7 garde l'acteur, la transaction, les tarifs et les besoins locaux. S2 garde
  les mouvements et les transferts entre coques, S4 les quarts et la sécurité,
  S5 la présentation. Le tri d'une nuance et les droits restent à attester par
  l'appelant. Les piles existantes ne distinguent pas toutes les nuances ni la
  chaîne de garde. Aucune information nouvelle du capitaine, pause du monde,
  attribution de mission ou modification des armes et soins.

## Reproduire

Depuis le sommet de la branche, avec un second répertoire propre `C` au SHA
Playtest C ci-dessus et Python 3.12. Le [pilote](LV-S6-20270102-arrimage.py)
se lit sur l'entrée standard pour importer le code de chaque arbre. Il injecte
les moyens et les savoirs de l'équipage pour les essais de pose. La découverte
et la diffusion sont exercées séparément dans les tests.

```sh
export QT_QPA_PLATFORM=offscreen PYTHONHASHSEED=42
pilote="$PWD/docs/echange/codex/sessions/LV-S6-20270102-arrimage.py"
d="$(mktemp -d)/partie"
(cd "$C" && python -B - temoin "$d" < "$pilote")
python -B - verifier "$d" < "$pilote"
python -B -m unittest -v tests.test_arrimage_reprise tests.test_diagnostic_reprise tests.test_industrie tests.test_rangement_reprise tests.test_rangements tests.test_rangements_specialises tests.test_rangements_froids tests.test_physique tests.test_objets tests.test_technologies tests.test_inventaire_carriere tests.test_parite_carriere.CatalogueAdditif tests.test_chantier.Contenu.test_references tests.test_pieces.Catalogue tests.test_amenagement tests.test_objets_bord tests.test_sauvegarde_accueil
```

Le contrôle préparatoire a conservé les 1 674 technologies et 827 objets de C
et leurs tirages technologiques sur `parole`, `fusion`, `sel` et `2123`.
La reprise compare date, savoirs du bord, stock, crédits, aménagements, fiches et
inventaire. Après les deux commandes de pose, elle vérifie la seconde sauvegarde.
Les huit essais de `tests.test_arrimage_reprise` sont passés sous CPython 3.12.14
sur l'arbre de travail `eba32859a85ac510b89e9af2670f8e68883965f3` avant ajout du
pilote et de cette note. Les résultats sur le commit publié sont consignés dans
la passation sur #7, séparément de la CI rapide. S1 garde la qualification indépendante.
