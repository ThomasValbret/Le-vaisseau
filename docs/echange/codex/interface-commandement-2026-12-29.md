> **Actualisation de publication — 29 décembre 2026.** La PR #107 est fusionnée dans `main` au commit `3d2b552ab7c0880ff1e679cfbe87c3ad61327537`. La branche `codex/interface-commandement-20261229` reprend le commit original `9b0966d4a09086d2516bc6b42d92c1111bb728f9`, rattaché à ce nouveau main, sans modification fonctionnelle. Le texte ci-dessous décrit la livraison initialement locale ; son ancien statut « non publié » est historique. La validation intégrale de la nouvelle PR est distincte de celle de #107. Aucun apport de la branche santé.

# Interface et commandement — livraison locale du 29 décembre 2026

## Statut et références

Mandat : poursuivre les deux premiers points hors santé — informations encore omniscientes et pouvoirs instantanés — puis clarifier les clients graphiques réellement raccordés, améliorer les étiquettes et rendre les objets et armes identifiables.

Base distante intégrée relevée : `main@9cb346ddc77dce88b2fec8688e62415fa0d64ac6`. Base directe du présent lot : PR #107, commit exact `b672b6d33fb8356e83ad572f1febaf7dfa2e67e5`, arbre `85c120359743c680d56a7cea82b91066bd6ebde2`. Branche **locale** : `codex/interface-commandement-20261229`. Le manifeste de livraison donne le commit final et son arbre.

**Ce lot est codé et testé localement, pas publié ni fusionné sur GitHub. Notion n'a pas été modifié.** Les outils disponibles dans cette séance n'exposent pas les actions d'écriture. Les autorisations affichées ne suffisent pas à rendre ces actions disponibles. Un patch, un bundle Git, les sources et une note Notion prête à enregistrer sont remis avec les preuves. Aucun statut fictif de PR n'est créé.

La CI intégrale du **lot précédent** `b672b6d`, run `52426230462`, est maintenant réussie : six groupes et agrégateur. Cela ne valide pas les modifications de ce nouveau lot. La PR #107 était encore ouverte en brouillon au contrôle initial.

## Référence graphique sans ambiguïté

[Clients graphiques de carrière](../../clients-graphiques.md) est le mode d'emploi canonique. `main` contient les trois clients : navigateur, bureau Qt 2D et bureau Qt 3D. La façade `PartieHybride` de Qt 3D est raccordée au contrôleur `Jeu`, et non au banc `Partie3D`. Un manifeste exécutable `vaisseau/clients.py` et les options `--clients`, `--client`, `--partie` nomment explicitement ces entrées. Le mélange d'un client et d'un exercice est refusé.

Les anciens `quentin/playtest-*`, les étapes Cursor et le prototype TypeScript ne sont pas des branches graphiques actives à récupérer. Aucun renommage ou effacement distant n'est effectué. Les documents anciens de prototype restent présents mais leur caractère historique est signalé, sans entretenir une fausse instruction de lancement. Les trois clients partagent le format de carrière ; trois processus indépendants sur un même fichier ne forment pas un système synchronisé.

## 1. Informations : observation, transmission, reçu

### Navigation et intendance

Les quatre services machines, sécurité, navigation et intendance utilisent les comptes rendus du même fournisseur. Un rapport n'est plus fabriqué depuis la vérité actuelle au moment où le panneau le demande.

La navigation enregistre une mesure de vitesse lorsqu'une personne capable est réellement auprès d'un instrument de pilotage opérationnel. L'instrument et la date d'observation sont conservés. Une lecture ultérieure du rapport ne suit pas le déplacement du vaisseau en direct. L'intendance ne compte les piles locales que lorsqu'une personne effectue effectivement l'inventaire : l'affectation seule ou le trajet vers le travail ne valent pas comptage. Le destinataire reçoit la copie lors de l'entretien, avec auteur, date de réception et canal. Le rapport contient sa mesure datée, pas une télémétrie permanente ni un inventaire exhaustif supposé.

Les piles montrées au joueur sont des copies des derniers états vus ou comptés. Hors observation, une consommation ne met pas magiquement ce relevé à jour. Une place revue vide retire la pile connue ; un vieux rapport déjà intégré ne la fait pas réapparaître. La succession et le changement de coque ne transfèrent pas implicitement une connaissance positionnelle privée.

### Journal, feux et rencontres

Le journal reçu est distinct du journal physique. Les notifications acquises sont attribuées à leur source et à leur canal ; les anciennes lignes du journal moteur ne sont pas déclarées connues par migration. Le journal de l'interface et sa commande ordinaire lisent ce reçu.

Un incendie caché ne fabrique plus une alarme universelle ou une pause simplement parce qu'il existe dans le solveur. La couche actuelle exige une observation accessible ; elle ne prétend pas simuler un réseau complet de détecteurs. Les événements locaux des quarts passent par leur visibilité ou une liaison immédiate réelle avec leur auteur. Une affectation aux postes n'est pas assimilée à un accusé de réception.

Les échéances des tirs continuent d'agir physiquement, mais ne recopient plus toutes les nouvelles lignes du journal réel dans les événements publics. Les alertes instrumentales déjà conditionnées par la détection transmettent leur preuve. Un impact contre notre coque peut être perçu comme un choc ; il ne donne pas automatiquement le nom du tireur ni un bilan complet des dégâts. Une ancienne annonce automatique de composition de l'adversaire est supprimée du chemin temps réel de carrière, pas des exercices explicites.

### Plan et apparence

Le plan d'installation est connu ; l'état courant d'une tuile non observée est `None`, pas zéro. Les caractéristiques techniques cachées concernées ne sont pas publiées, y compris dans la vue de notre propre vaisseau ouverte depuis Flotte/Chantier. Le rendu peut montrer une silhouette nominale à l'emplacement connu sans montrer si cette machine vient de tomber en panne. Cela n'efface ni ne répare l'objet réel.

## 2. Ordres : décision distincte de réception et d'exécution

Les affectations, horaires, annulations et réordonnancements emploient désormais la file de messages existante. Le canal est vérifié avant l'envoi ; la consigne différée ne modifie pas la personne avant sa réception. L'incapacité est contrôlée à l'envoi et à la réception. Une annulation ou un réordonnancement dont la cible a changé est refusé au lieu de supprimer un nouvel ordre. La signature actuelle porte sur le contenu de l'ordre, pas sur un identifiant causal universel : deux ordres strictement identiques restent une limite à traiter.

La répartition collective vérifie les destinataires avant les envois pour éviter une modification partielle lorsqu'un refus est déjà prévisible. Le choix de politique du capitaine reste une décision ; il n'est pas présenté comme une présence ou un geste déjà exécuté.

Navigation, purge et équipement personnel passent par les gestes des quarts. Un opérateur rejoint le poste de pilotage ou un accès de purge fonctionnel. La purge garde les contrôles d'occupation et modifie les mêmes stocks de gaz. Elle reste une action simplifiée de ventilation, pas un nouveau solveur fluidique. Se détacher, s'orienter ou mettre des bottes nécessite une personne et un geste ; une paire absente n'apparaît pas. Les durées minimales de ces nouveaux gestes sont des réglages de jeu, non des mesures physiques validées.

Les commandes tactiques immédiates vérifient la liaison avec l'opérateur ou une automatisation réellement disponible. Un canal nécessitant un messager ne devient pas une liaison instantanée. Le transport des ordres tactiques différés n'est pas ajouté ici : la commande non prise en charge est refusée. Les protections et exceptions des postes de combat restent celles du système existant.

## 3. Lisibilité et armes

La coupe initiale regarde les faces où sont installés les meubles, sur le niveau du capitaine. Les mains courantes ne masquent plus tous les meubles sous un dessin de bloc générique. Les armes sont différenciées : deux canons sur berceau pour la tourelle, tubes pour les lance-missiles, plusieurs canons courts pour la défense rapprochée quand celle-ci existe. Les réservoirs et les principaux équipements reçoivent des silhouettes et des noms distincts.

Les étiquettes Qt 3D gardent une petite taille en pixels, proposent plusieurs emplacements et évitent les recouvrements ; les noms d'équipiers Qt 2D sont aussi espacés. Les noms complets restent au survol. Les commandes et listes de choix concernées ont des libellés, noms accessibles et infobulles. Les états inconnus restent annoncés comme tels, non dessinés comme des valeurs nulles.

Sur la carrière `parole` capturée, le plan possède déjà **trois objets d'armement : une tourelle et deux ensembles de tubes lance-missiles**. Les adresses de volume sont `(0,8,12)`, `(1,9,2)` et `(1,9,12)`, toutes de face `(-1,0,0)`. Ce sont des adresses de grille, pas des coordonnées métriques universelles. Le rendu ne crée, ne déplace ni ne double ces objets. Les tests comparent aussi l'export complet avant et après le dessin. Aucune arme gratuite ni nouveau montage physique n'est ajouté au vaisseau.

Les captures sont celles des vrais clients Qt, sur la carrière normale, avec contrôle du temps arrêté. Elles ne sont ni des maquettes générées ni des rendus de banc substitués au jeu. Le rendu reste vectoriel/orthographique : ce lot est une passe de lisibilité, pas une refonte en maillages haute définition.

## Validation

**Campagne locale finale : 364 tests réussis, répartis en 23 fichiers.** Ce total inclut les **31 nouveaux tests** (24 métier et 7 Qt), les tests de la PR #107 et les tests historiques ciblés. Ces nombres ne s'additionnent pas. Aucun groupe en échec ou interrompu dans cette campagne finale. Python 3.13.5, PySide6 Essentials 6.12.1, plateforme Qt hors écran. Les empreintes des fichiers Python au lancement et à la clôture sont identiques.

La campagne comprend : interface_commandement, interface_graphique_qt, capitaine_situe, capitaine_situe_qt, cameras, branle_bas, jeu, hybride, quarts, commandement, page, campagne, campagne3d, simulation3d, desktop, desktop_3d, raccords_desktop_carriere, raccords_desktop_qt, registre_combat, temporalite, univers_desktop, tirs et tirs_recus. Les journaux individuels, le résultat structuré et le lanceur sont livrés.

Ce n'est pas la suite intégrale du dépôt. Le groupe historique `test_flotte`, très long et interrompu dans le lot précédent, n'est pas revendiqué comme validé ici. Les tests de santé ne sont pas inclus dans le périmètre de cette campagne.

Quatre contre-épreuves utilisant les APIs déjà présentes échouent sur la base PR #107 inchangée : journal non transmis, affectation différée, quart injoignable et résultat d'impact lointain. Ce sont quatre échecs d'assertion, pas des erreurs d'import. Les mêmes quatre tests réussissent sur la correction. Les cas de canal et d'échéance sont contrôlés par injection de scénario ; ils vérifient les contrats, pas un playtest humain.

Les nouveaux tests couvrent les rapports datés, les connaissances partielles, l'absence de révélation par ouverture de Flotte ou par couleur de panne, l'absence d'actualisation d'une pile cachée, l'alerte conditionnelle, les consignes en attente et leur sauvegarde, l'annulation périmée, les gestes au poste, les équipements absents, le manifeste des clients et les vrais widgets Qt. Les tests de purge/navigation isolent aussi le geste final avec une position préparée ; ils ne prétendent pas démontrer tous les trajets possibles.

Trois fichiers de tests historiques sont adaptés à une règle explicitement demandée : une alarme doit être acquise, le plan public peut changer d'empreinte lorsqu'une observation change, les annonces de combat ne sont pas l'inventaire secret de l'ennemi, et un arrêt de navigation attend le geste. Aucun test historique supprimé et aucun test de santé modifié.

Une première campagne a trouvé un accusé de réception de postes perdu : la vérification interrogeait les personnes encore attendues plutôt que l'ensemble des affectations. Le correctif conserve les personnes ayant déjà rejoint leur poste ; la campagne finale inclut de nouveau ces tests. Le détail des essais intermédiaires ne doit pas être additionné au total final.

Compilation Python, syntaxe JavaScript et contrôle du diff effectués. Le navigateur Chromium refuse la navigation locale avec `ERR_BLOCKED_BY_ADMINISTRATOR` ; ce blocage n'a pas été contourné. Le code web est modifié, les tests de page/API et de syntaxe sont exécutés, **mais aucun rendu navigateur réel n'est certifié**. Aucun playtest humain ni parcours complet des cinq missions n'est revendiqué.

## Limites et suite de l'intégration

**Les deux priorités sont traitées sur les chemins ci-dessus, pas closes dans tout le dépôt.** Restent notamment des commandes textuelles historiques, certains panneaux de travail et bilans matériels, certaines commandes directes de réglage, de chantier ou de réparation au port, ainsi que des dialogues et conséquences de scène dont la provenance n'est pas encore entièrement normalisée. Les affichages médicaux ne font pas partie de cette passe.

La coupure radio et les réseaux ne sont pas simulés jusqu'à l'acoustique et chaque câble ; le messager reste un délai soumis à un chemin, non un agent porteur autonome. Les témoignages distants, mensonges et contradictions restent un chantier distinct. Le cycle de scène, ses restrictions et la sauvegarde active ne sont pas supprimés. Le canon « un seul monde » n'est pas déclaré entièrement réalisé par ces filtres.

Aucun module sanitaire ni paramètre physiologique modifié. Les APIs de capacité existantes sont lues pour déterminer si un témoin ou un opérateur peut agir. Les fichiers partagés avec la PR santé doivent être réconciliés changement par changement, et non remplacés en bloc. **La combinaison avec cette branche parallèle n'est pas testée.**

## Fichiers et reprise

Le patch porte sur ce lot seulement, après `b672b6d`. Le bundle Git livré comprend la PR #107 et ce descendant à partir du main `9cb346d`, avec ce main comme prérequis. Les sources ZIP sont l'arbre complet jouable de cette livraison, sans Qt embarqué. Aucun fichier de police, secret ou dépendance binaire n'est distribué. Les références et sommes de contrôle sont dans le manifeste externe.
