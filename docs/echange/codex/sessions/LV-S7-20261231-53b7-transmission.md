# H2 S7 · Qui fonde la maison et qui en répond ensuite

LV-S7-20261231-53b7 · `codex/s7-transmission-53b7` · Proposition métier pour S0 et S1

- [Reprise du développement décidée par le responsable](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8296700952). L'histoire institutionnelle et les missions évoluent dans le monde commun. Les tests de conservation ne figent pas un effectif mondial.
- Base publiée #147, commit `7b93ff7e5f9fb0f7c926a9303e9924ccf5ca35bb`, arbre `c8206b2698801cb57aa5f379317b1ff16b79f935`. H1, le registre d’occurrences, les mesures politiques et les noms d’organismes sont déjà présents. Aucun de ces lots n'est à réappliquer.
- [Métier et tests](https://github.com/ThomasValbret/Le-vaisseau/commit/a8c0b2812cbe5196b6bf76c466ab081babfe6255), commit `a8c0b2812cbe5196b6bf76c466ab081babfe6255`, arbre `b1c94a26a03a88ed78e88ef741ecebf7e57ae36f`. La note et le pilote de reprise viennent ensuite. [Contrat annoncé](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8297043124). Intégration par S0, revue indépendante sollicitée auprès de S1. Aucun changement de la livraison C ou de #148.

## Ce qui change

Dans `societe/volontes.py`, une initiative vient d'une personne identifiée. En plus de la rupture culturelle historique, une personne peut répondre à un manque dans sa région peuplée si son métier et la direction qu'elle poursuit le permettent. L'absence d'une banque, par exemple, ne suffit pas à en faire apparaître une. Les créations concurrentes par rupture restent possibles. Le faible nombre de maisons ne finance plus à lui seul un remplacement. Ni le seuil de 85 ni celui de 130 ne gouverne désormais les fondations.

Le fondateur quitte son institution et devient dirigeant. Sur ses 30 unités engagées, 25 vont à la nouvelle caisse et 5 sont consommées en frais. Une scission par manque de cohésion demande un membre sur place qui engage jusqu'à 25 de sa propre fortune. La caisse d'origine ne finance aucune de ces deux opérations. Le prénom peut être distingué même après épuisement des formes disponibles pour un patronyme imposé (`societe/ames.py`). L'identité reste le numéro de personne.

Dans `societe/communautes.py`, la création en cours de partie vérifie une place disponible et la population de départ avant d'inscrire une institution. Le verrou de 128 disparaît. Les communautés initiales conservent leur ordre de tirage. Les populations sont encore agrégées. Le budget communautaire et le déplacement ne décrivent pas une collecte individuelle ou une traversée physique.

L'autonomie à 100 d’un habitat habité, fonctionnel et public peut mener à son indépendance même sous 3 000 habitants. La nouvelle commune conserve habitat, machines et réserves et démarre sans prélèvement sur la caisse précédente. La formulation de l'alerte de liquidités n'affirme plus l'existence de créanciers sur cette seule base. La clé historique `dette|…` reste compatible. Les frais, montants, conditions et priorités de cette proposition sont à qualifier, sans nouvel arbitrage de conception.

Dans `societe/apprentissage.py`, la convention en cours prend fin au changement de tutelle. Seul un accord encore valide juste avant le changement reçoit l'indépendance comme cause supplémentaire. Dans `societe/evenements.py`, les deux parties de la nouvelle affaire sont la commune et l'ancienne institution. Un repreneur n'hérite pas du contrat. Un besoin étranger au camp ne peut produire d'effet. Dans `societe/enjeux.py`, le terme de l'indépendance suit ses dix mois historiques, même hors sélection. Un terme naturel ne crée ni vaisseau ni intervention. Les échéances antérieurement enregistrées restent en place.

## Contrat et portée

- S3/K et S4 peuvent interroger `societe.origines.institutions(s, m, *, debut, fin, region=None, institution=None, habitat=None, dirigeant=None)`. Mois inclusifs, au plus le mois courant. Le filtre d'institution inclut son rôle d'origine ou de repreneur. Le filtre de dirigeant désigne celui inscrit à la fondation. L'absence d'un acte ancien ne justifie aucune attribution rétrospective. Le lecteur H1 `contextes` reste distinct et compatible.
- Les actes résident dans `m["faits"]`. Une fiche contient `reference` de la forme `monde:1346`, `fait`, `type`, `mois`, `region`, `institution`, `texte`, `provenance`, `visibilite` et une référence `occurrence` ou `None`. Le reste dépend de l'acte. Une dissolution conserve le lien `fondation` si connu et le `repreneur`. Ce lien n'identifie pas la cause de la disparition. L'acte garde son premier dirigeant, même après décès ou succession.
- S5 et S3 gardent l'accès par les observations et rapports effectivement reçus. La projection interne des faits publics n'établit ni présence sur place, ni formation personnelle, ni connaissance du capitaine. Aucune injection dans le client ou dans un dossier individuel du bord.
- S6 conserve l'autorité sur les objets. Aucune création de pièce à partir des jours de réserve. Aucun changement d'arme, de technologie, d'horloge, d'accès à une commande ou de condition d'arrêt du monde. S0 peut reprendre le commit métier entier sur le socle indiqué. Aucune dépendance au travail concurrent sur les fenêtres ou le contact.
- S1 est invité à examiner `tests/test_transmission_institutions.py` et `tests/test_volontes.py`. L'ancienne fourchette de 80 à 135 à quarante ans cède la place à l'inscription régionale, au rattachement des dirigeants et à l'ensemble des paires d'entente. Les gardes sur les propriétaires, la santé et les effets historiques sont conservées.

## Limites à reprendre

Le minimum local de trois organismes dans `intouchable`, le financement collectif, la liquidation des dettes, la sélection de quatorze autres affaires et les résolutions abstraites des autres types restent à traiter séparément. La matrice des ententes croît avec les paires d'organisations. Aucune promesse de coût constant. Un monde repris garde ses faits et identifiants. Ses développements futurs peuvent diverger en fonction des décisions et des nouveaux tirages. Les contrôles portent sur l'ordre des données effectivement sauvegardées par le jeu.

## Pilote de reprise

[Le pilote](LV-S7-20261231-53b7-reprise-transmission.py) utilise un répertoire neuf et un processus par étape. Seules les commandes de recrutement, d'acceptation et de sauvegarde passent par `Jeu.agir`. La reprise passe par `Jeu(fichier=…)`. Les 30 jours à quai utilisent `Carriere.passer`. La revendication à 100 est préparée sur les deux parcours. Le mois suivant, sa conséquence est calculée. Ne pas exécuter avec les assertions Python désactivées.

Depuis la branche avec la note, avec `BASE` pointant sur une copie propre de #147 et le Python du projet dans le PATH, exécuter

```sh
export PYTHONHASHSEED=42 QT_QPA_PLATFORM=offscreen PYTHONPATH=.
pilote="$PWD/docs/echange/codex/sessions/LV-S7-20261231-53b7-reprise-transmission.py"
essai=$(mktemp -d)
(cd "$BASE" && python "$pilote" "$essai" base)
python "$pilote" "$essai" continu
python "$pilote" "$essai" reprise
python "$pilote" "$essai" relire
```

Le témoin continu utilise une génération neuve du lot. Sur le trajet repris, les appels de génération `histoire.nouveau` et `reseau.origines` sont interdits à l'ouverture des deux fichiers. Comparaison des horloges, identifiants du bord et de ses personnes, monde et société, contrat et deux occurrences. Aucune conclusion sur deux contrôleurs concurrents, le rendu des clients ou le règlement des autres missions.

## Mesure sans joueur

Lancer séparément sur les deux références. Les mois mesurés sont des mois écoulés depuis le départ du témoin de simulation. Les actes sont datés en mois absolus du monde.

```python
import json
import resource
import time
from tests.test_societe import monde, mois

m, t, s = monde("long")
duree = 0
avant = 0
for n in (0, 60, 120, 240, 360, 480):
    d = time.perf_counter()
    if n:
        mois(m, t, s, n - avant, lieu=None)
    duree += time.perf_counter() - d
    avant = n
    volume = len(json.dumps([m, s], ensure_ascii=False, separators=(",", ":")).encode())
    print(n, len(s["orgs"]), len(s["ames"]), len(s["ententes"]), len(m["faits"]),
          volume, duree, resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
for acte in m["faits"]:
    if acte.get("institution") == "o1194":
        print(acte)
```

## Observations S7

**Carrière pallas.** Sur C, sauvegarde par Jeu à 21 600 s après acceptation de l'inspection `f36/1` de la fabrique à Entrepôt, sur la Lune. Reprise avec le lot. Au mois 142, l'habitat `h234` passe de `selene` à `o352` sous la direction de `p353`. Le fait 43 de retrait de l'accord de formation en contrôle dimensionnel conserve ses deux causes 36 et 42. L'ancienne inspection est caduque dès le mois 142, son terme prévu au mois 150 reste consultable. La nouvelle occurrence `{"cle":"f42","numero":1}` est active jusqu'au mois 151 inclus. Tenter l'ancien effet ne modifie aucun champ exporté. Nouvelle sauvegarde à 2 613 600 s et relecture. Le continu et les deux reprises concordent sur les éléments comparés, y compris `coque-bord-1` et les onze identifiants de personnes du bord, capitaine compris.

**Tests S7.** CPython 3.12.14, `PYTHONHASHSEED=42 QT_QPA_PLATFORM=offscreen PYTHONPATH=.`. 113 réussites sur 113 en trois groupes de 41, 35 et 37 sur l’arbre métier avant le commit documentaire. Les onze contre-épreuves nouvelles sont comprises dans le deuxième groupe. Les séries exploratoires sur un état de travail antérieur sont exclues de ce décompte. Le pilote et les suites utilisent des données de recette. Aucune sauvegarde du joueur n'est sollicitée.

```sh
python -m unittest -v tests.test_volontes tests.test_populations
python -m unittest -v tests.test_transmission_institutions tests.test_histoire_locale tests.test_occurrences tests.test_enjeux.EcheancesEnjeux tests.test_evenements.Evenements.test_le_monde_en_garde_la_trace
python -m unittest -v tests.test_biographies tests.test_parcours_familiaux tests.test_histoires_carriere
```

**Simulation longue.** Sur `long`, le fait 1346 au mois 366 raconte « Noor Hakimi quitte Quartz et Associés et fonde Hakimi et Filles ». Le fait 1524 au mois 402 raconte « Hakimi et Filles est absorbé par Hélion ». Même institution `o1194`, première direction `p75`, provenance `o16`, reprise par `helion`. L'acte de fin conserve `fondation=1346`. La trajectoire livre 24 indépendances, 9 créations de communautés, une fondation individuelle et 24 fins. Aucune scission spontanée sur ce témoin. La scission au-delà de 130 et la succession après décès sont des tests préparés distincts.

| Référence à 480 mois | Organismes | Personnes actives | Ententes | Faits | Octets | Pic RSS Linux en Kio |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| #147 | 125 | 176 | 7 750 | 3 079 | 2 760 587 | 83 068 |
| Lot S7 | 126 | 177 | 7 875 | 2 959 | 2 720 287 | 81 176 |

Le volume mesure le JSON UTF-8 compact de la paire monde et société, avant l'encodage de carrière. Il ne prédit pas la taille d'un fichier de Jeu. La trajectoire diffère dès les premiers mois. Aucun fait n'a été élagué pour tenir un seuil. Durées brutes de 89,45 s sur la base et de 342,39 s pour le lot exécuté en concurrence avec plusieurs suites. Les conditions de charge différentes empêchent d'attribuer cet écart au code.

**Coût à surveiller.** Deux contrôles supplémentaires de `mois(m, t, s, 120, lieu=None)` sur la graine `long`, mesurés avec `time.process_time()` hors initialisation. Exécution simultanée de la base et du lot, 33,65 et 48,06 secondes CPU respectivement. Nouvelle exécution, lot puis base, 87,71 et 72,54 secondes CPU. À 120 mois, 115 puis 116 organismes pour 820 faits de chaque côté, 1 270 895 et 1 273 519 octets. S7 est plus lent sur les deux paires. La dispersion et les trajectoires distinctes ne permettent pas d'isoler le surcoût. Refaire la mesure sur machine stable et profiler les traitements mensuels avant d'étendre le lot. Aucun seuil de temps, de mémoire ou d'effectifs introduit.

**Raccord.** Aucun des neuf chemins métier et tests n'est commun aux deltas comparés par Git de #148 `09030e09`, S3/K `ff5d77ee` et `7bc356d9`, S6 `9d8b096a`, S2 `f368673e`. Cette vérification ne qualifie pas la composition. Ne pas transférer la preuve des fenêtres de #148, des voyages de S5 ou des gestes en présence à ce lot.
