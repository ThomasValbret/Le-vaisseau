# Inventaire du playtest

Unités fonctionnelles, pas fichiers. Le détail machine est dans `inventaire.json`.

Dénominateur de cet inventaire : **43 unités**. Les catalogues comptent 749 objets, 1 400 technologies et 71 tuiles. Leur chargement est vérifié. 432 objets ont une fiche physique. 68 identifiants d'objets et 87 identifiants de technologies apparaissent dans `chantier/` ou `vaisseau/`. Cela ne prouve pas que chaque fiche est jouée.

| ID | Nom | Domaine | Statut | Accessible où |
|---|---|---|---|---|
| CMD-01 | Identité et grade de carrière | commandement | INTÉGRÉ | page |
| CMD-02 | Postes et chaîne | commandement | INTÉGRÉ | bouton Postes |
| CMD-03 | Ordres, files, délégation | commandement | INTÉGRÉ | dossier |
| CMD-04 | Convocation et déplacement du capitaine | commandement | INTÉGRÉ | dossier et plan |
| CMD-05 | Sanctions, succession, mutinerie | commandement | PARTIELLEMENT INTÉGRÉ | moteur et décisions |
| CMD-06 | Promotion de grade | commandement | PARTIELLEMENT INTÉGRÉ | bouton Grade |
| VAI-01 | Plan, ponts, portes | vaisseau | INTÉGRÉ | page |
| VAI-02 | Énergie, air, chaleur, propulsion | vaisseau | INTÉGRÉ | bilan et vol |
| VAI-03 | Stocks et rangement ordinaire | vaisseau | INTÉGRÉ | Cale |
| VAI-04 | Rangements froids et spécialisés | vaisseau | PARTIELLEMENT INTÉGRÉ | scénario froid, pose |
| VAI-05 | Incendie et vide | vaisseau | INTÉGRÉ | scénarios |
| VAI-06 | Aménagement et chantier | vaisseau | PARTIELLEMENT INTÉGRÉ | Port, commandes |
| VAI-07 | Masse, volume, autonomie | vaisseau | INTÉGRÉ | état et départ |
| EQU-01 | Équipage, dossiers, quarts | équipage | INTÉGRÉ | page |
| EQU-02 | Repas et faim | équipage | INTÉGRÉ | quarts et page |
| EQU-03 | Besoins, repos, déchets | équipage | INTÉGRÉ | Équipage |
| EQU-04 | Infirmerie | équipage | INTÉGRÉ | Équipage et scénario médical |
| EQU-05 | Vie personnelle, études, implants, paies | équipage | PARTIELLEMENT INTÉGRÉ | moteur, peu d'écrans |
| NAV-01 | Carte, ports, plan de vol | navigation | INTÉGRÉ | Port et carte |
| NAV-02 | Recommandation de l'officier de navigation | navigation | INTÉGRÉ | Port |
| NAV-03 | Pesanteur, sangles, bottes | navigation | PARTIELLEMENT INTÉGRÉ | phase et commande |
| NAV-04 | Accélération et limite de l'IA | navigation | INTÉGRÉ | Port et Mission |
| TMP-01 | Pause, vitesses, voyage long | temps | INTÉGRÉ | page |
| INF-01 | Brouillard et dossiers | information | INTÉGRÉ | dossiers |
| INF-02 | Dépêches, nouvelles, fiabilité | information | PARTIELLEMENT INTÉGRÉ | Monde connu |
| IA-01 | Limite et conseil de l'IA de bord | ia | INTÉGRÉ | page |
| CBT-01 | Combat spatial | combat | INTÉGRÉ | scénario Combat, après une minute |
| CBT-02 | Abordage, sauvetage, assaut | combat | PARTIELLEMENT INTÉGRÉ | scènes et scénario |
| CBT-03 | Atelier des drones et armement | combat | INTÉGRÉ | Port |
| CAR-01 | Premier voyage, arrivée, bilan | carrière | INTÉGRÉ | page |
| CAR-02 | Continuation et missions suivantes | carrière | INTÉGRÉ | Port après arrivée |
| CAR-03 | Pavillon et allégeance | carrière | PARTIELLEMENT INTÉGRÉ | bouton Pavillon |
| MON-01 | Monde, organisations, politique | monde | PARTIELLEMENT INTÉGRÉ | Monde connu |
| MON-02 | Économie, marchés, ports | monde | PARTIELLEMENT INTÉGRÉ | commandes et port |
| OBJ-01 | Catalogue d'objets | objets | PARTIELLEMENT INTÉGRÉ | cale et catalogues |
| TEC-01 | Catalogue de technologies | technologies | PARTIELLEMENT INTÉGRÉ | boutons et port |
| SAU-01 | Sauvegarde et reprise | sauvegarde | INTÉGRÉ | page |
| ACC-01 | Accueil, graine, scénarios | interface | INTÉGRÉ | `--jouer` |
| SCN-01 | Scénarios d'essai du moteur | interface | PARTIELLEMENT INTÉGRÉ | accueil |
| BR-01 | Démo TypeScript | branche | BRANCHE NON INTÉGRÉE | nulle part |
| DOC-01 | Début sous-lieutenant sans officiers | commandement | DOCUMENTÉ MAIS NON IMPLÉMENTÉ | nulle part |
| DOC-02 | Écrans graphiques C-T28 | interface | DOCUMENTÉ MAIS NON IMPLÉMENTÉ | commandes à la place |
| DOC-03 | Nutriments, urgences et carences X-D21 | équipage | DOCUMENTÉ MAIS NON IMPLÉMENTÉ | nulle part |

Références examinées : `main` `2a096bb`, échange Claude `eafb550`, échange Codex `6fd8b50` (X-D21 ajoutée après `f84c510`), PR 22 `e73b296`, PR 24 `2eb5dd5`, repas `b9a5486`, froid `382f60a`.

Cet inventaire compte des unités fonctionnelles. Il ne prétend pas lister chaque classe, chaque fiche de catalogue ni chaque commande du terminal.
