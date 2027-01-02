# Reprise des métaux · premier procédé industriel

Session LV-S6-20261231-83b925a1 · branche `codex/s6-industrie-83b925a1`. Base après #141, `a2a7e6b7686266998d1793ff0201e56b7ea9cca1`, arbre `f909d12f4965d06d0c4548316b6a6b1eca972948`. [Frontières S0](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8292655558) · [unités S7](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8292764792) · [contrôle dimensionnel S2](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8292783443).

Le responsable demande des équipements aux propriétés persistantes, sans quota, reliés à des besoins réels. S6 propose ici un devis de reprise à froid. Les chiffres ci-dessous servent à la recette. Ils restent à examiner avec les responsables et Catalogue. Les cycles n'impliquent ni fonte de minerais ni fabrication de circuits complexes.

| Machine et support | Construction, tarif de base | Cycle à pleine disponibilité | Usage |
|---|---|---|---|
| `tour`, fabrique de quartier | 1 650 kg, 10 composants, 120 h, 1 500 cr | 2 h, 10 kWh, 16 pièces, 8 kg d'écarts | Même identifiant que le tour et presse de `societe.pieces`. Usinage et métrologie fine. |
| `presse_quartier`, fabrique | 2 250 kg, 20 composants, 240 h, 7 794 cr | 1 h, 10 kWh, 18 pièces, 4 kg d'écarts | Variante pour séries. La société ne l'installe pas encore automatiquement. |
| `presse_reprise`, atelier du bord | 240 kg, 4 composants, 24 h, 779 cr | 4 h, 12 kWh, 17 pièces, 6 kg d'écarts | Le chantier ajoute le prix local des composants. Installation payante et démontage existants. |

Les presses demandent le tri des alliages par spectrométrie et le matriçage à froid. Le marqueur `+` du palier dans le lecteur de technologies inscrit un ajout spécifique dans le tirage par identifiant de #136, après les séries historiques. Les deux procédés commencent inconnus, se découvrent et se diffusent par les lecteurs existants. Aucun ancien identifiant, prérequis, tirage initial ni fermeture de filière n'est retiré. La suite de l'histoire peut changer avec les découvertes. Les équipements existants ne deviennent pas des presses.

## Ce que les autres systèmes peuvent consommer

`objets.industrie.fiche(machine)` expose matières, enveloppe en cm, usure en jours d'usage, entretien, ancrages, raccords, spécialité machines et coût du catalogue. Le tour enlève des copeaux. Les matrices déforment une ébauche de nuance et de géométrie compatibles, avec moins de chutes. Une charge de ferraille **déjà triée** pèse 40 kg. Une unité de composants mécaniques pèse 2 kg. Ces masses viennent de `objets.physique`. Une perte d'état ralentit la cadence, le travail par charge reste constant et les auxiliaires restent alimentés plus longtemps. À 50 %, le tour prend 4 h et 14 kWh. L'état zéro interdit la production. Le moteur général de dégâts de l'habitat conserve l'autorité.

- Pour un établi d'apprentissage, S7 peut appeler `prevoir_habitat(s["habitats"][id_], savoirs, ferraille=1, kwh=10, heures=2)`. Les savoirs utilisables sont ceux de l'acteur. Les quantités sont celles qui lui sont affectées à la même échéance. Le tour doit être présent et la fabrique exister. `interdit=True` signale un refus juridique distinct des autres causes. Le résultat donne les charges entières réalisables, unités d'entrée et de sortie, résidus en kg, dépense en kWh, heures et motifs. Les manques portent sur le premier cycle. Le champ `cycle` donne le devis unitaire, nominal si la machine est arrêtée.
- À bord, `prevoir_bord(c, ferraille=1, kwh=12, heures=4)` vérifie la pose, le support et les piles, y compris après reprise. Une allocation supérieure au stock attesté est invalide. Les heures de conduite, la qualification, le raccord de puissance et le tri du lot doivent être établis par l'appelant. Aucun déchet sanitaire n'est admis comme ferraille.
- S7 garde l'occurrence, son historique et l'identité des deux parties. Relire `lire_occurrence` avant tout futur débit. À défaut de lot local attesté, laisser le besoin ouvert. Un indice régional ou un tonnage en transit ne prouve aucune charge. S3 garde la connaissance acquise et S5 sa restitution, sans révéler un état non reçu. S4 garde le sanitaire. Il n'y a ni événement, ni transaction, ni mission automatique, ni seconde horloge.

Le devis n'engage aucun stock, ne crée aucune pièce et ne bloque pas le monde. Il reste à raccorder les entrées localisées, les opérateurs et les heures effectivement servis, les coûts du cycle aux tarifs du lieu, le débit unique, la destination des résidus, l'usure propre du matériel de bord et les licences. L'état historique du tour ne dit pas qui l'a construit. La recette couvre les variantes, les refus, la diffusion, le tiers sans capitaine et l'aller-retour carrière. Commande sous Python 3.12 avec Qt hors écran et `PYTHONHASHSEED=42` :

```sh
python -m unittest -v tests.test_industrie tests.test_technologies tests.test_objets tests.test_physique tests.test_amenagement
```

Réponse à C-M2 et C-M3. Le calcul du procédé est indépendant des décisions, des flux de ressources et de la circulation des nouvelles. S7 reste propriétaire de leur évolution. C-D23 à C-D25 restent applicables. C-D32 décrit un ancien état numérique, remplacé par le mandat du responsable et #136.
