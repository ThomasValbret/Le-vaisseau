# LV-SPATIAL-20261229-82aea8a3 — P3 · Approche, contact et accès

Base d’examen `main@393aa9ca7c4d3b20e2ead865a57563beea3709c4`, arbre `26832ab8f3a7f5b564d0c14dba5cc2a9f94a2fb3`. Branche de préparation `codex/s2-interactions-physiques-82aea8a3`. La proposition ci-dessous est à valider avec S7 pour les conséquences, S5 pour les commandes et S0 pour les contrats communs. [Coordination S2/S7](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8269705920)

## Points d’entrée et état constaté

| Fonction | Ce qui existe sur cette base |
| --- | --- |
| `chantier.approches.couper`, `_suivre`, `_joindre` | Un calcul de poursuite et une déviation du voyage au registre. L’arrivée héritée crée une rencontre et borne encore la vitesse annoncée entre les constantes `VITESSES`. |
| `chantier.registre_spatial.etat_cible`, `vaisseau.ancrage` | Positions et vitesses à une date commune. L’ancrage projette les coques et leurs trajets dans le calcul rapproché. Les tiers sans attitude ou sans volume consultable ne fournissent encore que leur enveloppe réduite. |
| `chantier.bord3d.peut_arriver`, `chantier.detours.port_amarrage` | Le rendez-vous de port est vérifié par la distance et la vitesse relatives. L’escale ou le port attesté porte l’amarrage. Ces valeurs concernent un port. |
| `chantier.drones_monde._retour`, `_capturer` | Le drone rejoint sa dernière piste du porteur. La récupération exige la coque et le hangar utilisables, puis recoupe piste et état réel. L’enveloppe de capture actuelle est propre à ce modèle de drone. |
| `vaisseau.campagne._suite_rencontre`, `vaisseau.continuations.reprendre` | La restitution consomme la continuation une fois et applique les conséquences de la rencontre. Elle ne contient pas de constat d’amarrage. |
| `vaisseau.campagne.scene`, `_livrer_abordage` | Le fil de dépêche lance un abordage après `perdu` et traite la reddition comme acquisition du document. La scène d’abordage sans interception annonce aussi un amarrage. |
| `vaisseau.abordage.Abordage` | Le plan fournit les sas, portes, compartiments et brèches. Le calcul intérieur commence avec un débarquement déjà établi par le scénario. |

Un témoin de branchement sous CPython 3.12.14 remplace le calcul de bataille et de section par des doubles qui comptent les appels. Sur `393aa9ca`, `scene()` appelle une fois l’abordage après `perdu`, marque la dépêche `volee` après `reddition` sans appel à la section, et la laisse intacte après `croisement`. `_suite_rencontre()` n’appelle l’abordage dans aucun de ces trois cas. Ce témoin caractérise les points d’entrée et leurs conséquences narratives. `tests.test_abordage.EnCarriere.test_interception_puis_abordage` attend historiquement le texte « s’amarre » lors de `perdu`. Le comportement de remplacement exigera un cas positif avec accès attesté et un cas de défaite avec éloignement.

Sur la base `393aa9ca`, CPython 3.12.14 et PySide6 6.12.1, `QT_QPA_PLATFORM=offscreen PYTHONHASHSEED=42 python -m unittest -v tests.test_approches tests.test_abordage` donne 30 réussites, zéro échec ou cas ignoré. Ces essais caractérisent les contrats actuels, notamment les conséquences de la section et leur sérialisation.

## Proposition de raccord

1. **Approche.** Une consigne désigne une coque et un point visé. Le pilote ou l’automate lit la piste qu’il a acquise et son incertitude, estime l’interception avec les propulseurs et réserves disponibles, puis agit sur sa propre trajectoire. Les trajectoires, l’ordre et la date restent dans leurs autorités existantes pendant une perte de contact ou une restitution du calcul.
2. **Contact.** À la même seconde mondiale, le moteur rapproche les deux points d’accès réels dans leur repère. L’enveloppe dépend des ports, de l’écart de vitesse, de l’orientation et du matériel de prise utilisé. Un constat cite les deux coques et les deux points d’accès. Une perte de piste peut arrêter l’ordre de rapprochement, tandis que le moteur continue à vérifier les contacts physiques possibles.
3. **Accès.** Un sas compatible, une sortie autonome ou une brèche réelle ouvre le chemin avec les contraintes de pression, de protection et d’autorité de l’acteur. Une reddition établit une disposition politique. Une autorisation d’assistance donne un droit d’accès. Le contact établi indique la liaison physique. Le système de section peut recevoir un accès attesté et traiter sa suite une fois.
4. **Opérations.** Le secours transfère des personnes ou ressources existantes. La récupération conserve l’identité du matériel. Le remorquage dépend des prises, de la charge et de la force disponible, avec une conséquence de rupture physique. Une capture modifie la garde ou le contrôle selon les actions accomplies. Les conséquences sont datées dans le monde et les clients affichent les observations effectivement accessibles.

Le choix du stockage attend l’accord S0/S7 sur la relation physique durable. Le repère de référence reste celui du registre mondial. Les seuils de port et de récupération d’un drone sont des preuves locales de la séparation des responsabilités, avec leurs enveloppes propres.

## Recette proposée

- Deux coques se séparent après défaite ou reddition. Le trajet continue et les personnes, dépêches et stocks restent à leur place.
- Deux coques s’accordent sur le secours. Le contact a lieu dans l’enveloppe et le passage utilise le sas attendu. Un sas détruit ou une différence de vitesse empêche ce passage alors que la décision d’aider subsiste.
- Une approche hostile aboutit à une sortie ou une perforation constatée. La section reçoit le bon point d’entrée et les dégâts, les personnes ou les objets déplacés ne sont appliqués qu’une fois après reprise.
- Un drone sans réserve arrive sur son élan au hangar réellement utilisable. La récupération préserve l’identité et les ressources. Avec une autre coque ou un hangar détruit, le drone continue dans le monde.
- Un attelage en charge, une rupture et leurs trajectoires se rejouent avec différentes granularités et une reprise avant ou après le contact. Comparer aussi la projection du capitaine avec et sans accès à la dernière observation.

Le premier raccord de code exige une source commune d’attitude et de points d’accès pour les coques participantes, ainsi que l’accord S7 sur la suite qui consomme le constat. La recette de préparation utilise les approches et l’abordage de `main`. Elle établit le périmètre à remplacer pour les scénarios historiques.
