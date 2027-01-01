# LV-SPATIAL-20261229-82aea8a3 — P2 · Pistes transmises entre tiers

Base `main@393aa9ca7c4d3b20e2ead865a57563beea3709c4`, arbre `26832ab8f3a7f5b564d0c14dba5cc2a9f94a2fb3`. Branche `codex/s2-liaisons-salves-tiers-82aea8a3`, commit de code et de tests `fdd0cd638399b079302c64a9ea40ec3554f7155e`, arbre `838ff671a662f78f4c5b5a9d48e5c810ca9bf404`. Le delta de `chantier/liaisons_salves.py` et `tests/test_liaisons_salves.py` reprend le prototype S2 `8859fa8d707c5211be955b3c4062b9cdaf37827e`. [Coordination S0/S3](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8269625704)

La salve guidée ou le contre-missile se rattache à la coque automatisée émettrice depuis les points d’inscription existants. Au pas mondial, l’émission exige une mesure plus récente issue du registre de pistes de ce voyage, une identité de coque concordante, l’automate et les transmissions en service ainsi qu’un bilan électrique suffisant dans le modèle abrégé. Le catalogue et les technologies de la coque fixent la portée radio. Le reçu attribue la mesure à l’identité persistante de la coque. L’onde reste enregistrée dans la fiche du projectile et suit les mêmes règles de propagation et de réception que les liaisons du bord. Une onde émise arrive même si sa coque d’origine disparaît après l’émission.

## Recette

CPython 3.12.14, PySide6 6.12.1, `QT_QPA_PLATFORM=offscreen` et `PYTHONHASHSEED=42`. Le témoin entre deux tiers échoue sur `393aa9ca` avec les nouvelles assertions, faute de fiche de liaison pour la salve tierce. Sur `fdd0cd6`, 34 tests réussissent sans échec ni cas ignoré.

```sh
QT_QPA_PLATFORM=offscreen PYTHONHASHSEED=42 python -m unittest -v \
  tests.test_liaisons_salves tests.test_interceptions_monde tests.test_impacts_monde
```

La salve a une coque automatisée pour origine et une autre coque tierce pour cible. Une piste du bord sur la même cible laisse sa liaison vide jusqu’à l’acquisition propre de l’émetteur. Les pannes de transmission, d’automate et d’énergie empêchent chacune l’émission. Le monde seul transmet et reçoit la mesure sur son pas. Une seconde exécution reprend l’onde sauvegardée après la destruction de l’émetteur et obtient la même piste, la même date et la même attribution.

Le commit `5d06d87e1a23fb6e9c616582d87be5668808e5a8`, arbre `c74c751504a5d36bcb568adb36a47e66cbf087ac`, ajoute le témoin d’un contre-missile lancé depuis une coque tierce automatisée par `interceptions.lancer()`. Le compte de sa batterie perd exactement une munition et celui du bord conserve sa valeur. Après sauvegarde, le contre reçoit la nouvelle piste de sa coque à la seconde attendue, et les stocks restent aux niveaux après lancement. La même commande de recette donne 35 réussites, zéro échec ou cas ignoré, sur cet arbre.

Ce lot délivre un transport d’observations déjà acquises. La veille tierce généralisée, les pupitres habités, la décision autonome de tirer et les missions de drones après perte de contact exigent toujours leurs propres raccords. Le modèle abrégé de la coque vérifie le bilan électrique et l’état des équipements. Les contraintes de câblage et de débit devront suivre un contrat de matériel opérationnel partagé lorsque ces états seront disponibles pour les tiers.
