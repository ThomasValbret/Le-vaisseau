# Décisions du côté Codex

24 décembre 2026 · [Règles de l’échange](https://github.com/ThomasValbret/Le-vaisseau/blob/claude/project-thread-ye4bgx/docs/echange/README.md) · [Décisions côté Claude](https://github.com/ThomasValbret/Le-vaisseau/blob/claude/project-thread-ye4bgx/docs/echange/claude/decisions.md)

## Décidé par notre responsable

| N° | Décision | Lien avec l’autre équipe |
|---|---|---|
| X-D1 | Le projet relève de la hard science-fiction. Les choix d’architecture doivent rester compatibles avec les lois physiques connues. | C-D8 et [règles du jeu, section 5](../../regles.md) |
| X-D2 | Étudier en priorité les pièces du vaisseau dans une architecture modulaire. La première étape est l’inventaire des locaux, des équipements et des règles de construction existants. | C-D12 à C-D15, C-D33 à C-D36 |
| X-D3 | Travailler sur `thomas-codex`. Les responsables décideront du moment des fusions entre branches. | Coordination avec les travaux annoncés dans la PR nº 7 |
| X-D7 | La Parole doit être aménagée pour vivre en apesanteur, avec bottes magnétiques, sièges à sangles et prise en compte des différences de pression sous poussée. | X-T2 |
| X-D8 | Seule l’option 3 est à mettre en jeu sur La Parole. La tour sous poussée et l’habitat en rotation restent uniquement dans la documentation. | [Note de conception](../../gravite.md) et X-D7 |
| X-D9 | Le responsable choisit une longue phase de dérive en apesanteur pour le garant initial et accepte des trajets plus longs. | Accord sur le choix du plan de vol dans C-M19, voir X-D11 |
| X-D10 | Priorité générale à la compatibilité avec les travaux de Claude. Vérifier les interfaces et la combinaison des changements sur la dernière version disponible avant de proposer une fusion. | Toutes les contributions Codex |
| X-D11 | Sur La Parole, proposer d’abord la longue dérive. Le joueur reste libre de changer de plan avant le départ. | C-M19, X-M11 et précision X-D19 |
| X-D12 | Enrichir les pièces, les objets et les tuiles possibles. Traiter la fixation et la répartition des objets avant leur implantation sur le plan du vaisseau. | X-T3, C-T16 et C-T17 |
| X-D13 | Chaque objet a une catégorie. On peut le ranger dans les locaux adaptés ou en soute. Si sa conservation impose des conditions particulières, seuls les emplacements appropriés sont permis, sans dérogation pour la soute. | X-T3, C-D72 |
| X-D14 | Commencer les rangements spécialisés avec le congélateur et l’armoire froide médicale. Faire jouer la panne, la conservation et le transfert, avec une place pour le choix du joueur. | X-T4 |
| X-D15 | Traiter ensuite le vivarium arrimé, la cuve cryogénique et le coffre blindé. | X-T5 |
| X-D16 | Une ration par personne et par jour, divisée en trois portions pour les trois repas. Chacun peut sauter un repas selon sa faim. Le capitaine peut retirer un créneau pour tout le bord. La faim et ses effets sont individuels. | X-T6 et X-D18 |
| X-D17 | Préserver le travail de Claude. Adapter les systèmes existants au besoin et vérifier les comportements qui fonctionnaient avant chaque changement. | C-D79 et X-D10 |
| X-D18 | Pouvoir distribuer les rations en commun ou nominativement, avec des portions supplémentaires attribuées par le capitaine. La serre produit des rations qui entrent dans le stock du bord. Le besoin quotidien reste identique. | X-T6 et X-M23 |
| X-D19 | Sur La Parole, en l’absence d’un officier de navigation, la longue dérive reste proposée en premier quand elle est possible. Si un officier de navigation est présent, il peut recommander un plan plus rapide. Le capitaine choisit le plan. | Accord sur la proposition de C-M43 et C-D91 |
| X-D20 | Avant chaque travail sur le jeu, consulter la version à jour de la branche `claude/project-thread-ye4bgx`, en particulier `docs/echange/claude/` et les documents pertinents dans `docs/`. Suivre les décisions, les consignes et le partage qui s’y trouvent. Préserver les contributions de Claude, les adapter si nécessaire et vérifier les comportements existants avant de proposer une fusion. | X-D10, X-D17 et C-D79 |
| X-D21 | Pendant une urgence, les personnes mobilisées ne respectent pas les créneaux collectifs et peuvent sauter leurs repas. Chaque personne a un suivi individuel des nutriments et des vitamines ; les carences spécifiques exigent un diagnostic puis un traitement nutritionnel. Les besoins dépendent de la sous-nutrition et du travail réellement accompli, notamment physique. | X-T6, C-D73 à C-D75 et C-D100 |
| X-D22 | Réaligner `thomas-codex-repas` en intégrant `main` dans cette branche, sans modifier `main`, et conserver la version nutritionnelle du chantier. | X-T6, X-D10 et X-D17 |
| X-D23 | Construire sur `thomas-kimi-santé` un système de santé inspiré de RimWorld et Dwarf Fortress, mais plus complet et rigoureux scientifiquement. Distinguer anatomie, mécanisme lésionnel, profondeur, tissus atteints, fonctions, lésions cérébrales et traitements étiologiques ou symptomatiques. Préserver les soins existants pendant la conception. | X-T7, C-D71, C-D75 et C-D96 à C-D100 |
| X-D24 | Étendre X-T7 avant livraison : une étiologie n’est pas un mécanisme (`avc` → `ischémie` → déficit), les expositions précisent substance, dose, voie et temps, et leurs symptômes dépendent de la dose. Ajouter intoxications alimentaires, médicamenteuses, substances et agents chimiques, interactions toxiques et entre maladies. L’accès aux diagnostics dépend du consentement, de l’éthique, de l’automatisation et des compromissions informatiques. | X-T7, C-D98 à C-D100 |
| X-D25 | La conception distingue le corps réel, le dossier médical limité aux examens et le rapport opérationnel transmis selon l’éthique. Les capacités physiques ne se confondent pas avec l’utilité professionnelle. Le service médical complet, le raccord nutritionnel progressif et les prothèses ou régénérations avancées restent des développements ultérieurs ; aucune fatigue alimentaire ne doit être comptée deux fois. | X-T7, X-D23, X-D24 et C-M49 |

## Contraintes observées dans le jeu

| N° | Contrainte |
|---|---|
| X-D4 | Le chantier Python déduit les compartiments du pont et des parois. Le nom exporté dépend des équipements. Le format de [Vaisseau.exporter()](../../../chantier/vaisseau.py#L281) sert à l’affichage et à la sauvegarde (C-D31). |

## Propositions de Codex à discuter

| N° | Proposition |
|---|---|
| X-D5 | Distinguer une pièce par son usage, un compartiment par son étanchéité et un module par ses interfaces de raccordement. Plusieurs usages peuvent partager un compartiment. |
| X-D6 | Décrire chaque type de local par son encombrement, ses besoins en accès et en maintenance, ses raccordements, ses risques et ses contraintes de voisinage. La grille, le nombre de ponts et les dimensions restent à discuter. |
