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
| X-D21 | Le profil de construction de Le Vaisseau place au demi-mètre. Les volumes historiques restent des régions de 2 m. La migration change les adresses, pas les dimensions. | Mandat de construction matérielle ; X-D6 reste ouvert pour les autres choix de locaux |
| X-D26 | 28 décembre : un seul monde persistant ; les combats se produisent dans ce monde, pas seulement avec ses vaisseaux. Vues intérieure, tactique et stellaire au choix, à tout moment. Une granularité locale différente est permise si les identités, positions, vitesses, états et conséquences restent continus. | C-D1 précisé par le mandat actuel ; PR 95, 97, 98 et raccords PR 102 |
| X-D27 | La posture du bord relève de l'ordre du commandant. Alerte automatique seulement sur ciblage détecté par une arme identifiée comme arme ou un vaisseau identifié ennemi ; détection, identification, ciblage, alerte et posture restent distincts. | PR 62, 91, 95, 97 ; écarts d'implémentation à corriger |
| X-D28 | Les PR non fusionnées ne sont pas présumées souhaitables ; reprendre sélectivement les contributions compatibles après contrôle des régressions. | X-D10, X-D17 |
| X-D29 | Un seul registre faisant autorité dans le monde, sans doublons de date, de comportement, d'état physique ni de personne. Prélever les fonctions utiles des moteurs concurrents et réécrire celles qui se substituent au monde. Les vues sont des projections. Les pas de calcul et les distances découlent du fonctionnement et non d'une assertion historique ; modifier les tests incompatibles avec une décision explicite et vérifier les conséquences réelles. | Précise X-D26, X-D17 et C-D79 ; [règles §5](../../regles.md) |
| X-D30 | Une alerte valide, donnée par le commandant ou par l'ordinateur, entraîne la mise en condition du bord et le changement d'éclairage. Les personnes rejoignent physiquement leurs postes ; veille médicale, secours et tâches restent dans les quarts communs. L'alerte automatique exige les preuves de X-D27, et n'autorise pas généralement le tir. | Précise et remplace la formulation antérieure sur la mobilisation de X-D27 |
| X-D31 | Une seule date de simulation ; les calendriers locaux sont des lectures de cette date, les minuteurs et durées des objets des échéances dans le même temps. Supprimer le compteur mutable de Bataille en carrière et confier les trajectoires et projectiles au registre commun. | Mandat explicite du 28 décembre ; précise X-D26 et X-D29 |
| X-D32 | Seul le capitaine libère ou change une affectation de combat. La relève est effective après arrivée réelle du remplaçant ; la clôture du combat/exercice ou l'horaire ne libèrent rien. Exceptions de service et d'urgence : médecin qui intervient sur place, réparateur indispensable, secours ; absence temporaire avec retour à l'affectation, pupitre vacant tant que non tenu. Incapacité physique constatée et décès ne valent pas présence. | Mandat explicite du 28 décembre ; précise X-D30. |

| X-D33 | Le combat est une interaction émergente et non un état global du jeu. Supprimer la clôture obligatoire et, à terme, l'instance de bataille en carrière. Cessation des hostilités, perte de contact, levée des postes et choix de vue sont indépendants. | Confirmation explicite du responsable, 28 décembre ; précise X-D26, X-D31 et X-D32. |

| X-D34 | Architecture confirmée : une horloge mondiale unique ; un registre persistant d'entités, ressources, trajectoires, personnes et connaissances ; les systèmes navigation, détection, armement, drones, santé et comportements calculent sur cet état ; les interfaces ne montrent que les observations et rapports accessibles au capitaine. Aucun système n'est propriétaire de l'existence des autres. | Validation explicite du responsable, 28 décembre ; synthèse de X-D26 à X-D33. |
| X-D35 | [Décision du 2 janvier 2027](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8296700952). Fin du gel C. Reprise des branches spécialisées depuis main, lots courts et contrôle indépendant. Conserver les possibilités légitimes. Les anciens widgets, implémentations redondantes et attentes erronées peuvent être remplacés en vérifiant les garanties utiles. | Un seul lanceur, choix mémorisable du navigateur ou de Qt WebEngine, une seule présentation S5, un seul raccord métier par propriétaire, une autorité de partie et des sauvegardes communes. Recette réelle des deux hôtes. [Contrat](../../clients-graphiques.md). |

### Précision de X-D34 — 29 décembre 2026

Le responsable demande de poursuivre les raccords **hors système de santé**, en corrigeant l'omniscience et l'omnipotence du capitaine. Celui-ci reste un interlocuteur situé : ses informations viennent de ce qu'il observe et reçoit ; une commande n'est pas son exécution instantanée partout. Cette confirmation précise C-D56, C-D88, C-D90, C-D98–99 et C-D109 ; elle ne retire pas les capacités réelles des officiers, instruments et automatismes installés. Les paramètres du premier correctif et ses limites sont des choix d'implémentation, pas des décisions générales supplémentaires du responsable. Voir [le lot capitaine situé](capitaine-situe-2026-12-29.md).

### Extensibilité des technologies, objets et matériaux — 1er janvier 2027

Le responsable confirme l’absence de plafond numérique arbitraire du catalogue et demande le remplacement progressif des quotas d’amélioration. Une amélioration cible une propriété, un matériau, un procédé, un équipement ou une capacité identifiée. Plusieurs objets peuvent bénéficier d’un même progrès s’ils partagent le matériau ou le procédé concerné. Les caractéristiques réalisées et leur provenance doivent être conservées. Les coûts, les contraintes de fabrication et les limites physiques continuent de s’appliquer.

Les choix historiques qui ferment des filières scientifiques restent soumis à arbitrage explicite avant modification. Le premier lot retire la réserve de génération. Le tirage des extensions à part et les propositions de portage sont des choix d’implémentation et des pistes de coordination. [Passation S6](s6-extensibilite-2027-01-01.md)

### Application de X-D34 et X-D35 · 2 janvier 2027

[Retour sur le temps](sessions/LV-S0-20270102-TEMPS.md). Séparer temps réel de traitement, calendrier mondial autoritaire et estimation accessible. Les commandes ordinaires peuvent être demandées en marche, avec contrôle du contexte à exécution et conservation des délais du monde. L'animation n'avance jamais la carrière. Le plan de vol expérimental, H−6, les nouvelles cadences et la délégation restent à discuter.

## Contraintes observées dans le jeu

| N° | Contrainte |
|---|---|
| X-D4 | Le chantier Python déduit les compartiments du pont et des parois. Le nom exporté dépend des équipements. Le format de [Vaisseau.exporter()](../../../chantier/vaisseau.py#L281) sert à l’affichage et à la sauvegarde (C-D31). |

## Propositions de Codex à discuter

| N° | Proposition |
|---|---|
| X-D5 | Distinguer une pièce par son usage, un compartiment par son étanchéité et un module par ses interfaces de raccordement. Plusieurs usages peuvent partager un compartiment. |
| X-D6 | Décrire chaque type de local par son encombrement, ses besoins en accès et en maintenance, ses raccordements, ses risques et ses contraintes de voisinage. La grille, le nombre de ponts et les dimensions restent à discuter. |

## Précision du mandat — 29 décembre 2026, interface et commandement

Le responsable demande de poursuivre, hors santé, les informations encore omniscientes et les pouvoirs encore instantanés, puis d'identifier sans ambiguïté les clients graphiques réellement raccordés. Il demande des étiquettes discrètes, des objets reconnaissables et les armes effectivement placées sur le vaisseau. Cela n'autorise ni une copie du monde ni des armes gratuites. La réalisation locale, ses validations et ses limites sont distinguées du mandat dans [le rapport](interface-commandement-2026-12-29.md). Aucun arbitrage nouveau sur la physique ou la santé.

## Précision du mandat — 29 décembre 2026, parité et contenus

Le responsable demande de vérifier les trois clients et les derniers raccords, de suivre systématiquement les fonctionnalités destinées à la carrière, les technologies dans leurs arbres, les objets dans leurs catégories naturelles et les histoires prévues pour le bord. Armes, protections et détecteurs restent des objets du même monde ; ne pas réintroduire de mode combat. Le registre distingue présence, raccord testé, partiel et réserve. Le choix technique d'une reprise sélective, ses coefficients de jeu et ses limites ne sont pas attribués au responsable comme une nouvelle règle physique. Voir [le registre](../../integration-carriere/README.md).

## Précision du mandat — 29 décembre 2026, dépendances avant contenu

Le responsable demande de poursuivre les chantiers ouverts en traitant d'abord les dépendances : états indépendants des scènes, sauvegarde, autonomie des drones et tiers ; fondements des preuves et témoignages avant mensonges et épilogue ; catalogues et récits intégrés progressivement dans le monde existant. L'ordre détaillé et les critères de portée limitée du [graphe de dépendances](../../integration-carriere/registre.json) sont des choix d'implémentation, pas une autorisation de réintroduire un mode combat ni une décision de déclarer les contenus de réserve livrés. Santé reste hors lot.

## Précision du mandat — 29 décembre 2026, tests et extraction du spatial

Le responsable valide la disparition de l'amarrage automatique du pillard
après une défaite comme objectif : décision et rapprochement doivent découler
du monde, non d'une fin de scène. Il confirme que les tests ne doivent pas
interdire l'évolution ou le retrait voulu d'une fonctionnalité. Préserver les
invariants, modifier les attentes devenues obsolètes et documenter la raison,
sans cacher une régression. Le responsable lance K0 (faits et témoignages)
en parallèle ; cette session garde le spatial/combat, sans écrire sur K0.
Voir [D2a, magasin de carrière](extraction-munitions-2026-12-29.md).

## Décision validée — 30 décembre 2026, causalité et généricité du chantier K

Le responsable valide la conservation des abstractions historiques pertinentes, notamment pour le renseignement extérieur. La formulation des textes peut être préécrite ; leur apparition, leur contenu factuel et leurs conséquences doivent découler de conditions génériques de simulation et non d'un scénario propre à La Parole. Ordre de priorité confirmé : identité persistante des entités observées ; perception et acquisition individuelles ; interprétation et mémoire ; décision humaine de transmettre ou dissimuler ; transmission effective ; projection au joueur et confrontation. Le responsable valide aussi les défauts et critères de recette exposés dans l'audit précédent, notamment l'absence de contamination entre bâtiments, les témoins non situés et les jugements trop omniscients.

Choix d'implémentation (pas une nouvelle décision de gameplay) : le fournisseur flotte attribue au parc de carrière une référence de coque via l'allocateur commun registre_spatial.identifiant, transportée dans vie/quais ; les anciennes pièces non attribuables restent inconnues. Ce raccord ne prétend pas résoudre l'identité des composants ou des personnes ni la correspondance avec toutes les coques du registre extérieur. Aucun changement de physique ni suppression des abstractions du renseignement.

## Précision du mandat — passerelle Web et bureau

Le responsable demande le raccord de la passerelle à l’interface commune Web et bureau. Il demande de garder le briefing de mission, la rotation à 360 degrés et l’option pour masquer les parois, puis de livrer un paquet jouable. L’usage d’une fenêtre Chromium sur le serveur local et le portage des commandes de caméra dans la page sont les choix techniques du [lot S5](sessions/LV-S5-20261231-A61E-passerelle-commune.md). L’ordre d’intégration reste coordonné par S0.

## Décision validée — 1er janvier 2027, identités et continuités biographiques

Le responsable confirme l'identité persistante des personnes et des composants, sans limiter les ajouts ni retraits. Une continuité familiale, professionnelle ou documentaire peut expliquer un savoir partiellement partagé, jamais une identité ni des conséquences identiques par défaut : patronage, tradition familiale, usurpation, carnet retrouvé et passation sont des exemples de causes possibles, non des scénarios obligatoires. Préserver la distinction entre identité réelle, identité déclarée, poste, vécu propre et connaissance acquise. Réutiliser les fournisseurs existants ; aucune transmission de savoir par simple remplacement de personne. Le correctif technique associe les confidences biographiques et les audiences au destinataire attesté ; les entrées historiques ambiguës restent archivées sans accès automatique. Les mécanismes de patronage, usurpation et lecture de carnet ne sont pas livrés par ce lot.

## Décision validée — 2 janvier 2027, Playtest C — Monde vivant

Le responsable demande une distribution cumulative de la carrière commune, avec les travaux compatibles des branches et des PR. La génération du monde précède la première prise de commandement, sans partie fournie. Le même jeu dessert Web et bureau. Garder les anciennes sauvegardes, les ressources et les possibilités, la protection de main et la qualification indépendante S1. Aucun raccourci de simulation pour la démonstration ou la durée des tests. La livraison reste figée, les travaux suivants reprennent séparément. Voir [le raccord S0](sessions/LV-S0-20270102-C.md).

## Historique · Première étape du 2 janvier 2027, remplacée par X-D35

Le responsable demande le raccord bureau à la suite de l’essai des clients Qt. Le choix technique S0 consiste à afficher la passerelle existante dans Qt WebEngine, sur le serveur de carrière local. L’option `--client qt` s’ajoute à Web, bureau Chromium, Qt 2D et Qt 3D. Aucune règle métier ni donnée de partie ne dépend du nouveau lanceur. La branche de livraison Playtest-C reste figée.
