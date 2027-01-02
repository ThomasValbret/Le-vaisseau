# Des catalogues aux usages matériels

LV-S6-20261231-83b925a1 · 1er janvier 2027 · inventaire sur `codex/s6-industrie-83b925a1`. Cette photographie ne fixe aucun maximum. Les colonnes « absent » portent sur l'identifiant au catalogue. Un comportement équivalent peut exister ailleurs.

| Point de comparaison | Commit | Arbre | Objets | Technologies spécifiques |
|---|---|---|---:|---:|
| Ancêtre de la contribution Vibe | `d048d8e5d229e76ac377e256bdafef28d8880aca` | `4144e01147bef7089c6ceafc3cca0092b0e3a22a` | 794 | 1 085 |
| [#100](https://github.com/ThomasValbret/Le-vaisseau/pull/100), même tête que la #1 historique | `32de8335056123f443c8ed1ff4dffc4af5f81897` | `c08b4cda947c42d81ea32d0a26e3525bce4c3c0b` | 962 | 1 141 |
| main après #141 | `a2a7e6b7686266998d1793ff0201e56b7ea9cca1` | `f909d12f4965d06d0c4548316b6a6b1eca972948` | 824 | 1 100 |
| [M1](../LV-S6-20270101-industrie.md) | `e0cf2f5f27fa0d64b322e482ee4455e30df53602` | `7070f245d667475cafba9dd47218ea850ce2ae43` | 827 | 1 102 |

- [Les 15 familles d'objets](familles.tsv) se lisent par `objets.catalogue`. `objets.physique.physique` renvoie une fiche pour 506 identifiants dont 272 explicites et 234 déduites. Les 575 clés de FICHES comprennent aussi des marchandises et des matériaux. Une salle, un métier ou une tuile avec son propre modèle peut légitimement ne pas avoir de fiche de rangement.
- [Les domaines technologiques](domaines.tsv) incluent les 572 entrées générées de #136. Les 1 674 identifiants du lot ne sont pas tous connus, diffusés ou réalisables dans une partie donnée. [Filières et conditions OW-009](../../s6-extensibilite-2027-01-01.md) restent à arbitrer. Une piste échouée, une incompatibilité physique, une décision de financement, un interdit et un savoir absent demandent des preuves différentes.
- [Les 224 apports par identifiant de #100](apports-100.tsv) détaillent 168 objets et 56 technologies. 164 et 55 respectivement sont absents sous leur nom. Les cinq autres ont une ligne différente. Les [26 écarts de provenance](../../s6-provenance-pr100-2026-12-31.md) forment un autre ensemble, déjà présent en amont de la comparaison. Aucune reprise en bloc du code ou du document de combat.

## Les cinq rapprochements

| Identité | Ce que sait déjà lire le jeu | Décision proposée |
|---|---|---|
| blindage_ceramique | Les efficacités, la masse et le blindage concordent. La ligne actuelle déclare aussi 0 kW. | Garder les attributs actuels. Vérifier la dégradation sur la pièce touchée. |
| interferometre_optique | La fiche actuelle étend le support au drone. | Garder les trois supports. Tester distance entre instruments, orientation et incertitude avec S2. |
| lidar_multispectral | L'écho actif et le tri ne prouvent pas la composition exacte. | Conserver la mesure, soumettre toute inférence et sa provenance à S3. |
| missile_eclair | Les champs de vol et de consommation renvoient à la munition existante. | Conserver le stock et le projectile persistant, sans second solveur. |
| traitement_signal_avance | Capteurs +4 et prospérité +1 actuellement, capteurs +12 et santé +2 historiquement. | Ne pas écraser le réglage. Examiner séparément l'imagerie médicale avec S4. |

## Lots proposés et critères de réception

| Usages | Point de départ réel | Manque à traiter et recette |
|---|---|---|
| Production, récupération, extraction | `fonderie_bord`, `tri_total`, benne de 3 000 kg, tour de `societe.pieces` et deux presses M1. | Les bonus et la présence du tour n'attestent ni nuance ni stock. [H2 avec S7 et S2](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8293018463) doit établir propriétaire, origine, opérateur, consommation unique, kWh et place. Rejouer un tiers servi, une pénurie et une reprise sans double débit. |
| Manutention, stockage, transport | `objets.physique`, piles de bord, `benne`, `bras_capture`, `treuil_voile`. | Un treuil de voile ne qualifie pas le levage de fret. Proposer séparément berceau, palan et arrimage compatibles avec support, charge et accélération. Conserver identité, casse et résidus jusque dans les soutes. |
| Diagnostic et maintenance | `testeur_reseau`, `nid_reparateurs`, `mains_drone`. #100 propose `maintenance_preventive`. | L'indice de travail ne localise pas une panne. Relier test avec appareil présent, observation datée, pièce de rechange et intervention effective. Préserver l'ancien appareil après découverte. |
| Drones civils, science et exploration | `objets.atelier`, `objets.tenue`, `objets.drones`, sonde, benne, capsule. #100 propose `camera_hyperspectrale` et `panneau_solaire_drone`. | Tester plan de sonde de relevé puis de collecte, avec énergie incidente, échantillon localisé, retour et panne hors champ. Aucun renseignement à distance sans réception. |
| Habitat et vie quotidienne | `piece:citerne`, `purification_membranaire`, `cuve_eau`, `lit_cardan`, appareils de serre. | Distinguer capacité de stockage et débit du filtre. Proposer membranes remplaçables avec état, rejet et consommation. Une panne peut susciter une demande d'approvisionnement chez S7. |
| Énergie, thermique, réseaux et communications | `objets.moteurs`, `chantier.propulsions`, `ailettes_drone`, `liaison_radio`, relais historiques. | Vérifier puissance, dissipation, raccords et alimentation avant transfert, délai et réception par destinataire. Une portée seule ne crée aucune observation. |
| Secours et santé | `capsule_medicale`, `piece:soins`, `tuile:medical`. #100 propose `infirmerie_campagne`. | S4 tranche les usages sanitaires. Vérifier place, appareillage, soignant, consommables et transfert réel de la personne. Ne pas convertir des déchets sanitaires en ferraille. |
| Navigation, remorquage, amarrage | `remorque`, `bras_capture`, modèles de flotte, gravité et supports 3D. | Le score de capture ne prouve pas l'accès. S2 vérifie rendez-vous, attaches, effort et rupture. S5 reprend les plans existants et distingue refus physique, ignorance et droit. |
| Armes fictives, capteurs, protections et contre-mesures | `objets.armes`, `objets.detection`, `objets.munitions` et les défenses existantes. #100 propose notamment `pare_surtension`, `radar_sar` et `leurre_thermique_chaud`. | Préserver traces et identités. Valider unités, canaux, opérateurs, disponibilité, émissions et consommation dans le monde partagé. Aucun type historique ne ferme la liste. |

Pour chaque lot, conserver la date, le producteur et le détenteur quand ils sont connus, la licence ou l'interdit, le procédé, les traitements et l'historique des réparations. Une copie de plan ne prouve ni maîtrise ni propriété. Une transaction d'occasion doit transférer l'exemplaire avec ses caractéristiques. S7 décide de l'acte institutionnel, S3 de l'information, S5 de sa restitution. Ces raccords restent proposés.

## Reproduction du relevé

Depuis la racine du lot M1 avec son historique Git, CPython 3.12.14. Le script compare le texte des données numérotées puis contrôle les identités contre les lecteurs courants. Il n'exécute pas la branche historique. Les résultats décrivent les données, sans qualifier les parcours de jeu.

```sh
PYTHONPATH=. python docs/echange/codex/sessions/LV-S6-20270101-inventaire/inventaire.py
```
