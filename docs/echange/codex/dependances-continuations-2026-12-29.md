# Dépendances d'abord : continuité de carrière et reprises spatiales

## Mandat et séparation des lots

Le responsable demande d'intégrer progressivement les chantiers restants en commençant par leurs dépendances : disparition de la dépendance au cycle de `Bataille`, sauvegarde active, drones, interactions entre tiers, preuves et témoignages, puis contenus compatibles. L'objectif final reste X-D29–34 : un seul monde et une seule date. Ce lot ne rebaptise pas un mode combat pour prétendre l'avoir supprimé.

Référence de départ : PR #108, `eeeae1949400fb1cdd7cbcde0292593a06e68729`, `main@3d2b552`. Deux étapes séparées :

1. **Correctif de non-régression de #108**, publié en `1b85ac87b7baba27ebaffe8cb2cce202321a75c1` (arbre `3e1d5b16981aa97aabe585052da0dba47e648a7f`). Trois fichiers, cinq nouveaux tests, aucune assertion historique modifiée.
2. **Continuations et sauvegarde actives**, branche de proposition `codex/continuations-spatiales-20261229`, fille du correctif. Son statut distant et ses résultats sont ceux de sa PR, pas ceux de #108. Les branches d'outillage ne sont pas des branches de jeu.

La santé #94 reste séparée. Aucun catalogue, coefficient médical ni paramètre physiologique modifié. Les fichiers partagés restent à réconcilier par changement, pas à remplacer en bloc.

## D0 — une histoire ne choisit pas le pilote temporel

La CI intégrale `52448279201` de la tête `eeeae19` a échoué dans `tests.test_chantier` : 23 assertions et cinq erreurs sur les parcours historiques. Les autres groupes ont réussi. L'origine n'était pas un manque de tolérance des tests : `vie.appliquer_quarts` appelait implicitement `quarts.activer` depuis une décision narrative. Le parcours par journées se retrouvait alors suspendu dans un voyage minute par minute ; certains choix ne trouvaient plus leur étape. L'importation pouvait aussi déclencher une migration matérielle absente de l'état exporté.

Désormais, sans quarts actifs, la décision conserve une **intention datée et attribuée**, sans construire une simulation. À la prise de service explicite, l'intention entre une fois dans les messages ordinaires ; elle ne vaut pas réception. Une consigne de l'ancien capitaine est archivée, non donnée au successeur. Un destinataire parti ne réapparaît pas.

Quatre des cinq nouveaux essais échouaient sur la base inchangée, sans erreur d'import. Les cinq réussissent après correction. Les 87 tests historiques du module `test_chantier` ont ensuite réussi localement sans modification de ce module. Le contrôle de publication a aussi exécuté les cinq nouveaux tests sur l'arbre exact de `1b85ac8`. La CI intégrale corrigée doit être lue sur ce SHA, pas déduite des essais ciblés.

## D1 — une suite enregistrée remplace la pile bloquée

Les chemins suivants n'ont plus besoin de garder un fil Python arrêté pendant le calcul spatial :

| Entrée réelle | Continuation sauvegardée |
|---|---|
| Rencontre en voyage par le contrôleur | `rencontre` : interlocuteur et contexte originaux. |
| Attaque d'un contact par le capitaine | `attaque` : identité du contact et connaissance au moment de la décision. |
| Choix de mission appartenant aux objectifs spatiaux ordinaires | `objectif` : mission, étape et choix initial non filtré. |

`LecteurContinu.suspendre` enregistre le calcul et sa suite dans la carrière. Il ne lance pas un autre monde. La vue ne possède plus la pile d'appel nécessaire pour appliquer cette suite. Les permissions ne sont pas réévaluées comme si le départ venait d'être décidé : une tourelle détruite pendant l'action ne rend pas rétroactivement impossible l'ordre initial.

À la restitution du calcul, le contexte est vérifié **avant les conséquences**. La suite est consommée une fois ; un deuxième clic ne paie ni ne pénalise une deuxième fois. Une mission différente ou un choix remplacé est refusé avant mutation. Si la suite déclenche un ancien abordage, ce dialogue utilise encore le lecteur historique : ce n'est pas présenté comme extrait.

Le calculateur `Combat3D/Bataille` subsiste. Les états qu'il garde encore doivent être extraits dans D2. Ce travail rend ses trois entrées déclaratives et reprenables ; il ne rend pas encore ses armes et drones autonomes sans lui.

## Persistance : même monde, pas reconstruction d'un engagement

`Carriere.exporter()` conserve désormais l'activité spatiale lorsqu'elle existe. Les lectures techniques de catalogues utilisent explicitement `avec_activite=False` : elles ne sont pas des sauvegardes et peuvent être appelées au milieu d'un pas. La commande de sauvegarde et la façade de carrière gardent toujours l'activité.

Le sous-format spatial est du **JSON versionné**, avec une liste close de types autorisés, sans `pickle`, `eval`, import demandé par le fichier ou code exécutable. Les callbacks et les index fondés sur `id(plan)` ne sont pas sauvegardés comme adresses mémoire : ils sont reconstruits au chargement.

Les dictionnaires/listes qui font déjà autorité dans la carrière sont référencés par chemin : personnes, stocks, mission, vie du bord, société, acteurs et projectiles ancrés. À l'import, les vues des salves et des mobiles pointent vers les **fiches de la carrière chargée**, et non leurs copies. Aucun constructeur d'engagement, tir, départ ou remise à neuf des drones n'est rejoué. Les états encore privés du solveur sont conservés comme dette de migration, pas proclamés déjà mondiaux.

La sauvegarde ordinaire conserve le format historique **10**. Une sauvegarde avec activité utilise le format **11**, et le sous-format spatial **1** : l'ancien jeu doit la refuser, pas l'ouvrir en perdant silencieusement l'interaction. Le nouveau lecteur accepte les anciennes sauvegardes sans activité. Il refuse un couple version/contenu incohérent, une date différente, un type inconnu ou une référence invalide.

Un calcul n'est sauvegardé qu'entre deux pas physiques. L'écriture atomique existante est conservée. Type non sérialisable, disque plein ou ancien dialogue bloquant : refus sans remplacement du fichier précédent. Une lecture publique n'expose pas le graphe privé.

## Même reprise depuis les trois clients

Le serveur HTTP et le client Qt 2D utilisent `Jeu`; `PartieHybride.charger` raccorde également une activité chargée au contrôleur, sans seconde carrière. Qt 3D et sa passerelle complète partagent ce même calcul, la même simulation et la même date. Les tests ouvrent de vrais widgets, sauvegardent par un serveur HTTP local et reprennent le fichier dans les clients natifs.

Pendant ces interactions déclaratives, la radio n'est plus interdite seulement parce qu'un ancien fil est bloqué dans une bataille. Ses règles de liaison et de dialogue restent celles du jeu. Les panneaux ne reçoivent aucun droit de lire des secrets ou d'exécuter des actions impossibles à distance.

L'API HTTP testée ne certifie pas le rendu JavaScript de Chromium. Plusieurs processus ouverts indépendamment sur le même fichier ne sont toujours pas un multiclient synchronisé.

## Validation reproductible

Les tests dédiés couvrent : identité du monde au chargement, absence de nouveau départ, continuité temporelle, évolution comparée après reprise, salves ancrées dans leur fiche canonique, groupes de drones construits et index remappés, stocks, absence de connaissance ajoutée, mission avec arme détruite, application unique, version et corruption refusées, disque plein, ancien dialogue refusé, radio accessible et clients HTTP/Qt communs.

Un premier contrôle a repéré le risque qu'un ancien lecteur ignore l'activité faute de nouvelle version externe : le test a échoué avant ajout du format 11, puis réussi. Une comparaison initiale de mission a été corrigée pour comparer le même encodage JSON (tuples/listes), sans relâcher la comparaison des valeurs. Le test historique `test_univers_desktop` attendait une sauvegarde active interdite : il vérifie désormais la reprise et conserve ses contrôles d'identité, de calendrier et de clôture.

```sh
python -m unittest tests.test_dependances_carriere tests.test_chantier
python -m unittest tests.test_continuations_spatiales
QT_QPA_PLATFORM=offscreen python -m unittest tests.test_continuations_spatiales_qt
python -m unittest tests.test_inventaire_carriere tests.test_campagne tests.test_campagne3d
python -m unittest tests.test_registre_spatial tests.test_impacts_monde tests.test_groupes
QT_QPA_PLATFORM=offscreen python -m unittest tests.test_univers_desktop tests.test_jeu tests.test_hybride tests.test_raccords_desktop_carriere
python -m compileall -q chantier vaisseau outils tests
node --check vaisseau/jeu.js
node --check vaisseau/rendu.js
git diff --check
```

Les résultats de campagnes sont consignés dans les preuves et la PR à leur arbre exact. Ne pas additionner des ensembles qui se recouvrent. Aucun parcours humain complet ni validation exhaustive des générations de missions, groupes et équipements n'est revendiqué.

## Suite ordonnée et critères de clôture

Le [registre](../../integration-carriere/registre.json) conserve un graphe sans cycle, exporté par l'outil d'inventaire et vérifié par les tests. D0 et D1 sont des **raccords testés au périmètre ci-dessus**, pas la clôture de tout le moteur.

- **D2 → D3 → D4 :** finir l'extraction des états privés, puis le pilote autonome des drones, puis les décideurs des engagements entre tiers. Les projectiles déjà mondiaux restent ceux du registre commun.
- **D5 après D1 :** continuations des approches, abordages et exercices encore bloquants, avec leur propre reprise. Aucune sérialisation des fils Python.
- **K0 avant K1/K2/K3 :** historique des faits, traces et versions de témoignage avant mensonges causaux, confrontation et épilogue. Comparer des témoignages reçus n'est pas lire la vérité du moteur.
- **C1/R1 :** catalogues et histoires par catégories compatibles ; les entrées dépendant de D2 ou de K0 restent liées à leur vrai prérequis. Une catégorie indépendante n'est pas artificiellement bloquée par tous les combats.

Aucune nouvelle entrée de #100 ni histoire de réserve n'est déclarée implémentée par ce lot. Les 1 401 technologies, 824 objets et 92 récits codés du corpus précédent restent recensés ; les propositions non livrées restent visibles. Le test de graphe ne certifie pas la réalisation des nœuds ouverts.
