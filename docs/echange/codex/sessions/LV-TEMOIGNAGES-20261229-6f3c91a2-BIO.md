# Biographies · ce que Lin confie et ce qui reste à bord

**LV-TEMOIGNAGES-20261229-6f3c91a2 · S3 · 1er janvier 2027, UTC**
Branche `codex/s3-biographies-6f3c91a2`. Proposition de raccord pour S0. Les portraits ci-dessous sont une lecture de développement de carrières générées. En jeu, le capitaine ne reçoit que les informations auxquelles il a droit. Une même référence numérique dans deux graines différentes ne désigne pas le même événement.

## Des personnes dans leur monde

### Une archive, deux décisions de métier

Dans la carrière `10`, Vénus manque de pièces en avril 2147 (`monde:3`). Deux élèves de l'École des équipages de Cérès étudient le même dossier. Rien n'établit qu'ils aient été à Vénus.

* **Pavel**, né en 2131, `personne-8`, intendance, promotion 2151. « Je veux qu'on puisse vérifier qui reçoit quoi. » Pour lui, l'enjeu est l'équité de la distribution. Sa sœur a disparu et son corps ne lui a jamais été rendu (`passes/corps_perdu`). Maud n'a aucune étude attestée de cette archive. Pavel n'en a rien confié au capitaine dans ce parcours.
* **Lin**, née en 2128, `personne-10`, machines, promotion 2148. « Je préfère immobiliser une réserve, même si cela coûte. » La sécurité de l'atelier prime pour Lin. Son frère est parti chez les pirates (`passes/frere_pirate`), un attachement distinct qui pèse en faveur de la clémence. Au jour 61, à 5 184 000 s, l'entretien produit le reçu privé `parcours:personne-10:5`. Le dossier du destinataire peut désormais citer Lin. Après la relève de Tomas et reprise JSON, Lin se souvient de son cours. Tomas n'a pas reçu la confidence du prédécesseur.

Les réactions dépendent des convictions propres à chaque fiche. Les études antérieures au départ sont générées avec le monde et la promotion existante. Le tirage sélectionne des cas publics, datés après la naissance et avant la promotion. L'année du cours est une approximation de la promotion. Le simulateur ne reconstitue pas le jour du cours.

### La remise en état des établis

Dans `famille-test`, **Maud**, née en 2128, machines, `personne-2`, a étudié à l'école technique de Tharsis. Un faux rapport d'accident fait partie de son passé (`passes/faux_rapport`). Elle peut le confier en entretien. Le cours qu'elle suit ensuite ne dévoile rien de ce rapport.

En septembre 2156, à Parole-Donnée (`h281`), la première promotion remet en état les établis de l'école avec les Compagnons de Bornéo (`monde:95`). Deux parcours séparés vérifient la différence entre nouvelle et apprentissage.

* À quai, le bord reçoit de `o48` la version n° 3 du fait 95. Après reprise, `evenements Terre` en restitue le texte et la source. Maud n'en tire aucune connaissance personnelle automatique.
* Au jour 1, `former brevet place Maud` réserve le cas dans le programme. Un rappel anticipé ne lui donne aucun souvenir du cours. Dans le parcours mené à terme, sauvegarde au jour 180 puis reprise, un jour de plus et `rappeler Maud`. Au jour 181, elle retient « Je veux contrôler l'établi avant de confier l'outil. » Sa conviction de sécurité augmente de quatre points. Elle conserve cette étude quand elle prend le commandement. Aucune signature, étude de la convention d'origine 91 ou visite de l'atelier ne lui est imputée.

Dans le même monde, **Ivo Vargas**, `p153`, 63 ans, signe pour l'Académie de Valles et **Jin Araujo**, `p165`, 42 ans, pour la Fédération des métiers de Gale (`monde:84`, mai 2156). Ils tiennent tous deux à transmettre. Ivo aspire aussi à bâtir ailleurs, Jin à protéger les gens. L'acte engage leurs institutions. Il ne prouve aucune participation aux travaux ultérieurs. Le terminal ne livre ni ces ambitions ni leur vécu privé. Dans `parole`, le même contrôle porte sur Sofia Moreau et Sefa Nguyen (`monde:19`, `p90` et `p98`).

### Un enfant du bord, des gestes distincts

Dans la préparation familiale S4 de `famille-test`, **Oumar Weber** naît sur `coque-bord-1` au jour 253 (`familles:naissance-1`, 21 794 400 s). La naissance ne donne de souvenir ni au nouveau-né ni à un parent absent. Dans le parcours S4, Maud s'occupe de lui à 21 794 460 s et Tomas à 21 794 520 s. Les actes sont distincts et les observations personnelles. Chez Maud la sécurité passe de 41 à 45, chez Tomas la solidarité de 34 à 38. Les visites suivantes laissent leurs traces sans rejouer l'effet du premier geste.

Le contrôle S3 indépendant commence par Tomas à 21 794 400 s (`familles:personne-11:accompagnement:personne-5:21794400`). Une séance d'étude à huit ans ne crée pas de promotion. Oumar s'engage aux machines à 19 ans avec le même identifiant `personne-11`. Après relève et reprise, à 19 puis 24 ans, son dossier indique la naissance à bord et ne lui donne aucun titre de pilote. Il peut suivre le cours de vol spatial. Au terme du cours, l'attestation porte son identifiant et sa date et survit à la reprise.

Ces contrôles préparent la gestation, placent les aidants, avancent les âges et appellent les journées d'entraînement. Ils ne simulent pas vingt-quatre ans de trajet ni une rencontre spontanée. Les variations chiffrées sont des résultats de ces graines.

## Contrats proposés

* **S3 et K**. Le propriétaire est toujours la fiche liée à `personne_id`. `personnalites.retenir` ajoute une influence datée, une source, une interprétation et l'effet réellement appliqué. `personnalites.souvenirs(fiche)` est un lecteur interne privé. Il sépare le vécu, le récit reçu et l'étude. L'interprétation reste une croyance individuelle. L'absence de trace ne vaut ni démenti ni connaissance. Aucun second registre ni autre horloge.
* **Vie du bord**. Un lien de travail devenu amitié ou conflit, un exercice transmis par un collègue, la réponse à une demande, un logement effectivement payé et un diplôme achevé ont des conséquences distinctes. Un logement atteste une attache, sans supposer la durée d'un séjour. Les convictions alimentent déjà les préférences et affinités de #144. Une expérience qui justifie encore le premier choix peut en accroître l'intensité sans inverser le classement. Le consensus reste possible. Aucune scène supplémentaire n'est obligatoire.
* **S4**. Pour le premier accompagnement d'un binôme, `temoignages.observer` appelle `biographies.geste_familial`. Ce dernier vérifie l'acte via `parcours_familiaux.parcours`, l'identité des deux participants, le rôle, la date et la capacité de l'observateur. Une parenté ou une assertion isolée ne suffit pas. S4 conserve la physiologie, la filiation, l'acte et l'enfance. La fiche de la personne née à bord n'obtient pas une seconde enfance à l'engagement.
* **S7**. `societe.origines.contextes` fournit les pièces publiques pertinentes de la région à l'inscription. Leur extrait est figé. Les formations couvertes sont le brevet, le chantier naval, le droit et le commandement. Sans le fournisseur, aucun cas local de remplacement n'est inventé. Un ancien cours ne reçoit pas de programme rétroactif. Les faits de S7 et leurs causes restent chez S7. `ames.vivre` préserve désormais les épisodes au-delà des six derniers.
* **S5**. Le dossier et le terminal ne lisent pas les valeurs ni les épisodes privés en direct. Entretien individuel, confidence et courrier passent par les droits du registre de témoignages. La relève ne copie aucun reçu. L'annuaire conserve l'identité publique, le rôle et la notoriété. `evenements` garde la voie des récits reçus. La projection des biens inscrits au nom d'une personne et les indicateurs publics d'organisation restent les abstractions existantes.
* **Formation au vol**. `vol` demeure le régime utilisé par le calcul d'accélération. `personnes.formation_vol` vérifie la pièce individuelle dans `service.formation_vol`. Un ancien régime seul ne donne plus de titre. Une interruption, une indisponibilité ou une nouvelle recrue copiée ne valide pas le cours. L'attestation est créée à la dernière journée effective. Les brevets de grade et les gains physiques existants sont conservés.
* **Proches à terre**. Un engagement de retour au quai et une nouvelle de la famille sont deux faits. Le registre conserve l'échéance, le courrier porte émission, origine et destinataire. Une liaison, la politique de courrier, le délai et la disponibilité conditionnent la remise. Un mariage prévu reste une date prévue. L'ancien modèle de nouvelles de naissance ou décès reste une abstraction familiale avec émetteur collectif. Il ne matérialise pas encore chaque proche extérieur ni le trajet de son message.

Les scénarios courts de `passes` conservent leur tirage initial historique. Ils ne bornent pas le nombre d'études, de domiciles, de faits, de liens ou de souvenirs accumulés. Les cas pris en charge sont extensibles. Les migrations individuelles détaillées, les retrouvailles et les chaînes de récits contradictoires restent à raccorder à des actes et à des personnes identifiées. Les fausses déclarations existantes gardent leurs voies de découverte. Le lot n'ajoute pas de fabrication de faux. Aucune modification du catalogue matériel, des technologies, de la conduite du monde ou du rythme des quarts. La pause de rencontre peut être levée sans répondre.

## Ce qui est à reprendre

Le socle observé du dépôt est `main` après #141, `a2a7e6b7686266998d1793ff0201e56b7ea9cca1`, arbre `f909d12f4965d06d0c4548316b6a6b1eca972948`. La PR source #144, ouverte en brouillon lors du contrôle, a pour tête `ff4d86745329964912e77bc69005d5565872b224`, arbre `b73d2d6dc35fd8acecc5223de136593ba0b74412`. Sa base annoncée par GitHub est `f8005bfc44785e78641d05dc04824491166a3504`. La **base effective de travail** est sa fusion de contrôle GitHub `c4ec77f1073dbd01e0f3f16a88b4a9544d674f52`, arbre `74bc1cf64498a297e6b9f94177235c0af3a6563e`, parents #141 puis tête #144.

**S0** peut examiner les seuls deltas S3 après application de #144. Éviter de reprendre le commit de fusion technique ou une deuxième copie de #144. Les fichiers partagés restent soumis à sa composition et les assertions à l'avis de S1.

| Commit S3 | Arbre | Objet |
| --- | --- | --- |
| `4aaf8e0233d4793114dc4bad14e9961864841e1e` | `853bfa79c3749f17b5e0720fa7d972fc317849fa` | Études, relations, gestes, confidences et identités |
| `e92bad10e7c1a2804eb69626162436abfc79f99a` | `5a1b193c5d2ff69699f746ba779a5309b403de6b` | B1, échéances et courrier réellement reçu |
| `0b7b0157a7f56c7c6803ffb3fccfe7b3a65dbede` | `efb6f74c1e0d43b7fe52c4dba5d04e9514fbb144` | Histoire locale, conservation et annuaire |
| `87e31a73d790b2ed6ce052491454b38d60f7e612` | `bf536c7205ddeed82bc4a9c631fa2a67e7dc98dd` | Dates et citations |
| `604be589f60fd78d118dd59556521106c9d62fcd` | `5f859be0f5e7ad4884958d35a2ad045111ce40ba` | Distinguer aptitude et formation au vol |

Le delta de code touche `chantier/{biographies,carriere,dossiers,interface,passes,personnalites,personnel,personnes,temoignages,vie}.py`, `societe/{ames,ecrans}.py` et `tests/test_{biographies,histoires_carriere,passes}.py`. Les trois scripts de preuve et cette note se trouvent dans le dossier de session et ne font pas partie du moteur.

## Recette reproductible

Les essais locaux utilisent **CPython 3.12.14**, la racine du worktree courant et les variables suivantes. Chaque commande s'exécute sur la référence indiquée. Pour les contrôles détachés, pointer `preuves` sur le dossier de session publié avec cette note et `preuves4` sur celui de S4 à `a198fbf4fcff0f220947f5d4a346ae94873a3d2b` (arbre `bff284c841c9dde87ad6a248ff4d60eb253172e4`). Les identifiants de commits locaux sont des témoins, leurs arbres peuvent se recalculer par fusion locale des deux parents indiqués.

```bash
export QT_QPA_PLATFORM=offscreen PYTHONDONTWRITEBYTECODE=1 PYTHONHASHSEED=42 PYTHONPATH="$PWD"
s3=LV-TEMOIGNAGES-20261229-6f3c91a2-BIO
s4=LV-S4-695ef9c1-BIO
```

**Référence avant correction.** Le contrôle initial de #144 sur `c4ec77f1` reproduit les trois échecs de [l'intégrale 53111836728](https://github.com/ThomasValbret/Le-vaisseau/actions/runs/53111836728). La commande locale ci-dessous donne 42 succès et 3 échecs sur 45. La rapide de #144 n'évaluait pas ces trois cas.

```bash
python -m unittest -v tests.test_histoires_carriere tests.test_passes tests.test_voix tests.test_personnalites tests.test_temoignages_biographies_identites
```

* `test_chaque_scene_peut_diviser_le_bord` et `test_une_mission_ordinaire_s_y_prete_aussi` restent inchangés. Quand une histoire personnelle pousse déjà vers l'option retenue, l'intensité de son apport compte pour la prise de parole. Le nouveau témoin de consensus vérifie qu'aucune opposition n'est forcée.
* `test_ancienne_sauvegarde_partielle_garde_dates_et_confidence` compare l'intégralité de la structure migrée, conserve l'adresse héritée, vérifie le droit nominatif par identifiant, la double reprise et la non-transmission après relève. L'égalité avec le dictionnaire d'avant migration exigeait de renoncer à cette protection.
* Pour `test_une_promesse_tenue_ou_trahie`, le test de la promesse manquée prépare un vol effectif. Un second cas maintient l'amarrage malgré la mission. Les seuils de confiance et les assertions sur les deux effets subsistent.

**Sources S3 seules au-dessus de #144.** La sélection sur `87e31a73` a réussi 186 essais, dont la simulation longue de société. Le dernier delta ajoute les deux essais de vol au fichier `test_biographies.py` qui en compte désormais 18. Sur `604be589`, la sélection ci-dessous se concentre sur le terminal, les droits et les traces à la place du module social complet. Les sélections se recouvrent.

```bash
# 87e31a73
python -m unittest -v tests.test_biographies tests.test_histoires_carriere tests.test_passes tests.test_voix tests.test_personnalites tests.test_temoignages_biographies_identites tests.test_commandement tests.test_dossiers tests.test_personnel tests.test_temoignages_confidences tests.test_temoignages_connaissances tests.test_familles tests.test_enfance tests.test_temoignages tests.test_receptions_evenements tests.test_volontes tests.test_protection_personnes
# 604be589
python -m unittest -v tests.test_biographies tests.test_histoires_carriere tests.test_passes tests.test_voix tests.test_personnalites tests.test_temoignages_biographies_identites tests.test_commandement tests.test_dossiers tests.test_personnel tests.test_temoignages_confidences tests.test_temoignages_connaissances tests.test_familles tests.test_enfance tests.test_temoignages tests.test_receptions_evenements tests.test_volontes.Monde.test_commandes_de_la_partie tests.test_temoignages_mensonges tests.test_temoignages_s3 tests.test_temoignages_inventaire tests.test_protection_personnes
```

**Contrôles croisés sur le code `604be589`.**

1. Ajouter S4 `856f000b5333d1c6a17f147d797b7c089323c555` (arbre `3125acefe2c7d5d4945e6c00f5ab5c086bfb82d7`). Commit local `b72581e289376cb732d7e3fd6b69d0f7ea83ea86`, arbre `aa0fb4112d009bef2eef15cfbfcc266c0821c932`.
2. À ce résultat ajouter S7 `d9b44729f211ea9244b93d50b1d781e5c0d21c4b` (arbre `618c834bc68ce18afc1074f4971bec1e0204f0c9`). Commit local `e85109704afb915bc4ec86f12f61719777da110e`, arbre `ddca3af864ee2a60a63b5bab48ced7033d0a1b57`. La tête S7 `604210f9e6cfc7d3b883737cdc888145318eeddd` n'ajoute que la note H1. Ne pas reprendre la version intermédiaire `630aa142`.

```bash
# S3 + S4
python -m unittest -v tests.test_biographies tests.test_parcours_familiaux tests.test_histoires_carriere tests.test_familles tests.test_enfance tests.test_temoignages_confidences tests.test_passes.Vies tests.test_voix.Voix.test_chaque_scene_peut_diviser_le_bord tests.test_passes.Plaider.test_une_mission_ordinaire_s_y_prete_aussi tests.test_continuations_spatiales.Continuations.test_poursuite_ancree_au_dela_de_30000_km tests.test_dossiers tests.test_commandement
python "$preuves/$s3-portraits.py"
# S3 + S4 + S7
python -m unittest -v tests.test_biographies tests.test_parcours_familiaux tests.test_histoire_locale tests.test_histoires_carriere tests.test_passes tests.test_voix tests.test_receptions_evenements tests.test_personnalites tests.test_personnel.Etudes tests.test_occurrences tests.test_volontes.Monde.test_commandes_de_la_partie tests.test_continuations_spatiales.Continuations.test_poursuite_ancree_au_dela_de_30000_km tests.test_dossiers tests.test_commandement
python "$preuves/$s3-portraits.py" --s7
# Sur les deux compositions
python "$preuves/$s3-famille.py"
python "$preuves4/$s4-courrier.py"
python "$preuves4/$s4-portraits.py" --exiger-evolution
# Diagnostic séparé, assertion finale en échec
python "$preuves/$s3-quarts.py"
```

| Sélection ciblée sur le dernier code | Réussis | Échecs | Ignorés ou annulés |
| --- | ---: | ---: | ---: |
| S3 sur #144 | 182 | 0 | 0 |
| Avec S4 | 95 | 0 | 0 |
| Avec S4 puis S7 | 132 | 0 | 0 |

Les suites se recouvrent. Les scripts de portraits, le courrier et le parcours familial ne sont pas à additionner aux tests. Les portraits S3 utilisent la carrière, ses commandes et des sauvegardes JSON. Le témoin à quai sollicite directement le chemin d'écoute de `reseau._a_bord`. Les sept ajouts privés par signataire vérifient la conservation et le cloisonnement. Aucun de ces marqueurs de test n'est un événement historique publié par S7.

**Réserve ouverte pour S0, S4, S2 et S1** ([signalement sur #7](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8293198649)). Le diagnostic de quarts échoue sur chacun des deux arbres locaux. À J3, `convoquer Maud` puis 900 secondes d'avance demandée, en reprenant le reliquat de la pause de rencontre. À 195 300 s, un seul reçu du faux rapport d'accident, texte et auteur identiques, aucun reçu privé pour le successeur. La date de remise vaut **195 240 s avec pas 1 et 195 000 s avec pas 5**. Même écart après sauvegarde et reprise à +1 s. La dernière assertion impose l'égalité, elle reste rouge. Diagnostiquer les déplacements et la datation au moment de la rencontre sur le lot partagé. Aucune compensation ajoutée au registre.

**Essais intermédiaires.** Une invocation de développement citait le module inexistant `tests.test_vie` et a donné une erreur de chargement. Les commandes ci-dessus emploient les modules réels. Le premier essai d'agenda a révélé une confidence prêtée au successeur, puis corrigée. La première version du contrôle familial sautait l'arrivée de l'adulte dans le rôle des quarts et échouait à valider le titre. La version fournie constate l'absence de progression hors du rôle, exécute une seconde de jeu, vérifie la présence, puis exerce toutes les journées requises. La première version du diagnostic temporel supposait une avance sans pause. La version fournie traite la pause et conserve la contre-épreuve de datation.

Les rapides de branche [53211653465](https://github.com/ThomasValbret/Le-vaisseau/actions/runs/53211653465), [53212483242](https://github.com/ThomasValbret/Le-vaisseau/actions/runs/53212483242) et [53213559925](https://github.com/ThomasValbret/Le-vaisseau/actions/runs/53213559925) ont testé respectivement `4aaf8e02`, `e92bad10` et `87e31a73`. Journaux contrôlés, CPython 3.12.16, compilation et 221 succès par exécution de `python -m unittest -q tests.test_quai tests.test_hybride tests.test_sante tests.test_campagne`. Elles ne couvrent pas les nouveaux cas de biographie. Les résultats de la tête documentaire sont à lire sur #7. Aucune intégrale lancée par S3. Qualification d'ensemble et avis indépendant restent à S0 et S1, notamment sur les délais, la migration des droits, la distinction des titres et le calcul des avis. Les seuils démographiques historiques de la suite sociale ne constituent pas une validation de conception par S3.
