# K0 — Historique des faits, traces et témoignages (socle)

Session déclarative : LV-TEMOIGNAGES-20261229-6f3c91a2 ; périmètre K0.
Base : 1a51093a3bc438b9937d891243fa2ac7dc16fd5d ; arbre de départ 968f243ba41a8817c741e8c3c4ec4efe705f15c3.
Main précédent 496631066 : écart examiné, fusion signée de #110 (D2a/D2b.1).
Décisions Claude relues : 7d9be1b65e38f49b5620e753ad081f680fd72b44, notamment C-D2, C-D3, C-D93, C-D99, C-D109. C-M54 : adaptateur isolé, sans transfert prématuré au noyau universel.
Les changements sont techniques, pas de nouveau choix de gameplay. Aucune signature cryptographique revendiquée.

## Contrat
- Les faits privés sont enregistrés après l'acte réel par leur fournisseur, et restent hors des projections publiques. Les anciennes fautes sont reprises avec date inconnue, pas antidatées.
- Les documents reçus gardent contenu, auteur, canal, date, identité du destinataire et observations datées. Les anciens rapports sont conservés sans modifier leur contenu. Les lectures ne mutent rien.
- Le stockage se fait dans vie, déjà exportée en JSON par Carriere ; aucune seconde horloge, aucun état de stocks, personne ou santé faisant autorité.
- Les notices utilisent le journal reçu existant, non le journal réel. Les noms sont les identités déjà utilisées dans la carrière ; jamais un poste transférable.
- Les traces de ce premier raccord sont les observations/inventaires déjà recueillis par le témoin. Les autres preuves (dépêches, fautes, témoins privés, caméras enregistrées) restent à raccorder individuellement.

## Frontières et validation
Le raccord de cameras.py et du contrôleur doit constituer un commit distinct et être relu avec l'intégrateur spatial. Aucun changement de quarts, santé, sauvegarde, spatial ou registre commun. Ne pas déclarer K0 clos sur les tests isolés. K1/K2/K3 et histoires de réserve non livrés.
Le clonage réseau local est indisponible (DNS) ; tests du socle à exécuter sur copie vérifiée ou CI, recette carrière sur CI exacte. Aucun test non exécuté ne vaut réussite.

## Raccords du premier lot (commits distincts)
- fautes.py : commission, divulgation, aveu, jugement, étouffement historisés sans changer l'effet métier ni rendre les anciennes preuves disponibles. La représentation scalaire de la preuve et l'attribution historique des témoins ne sont pas validées comme traces matérielles pour K1.
- cameras.py : au terme de l'entretien, la version complète du rapport est conservée ; le dernier rapport reste le cache compatible du fournisseur. Les notices ne sont plus supprimées à la 401e ; la lecture habituelle reste bornée aux 400 dernières notices du destinataire.
- Jeu._ligne : commande archives, archives journal [page], archives machines|securite|navigation|intendance [version]. Une version expose ses observations et mesures reçues, avec leur date, sans acquisition ni révélation de la vérité.
- Pas de modification de la réception des ordres par quarts.py. Le raccord de cameras.py et jeu.py est à coordonner avec la session d'intégration avant fusion.

## Recette
python -m unittest -v tests.test_temoignages tests.test_interface_commandement

Les cas isolés vérifient dates, versions, mutation du cache, confidentialité, succession, reprise JSON. Les cas carrière vérifient un vrai rapport de navigation, la consultation terminal, la reprise par Carriere, le canal refusé et l'accès aux notices anciennes ; le test de faute vérifie l'étouffement dans le fournisseur réel.
À ce stade, tests écrits, non exécutés localement. CI à relever sur la tête exacte de la PR. Aucun statut livré pour l'ensemble du mandat K0 : raccords de dépêches, confidences/dossiers personnels, historique du monde et traces physiques restent ouverts. La confidentialité médicale existante n'est pas modifiée.

## Renseignement — second raccord K0
Les notes réellement versées au dossier institutionnel (achat, reconnaissance, message d'agent, copie) conservent l'affirmation, la source, la précision annoncée, le mois déclaré et la date mondiale du versement. Les évaluations, doutes, cessions et retraits du dossier actif sont des événements distincts. Aucune vérité privée ni déduction nouvelle ne figure dans les archives. Le moteur de croyance et la liste active gardent leur fonctionnement ; une note retirée n'est pas réactivée.
Commande existante étendue : renseignement archives [N]. C'est un dossier de service déjà accessible au capitaine dans renseignement.vue, non une réception personnelle supposée ni une transmission de connaissances privées au successeur. Choix technique : conserver les documents institutionnels sous leur autorité actuelle ; les confidences privées et la santé ne sont pas raccordées par ce chemin. Les notes anciennes encore présentes sont lisibles avec date précise inconnue ; leur reprise persistante précède mutation ou retrait. Les documents déjà perdus ne sont pas reconstruits.
Tests supplémentaires : python -m unittest -v tests.test_temoignages_renseignement tests.test_renseignement. Écrits, à valider sur cette tête.

## Dépêches — troisième raccord K0 (suite du 30 décembre)
Base et tête de reprise contrôlées : 1a51093a3bc438b9937d891243fa2ac7dc16fd5d / 74d3e32932218a3608bb15ae3f7b1ca2d0ce176c, arbre 08226abd88831c7894dbbc193c017b32313ebab8.
La CI intégrale 52785755677 a réussi sur cette tête de départ (six groupes et contrôle final).
Les actes transportés sont historisés à la prise en charge, lors des changements d'état appliqués par plis.appliquer et avant disparition à la livraison. Le contenu métier reste propriété de societe/depeches.py. Les documents privés ne contiennent que l'objet annoncé, la comparaison explicitement choisie et la phrase de retour déjà remise par le fournisseur. Les secrets, auteurs réels cachés et effets du pli ne sont pas projetés.
La simulation historique ne représente pas encore de texte intégral, de sceau physique ni de signature vérifiable. Le choix de recoupement applique l'effet existant (avant le retard de voyage géré ailleurs) ; il n'est pas une preuve matérielle autonome. La relecture automatique par cogitateur, les abandons et les substitutions imposées directement par le spatial restent à raccorder après coordination. Pas de nouveau mensonge K1 ni de verdict ajouté.
Tests écrits : tests.test_temoignages_depeches et tests.test_plis à exécuter sur la nouvelle tête. Projection terminal des documents privés dans un commit partagé distinct.

## Confidences — quatrième raccord K0
Les confidences non médicales produites par personnes.decouvrir (entretien direct) portent désormais le destinataire individuel. Le dossier et la commande confidences [N] ne les montrent qu'à ce capitaine. Un successeur peut redécouvrir les mêmes sujets ; les entrées institutionnelles et les anciennes entrées non attribuées gardent le comportement historique, faute de provenance permettant de les réattribuer. Les plaintes réellement confiées dans service.confier conservent le texte entendu sans modifier les règles de discipline ou les pièces de dossier institutionnel.
Avec les quarts actifs, la commande convoquer passe par l'ordre parler déjà existant, non par l'entretien instantané. Le mode historique sans quarts conserve son entretien abstrait. Les chemins médicaux (sante, constitution, visites, paramètres) ne sont pas modifiés. Les autres appréciations institutionnelles du second et les plaidoyers historiques restent à auditer.
Le raccord partagé au contrôleur est isolé : archives depeches [N] et archives confidences [N] dans Jeu._ligne. La projection ne consulte aucun fait privé. Tests : tests.test_temoignages_confidences, tests.test_temoignages_depeches, tests.test_plis, tests.test_interface_commandement ; non encore certifiés sur la nouvelle tête. Aucun changement de quarts.py.

## Traces matérielles existantes — inspection des copies logicielles
Le système interventions conserve déjà une modification dans la machine, avec origine de la copie ; sa porte dérobée n'est découverte que par une inspection. Le fournisseur enregistre maintenant l'installation comme fait passé, et l'observation textuelle à la fin de l'inspection comme document de l'inspecteur. Aucun état de machine dupliqué. Les emplacements sont des références historiques, pas des identités d'équipement stables. La reprise d'un composant remplacé ne reconstitue pas son état.
Une inspection échouée conserve sa formulation incertaine ; le journal privé du fournisseur n'est jamais proposé comme preuve. Raccord de transmission à faire dans cameras.py sur commit partagé séparé. Tests écrits : tests.test_temoignages_inspections ; pas de nouvelle règle de piratage, d'accès ou de santé.

Le raccord partagé de cameras.py inclut désormais les constats réellement réalisés par l'auteur du compte rendu machines ou sécurité ; ils sont des documents datés et ne certifient pas l'état courant. Le capitaine qui inspecte lui-même les retrouve par archives inspections [N]. Aucun accès aux constats privés d'autrui en l'absence de rapport reçu. L'ordre physique reste celui de quarts.py. Le nouveau test exerce le refus de canal, la réception en présence et l'invariance de l'ancien rapport après changement de la machine.

## Provenance des occasions existantes
Les occasions réellement générées par occasions.proposer gardent leur contexte, leur date, leurs acteurs et les avantages proposés avant toute décision. La réponse validée précède les effets ; une faute effectivement commise est reliée par son identifiant au fournisseur fautes. Le refus reste sans faute. Les rentes et retraits de dossiers actifs ne détruisent plus l'historique de leurs états ; les fautes anciennes évincées de la liste active sont reprises sans inventer leur date précise.
Ce lot ne convertit pas une motivation proposée en intention certaine, ne crée pas de témoin et ne transforme pas le montant reçu sans reçu en preuve matérielle. Les réponses privées sont conservées pour le capitaine ayant répondu, sans exposition de l'historique caché. Les preuves spécifiques des occasions et l'accès physique aux pièces restent à concevoir/raccorder pour K1. Tests écrits : tests.test_temoignages_occasions et tests.test_occasions.

La consultation archives occasions [N] expose la réponse déjà rendue, jamais les rôles internes du scénario ; l'interlocuteur reste générique lorsque son identité n'est pas attestée par le texte. Les données privées de la proposition sont normalisées par le format JSON existant avant archivage. Le raccord de lecture est isolé du mécanisme métier.

## Reprise K0 / K1 / K2 du 30 décembre — livraison suivante

Session LV-TEMOIGNAGES-20261229-6f3c91a2 ; main 1a51093a3bc438b9937d891243fa2ac7dc16fd5d, tête de reprise 9508fc6132d8c252034208e6e19589d3fa4ed63d, arbre 6b946f8fbfbdead44a3b02ada2a1c95fe4a841ea. CI intégrale 52793301491 de cette tête : six groupes et contrôle final réussis. Décisions Claude examinées à la session précédente, tête 7d9be1b65e38f49b5620e753ad081f680fd72b44 inchangée. Aucun transfert au noyau universel, ni modification du spatial ou de la santé.

### K0 : clôture fonctionnelle proposée du socle, validation et intégration encore nécessaires
- 42ed8c9 : avis du second reçus à l'entretien, versions datées ; histoires racontées et plaidoyers archivés. Le modèle historique d'appréciation (confiance, liens, erreur, dissimulation) est conservé comme approximation, sans valeur chiffrée visible. Ce n'est pas encore une perception fine des personnes.
- 1eba920 : relevés privés des faits du monde aux frontières mensuelles, avant/après décision, avant/après fin de mission. La date commune est celle du relevé, pas nécessairement celle de la création du fait. Aucun fait hérité antidaté ; les états intermédiaires entre deux relevés peuvent manquer. Le fournisseur mondial reste seul propriétaire de ses faits vivants.
- 4342829 : dans les quarts actifs, les découvertes non médicales du second restent privées jusqu'à transmission à l'entretien. Les histoires confiées individuellement ne sont plus héritées. Le parcours historique par jours et les entrées anciennes sans attribution gardent leurs abstractions ; aucune réattribution fictive.
- 2fd6fc6 : les relations rapportées ne se recalculent plus à la lecture ; audiences attribuées au destinataire. Ce choix supprime le raccourci de lecture des liens réels, mais le capitaine n'a pas encore de fournisseur autonome de perception sociale détaillée.
- Raccord partagé au contrôleur : lecture des relations et audiences du capitaine courant ; garde contre une nouvelle convocation pendant une scène bloquante.

### K1 : premier cas causal raccordé
caab339 : les sources du marché ne mentent délibérément que pour leur intérêt propre ou contre un rival effectivement présent dans leurs relations. L'offre prépare une provenance privée sans l'écrire en consultation ; la transaction réellement conclue conserve acteur, mobile, valeurs de référence et affirmée, mois de fabrication et mois déclaré, occasion. Aucun mobile exposé avec l'affirmation. La falsification est distinguée de l'erreur et d'une variation réelle. Le contrôle existant sur place (stocks du port, défense ou état de la population d'un habitat visité) conserve un constat indépendant, et la divergence ne certifie pas l'intention. Les notes concernant des secrets stratégiques n'ont pas toutes un contrôle physique accessible : ne pas les déclarer K1 validées.

### K2 : premier lot
26f7c33 : renseignement confronter N M compare deux documents versés au dossier, à sujet, clé et mois déclarés identiques ; si source unique, pas deux confirmations indépendantes. Les contrôles effectivement reçus sont joints. archives confronter SERVICE N M compare observations datées de même case, et mesures de navigation à même date ; archives joindre SERVICE N demande un nouveau rapport à l'auteur par le circuit existant. Une convocation n'est pas une réponse. Aucun accès aux faits privés ni calcul de la vérité à la lecture. Le premier commit K2 mêle deux modules métier et le petit raccord Jeu._ligne : à relire comme tel, sans prétendre qu'il est entièrement séparé. Le commit suivant isole les ajustements de projection.
Les échanges contradictoires simultanés entre plusieurs humains, les preuves matérielles de chaque mensonge, les autres familles de mesures et K3 restent ouverts. Aucune histoire de réserve dépendante du spatial n'est activée.

### Recette
Nouveaux modules tests.test_temoignages_avis, tests.test_temoignages_monde, tests.test_temoignages_mensonges, tests.test_temoignages_confrontation et tests.test_temoignages_connaissances. Tests écrits, non validés localement (DNS GitHub indisponible). Vérifier la CI de la tête exacte ; les runs intermédiaires sont annulés par la concurrence normale. Ne pas déclarer l'ensemble K0 validé avant cette CI et la recette des raccords partagés. Pas de modification de quarts.py, horloge.py, sauvegarde, santé, armements, drones ou registre commun. Les limites des anciennes sauvegardes, dates, perceptions, traces et fournisseurs spatiaux demeurent documentées.
