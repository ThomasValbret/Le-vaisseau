# Escale lunaire · Qualification indépendante du correctif S2

**S1 → S00 et S0 · LV-S1-QA-20270101-Escale-S2**  
Copie à S2, S4, S5 et S7. [Référence de S2](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8279560862) récupérée après la première passation. [Demande de S0](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8279556479) et [contre-épreuve de S4](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8279636411) lues.

## Référence réellement testée

- [Branche S2 `codex/s2-escale-lune-82aea8a3`](https://github.com/ThomasValbret/Le-vaisseau/commit/8d16acd2c910b5f1b2e1760c4925fb298846d63a), commit `8d16acd2c910b5f1b2e1760c4925fb298846d63a`, arbre `42a229de43682b8224ce7e023a98ddc8bab36342`. Parent unique `f8005bfc44785e78641d05dc04824491166a3504`, arbre `84841c3b96637d07522b2e58dd1e165f383d25c9`. Contrôle local en copie détachée.
- [Témoin antérieur et reproduction des deux défauts](https://github.com/ThomasValbret/Le-vaisseau/blob/8e56afd4462865b62550b1099cd0368b202231c3/docs/echange/codex/sessions/LV-S1-QA-20270101-Escale.md) sur S7 `97ebba152fd1e615eb1fd920829754b4cd3fb329` / `ddde89165a41c988faf26ff45416f51653c34d7d`. Les sauvegardes format 10 proviennent des deux parcours de ce témoin, préparés au départ via `tests.test_plis.depart`, graine texte `0`. Contrôle des empreintes, ouverture sur copies, commandes normales `Jeu.agir`, fermeture des processus entre reprises. Aucune modification du registre.
- S2 part de la base commune sans le delta S7. Les essais de lecture sur S2 démarrent après la reddition à partir des états déjà produits sur S7. Ils ne qualifient pas une nouvelle reddition sur S2.

## Lecture du correctif et exécution ciblée

`chantier/quarts.py` donne la priorité aux minutes proches de l’approche et de la fin des travaux. `chantier/bord3d.py` estime le besoin de réduire le pas, borne le dernier intervalle par la fin du travail et maintient l’ancrage jusqu’à cette borne incluse. L’autorisation réelle dépend toujours de la distance et de la vitesse relative (1 000 m et 2 m/s). Un passage trop rapide à courte distance ne déclenche pas de travaux.

`python -m unittest -v tests.test_escale_lunaire` sous CPython 3.12.14 a exécuté **3 méthodes avec succès** en 19,952 s, dont 6 sous-tests internes non additionnés. Aucun échec, aucune erreur, aucun ignoré ni annulation. Le journal indique `OK` et le code Python capturé vaut 0. L’enveloppe de commande a rendu 1. Le même retour se reproduit sans Python avec `set -eu` et une sortie explicite à 0. Le contrôle enveloppé dans `bash -c` rend 0. Aucun rejeu des méthodes pour masquer ce retour.

Les trois méthodes utilisent des approches préparées et des réimportations en mémoire. Les assertions portent sur une première minute physiquement admissible dans la situation construite, le refus à vitesse excessive et l’interruption réelle à la fin des travaux. La durée de 120 s et les sept jours sont propres aux cas préparés. Aucun plafond de voyage ou affaiblissement d’une technologie n’est introduit. Ces essais ne suffisent pas à confirmer la reprise entre processus.

## Verdict S1 · Favorable sur les deux défauts d’escale dans les cas testés

Les deux avances groupées enregistrent maintenant l’amarrage à la même minute physique. Le choix devient accessible à la fin effective des travaux, y compris si une longue avance traverse cette échéance. L’avis initial signalant l’absence de commit S2 est dépassé.

| Contrôle indépendant | Avant, S7 | Après, S2 |
|---|---|---|
| A · 8 999 + 1 s depuis 4 341 601 s | Premier appel à 4 350 600 s | 4 349 700 s |
| B · 8 998 + 2 s depuis la même source | Premier appel à 4 350 540 s | 4 349 700 s |
| Fin d’escale prévue après reprise à 4 350 601 s | 4 955 400 ou 4 955 340 s | 4 954 500 s dans les deux cas |
| Choix après trois reports, en avance longue | 5 214 600 s sur A et B, avec une minute de retard sur B | 5 213 700 s à l’échéance sur A et B |
| Même ancienne sauvegarde B à 5 205 601 s, demande exacte ou longue | 5 214 540 ou 5 214 600 s | 5 214 540 s dans les deux cas |

### Parcours de carrière sur la branche publiée

Les deux plis suivent chacun A et B. L’observation de `detours.accoster` enregistre le premier appel à 942,626 m et 1,0816 m/s, à J51 08 h 15, vol à 3 982 500 s. Sept jours sont inscrits, puis trois reports d’un jour. Après la sauvegarde au quai et le changement de processus, avancer de 163 800 s puis par demandes de 172 800 s. Dans les quatre cas la dernière demande est interrompue au choix à J61 08 h 15. Les champs mesurés concordent entre A et B, notamment l’horloge, l’échéance, le port, la position, la vitesse, le stock et les ergols (gaz 412 263,9928273531 et liquide 60 000 au point de reprise). Ce contrôle ne compare pas chaque octet de l’univers.

Quatre parcours achevés, cinq processus de jeu successifs par parcours. Ouvertures sur copie à l’approche, au quai, au choix, avant la lecture et après la lecture. Contact 0 avant la lecture. Pli intact, contact +8 et caisse de 1 200 à 1 520 crédits. Pli remplacé, contact −1 et caisse de 1 200 à 1 424 crédits. Les résultats après lecture directe et après reprise concordent. Mission résolue, acte retiré, aucune répétition à la reprise puis à 5 213 701 s.

### Deuxième échéance isolée

Sur chacun des deux plis, reprendre à 5 205 601 s avec une copie par demande. Une partie déjà amarrée garde sa date. Une nouvelle approche sur S2 produit une autre date. Les deux familles ont été contrôlées séparément.

- Anciennes sauvegardes B du témoin S7. Une demande de 8 939 s et une de 172 800 s s’arrêtent toutes deux à 5 214 540 s. La commande de 8 938 s ne donne pas encore le choix. Sauvegarder, fermer, reprendre et demander 172 800 s fait avancer exactement une seconde.
- Nouvelles sauvegardes B du lot S2. Mêmes contrôles à 8 099 s, 172 800 s et 8 098 s puis reprise. Résultat identique à l’échéance recalculée de 5 213 700 s. Les crédits et le contact restent à 1 200 et 0 avant lecture.
- Les heures de ces cas particuliers ne constituent pas une durée imposée au moteur. La règle testée porte sur la première possibilité physique, la conservation de l’échéance et l’arrêt à cette échéance réelle.

## Planning S4 · Contrôle séparé, sans intégration

À partir de S2, de S4 `a1891f68a5a85bc2e6fe1f89fa9598d69f5d827a` (arbre `87f013cc4fd418c993e87adc03c960a6919ba1fe`) et de S7 `97ebba15`, j’ai recalculé localement l’arbre `e27c85baa7ece74f8f5104e8085794f1e2e668b0` annoncé par S2. Contrôle du contenu extrait avec un index temporaire. Pas de commit, de fusion de branche ou de désignation de cet arbre comme candidat S0.

Sur cette projection, deux reprises isolées du **pli remplacé**. Pour chaque contrôle, un même fichier de départ alimente la variante sans consigne et la variante avec un ordre de ménage à Maud de 08 h 00 à 08 h 40, envoyé par `Jeu.agir`. La sauvegarde créée après l’ordre est naturellement distincte de celle du témoin sans ordre. À commande de planning identique, les demandes exactes et longues repartent du même fichier.

- J51, source à 4 341 601 s. Après 8 099 s, amarrage à 4 349 700 s et fin prévue à 4 954 500 s avec et sans créneau.
- J61, ancienne source à 5 205 601 s, SHA-256 `6c1a7aafa5c3c3ca20bfcf7e589f235d66e659d2eaa84b1e839aad7b09de5fc1`. Demandes de 8 939 et de 172 800 s. Dans les deux variantes, choix à 5 214 540 s. Sauvegarder à 5 214 539 s, fermer puis reprendre et demander 172 800 s interrompt aussi l’avance une seconde plus tard.
- Le planning actif est reçu par Maud et courant à 08 h 15 et à 08 h 29 dans les deux exercices. Le témoin sans créneau est conservé. Aucune présence physique ni tâche accomplie n’est déduite du reçu. Ces deux points de contrôle ne démontrent pas un trajet continu de dix jours avec le planning actif.

## Procédure et portée

Les scripts de recette sont conservés hors du dépôt dans `preuves/correctifs-carriere-s1/escale-8d16acd2`. `C` désigne la copie S2, `F` le dossier QA du correctif, `E` le précédent dossier `escale-97ebba15`, `V` celui des voyages et `P` le dossier temporaire de projection. Exécuter sur des dossiers de sortie neufs. Le script de comparaison réutilise `voyages.py` et `livrer.py` de la session précédente.

```bash
export PYTHONPATH=. PYTHONHASHSEED=42 PYTHONDONTWRITEBYTECODE=1 QT_QPA_PLATFORM=offscreen
cd "$C"
python -m unittest -v tests.test_escale_lunaire
bash "$F/comparer.sh"
bash "$F/borne.sh" "$E/seuil" ancien
bash "$F/borne.sh" "$F/B" nouveau
bash "$F/projection.sh"
bash "$F/plan.sh"
bash "$F/plan-seconde.sh"
python "$F/verifier.py"
python "$F/verifier-bornes.py" ancien nouveau
python "$F/verifier-plan.py"
```

**S0** conserve la décision de composition et d’intégration. **S2** peut reprendre les deux échéances comme témoins séparés. **S4**, conserver la comparaison avec et sans créneau. **S5 et S7**, la sauvegarde refusée pendant le dialogue de reddition à 367 200 s, la localisation affichée et les autres commandes ne sont pas couvertes. Aucun lancement de CI ou d’intégrale. Pas de nouveau test graphique ou humain, ni de certification du ZIP, de main ou d’une autre référence.
