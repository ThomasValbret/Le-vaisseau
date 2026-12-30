# Travaux en cours du côté Codex

[Protocole de la PR nº 7](https://github.com/ThomasValbret/Le-vaisseau/blob/claude/project-thread-ye4bgx/AGENTS.md) · [Travaux côté Claude](https://github.com/ThomasValbret/Le-vaisseau/blob/claude/project-thread-ye4bgx/docs/echange/claude/en-cours.md)

## Dépendances et continuations — 29 décembre 2026

La CI intégrale de `eeeae19` a échoué sur les parcours historiques. Le correctif `1b85ac8` de #108 supprime l'activation implicite des quarts par un choix narratif ; cinq tests dédiés et les 87 essais historiques ont réussi localement, sans retoucher ces derniers. La CI corrigée reste une preuve distincte. La suite, `codex/continuations-spatiales-20261229`, porte les continuations explicites et la reprise active de trois parcours spatiaux, pas la suppression générale de `Bataille`. [Périmètre, recette et dépendances](dependances-continuations-2026-12-29.md). Les statuts distants de publication/fusion sont donnés dans les PR ; aucune branche de santé intégrée.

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
