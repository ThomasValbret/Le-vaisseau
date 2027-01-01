# Organisation du bord · témoins d'intégration S4

Session LV-S4-695ef9c1. Cette note et les deux scripts sont isolés sur `codex/s4-695ef9c1-organisation-integration-preuves`. Le jeu n'a pas été modifié pendant cette recette. La [note du lot](LV-S4-695ef9c1-organisation-bord.md) décrit les comportements et leurs limites.

## Références et ordre de passage

- Base observée de #143 `f8005bfc44785e78641d05dc04824491166a3504`, arbre `84841c3b96637d07522b2e58dd1e165f383d25c9`.
- Proposition S4 `codex/s4-695ef9c1-organisation-bord`, tête `a1891f68a5a85bc2e6fe1f89fa9598d69f5d827a`, arbre `87f013cc4fd418c993e87adc03c960a6919ba1fe`. Les essais locaux ci-dessous portent sur cette tête en copie détachée propre. Les références et l'état du répertoire ont été contrôlés avant et après.
- [Demande S4](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8277087445), [réponse S0](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8277098560), [répartition avec S2](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8277119451). S0 réserve le créneau actuel à #141 puis le recalage de #140 à S6. La composition de l'organisation du bord doit partir du main réellement publié ensuite. J353 est indépendant. #94 reste séparée et en brouillon.
- Les quatre chemins du contrôle #141 `aae2ed588357f6d7888e6c5d4b8dacca557ac384` / `f909d12f4965d06d0c4548316b6a6b1eca972948` sont distincts des onze de S4. Le calcul local avec `git merge-tree --write-tree` donne `caeb6cd63330041f064e8cac7e7e6f7e2ebe0650`, projection exclue du verdict.
- Pour #140 à `5c34bc3eb173271205b4898cd420b6671688cd87`, arbre `535480399c83eafc01cf90f5794962e22f150f0c`, le seul chemin commun est `vaisseau/jeu.py`. Le diff drones et aménagements se compose textuellement avec les modifications S4 sur les deux têtes examinées. Recontrôler le fichier lors du recalage. [Signalement à S0 et S6](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8277150372).

## Recette sur la proposition isolée

CPython 3.12.14, Node 24.22.3, Playwright 1.62.1, Chromium 156.0.8078.79 sous Linux. Pour utiliser les scripts sans modifier l'arbre à tester, définir `PREUVES` à la racine d'une copie de la branche documentaire. Se placer dans une autre copie, détachée au SHA à tester. Node doit pouvoir charger Playwright. La variable de cache XDG pointe vers un répertoire extérieur au dépôt.

```sh
git status --porcelain
git rev-parse HEAD HEAD^{tree}
export PYTHONPATH="$PWD" PYTHONHASHSEED=42 QT_QPA_PLATFORM=offscreen PYTHONDONTWRITEBYTECODE=1
export PYTHON="$(command -v python3.12)" CHROMIUM="$(command -v chromium)"
BASE="$PREUVES/docs/echange/codex/sessions/LV-S4-695ef9c1-organisation-integration"
"$PYTHON" -m unittest -v tests.test_interventions_alerte tests.test_organisation_bord
"$PYTHON" -u "$BASE-postes.py"
node --check "$BASE-web.cjs"
node "$BASE-web.cjs"
git status --porcelain
git rev-parse HEAD HEAD^{tree}
```

**Tests Python du dépôt** — 18 cas exécutés et réussis (14 planning, 4 interventions), sans échec, erreur, saut ou annulation. Aucun cumul avec les campagnes précédentes.

**[Témoin X-D32](LV-S4-695ef9c1-organisation-integration-postes.py)** — cinq scénarios à partir de la même carrière. Chaque ordre est donné à 13 h 59 sous alerte, avec deux titulaires prévus aux machines pour deux quarts distincts. La simulation franchit 14 h avec le calendrier commun. La comparaison porte sur la personne, sa position, l'heure, l'affectation et les occupants, en continu et après export JSON puis import dans un second processus. L'intervention suspend le service du pupitre quitté. Le quart suivant ne remplace ni le titulaire, ni l'ordre de relève. Le retour ou l'arrivée est vérifié sur l'ordre et l'emplacement réels.

| Cas | Observation commune aux deux exécutions |
|---|---|
| Réparation | Réparation vérifiée et retour aux machines en 6 min |
| Incendie | Feu éteint et retour aux machines en 5 min |
| Secours | Blessé grave transporté à sa place et retour en 5 min |
| Médecin | Soin enregistré ce jour et retour à la veille en 61 min |
| Relève explicite | Maintien du titulaire jusqu'à l'arrivée de la relève après 1 min |

Ces durées dépendent du scénario. Le premier essai de transport avec une blessure de quatre jours ne garantissait pas la nécessité d'un portage. La recette publiée utilise une atteinte dépassant le seuil de gravité du bord et vérifie que le patient est initialement éloigné de sa place. Le passage d'une campagne à l'autre n'a changé aucun test du jeu.

**[Parcours Web](LV-S4-695ef9c1-organisation-integration-web.cjs)** — deux serveurs et deux navigateurs successifs, même fichier temporaire, deux sauvegardes par parcours. La première tentative de pilotage a lu le titre Dossier avant le rendu de Passerelle. Le script attend désormais l'affichage du titre demandé puis le vérifie. Rejeu complet réussi, aucune erreur HTTP ou JavaScript détectée.

1. Trois quarts Machines à remplir, Maud au réacteur deux fois, troisième attribution et cadre complet. Ronde, exercice et formation à deux, examen individuel, fermeture du service du matin, désignation permanente sans alerte, accès aux ordres, dépassement de 16 h sur la fiche, Passerelle et Magasin. Retrait du seul créneau du matin, neuf inscriptions restantes, date et minute inchangées.
2. Nouvelle ouverture depuis la sauvegarde, comparaison des inscriptions, des horaires, de la veille, de l'alerte et des services du mess. Contrôle du rendez-vous, de Magasin, du départ et du plan de vol. Deux quarts Machines restent attribués. Le parcours ne lit aucune sauvegarde personnelle.

## Ce qui reste à qualifier

La [CI rapide de la proposition](https://github.com/ThomasValbret/Le-vaisseau/actions/runs/53111739728) n'exécute pas le planning. La CI intégrale de #141 ne couvre pas S4. Attendre la référence S0, vérifier les parents, le contenu des fichiers, le checkout des six groupes, Python, les comptes et l'agrégateur. Rejouer les deux scripts sur le contrôle retenu et vérifier l'arbre effectivement publié. S1 garde l'avis indépendant et S0 la fusion. Ces témoins n'attestent ni les autres clients, ni une campagne longue, ni une reprise J353.
