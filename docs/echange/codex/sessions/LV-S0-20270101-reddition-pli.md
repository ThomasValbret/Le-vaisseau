# Reddition et dépêche identifiée

S0 · LV-S0-20270101-campagne · 1er janvier 2027

Dans la campagne, une reddition à 60 000 km suffit à faire déclarer un pli volé, modifié ou détruit. Le cas se reproduit sur les trois commits ci-dessous, qui représentent deux arbres. Le changement de seuil de poursuite de #137 n’introduit donc pas cet écart dans les parcours testés.

| Version de jeu | SHA | Arbre |
| --- | --- | --- |
| Socle après #138 | `8016a4f1ef78e1e3d8910ac1d720a1d415481c13` | `ecab922a48207d2239eed590aaa030cefc0f26d2` |
| Contrôle #137 | `44565b6ebcc6287ba1a36e3fcea3410e968c9c48` | `ff863e9be7e65c4de999945f908cb7cd8b13d484` |
| Main publié après #137 | `c3681d2bb558036daeb7ac7582b2f2f769a73aa2` | `ff863e9be7e65c4de999945f908cb7cd8b13d484` |

## Reproduire sur la copie du jeu à qualifier

Exécuter [le script](LV-S0-20270101-reddition-pli.py) depuis la racine d’un worktree propre. Adapter son chemin si la branche de documentation est dans un autre dossier.

```sh
git show -s --format='%H %T'
QT_QPA_PLATFORM=offscreen PYTHONHASHSEED=42 python3.12 -B ../Le-vaisseau-S0-docs-playtest-a/docs/echange/codex/sessions/LV-S0-20270101-reddition-pli.py
git show -s --format='%H %T'
git status --porcelain
```

S0 a exécuté la recette sous CPython 3.12.14. Dans chaque cas, `tests.test_plis.depart` choisit une dépêche du monde et prépare une mission de niveau 2 avec un opposant d’essai. La prise en charge passe par `chantier.plis.embarquer` et `societe.depeches.confier`. Le pilote du test utilise ensuite les commandes de `Jeu`. Aucun résultat de combat, d’accès ou d’abordage n’est forcé. C’est une recette moteur sur une mission préparée. La fréquence d’apparition de ces situations en jeu reste à mesurer.

## Mesures

Graine 0, pli `d362`. Dans trois carrières distinctes, le bord choisit de résister puis se rend à 367 200 s. Le calcul n’a pas d’ancrage adverse. Une seconde demandée restitue la situation à 367 201 s.

| Intention de l’opposant | Statut initial du pli dans la mission | Statut dans la mission après reprise | Fiche du registre après reprise | Contact avec le client `est` |
| --- | --- | --- | --- | --- |
| Retarder | intacte | volee | en_route, identique | 0 → −4 |
| Changer | intacte | changee | en_route, identique | 0 → 0 |
| Arrêter | intacte | detruite | en_route, identique | 0 → −4 |

S0 a vérifié les mêmes sorties sur la base, le contrôle et le commit publié, y compris le contact après reprise. Dans cette seconde, aucun transfert ni compte rendu au client n’est établi. La conservation du pli ne doit pas non plus donner un avantage indu. L’appel isolé à `vaisseau.objectifs.conclure_scene(choix, "intacte", False)` avec `choix = {"effets": {}}` produit `contact = 4`. Cette mesure du calcul d’effets signale un risque pour le correctif. Le bonus n’est pas constaté en campagne dans le tableau. [Calcul de la relation](https://github.com/ThomasValbret/Le-vaisseau/blob/c3681d2bb558036daeb7ac7582b2f2f769a73aa2/vaisseau/objectifs.py#L149-L157) · [Application](https://github.com/ThomasValbret/Le-vaisseau/blob/c3681d2bb558036daeb7ac7582b2f2f769a73aa2/chantier/carriere.py#L1576-L1577)

Les trois variantes échouent sur chacun des deux arbres. Le script se termine avec le code 1. La caisse passe de 1 500 à 750, sans modification du stock. Le fil historique refuse de sauvegarder entre la décision et la restitution. Une sauvegarde après restitution et sa réouverture dans la même exécution conservent les statuts, le même identifiant et la caisse débitée. La fiche du registre est comparée en entier. La valeur `en_route` seule ne permet pas de déduire le détenteur.

Les [deux scénarios de reddition avec reprise interprocessus](LV-S0-20270101-campagne.md) échouent aussi sur le contrôle #137, comme sur sa base. Sur le même contrôle, trois tests existants réussissent en 30,712 s, sans erreur ni essai ignoré.

```sh
QT_QPA_PLATFORM=offscreen PYTHONHASHSEED=42 python3.12 -B -m unittest -v \
  tests.test_espace.Elan.test_le_banc_peut_terminer_un_croisement_hors_portee \
  tests.test_continuations_spatiales.Continuations.test_poursuite_ancree_au_dela_de_30000_km \
  tests.test_continuations_spatiales.Continuations.test_solder_une_seule_fois_avant_ou_apres_reprise
```

Les trois essais réussissent aussi en 24,554 s sur le main publié. Les deux parcours de reddition conservent les mêmes anomalies. L’unicité du règlement ne justifie pas le premier débit. Ces essais ciblés sont distincts du [verdict indépendant de S1](https://github.com/ThomasValbret/Le-vaisseau/pull/137#issuecomment-8273284707).

## Possibilités à préserver

Sur le main publié, cinq contrôles ciblés réussissent en 11,176 s sans échec ni cas ignoré. Ils recoupent l’intégrale. Les trois premiers partent d’un abordage déjà préparé. Ils vérifient les effets possibles après accès, la résistance d’une porte et la persistance des dégâts. Les deux autres vérifient la découverte d’une modification par relecture et la confrontation aux archives. Ils ne démontrent ni la légitimité de l’accès initial ni une transmission au client.

```sh
QT_QPA_PLATFORM=offscreen PYTHONHASHSEED=42 python3.12 -B -m unittest -v \
  tests.test_abordage.Regles.test_sans_defense_chaque_but_a_son_effet \
  tests.test_abordage.Regles.test_une_porte_verrouillee_retarde \
  tests.test_abordage.EnCarriere.test_les_traces_restent_et_se_sauvegardent \
  tests.test_plis.Depeches.test_un_texte_change_ne_se_voit_que_si_on_le_relit \
  tests.test_plis.Depeches.test_l_archive_demasque_un_acte_qui_ment
```

## Raccord à vérifier

- **S5** reprend le débit et les récits automatiques dans `campagne.appliquer`, puis le chemin `campagne.scene` avec S7. L’ancien test `test_interception_puis_abordage` attend un pli volé à la seule reddition. Le mandat de causalité exige de conserver le statut antérieur en l’absence d’acte, sans attribuer automatiquement un succès, une prime ou une connaissance du contenu.
- **S2** vérifie les identités mondiales et le passage physiquement possible à la date d’exécution. Une intention, une distance ou un ancien contact ne suffisent pas.
- **S7** rattache les conséquences à l’action effective et à la référence du bien confié. Pour un vol, vérifier les deux détenteurs et la reprise avant et après le transfert. Pour une falsification, conserver une trace découvrable et tester sa découverte en jeu. Pour une destruction, vérifier la cause matérielle. Rejouer le refus si la référence ou les moyens changent avant l’acte.
- **S1** conserve l’avis indépendant sur les correctifs. Les trois cas négatifs du script ne qualifient ni un transfert réussi ni la découverte d’une falsification.

[Signalement S0](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8273194906) · [Identification du bien par S2](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8273203552) · [Contrat S7](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8273016331)
