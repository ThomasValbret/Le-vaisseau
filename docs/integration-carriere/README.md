# Intégration de carrière : registre et recette

Ce dossier suit **ce qui existe, où cela se raccorde et ce qui reste à faire**. Il n'est ni un catalogue accessible au capitaine, ni une annonce selon laquelle tout serait livré.

## Priorité aux dépendances — 29 décembre

Le graphe `dependances` du registre distingue les continuations spatiales testées des extractions encore ouvertes. [Rapport et critères](../echange/codex/dependances-continuations-2026-12-29.md). La reprise active ne signifie pas que le solveur historique a disparu. Le registre généré conserve les limites de chaque nœud et ses fournisseurs ; les histoires de réserve et propositions de catalogue ne changent pas de statut par la seule résolution d'une dépendance.

## Sources et portée

Référence de départ : PR #108, `6d2754a81a911fd82485fd5e0ad170f4367d22d1`, après fusion de #107 dans `main@3d2b552`. Les documents `docs/a-faire/02` à `05` sont historiques : une demande ancienne n'est pas la preuve que sa fonctionnalité manque encore. Leurs entrées sont relevées avec ligne et section, puis rapprochées des fournisseurs actuels. Les descriptions de propositions ne changent pas les règles adoptées.

- [Registre maintenu](registre.json) : fonctionnalités, limites, fournisseurs, tests et correspondances des technologies prévues.
- [Inventaire généré](inventaire.md) : toutes les entrées du périmètre annoncé, y compris les histoires et la réserve.
- [Proposition PR100 recensée](propositions-100.json). Le diff historique de `d048d8e` à `Game-generation/Le-vaisseau@32de8335056123f443c8ed1ff4dffc4af5f81897` contient 56 ajouts technologiques, 168 ajouts d'objets et 38 modifications d'objets. Les 26 autres écarts du premier relevé proviennent du commit `9096f3f` du dépôt actif. La [note de provenance](../echange/codex/s6-provenance-pr100-2026-12-31.md) conserve leurs identifiants et la vérification des deux comparaisons.
- [Clients graphiques](../clients-graphiques.md) : une branche d'intégration et trois clients, pas trois carrières.
- [Rapport de correction et de parité](../echange/codex/parite-carriere-2026-12-29.md) : preuves, décisions d'implémentation et limites.

## Ce que les statuts signifient

`catalogue_present` signifie chargé par le catalogue, **pas** entièrement simulé dans tous les cas. `code_present_raccord_lu` atteste la présence et les appels relus, **pas** un parcours humain. `raccord_teste` désigne des tests ciblés, non une validation exhaustive. `reserve_a_rapprocher` et `historique_a_rapprocher` ne concluent ni à l'absence ni à l'achèvement dans le code courant.

Les propositions externes sont suivies individuellement. `repris_adapte_teste` est réservé aux cinq entrées de ce lot (une technologie, quatre objets). Les entrées `a_reconcilier_non_livre`, `ecart_historique_a_reconcilier` et `incompatible_tel_quel` ne doivent pas apparaître comme des fonctionnalités acquises. Une catégorie existante n'est pas une preuve de lecteur, de disponibilité locale, de stock, de consommation ni d'effet physique.

## Histoires

Le corpus exécuté recense cinq missions écrites, les histoires, situations et demandes de `passes.py`, les modèles d'occasions et les deux affaires de quarts de `vie.py`. La réserve conserve notamment **24 événements à bord et 22 missions proposées**. Leur répétition dans cet inventaire ne les transforme pas en scénarios jouables.

Les choix « séparer » et « réunir » des affaires de quarts passent désormais par `Carriere.choisir → vie.appliquer_quarts → quarts.horaire`. Le texte annonce une consigne, pas sa réception déjà accomplie. Les obligations de poste restent indépendantes du nouvel horaire. La taupe, les missiles périmés et les comptes de pharmacie du prototype TypeScript restent des portages à étudier, pas du code importé. Les mensonges, preuves et conséquences futurs devront employer les personnes, objets et événements existants.

## Technologies et acquisition

Les douze idées technologiques de la réserve sont rapprochées des nœuds déjà nommés. Leurs revers narratifs ne sont pas déclarés livrés. `traitement_signal_avance` rejoint l'arbre **Capteurs** ; les deux détecteurs, le blindage céramique et le missile éclair rejoignent leurs catalogues spécialisés. Les lecteurs, lieux et connaissances existants contrôlent leur disponibilité ; la fabrication testée paie un drone réel et conserve son identité en sauvegarde. Aucun objet n'est offert au départ.

Le budget des 301 améliorations génériques historiques est conservé indépendamment des ajouts nommés. Les 1 400 identifiants du point de référence ne sont plus amputés lors d'un ajout. Un test de sous-ensemble protège ces identifiants sans interdire de futurs ajouts. Les titres des arbres sont pris sur leur premier en-tête, pas remplacés par un commentaire de fin de fichier.

## Mise à jour systématique

Pour chaque apport, mettre à jour le registre : source/provenance, état, fournisseur de carrière, droits de connaissance du capitaine, acquisition/consommation, sauvegarde, tests et limites. Réutiliser un nœud ou une catégorie s'ils existent. Ne pas créer un « équipement de combat » parallèle à son objet matériel. Une nouvelle règle physique, politique ou médicale ne se déduit pas d'un nom de catalogue.

```sh
python -m outils.inventaire_carriere --markdown docs/integration-carriere/inventaire.md
python -m outils.inventaire_carriere --json /tmp/inventaire-carriere.json
python -m unittest tests.test_inventaire_carriere tests.test_parite_carriere
QT_QPA_PLATFORM=offscreen python -m unittest tests.test_parite_carriere_qt
```

Le JSON développé contient chaque technologie et ses prérequis, chaque objet et sa catégorie, les associations, les sources et les histoires. Il est produit à la demande : pas de deuxième base de contenu à synchroniser. L'outil ne construit pas de partie et n'est jamais importé par les clients joueurs.
