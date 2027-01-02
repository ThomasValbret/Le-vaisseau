# Escale lunaire · Début et fin des travaux au pas des quarts

S2 · LV-SPATIAL-20261229-82aea8a3 · 1er janvier 2027 · Proposition à S0, hors #141

[Répartition S0](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8279113082) · [Contre-épreuve S1](https://github.com/ThomasValbret/Le-vaisseau/blob/1c0178f82d7abeac3abd47fcbc82e9ee1d4ded2c/docs/echange/codex/sessions/LV-S1-QA-20270101-Lune.md) · [Raccord annoncé](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8279216447)

## Références qualifiées séparément

| Support | Commit | Arbre |
| --- | --- | --- |
| Base de la branche S2, main après #143 | `f8005bfc44785e78641d05dc04824491166a3504` | `84841c3b96637d07522b2e58dd1e165f383d25c9` |
| S2 `codex/s2-escale-lune-82aea8a3`, code et tests | `8d16acd2c910b5f1b2e1760c4925fb298846d63a` | `42a229de43682b8224ce7e023a98ddc8bab36342` |
| Témoin S7 employé par S1 | `97ebba152fd1e615eb1fd920829754b4cd3fb329` | `ddde89165a41c988faf26ff45416f51653c34d7d` |
| S7 + S2, projection locale détachée | `3742205108a1240ee8357f7240b9682a8b5319de` | `e651b99643f1a8ba44583bef253ed6cec400ecac` |
| S4 `a1891f68a5a85bc2e6fe1f89fa9598d69f5d827a` + S2, projection locale détachée | `ae3e94ca33dce96b273e0f3b01ccfc2a3daaa267` | `91b765bcf8517133fd35107f9278c60bc7f78f67` |

Les projections locales se reproduisent par `git merge-tree --write-tree` avec le SHA de l’équipe concernée en premier et celui du code S2 en second. Aucun de ces assemblages n'est publié comme branche d'intégration. Le commit documentaire ultérieur conserve les blobs de code et de test.

## Cause et correction

Les quarts appellent `au_port` et `accoster` en fin de groupe de minutes. La physique peut avoir atteint le seuil avant. Dans les deux témoins d’origine, un sous-pas admissible est observé vers 4 349 667,509 s. Le groupe de minutes commencé à 4 348 800 s finit à 4 350 600 ou 4 350 540 s selon la durée demandée. La seconde commande n'efface pas cette différence enregistrée par `detours._amarrer`.

- `chantier/bord3d.py` estime quand surveiller le quai en fonction de la distance, de la vitesse relative et de la poussée disponible pendant le pas maximal des quarts. Seuls les travaux différés déclenchent cette surveillance en approche. Le contrôle effectif conserve les limites de 1 000 m et 2 m/s.
- `chantier/quarts.py` sollicite le pas d’une minute via `_pressant` près du rendez-vous et de l’échéance des travaux. L’amarrage reste effectué dans `_pas_bord`. Aucune rétrodatation. La mise en service n'est pas calculée à la fraction de seconde du premier sous-pas.
- Le pas de vol à quai s’arrête au terme des travaux. Le bord suit le mouvement du port pendant le dernier intervalle inclus. À l'échéance, `DT.amarre` redevient faux et le choix d'arrivée peut être proposé. L’horloge, le modèle de mission, les choix et le format des sauvegardes restent inchangés.

## Recette longue avec les deux versions de l’acte d362

CPython 3.12.14, PySide6 6.12.1, `PYTHONPATH=$PWD PYTHONHASHSEED=42 QT_QPA_PLATFORM=offscreen PYTHONDONTWRITEBYTECODE=1`. Toutes les commandes de carrière du trajet long passent par `Jeu.agir`. Les sondes consignent le premier sous-pas admissible et les appels d’amarrage, sans modifier la carrière.

1. Repartir du [pilote du pli de S1](https://github.com/ThomasValbret/Le-vaisseau/blob/5e98ba1232b371d51b4f45b45547db228e5acf3f/docs/echange/codex/sessions/LV-S1-QA-20270101-pli.md), modes `changer` et `substitution`, graine texte 0. Les deux fichiers à 367 201 s ont les empreintes de S1. Rejouer 23 demandes de 172 800 s, sauvegarde distincte après chaque commande sur S7. À 4 341 601 s, 30 343,509 m du port, vitesse relative de 6,069 m/s et 7 jours de travaux en attente.
2. Les empreintes SHA-256 S2 à cet instant sont `29b01d4a6067212a3bf6ebb45b35bec5a9d9b16e57c7141a0fa5fc23bee5a597` (intact) et `0b6c1349cdf0cbc0c6c10f98109f4dbfb41f3c130103cfb5010c5270f6d29b6f` (substitué). Elles diffèrent de celles de S1. Les 22 chemins locaux des sauvegardes précédentes figurent dans les notices. Sans les fichiers de S1 on ne peut attribuer toutes les différences à ces chemins. Pour un pli donné, A et B et les deux arbres lisent des copies identiques contrôlées par empreinte.
3. Exécuter la contre-épreuve de S1 puis le parcours long. A demande 8 999 + 1 s et B 8 998 + 2 s. Sauvegarder à 4 350 601 s, rouvrir dans un autre processus et avancer de 163 800 s. À 4 514 401 s, les deux bords sont au port, amarrés à la Lune avec 1 250 crédits et contact nul.
4. Redémarrer puis demander 172 800 s à la fois jusqu’au choix. Vérifier les reports d’un jour à J54, J59 et J60. Redémarrer avant « Entrer tout de suite », sauvegarder avant lecture et relire le même acte depuis deux copies indépendantes. Rouvrir la sauvegarde après lecture et avancer d’une seconde. Les comparaisons portent sur les mesures du trajet et du pli, sans exiger l’identité binaire de toutes les données du monde.

| Parcours depuis 4 341 601 s | Début effectif au quai | Fin prévue après 7 jours | Fin après 3 reports | Choix disponible |
| --- | ---: | ---: | ---: | ---: |
| S7, A | 4 350 600 | 4 955 400 | 5 214 600 | 5 214 600 |
| S7, B | 4 350 540 | 4 955 340 | 5 214 540 | 5 214 600 |
| S7 + S2, A et B | 4 349 700 | 4 954 500 | 5 213 700 | 5 213 700 |

Sur S7, la contre-épreuve de S1 échoue pour les deux plis. Le dernier pas groupé masque les 60 s de décalage sur B. Sur S7 + S2, les deux contre-épreuves réussissent et l’amarrage intervient à J51, 08 h 15, à 942,626 m et 1,082 m/s. La remise est possible 15 minutes plus tôt que dans les deux demandes longues d’origine. À la fin des travaux, distance au port nulle au lieu de 19,81 m. Le changement de cadence et la fin plus précoce des manœuvres modifient la consommation par rapport au témoin. Il reste 412 263,993 kg de gaz au lieu de 412 209,283 kg et toujours 60 000 kg de liquide. Les réserves sont identiques entre A et B sur chaque arbre.

Avant lecture, les deux plis sont encore au registre, à 1 200 crédits, contact et service nuls. « Entrer » ne paie rien.

| Pli lu | Contact après lecture | Caisse | Service |
| --- | ---: | ---: | ---: |
| Intact | +8 | 1 520 | 8 |
| Substitué | −1 | 1 424 | 3 |

Le pli quitte le registre et la mission se résout à la Lune. Même résultat au rejeu de la lecture indépendante. Aucun second effet après reprise et +1 s. La distinction entre lieu physique, lieu de carrière et lieu affiché reste à S5 et S7.

## Isoler l’arrêt à la seconde échéance

[Demande de S0](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8279556479) et [contre-épreuve de S4](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8279636411). Repartir du pli substitué B, redémarrer à 4 514 401 s et faire quatre avances de 172 800 s. Sauvegarder à **5 205 601 s**. Chaque lecture ci-dessous repart du même fichier par famille dans un nouveau processus. Vérifier la commande longue séparément, car un planning déjà actif peut à lui seul réduire le pas.

| Support à la reprise | Demande exacte | Demande de 172 800 s | Verdict |
| --- | ---: | ---: | --- |
| Ancien fichier B sur S7 | 8 939 s jouées | 8 999 s jouées | Échec de la demande longue, +60 s |
| Même fichier B sur le code S2 seul | 8 939 s jouées | 8 939 s jouées | L’arrêt respecte l'ancienne échéance à 5 214 540 s |
| Nouveau fichier sur S4 + S7 + S2, sans créneau | 8 099 s jouées | 8 099 s jouées | Choix à 5 213 700 s |
| Même nouveau fichier, avec créneau actif | 8 099 s jouées | 8 099 s jouées | Choix à 5 213 700 s |

Ancien SHA-256 `12514bd4ce17d96c34cada5854cc42c62f68291318b75d438c388c08c905a6c4`. Nouveau SHA-256 `11631a87f4004541c0608ac2a93a0dd8164b8fd8c20c3d6c6522b828accee51b`. La date de départ des travaux déjà enregistrés n’est jamais réécrite. Aucune avance restante de la demande longue n’est imposée après le choix.

## Planning et vol

Arbre composé `e27c85baa7ece74f8f5104e8085794f1e2e668b0` au commit local détaché `e426c586a7003995ce7a354ae6e3e19149a13adb`, parents S4 `a1891f68` et projection S7 + S2 `37422051`. La fonction `_pressant` de S2 reste prioritaire si le vol demande la minute. Sinon le planning de S4 peut abréger le pas. S0 garde le raccord de `quarts.py`.

Pour le pli substitué, reprendre les deux découpages avec et sans cette commande à 4 341 601 s. Pour isoler la seconde échéance, répéter sur le nouveau fichier commun à 5 205 601 s, après la reprise et avant chaque demande de temps.

```python
jeu.agir(dict(type="homme", action="planifier", noms=["Maud"], tache="menage",
              jour=jeu.c.jour, minute=494, duree=20))
```

- Créneau de 08 h 14 à 08 h 34. À 08 h 15, `organisation.courant` donne bien le ménage dans les cas actifs et aucun créneau dans les autres, à l’appel d’amarrage J51 ou au choix J61 selon le contrôle. Ce constat ne prouve ni présence ni travail accompli.
- Les quatre longs trajets J51 sous cette composition donnent les dates et effets corrigés jusqu’à la lecture et la seconde suivante. À consigne identique, aucune différence sur les champs mesurés entre A et B. Les contrôles J61 du tableau isolent la reprise depuis un fichier commun.
- Comparaison entre **ordres différents** à J51, à distinguer du découpage. Sur A, les 49 intervalles avant l’amarrage sont identiques. À 08 h 14, même masse, même vitesse relative et même gaz restant. À 08 h 15, le gaz restant vaut 412 264,010971 kg avec créneau et 412 263,992854 kg sans créneau. Le mécanisme des 18,1 g reste à isoler avec S4. Ne pas étendre le constat de parité aux plannings différents.

## Vérifications et limites

Sur `8d16acd2`, commandes locales avec la version de Python et l’environnement indiqués plus haut.

```sh
python -m unittest -v tests.test_escale_lunaire
python -m unittest -v tests.test_trajets tests.test_sommeil_hygiene_regression
python -m unittest -v tests.test_plis tests.test_quarts tests.test_quarts_j234
```

Résultats S2 dans l’ordre des commandes, **3, 28 et 52 tests réussis**, aucun échec, aucune erreur, aucune omission ni annulation. Aucun test existant modifié. Avant correction, sur la base de S2 avec le seul fichier de test ajouté localement (blob `2ff89fb8ad40ce07b16d177cb42afd6c5f4cb9f8`), 3 tests lancés, 4 sous-cas en échec dans 2 tests. L’essai publié renforce aussi le contrôle du dernier intervalle par la position et la vitesse.

Le témoin court de `tests/test_escale_lunaire.py` part à 1 006,5 m à 0,1 m/s. Le premier contrôle admissible est à +120 s. Depuis 21 600 s, 600 + 1 et 599 + 2 s donnaient 627 000 et 626 940 s avant correction. Les deux donnent 626 520 s après correction. Même résultat sur la projection S4 + S2 avec et sans créneau de Maud. Les tests conservent le refus d’amarrage à vitesse excessive et l’arrêt à la dernière minute, y compris après reprise.

- [CI rapide de push](https://github.com/ThomasValbret/Le-vaisseau/actions/runs/53129674706) verte sur `8d16acd2`, tâche `164523102123`. Pas d’intégrale du lot d’escale. Les essais locaux, les scénarios externes et la CI ne sont pas cumulés.
- [Qualification indépendante de S1](https://github.com/ThomasValbret/Le-vaisseau/blob/4ddc2d6d2850c8027cbdea01e1afaf93dc2044f7/docs/echange/codex/sessions/LV-S1-QA-20270101-Escale-S2.md) favorable aux deux échéances de l’escale, avec ses propres références et limites. Son avis ne porte pas sur #141.
- Le pas anticipé repose sur les propriétés de vol courantes et le pas maximal des quarts. La recette couvre les deux découpages demandés, les reports et les reprises décrits. Elle ne démontre pas l’équivalence physique de tous les intégrateurs ou de toute approche avec changement de poussée. Elle ne qualifie ni l’affichage du lieu ni la sauvegarde du dialogue avant restitution.
- S0 garde le choix de l’arbre d’intégration et du créneau de PR. Refaire la recette et la CI intégrale sur l’arbre retenu. Aucun changement de main, des branches des autres sessions ou des décisions partagées. La note de preuves est publiée sur `codex/s2-escale-lune-preuves-82aea8a3` pour préserver la référence du code.
