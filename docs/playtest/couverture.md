# Couverture du playtest

Dénominateur : **43 unités** de `inventaire.json`. Ce n'est pas un pourcentage de fichiers, de classes ou d'objets.

| ID | Fonctionnalité | Source | État initial | État final | Accessible où | Effet réel | Test | Résultat | Limitation | Preuve |
|---|---|---|---|---|---|---|---|---|---|---|
| CMD-01 | Grade de carrière | main | grade personnel affiché | INTÉGRÉ | page | Capitaine de liaison | navigateur | vu | C-D87 non porté | recheck-02 |
| CMD-02 | Postes | main | commande | INTÉGRÉ | bouton | tableau des postes | navigateur | vu | colonnes à faire défiler | recheck-08 |
| CMD-03 | Ordres | main | intégré | INTÉGRÉ | dossier | files d'ordres | tests | OK | — | unittest |
| CMD-04 | Convocation | main | intégré | INTÉGRÉ | dossier | appel et déplacement | page | présent | non rejoué dans ce passage | code |
| CMD-05 | Mutinerie, succession | main | moteur | PARTIELLEMENT INTÉGRÉ | décisions | moteur | tests existants | non rejoué ici | pas de scénario dédié | tests |
| CMD-06 | Promotion | main | commande | PARTIELLEMENT INTÉGRÉ | bouton Grade | conditions réelles | navigateur | vu | achat non tenté | navigateur |
| VAI-01 | Plan | main | intégré | INTÉGRÉ | page | tuiles | navigateur | vu | — | captures |
| VAI-02 | Réseaux | main | intégré | INTÉGRÉ | état | bilan | commande | OK | — | etat |
| VAI-03 | Stocks | main | intégré | INTÉGRÉ | Cale | piles | page | présent | — | page |
| VAI-04 | Froid | Codex | règles | PARTIELLEMENT INTÉGRÉ | scénario | refus et conservation | test | OK | absent au départ | test |
| VAI-05 | Feu et vide | main | intégré | INTÉGRÉ | scénario | feu en cuisine | navigateur | vu | extinction non rejouée | recheck-05 |
| VAI-06 | Chantier | main | partiel | PARTIELLEMENT INTÉGRÉ | Port | aménagements | page | présent | chantier complet à part | page |
| VAI-07 | Autonomie | main | intégré | INTÉGRÉ | état | vivres et masse | commande | OK | — | etat |
| EQU-01 | Quarts | main | intégré | INTÉGRÉ | page | activités | navigateur | vu | — | captures |
| EQU-02 | Repas | Codex | module | INTÉGRÉ | page | rations | tests | OK | — | test_playtest |
| EQU-03 | Besoins | PR 22 | intégré | INTÉGRÉ | Équipage | manques | page | présent | — | page |
| EQU-04 | Infirmerie | main | intégré | INTÉGRÉ | Équipage | Maud au lit | navigateur | vu | le pion marche ensuite vers le lit | scenario-02 |
| EQU-05 | Vie personnelle | main | moteur | PARTIELLEMENT INTÉGRÉ | commandes | états | tests | existants | peu d'écrans | tests |
| NAV-01 | Vol | PR 22 | branche | INTÉGRÉ | Port | longue dérive | navigateur | OK | — | port |
| NAV-02 | Recommandation | X-D19 | absent | INTÉGRÉ | Port | Solène recommande 2 jours | navigateur | OK | le pilote garde 4 jours | port |
| NAV-03 | Pesanteur | Codex | branche | PARTIELLEMENT INTÉGRÉ | page | phase | tests | OK | détail local | unittest |
| NAV-04 | Accélération | PR 22 | intégré | INTÉGRÉ | Port | limite IA | navigateur | vu | — | port |
| TMP-01 | Temps | main | intégré | INTÉGRÉ | page | 4 jours | navigateur | OK | — | arrivée |
| INF-01 | Dossiers | main | intégré | INTÉGRÉ | page | sans secrets | code | relu | — | jeu.py |
| INF-02 | Dépêches | main | commande | PARTIELLEMENT INTÉGRÉ | Monde connu | texte lu | navigateur | vu | garant encore en commande | navigateur |
| IA-01 | IA | main | intégré | INTÉGRÉ | page | limite | navigateur | vu | — | port |
| CBT-01 | Combat | main | intégré | INTÉGRÉ | scénario | chasseur, pupitres | navigateur | OK | hors premier voyage ; combat non joué jusqu'au bout | scenario-03 |
| CBT-02 | Abordage | main | intégré | PARTIELLEMENT INTÉGRÉ | scénario | corsaire | tests | existants | assaut non scénarisé | tests |
| CBT-03 | Drones | main | intégré | INTÉGRÉ | Port | atelier | page | présent | — | page |
| CAR-01 | Arrivée | main | intégré | INTÉGRÉ | page | Lune, bilan | navigateur | OK | — | bilan |
| CAR-02 | Suite | main | intégré | INTÉGRÉ | scénario suite | La passagère | navigateur | OK | — | suite |
| CAR-03 | Pavillon | main | commande | PARTIELLEMENT INTÉGRÉ | bouton | statut ONU | navigateur | vu | ralliement en commande | navigateur |
| MON-01 | Monde | main | commande | PARTIELLEMENT INTÉGRÉ | Monde connu | faits lus | navigateur | vu | pas de fiches cliquables | navigateur |
| MON-02 | Économie | main | commande | PARTIELLEMENT INTÉGRÉ | commandes | port | commande | OK | peu de boutons | commande |
| OBJ-01 | Objets | main | catalogue | PARTIELLEMENT INTÉGRÉ | cale | familles de bord | comptage | 749 | 68 ids cités | comptage |
| TEC-01 | Technologies | main | catalogue | PARTIELLEMENT INTÉGRÉ | bouton | pistes | comptage | 1400 | 87 ids cités | comptage |
| SAU-01 | Sauvegarde | main | intégré | INTÉGRÉ | page | reprise Lune | navigateur | OK | — | reprendre |
| ACC-01 | Accueil | playtest | absent | INTÉGRÉ | `--jouer` | nouvelle, reprise, accueil | navigateur | OK | — | accueil |
| SCN-01 | Scénarios | playtest | absent | PARTIELLEMENT INTÉGRÉ | accueil | 12 essais | navigateur | partiel | liste du mandat incomplète | accueil |
| BR-01 | TypeScript | branche | non fusionné | BRANCHE NON INTÉGRÉE | nulle part | aucun | non | — | lien non décidé | — |
| DOC-01 | Sous-lieutenant | C-D87 | documenté | DOCUMENTÉ MAIS NON IMPLÉMENTÉ | nulle part | aucun | non | — | arbitrage A2 | — |
| DOC-02 | Écrans C-T28 | C-M43 | réservé | DOCUMENTÉ MAIS NON IMPLÉMENTÉ | commandes | lectures | non | — | travail réservé | C-M43 |
| DOC-03 | Nutriments X-D21 | Codex 6fd8b50 | décision nouvelle | DOCUMENTÉ MAIS NON IMPLÉMENTÉ | nulle part | aucun | lecture | pas de code | repas actuels seulement | decisions.md |

## Synthèse par domaine

| Domaine | Unités | INTÉGRÉ | PARTIELLEMENT INTÉGRÉ | Autre |
|---|---:|---:|---:|---:|
| commandement | 7 | 4 | 2 | 1 documenté |
| vaisseau | 7 | 5 | 2 | 0 |
| équipage | 6 | 4 | 1 | 1 documenté |
| navigation | 4 | 3 | 1 | 0 |
| temps | 1 | 1 | 0 | 0 |
| information | 2 | 1 | 1 | 0 |
| ia | 1 | 1 | 0 | 0 |
| combat | 3 | 2 | 1 | 0 |
| carrière | 3 | 2 | 1 | 0 |
| monde | 2 | 0 | 2 | 0 |
| objets | 1 | 0 | 1 | 0 |
| technologies | 1 | 0 | 1 | 0 |
| sauvegarde | 1 | 1 | 0 | 0 |
| interface | 3 | 1 | 1 | 1 documenté |
| branche | 1 | 0 | 0 | 1 non intégrée |

Total : 25 INTÉGRÉ, 14 PARTIELLEMENT INTÉGRÉ, 3 DOCUMENTÉ MAIS NON IMPLÉMENTÉ, 1 BRANCHE NON INTÉGRÉE. Somme 43.

Provenance : `main` pour le moteur de carrière ; PR 22 et 24 pour le vol et les aménagements ; Codex pour repas, froid et pesanteur ; playtest pour les raccords, l'accueil, le bilan et la recommandation de navigation.
