# Travaux en cours du côté Codex

[Protocole de la PR nº 7](https://github.com/ThomasValbret/Le-vaisseau/blob/claude/project-thread-ye4bgx/AGENTS.md) · [Travaux côté Claude](https://github.com/ThomasValbret/Le-vaisseau/blob/claude/project-thread-ye4bgx/docs/echange/claude/en-cours.md)

## Parité et inventaire — 29 décembre 2026

Référence actuelle : `main@3d2b552` inclut #107 ; les travaux d'interface et de raccordement sont dans la PR #108, branche `codex/interface-commandement-20261229`. Les mentions « local seulement » ci-dessous sont historiques, non l'état présent. La CI initiale #108 a échoué ; ne pas la déclarer verte sur la base de l'ancienne campagne ciblée. Le [rapport de parité](parite-carriere-2026-12-29.md) précise les correctifs, le registre systématique et les limites. Aucun changement de santé ni nouvelle autorité de combat ; pas de fusion avant validation de la tête corrigée.

## Interface et commandement — 29 décembre 2026

- **Mandat** — Poursuivre les deux premiers points hors santé (informations omniscientes, pouvoirs instantanés), clarifier les clients actifs et améliorer la lisibilité, sans inventer d'objets.
- **Référence** — `codex/interface-commandement-20261229`, branche locale fille exacte de `b672b6d` (PR #107). Pas de publication ni fusion distante effectuée dans cette séance ; connecteurs en lecture seule.
- **Livraison** — [Clients de référence](../../clients-graphiques.md) et [rapport de ce lot](interface-commandement-2026-12-29.md). Patch, bundle, sources et preuves dans le paquet remis au responsable.
- **Limites** — Combinaison santé non validée ; ancienne boucle de scène non supprimée ; aucun résultat de CI distante attribué à ce nouveau code.

## Capitaine situé — 29 décembre 2026

- **Mandat** — Corrections hors santé : interlocuteur situé, connaissances reçues, ordres transmis et exécutés dans le monde existant.
- **Branche** — `codex/capitaine-situe-20261229`, depuis `main@9cb346d`, sans fusion.
- **État** — Correctif et régressions locales écrits ; détails, validations et limites dans [le rapport du lot](capitaine-situe-2026-12-29.md). Statut de CI intégrale à distinguer du résultat local.
- **Raccord** — Mêmes quarts, même horloge, mêmes personnes, mêmes stocks. Pas de reprise du prototype ni d'une branche santé. Préserver les changements médicaux parallèles des fichiers partagés ; contrat de transmission précisé dans X-M30.

## X-T6 · Faim individuelle et repas

- **État** — Erratum et réglages de C-M42 publiés le 25/12 (`b9a5486`), quinze essais dédiés. Raccord en partie selon C-M40 et C-M41.
- **But** — Une ration journalière en trois portions, distribution commune ou nominative avec suppléments, faim individuelle et récolte vers le stock. Préserver les besoins, les quarts et l’autonomie au départ.
- **Branche** — `thomas-codex-repas` depuis `main`.
- **Fichiers réservés** — `chantier/repas.py`, `tests/test_repas.py`, `docs/repas.md`. C-M40 attribue les quarts et l’inventaire au fil graphique. La commande et la ligne de bilan relèvent de X-T6 après les PR 22 et 24.
- **Effets** — Les rations actuelles demeurent les paquets d’une journée. Un paquet ouvert fournit trois portions. Données de faim et de rationnement dans `c.vie["repas"]`.
- **Dépendances** — C-T20, C-T21 et PR 22.

## X-T5 · Vivarium, cuve cryogénique et coffre blindé

- **État** — Règles et essais publiés le 25/12 (`382f60a`). Raccord en attente des PR 22 et 24 et de la localisation des supports sur le plan. Essais de combinaison dans X-M20.
- **But** — Valider l’arrimage, les capacités et les conditions propres aux trois supports déjà au catalogue.
- **Branche** — `thomas-codex-froid`, à la suite de X-T4.
- **Fichiers réservés** — `chantier/rangements/`, `docs/rangements.md`, `tests/test_rangements_specialises.py`. Les fichiers partagés restent soumis au partage C-M35 à C-M37.
- **Dépendances** — C-M30 pour les dimensions. Les raccords dans le chantier et l’inventaire suivent les PR 22 et 24. Proposition dans X-M19 pour réutiliser les aménagements installables de la PR 24.

## X-T4 · Chaîne du froid et rangement en cas de panne

- **État** — Règles et essais publiés le 25/12 (`cb4f59c`). 92 essais ciblés sur la combinaison des branches. Raccord en attente des PR 22 et 24.
- **But** — Congélateur et armoire froide médicale posables, rangement par support et conservation après panne. Départager les rangements valides et vérifier les transferts existants.
- **Branche** — `thomas-codex-froid`, depuis `main` (`330e729`).
- **Fichiers réservés** — `chantier/rangements/`, `docs/rangements.md`, nouveau `tests/test_rangements_froids.py`. Raccord dans `_support()`, `_rangement()` et `peut_ranger()` de `chantier/objets_bord.py`. Deux fiches à ajouter dans `chantier/contenu.py`.
- **Effets** — Utilise le catalogue physique commun. Essai sur une copie de La Parole. L’inventaire du jeu garde sa structure actuelle.
- **Dépendances** — Raccord de l’inventaire après la PR 22, ajout des tuiles après la PR 24. Partage C-M35 et C-M36. `places()`, `libre()` et les gardes de `quarts.py` reviennent au fil graphique.

## X-T2 · Vie en apesanteur sur La Parole

- **État** — PR 17 en attente le 24/12 à 23 h 38 (Paris). Le choix des plans de vol relève de C-T14 dans la PR 15.
- **But** — Vol libre, manœuvres, appuis magnétiques, sièges à sangles, pression et conséquences de la faible pesanteur. Conserver les architectures par poussée et rotation comme pistes.
- **Branche** — `thomas-codex`.
- **Fichiers réservés** — `chantier/gravite.py`, `tests/test_gravite.py`, `docs/gravite.md` et dossier d’échange Codex. Les modifications de `chantier/vie.py` et les raccords dans `chantier/carriere.py` et `chantier/interface.py` sont terminés. Ces trois fichiers sont libres de notre côté.
- **Effets** — Données sous `c.vie["gravite"]`, sans changer le format des plans ni les autres modèles. Aucun nouveau plan de flotte.
- **Dépendances** — C-M20 confirme les essais avec les quarts. Après l’intégration de la PR 15 dans `main`, conserver les deux commandes et raccorder la pesanteur au plan de vol (C-M21). L’heure à la minute dépend aussi de C-T12.

## X-T8 · Santé intégrée et aptitudes

- **État** — lot de consolidation en brouillon, base main 83723a3. Les travaux santé X-T7 sont conservés. Voir [état et limites](../../sante-integration.md).
- **Branche** — thomas-codex-sante-integration.
- **Fichiers concernés** — santé, aptitudes, physiologie, quarts, repas, intendance, eau, infirmerie, campagne et essais dédiés. Aucun changement de construction ou de propulsion. Coordination requise avant fusion.
- **But** — conserver la santé comme autorité du corps, éviter doubles effets et rendre les capacités utiles à chaque tâche. Suite complète et playtest requis (C-D79).

- **Lot 7** — main 30cc91e intégré à la branche par commit de fusion 0358602 ; modifications Claude conservées. Corrections doses réelles, dépistage et suivi, cicatrisation continue, tests test_soins_integration. PR 94 toujours brouillon jusqu'à validation complète.

- **Lot 8** — corrections après CI intégrale 1995/2000, sans modifier les tests de Claude : doses, soin abstrait, ordre explicite, conséquences des privations, sommeil et contamination simultanée. PR 94 toujours brouillon ; validation du nouveau SHA nécessaire.

- **Lots 11–15** — main 39378bd intégré sans recouvrement, décompression analytique, âge initial, gestes accélérés, pharmacie spécialisée, procédures séquentielles, transmission par voies, rééducation ciblée, physiologie chronique et rayonnements. Commandes terminal pharmacie/rayonnement ajoutées dans interface.py après intégration du trafic de Claude. Tests dédiés test_sante_precision, test_sante_pharmacie, test_sante_transmission, test_sante_procedures, test_sante_longue_duree. PR 94 toujours brouillon ; 2012/2012 correspond au point de départ c3d114b, pas aux nouveaux lots. Voir docs/sante-integration.md.

- Santé lot 16 : fusion de main 61ec628 (approches/rencontres), retour au contrat historique des quarts accélérés et lavage agrégé sans modifier les envies ; scénario de récupération métabolique prolongé pour respecter la dette de sommeil. PR 94 toujours brouillon.

- Lots 17–19 : base 0da02c1 entièrement verte, calibration documentée, transport spectral réduit et ceintures scénarisées par éphemerides, humidité massique et retour condensat, pupitre Infirmerie natif et web. Tests supplémentaires sans modification des tests historiques ; CI intégrale et playtest requis. PR 94 toujours brouillon.

- Lot 21 : pupitres médicaux et terminal filtrés par connaissance du capitaine ; rapport explicite via médecin joignable, instantané daté et par identité, secret médical maintenu. Aucune modification des tests existants. Voir docs/sante-integration.md.

- Familles et VSS : demande du responsable d'utiliser thomas-codex-sante-integration (PR 94, pas main). Socle familles.py, protection_personnes.py ; état civil dépendants distinct des postes, grossesse, anatomie, apprentissage et filiation, ressources physiques, confidentialité. Essais test_familles et test_protection_personnes. Aucun changement dans le dossier Claude. Voir docs/sante-integration.md pour hypothèses et limites.

- Approfondissement reproduction et enfance (PR 94, branche thomas-codex-sante-integration uniquement) : endocrinologie.py, genetique.py, enfance.py ; gestations multiples/placentas, héritage/mutations, maturation, déplacements physiques et soins. Tests test_genetique_reproduction/test_enfance, aucun test historique retouché. Calibration et limites : docs/sante-integration.md. CI et playtest à distinguer.

- Validation temporelle : même branche, aucune horloge reproductive/pédiatrique ajoutée. Raccord absolu à INT.minute, reliquat de secondes de combat dans les quarts existants, minuit commun même à une étape sans voyage, échéance de naissance exacte au rattrapage, retard continu sans saut de jours. Essais test_horloge_familles. Exclusion des dépendants du roster de combat ; pas de modification des travaux Claude ni des anciens tests. Voir docs/sante-integration.md.

- Complément d’audit : récupération des drones après combat raccordée à la même horloge. Suppression de la lecture implicite du temps maternel dans actualiser_travail. Deux préparations d’essais historiques mises en conformité avec le calendrier, assertions préservées. Comparaison accélérée/enfant, rappel drones, naissance non anticipée. Signaler à Claude la modification de combat3d.py, aucun moteur orbital créé.

- Rectification de périmètre (28/12, décision du responsable) : PR 94 strictement santé. La PR 102 @0bcc0553 porte l’horloge mondiale et le combat/route/rappel ; sa CI 52339849133 est en échec. Retrait sélectif des changements généraux de 46678ad/15b86e2 ; conservation des raccords médicaux, naissance exacte, échéances, filtre des dépendants. Les trois nouveaux essais hors périmètre sont retirés de la suite santé ; les essais historiques restent. Ne pas importer 102 ici ; raccord au pas commun à coordonner avec son agent avant fusion.
