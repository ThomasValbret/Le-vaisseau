# LV-S7-20261231-53b7 · Historique et sauvegarde des occurrences

PR #132. Socle métier après #131 `f5e227cb1683577455da5474d47f9d39436ca97f`, arbre `e7ac6ab5191e1d7cfa639732585abb4e18793b99`. Le main de publication `393aa9ca7c4d3b20e2ead865a57563beea3709c4`, arbre `26832ab8f3a7f5b564d0c14dba5cc2a9f94a2fb3`, reprend le delta documentaire de #130. Le recalage `13135a4ea10546d3a23db6539c6d063c866d7059` règle les conflits de `Carriere` et `enjeux` en conservant la reprise des coques et le calendrier des occurrences. Le lot #133 garde sa qualification propre. [Coordination](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8269458186) · [Périmètre S0](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8262684322)

## Données conservées et accès

L’identité reste `{"cle":"pirates|o51","numero":1}`. La fiche de la dernière occurrence reste dans `enjeux.occurrences`. Quand cette clé ouvre un numéro supérieur, sa fiche terminale est déplacée dans `enjeux.historique_occurrences`, sous la même clé et son ancien numéro. Le lecteur métier conserve `etat: "remplacee"` pour l’ancienne référence et fournit sa fiche dans `historique` lorsqu’elle a été conservée. Cette fiche contient le statut de clôture d’origine, les mois, la date d’échéance éventuelle, les identifiants du fait causal et du dernier contexte observé ainsi que les effets traités et les identifiants des faits de suite. Les anciens formats qui ne contiennent plus la fiche remplacée donnent `remplacee` sans historique reconstruit.

Un résultat de contrat ou d’échéance s’inscrit sous son occurrence. Il indique le besoin traité, l’issue, le bénéficiaire et l’autre partie éventuelle, ainsi que les faits produits. Les faits restent dans l’histoire du monde. Leur cause et leur occurrence sont des références distinctes. Le traitement historique par échéance reste une abstraction sociale. Le lot n’identifie aucun intervenant physique lorsque le moteur n’en connaît aucun. Les dialogues et la lecture du capitaine continuent de dépendre de l’accès aux pièces selon S3. `lire_occurrence` est une lecture interne, y compris pour `historique`.

Une échéance suit son occurrence hors sélection et sa date est conservée à la clôture. Un ancien contrat ne gagne aucun droit sur une occurrence de numéro supérieur. Les effets du monde, les choix et les échéances restent gouvernés par les mêmes entrées. Ce lot n’ajoute aucune condition d’arrêt, aucun quota et aucun changement aux objets ou technologies.

## Encodage et reprise

La sauvegarde `Carriere.exporter()` encode les deux parties de l’index en un seul bloc `json-zlib-base64-1` sous `societe.enjeux.occurrences`. Le JSON interne conserve les clés, les numéros, les propriétés et leur ordre. La reprise décode le bloc avant l’activation du moteur, accepte le dictionnaire du premier lecteur et la forme plus ancienne sans registre, et refuse explicitement un bloc invalide. Les sauvegardes récentes à bloc compact requièrent un lecteur qui connaît cet encodage. La copie technique `exporter(avec_activite=False)` reste lisible en JSON ordinaire pour les calculs des clients. Les trajectoires, échéances actives, faits, rapports, contrats et appareils suivent leur persistance habituelle.

## Résultats séparés du seuil historique

Mesures sur le code `22936d43d722e9a619bc256bab5ec50ca0cf17b3`, arbre `90263cc8356a2e95153a54d8c5cf4e8e4935a6b0`. `tests.test_societe.monde(graine)` puis `mois(m, t, s, 240)`. Taille en caractères de `json.dumps(s)` et de `json.dumps(J.compacter(s))`, avec un aller-retour JSON et décompression comparés à l’état social complet. CPython 3.12.14, `PYTHONHASHSEED=42`, `QT_QPA_PLATFORM=offscreen`.

| Graine | Société brute | Société compacte | Bloc compact | Dernières occurrences | Occurrences remplacées gardées |
| --- | ---: | ---: | ---: | ---: | ---: |
| `x` | 1 467 381 | 1 047 611 | 62 377 | 1 386 | 495 |
| `y` | 1 518 079 | 1 091 874 | 63 269 | 1 376 | 525 |

L’index brut représente environ 482 000 et 489 000 caractères sur ces exécutions. L’encodage et le décodage de la photographie sociale prennent chacun entre 42 et 56 ms sur ces deux relevés locaux. Les champs sociaux hors `enjeux` sont identiques à ceux des deux sorties du premier lecteur. Les 14 échéances de chaque sortie et toutes les fiches sont identiques après décodage. La mesure porte sur l’état social, qui est une partie du fichier de carrière. Le test historique garde son assertion sur la structure sociale brute à 1 000 000 caractères. Le choix du budget technique et de son test reste soumis à S1 et S0.

Recettes sur `77d54de82d2a64124155af8e6c80e627db10d7d9`, arbre `2d1dcb1d35a72636536bfe5bf1f3a64c02992602`. Sept cas d’occurrences et six cas d’échéances réussissent en 61,126 s sous CPython 3.12.14. Aucun échec, aucune erreur et aucun ignoré. Le premier groupe couvre les trois controverses, un sinistre masqué par 160 faits, la conservation de la date après disparition de la sélection, la reprise des formats anciens, le refus d’un bloc tronqué, la liaison au fait de suite et l’ancienne mission sans effet sur la nouvelle occurrence. Le tableau à 240 mois repose sur l’arbre indiqué au-dessus, avant le raccord du fait de suite de la mission du joueur. Sur cet arbre antérieur, `tests.test_occurrences tests.test_enjeux` a aussi donné 22 réussites. Les sélections se recouvrent.

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONHASHSEED=42 QT_QPA_PLATFORM=offscreen \
  /workspace/.venv-vaisseau/bin/python -m unittest -v \
  tests.test_occurrences tests.test_enjeux.EcheancesEnjeux
```

## Passation

Le delta après le recalage `13135a4` porte la persistance et la liaison au fait de suite. S0 conserve la responsabilité de la composition S3/S5/S7 et de l’intégrale. À la composition, le contrôle du format des pourparlers de S5 doit précéder le décodage du registre et l’ouverture de la carrière. Le lecteur S3 reste responsable des droits de consultation. S1 garde l’arbitrage technique du seuil et l’avis indépendant sur les assertions.
