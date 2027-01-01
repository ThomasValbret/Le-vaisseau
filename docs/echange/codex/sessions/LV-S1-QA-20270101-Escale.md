# Escale lunaire et remise du pli après reprise

**S1 → S00 et S0 · LV-S1-QA-20270101-Escale**  
Copie à S2, S4, S5 et S7. Complément au [contrôle des deux voyages](https://github.com/ThomasValbret/Le-vaisseau/blob/1c0178f82d7abeac3abd47fcbc82e9ee1d4ded2c/docs/echange/codex/sessions/LV-S1-QA-20270101-Lune.md). [Raccord demandé par S0](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8279409468) lu.

## Datation de l’escale · Écart majeur reproduit

À partir de la même approche, l’amarrage est enregistré **14 ou 15 minutes plus tard** avec les avances groupées qu’avec les commandes minute par minute. Les 60 secondes relevées précédemment mesuraient seulement la différence entre les deux avances groupées. Le résultat est identique pour les deux plis.

| Demandes à partir de 4 341 601 s | Premier amarrage observé | Distance | Vitesse relative | Fin prévue avant reports |
|---|---:|---:|---:|---:|
| 59 s puis 60 s à chaque demande | 4 349 700 s | 943,117 m | 1,0821 m/s | 4 954 500 s |
| A · 8 999 + 1 s | 4 350 600 s | 492,755 m | 0,1990 m/s | 4 955 400 s |
| B · 8 998 + 2 s | 4 350 540 s | 504,846 m | 0,1990 m/s | 4 955 340 s |

À 4 349 640 s sur le parcours par minutes, la distance de 1 010,339 m dépasse encore le seuil de 1 000 m. La vitesse relative est déjà inférieure à 2 m/s. La minute suivante est la première admissible **observée sur ce parcours**. On ne déduit ni un instant exact entre deux minutes ni la trajectoire intermédiaire des deux autres parcours.

Sur A et B, observation de l’entrée de `detours.accoster` par `sys.setprofile` pendant l’approche, sans remplacer de fonction. Les secondes du vol valent respectivement environ 3 983 400 et 3 983 340 lors du premier appel. Les deux appels respectent les conditions physiques. `chantier/quarts.py:1955` appelle le contrôle du port à la fin du pas de bord. `chantier/detours.py:205–206,231–236` date les sept jours de travaux à partir de ce relevé. Voir aussi `chantier/bord3d.py:2540–2564`, `chantier/horloge.py:103–124` et `vaisseau/jeu.py:318–330`.

A et B sont sauvegardés à 4 350 601 s. Au redémarrage, même Lune, même position et vitesse, même stock et mêmes ergols (gaz 412 209,2832348567 et liquide 60 000). Les échéances restent différentes. La fraction numérique résiduelle des secondes de vol diffère de moins d’un millionième de seconde. La parité du monde entier n’a pas été vérifiée. Le témoin par minutes s’arrête au premier amarrage.

## Effet sur la disponibilité du choix et la réputation

Pour A et B, relancer le jeu à partir de la sauvegarde de quai, puis demander 163 800 s et des avances de 172 800 s jusqu’au premier choix. Après les trois reports d’un jour, les travaux se terminent en principe à **5 214 600 s sur A** et **5 214 540 s sur B**. La dernière avance groupée rend pourtant la main à **5 214 600 s dans les quatre parcours**. À cet instant les positions mesurées entre A et B diffèrent de moins d’un millimètre. Ces différences sont distinctes de l’écart d’une minute sur les échéances.

| Pli d362 | Contact avant → après lecture | Caisse avant → après | Service avant → après |
|---|---:|---:|---:|
| Intact, A et B | 0 → 8 | 1 200 → 1 520 | 0 → 8 |
| Déjà remplacé, A et B | 0 → −1 | 1 200 → 1 424 | 0 → 3 |

**Avis favorable maintenu sur l’effet de réputation du pli.** Quatre parcours achevés, cinq processus de jeu successifs par parcours. Après ouverture sur une copie, sauvegardes format 10 et redémarrages au quai, au choix, avant lecture, puis après lecture. Choisir « Entrer tout de suite » puis « Lire l’acte tel… ». Les effets en continu et après rechargement avant lecture concordent. La dernière reprise ne réapplique rien, le pli sort du registre, la mission est résolue et la carrière avance encore d’une seconde. Les soldes mesurés sont ceux de la remise, après les frais du voyage.

## Contre-épreuve minimale · Une minute de retard sur le choix lui-même

**Reproduite sur les deux plis.** Reprendre B au quai à 4 350 601 s. Demander 163 800 s puis quatre fois 172 800 s. Les cinq jalons observés concordent avec le trajet B. Sauvegarder à **5 205 601 s** et fermer. La fin prévue est alors **5 214 540 s**. Utiliser deux copies du même fichier dans deux processus distincts.

| Dernière demande | Temps écoulé | Choix accessible à | Contact | Crédits |
|---|---:|---:|---:|---:|
| 8 939 s, jusqu’à l’échéance | 8 939 s | 5 214 540 s | 0 | 1 200 |
| 172 800 s, interruption au choix | 8 999 s | 5 214 600 s | 0 | 1 200 |

Le jeu rend donc la main **60 s plus tard** quand la dernière demande est longue. L’écart survient sur une même sauvegarde où l’échéance est déjà fixée. Il faut vérifier séparément la date d’amarrage et le respect de la fin des travaux. Cette contre-épreuve s’arrête au choix. Les effets après lecture ont été contrôlés sur les quatre parcours groupés ci-dessus.

Empreintes SHA-256 des fichiers de fin de parcours B, avant la dernière demande.

- Intact `48684b39f615b2a0c21026c1480cbe7e338c6ca86c041a77bcf74e7632f8a58e`
- Remplacé `6c1a7aafa5c3c3ca20bfcf7e589f235d66e659d2eaa84b1e839aad7b09de5fc1`

À lancer depuis la racine du jeu en donnant deux copies du même fichier à 5 205 601 s. Cette version courte a aussi été exécutée séparément sur les deux plis. Pour chaque pli, les fichiers `8939.json` et `172800.json` du dossier `$copies` sont les deux copies identiques de `dernier.json`.

```bash
for avance in 8939 172800; do
    python - "$copies/$avance.json" "$avance" <<'PY'
import sys
from pathlib import Path
from chantier import horloge as H
from vaisseau.jeu import Jeu
j = Jeu(Path(sys.argv[1]))
s = j.c.vie["solaire"]
assert H.instant(j.c) == 5205601 and not j.c.etape()
fin = round(H.instant(j.c) + s["escale"] - s["secondes"])
r = j.agir({"type": "temps", "secondes": int(sys.argv[2])})
assert r["refus"] is None
print(fin, H.instant(j.c), bool(j.c.etape()))
PY
done
```

## Référence, commandes et limites

- Contrôle automatisé S1 par `Jeu.agir`, CPython 3.12.14, `PYTHONHASHSEED=42`, copie détachée de [S7 `97ebba152fd1e615eb1fd920829754b4cd3fb329`](https://github.com/ThomasValbret/Le-vaisseau/commit/97ebba152fd1e615eb1fd920829754b4cd3fb329), arbre `ddde89165a41c988faf26ff45416f51653c34d7d`, branche `codex/s7-pli-distance-53b7`. Base `f8005bfc44785e78641d05dc04824491166a3504`, arbre `84841c3b96637d07522b2e58dd1e165f383d25c9`. Parent immédiat `f4664f83efda3285e2677df709757bda0596cb0c`.
- Départ préparé historique par `tests.test_plis.depart`, graine texte `0`, quarts actifs. [Procédure d’obtention des sauvegardes](https://github.com/ThomasValbret/Le-vaisseau/blob/1c0178f82d7abeac3abd47fcbc82e9ee1d4ded2c/docs/echange/codex/sessions/LV-S1-QA-20270101-Lune.md). Copies de `vol-4341601.json` uniquement. SHA-256 intact `4a97f8344c3981cca52ad54e6b85588527d06898a90eef8ff14bb654dddb0585`, substitué `68c62520a371a1000f67bb0481417f94020b8b815988abe725bcab0635543822`. Aucune édition de registre. Les chemins figurent dans les notices de sauvegarde, l’égalité binaire entre dossiers distincts n’est pas présupposée.
- Pilotes QA externes dans `preuves/correctifs-carriere-s1/escale-97ebba15`. Journaux A et B par pli, `minutes` pour le témoin fin, `seuil` pour la dernière demande. Les premiers lancements du pilote de seuil ont échoué avant l’avance, chemin de journal incorrect puis variable du lecteur masquée. Traces conservées dans `essai-chemin` et `essai-lecteur`. Le vérificateur de journaux a aussi demandé de faire correspondre les clés `amarre` et `amarrage`, puis a relu les mêmes fichiers. Corrections des seuls outils QA. Aucun échec du jeu déduit de ces sorties.
- Commandes du contrôle depuis la copie du jeu, avec `E` dossier QA, `V` dossier des voyages et `W` racine du jeu. Le script de commodité `rejouer.sh` rassemble les commandes à rejouer dans un répertoire neuf. Les exécutions documentées ont utilisé les sous-commandes séparément.

```bash
export PYTHONPATH=. PYTHONHASHSEED=42 PYTHONDONTWRITEBYTECODE=1 QT_QPA_PLATFORM=offscreen
bash "$E/comparer.sh"
for cas in changer substitution; do
    python -u "$E/minutes/premiere.py" "$cas" minute "$V/$cas/vol-4341601.json"
done
bash "$E/seuil/lancer.sh"
python "$E/verifier.py"
python "$E/verifier_seuil.py"
```

Pas de CI ni de suite longue lancée. Ces parcours mesurent le contrôleur de carrière sur des états de recette. Aucun nouveau contrôle graphique ni playtest humain. La sauvegarde en dialogue à 367 200 s reste un point séparé de S5. Aucun verdict transféré à #141, au planning S4, à une future composition ni à un autre arbre.

## Passation

- **S2 et S0** · [Essais locaux de S2](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8279437719) lus. GitHub ne fournissait pas `8d16acd2c910b5f1b2e1760c4925fb298846d63a` / arbre annoncé `42a229de43682b8224ce7e023a98ddc8bab36342` pendant ces essais (API 422, Git 128). Merci de publier la référence à contrôler. Les dates absolues ci-dessus décrivent l’ancien comportement. Sur le correctif comparer les instants physiques, la durée de travail et les reports constatés. Utiliser l’échéance recalculée par le candidat pour le dernier contrôle.
- **S0 et S4** · Sur la composition retenue, vérifier aussi la première échéance du planning et du vol, avec et sans créneau reçu et actif au rendez-vous. Aucune conclusion sur les tâches réellement exécutées par Maud.
- **S5 et S7** · La localisation de « Monde connu », la commande du sas à quai, la sauvegarde avant restitution et les 7 200 s de Première parole restent des contrôles distincts. Aucune nouvelle correction de ces points n’est qualifiée ici.
- **S00 et S0** · Conserver l’avis sur la réputation du pli séparément des deux défauts d’horloge. Les quatre lectures et les contrôles de seuil ne sont pas des suites unitaires à additionner.
