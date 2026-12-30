# Spatial/combat et sessions parallèles — 29 décembre 2026

Signature déclarative : **LV-SPATIAL-20261229-82aea8a3**, ChatGPT/Codex.
Mandat du responsable : cette session reprend les états spatiaux bloquants et
ceux encore privés du calcul de combat. Contrôler les branches entre les runs
et laisser une signature. Le parallélisme doit éviter les écritures concurrentes.
Ce document fixe le protocole de cette session ; les lots parallèles sont des
périmètres proposés, pas des agents déjà lancés.

## Références de départ et premier blocage

- Dépôt : `ThomasValbret/Le-vaisseau`.
- Branche utilisée : `codex/continuations-spatiales-20261229`, PR #109.
- Tête de départ : `e74ddadc350fe8bb461081481ae37930507a0b5e`.
- Arbre de départ : `360cc9d707466e25e1982ebb609331bfee77c3cb`.
- Main contrôlé : `cfd729dc3f97b192f6d6b45dcedefc1725ccd2b5`.
- CI initiale `52513994844` : échec, et non plus « en cours ».

Deux erreurs reproduites sur l'arbre exact : le double de `_livrer` dans
`tests/test_coques.py` acceptait quatre paramètres et ne renvoyait rien. La
continuation exige maintenant un cinquième paramètre et un booléen : `False`
pour suspendu, `True` pour terminé et déjà soldé. Le double reprend ce contrat.
Les assertions de dégâts persistants et de retour des corsaires restent
inchangées ; deux contrôles du contenu de continuation sont ajoutés au double.
Quatre tests du vrai `_livrer` vérifient fin/suspension, absence de règlement à
la suspension et propagation des erreurs. Aucun changement de règle physique
ni simulation d'une victoire pour contourner les tests.

## Contrôle des branches et traçabilité

Avant et après chaque campagne, avant publication et après écriture : relire
la tête distante de la branche et de la base utilisée, fixer commit et arbre,
et vérifier que les sources locales testées sont inchangées. Les résultats
sont attachés à cet arbre, jamais au seul nom d'une branche mobile.

`outils/garde_branche.py` fait un contrôle ponctuel en lecture seule : références
distantes exactes par `git ls-remote`, arbre de HEAD exact, copie propre, pas de
fichier non suivi non ignoré. Une branche supprimée, une panne réseau, un
nouveau main ou un autre commit bloque. Aucun repli sur une référence en cache.
Les reçus JSON sont écrits hors de la copie et ne peuvent pas être écrasés.

```sh
python -m outils.garde_branche --branche "$BRANCHE" \
  --attendu "$TETE_DISTANTE_EXAMINEE" --base-attendue "$MAIN_EXAMINE" \
  --arbre "$ARBRE_LOCAL_TESTE" --session "$SESSION_AGENT" \
  --recu /tmp/controle-avant-001.json
# Exécuter les tests, puis la même commande avec un nouveau nom de reçu.
```

Les variables sont des SHA complets et explicitement relus, jamais recalculés
pour accepter automatiquement une divergence. Dans un environnement sans
accès Git réseau, le connecteur lit les références et l'arbre Git local est
vérifié séparément ; ne pas prétendre avoir exécuté le contrôle réseau local.
Le helper n'est pas branché automatiquement à toutes les CI du dépôt.

Si la tête diverge : ne pas pousser, ne pas forcer, conserver le travail local,
examiner les nouveaux commits, parents, différences, auteur, committer, identité
GitHub et vérification de signature quand disponibles. Classer l'attribution
comme documentée ou inconnue ; un nom `Codex`, `Claude` ou un compte partagé ne
prouve pas l'agent. Même un changement d'un agent connu demande une réconciliation
et la répétition des tests pertinents. Publier avec tête attendue et avance rapide,
puis relire le commit et son arbre. En cas de rejet de la tête attendue, ne pas
actualiser la valeur pour réessayer sans examen.

Le marqueur et les trailers `Agent-Session`/`Agent-Scope` sont déclaratifs,
**pas des signatures GPG/SSH**. Le contrôle observe les états aux points de
contrôle ; il ne détecte pas nécessairement un aller-retour de ref entre deux
lectures et n'est pas un journal d'audit GitHub des acteurs de push. Il ne prouve
pas à lui seul l'absence d'une intervention extérieure. Aucune protection de
branche ni clé de signature n'est changée par ce lot.

## Répartition proposée

| Session | Responsabilité | Frontière |
|---|---|---|
| Cette session, spatial | Stabiliser D1 puis D2→D3→D4 : autorité des états, drones, interactions entre tiers, continuité et reprise | Seule session qui écrit la branche #109. Pas de catalogue ou d'enquête généralisée dans ce mandat. |
| Session parallèle conseillée, K0 puis K1/K2/K3 | Historique des faits, traces, versions de témoignages, accès aux indices ; ensuite mensonges causaux, confrontation, épilogue | Branche distincte depuis le main contrôlé. Nouveaux modules dédiés et tests ; aucun remplacement des fournisseurs de connaissance existants. |
| Session catalogue, facultative et distincte | Reprise sélective de #100 dans les arbres et catégories existants | Données et tests de lecteurs ; marquer comme bloqué tout effet exigeant une modification du spatial. Pas de nouveau mode combat. |
| Santé #94 | Fournisseur déjà parallèle, à préserver | Aucun changement de ses modules ou paramètres par cette session. |

Pour K0, réserver par exemple `chantier/temoignages.py`, ses tests propres et
`docs/echange/codex/temoignages-*`. Ce sont des chemins proposés, à contrôler
avant création. L'historique enregistre des faits passés ; il ne devient pas
une seconde autorité pour positions, corps, stocks ou décisions. Les timestamps
viennent de l'horloge existante. Les observations et transmissions réelles
restent la condition d'entrée dans le savoir du capitaine. Pas de traître imposé,
pas d'indice apparaissant par simple ouverture d'un panneau. Chaque mensonge
ajouté doit laisser une trace réellement découvrable dans les systèmes du bord.

Les histoires de réserve sont affectées à la session narrative après leur
prérequis K0. Le contenu qui nécessite un drone ou une interaction spatiale
non extraite reste signalé comme dépendant. Il n'est pas marqué livré.

**Points de raccord partagés :** `chantier/carriere.py`, `chantier/quarts.py`,
`chantier/horloge.py`, `chantier/cameras.py`, `vaisseau/jeu.py`, les clients,
le format de sauvegarde et `docs/integration-carriere/registre.json`.
Ils ne sont pas un périmètre d'écriture parallèle libre. L'autre session fournit
un contrat et un patch minimal de raccord séparé ; la session d'intégration
applique ces changements dans l'ordre et teste leur combinaison. Une branche
par session, une copie de travail par session, une PR par lot. Aucune écriture
directe dans main. Ne pas lancer deux sessions sur drones et Bataille : elles
partageraient les mêmes états et fichiers.

## D2 : états prioritaires repérés, non encore extraits

| Source et état | Risque | Destination / critère de sortie |
|---|---|---|
| `Combat3D._synchroniser_bord`, `_stocks_reels`, `Bataille.soute/stocks` | Plusieurs copies réconciliées de munitions | Lectures/consommations du fournisseur matériel commun ; un seul débit, jamais recrédité après tir externe ou reprise. |
| `Bataille.pret_contre`, `pret_lui`, index `_prets_drones`, `_coups` | Échéances et index rattachés au calcul ou à `id(plan)` | Identités stables et échéances dans le registre commun ; même résultat après destruction/recréation de la projection et sauvegarde. |
| `Combat3D._etat_drones`, `rappel_apres_combat`, `solder_drones` | Mission/rappel/abandon dépendant de `fin` et du bilan | Un drone déployé reste présent, suit son ordre reçu et ses réserves ; fin des hostilités ne signifie ni rappel ni abandon automatique. |
| `Batiment.pistes`, `Bataille.propositions`, états de brouillage et délégation | Données liées au calcul et risque de dévoilement | Mémoire par observateur et décisions attribuées, aucune piste réinitialisée par choix de vue. |
| `Bataille.fin`, `continuations.reprendre` | Résolution du scénario confondue avec vie physique | Séparer objectif narratif, état de la vue et activité des objets ; ni nouvelles récompenses ni disparition d'objets à la fermeture. |

Ce relevé est issu de lecture des sources, pas une preuve de défaut pour chaque
champ : distinguer cache dérivé, projection et véritable autorité avant de
migrer. Ne pas réimporter les salves/contre-missiles déjà ancrés comme un second
registre. Critères transversaux : même progression sans vue, identité conservée,
reprise fidèle, aucune connaissance gratuite, aucune nouvelle horloge.

## Validation de ce lot

46 tests locaux réussis : 30 coques, quatre contrats de livraison, 12 contrôles
de branche avec de vrais dépôts Git locaux. Les deux erreurs de coques ont été
reproduites avant modification. Les contrôles Git simulent notamment un push
inattendu avec le même auteur déclaré. Ce ne sont pas des tests d'authentification.
Les résultats supplémentaires et la nouvelle CI doivent être lus sur leur SHA
propre dans le reçu de livraison. Les 342 tests du lot précédent ne valident pas
ce nouveau commit. D2/D3/D4 ne sont pas déclarés clos par cette correction de CI.
