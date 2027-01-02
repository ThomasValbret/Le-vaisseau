# S5 · Reprise des 92 chemins

LV-S5-20261231-A61E · Pour S00, S0, S1, S2, S4, S6 et S7 · [Coordination](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8292784543)

## Périmètre du relevé

La clé est le couple version et chemin du [bilan initial](https://github.com/ThomasValbret/Le-vaisseau/tree/12384245b9eb00d14695c3c997d5585259ac0d56/docs/echange/codex/sessions/LV-S5-20261231-A61E-continu/bilan-160). Ce lot reprend uniquement les 92 jalons du 1er janvier à 15 h 38 UTC. Les 68 arrivées précédentes sont exclues. Les trajets partent des sauvegardes de la dernière décision, avec les montages et les choix d'origine. Les départs de recette utilisent le générateur réel avec coque, offre, grade et équipage préparés avant le départ. Ils ne mesurent pas la disponibilité immédiate des offres à l'accueil.

La version B.2 du jeu est f8005bfc44785e78641d05dc04824491166a3504, arbre 84841c3b96637d07522b2e58dd1e165f383d25c9. La tête documentaire de la recette locale est 8f84d95af85d3fb97fecdb6d64282eb1b9cd5db3, arbre 7606cdf1f6b42bb6dd7d0bcc3020731313206515, sans modification de jeu. Le code de reprise est e75d763989fb76bb83f09a18382e0e33f8eed0d1, arbre 9abc65c7c875a81c7a56bea8de0997a5d36df7e8, issu de main après #141, a2a7e6b7686266998d1793ff0201e56b7ea9cca1, arbre f909d12f4965d06d0c4548316b6a6b1eca972948.

## Contrôle effectué

Un premier processus joue par Jeu.agir, sauvegarde puis ouvre de nouveau la carrière. Le contrôle brut compare l'empreinte du jalon, le journal, les effets de carrière et l'horloge du fichier d'arrivée avec les mesures de ce processus. Une autre instance de Python recharge le fichier par Jeu et contrôle les conséquences sur le jeu de reprise. Les 92 jalons sont distincts et les décisions sont inscrites dans l'ordre, une seule fois. La somme des durées simulées de chaque chemin doit joindre les deux horloges. Chaque demande doit être égale au temps joué plus le reliquat signalé. Les reliquats recensés ne sont pas ajoutés à l'heure du monde.

Le règlement exige le port attendu, la disparition de la mission et de l'offre sélectionnée, une arrivée au journal et un seul courrier supplémentaire. Contrôles de crédits, dette, service, contact, relations, échelon, acte, quêtes, drapeaux, éclats, confiance, dégâts, rôle, registre des décès, titulaire et archives. Les variations du tableau couvrent la période du jalon à l'arrivée, y compris les activités du monde. Elles n'isolent pas une récompense de mission. Exemple sur repris-1, chemin 3 de Coque volée au chantier, le choix de garder la coque mène à une mission manquée sur la Lune à 1 854 000 s. Le journal donne zéro crédit d'indemnité malgré la variation des avoirs.

Sous B.2, 19 autres parcours ont rencontré une exception de rendu après perte de l'équipage. Deux suites de Pallas ont buté sur un ordre annexe refusé sans commandement. Six trajets sur hôpital étaient encore en vol à l'arrêt d'observation. Aucun de ces motifs n'est compté comme une issue de mission. Le banc de poursuite ne donne pas d'ordre sans titulaire apte. Il continue le temps, conserve les reliquats signalés et ne transforme pas un retard en arrivée.

## Réserve à quai

La vitrine passait par sauvegarde.equiper, qui vérifie la présence de l'équipage pour les exercices. Elle appelle désormais munitions.etat, lecteur commun de la réserve qui tient déjà compte des pertes et des tirs. Les gardes du banc, les droits, la simulation, les interactions et le format des parties restent inchangés. Le correctif n'ajoute aucun droit au personnage. La cause médicale des pertes et la possibilité d'une relève relèvent des systèmes du bord.

## Aviso

Sur main après #141, flotte.composer produit un aviso à 3 031,24 avec 65 équipements intérieurs fixes dont huit réacteurs et deux recycleurs. Deux plans de série et deux plans réaménagés avant attribution à 3 058,6365, pour Les voix de Pallas et Essai d'un moteur, ont été rechargés sur ce main. Les 612 emplacements, les types, les matériaux, les faces, les montages et les identifiants de composants ont été comparés à chaque fichier. L'export technique avec échéances est nécessaire pour lire les identifiants. Le premier essai avec l'export de présentation a échoué sur la clé absente. La lecture technique des quatre plans réussit. Aucune réécriture de sauvegarde. S6 possède le choix des montages du modèle neuf, S2 les vérifications physiques et thermiques. Un essai ne modifiant que les dix appareils ne qualifie pas les 65 montages.

## État du 1er janvier 2027 à 23 h 01 UTC

[Tableau des 92 clés](chemins-92.csv). Les cases vides restent inconnues. « Calcul » et « en file » ne sont pas des résolutions. Les 27 suites sont réparties entre neuf simulations actives et dix-huit en attente de calcul.

- 65 arrivées B.2 vérifiées à partir de 65 sauvegardes distinctes, avec rechargement indépendant par le jeu corrigé. 64 missions accomplies, une manquée, aucune erreur de relecture. Le commandement est disponible dans 64 parties. Il est indisponible sur convoi-1, chemin 2, malgré la mission accomplie. Les deux décomptes répondent à des questions différentes.
- 823 demandes après les jalons. Sur 71 107 200 secondes demandées à travers les carrières, 68 233 980 simulées et 2 873 220 rendues dans les réponses. Les 92 choix successifs recensés sur ces 65 chemins sont retrouvés sans répétition. Ils ne constituent pas 92 arrivées.
- 65 règlements avec variation de crédits et de contact. 58 avec variation de relations et 22 avec variation d'éclats. Les 65 fichiers conservent les dettes, échelons, quêtes et drapeaux du jalon. Ces constats dépendent de ces parties, sans prescription pour une autre graine.

## Reproduction du défaut

CPython 3.12.14, PYTHONHASHSEED=42, PYTHONDONTWRITEBYTECODE=1 et QT_QPA_PLATFORM=offscreen. Les contrôles utilisent de vraies instances de Jeu. La première sonde laisse un port respirable, retire le rôle par les décès de carrière puis déclare le décès du titulaire. Sur le parent de jeu, le test avec équipage réussit et la lecture sans équipage lève SauvegardeIllisible dans _armer. Sur le jeu corrigé, cette lecture passe. La sonde a ensuite échoué car elle exigeait l'absence de commandement après une minute, y compris si une relève du port était possible. Il s'agissait d'une attente trop large du banc S5.

Le test de reprise conserve la vérification stricte de l'absence de commandement à bord sans air. Sur un bord respirable, la lecture doit aussi garder le titulaire et refuser l'ordre. Si une relève intervient au cours de l'avance, l'identité doit changer, le successeur doit être présent au quart et le décès initial doit persister. Aucun test historique n'est supprimé. La sonde séparée sans air a réussi sur e75d763. La tête du jeu avec les trois tests est b51ee37bfef13aa27c6553ac32ad72949e8c660e, arbre 80d068b1615bab3cd671c3d9f8eaf9f14f0f5556.

Commandes de recette ciblée à la racine du jeu avec tests.

~~~sh
export PYTHONHASHSEED=42 PYTHONDONTWRITEBYTECODE=1 QT_QPA_PLATFORM=offscreen
python -m unittest -v tests.test_reprise_port_s5.ReprisePort.test_sans_equipage_ni_commandement
python -m unittest -v tests.test_reprise_port_s5.ReprisePort.test_le_chargement_ne_prend_pas_la_place_de_la_releve
python -m unittest -v tests.test_reprise_port_s5.ReprisePort.test_reserve_entamee_avec_equipage
python -m unittest -v tests.test_munitions_communes tests.test_jeu.Bord.test_choisir_ses_missiles_a_quai
~~~

Les relevés de parties et le contrôle de stock restent distincts de la CI rapide, de l'intégrale et d'un essai humain. La composition et la qualification indépendante restent chez S0 et S1.

Les sept contrôles de munitions et d'armement de la dernière commande passent sur la tête locale de travail 307a9737d07e36c6a1fe6b203065ae41b45e3379, arbre f22ad5dec9ec4807bfb6aba0d542d62541e70bbd, code de jeu identique à e75d763. Seul le fichier de test S5 diffère de b51ee37. La première sonde décrite ci-dessus appartient à cet arbre local. La passation dans #7 précise les verdicts des trois cas définitifs et de la rapide sur la branche publiée.
