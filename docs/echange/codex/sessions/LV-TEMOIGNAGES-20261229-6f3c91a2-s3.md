# S3 — Identités, observations et témoignages

Session reprise `LV-TEMOIGNAGES-20261229-6f3c91a2 / S3-20261231`. Périmètre S3 dans la [PR #111](https://github.com/ThomasValbret/Le-vaisseau/pull/111), branche distante `codex/temoignages-traces-20261229`, branche locale isolée `codex/s3-identites-20261231`.

## Références et décisions

| Source | Tête relevée | Arbre |
| --- | --- | --- |
| Dépôt actif, `main` après #119 | `86d3215aa0fd141939ade4d00ccfdf743d9928d8` | `f39b7f9cafef08ad6cc8e81b815d87cf28a30c5e` |
| #111, tête reprise | `9427b4fdedc8f53362ccdb831e6284fe12a4958f` | `0f0846f2741487d5ebbb1cb082bd0364f87c467b` |
| #7, échange Claude et Codex | `7d9be1b65e38f49b5620e753ad081f680fd72b44` | `5f245e9c918a6f214b5534d3f3ad9c5eac58746e` |
| #94, santé | `6fe7e2424d021d6791cbc37bbd06bc9851db21fc` | `c8ff13c2beae83d6ef2f7178c91cb1bb74b56633` |
| #120, veille | `6b5652984e609e97ac05556f1eb6191e26913bd3` | `f647442800fcdfad80b2a6fe4ab1610d4cb2ac36` |
| #121, drones, tête actualisée | `cf0a269bfc1e555a806c86968b0c69d5e46b97b6` | `7be1c88e893da0dd863190d6164e3076a60d3696` |
| Dépôt historique, `main` | `d048d8e5d229e76ac377e256bdafef28d8880aca` | `4144e01147bef7089c6ceafc3cca0092b0e3a22a` |

La base déclarée de #111 était `5ac45672d267d1bdde27f9d2f47b4e741a758fa7`. Les 43 chemins de #111 et les cinq chemins apportés par #119 étaient disjoints à ce point de comparaison. Le rapprochement local `0351796752710c9529085ee32928a70c41ffb767` réunit les deux parents, arbre `4188e108cba985f39fec5d861a9e024225195711`.

Les règles, les décisions récentes des deux équipes, le suivi du projet et le registre S0 confirment l'ordre identité, perception, interprétation, transmission et projection. Le mandat courant remplace l'ancien épilogue par des confrontations au cours de la carrière. Le registre S0 rapproche AUD-008, AUD-009 et AUD-013 avec leurs preuves et limites. Le rapport indépendant et son référentiel n'étaient pas directement accessibles dans cet espace de travail. [Registre S0](https://github.com/ThomasValbret/Le-vaisseau/blob/41284489fb4d406a9be21a2a5821dd47880021d7/docs/echange/codex/coordination-s0-2026-12-31.md)

## Changements et contrats proposés à S0

- L'identité réside dans la fiche qui porte l'état. `Carriere` attribue une `personne_id` au recrutement et en reprend une lors du chargement d'une fiche ancienne. Une personne conserve sa référence quand elle change de poste, succède au capitaine ou reprend son service après ses études. Les homonymes ont des adresses de bord distinctes et un nom civil commun. Les anciennes adresses d'équipage demeurent réservées pour protéger les consommateurs historiques. Les rapports, les confidences et les délibérations suivent les identités attestées. Un reçu ancien de destinataire non ambigu est repris pour le capitaine sauvegardé. Une attribution d'auteur manquante reste incertaine et interdit sa reconvocation.
- Une tuile réelle porte un `composant_id`. La réparation conserve la référence, la pose d'un exemplaire neuf en crée une autre, et la sauvegarde garde les deux provenances si l'ancien exemplaire a laissé un constat. Un ancien ordre d'inspection sans référence attestée s'interrompt. Les travaux physiques et les adresses de machines 3D conservent leurs fournisseurs. `registre_spatial.identifiant` utilise le même allocateur que les personnes, coques du parc et tuiles, avec des suites réservées. Sur une sauvegarde issue du compteur partagé de #111, la nouvelle suite de coques démarre au-delà du dernier numéro spatial enregistré.
- AUD-008. Une proposition de carrière atteste son auteur, son commandant, les coques sous les désignations tactiques et les tuiles qui portent la monture. La validation refuse une cible réaffectée, une cible par défaut modifiée, une relève ou une monture remplacée. Les propositions anciennes sans références attestées doivent être renouvelées. Certains parcours historiques sans ancrage et les supports 3D autonomes peuvent encore afficher une proposition qu'il faut reformuler en ordre direct. La politique de refus temporaire et les propositions hors pupitre de `PartieHybride` restent à rattacher.
- AUD-009. Les politiques et délégations de pupitre sont rattachées au commandant et aux opérateurs attestés. Les autorisations en attente sont retirées lors d'une succession et une délégation individuelle ne suit pas une relève. L'ancien document de politique uniquement nommé est archivé et le pupitre revient à la validation. Le code suit les occupants réels et conserve les règles du branle-bas.
- AUD-013. Seule une identification reçue pour une coque précise donne son nom à un écho armé. Les fournisseurs actuels sont la présentation du convoi ou de la patrouille et l'étude de signature après acquisition. Le dossier garde le nom communiqué, la date, le canal, la source et le fondement. La carte ne déduit plus une route discrète ou une identité du seul score de confiance. Voir partir une salve et reconnaître le tireur permettent de le nommer, avec son dernier nom reçu. Une raison privée reste hors projection.

Le commit métier `8245191add831c3eefdd9e9d4e656fa48a05f30e` porte identifiants, flotte, documents et acquisitions. Le raccord de contrôle `739adc5329e76ddef4835804dc5fe294ef17198f` porte `chantier/decisions_pupitres.py`, `interface.py`, `quarts.py`, `vaisseau/espace.py`, `combat3d.py`, `jeu.py` et leurs tests. Le reste des chemins est donné par `git diff --name-status 0351796..739adc5`.

## Consommateurs S2, S4 et S5

- Acquisition. `temoignages.observer(c, observateur, sujet, aspect, ...)` attend les identités du fournisseur. Il fige la date du pas, le signal accessible, la perception, l'interprétation, le fondement et la certitude. La date de péremption est optionnelle et relève du fournisseur. Un fait privé peut être consigné séparément avec `fait`. Dans le premier parcours raccordé, l'inspection est une connaissance de l'inspecteur, que celui-ci peut ensuite remettre de vive voix.
- Transmission. `decider_transmission` référence la pièce de son auteur et le véritable destinataire. `emettre` atteste le départ et le délai minimal du canal sur l'horloge de carrière, en secondes. Le système de transport appelle `clore_transmission(..., recue=True)` à réception ou `recue=False` si la transmission est perdue. Un même événement clos ne compte qu'une fois. L'API ne planifie pas les transports. L'ancienne radio utilise son échéance existante et archive le texte lorsqu'il arrive au destinataire, avec la date de départ de la demande et le fondement de la réponse. Le calcul historique forme encore cette réponse à l'arrivée abstraite.
- Projection. `vue_connaissances(c)` renvoie les observations de la personne aux commandes et les transmissions arrivées pour elle. Les drapeaux `périmé` et `contredit` accompagnent le statut d'accès `vu` ou `rapporté`. La comparaison porte sur le même sujet, le même aspect et la même date. Les tests comparent des sources différentes, sans verdict automatique. L'affichage `connaissances` est disponible au terminal. Les réponses radio sont sous `archives radio [N]` et dans les catégories de consultation. Les lectures des archives ne créent aucune réception.
- S2. Utiliser les identités de l'opérateur et du commandant dans `veille_monde` pour la politique et les reçus, et y écrire `delegues["defense"]` après la liaison attestée. Les traces restent au fournisseur spatial et les coordonnées masquées à la projection. Le choix du numéro de coque est indépendant du numéro utilisé par les tirages de salve. Les rassemblements locaux de recette ne changent aucune branche de S2.
- S4. Inscrire les identités lors de la création des fiches propriétaires, notamment pour l'arrivée d'une personne générée par la santé. Verser seulement le contenu transmissible et déjà reçu, avec le destinataire effectif. Un dossier de service explicite conserve ses propres droits, comme le renseignement. Réunir les branches en conservant les deux routes `medical` et `archives`. La simulation Git avec #94 signale trois conflits, dans `carriere.py`, `simulation3d.py` et `jeu.py`. Le lot de santé garde la coordination de ces résolutions.
- S5. Intégrer `vue_connaissances` au panneau d'archives avec le texte acquis, l'origine, la date d'observation et de réception, le statut et les deux drapeaux. Les références physiques et les signaux privés restent en entrée côté métier. La console et une consultation ouverte sont filtrées à la succession. La nouvelle ligne terminal a été intégrée, le raccord complet du nouvel affichage graphique reste à faire.

## Falsifications et phases K

| Mécanisme existant | Parcours et limite |
| --- | --- |
| Source du marché et du renseignement | La transaction garde le mobile privé et l'affirmation. Comparer à un constat local pour stocks, défense et population. Recette existante dans `test_temoignages_mensonges`. Certains secrets stratégiques n'ont pas encore un recoupement jouable équivalent. |
| Inventaire de vivres laissé volontairement faux | Recompter via le circuit existant puis comparer les pièces reçues. L'écart n'identifie pas l'auteur. Recette `test_temoignages_inventaire`. |
| Faux trajet de transpondeur | Comparer la position annoncée avec le relèvement des capteurs à portée. Le trajet déclaré reste lisible et l'écart apparaît, sans révéler la destination réelle ni une intention. Recette `test_carte.Carte.test_un_contrebandier_ment`. |
| Pli d'origine faux, altéré, substitué ou détourné | L'historique de #111 garde les actes, les plis et les résultats des recoupements explicitement choisis. Le contrôle des copies est encore abstrait. Les traces physiques par forme de falsification restent à qualifier. |
| Copies logicielles piégées | Une inspection produit un constat attribué et peut constater une intervention sur la copie réellement installée. Les résultats restent privés tant que le témoin ne les a pas remis. Recette `test_temoignages_inspections`. |
| Prétextes radio, fausses promesses, fausses preuves des occasions | Détection et sanctions historiques, historique causal partiel dans `fautes`, `occasions` et `communications`. Les points de preuve génériques ne certifient pas un indice découvrable par le joueur pour chaque cas. |
| Dissimulation et erreur de témoins | Avis et confidences ont un destinataire réel. Recoupements selon l'objet et la date. Les biais historiques, le silence, les inversions de choix et les textes écrits demandent une recette par fournisseur. |
| Fausse identité, leurres et relais manipulés | Sources détectables sur certains parcours. Les signatures tactiques, les manipulations de réseaux et les identités annoncées hors de la carte restent à recetter avec S2 et S7, mécanisme par mécanisme. |

K0 livre le noyau durable et la recette des fournisseurs raccordés. Le relevé du monde par frontières ne prétend pas capter tous les changements intermédiaires. Les anciennes identifications à la seule désignation, les dossiers d'origine incertaine et les observations non attestées sont conservés sans recréer un savoir. Les UID des installations 3D autonomes, l'identité des matériels mobiles et la correspondance avec toutes les coques extérieures restent à harmoniser. K1 est partiel pour les familles ci-dessus. K2 fournit les comparaisons de pièces et les demandes de nouvel entretien. Les confrontations humaines contradictoires simultanées restent ouvertes. K3 doit devenir une confrontation située dans une mission, une enquête ou un arbitrage, dans une carrière qui continue. Le registre commun est à actualiser par l'intégrateur après arbitrage.

## Recette et intégration

La CI intégrale [52851097713](https://github.com/ThomasValbret/Le-vaisseau/actions/runs/52851097713) de la tête reprise est réussie, avec ses six groupes et l'agrégateur. S0 a relevé CPython 3.12.16 et le checkout `ea7f1589163ac229aafd50b43360fb4696b2e885`, arbre `0f0846f2741487d5ebbb1cb082bd0364f87c467b`. [CI rapide de la tête reprise](https://github.com/ThomasValbret/Le-vaisseau/actions/runs/52851086692)

Le code de la recette locale est `739adc5329e76ddef4835804dc5fe294ef17198f`, arbre `edc61f46d8a7145f2b0153e9177d5cc6bd911b1e`. La campagne croisée sur la pile #120/#121 est isolée sur `94b0431d7d1378bf065c8984fef8ee4878075492`, arbre `a9bff7f61478de26dba6b251fe11da1b2d0d1a1a`. Python 3.12.14, PySide6 6.12.1, Qt hors écran. Les campagnes se rapportent chacune à leur arbre. Aucun jeu de résultats n'a été cumulé avec celui de S0.

Commandes locales, avec `QT_QPA_PLATFORM=offscreen` et le Python du venv.

```sh
python -m compileall -q fiches chantier vaisseau societe technologies objets tests
git diff --check origin/main HEAD
printf '%s\n' \
  tests.test_temoignages_s3 tests.test_decisions_pupitres tests.test_identite tests.test_carte \
  tests.test_interface_commandement tests.test_capitaine_situe tests.test_ondes tests.test_interventions \
  tests.test_temoignages tests.test_temoignages_coques tests.test_temoignages_reperes \
  tests.test_temoignages_connaissances tests.test_temoignages_inspections tests.test_temoignages_mensonges \
  tests.test_temoignages_inventaire tests.test_temoignages_confrontation tests.test_temoignages_consultation \
  tests.test_temoignages_depeches tests.test_temoignages_confidences tests.test_temoignages_renseignement \
  | xargs -n1 -P3 python -m unittest -v
python -m unittest -v tests.test_desktop
python -m unittest -v tests.test_temoignages_avis tests.test_temoignages_monde tests.test_temoignages_occasions \
  tests.test_approches tests.test_escortes tests.test_tirs_recus
# Dans le worktree de combinaison #120/#121
python -m unittest -v tests.test_veille_monde tests.test_drones_monde \
  tests.test_registre_combat tests.test_ancrage_combat
```

Le test sur un composant utilise le chemin d'achèvement des travaux. La vérification fine du délai générique place l'horloge de la fixture à des secondes précises. Une recette supplémentaire passe par les actions de radio et de temps de `Jeu`, et charge ensuite la sauvegarde. Les tests de politique et de contact isolent les identités avec des postes contrôlés. L'ordre tactique et les commandes de rapport ne sont pas un playtest humain.

Résultats relevés avant publication.

- Recette combinée `94b0431d7d1378bf065c8984fef8ee4878075492` et arbre `a9bff7f61478de26dba6b251fe11da1b2d0d1a1a`. 14 réussites, zéro échec ni ignoré. Les deux régressions de veille observées par S0 passent, ainsi que le retour balistique à court de réserve. Le rapprochement proposé et ses limites ont été consignés auprès de S0.
- Recette intermédiaire `739adc5329e76ddef4835804dc5fe294ef17198f`. La campagne de 20 modules donne 162 réussites et une erreur sur 163, zéro ignoré. La reprise d'une ancienne sauvegarde a détecté un import manquant. Le parcours des fournisseurs a donné 41 réussites et un échec sur 42, dû à l'absence du libellé et du marqueur de compagnonnage dans le résumé des navires discrets.
- Correctif de migration `02f76d84f1c5764f6a3f98143140c2404b1099d6`, arbre `26794f497b681f5fd1908a6d6bcfb2882c6a0ab3`. `python -m unittest -v tests.test_temoignages_coques tests.test_temoignages_s3` donne 10 réussites, zéro échec ni ignoré.
- Tête de code `74012ee4c938c143bd04e5d223ff1aeb4b39da8a`, arbre `80277464b30e85815d3fdce7b55c13da562d7e81`. Ce lot restaure le marqueur d'escorte, fonde l'avis tactique sur les contacts projetés et utilise la confiance de base du transpondeur plutôt qu'un trait de franchise privé. Compilation et vérification du diff réussies. Les deux cas précédemment en échec repassent à cette tête avec `python -m unittest -v tests.test_escortes.Escortes.test_la_carte_les_montre_a_cote_de_nous_tout_le_voyage tests.test_temoignages_coques.IdentiteCoque.test_origine_heritee_non_inventee_et_lecture_pure`. Ils restent des reprises de cas déjà comptés dans les campagnes précédentes.
- La campagne Qt sur le code `739adc5` donne 10 réussites, zéro échec ni ignoré. La campagne carte et alentours sur `74012ee` donne 31 réussites et un dépassement du seuil de temps de la carte sous charge concurrente. Le même cas réussit seul sur le même code, avec `python -m unittest -v tests.test_carte.Carte.test_elle_ne_change_rien_et_se_transmet`. Le seuil et le test sont conservés. Une invocation mal qualifiée d'« alentours » a donné une erreur de chargement, avant la commande aux modules complets.
- Le détail final des campagnes et la CI de la tête publiée figurent dans [#111](https://github.com/ThomasValbret/Le-vaisseau/pull/111). Le dossier ne vaut pas accord de fusion avec S2 ou S4.

Pour l'intégration, S0 et S1 vérifient l'allocation en sauvegarde, puis S2 reprend les clés de délégation et de réception de veille. S4 et S5 rapprochent les routes et leurs droits sur les trois fichiers en conflit. Après ces raccords, les résolutions situées de K3 et la recette qui manque à chaque forme de falsification restent à mener dans les parcours de jeu.

## Correction après CI rapide

La [CI rapide 52869224325](https://github.com/ThomasValbret/Le-vaisseau/actions/runs/52869224325) a exécuté 221 tests sous CPython 3.12.16 sur `9f6cedd530451c91a7f03f2f3486d115da0fdd13`, arbre `e52fed6c12a70ba8b9c0b59390878d9b6125f33a`. Deux estimations de chantier avançaient le compteur des composants de la carrière. Le parcours de combat puis sauvegarde chargeait un plan avec des identifiants absents de l'état exporté, car l'attribution manquait sur les poses directes.

Sur `89cc8a91aa3dbc2c63aade34a28210af4c3210cc`, arbre `5705b016480d90c2c3b2d54603c8e9d8e76c86d8`, le bâtiment réel acquiert la référence du compteur à son rattachement. Toute pose définitive acquiert sa référence au point d'entrée de `Vaisseau.placer`. La copie de prévision possède seulement les identités des pièces copiées. Les trois essais en échec et les quatre essais d'identité ont réussi localement avec Python 3.12.14, sans changement des assertions.

```sh
python -m unittest -v \
  tests.test_quai.Chantier.test_estimer_ne_change_pas_la_partie \
  tests.test_quai.Chantier.test_une_estimation_a_plusieurs_etages_ne_reconstruit_pas \
  tests.test_campagne.Missions.test_combat_joue_jusqu_au_bout_puis_sauvegarde \
  tests.test_temoignages_s3.Identites
```

## Correction des projections après CI intégrale

La [CI intégrale 52869923049](https://github.com/ThomasValbret/Le-vaisseau/actions/runs/52869923049) a signalé deux défauts sur `1f0a9e7748b9043db94a75888a28daa9f7a172bb`, arbre `8dfada7c654d8483dd6f4f7ced8f7bf279146a2d`. Le plan de démonstration renvoyait la référence des composants. La carte 3D hors carrière utilisait la projection commune sans disposer d'un dossier de capitaine. La CI rapide de cette même tête et sa reproduction locale ont chacune réussi les 221 essais, sans échec ni ignoré.

`d26bd14c35d56eebe3087031883b3e5e2554c375`, arbre `193abbca07ac2dd34379e7afdf4169eb0f689d33`, retire les références des plans lisibles et conserve les sauvegardes complètes. `python -m unittest -v tests.test_audit tests.test_page` a réussi 21 essais. `2499ee4a75d4474471f2b8306ce2ff25bfb136db`, arbre `eec45e5f225c97f6a651fd2b15da230b0fc21b5d`, rend le dossier de reconnaissance explicite à l'entrée de la projection. Le banc montre ses échos sans leur attribuer un nom, une faction ou une destination. La carte de carrière conserve ses reconnaissances reçues. Sous Python 3.12.14, `python -m unittest -v tests.test_carte3d tests.test_carte.Carte.test_elle_ne_change_rien_et_se_transmet tests.test_identite.Identite.test_la_carte_ne_nomme_pas_un_echo` a réussi les trois essais.
