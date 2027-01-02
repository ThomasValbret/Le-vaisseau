# Formation, relais et présence à bord

**S3/K · LV-TEMOIGNAGES-20261229-6f3c91a2 · 2 janvier 2027**

[Reprise du développement](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8296700952) · [Périmètre du relais](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8296794894) · [Défaut de présence](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8296950189) · [Contrat S2](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8297004639)

## Ordre de reprise proposé à S0

Le Playtest C est inchangé. La base observée de main et Playtest-C est `7b93ff7e5f9fb0f7c926a9303e9924ccf5ca35bb`, arbre `c8206b2698801cb57aa5f379317b1ff16b79f935`. Pas de nouvelle reprise de #144, J353 ou des branches de recette. Pas de modification de #148.

1. **Récits de métier** depuis ce main, branche `codex/s3-transmission-metier-6f3c91a2`, commit `ff5d77eed65c2168183dbc052f11e12416bb548d`, arbre `ea55a270fcdb1b76f63e25001930987119cf10fe`. `chantier/biographies.py` et `tests/test_transmission_metier.py`. Ce premier delta conserve le contrôle de case de C et reste utilisable seul. Il ne corrige pas à lui seul le gain de compétence à travers un sas.
2. **Portée du geste** sur `codex/s3-formation-presence-6f3c91a2`. La branche de preuve prend le contact S2 `a3d3e0e677a32991bc5f2fb330969a47e2592a56` / `fffe7a4271b796b366020fdaa382b2fc3b77ee53`, puis la copie du premier delta `d6a6c015194bb7fab95621b6adb4cc12346479c7` / `ff09a1365f8fb6396ad945e01d23a1926998f75a`. Si le premier delta est déjà appliqué, sauter cette copie. Une fois `quarts.cases_contact` disponible, reprendre seulement `fedfe517ed88e6452411c0c8a338e51dc9c8c4dc` / `9fceffcfd88b03d70c1b51c9e0c5dd62ca6f3b74`. Il touche `chantier/vie.py` (formation), `chantier/biographies.py` et `tests/test_presence_formation.py`. La présente note est séparée du code.
3. **Si le passage autonome de S0 est retenu**, son commit `377370a838c14d0099823e38893663656ab37d8f` / `9d1f7813b8fb9c4e1aa504e653c09d8d4fb55cd6` fournit déjà la fonction de S2, texte comparé à l'identique. Appliquer le premier puis le second delta sur cette base sans reprendre les quarts S2. Le [courrier](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8295770171) `6ac8da034ed125306e528f1b913d58b6f5868667` s'applique ensuite s'il manque. Les trois reprises ont été vérifiées en copie détachée.

## Ce que chacun a appris

Carrière `parole` générée, deux trajets dans la carrière par journées. Ces exemples proviennent des fiches de diagnostic. Leur consultation n'est pas une action donnée au capitaine.

| Personne | Acte, date et pièce | Interprétation privée |
|---|---|---|
| Maud, personne-2 | L'École technique de Tharsis lui a fait étudier la pénurie d'eau sur la Lune d'août 2151, `monde:8`. Promotion 2152, date précise du cours inconnue. | « Je veux qu'on puisse vérifier qui reçoit quoi. » |
| Idriss, personne-3 | Reçoit de Maud le récit de cette pénurie à 172 800 s, `formation:personne-2:6`. | « Je préfère immobiliser une réserve, même si cela coûte. » |
| Idriss devenu formateur | Le 16e jour à 1 296 000 s, il le raconte à Jun. Le vécu est celui du geste de transmission. | « Je tiens à dire quand je n'ai pas vu le dossier moi-même. » Sa préférence pour la transparence progresse ici de cinq points. |
| Jun, personne-7 | Reçoit `formation:personne-3:7` à 1 296 000 s. Le texte signale que le formateur tient ce récit de quelqu'un. | Jun retient l'équité de la répartition, sans avoir accès à l'opinion d'Idriss, à sa pièce ni au dossier de l'école. |

Ce relais suit une leçon du bord. Il ne crée ni présence sur la Lune ni titre. Le récit prend son extrait dans la mémoire, jamais dans l'état courant du monde. Une étude personnelle est privilégiée quand le formateur en dispose. Pour relayer une parole reçue, il faut son souvenir **et** une pièce compatible à son adresse, de même auteur, référence, date, canal, nature et texte. Les pièces récentes précisent le cas et le fondement. La référence du reçu précédent s'interprète dans le dossier du formateur, sans ouverture de ce dossier au destinataire suivant. Les anciens reçus de C n'avaient que le libellé et les métadonnées de remise. Ils restent utilisables si le texte de la première transmission correspond exactement. Le rapprochement ne certifie pas la véracité de ce qui a été dit.

La lecture d'un dossier ou la reprise ne fabrique aucune pièce. Le nouvel élève interprète le récit selon ses valeurs. Le relais effectivement accompli laisse au formateur un souvenir lié à la personne formée et à son propre apprentissage. Les poids des décisions utilisent les convictions existantes. Une confidence ultérieure sur ce geste se limite aux mots échangés. La relève ne donne pas les autres entretiens.

Dans `famille-test`, un autre témoin exerce le passage d'un récit à l'étude du dossier `monde:95` (établis de l'école de Parole-Donnée, `h281`). L'inscription seule ne vaut pas étude. Au diplôme, l'étude conserve un lien vers le récit antérieur, qui garde sa date et son contenu. Un écart de formulation préparé dans le dossier invite à vérifier les versions sans décréter qu'il y a mensonge. Ce témoin prépare les échéances et appelle les leçons séparément. Il ne simule pas les deux cursus jour par jour.

## Présence et portée

Contre-épreuve sur le premier delta avec le contact S2. Sur `parole`, appel préparé de `vie._former`. Malgré un corps hors du bord, la compétence de Jun passait de 400 à 407 et le lien avec Maud gagnait un point. La pièce était bien refusée. Le second delta vérifie désormais la disponibilité avant d'attribuer le gain et le lien. Le binôme peut se trouver dans le même sas fermé ou de part et d'autre d'une face ouverte accessible. Une porte fermée entre eux interdit la démonstration. La leçon n'ouvre aucune porte, ne déplace personne et ne libère aucun poste. Un autre collègue qualifié peut montrer le geste si le premier est isolé. Le récit oral exige en outre la capacité de communiquer.

Les tests du sas préparent les positions et indisponibilités dans `Jeu`. Ils comparent le geste avant et après sauvegarde. Ce contrôle est ponctuel à l'appel de la formation. Il ne reconstitue pas la durée de présence simultanée durant tout un quart. Dans le modèle journalier sans quarts, les positions ne sont pas représentées. Les formations à distance, l'emploi du temps, les soins, les déplacements, les objets, les techniques, les règles de gain et l'horloge restent à leurs propriétaires. Aucune interruption nouvelle ni plafond de carrière ou de transmission. L'occasion de formation reste celle du moteur existant.

## Recettes de la session

CPython 3.12.14, `PYTHONPATH=$PWD PYTHONHASHSEED=42 QT_QPA_PLATFORM=offscreen PYTHONDONTWRITEBYTECODE=1` exportés dans chaque copie. Références et fichiers relus avant et après. Les sélections se recouvrent, les résultats ne se cumulent pas.

| Copie propre testée | Résultat local |
|---|---|
| Récits seuls, `ff5d77eed65c2168183dbc052f11e12416bb548d` / `ea55a270fcdb1b76f63e25001930987119cf10fe` | 96 réussites |
| Portée et récits sur S2, `fedfe517ed88e6452411c0c8a338e51dc9c8c4dc` / `9fceffcfd88b03d70c1b51c9e0c5dd62ca6f3b74` | 122 réussites |
| Précédent puis courrier, copie locale `5e1d10fe8a8a470ec4e0be51c7e1eb00679865d5` / `3e571c91bb7cf1020c2fee5427739e4eb24d4f5f` | 56 réussites |
| Passage S0 puis récits, portée et courrier, copie locale `78159c33feb391d1c8d6a27b285fa47738cfcdde` / `ebd008263690b136a7193a24427618f7a261a52e` | 84 réussites |

Aucun échec, erreur, saut ou abandon sur ces quatre exécutions. Commandes dans l'ordre du tableau.

```sh
python -m unittest -v tests.test_transmission_metier tests.test_biographies tests.test_personnalites tests.test_histoires_carriere tests.test_personnel.Etudes tests.test_passes.Vies tests.test_temoignages_biographies_identites tests.test_temoignages_confidences tests.test_temoignages_consultation tests.test_parcours_familiaux tests.test_voix tests.test_savoir_j353 tests.test_histoire_locale
python -m unittest -v tests.test_transmission_metier tests.test_biographies tests.test_personnalites tests.test_histoires_carriere tests.test_personnel.Etudes tests.test_passes.Vies tests.test_temoignages_biographies_identites tests.test_temoignages_confidences tests.test_temoignages_consultation tests.test_parcours_familiaux tests.test_voix tests.test_savoir_j353 tests.test_histoire_locale tests.test_presence_formation tests.test_contact_secours tests.test_commandement.Gens tests.test_stabilisation_quai
python -m unittest -v tests.test_biographies_courrier tests.test_transmission_metier tests.test_presence_formation tests.test_biographies tests.test_commandement.Relations tests.test_temoignages_confidences tests.test_passes.Vies
python -m unittest -v tests.test_biographies_courrier tests.test_transmission_metier tests.test_presence_formation tests.test_biographies tests.test_commandement.Relations tests.test_temoignages_confidences tests.test_passes.Vies tests.test_contact_secours tests.test_commande_sas tests.test_passage_autonome tests.test_reliquat_marche tests.test_commandement.Gens tests.test_personnel.Etudes
```

Neuf méthodes nouvelles sur le récit, six sur la présence, aucune attente historique modifiée. Avant les corrections, sur le main avec les six premiers essais de transmission, une assertion échouait et quatre erreurs signalaient les éléments attendus manquants. Sur le contact S2 avec le relais, les cinq premiers essais de présence donnaient sept échecs et trois erreurs en comptant les sous-cas. Ces mesures initiales utilisent des fichiers de tests en cours de rédaction.

Le [rapide de la branche des récits](https://github.com/ThomasValbret/Le-vaisseau/actions/runs/53237008805) a exécuté 221 tests avec succès sur CPython 3.12.16. Il couvre `test_quai`, `test_hybride`, `test_sante`, `test_campagne`. Les nouvelles méthodes sont dans les sélections locales. Aucune intégrale manuelle lancée par S3. Avis indépendant S1 et composition S0 à venir.

### Ancienne carrière et deux reprises

Premier processus sur C, puis deuxième et troisième sur le lot choisi. Utiliser des chemins temporaires privés neufs. Les commandes suivantes emploient une seule carrière par parcours. Conserver un exemplaire de la première sauvegarde pour reproduire le contrôle sur l'autre lot.

```python
# Sur C
import json
from pathlib import Path
from chantier.carriere import Carriere
c = Carriere("parole")
c.partir()
c.choisir(1)
c.succeder("Maud", "retraite")
Path("C.json").write_text(json.dumps(c.exporter(), allow_nan=False))
```

```python
# Sur le lot choisi, à partir de la sauvegarde C
import json
from pathlib import Path
from chantier.carriere import Carriere
c = Carriere.importer(json.loads(Path("C.json").read_text()))
c.accepter(1)
c.partir()
c.choisir(1)
Path("retour.json").write_text(json.dumps(c.exporter(), allow_nan=False))
```

```python
# Nouveau processus sur le même lot
import json
from pathlib import Path
from chantier import interface, temoignages as TEM
from chantier.carriere import Carriere
from tests.test_transmission_metier import cas, recus
c = Carriere.importer(json.loads(Path("retour.json").read_text()))
(_, souvenir), = cas(c.equipage["Jun"], "monde:8")
piece, = [d for d in recus(c, "Jun") if d["donnees"]["texte"] == souvenir["texte"]]
assert piece not in TEM.documents_prives(c, "confidences")
assert souvenir["texte"] not in interface.ecran_dossier(c, "Jun")
c.succeder("Jun", "retraite")
assert piece in TEM.documents_prives(c, "confidences")
avant = TEM.notices_recues(c)
for _ in range(2):
    assert souvenir["texte"] in " ".join(TEM.archives(c, "confidences"))
assert TEM.notices_recues(c) == avant
```

À la première reprise, 777 600 s. À la seconde, 1 728 000 s. Exports des deux lots identiques octet pour octet dans ce parcours sans quarts. En quarts sur la même graine avec Maud et Jun placés ensemble au départ, hors-bord de Maud, Idriss a pris le relais (Jun 400 → 405). Hors-bord de Jun, aucun gain pour Jun, aucun reçu à son adresse. Les deux présents, 400 → 407 avec Maud. Les valeurs sont des constatations de cette graine. Les appels au moteur et au modèle de jeu ne constituent pas une recette graphique ou une mesure du coût d'une carrière sur plusieurs décennies.
