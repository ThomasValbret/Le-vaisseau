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
