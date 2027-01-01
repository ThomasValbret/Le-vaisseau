# Histoire dynamique, matériels et occasions de mission

Session `LV-S0-20270101-histoire` · 1er janvier 2027 · [ouverture](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8292587619) · [répartition des écritures](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8292655558)

Le responsable maintient le playtest et la stabilisation pendant le développement. La file S0 reste le point de coordination. Cette note en donne les preuves, les frontières d'écriture et les recettes reproductibles. Elle ne contient aucune modification du jeu, décision sur les rendements ou autorisation de fusion.

## Référence jouable et provenance

Départ vérifié de la phase, [main après #141](https://github.com/ThomasValbret/Le-vaisseau/commit/a2a7e6b7686266998d1793ff0201e56b7ea9cca1), arbre `f909d12f4965d06d0c4548316b6a6b1eca972948`. Consulter la tête réelle avant chaque nouveau lot. Un correctif prêt peut partir seul. Le ZIP B.2 de #141 reste disponible sans sauvegarde. Une nouvelle livraison repart du main publié, avec vérification de chaque fichier, génération, campagne, changements de vue, sauvegarde et reprise dans une extraction neuve.

| Déjà présent dans main, ascendance vérifiée | Ce que l'on reprend |
|---|---|
| [#138](https://github.com/ThomasValbret/Le-vaisseau/pull/138) `8016a4f1`, arbre `ecab922a`, composition `15874c53` | Occurrences de #132, sélection, reprise et versions reçues, notamment `societe/evenements.py`, `societe/enjeux.py`, `chantier/receptions_evenements.py` et `vaisseau/pourparlers.py`. |
| [#139](https://github.com/ThomasValbret/Le-vaisseau/pull/139) `064042bc`, arbre `8365db28` | Histoires fixées à la création et à l'embauche `f621e9c`, politiques #133 `0d57489`, noms #135 `c876689`, santé #94 `6004120`, missions du port et passerelle. Comparer les apports ultérieurs fichier par fichier, y compris les migrations et les tests. |
| [#141](https://github.com/ThomasValbret/Le-vaisseau/pull/141) après #143 | [Avis S1](https://github.com/ThomasValbret/Le-vaisseau/pull/141#issuecomment-8291888683), [CI 53108974443](https://github.com/ThomasValbret/Le-vaisseau/actions/runs/53108974443) sur `aae2ed58`, six groupes et essais, 2 711 tests. Arbre identique publié. [S2 a rejoué 24 parcours](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8292174741) à 1 et 0,25 s, trois régimes de poussée, deux vues et reprise. Les longues croisières et les autres pas ne sont pas certifiés. |

## Première chaîne de jeu proposée

Un habitat a une fabrique. Une institution possède ou commande une opération, une autre peut prêter le tour, fournir du métal ou former un opérateur. Si les conditions réelles le permettent, le travail livre des pièces et produit une trace sociale. Un manque persistant peut donner lieu à une offre de livraison ou de réparation. Un tiers peut agir avant l'arrivée du capitaine. Un atelier bien approvisionné peut continuer à fonctionner paisiblement sans donner de mission. Le même circuit doit fonctionner avant le départ et en cours de campagne.

| Lot livrable | Responsable, dépendance directe et résultat vérifiable |
|---|---|
| H1 · contexte local | [S7](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8292557888), sur main. Lecteur interne par lieu, période, institution, avec référence, date, provenance, rôles, visibilité et effets. Une archive incomplète peut rester inconnue. Vérifier deux institutions distinctes et un lieu sans activité. Isoler la génération et l'import dans un second commit. |
| M1 · capacité de fabrication | [S6](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8292619049), sur main. Publier le calcul pur même si la source de matière manque. Tester atelier opérationnel, tour indisponible, savoir absent, titre refusé, pénurie d'énergie, manque de personnel et déchet incompatible. S2 vérifie masse et énergie, S4 les usages sanitaires. Détacher ce calcul de la courbe #140. |
| H2 · production et effets | S7 avec S6 et S2, après H1 et M1. Avant engagement, identifier opérateur, équipements, propriétaire, source et unité. Confirmer l'action à son échéance et inscrire une seule consommation, un produit réel, les résidus, le paiement et leurs références. Refus sans débit indu. Reprendre avant puis après l'effet. Vérifier un état stable, un changement social et une pénurie. |
| H3 · besoin et mission | S7, S2 et S5, après H2 pour cette filière. Relier le besoin à l'occurrence, à une demande et à la preuve accessible. Essayer attente, refus, exécution par un tiers, exécution par le bord et disparition du besoin sous la même clé. Pas de prime, de transfert ni de remplacement automatique sans acte. |
| B1 · parcours et confidences | S3 et S4 avec K. Réparer d'abord le socle #144. S4 peut avancer sur les faits familiaux sans H1, S3 sur les acquisitions. Ajouter le contexte H1 quand disponible. Comparer deux parcours de même origine, une relève homonyme, une rumeur contredite et un engagement d'apprentissage sans formation effective. |
| V1 · restitution | S5 avec S3. D'abord le parcours déjà documenté, avec auteur et date. Puis le motif accessible d'une incapacité, les institutions et les offres connues. Comparer Web et bureau. Un changement caché, la lecture et le passage de vue ne modifient ni savoir ni état physique. |
| Q · contre-épreuves | S1 indépendant sur chaque candidat exact. Priorité au quai et aux régressions jouables, à la conservation des fabrications puis aux trois témoins #144 dès correction. Ensuite H1 et M1 indépendamment, puis la chaîne composée. Maintenir les campagnes historiques. S0 organise les références, les reprises et la livraison. |

Un lot livre son interface minimale ou précise son blocage, son propriétaire et la preuve manquante. Les autres avancent sur leurs témoins. S0 réserve la composition des fichiers partagés et les contrôles de PR. Les éclaircissements de conception reviennent aux responsables.

## Contrats de raccord

Les points d'entrée sans mention de proposition sont ceux du code à la référence de départ. Le périmètre et les garanties viennent du mandat. Les nouveaux formats, fenêtres et recettes chiffrées restent des propositions d'intégration.

1. **Fait et occurrence.** S7 garde le fait dans `c.monde["faits"]`. `chantier.histoire.ajouter` produit un identifiant dans ce monde, un mois et des causes. `societe.habitats.fait` le réutilise. Une situation peut durer, réunir plusieurs faits ou se reproduire. `societe.evenements.actualiser` gère les occurrences de `c.societe["enjeux"]`. Référence du contrat `{cle, numero}`, lue par `lire_occurrence`. `selectionner` et `en_cours` réduisent les offres, sans fermer les autres occurrences. Éprouver le remplacement, les trois controverses et les échéances. `rattacher_fait_d_effet` relie l'effet à la bonne occurrence. Un état ancien ambigu ne reçoit pas le numéro courant.
2. **Institution, lieu, personne et propriété.** S7 garde les clés de `orgs`, `ames`, `habitats` et `infras`. Conserver l'identifiant du corps, celui du site, le titulaire `proprio` à la date du fait et l'organisation mandataire. `habitats.maison` donne l'organisation de rattachement, pas la preuve du titre. Séparer propriétaire, gestionnaire, personne présente et agent agissant. Mutation et succession doivent laisser l'historique lisible. S3 et S4 réemploient `chantier.identifiants.personne` et `personne_id` pour le bord. Relier une âme du monde au bord seulement avec une correspondance attestée. Un nom, une cohorte ou une région ne prouvent aucun de ces liens.
3. **Découverte, procédé, matériau et équipement.** `technologies.monde.Monde.connue/disponible`, `societe.recherche` et `reseau` situent découverte et diffusion. `technologies.bord.Bord` distingue acquisition, étude, maîtrise et installation. Le savoir du navire ne vaut pas celui d'une institution. S6 utilise `objets.catalogue`, `physique` et `atelier.Plan`. À la fabrication, garder modèle, matière, procédés utilisés, caractéristiques réalisées et sources. Distinguer potentiel, état en service et interdiction. Un progrès modifie les capacités éligibles, sans refabriquer le matériel ancien. Essayer aussi le plan importé sans savoir, la panne et le remplacement. Fermetures de filières et rendements globaux restent à arbitrer.
4. **Production, besoin et occasion.** S6 propose `objets.industrie.prevoir_habitat(h, savoirs, *, ferraille, kwh, heures, interdit=False)` sans écritures. Motifs, manques, entrées, lots, sorties, résidus, énergie et heures doivent être lisibles indépendamment. Les fiches donnent 40 kg et 30 L par ferraille, 2 kg et 3 L par composant. Le témoin 16 composants + 8 kg de résidus ferme le bilan de masse, avec **48 L pour les seuls composants**. Vérifier la place disponible et l'issue des résidus. Les quantités produites, charges et durées restent à démontrer. `habitats.bilan` établit des capacités de vente. `reseau._commercer` manipule des indices régionaux de 0 à 100 et des cargaisons en tonnes. Une pile du bord relève de `chantier.objets_bord`. Aucune conversion implicite entre indice, unité, litre et kg. S7 porte le besoin et le fait, S2 le trajet et le transfert. `chantier.demandes.besoins_du_monde`, `chantier.evenements.offres` et `Carriere.offres` débouchent sur un contrat réévalué via `enregistrer_contrat` et `resoudre_contrat`. Ne pas payer deux fois une résolution ni réserver l'échéance au capitaine.
5. **Événement, témoignage et version reçue.** `chantier.temoignages.fait` archive une référence fournisseur. S3 sépare `observer`, `decider_transmission`, `emettre` et `clore_transmission`. `chantier.receptions_evenements.versions_recues` rend les versions reçues du bord ou privées. S5 part de ces lectures et de `Jeu.etat` pour distinguer vu, rapporté, périmé, contredit, avec auteur, dates et fondement. Tester perte, délai, contradiction, relève et consultation sans effet. Une falsification doit laisser un indice accessible par un chemin jouable. Un événement secret modifié sans observation ne change aucun écran.
6. **Biographies.** [Contrat S3](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8292659501) et [accord S4](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8292665193). S4 fournit `parcours_familiaux.parcours(c, personne_id)` en lecture privée. Au geste réel, référence `familles:…`, date `horloge.instant_du_pas(c)`, coque, rôles aidant/enfant. L'observation `geste_familial` a pour signal `accompagnement`, pour observateur l'adulte agissant et pour sujet l'enfant. S3 vérifie la pièce et réagit sur la fiche une fois pour le premier soin de cette paire. Reprise, double envoi ou minute supplémentaire ne rejouent pas l'effet. Aucun vécu déduit de la parenté. Un témoin distinct doit pouvoir apprendre par une remise datée. Les profils K gardent la variété individuelle, le contexte S7 reste une possibilité d'exposition.

### Raccord commun à la carrière

Sur ce main, `histoire.nouveau` atteint déjà le mois 141 avant `reseau.nouveau`. La durée de l'histoire locale attestée avant cette date ne peut se déduire du seul lieu de naissance. `Carriere.importer` repasse actuellement par le constructeur. [S7 propose](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8292613221) d'ouvrir les institutions dans la dernière année. Isoler l'expérience, avec un calendrier, les mêmes fournisseurs, l'incident de Pallas unique et des dates technologiques alignées. Éviter la double année au départ et la régénération à l'import. Toute modification d'une règle de départ doit être soumise aux responsables.

S0 séquence création et import. Sur les projections #140 puis #144, les modifications de `Carriere.importer` se combinent textuellement, arbre local `074bcf5b9b823f7153d85c1f47917388b3a9e731` par `git merge-tree --write-tree 592901e c4ec77f`. Aucune CI de composition. Préserver la restauration des identités et destinataires, du savoir, des installations, le branchement du réseau, la migration des confidences avant préparation des histoires, puis la reprise du bord. Le passage de génération S7 et le raccord de succession S3 restent à vérifier ensemble sur une nouvelle référence.

## Ce que S1 et S0 peuvent comparer

Comparer par graine et monde initial, sans intervention, puis avec la même suite de commandes accessibles. Rejouer avec reprise interprocessus avant et après l'acte, à dates égales, et en faisant varier pas de calcul et vues. Conserver les trajectoires et les écarts individuels, pas seulement des moyennes. Relever aussi temps de calcul, taille sérialisée, intégrité des références et délai de reprise. Aucune suppression d'histoire pour atteindre une taille cible.

| Dimension | Mesure proposée et contre-exemple à conserver |
|---|---|
| Trajectoires historiques | Suites datées d'états institutionnels, transitions et durées sans transition. Une stabilité durable a sa place. |
| Causalité | Remonter de l'effet à ses causes antérieures dans le même monde, relever les références orphelines, vérifier qu'en retirant la cause contrôlée l'effet cesse ou trouve une autre justification. L'absence de lien enregistré reste une absence de preuve. |
| Organisations | Au même lieu et à ressources comparables, comparer politique, partenaires, accès, prix, choix d'agir ou de s'abstenir. Un nom différent ne suffit pas. |
| Capacités physiques | Opérations réalisables avec outils et compétences présents, délais, rendement, matière, résidus, énergie et espace. Retirer un outil, changer de matériau, puis rétablir l'accès. |
| Découvertes et pénuries | Mesurer séparément le délai entre découverte, diffusion et première fabrication, le besoin insatisfait, le prix et la substitution effective. Une découverte éloignée peut rester longtemps sans effet local. |
| Parcours humains | Comparer pour une même origine les actes, liens, formations et motifs attestés, ainsi que l'absence de connaissance chez un tiers. Une enfance inconnue reste possible. |
| Possibilités du capitaine | Séparer affaires réelles, sélectionnées, reçues, effectivement acceptables et résolues, avec les raisons du refus ou de la caducité. Éprouver au moins deux voies si le monde les permet. |
| Continuité | Comparer les dates de production, livraison, expiration, action des tiers et reprise sans réponse du joueur. Conserver les périodes sans demande ni intervention. Tester aussi le capitaine indisponible. |

### Point de comparaison mesuré sur main

Banc social et technologique existant de `tests.test_societe`, sans port d'écoute ni décision du joueur. Douze passages mensuels du mois 141 au 153. Les deux exécutions dans des processus séparés donnent des sorties identiques. Les lectures `en_cours` n'ont pas changé les empreintes des trois états observés. « Sans fait » signifie sans nouvel enregistrement historique pendant ce mois, sans présumer l'immobilité du monde.

| Graine | Nouveaux faits | Liens de cause explicites | Mois sans fait | Organisations finales | Découvertes nouvelles | Occurrences distinctes sélectionnées | Indice métaux Lune, min–max | Indice pièces Ceinture, min–max |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| parole | 41 | 0 | 0 | 117 | 58 | 100 | 62,205–70,874 | 61,631–76,234 |
| regolithe | 52 | 13 | 0 | 114 | 63 | 98 | 40,766–59,076 | 63,360–85,700 |
| ceres | 47 | 6 | 2 | 102 | 73 | 100 | 62,072–67,611 | 59,958–67,197 |

Sur ces trois échantillons, les 19 liens explicites pointent vers des faits antérieurs dans le registre et sans mois futur. Sur « parole », aucune arête explicite dans les 41 faits ajoutés. Pour le premier lot S7, suivre en particulier l'acte local et ses effets en aval. Ne pas inventer de cause pour remplir une case. Ces trois graines ne donnent ni une distribution représentative ni des objectifs de fréquence. La répétition avec la même graine de hachage ne démontre pas à elle seule une reprise sur disque ou la parité entre toutes les granularités.

Lecture séparée des carrières neuves, sans les confondre avec le banc mensuel. `Carriere.offres` rend 10, 9 et 10 offres respectivement, dont 9, 7 et 9 portent une référence d'occurrence. Elles représentent 7, 6 et 7 types. Les neuf fiches d'équipage hors capitaine ont chacune une combinaison d'histoires distincte pour chaque graine. Aucune de ces biographies privées n'est connue via `passes.connues` au départ, aucune version reçue via `versions_recues` dans ces états. L'export est inchangé après les lectures contrôlées. Ni l'accès effectif à chaque offre ni la profondeur des biographies ne découlent de ces nombres.

<details>
<summary>Reproduire les deux relevés depuis la racine du commit de référence</summary>

CPython 3.12.14, Linux. Fixer `PYTHONDONTWRITEBYTECODE=1`, `PYTHONHASHSEED=42` et `QT_QPA_PLATFORM=offscreen`. Exécuter le premier bloc deux fois avec `python3.12 -` et comparer les sorties. Le dernier champ est l'empreinte de la suite mensuelle. Le second bloc lit des carrières neuves.

```python
from tests.test_societe import monde, mois
from societe import evenements as ev
from hashlib import sha256
import json

def empreinte(d):
    return sha256(json.dumps(d, sort_keys=True, ensure_ascii=False,
                             allow_nan=False, separators=(",", ":")).encode()).hexdigest()

def mesurer(graine):
    m, t, s = monde(graine)
    debut, connus, n = m["mois"], set(t.connues), len(m["faits"])
    points, ref, calmes = [], set(), 0
    for _ in range(12):
        avant = len(m["faits"])
        mois(m, t, s, lieu=None)
        calmes += len(m["faits"]) == avant
        etat = empreinte([m,s,t.connues])
        offres = ev.en_cours(s,m)
        assert etat == empreinte([m,s,t.connues])
        for e in offres:
            ref.add((e["occurrence"]["cle"], e["occurrence"]["numero"]))
        points.append([etat, s["stocks"]["Lune"]["métaux"],
                       s["stocks"]["Ceinture"]["pièces"], len(offres)])
    faits = m["faits"][n:]
    liens = [(f["id"],i) for f in faits for i in f["causes"]]
    assert all(0 <= i < j and m["faits"][i]["id"]==i and
               m["faits"][i]["mois"] <= m["faits"][j]["mois"] for j,i in liens)
    print(graine, debut, m["mois"], len(faits), len(liens), calmes,
          len(s["orgs"]), len(t.connues.keys()-connus), len(ref),
          *(round(x,3) for k in (1,2) for x in
            (min(p[k] for p in points),max(p[k] for p in points))),
          empreinte(points), flush=True)

for graine in ("parole", "regolithe", "ceres"):
    mesurer(graine)
```

```python
from chantier.carriere import Carriere
from chantier import passes, receptions_evenements as rec
from objets.physique import physique
from copy import deepcopy
print([(x,physique(x).masse,physique(x).litres) for x in ('ferraille','composants')])
for graine in ("parole","regolithe","ceres"):
    c=Carriere(graine)
    avant=deepcopy(c.exporter())
    offres=c.offres()
    dossiers={f["personne_id"]:tuple(passes.histoires(c,n)) for n,f in c.equipage.items()}
    recus=rec.versions_recues(c)
    apres=c.exporter()
    print(graine, len(offres),sum(bool(o.get("occurrence")) for o in offres),
          len(set(o["type"] for o in offres)),len(dossiers),len(set(dossiers.values())),
          sum(bool(passes.connues(c,n)) for n in c.equipage),len(recus),
          [k for k in avant if avant[k]!=apres[k]],flush=True)
```

</details>

## Interfaces de départ et limites de la première chaîne

- [S7, lecture proposée](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8292764792) `societe.origines.contextes(s, m, *, debut, fin, region=None, habitat=None, institution=None)`. Mois inclusifs depuis janvier 2145. Rendre `monde:<id>` dans cette carrière, fait, mois, région, habitat, corps, institutions, site, signataires du seul acte, causes, provenance, visibilité et éventuelle occurrence. S3/K et S4 citent la pièce d'origine. Le lecteur ne confère aucun titre, savoir ni souvenir. Pour l'ouverture d'une situation liée à un fait, utiliser `societe.evenements.reference` puis `lire_occurrence`, sans reconstruire le numéro. S7 signale qu'une projection sur douze mois déplace l'offre `pirates|o51` de « parole ». Comparer également le semestre et le départ actuel. Mesurer l'offre et sa cause, sans imposer que le monde se conforme à une graine témoin.
- [S6, devis proposé](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8292771781). Tour, `usinage` et `metrologie_fine`. Une charge de ferraille triée, 16 composants, 8 kg de résidus. Travail mécanique 6 kWh, auxiliaires 2 kW. Deux heures à plein équipement donnent 10 kWh, quatre heures à moitié donnent 14 kWh. [S2 confirme les unités](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8292783443). S7 n'a pas identifié sur ce main de charge triée localisée avec énergie et temps de travail attestés. **Le besoin reste ouvert**. Publier le calcul seul et s'appuyer sur les fabrications et établis déjà attestés pour le premier fait local. Un débouché peut être connu sans être réalisable. Conserver le motif et les voies d'approvisionnement.
- [S4](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8292740629) a publié le parcours familial sur `be6915f9fc5b2320b1fbe5a613a61bd8f1ea162c` / `f430e34ce46c3edccf8c875de33ddf73d87218c7`, parent `c4ec77f1`. Reprendre seulement les quatre chemins du delta S4 après correction du socle. [S3](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8292746161) recoupe la pièce au moment du geste et garde le dossier. Pour une naissance à bord, vérifier que ni le nom ni un âge futur ne suffisent à inventer une école, une région ou un diplôme.

## Qualification ciblée S0 et file de stabilisation

Exécution isolée par module sous Linux, CPython 3.12.14, PySide6 6.12.1. Pour reproduire, depuis la racine de chaque arbre, remplacer le suffixe par l'un de ceux indiqués ci-dessous.

```bash
export QT_QPA_PLATFORM=offscreen PYTHONDONTWRITEBYTECODE=1 PYTHONHASHSEED=42
suffixe=occurrences
python3.12 -m unittest -v "tests.test_${suffixe}"
```

- **Main après #141**, 80 réussites sur 80 pour `passes`, `voix`, `histoires_carriere`, `occurrences`, `enjeux`, `temoignages_occasions`, `contrat_livraison`, `recherche` et `temoignages_monde`. Le test de livraison du contrôleur ne qualifie pas la nouvelle chaîne industrielle.
- **[Quai S2](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8292271319)** séparé de #141, `61b6472b1e35f8ca2e1bdf110b2a4eb05743503c` / `67bfa43bd3cea754b808c3efbbd35207f039569f`. 22 réussites sur 22 pour `stabilisation_quai`, `parite_tuyeres`, `navigation3d`, `ergols`. Les 18 trajectoires relèvent du rejeu S2. Conserver les témoins 60 contre 30 + 30 s, 1 801 et 1 861 s contre des pas de 60 s. Vérifier séparément la marche effective, le déplacement du centre de masse et la fin d'un travail en escale avec S4. Ne pas perdre la borne de stabilisation du pas en raccordant la marche. [Créneau du quai](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8292799915) après l'intégrale existante de #140.
- **[#140, propriétés fabriquées](https://github.com/ThomasValbret/Le-vaisseau/pull/140)**. Sur main, tête `592901e65f673ad8f89bd9fcc25c76536e205766`, contrôle `2cfb54e4797606b2536d2153b47c72ee9362ccf1`. La projection locale testée `833cad029de1f9a7769774599ef2e6bb5c3f3dab` et le contrôle ont le même arbre `5ce609bec5a550400f99f6224939f4cc96d30c7f`, mêmes 19 chemins modifiés. 196 réussites sur 196 pour `proprietes_fabriquees`, `objets`, `objets_bord`, `technologies`, `recherche`, `extensibilite` et `campagne`. [CI du contrôle](https://github.com/ThomasValbret/Le-vaisseau/actions/runs/53210210393). [Réserve de conception S6](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8292552848) sur la courbe universelle qui tend vers un doublement. Publier séparément les contraintes propres aux associations et propriétés, garder les caractéristiques fabriquées et la provenance v1/v2. Vérifier refus sans débit ni consommation d'identifiant. Exiger une qualification du candidat corrigé.
- **[#144, personnalités et identités](https://github.com/ThomasValbret/Le-vaisseau/pull/144)**. L'[ancienne intégrale](https://github.com/ThomasValbret/Le-vaisseau/actions/runs/53111836728) sur `eb140fe0` / `b73d2d6d` concernait la base `f8005bfc`. S0 reproduit les trois échecs sur `c4ec77f1073dbd01e0f3f16a88b4a9544d674f52` / `74bc1cf64498a297e6b9f94177235c0af3a6563e`, parents main puis `ff4d86745329964912e77bc69005d5565872b224`. 50 réussites sur 53 pour `personnalites`, `temoignages_biographies_identites`, `temoignages_connaissances`, `passes`, `temoignages_confidences`, `temoignages_mensonges`, `histoires_carriere` et `voix`. Sur cet arbre augmenté du seul delta S4, 9 tests sur 9 de `parcours_familiaux` passent. Ce résultat ne lève pas les trois échecs du parent.
- **[Port, S5](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8292784543)**. Sur les témoins B.2, S5 signale 18 erreurs de rendu de la vitrine sans équipage. Isoler la lecture de la réserve au port du constructeur d'exercice et vérifier une sauvegarde saine sans restaurer de commandement. Reprendre les parcours sur le main publié. Les montages de l'aviso relèvent d'un contrôle séparé S6/S2 et S5 sur les plans conservés.

### Règles à préserver dans #144

[Diagnostic transmis à K, S3 et S1](https://github.com/ThomasValbret/Le-vaisseau/pull/144#issuecomment-8292683338). Deux scénarios supposaient qu'une histoire et des traits modifiés suffiraient à déterminer une réplique. Pour Maud, le score passe de 0,65 à 0,585 sous le seuil 0,6. Neutraliser le seul poids du profil en diagnostic permet à nouveau la réplique et la divergence sur le journal effacé. Conserver la possibilité de divergence à convictions contrôlées, puis tester le désaccord, le consensus et le silence avec les profils réels. Ne pas modifier le seuil pour ces témoins.

Le troisième test compare le dictionnaire nominatif antérieur au modèle migré par identifiant et archives. Deux chargements conservent le résumé de mariage et la date 51 dans le témoin S0. S3 signale une republication au jour suivant. Vérifier au lendemain et après relève les destinataires légitimes et l'absence de transfert à un homonyme ou à un destinataire ambigu. Avant toute révision de test, publier l'ancienne règle, la décision applicable et les deux contre-épreuves, puis soumettre à S1.

### Critère de sortie par lot

Joindre la base, la tête, les parents du contrôle, l'arbre et le diff sélectif. Désigner les comportements et matériels ajoutés, conservés, modifiés ou retirés, les restrictions justifiées, les pauses possibles et les limites encore provisoires. Préserver les voies légitimes quand un ancien raccourci disparaît. S1 garde le verdict indépendant. Le contrôle strict `essais` de la PR porte sur l'arbre réellement intégré, avec ses six groupes. Une projection locale ne vaut jamais permission de fusion. Vérifier après publication les parents, le contenu et l'arbre, puis rattacher les parcours au SHA livré. La prochaine version jouable peut être issue du seul correctif qualifié et autorisé.

## Rejeu S0 des premières contributions publiées

Les preuves ci-dessous complètent la feuille de route. Les projections restent locales et distinctes du main livré. Les dépenses et recettes proposées pour l'industrie n'ont pas fait l'objet d'un arbitrage de conception.

### H1 et M1 sur la même carrière

- [S7](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8292912187) a livré le lecteur et la société à `97c8fa09af5a3ce5f1ca935dedf05edff426226c` puis le semestre et l'import à `be5d54f3e57e40675af7ab554591108b01768f68`, arbre `fdb7bafbbd78ca7ec4596c581d05b673aecd22c4`.
- [S6](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8292893910) a livré à `e0cf2f5f27fa0d64b322e482ee4455e30df53602`, arbre `7070f245d667475cafba9dd47218ea850ce2ae43`, le devis, les presses et les deux extensions techniques. 8/8 tests de `tests.test_industrie` rejoués par S0 sur ce seul arbre.
- Base commune `a2a7e6b7`. `git merge-tree --write-tree be5d54f3 e0cf2f5f` donne `f46700a4211b63de81d2851391d6c415502a43f6`. Sur une extraction de cet arbre par `git archive`, `python3.12 -m unittest -v tests.test_industrie tests.test_occurrences tests.test_histoires_carriere` donne **19/19**, dont les trois controverses et le remplacement d'une occurrence. Même environnement que les relevés S0 ci-dessus. Aucun lancement d'intégrale de ce montage.
- Graine `parole` au site « Le Pont », habitat `h248`. La convention `monde:19` signée par `p90` et `p98` au mois 136 est la cause référencée de `monde:20` le mois suivant. Établis de 42 à 51, occurrence `f20` numéro 1. Aucun signataire ajouté à l'effet. [Réserve de conservation S4](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8292930491) reproduite sur ces deux signataires. Après six autres épisodes ajoutés sur copies, `ames.vivre` ne garde plus la signature sur la fiche. Le fait la garde. Suite demandée à S7 et S3, maintenir une référence historique durable à la source et séparer l'épisode personnel, sa remémoration et sa transmission. Une fenêtre d'affichage n'efface pas un acte.
- Graine `x` à `h247`, fait 65 au mois 138, occurrence `f65` numéro 1. Même détenteur `regolithe` dans le besoin et dans le devis, partenaire `o5`, site `i325`. Tour à 78 %, 2,5641 h et 11,1282 kWh pour une charge. Sans hypothèses de ressources ni de savoir, les quatre manques sont bien distincts et la sortie nulle. Les 37,1 jours de réserve initiale ne sont pas un intrant physique.
- Les quatre graines donnent 180 sites. Avec savoirs supposés et une charge triée, **154 devis** possibles en donnant 24 h et 100 kWh, **aucun** en donnant seulement 2 h et 10 kWh. L'état des machines compte. Les refus par manque de matière, de temps, d'énergie, de savoir ou par interdiction ont été éprouvés séparément sur ces 154 cas. Aucune fabrication déduite. Les exports sont inchangés après lecture et après reprise, aucune biographie ni version reçue ajoutée au démarrage par ces lecteurs.
- Prochaine preuve H2, livraison réelle de matière, attribution des ressources et échéance d'opérateur, débit et remise uniques avec résidus et place attestés. Conserver un cas où un tiers répond et un autre où le besoin reste ouvert. Pour H3, recouper l'occurrence avec le contrat et l'information du capitaine.

<details>
<summary>Contre-épreuve des deux lecteurs sur l'arbre f46700a4</summary>

```python
from copy import deepcopy
from chantier.carriere import Carriere
from chantier import receptions_evenements, passes
from societe import origines, ames
from objets.industrie import prevoir_habitat
from objets.physique import physique

def lire(c):
    s, m = c.societe, c.monde
    contexte = origines.contextes(s, m, debut=136, fin=137,
                                  habitat="h248", institution="serres")
    return contexte, origines.demande_reemploi(s, m, "h247")

for graine in ("parole", "x", "regolithe", "ceres"):
    c = Carriere(graine)
    avant = c.exporter()
    actes, besoin = lire(c)
    if graine == "parole":
        convention, effet = actes
        assert convention["signataires"] == ["p90", "p98"]
        assert effet["signataires"] == [] and effet["causes"] == [convention["fait"]]
        assert effet["occurrence"] == {"cle": "f20", "numero": 1}
        print(graine, convention["reference"], effet["effets"])
        for personne in convention["signataires"]:
            fiche = deepcopy(c.societe["ames"][personne])
            for mois in range(142, 148):
                ames.vivre(fiche, mois, f"entretien à {mois}")
            print(personne, "signature dans le vécu", any("[19]" in t for _, t in fiche["vecu"]),
                  "dans le fait", personne in c.monde["faits"][19]["signataires"])
    sites = c.societe["habitats"]
    possibles = nominaux = 0
    for cle, h in sites.items():
        def devis(ferraille=1, kwh=100, heures=24,
                  savoirs=("usinage", "metrologie_fine"), interdit=False):
            return prevoir_habitat(h, savoirs, ferraille=ferraille,
                                   kwh=kwh, heures=heures, interdit=interdit)
        r = devis()
        if graine == "x" and cle == "h247":
            assert besoin["occurrence"] == {"cle": "f65", "numero": 1}
            assert besoin["detenteur"] == r["detenteur"] == "regolithe"
            assert r["lots"] == 1 and not devis(0, 0, 0, ())["lots"]
            print(graine, besoin, r["cycle"], devis(0, 0, 0, ())["motifs"])
        if not r["lots"]:
            continue
        possibles += 1
        nominaux += devis(kwh=10, heures=2)["lots"]
        assert r["habitat"] == cle and r["detenteur"] == h["proprio"]
        masse = r["sorties"]["composants"] * physique("composants").masse
        assert masse + r["residus_kg"] == physique("ferraille").masse
        for negatif, motif in [(devis(0), "ferraille"), (devis(kwh=0), "kwh"),
                               (devis(heures=0), "heures"), (devis(savoirs=()), "savoir"),
                               (devis(interdit=True), "interdiction")]:
            assert not negatif["lots"] and motif in negatif["motifs"]
    assert not receptions_evenements.versions_recues(c)
    assert not any(passes.connues(c, nom) for nom in c.equipage)
    assert c.exporter() == avant
    reprise = Carriere.importer(deepcopy(avant))
    assert lire(reprise) == (actes, besoin) and reprise.exporter() == avant
    print(graine, len(sites), possibles, nominaux)
```

</details>

### Biographies, sauvegardes et playtest

- [S3](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8292843256) `4aaf8e02` et S4 `be6915f9` ont pour ancêtre commun direct le contrôle `c4ec77f1`. Leur projection `e122ad458b59fd36f2c487f4a29fa5a2f41e4ce8` donne [26/26, commande et contre-épreuve](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8292879117), incluant les trois témoins de #144. La migration vérifie désormais les droits par personne, les anciennes adresses archivées, une double reprise et la non-transmission au successeur. Cela ne qualifie ni #144 seule ni les deltas ultérieurs. [S3 prend le courrier](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8292909136) et [S4 le contrôle de réception](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8292897348). La mémoire d'une naissance à terre reste à dissocier du seul indicateur de mission.
- Reprise interprocessus S0 sur les arbres `f909d12f`, `5ce609be` puis `e122ad45`, **chacun séparément**. Carrière `parole`, appel à `tests.test_occurrences.accepter_pirates` et première histoire de Maud confiée en privé par `passes.connaitre`. Export JSON compact UTF-8 de 599 139, 599 139 et 609 597 octets. Import dans un processus neuf, environ 0,38 / 0,45 / 0,44 s sur cette machine, une mesure chacun hors décodage. Comparaison avec la branche continue au chargement et après `passer(1)`. Même date, mois, occurrence `pirates|o51` numéro 1, titulaire, histoires et confidences des neuf personnes, versions reçues, faits, organisations et habitats. Fin à 86 400 s. Aucune inférence de performance générale ni de compatibilité interversion.
- [S1](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8272853859) est favorable au gaz et à la rotation à quai du seul arbre `67bfa43b`. Il conserve la réserve majeure antérieure sur la marche, le centre de masse et les dates d'observation. S0 a tracé `cameras.observer_bord` d'Idriss sur deux reprises de `tests.test_stabilisation_quai.amarrer()`, `quarts.avancer_secondes(c, 300, pas=pas, attendre_decision=False)`. Même case et même fin à 21 900 s. Avec pas 1, cinq appels de 21 600 à 21 840 s. Avec pas 10, un seul à 21 600 s. Le contexte de pas physique est retiré avant le calcul des minutes et `q["minute"]` est incrémentée après observation. S4 et S3 avec S2 doivent contrôler les événements intermédiaires et la date réelle, au-delà d'une correction d'horodatage. À tester sur une traversée de case, un arrêt et une reprise.
- [S5](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8292784543) confirme le rendu impossible au port après perte de tout le rôle sur main et rapporte un dix-neuvième cas. Vérifier la réserve réelle, la poursuite du temps et l'absence de droit de commander après correction.
