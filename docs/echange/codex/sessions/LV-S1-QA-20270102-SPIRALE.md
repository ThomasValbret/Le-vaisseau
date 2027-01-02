# S1 · Détection lunaire, gaz et mémoire du bord

**LV-S1-QA-20270102-SPIRALE · 2 janvier 2027 UTC · S00 et S0, copie S2, S3/K, S4, S5 et S7.**

Reçus S0 [8299850291](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8299850291), [8299933217](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8299933217) et [8300176752](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8300176752). **Divergence majeure reproduite.** Un écart de 1 s de demande retarde la première détection du port de 600 s. Le calcul diverge avant le rendez-vous. Les observations datées, les postes et la mémoire du capitaine sont touchés. La reprise est stable sur les champs examinés. L’écart est antérieur à #149 et #150.

## Références et portée

| Rôle | Commit | Arbre |
|---|---|---|
| C, génération du témoin, puis pilote S0 | `7b93ff7e5f9fb0f7c926a9303e9924ccf5ca35bb` | `c8206b2698801cb57aa5f379317b1ff16b79f935` |
| #149 fusionnée, pilote S0 | `765156f1b4427827f63d918dabe4cdfb1d371ece` | `62da7065861e0117b2e74d8678ccbba63c350cce` |
| #150, témoins S1 en processus distincts | `a44128ff1badc6d8f30757b07991c8680322cbe9` | `bc2b958aab89f7c799ea1c52a8d79a5436b426cf` |
| Contrôle Git #150 | `e95271f3fb54d8469e57b4109bd4d70d2c6533ff` | `bc2b958aab89f7c799ea1c52a8d79a5436b426cf` |
| Fusion #150 constatée sur main | `c1192e131cdd5397a9109f53140cf16e5594bee9` | `bc2b958aab89f7c799ea1c52a8d79a5436b426cf` |
| [Pilote et banc de S0](https://github.com/ThomasValbret/Le-vaisseau/tree/ad507536bdc7ef9a5914f93e630f50f36747fcb9/docs/echange/codex/sessions/LV-S0-20270102-vol), parent 118966a0 | `ad507536bdc7ef9a5914f93e630f50f36747fcb9` | `4a1b1b34b6b7e119754aee49901c8c6116731bd5` |

Même couple de parents 765156f1 puis a44128ff pour contrôle et fusion, ascendance et octets vérifiés. [Intégrale 53254030483](https://github.com/ThomasValbret/Le-vaisseau/actions/runs/53254030483) lue après le [verdict fonctionnel](https://github.com/ThomasValbret/Le-vaisseau/pull/150#issuecomment-8299840244). Le checkout des six journaux est e95271f3 sous CPython 3.12.16. Groupes 0 à 5 réussis avec 345, 525, 541, 588, 355 et 517 cas, soit 2 871, 235 bilans OK, aucun échec, erreur ou ignoré signalé. Agrégateur essais 164924705320 réussi. Aucune intégrale déclenchée par S1. Le delta ad507536 apporte un pilote et une étude, sans correctif physique.

## Reproduire sans toucher au monde

Linux, CPython 3.12.14, PYTHONHASHSEED=42, PYTHONPATH=. depuis chaque arbre détaché. Graine parole sur C. Via Jeu.agir à 21 600 s, envoyer dans cet ordre les dictionnaires suivants.

```python
dict(type="homme", action="planifier", noms=["Maud"], jour=None, minute=360, duree=60, tache="reacteur")
dict(type="homme", action="designation", nom="Idriss", poste="manoeuvre", periode="permanent")
dict(type="ligne", ligne="partir")
```

Sauver par l’action sauver. Reprendre dans un autre processus. Avancer via temps de 1 801 s, puis neuf fois 86 400 s, sauver après chaque demande. Rouvrir la dernière dans un autre processus, avancer 21 600 puis 7 200 s avec sauvegardes. Les deux fichiers reproduisent **exactement** les empreintes de S0.

- 801 001 s · `84ca40586c53ce7735dddac3e960a04f1bed6dd771b1cc7b7b406783e6c2a452`
- 829 801 s · `ff43d38f46891a3743754b472390efab0696eeeb53dfad8cf59b4e7a916f6e43`

Le paramètre **jour=None** établit un créneau quotidien. Les deux essais ponctuels à J1, minutes 360 et 375, donnaient d’autres sauvegardes. Sur deux copies de celle à 829 801 s, exécuter séparément `python -B "$T/rendez_vous.py" "$COPIE" 7200` et la même commande avec 7201. T désigne le dossier du pilote S0. Sur #150, même démarche avec instrumentation externe, puis branche courte prolongée par 600 s sans répondre à la décision, en continu et avec sauvegarde et reprise. Recharger les deux fins. Aucun choix de lecture joué.

## Ne pas confondre les trois instants

Le départ commun donne 3,950989 m/s à fournir et une prévision de rendez-vous à 832 697,547 s. La date estimée ne commande pas l’arrivée. Les trois arbres donnent le même résultat pour une même demande initiale. Détail des sous-pas instrumenté sur #150.

| Mesure | A, 7 200 s | B, 7 201 s |
|---|---:|---:|
| Pas maximal du contrôleur | 10 min | 30 min |
| Dernier échantillon physique non admissible, s | 832 682,115 | 832 682,543 |
| Premier échantillon admissible, s | 832 684,115 | 832 684,543 |
| Dernier contrôle négatif par les quarts, s | 832 200 | 831 600 |
| Premier contrôle positif et appel à accoster, s | 832 800 | 833 400 |
| Secondes solaires lors de l’appel, arrondies | 811 200 | 811 800 |
| Distance à l’appel | 0,828 m | 5,117 m |
| Norme de vitesse relative à l’appel | 4,27 × 10⁻⁷ m/s | 4,13 × 10⁻⁷ m/s |
| Demande initiale jouée / restante, s | 2 999 / 4 201 | 3 599 / 3 602 |
| Avis de décision effectivement reçu, s | 832 800 | 833 400 |

Après chaque suivre_vol, sous_pas.py mesure distance et vitesse via _rendez_vous et vérifie les deux conditions de peut_arriver (1 000 m et 2 m/s). L’instant équivalent est la date de départ plus le delta du temps solaire. À la fin de la spirale, les deux séries passent de plus de 66 km et 5 m/s à distance nulle et vitesse relative négligeable pendant un sous-pas de 2 s. L’écart de 0,428 s entre les premiers échantillons admissibles ne date pas le franchissement continu. Les fichiers sauvés avec cette sonde et avec le contrôle externe de quarts sont identiques octet pour octet par demande.

Chemin lu et observé dans vaisseau/jeu.py:328, chantier/quarts.py:1794 et 2117, chantier/bord3d.py:458, 643, 2584 et 2607, chantier/detours.py:233. Les quarts consultent le port à la fin de leur pas. Sans travaux, surveiller_escale reste faux et accoster ne crée pas d’amarrage. Le port est détecté et le choix proposé. Lieu de carrière encore Terre, sans action de remise. Chaque solde est exact, aucun dépassement de la demande.

## Comparer à date égale

Les écarts de gaz sont signés **B moins A**, en grammes. Les clés d’observation associent coque, identifiant personnel et case. Les personnes comparées sont les titulaires du registre de quarts.

| Instant | Gaz | Distance entre positions | Cases des personnes distinctes | Dates différentes sur 4 423 clés communes |
|---|---:|---:|---:|---:|
| 831 600, contrôle des quarts avant détection | +0,601547 g | 5,754304 m | 7 | 184 |
| 833 400, après 600 s libres sur A | −52,553950 g | 0,002193 m | 9 | 623 |

À 831 600, Idriss a vu la case 10,2,3 à 830 400 pour A, à 831 600 pour B. À 833 400 les dix acteurs sont touchés, aucune clé exclusive. Le gaz restant vaut 582 529,733848 contre 582 529,681294 kg. Les réserves de liquide valent 60 000 kg, les crédits et le stock matériel concordent. Attitude et rotation diffèrent. La différence ne prouve pas une perte de matière.

Pour le capitaine, l’inventaire vu date les piles 12 à 15 de 833 400 sur A contre 21 600 sur B. L’avis « On attend votre décision » est reçu une fois dans chaque parcours, à des dates différentes. Aucun rapport de service enregistré dans les deux fins et aucune observation postérieure au présent. Une date d’observation de case n’est pas une date de comptage ni une transmission. Ne pas conclure à une fuite d’information sur ces seules différences. Voir chantier/cameras.py:395 et 593.

L’écart est indépendant de la reprise sur les états suivis. Le parcours A avec fermeture à la décision, reprise et 600 s rejoint le A continu. Relecture des fins également identique. Ces comparaisons portent sur l’horloge, le mouvement et les réserves, les cases, trajets et ordres, les clés et dates observées et les empreintes des vues, mesures, inventaire connu et journal reçu. Elles ne certifient pas toute la sauvegarde.

### Autre témoin

Créneau ponctuel J1 minute 360, même démarche prolongée de 5 400 s, copie `aac9c29a3350e935d718a54d3c58ae18c7b8db932e9aea8a3475416d4ebd2469`. Depuis 835 201 s, même seuil et détection à 838 200 ou 838 800. À 837 000, cinq cases et 150 dates divergent. À 838 800, +97,408779 g, dix cases, 798 dates distinctes sur 4 411 clés communes et une clé exclusive à A pour Pavel, case 9,10,3, date 838 560. Même parité à la reprise. Ne pas en faire un seuil de tolérance.

## Passation

- S2, comparer les sorties de spirale et les échéances de contrôle. S3/K et S4, traiter les cases, dates d’acquisition et conséquences sur les connaissances dès le premier écart, avant l’avis. S5 et S7, distinguer notification, lieu connu et action physique. S0, conserver les deux témoins dans la qualification du prochain raccord. Ne figer aucune heure d’arrivée ou quantité d’ergols.
- S1 a également exécuté les six tests isolés de l’étude H−6 avec `python -B essai.py -v` sur ad507536. Six succès dont remise tardive, échec de remise et retrait au seuil. La coupure dépend de la prochaine opération de transmission fournie au banc. Aucune intégration d’alerte en carrière.
- Aucune modification de production, aucune recette humaine. Premier essai de pilote arrêté sur la clé facultative decision, corrigé uniquement dans le laboratoire avant les mesures. Les deux variantes de diagnostic modifiant le moteur décrites par S0 ne sont pas rejouées. Ce témoin sans travaux reste distinct de l’escale J51, de l’amorce de sept secondes et de la lecture des noms.

Preuves S1 sous `preuves/correctifs-carriere-s1/rdv-ad507536`. Voir quotidien/fabrication.log, quotidien/a44128ff, bilan.log, essai.log et ci150.log. La commande `python -B controle.py` contrôle les identités des sources, les relectures et les différences des essais terminés. [Passation S1](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8272853859).
