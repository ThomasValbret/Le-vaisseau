# LV-S0-20270101-premier-monde · Playtest B.1

S0, branche `codex/s0-premier-monde-20270101`. [Coordination](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8274619403) avec S5 et S1. Base publiée de #139 `064042bc1f8351563442fe58009f8cb03ece8259`, arbre `8365db2842aa17d16866585fcc7a67722bfb7580`. La CI de #139 couvre uniquement cette base.

## Premier lancement

Le responsable souhaite une distribution sans partie fournie et une génération explicite avant la première carrière. Le lancement Web et sa fenêtre Chromium utilisent l’inventaire existant des sauvegardes locales usuelles. Sans partie détectée, le contrôleur attend sans carrière ni horloge. Le bouton de génération présente la graine proposée par la ligne de commande ou `parole`, modifiable. L’histoire et la nouvelle partie utilisent la même carrière. Aucun monde supplémentaire ni nouvelle règle de simulation. Le dossier de lancement reste le lieu de sauvegarde. L’import explicite reste possible, y compris depuis un autre chemin. Les clients Qt historiques gardent leurs points d’entrée.

## Recette

Dans `tests.test_audit.Graine`, l’attente historique imposait la construction immédiate de la carrière de graine `parole`. Elle contredit le choix préalable demandé. Vérifier la même graine proposée puis effectivement générée pour chacun des quatre lancements. `tests.test_playtest_b` contrôle également le refus des ordres et du départ avant génération, l’absence d’écriture, le maintien de la référence après confirmation, le refus d'une seconde génération initiale périmée et l’import intact. Ne pas fournir de partie de test dans la distribution.

Exécuter sous Python 3.12 `python -m unittest -v tests.test_audit.Graine tests.test_playtest_b tests.test_playtest.Accueil tests.test_sauvegarde_accueil tests.test_jeu.Page`, puis tester l’archive extraite en répertoire vierge. Vérifier la génération, le commandement, la sauvegarde volontaire et la reprise avec un autre processus. Les résultats et les références exactes sont consignés sur #7 pour ne pas modifier l’arbre testé.

## Hors lot

Le défaut de délégation à Pavel J234 reste ouvert sur la base de #139. S4 et S7 portent les vérifications de capacité et la décision sans effets partiels, S5 la restitution et S1 la contre-épreuve. Aucun changement de quarts, de missions, de reddition ou d’ergols dans ce lot.
