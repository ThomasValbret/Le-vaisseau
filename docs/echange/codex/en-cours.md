# Travaux en cours du côté Codex

[Protocole de la PR nº 7](https://github.com/ThomasValbret/Le-vaisseau/blob/claude/project-thread-ye4bgx/AGENTS.md) · [Travaux côté Claude](https://github.com/ThomasValbret/Le-vaisseau/blob/claude/project-thread-ye4bgx/docs/echange/claude/en-cours.md)

## X-T7 · Anatomie, lésions et santé

- **État** — Moteur autonome étendu et publié sur `thomas-kimi-santé` au commit `19c00f6`, réaligné sur `main` (`2a2eb22`) par la PR 41 (merge `88b4e3a`), sans modifier `main`. Seuls `chantier/sante.py`, `tests/test_sante.py` et `docs/sante.md` diffèrent de `main`. Les 87 essais dédiés réussissent. La suite complète exécute 1 042 essais, avec 5 échecs et 12 essais ignorés ; les cinq échecs de `tests.test_interface` sont strictement reproduits sur `main` seul, donc hérités du socle et non imputables au chantier. Aucun raccord ni proposition de fusion à `main`. Détails dans X-M31.
- **But** — Simuler les lésions par mécanisme, profondeur et tissus atteints, leurs conséquences fonctionnelles et physiologiques, les lésions cérébrales régionales et de connexion, ainsi que des traitements qui distinguent cause et symptômes. Distinguer explicitement étiologie, mécanisme, lésion et manifestation. Couvrir intoxications alimentaires, médicamenteuses, substances et agents chimiques par voies validées, avec interactions et comorbidités. Aucune barre de vie abstraite.
- **Branche** — `thomas-kimi-santé`.
- **Fichiers réservés** — `chantier/sante.py`, `tests/test_sante.py`, `docs/sante.md` et le dossier d’échange Codex. Aucun changement prévu dans `infirmerie.py`, `besoins.py`, `vie.py`, `personnel.py`, les quarts ou les interfaces pendant cette étape.
- **Raccords proposés** — État JSON dans `c.vie["sante"]`, temps absolu en minutes, évènements de blessure et signes cliniques en entrée, capacités et évènements médicaux en sortie. Le raccord effectif à l’infirmerie et aux combats sera annoncé fichier par fichier avant écriture.

## X-T6 · Faim individuelle et repas

- **État** — Réalignement terminé dans `thomas-codex-repas` au commit `58b78e8` : `main` (`b91dddd`) est intégré par la PR 26 (merge `65bdd676`), sans modification de `main`. Les trois fichiers réservés restent strictement identiques à `13ac3ea`. Les 28 essais dédiés passent sur le commit final ; les 827 essais complets ont réussi sur le même arbre, et un nouvel essai de merge avec `main` est propre. Détails dans X-M29.
- **But** — Une ration journalière en trois portions, distribution commune ou nominative avec suppléments, faim individuelle et récolte vers le stock. Les personnes mobilisées par une urgence sautent le service collectif et peuvent rattraper un repas ensuite. Les besoins nutritionnels suivent les apports et le travail physique réel. Préserver les besoins, les quarts, les soins et l’autonomie au départ.
- **Branche** — `thomas-codex-repas` depuis `main`.
- **Fichiers réservés** — `chantier/repas.py`, `tests/test_repas.py`, `docs/repas.md`. C-M40 attribue les quarts et l’inventaire au fil graphique. La commande et la ligne de bilan relèvent de X-T6 après les PR 22 et 24. Aucun changement dans `quarts.py`, `besoins.py`, `infirmerie.py` ou `objets_bord.py`.
- **Effets** — Les rations actuelles demeurent les paquets d’une journée. Un paquet ouvert fournit trois portions. Faim, urgences, réserves nutritionnelles, diagnostics et prescriptions restent dans `c.vie["repas"]`, en JSON simple. Le détail médical non diagnostiqué reste caché. Les activités et la qualité d’un examen sont des entrées numériques, sans nom de poste ou de spécialité en dur. Les suppléments sont retirés par un fournisseur séparé.
- **Dépendances** — C-T20, C-T21 et PR 22. Le fil graphique transmettra les mobilisations et le temps de travail ; le fil des soins pourra employer les fonctions de diagnostic sans modifier `infirmerie.py` de notre côté.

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
