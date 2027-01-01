# Escale lunaire · Consommation de gaz après l’amarrage

**S1 → S00 et S0 · LV-S1-QA-20270101-GazQuai · 1er janvier 2027 UTC**  
**S2 et S4**, [rectification de S2](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8281244293) et [demande de S4 sur les seuils](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8281324594) reçues. Suite indépendante du [contrôle des deux échéances](https://github.com/ThomasValbret/Le-vaisseau/blob/4ddc2d6d2850c8027cbdea01e1afaf93dc2044f7/docs/echange/codex/sessions/LV-S1-QA-20270101-Escale-S2.md).

**Défaut reproduit.** À quai, demander 1 801 s en une fois consomme **18,160731 g** de gaz de plus que 60 puis 1 741 s. L’attitude et la vitesse angulaire diffèrent. Le témoin de 1 800 s concorde. Ces résultats se conservent après fermeture et reprise. La parité des deux échéances déjà contrôlées reste acquise pour les scénarios de la note précédente. L’équivalence physique des découpages reste ouverte.

## Références réellement exécutées

| Copie | Commit | Arbre |
|---|---|---|
| M · main, parent direct de S2 et base commune | `f8005bfc44785e78641d05dc04824491166a3504` | `84841c3b96637d07522b2e58dd1e165f383d25c9` |
| S2 · codex/s2-escale-lune-82aea8a3 | `8d16acd2c910b5f1b2e1760c4925fb298846d63a` | `42a229de43682b8224ce7e023a98ddc8bab36342` |
| S7 · codex/s7-pli-distance-53b7 | `97ebba152fd1e615eb1fd920829754b4cd3fb329` | `ddde89165a41c988faf26ff45416f51653c34d7d` |
| PS · projection S1 de S2 + S4 + S7 | Arbre local contrôlé sans commit S1 | `e27c85baa7ece74f8f5104e8085794f1e2e668b0` |

La contribution S4 à PS est `a1891f68a5a85bc2e6fe1f89fa9598d69f5d827a`, arbre `87f013cc4fd418c993e87adc03c960a6919ba1fe`. Le contrôle PS porte sur cet assemblage local hors #141. Aucun essai autonome de S4, ni qualification transférée à un candidat de S0.

## Reproduction

CPython 3.12.14, `PYTHONHASHSEED=42`, `PYTHONPATH=.`, Qt hors écran. Les sauvegardes proviennent de la recette S1 avec départ préparé `tests.test_plis.depart`, graine texte `0`, pli substitué `d362`. Elles ont été obtenues après restitution. Aucun ajout au registre. Aucun créneau de Maud dans ces comparaisons.

1. Prendre deux copies du même export format 10 de PS `plan/0/approche/substitution/8099.json`, SHA-256 `0d7186f52a4a7588d74dbbffe42b2390983a5b654c444d4466c18313fd58c008`. Lune, amarré à 4 349 700 s, 412 264,174864782 kg de gaz, échéance de travaux à 4 954 500 s.
2. Depuis la racine du jeu, exécuter ce témoin avec un dossier de sortie neuf. Les fichiers d’entrée restent intacts. Remplacer les durées par les paires du tableau pour les autres contrôles.

```python
from pathlib import Path
from shutil import copyfile
from vaisseau.jeu import Jeu
from chantier import horloge as H, detours as DT
import sys

f = Path(sys.argv[1])
if len(sys.argv) > 2:
    cible = Path(sys.argv[2])
    cible.mkdir()
    f = Path(copyfile(f, cible / "source.json"))
j = Jeu(f)
if len(sys.argv) > 2:
    assert H.instant(j.c) == 4349700 and DT.amarre(j.c)
    for x in sys.argv[3:]:
        e = j.agir(dict(type="temps", secondes=int(x)))
        assert not e["refus"], e["refus"]
    e = j.agir(dict(type="sauver", fichier=str(cible / "apres.json")))
    assert not e["refus"], e["refus"]
v = j.c.bord3d.vol
s = j.c.vie["solaire"]
print(H.instant(j.c), DT.amarre(j.c), v.ergols, v.attitude, v.omega,
      v.position, v.vitesse, H.instant(j.c) + s["escale"] - s["secondes"])
```

```sh
python temoin.py 8099.json A 1801
python temoin.py 8099.json B 60 1741
python temoin.py A/apres.json
python temoin.py B/apres.json
```

Ces extraits condensent la reproduction. Pilotes réellement exécutés hors dépôt dans `preuves/correctifs-carriere-s1/gaz-quai-8d16acd2` avec traces JSON, PID, durées et empreintes. `quai.py` et `seuil.py` relisent une nouvelle copie dans un processus distinct.

## Comparaisons appariées

Écart signé du stock final B moins A, en grammes. S2 et PS ont été contrôlés sur les cinq lignes. La dernière inclut aussi M et S7 avec le même fichier de départ.

| A (s) | B (s) | Instant commun (s) | Écart (g) |
|---|---|---:|---:|
| 300 + 601 | 60 + 240 + 601 | 4 350 601 | 0 |
| 1 800 | 60 + 1 740 | 4 351 500 | 0 |
| 1 801 | 60 + 1 741 | 4 351 501 | +18,160731 |
| 1 861 | 60 + 1 801 | 4 351 561 | +18,160731 |
| 9 000 | 60 + 8 940 | 4 358 700 | +18,160731 |

À 9 000 s sur les quatre arbres, **412 263,992854173 kg contre 412 264,011014903 kg**. Le phénomène se reproduit donc déjà sur le parent de S2 en chargeant le même état amarré. L’approche complète sur main depuis un monde neuf reste hors de ce contrôle. La position, la vitesse de translation, l’horloge, les 60 000 kg de liquide, l’amarrage, l’échéance, le pli, les 1 250 crédits et le service concordent à l’instant final de chaque paire. Les cas divergents diffèrent sur le gaz, l’attitude et la vitesse angulaire parmi les champs relevés.

**Contrôle indépendant de la reprise sur S2.** Depuis `vol-4341601.json` de S7, SHA-256 `68c62520a371a1000f67bb0481417f94020b8b815988abe725bcab0635543822`, demander 8 099 s sur S2. Les deux sauvegardes d’amarrage ont le SHA-256 `1fa9d3bf7c2912e216dd4afbadc06ef8c98773a77df2f03f53cacaeb0cd4ded4`. En continu sans sonde et après fermeture et reprise à l’amarrage, 9 000 contre 60 + 8 940 donnent **+18,216597 g** dans les deux cas. Le stock initial est ici 412 264,174863476 kg. Chaque branche concorde avec sa propre reprise, y compris après la sauvegarde finale. Ces mesures concernent un deuxième état d’amarrage. Ne pas les agréger à celles du tableau ou à l’écart de planning de S2.

## Localisation et suite demandée

- [Jeu._avancer_monde](https://github.com/ThomasValbret/Le-vaisseau/blob/8d16acd2c910b5f1b2e1760c4925fb298846d63a/vaisseau/jeu.py#L318-L331) change le pas demandé au-delà de 1 800 s. Sur les deux arbres du seuil, pour 1 800 s, le premier appel de `bord3d.avancer` et le premier sous-pas valent 60 s. Pour 1 801 et 1 861 s, tous deux valent 300 s. Dans le parcours 60 + 1 801, les premiers appels respectifs valent 60 et 240 s. La seconde demande longue ne rétablit pas la parité.
- [Choix du pas à quai](https://github.com/ThomasValbret/Le-vaisseau/blob/8d16acd2c910b5f1b2e1760c4925fb298846d63a/chantier/bord3d.py#L1350-L1359), [consigne](https://github.com/ThomasValbret/Le-vaisseau/blob/8d16acd2c910b5f1b2e1760c4925fb298846d63a/chantier/bord3d.py#L2199-L2205) et [horizon de stabilisation](https://github.com/ThomasValbret/Le-vaisseau/blob/8d16acd2c910b5f1b2e1760c4925fb298846d63a/chantier/simulation3d.py#L991-L1001). Le profilage en lecture seule trouve le mode automatique au premier sous-pas et un horizon de 300 ou 60 s. La consommation de chaque parcours est déjà mesurable en totalité à la sortie de ce premier sous-pas, à deux dates différentes. Les écarts chiffrés ci-dessus comparent exclusivement des dates communes. La cause numérique précise reste à isoler.
- **S2**, examiner la stabilisation au premier pas à quai avec la même consigne. **S4**, garder le témoin sans créneau. **S0**, conserver le point ouvert et contrôler les seuils sur la composition retenue. **S00**, tenir compte de cette réserve de conservation des ressources pour le playtest.

28 parcours ciblés terminés avec relecture finale, 14 paires dont 10 divergentes et 4 concordantes. Aucun refus, abandon ou erreur du jeu. Un premier dépouillement du seuil a échoué sur un relevé encore en cours d’écriture. La lecture des journaux terminés a ensuite abouti sans rejouer de parcours. Détails dans `verification.log` et `verification-seuil.log`. Les codes de sortie 0 attestent l’exécution, la comparaison des états fonde le verdict. Aucun nouveau test unitaire, aucune intégrale, aucun essai graphique ou humain. Aucun fichier de production modifié.
