# Reprise d'audit — intégration et clients graphiques

Contrôle du 28 décembre 2026. Référence de cette branche : `main@beb547db7203dd171df966aab386d443812902f2`. Le responsable a demandé de rapprocher les travaux en cours et de vérifier les raccords graphiques. Cette note décrit des preuves techniques, pas une validation complète du playtest.

## Sources et fraîcheur

L'audit portant sur `83723a3` précède la PR #99. La passation Claude du même jour décrit les corrections de cette PR ; ses affirmations de statut ne remplacent pas les références GitHub présentes. La boîte aux lettres #7 et les commentaires de PR ont été rapprochés des arbres de code et de leurs CI. `ThomasValbret/Le-vaisseau:main` demeure la référence ; les anciennes branches de portage déjà intégrées ne doivent pas être réimportées en bloc. Le noyau universel reste un chantier séparé.

La PR documentaire #101 a été relue puis fusionnée, après sa CI verte `52239823590`, en `beb547d`. Elle conserve la provenance des décisions nutrition/santé sans écraser les identifiants du registre courant.

## Santé : correction publiée sans fusion de la PR #94

La réconciliation existante `9e671c3`, puis la correction médicale `532d01f`, sont plus récentes que le statut de conflit décrit dans les anciens commentaires. Cependant `532d01f` réintroduisait deux lignes anciennes du scénario escorte : le briefing révélait les métiers des inconnus et l'absence de `su: poursuivant` dévoilait le nom réel du poursuivant en le classant hostile certain.

Le commit `42e55f58c72771cc24049ac1fbad658fa26a54d1` rétablit ces deux lignes depuis main, conserve la correction médicale et a pour parents `532d01f` et `beb547d`. Trois tests ajoutés reproduisent la régression avant correction ; ensuite ces trois tests et les quatre tests de rapatriement médical réussissent : **7/7**, Python 3.13.5, 28,844 secondes. Aucun test historique n'a été changé. La CI intégrale de cette révision est le run `52247854957` ; consulter sa conclusion finale plutôt que celle d'un ancien SHA. La PR demeure en brouillon à ce stade.

## Les trois points d'entrée existent

| Commande | Client et boucle |
| --- | --- |
| `python3 -m vaisseau` ou `python3 -m vaisseau --jouer partie.json` | Navigateur, serveur local, API `Jeu` |
| `python3 -m vaisseau.desktop partie.json` | Client Qt 2D natif, API `Jeu` |
| `python3 -m vaisseau --desktop partie.json` | Client Qt 3D natif, `PartieHybride` |

Le fichier de sauvegarde est facultatif. Installer `requirements-desktop.txt` pour Qt. Le bouton Atelier 3D du client 2D partage la carrière et son volume physique ; ce n'est plus une copie indépendante. Les bancs `Partie3D`, `--combat`, `--abordage`, `--assaut` et `--plan` restent distincts : leurs captures ne prouvent pas le parcours de carrière ordinaire.

## Corrections limitées de cette branche

**Carte 3D de carrière.** En voyage, la façade expose un repère local ; l'ancien adaptateur de carte retournait `bord=None`. Il réutilise maintenant `chantier.carte.carte` pour la position, la route, les capteurs, les identifications, les ports et les habitats. La présentation ajoute les identifiants attendus par Qt. Une projection n'affiche aucun contact futur et ne fait pas avancer le monde. Le chemin du banc 3D reste inchangé.

**Dépêches.** `PartieHybride.nouvelles_monde` retournait des chaînes du journal, alors que le dialogue Qt attend des fiches avec date, texte, source et fiabilité : `TypeError` reproduit. Il lit désormais uniquement les dépêches reçues via `societe.reseau.entendues`, sans faire passer le journal local pour des transmissions ni révéler les dépêches non reçues.

Six nouveaux tests de données, puis le test existant de carte du banc, passent localement : **7/7**, 8,993 secondes. Avant correction, les six nouveaux tests donnaient trois échecs et une erreur. Deux tests Qt supplémentaires ouvrent les vrais dialogues sur une carrière `parole`, sans fixture de vaisseau renforcé. Ils sont **ignorés localement**, car PySide6 n'y est pas installé ; leur exécution doit être vérifiée dans la CI équipée de Qt. La compilation et le contrôle de différences ne remplacent ni ce rendu ni un parcours complet.

## Raccords manquants — non corrigés ici

Le scénario escorte, avancé d'une minute par `Jeu`, ouvre une bataille et consomme la rencontre. La même carrière avancée de 60 secondes via `PartieHybride.avancer` garde la rencontre en attente et ne crée aucun combat. Reproduction sur l'arbre santé `8f0337cb7d44283c7572e2ec5241ea92354e3930`. La façade appelle `quarts.avancer` sans reprendre le traitement d'événements de `Jeu` : partager la physique ne suffit pas à partager la boucle de jeu.

Le client 3D crée sa vue tactique lorsque `partie.combat` existe ; la vue des alentours hors combat n'y est pas raccordée comme dans le client principal. En revanche le bouton Carte du système et sa fenêtre existent déjà : l'affirmation générale « pas de carte accessible » serait incorrecte. Les présentes corrections de données ne prouvent pas la parité pendant les combats.

La prochaine intégration doit réutiliser une même instance de `Jeu` comme contrôleur de carrière, y compris depuis l'atelier Qt, puis faire passer temps, décisions, rencontres et clôture des scènes par ses actions canoniques. Les panneaux 3D restent des vues du même état physique. Éviter un second processeur de rencontres, une seconde horloge ou un remplacement des règles de connaissance. Brancher ensuite les alentours et les contrôles tactiques sur les données publiques déjà disponibles.

Critères de preuve restants : premier voyage `parole` sans substitution du vaisseau initial ; escorte inconnue et radio différée ; transitions combat/scène/retour ; sauvegarde-reprise ; confidentialité médicale ; ouverture Qt réelle et maintien des panneaux de commandement avec la vue intérieure. Le point F04 de l'audit n'est pas clos par les tests de vues de cette branche. Les modifications Mistral #100 et noyau #24 demandent leur propre revue ; aucune fusion globale n'est réalisée ici.


## Actualisation : univers unique et raccords natifs (28 décembre)

Décisions X-D26 à X-D28 et règles §5 : le combat est une interaction du monde, pas un mode de jeu indépendant. Les vues sont des projections, pas des commandes physiques. Le niveau de détail peut varier, pas l'identité ni la continuité. La posture est ordonnée, l'alerte est une connaissance acquise avec les conditions définies par le responsable.

**Raccord de cette passe.** Les deux clients natifs passent par la même instance de `Jeu` pour le temps, les rencontres, les scènes, la carte connue, les commandes de carrière et la clôture du combat. `PartieHybride` reste une façade du bord physique ; le banc hors carrière garde sa boucle autonome. L'ouverture de Qt 3D depuis Qt 2D ne reconstruit pas le bord existant. Les clients proposent les alentours hors engagement, la tactique à la demande et la carte stellaire pendant l'engagement. La carte 3D suit l'horloge existante et montre les salves connues ; aucune horloge de simulation supplémentaire. La tactique native ne se cadre plus sur un acteur absent des contacts affichables. Les anciens boutons de commande et récupération des drones sont conservés ; la fermeture d'une bataille ne s'applique qu'une fois. L'ouverture ou la reprise d'une partie en pleine scène est refusée plutôt que de perdre le fil actif.

**Preuves locales.** 24 tests Qt et de raccord réussis (51,415 s), puis test supplémentaire de passage Qt 2D → 3D pendant une bataille réussi (4,895 s). L'ancien test qui imposait une bascule automatique de vue est adapté à la décision explicite ; ses assertions sur l'engagement et la pause restent, et trois choix de vue sont contrôlés. Nouveaux tests de partage de l'horloge, de la bataille, du bord, de fermeture unique et de refus de sauvegarde sans écrasement. Une suite de non-régression plus large et la CI de la nouvelle tête restent des validations distinctes.

**Limites de la continuité à ne pas cacher.** Les tirs lointains sont déjà des objets de route, avec trajectoires persistantes et détection conditionnelle. Les engagements rapprochés gardent un objet `Bataille` local ; la géométrie initiale peut être synthétique ou plafonnée, et `rencontres.solder` reporte principalement état et histoire, pas toutes les trajectoires. Les rencontres entre tiers restent incomplètement simulées. La sauvegarde en bataille reste explicitement refusée, et la pause, les messages d'engagement, les retards de postes et l'alerte d'illumination ne satisfont pas encore exhaustivement le canon. Ne pas supprimer le moteur tactique existant : l'ancrer au registre et à l'horloge, puis faire vivre les armes et les acteurs même hors de la zone détaillée. Aucun nouveau catalogue ni changement de loi physique n'est adopté ici.

**Tri des PR.** 42 : tête déjà ancêtre de main (0 commit propre), aucune réimportation. 94 : candidate santé substantielle, CI intégrale verte sur `42e55f5` ; vérifier combinaison avec les changements natifs et les rapports médicaux avant fusion. 100 : ne reprendre que des lacunes démontrées du moteur/catalogue, pas les anciens choix Mistral déjà contredits par main. 7 : canal d'échange. 24 du noyau : revue indépendante, pas de copie entre dépôts. 62, 91, 95, 97, 98 : déjà intégrées.

## Premier ancrage spatial — contact réel désigné en vol solaire

Le lot suivant, sur le même contrôleur, traite l'ouverture volontaire d'un engagement contre **un seul contact du registre**, sans escorte combattante ni convoi. Avant la rupture éventuelle des escortes, `vaisseau/ancrage.py` capture l'identité, la position héliocentrique et l'élan dérivé de la route réelle. Le plan du calcul détaillé s'aligne sur les vecteurs relatifs, sans plafonner arbitrairement la distance à 60 000 km ou l'élan à 40 km/s. À chaque seconde simulée, la position et la vitesse du contact sont réécrites dans sa déviation existante du registre `societe.navires`. La carte exploite la piste publique du combat et masque le contact non aperçu ou projeté dans le futur ; aucune lecture de carte ne fait avancer le temps. La date de vol solaire conserve les secondes au retour au voyage. L'ancien système de retour progressif à la route est conservé après une courte dérive (60 s ou la moitié du temps restant si l'arrivée est proche) : approximation déclarée, pas un plan de transfert recalculé.

Test `tests.test_ancrage_combat` sur le vrai départ `parole`, sans substitution de vaisseau : identité et position conservées à moins d'un mètre, élan conservé à la précision du calcul, contact masqué si non aperçu, absence d'avancement en lecture, écriture de la nouvelle position par le temps, horloge continue à la sortie, état de route conservé à l'export/import. Le cas reproduit part d'un contact distant de 63 952,636 km (ancienne limite 60 000 km). **86 tests locaux réussis** (91,179 s) : ancrage, alentours, approches, carte, carte 3D, trafic, ondes et tirs reçus. Sur le lot desktop précédent (`10e0165`), la suite élargie de jeu, page, hybride, alentours, approches, branle-bas, tirs reçus et veille a également réussi **205 essais** (270,267 s), en plus des 25 tests ciblés Qt/raccord. Ces résultats ne sont pas un playtest intégral et ne s'additionnent pas en un nombre d'essais distincts.

**À étendre, sans recréer un second monde :** rencontres provoquées par les tiers, engagements multiples et escortes, géométrie non coplanaire, évolutions autonomes entre tiers, continuité de toutes les trajectoires et salves au-delà du détail local, sauvegarde pendant une bataille active, puis vérification de la chaîne d'alerte (détection, identification, ciblage, alerte, ordre de posture) sans confondre une entrée dans le calcul détaillé avec une observation. L'ancrage conserve une approximation plane du moteur historique ; il n'est pas le moteur orbital universel achevé. Les événements connus, décisions, rapports médicaux et autorisations doivent rester des projections de l'état accessible au personnage. Aucune fusion globale des PR ouvertes.
