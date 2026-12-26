# Matrice de protection

Les systèmes hors simulation matérielle restent leurs propres fournisseurs. Une famille facultative du noyau n'autorise pas à les couper.

| Domaine | Fournisseur actuel | À préserver | Ce chantier peut |
|---|---|---|---|
| Accueil et narration | `vaisseau`, carrière | prologue, prise de commandement, missions | rien changer au lancement |
| Carrière | `Carriere` | grades, crédits, contrats, succession | lire masses et stocks |
| Commandement | `commandement`, `quarts` | ordres, délégation, rapports | traduire une intention en travail admissible |
| Personnages | `personnes`, `personnel` | identités, compétences, histoire | expositions physiques datées |
| Relations | `relations` | confiance, loyauté, réactions | fournir des traces, pas une baisse automatique de moral |
| Information | dossiers, caméras, vue | perception, secrets, dernière connaissance | distinguer fait et rapport |
| Monde | `societe`, `histoire` | économie, politique, missions dynamiques | prélever la matière réellement achetée |
| Technologies | `savoir`, `technologies` | recherche, accès, effets | lire les définitions, appliquer une fois |
| Santé | `chantier/sante.py` | anatomie, soins, décès, confidentialité | transmettre atmosphère, chaleur, impacts |
| Vie à bord | `repas`, `besoins`, rangements | nutrition, froid, entretien | ne pas dupliquer la consommation des repas |
| Choix moraux | `fautes`, `occasions` | témoins, conséquences différées | traces techniques d'enquête |
| Combat et drones | `Combat3D`, `vie["drones"]` | appareils persistants, clôture unique | mêmes fiches, mêmes stocks |
| Persistance | `Carriere.exporter` | reprise, événements en attente | manifeste et réseaux, sans partie neuve silencieuse |

Le lancement normal reste `python3 -m vaisseau`.
