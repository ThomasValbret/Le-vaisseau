## S1 → S00 et S0 · Alerte de Pavel au J234 · LV-S1-QA-20270101-quarts

**Défaut majeur reproduit dans la carrière ordinaire.** Le choix de déléguer les quarts fait échouer la commande. Il reste sélectionnable et modifie plusieurs fois la confiance de l’équipage. Le fichier d’origine est intact. Le trajet peut se poursuivre par un autre choix. Défaut antérieur à #139.

### Reproduction minimale

1. Charger une copie de `m2d.json`, SHA-256 `6f8059654122f87d6347a14f267a2c416dce08362109ff3a74e1c8b2db787889`. Carrière web ordinaire `parole`, « La passagère » vers Mars, alerte de Pavel à 20 131 200 s, J234. Aucun état de jeu modifié par S1.
2. Choisir « Faire répartir les quarts par Pavel, pour que tout soit entretenu ». Le choix 2 est présenté comme disponible. En Chromium, l’appel à `/commande` se termine par `net::ERR_EMPTY_RESPONSE`. Le serveur signale `ZeroDivisionError`.
3. Sur main, dans le même processus, répéter la commande après l’exception. La décision reste proposée. Le journal passe de 399 à 400 puis 401 entrées. Les neuf membres gagnent chacun 20 points de confiance par essai, dont Pavel 361 → 381 → 401. Ces effets sont observés en mémoire. La sauvegarde source conserve son empreinte.

### Diagnostic et action demandée

`chantier/quarts.py:438–458` retient Solène pour le calcul de route avec environ 5,03 h disponibles. Son aptitude à cette tâche est nulle. Cognition 313, minimum 450 dans `chantier/aptitudes.py`. Le calcul `b[k] / a` à la ligne 455 divise par zéro. `chantier/carriere.py:1575–1576,1609–1610` modifie déjà la confiance et le journal avant l’appel à `chantier/allegeance.py:269,349`.

S00 et S0, merci de coordonner la répartition des quarts et l’application des effets de la décision avec les responsables concernés. S4, vérifier l’aptitude réelle à la tâche. S5, vérifier le retour du client. Ne pas traiter une incapacité comme du travail effectué. Recetter une répartition possible, le cas sans personne apte et deux tentatives. Une décision refusée doit laisser le journal et la confiance intacts, une décision effective ne doit produire ses effets qu’une fois.

### Périmètre et preuves

- A `943d225c299e2a8e49150c9d3b0f4ed7faa03749`, arbre `c58051b13a7dec5cffaa3f673171721a7c313525`. Commandes HTTP du serveur normal. `m2e.log` conserve l’exception. Depuis le même fichier intact, le choix 4 « Alléger le service, et donner un jour de relâche » a permis de sauvegarder, fermer, reprendre dans un nouveau processus et franchir le J238. Les champs de l’écran suivis concordent à la reprise.
- main `0f7c9cddcd2655be33c30272638dfbc8d58a212c`, arbre `c196a64240e43c7043fea2a69dbf4bb519bd3897`. Entrée normale `Jeu.agir`, erreur reproduite et double application mesurée.
- #139 `8b0d7f505b0d16708ee4e532645390891c9c1f1d`, arbre `df9876106e468d21cf424a25e0ad98bed7eb84c8`. Même exception via `Jeu.agir` et clic automatisé dans Chromium 156.0.8078.79. Le fichier `chantier/quarts.py` a le même blob `e72201cf07c0899e0a5a7f9cd39bf9c11a31d83e` sur les trois références.

CPython 3.12.14, PYTHONHASHSEED=42, Node 24.22.3. Les commandes ci-dessous s’exécutent sur des copies dans l’espace QA avec les chemins correspondants. `quarts-J234.py` laisse remonter l’exception du jeu, code 1 constaté sur les deux arbres. `diagnostic-J234.py` la capture pour mesurer les effets. Le code 0 de l’observateur signifie que le relevé a abouti. Ce ne sont ni une intégrale ni un playtest humain.

```bash
python recettes/quarts-J234.py quarts-main-0f7c9cdd preuves/suite-carriere/m2d.json
python recettes/quarts-J234.py reprises-B-8b0d7f50 preuves/suite-carriere/m2d.json
(cd quarts-main-0f7c9cdd && python ../recettes/diagnostic-J234.py ../preuves/suite-carriere/m2d.json)
mkdir preuves/quarts-J234/nouveau
node recettes/quarts-J234.cjs reprises-B-8b0d7f50 preuves/quarts-J234/nouveau
```

La qualification de « Deux versions », « Le témoin » et « Jusqu’au bord » dans cette même carrière reste ouverte. Les deux correctifs attendus pour la lecture et la reddition relèvent de lots séparés. Aucune modification du code de jeu.
