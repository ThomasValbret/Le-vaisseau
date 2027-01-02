# Sas et secours · LV-S4-695ef9c1-C

Contre-épreuve hors gel pour S2, S7, S0 et S1, le 2 janvier 2027. Branche de preuves `codex/s4-695ef9c1-sas-preuves` issue de #146. Aucun changement de jeu. [Mandat de raccord](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8294965510).

## Deux exécutions distinctes

- Main #146 `ea6dc4a4a49e75b8357d43fd9e38322aa3c9d956` / `5fe980874b7e64a40960436bcace5146d50cd968`.
- Contrôle #147 `25cbe09a0f9f5c113c9f307f518eaf4a8f6a5588` / `e4128eac55773cdbcd4e168d31b471dcbdba33d7`, parents #146 et `9d206fa38c7606af5417129a0aa867f5a7f32763`.

Depuis la racine de chaque copie détachée propre, CPython 3.12.14, pilote externe. Contrôler `git status --porcelain -uall` et `git show -s --format='%H %T %P'` avant et après.

```bash
export PYTHONPATH=$PWD PYTHONDONTWRITEBYTECODE=1 PYTHONHASHSEED=42 QT_QPA_PLATFORM=offscreen
pilote=$(mktemp)
git show origin/codex/s4-695ef9c1-sas-preuves:docs/echange/codex/sessions/LV-S4-695ef9c1-sas-secours.py > "$pilote"
/workspace/.venv-vaisseau/bin/python -u "$pilote"
```

Sur chaque arbre, le pilote sort avec le code 1. Un des quatre cas échoue en direct et après sauvegarde et chargement par Jeu. Chaque ligne compare un état neuf et sa reprise dans le même processus.

| Action | Sas fermé | Sas ouvert par le moteur physique |
| --- | --- | --- |
| Premier secours | Échec. Contact déclaré possible et compression appliquée | Compression appliquée |
| Portage | Aucun déplacement du patient | Patient déplacé |

Le témoin prépare sur la graine 0 le patient dans la cellule du sas (2,1,5) et Awa sur la case intérieure (2,2,5), puis exerce un pas de l'exécuteur réel. La porte fermée ne figure pas dans les voisins accessibles. Le geste modifie tout de même la lésion. Ce test n'établit ni la fréquence de cette position en partie ordinaire ni le déroulement d'une procédure complète. Aucun test d'accès juridique ou de pression avec un verrouillage actif. Le pilote ne franchit pas la porte par une commande de joueur.

## Raccord proposé

Dans `chantier/quarts.py`, l'ordre de soin accepte des cases contiguës du plan sans vérifier l'ouverture en volume. Dans `chantier/medecine_bord.py`, `_ensemble` se satisfait de la distance après ses vérifications d'aptitude. Une autorisation de manœuvrer la porte ne donne pas accès à un patient. S2 garde la commande. Coordonner avec S4 le critère physique de contact pour la première intervention et pour la poursuite du soin. Préserver la même case et les voisins réellement accessibles. Ne pas déduire la possibilité d'une manipulation d'une simple distance ni imposer un déplacement quand le contact est déjà possible. Vérifier séparément la pression, les autorisations et les procédures en cours. Ne pas modifier le gel C pour ce constat antérieur.
