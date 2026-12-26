# Passation

Document de reprise. Il décrit l'état technique, pas un nouveau mandat.

## Référence

- Point de reprise : `cursor/integration-hybride-complete-ec88` à `7fdac0c`
- Branche de construction : `cursor/construction-materielle-ec88`
- Ne pas fusionner dans `main`.

## État réel du jeu

Faits vérifiés sur le code local de cette passe :

- Le jeu jouable est la carrière hybride. `python3 -m vaisseau` ouvre cette carrière.
- *La Parole* de départ reste le plan historique à un étage. Ce départ est provisoire. Le vaisseau en tour n'est pas abandonné.
- Masse à sec : 1 981,525 t. Masse chargée : 2 041,525 t, dont 60 t d'ergols de fusion. Bilan historique des tuiles : 860,9 t. Parois créées sans tuile : 1 177,5 t. 76 poignées de 30 kg. 10 personnes de 80 kg. Charge : 20 t.
- Le banc à trois ponts, non adopté, pèse 1 400,575 t à sec et 1 485,575 t avec 85 t d'ergols.
- Un plancher historique ne paie pas une coque extérieure. Une paroi partagée compte une fois.
- Un dictionnaire d'ergols vide reste vide. Une liste de prises vide reste vide. Une consultation de masse n'écrit pas la carrière.

Voyage de référence local, graine `trace`, après les corrections de guidage : l'enveloppe est atteinte au jour 4, en 1 091,9 s de calcul, à 993,5 m, vitesse relative 1,578 m/s, 191 058 pas physiques, 58,427 t d'ergols restants. L'essai officiel `test_le_premier_voyage_atteint_l_enveloppe` n'est pas un fait de cette note tant qu'il n'a pas rendu son verdict.

Sur la branche fille, le placement de construction est 0,5 m. Les régions historiques restent 2 m. `spatial3d.PAS` reste 2,0 : c'est la taille de région.

## Lancer

```sh
python3 -m vaisseau
python3 -m vaisseau --jouer
python3 -m vaisseau --jouer partie.json
python3 -m chantier
python3 -m unittest
```

Essais ciblés de cette passe :

```sh
python3 -m unittest tests.test_extensibilite tests.test_plan3d.Parois tests.test_simulation3d tests.test_spatial3d
```

## Architecture canonique

- `Carriere` tient le monde, les missions, les stocks de carrière et les quarts.
- `chantier/bord3d.py` relie la carrière au volume.
- `Simulation3D` tient le plan converti, l'air, le réseau, la chaleur, les portes et le vol local.
- `Vol3D` intègre forces, couples, ergols et attitude.
- `capacites3d.fiche` produit la propriété effective. `Vaisseau.facteur` reste l'effet technologique du chantier, appliqué une fois.
- `parois.py` pèse les parois et les ergols présents.
- `Combat3D` lit les mêmes fiches. Ce n'est pas un second moteur de carrière.

## Propriétaires des états

| État | Propriétaire |
|---|---|
| date, monde, mission, grades | `Carriere` |
| ergols restants | `vie["reserves"]["ergols"]` |
| poignées | `vie["prises"]`, puis le volume |
| migration des parois | `vie["migration_materielle"]`, écrite à l'ouverture, pas à la lecture |
| vol, air, chaleur, portes | `Simulation3D` une fois le volume ouvert |
| position solaire en voyage | `Vol3D`, recopiée dans `vie["solaire"]` |

## Propriétés génériques prises en charge

Les fiches gouvernent la poussée, l'éjection, le carburant, l'évacuation, le maintien, la détection, l'arme, les missiles, l'antimissile, le bouclier, les drones et le pilote.

Les régimes déclarés gouvernent le facteur de poussée. La consommation déclarée corrige le débit par rapport à cette poussée. La chaleur déclarée du régime entre dans le bilan thermique. La durée déclarée borne le fonctionnement. L'énergie déclarée entre dans la demande du réseau, multipliée par le régime obtenu. L'usure déclarée au-dessus de 1 use l'objet pendant la poussée. La route déclarée à usure 1 ne ajoute pas une usure de croisière que l'historique n'avait pas.

Le repli par nom ne sert qu'à une sauvegarde sans fiche. Une fiche présente, même à zéro, ne reprend pas la capacité du catalogue.

## Corrections terminées

- Coque de plancher extérieur pesée. Le pont historique ne la représente plus.
- Ergols vides et prises vides ne sont plus traités comme absents.
- Lecture de masse sans écriture de carrière.
- Caches de structure, de pesanteur et d'allocation, invalidés quand le plan, les capacités, les portes ou la consigne changent.
- Instantané de pas sans export complet. La carrière n'demande plus le tableau d'affichage à chaque pas.
- Pas de croisière plus longs lorsque le cap est tenu. Manœuvre et approche restent fines.
- Rotation non finie refusée avant `sin`.
- Allocateur : le couple demandé est borné par l'autorité des tuyères ; sans force demandée, la rotation passe avant la force.
- Taux de rotation borné par l'inertie actuelle.

## Régressions corrigées

- Axe et effort d'un objet modifié sans reconstruction : l'empreinte de structure inclut les capacités.
- Listes de propulseurs ou d'efforts vidées : la réconciliation les relit même si le plan n'a pas changé.

## Preuves de tests

Voir `validation-qa.md`, section de fin de session. Sur le code de cette passe, avant publication : 54 essais ciblés (`test_extensibilite`, `Parois`, `simulation3d`, `spatial3d`, `effort`) et les deux essais de guidage d'approche, succès. Masse à sec 1 981,525 t, chargée 2 041,525 t. La suite complète n'a pas été relancée.

## Performance

Voir `performances.md`. Avant : 26,4 s profilées pour 30 minutes de jeu. Après, sans profileur : 14,5 s pour le même intervalle, cap tenu. Le trajet Terre–Lune de référence a coûté 1 091,9 s de calcul.

## Défauts critiques encore ouverts

- Le réacteur sanglé peut passer hors tenue lorsque la pesanteur apparente quitte le sol. Le délestage et le recycleur suivent. Ce n'est pas coupé pour aller plus vite.
- L'attitude de voyage oscille encore par moments. Le taux borné réduit l'écart, sans le supprimer.
- L'inertie reste un parallélépipède.
- La suite complète n'a pas été rejouée.
- `test_un_pas_trop_cher_finit_par_passer` échoue déjà au point de reprise : un pas vers le vide reste refusé tant que le marcheur respire.
- Les réseaux détaillés n'existent qu'après pose d'un segment. Le départ n'invente pas de câbles.
- `raccorder` enregistre un port. Relier deux ports reste une commande distincte.

## Tâches reportées

- Abordage 3D complet.
- Adoption du plan à trois ponts.
- Reconversion de toute la flotte.
- Rétrofusées sans éjection ni carburant.
- Playtest humain.
- Carrière de plusieurs années jouée jusqu'au bout.

## Fichiers à conserver

- `chantier/parois.py`, `chantier/capacites3d.py`, `chantier/simulation3d.py`, `chantier/spatial3d.py`, `chantier/bord3d.py`
- `chantier/plan3d.py`, `vaisseau/combat3d.py`, `vaisseau/partie_hybride.py`
- `tests/test_extensibilite.py`, `tests/test_hybride.py`, `tests/test_simulation3d.py`
- `docs/integration-hybride/`

## Modes obsolètes

- `Partie3D` reste un banc d'essai, pas la partie du joueur.
- `--combat`, `--abordage`, `--assaut` et `--plan` restent des exercices hors carrière.
- `docs/a-faire` décrit l'intégration d'avant la carrière hybride. Ce n'est plus l'état courant.

## Prochaines corrections recommandées

1. Tenir le montage du réacteur pendant la poussée, sans inventer une tenue absente de la fiche.
2. Réduire l'oscillation d'attitude restante, sans téléporter ni élargir l'enveloppe d'arrivée.
3. Relancer ensuite seulement les essais touchés, puis une suite complète si la session le permet.
4. Faire de la résolution de placement un paramètre, sans changer les dimensions métriques.

## Intention

Transmettre un core générique utilisable, avec ses limites. Le projet n'est pas déclaré terminé.
