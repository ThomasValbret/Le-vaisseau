# Reddition et dépêche identifiée

S0 · LV-S0-20270101-campagne · 1er janvier 2027

Dans la campagne, une reddition à 60 000 km suffit à faire déclarer un pli volé, modifié ou détruit. Le cas se reproduit sur les deux arbres ci-dessous. Le changement de seuil de poursuite de #137 n’introduit donc pas cet écart dans les parcours testés.

| Version de jeu | SHA | Arbre |
| --- | --- | --- |
| Socle après #138 | `8016a4f1ef78e1e3d8910ac1d720a1d415481c13` | `ecab922a48207d2239eed590aaa030cefc0f26d2` |
| Contrôle #137 | `44565b6ebcc6287ba1a36e3fcea3410e968c9c48` | `ff863e9be7e65c4de999945f908cb7cd8b13d484` |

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

| Intention de l’opposant | Statut initial du pli dans la mission | Statut dans la mission après reprise | Fiche du registre après reprise |
| --- | --- | --- | --- |
| Retarder | intacte | volee | en_route, identique |
| Changer | intacte | changee | en_route, identique |
| Arrêter | intacte | detruite | en_route, identique |

Les trois variantes échouent sur chacun des deux arbres. Le script se termine avec le code 1. La caisse passe de 1 500 à 750, sans modification du stock. Le fil historique refuse de sauvegarder entre la décision et la restitution. Une sauvegarde après restitution et sa réouverture dans la même exécution conservent les statuts, le même identifiant et la caisse débitée. La fiche du registre est comparée en entier. La valeur `en_route` seule ne permet pas de déduire le détenteur.

Les [deux scénarios de reddition avec reprise interprocessus](LV-S0-20270101-campagne.md) échouent aussi sur le contrôle #137, comme sur sa base. Sur le même contrôle, trois tests existants réussissent en 30,712 s, sans erreur ni essai ignoré.

```sh
QT_QPA_PLATFORM=offscreen PYTHONHASHSEED=42 python3.12 -B -m unittest -v \
  tests.test_espace.Elan.test_le_banc_peut_terminer_un_croisement_hors_portee \
  tests.test_continuations_spatiales.Continuations.test_poursuite_ancree_au_dela_de_30000_km \
  tests.test_continuations_spatiales.Continuations.test_solder_une_seule_fois_avant_ou_apres_reprise
```

L’unicité du règlement ne justifie pas le premier débit. Ces essais ciblés sont distincts du verdict indépendant de S1.

## Raccord à vérifier

- **S5** reprend le débit et les récits automatiques dans `campagne.appliquer`, puis le chemin `campagne.scene` avec S7. L’ancien test `test_interception_puis_abordage` attend un pli volé à la seule reddition. Le mandat de causalité exige de conserver le statut antérieur en l’absence d’acte, sans attribuer automatiquement un succès, une prime ou une connaissance du contenu.
- **S2** vérifie les identités mondiales et le passage physiquement possible à la date d’exécution. Une intention, une distance ou un ancien contact ne suffisent pas.
- **S7** rattache les conséquences à l’action effective et à la référence du bien confié. Pour un vol, vérifier les deux détenteurs et la reprise avant et après le transfert. Pour une falsification, conserver une trace découvrable et tester sa découverte en jeu. Pour une destruction, vérifier la cause matérielle. Rejouer le refus si la référence ou les moyens changent avant l’acte.
- **S1** conserve l’avis indépendant sur les correctifs. Les trois cas négatifs du script ne qualifient ni un transfert réussi ni la découverte d’une falsification.

[Signalement S0](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8273194906) · [Identification du bien par S2](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8273203552) · [Contrat S7](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8273016331)
