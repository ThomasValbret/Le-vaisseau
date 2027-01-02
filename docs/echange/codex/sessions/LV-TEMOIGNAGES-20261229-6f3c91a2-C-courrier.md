# Après le Playtest C · La lettre et le souvenir

**LV-TEMOIGNAGES-20261229-6f3c91a2 · S3/K · 2 janvier 2027**

[Distribution S0](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8295626772) · [Périmètre annoncé](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8295595311) · [Inventaire de C](https://github.com/ThomasValbret/Le-vaisseau/blob/21db1aece178e53a9fbb9e699eb2a778fdcd9239/docs/echange/codex/sessions/LV-TEMOIGNAGES-20261229-6f3c91a2-C.md).

## Reprise

Sur `codex/s3-biographies-courrier-6f3c91a2` depuis `main@7b93ff7e5f9fb0f7c926a9303e9924ccf5ca35bb`, arbre `c8206b2698801cb57aa5f379317b1ff16b79f935`. Les octets de la distribution C reconstruite depuis ce main ont la même empreinte que le colis de S0, SHA-256 `8664e42f2104d464b297ccb55c59f2e878d36ab868967995f46eb920d03acf30`. Les 866 blobs et modes correspondent à la tête qualifiée. Seul le manifeste change. Le présent lot n'est pas dans cette distribution.

`6ac8da034ed125306e528f1b913d58b6f5868667` / `dbeb481bc0d62a9a5212c81ee8bd97f22749cf45` modifie uniquement `chantier/biographies.py` et ajoute `tests/test_biographies_courrier.py`. Cette note est séparée du code. Aucun besoin de rejouer #144, J353 ni les protections de relève. Le raccord des lecteurs S3/S5/S7 est indépendant. Aucun changement de `passes.py`, des familles S4, de l'interface, du réseau ou des règles d’accès.

## Ce qui change

Une naissance et la mort d'un père entraînaient la même phrase et le même renforcement de la solidarité. La lettre originale, son expéditeur et ses dates demeurent ceux de `passes.remettre_courrier`. Le souvenir rapporté dépend maintenant de la personne.

1. À la remise, vérifier l'identité, le contenu et la date de la pièce individuelle déjà versée. Une copie non remise, un homonyme ou une répétition du même pli ne produisent pas d'influence supplémentaire.
2. Selon les valeurs de la fiche existante, choisir une interprétation écrite du message. L'importance des liens proches peut croître chez l'un, celle de l'entraide, de l'équité, de la réserve ou des moyens matériels chez un autre. `personnalites.retenir` applique l'évolution habituelle. Les nuances des décisions passent par `poids_decision`. Une intention de mettre de l'argent de côté ne débite rien, une intention de relève ne déplace personne.
3. Quand la même personne a déjà conservé le souvenir du retour promis pour cette échéance, le relier par son indice personnel. Le texte distingue vol et quai. Aucun déplacement supplémentaire ni présence au chevet ou à la naissance ne sont inférés. Une lettre ne modifie pas le souvenir antérieur.
4. Le capitaine n'accède pas au courrier d'autrui. Un entretien peut ultérieurement faire connaître un souvenir selon les mécanismes existants. Une nouvelle relève ne donne pas les pièces du titulaire sortant. Aucune nouvelle attente, aucune interruption du monde, aucun quota et aucun changement des effets sanitaires ou du délai des transmissions.

## Deux carrières, quatre lectures

Extraits de diagnostic de fiches privées, tirés des événements de carrière sans création manuelle d'un parent ni modification de leurs dates. La graine `date` est une chaîne, `12` un entier. Les deux Pavel appartiennent à deux carrières distinctes. Les chiffres indiquent les secondes de l'horloge de chaque carrière.

| Graine · personne | Référence du fait | Émission → remise | Ce qu'en retient cette personne |
|---|---|---|---|
| date · Tomas | `passes:parent_malade:personne-5:130` | 11 145 600 → 11 232 000 | « J'aimerais qu'on me relève un moment. Je le ferai pour les autres. » Solidarité +4. |
| date · Pavel | `passes:naissance:personne-8:189` | 16 243 200 → 16 329 600 | « Les permissions pour voir ses enfants devraient valoir pour tous les grades. » Équité +4. |
| 12 · Solène | `passes:naissance:personne-4:159` | 13 651 200 → 13 737 600 | « Je veux réserver mes prochaines permissions à ma famille. » Priorité aux proches, solidarité étendue −4. |
| 12 · Pavel | `passes:parent_malade:personne-8:182` | 15 638 400 → 15 724 800 | « Pour le moment, je préfère garder ce deuil pour moi. » Préférence pour la confidentialité, transparence −4. |

Ces personnes connaissent le texte familial. La lettre ne donne pas de détail supplémentaire sur la naissance ou la mort. Les liens à terre restent ceux du passé existant. Ce lot ne crée pas une identité civile de proche à partir du message. Les valeurs du tableau sont des exemples issus de ces fiches et ne constituent pas une règle.

## Recette reproductible

CPython 3.12.14, `PYTHONPATH=$PWD`, `PYTHONHASHSEED=42`, `PYTHONDONTWRITEBYTECODE=1` et `QT_QPA_PLATFORM=offscreen`. Cinq méthodes nouvelles. Avant correctif, les quatre premières donnaient cinq échecs d'assertion en comptant les sous-cas. La cinquième passe par les dates générées de la carrière. Les précédentes préparent les échéances et, pour comparer le même message, font varier une conviction à la fois sur deux reprises. Après la correction, les cinq méthodes passent et la sélection complète ci-dessous donne 68/68 sur le commit de code, sans saut. Ces contrôles se recouvrent. Aucun test historique modifié.

```sh
python -m unittest -v tests.test_biographies_courrier tests.test_biographies tests.test_personnalites tests.test_passes.Vies tests.test_temoignages_biographies_identites tests.test_temoignages_confidences tests.test_parcours_familiaux tests.test_voix tests.test_savoir_j353
```

Pour reproduire les lectures du tableau, depuis la même extraction et avec les mêmes variables d'environnement, exécuter ce relevé privé de développement.

```python
from chantier.carriere import Carriere
from chantier import passes,personnalites,psyche,temoignages
import json
for seed in ('date',12):
 c=Carriere(seed)
 psyche.regler_courrier(c,'jour')
 noms=[n for n in c.equipage if {'naissance','parent_malade'} & passes._gens(c,n)['dates'].keys()]
 dernier=max(max(passes._gens(c,n)['dates'].values()) for n in noms)
 c.passer(dernier-c.jour+1)
 print(seed,c.jour,noms)
 r=Carriere.importer(json.loads(json.dumps(c.exporter())))
 for n in noms:
  f=r.equipage[n]
  p=[s for _,s in personnalites.souvenirs(f) if s['source'].get('canal')=='courrier familial']
  assert len(p)==1,(n,p)
  s=p[0]
  assert not temoignages.documents_prives(r,"courrier")
  assert s["lecture"] not in str(r.dossier(n))
  print(n, s)
```

[Contre-épreuve commune des observations à 1 801 s](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8295665965) sur le main de départ. Le découpage modifie les cases de Maud et Lin et 197 dates, avec 99 observations supplémentaires en deux commandes. Aucune différence de dates entre deux exécutions de même découpage avec et sans reprise à +1 s. Le correctif de cadence reste à coordonner avec S2 et S4. Ne pas redater les observations à la reprise.
