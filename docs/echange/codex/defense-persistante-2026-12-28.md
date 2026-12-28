# Défense persistante — 28 décembre 2026

## Mandat et base

Application de X-D31 à X-D34 : les objets existent dans le monde, avec une seule date de simulation ; les fonctions du calcul tactique ne sont pas un registre concurrent. La PR 105 est fusionnée dans `main` (`c508053210e245d94a2e30db60aa4da6b7304cdf`). Le travail local repart de sa tête `39c25928d40f4047873b2d1c6b880540aaaaa630`, arbre `fb486b49786956e33b71e7d7c39474075eb6f548`, identique au contenu fusionné. Branche : `codex/defense-persistante-20261228`.

## Implémentation

`chantier/interceptions.py` réalise, inscrit et avance chaque contre-missile dans la collection spatiale existante. Il hérite de la position et de la vitesse SI du lanceur réel, conserve son identité, sa dernière piste, son orientation, sa réserve finie, sa date d'échantillonnage et son échéance d'autonomie. Le débit est fait immédiatement sur les munitions du propriétaire : carrière pour notre bord, coque persistante pour un tiers. Une nouvelle représentation de cette coque ne recharge pas son magasin. Un ordre invalide est refusé avant naissance et débit.

La propulsion réutilise la même fonction de poussée par étages que les salves. Le programme vise la dernière piste reçue, jamais la position réelle consultée à chaque seconde. Le registre ne consulte le vrai mouvement de la cible qu'au test de contact par segment relatif. Il n'y a pas d'heure de succès calculée au lancement. L'effet éventuel est inscrit une fois ; répéter l'appel dans le même pas ne consomme ni ne touche deux fois. Une cible disparue ne transmet pas cette connaissance à l'intercepteur. Extinction et destruction laissent un objet balistique enregistré, non un objet disparu.

`vaisseau/contres_registre.py` est une sélection sans état physique propre. Les décisions de tir existantes, les opérateurs, cadences, réserves conservées et défenses rapprochées restent en place. Lorsque tous les participants sont ancrés à de vrais voyages, `Combat3D` n'utilise plus la liste d'impacts antimissiles datés de `Bataille`. Le pas mondial traite aussi les contre-missiles sans solveur tactique ; les échantillons de début de pas sont temporaires. Le solveur peut signaler un contact avant de résoudre le passage d'une salve au bord ; la date unique empêche ensuite de le rejouer. Le nombre de contre-missiles affiché pour notre tir ne révèle pas les lancements privés d'un autre vaisseau.

Fichiers : `chantier/interceptions.py`, `registre_spatial.py`, `salves.py`, `objets/munitions.py`, `vaisseau/contres_registre.py`, `combat3d.py`, `espace.py`, `rencontres.py`. Aucun changement des postes de combat, de leurs exceptions ou du système de santé.

## Hypothèses et limites explicites

- **Contenu provisoire, pas nouvelle règle canonique :** le stock historique générique d'antimissiles est représenté par la recette courte Aiguille déjà présente au catalogue. Masse, poussée, réserve, dimensions, temps de retournement et autonomie viennent de cette recette, figée au lancement. Ce choix remplace l'impulsion instantanée historique ; il doit être revu si un catalogue de contre-missiles distinct est adopté. Il n'y a pas de nouvelle recherche physique ou mesure d'équilibrage dans ce lot.
- Les engagements mixtes, non ancrés et les bancs autonomes gardent la défense historique. La migration n'est donc pas annoncée universelle. Les tirs de route, les autres armes, les drones et les décisions autonomes des tiers hors sélection restent des chantiers séparés.
- Le modèle tactique sait qu'une salve a été vue mais n'expose pas encore une piste instrumentale distincte et bruitée pour elle. L'adaptateur transmet donc sa position/vitesse exacte au lancement ; ensuite aucune mise à jour omnisciente n'est faite. Les nouvelles observations peuvent être transmises par `renseigner`, sans que cette transmission soit encore raccordée aux liaisons et délais lumineux. Pas de nouveau chercheur autonome réellement simulé ni de brouillage local de celui-ci.
- La collision réduit la salve à son centre et le contre à l'enveloppe de son corps. La neutralisation garde une efficacité probabiliste et une discrimination des échos ; elle n'est pas une simulation de fragmentation. La cible reste agrégée, les débris ne sont pas distribués individuellement. Les événements simultanés sont résolus au pas d'une seconde, sans tri exact de tous les contacts subsecondes.
- Les objets actifs exigent un pas d'une seconde, y compris si leur cible n'existe plus. Une batterie de plusieurs jours peut donc coûter cher en temps de calcul : pas de suppression artificielle pour l'optimiser. L'extinction permet la lecture balistique paresseuse. L'énergie de rotation, la signature et l'entretien ne sont pas finement simulés ici.
- Les stocks avant lancement restent agrégés ; l'ascendance de fabrication de chaque munition n'est pas ajoutée. La sauvegarde du registre en vol fonctionne, pas la sauvegarde intégrale du calcul de bataille actif.

## Validation

`python -m unittest -v tests.test_interceptions_monde` : **14 tests réussis, 18,805 s**, Python 3.13.5. Cas : naissance et vitesse héritée, validations avant débit, contact réel, piste périmée sans impact fictif, pas unique, campagne accélérée équivalente, persistance après extinction, disparition de cible, mise à jour de piste sans déplacement, rotation bornée, reprise sans bataille, magasin vidé par un autre système, magasins distincts des coques et reprise dans un autre processus sans recette en mémoire.

Compilation Python et `git diff --check` réussis. Une campagne élargie finale est lancée sur 25 modules, dans trois processus séparés ; ses résultats restent à compléter avant toute affirmation de réussite globale. Aucun test historique n'a été affaibli ou supprimé. La CI intégrale et Qt du nouvel arbre seront requises avant fusion ; aucun playtest graphique humain n'est revendiqué.
