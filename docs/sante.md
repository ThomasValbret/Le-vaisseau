# Santé, anatomie, physiologie et toxicologie

Ce chantier ajoute un moteur autonome dans `chantier/sante.py`. Il ne remplace ni l’infirmerie, ni les besoins, ni la nutrition, ni les quarts, ni les combats. Son état vit dans `c.vie["sante"]`, reste sérialisable en JSON et n’impose aucun raccord aux interfaces existantes.

Le but est un modèle de hard science-fiction cohérent et testable, **pas un calculateur médical clinique**. Les mécanismes, les organes, les doses, les traitements et les informations disponibles restent distincts. Les nombres normalisés sur 1 000, les références toxicologiques, les délais et les vitesses sont des **paramètres de scénario**, jamais des constantes cliniques universelles ni des recommandations de soins.

## 1. Six niveaux qui ne se confondent pas

1. **Étiologie** : évènement, agent ou maladie à l’origine de l’épisode, par exemple `collision_outil`, `infection:salmonella`, `intoxication:morphine` ou `avc_ischemique:thrombose`.
2. **Mécanisme** : processus produit par cette cause, par exemple tranchant, hémorragie, ischémie, prolifération microbienne ou blocage pharmacologique.
3. **Atteinte anatomique** : partie du corps, profondeur, tissus traversés, région cérébrale ou connexion lésée.
4. **Évolution physiologique** : saignement, coagulation, inflammation, charge microbienne, résorption, élimination, hypoxie, nécrose ou récupération du tissu viable.
5. **Capacités réelles** : conscience, mobilité, préhension latéralisée, audition, vision, digestion, reproduction, respiration, circulation, communication, cognition, mémoire, équilibre et immunité.
6. **Information du joueur** : signes observables, suspicion d’examen, diagnostic confirmé et droits d’accès au dossier.

Une ischémie n’est donc pas enregistrée comme sa propre cause. `avc_ischemique()` écrit explicitement la chaîne suivante :

```text
avc_ischemique:thrombose → ischemie → hemiplegie_droite
```

`chaine_causale(c, nom, cible)` restitue cette structure. Pour une infection, l’agent est l’étiologie et la prolifération avec la réaction infectieuse est le mécanisme. Pour un traumatisme, le mot-clé `etiologie=` conserve l’évènement causal sans le confondre avec `mecanisme=`.

Une fonction peut être perdue par destruction locale, interruption nerveuse, déconnexion cérébrale, hypoxie ou association de plusieurs causes. Une incapacité physique n’est pas une inutilité professionnelle : le moteur fournit des capacités, et chaque activité pourra définir ses propres besoins.

## 2. Anatomie et profondeurs

Le modèle comporte **31 parties anatomiques** : tête, cou, colonne, mâchoire, thorax, abdomen, quatre membres, deux mains, deux pieds, deux yeux, deux oreilles, voies respiratoires, cœur, deux poumons, foie, deux reins, estomac, intestin, pancréas, rate, gonades et organe reproducteur. Les mains et pieds dépendent de leur membre proximal.

Les profondeurs disponibles dépendent de la partie :

| Clé | Interprétation |
|---|---|
| `epiderme` | atteinte épidermique |
| `derme` | atteinte dermique |
| `hypoderme` | tissu sous-cutané |
| `muscle` | plan musculaire |
| `os` | atteinte osseuse |
| `organe` | parenchyme ou organe |

L’abdomen ne possède pas de couche `os` dans ce modèle. Un œil ou un poumon est directement représenté comme organe. Une fracture d’un membre, une lésion nerveuse et une hémorragie interne ne produisent donc pas la même conséquence.

### Fracture fermée et trajet ouvert jusqu’à l’os

À gravité et profondeur osseuse égales :

- un **contondant** peut casser l’os tout en laissant la peau fermée, avec hémorragie interne mais sans contamination externe automatique ;
- `ouvert=True` permet aussi une fracture ouverte contondante, avec trajet et flux externe ajoutés sans changer les dommages profonds déjà calculés ;
- un **tranchant** atteint tout le trajet, ouvre la plaie et ajoute hémorragie externe et contamination ;
- un **perforant** endommage le trajet avec une cible profonde dominante et deux destinations de saignement distinctes ;
- un **écrasement** associe destruction de plusieurs tissus et forte nécrose ;
- brûlure, agent chimique, froid et irradiation ont des répartitions propres de dommage et de nécrose.

Une compression agit sur le flux externe accessible, pas sur le flux interne. Une immobilisation favorise la consolidation sans fermer une plaie. Une suture réduit le flux externe sans réparer l’os ni supprimer la contamination.

## 3. Dommage réversible, nécrose et tissu débridé

Chaque tissu lésé possède trois valeurs :

- `vivant` : dommage encore réversible, qui diminue si l’oxygénation, la volémie, la nutrition et l’état infectieux le permettent ;
- `necrose` : perte fonctionnelle irréversible, qui ne décroît jamais spontanément ;
- `necrotique` : tissu mort encore présent et accessible au débridement.

Le débridement met `necrotique` à zéro et réduit la contamination, mais conserve `necrose`. La consolidation osseuse est beaucoup plus lente sans immobilisation. Les délais paramétrés vont de quelques jours pour l’épiderme à plusieurs semaines pour l’os dans des conditions favorables ; ils servent à comparer des scénarios et non à prédire une guérison individuelle.

## 4. Sang, circulation, respiration et oxygène

Le volume sanguin initial est paramétré à **70 mL/kg**. Chaque blessure possède deux débits indépendants en mL/min : `hemorragie_externe` et `hemorragie_interne`. Les pertes prélèvent le même volume sanguin total tout en restant comptabilisées séparément.

La circulation dépend du cœur, de la volémie, du choc inflammatoire, des maladies et des effets toxiques. La respiration dépend des deux poumons, des voies respiratoires et de la commande du tronc cérébral. L’oxygénation évolue progressivement vers une cible déterminée par l’apport en oxygène, la respiration, la circulation et le transport de l’oxygène. Le modèle sépare aussi l’oxygène disponible dans le sang de son utilisation cellulaire : le cyanure peut ainsi léser l’utilisation cellulaire sans être un simple équivalent du monoxyde de carbone.

Un garrot est limité à une hémorragie externe de membre. Il ne touche pas le flux interne et, après le délai paramétré de 120 minutes, ajoute une nécrose distale.

Le décès résulte d’une défaillance explicite : destruction du tronc cérébral, destruction cardiaque non suppléée, effondrement circulatoire hémorragique, anoxie cérébrale prolongée ou choc septique réfractaire. Il n’existe pas de variable `points_de_vie`.

## 5. Cerveau : région, perfusion et connexion

Les régions sont le tronc cérébral, le thalamus, le préfrontal, la mémoire, les deux aires motrices, la production et la compréhension du langage, les deux aires visuelles, l’aire auditive et le cervelet. Le réseau conserve des connexions indépendantes de l’intégrité du parenchyme.

| Mécanisme | Effet |
|---|---|
| `ischemie` | déficit de perfusion régional et progression graduée vers la nécrose |
| `necrose` | perte régionale irréversible immédiate |
| `deconnexion` | réduction d’une connexion précise entre deux aires |
| `axonale_diffuse` | réduction de l’ensemble des connexions sans nécrose régionale automatique |

La reperfusion arrête la progression future de l’ischémie sans retirer la nécrose constituée. Une déconnexion peut isoler une région intacte. Les aires motrices sont latéralisées : `moteur_gauche` commande le côté droit et inversement. L’audition dépend à la fois des oreilles et de l’aire auditive ; la vision dépend des yeux et des aires visuelles.

## 6. Contamination, infection et agents alimentaires

Une plaie contaminée n’est pas encore une infection déclarée. La contamination détermine un risque par minute, avec un tirage déterministe indexé par la graine, la personne, la lésion et la minute absolue.

Le moteur distingue surtout :

- une **toxine déjà formée dans l’aliment**, qui entre dans `expositions` avec résorption et élimination ;
- un **agent vivant ingéré**, qui entre dans `infections` avec charge, croissance, immunité et incubation.

Les incubations ci-dessous sont des points de scénario simplifiés, pas des intervalles cliniques exhaustifs. Les charges et seuils de symptômes sont normalisés.

| Agent | Incubation de jeu | Manifestations principales | Antimicrobien automatique |
|---|---:|---|---|
| `bacterie`, `virus`, `champignon` | immédiate | fièvre puis sepsis | selon la classe générique |
| `salmonella` | 12 h | diarrhée, fièvre, déshydratation | antibiotique |
| `campylobacter` | 36 h | diarrhée, fièvre, sang | antibiotique |
| `e_coli_stec` | 48 h | crampes, diarrhée sanglante, risque de SHU | **refusé** dans ce modèle |
| `listeria` | 24 h | fièvre, signes neurologiques, sepsis | antibiotique |
| `shigella` | 24 h | diarrhée, fièvre, déshydratation | antibiotique |
| `vibrio_cholerae` | 12 h | diarrhée aqueuse, déshydratation, choc | antibiotique |
| `clostridium_perfringens` | 8 h | crampes et diarrhée | aucun |
| `norovirus` | 12 h | vomissements, diarrhée, déshydratation | aucun |
| `hepatite_a` | 15 jours | fatigue, ictère, atteinte hépatique | aucun |
| `candida` | immédiate | fièvre puis sepsis | antifongique |
| `aspergillus` | immédiate | toux puis insuffisance respiratoire | antifongique |

Un antimicrobien inadapté retourne `applique=False` et ne modifie ni la charge ni le traitement actif. Pour STEC, le refus explicite documente le risque de syndrome hémolytique et urémique au lieu de laisser appliquer un antibiotique générique. La réhydratation réduit le signe de déshydratation et soutient le remplissage, mais ne supprime ni le choléra, ni un autre agent infectieux ou toxique.

## 7. Maladies chroniques et comorbidités

`maladie()` enregistre une maladie active avec sa gravité et son étiologie. Les dix profils disponibles sont :

| Maladie | Effet physiologique principal |
|---|---|
| `diabete` | immunité et cicatrisation réduites |
| `asthme` | réserve respiratoire réduite et interactions bronchospastiques |
| `insuffisance_cardiaque` | circulation réduite |
| `insuffisance_renale` | clairance rénale et immunité réduites |
| `insuffisance_hepatique` | clairance hépatique et coagulation réduites |
| `anemie` | transport de l’oxygène réduit |
| `coagulopathie` | hémostase réduite |
| `epilepsie` | convulsions possibles lors d’une forte fièvre |
| `immunodepression` | défenses anti-infectieuses réduites |
| `trouble_anxieux` | manifestation anxieuse sans confusion avec une lésion organique |

La simple coexistence produit déjà des effets combinés. Des interactions nommées ajoutent aussi des conséquences propres : interaction cardio-rénale, retentissement mutuel rein–foie, anémie avec insuffisance cardiaque, coagulopathie aggravée par une insuffisance hépatique, immunodéficience combinée, diabète avec infection, asthme avec infection respiratoire et épilepsie avec fièvre. `interactions()` expose ces mécanismes au moteur, pas comme diagnostics publics.

## 8. Expositions : substance, dose, voie et temps

`exposer()` exige une substance déclarée, une dose positive, une voie compatible et une minute absolue. L’origine peut être un accident, l’alimentation, un médicament, un abus de substance, une arme chimique ou toute autre étiquette fournie par le scénario.

Chaque exposition conserve : substance et classe, dose et unité d’entrée, référence et unité de référence, voie, durée, réservoir, niveau, pic, dose absorbée normalisée, antidotes et lésions créées.

### Résorption et élimination

Pour une dose administrée hors inhalation continue :

```text
réservoir initial = dose / référence × biodisponibilité
transfert par minute = réservoir × vitesse_de_résorption
niveau = niveau + transfert − élimination
```

L’élimination dépend du profil et des clairances rénale, hépatique ou pulmonaire. La clairance `mixte` combine métabolisme hépatique et élimination rénale de métabolites. Une insuffisance d’organe modifie donc l’évolution au lieu de jouer seulement sur les symptômes.

Pour une inhalation continue :

- `dose` est la **concentration ambiante**, en ppm ou mg/m³ selon le profil ;
- `duree` est le nombre de minutes dans l’atmosphère ;
- la référence est exprimée en **concentration × temps**, par exemple ppm·min ou mg·min/m³ ;
- chaque minute ajoute un apport au réservoir, jusqu’à la fin de l’exposition ;
- la décontamination ou le retrait de l’atmosphère arrête cet apport, sans supprimer rétroactivement la dose déjà absorbée.

Le `niveau` est une grandeur pharmacologique normalisée de scénario, pas une concentration plasmatique mesurée. Les symptômes sont déclenchés à des seuils croissants de ce niveau. Les lésions retardées utilisent la dose absorbée et le temps écoulé ; elles peuvent s’aggraver avec la dose cumulée sans créer un nouvel identifiant de lésion chaque minute.

Abréviations de l’inventaire : `PO` ingestion, `IV` intraveineuse, `IM` intramusculaire, `SC` sous-cutanée, `INH` inhalation, `IN` intranasale, `CUT` cutanée, `OC` oculaire. Une exposition cutanée ou oculaire exige une partie anatomique.

## 9. Inventaire toxicologique de scénario

Les références ci-dessous servent uniquement à normaliser les scénarios. Elles ne sont ni des doses sûres, ni des doses létales, ni des seuils universels. Les manifestations sont listées dans l’ordre de leurs seuils croissants.

### Médicaments et substances

| Substance | Référence de scénario | Voies | Manifestations à niveaux croissants |
|---|---|---|---|
| `paracetamol` | 150 mg/kg | PO, IV | nausées, hépatotoxicité retardée |
| `morphine` | 1 mg/kg | PO, IV, IM | myosis, somnolence, dépression respiratoire, coma |
| `heroine` | 0,5 mg/kg | IV, IM, INH | myosis, somnolence, dépression respiratoire, coma |
| `tramadol` | 3 mg/kg | PO | somnolence, dépression respiratoire, convulsions |
| `diazepam` | 1 mg/kg | PO, IV, IM | somnolence, ataxie, coma |
| `ethanol` | 1 g/kg | PO | désinhibition, ataxie, vomissements, coma |
| `cocaine` | 2 mg/kg | PO, IV, IN, INH | tachycardie, agitation, douleur thoracique, convulsions |
| `methamphetamine` | 1 mg/kg | PO, IV, INH | tachycardie, hyperthermie, agitation, convulsions |
| `insuline` | 0,5 UI/kg | IV, SC, IM | sueurs, tremblements, confusion hypoglycémique, convulsions |
| `warfarine` | 0,2 mg/kg | PO | saignements, hémorragie |
| `heparine` | 100 UI/kg | IV, SC | saignements, hémorragie |
| `ibuprofene` | 10 mg/kg | PO | douleurs gastriques, saignements |
| `sertraline` | 5 mg/kg | PO | agitation, tremblements, syndrome sérotoninergique |
| `phenelzine` | 1 mg/kg | PO | insomnie, hypertension, syndrome sérotoninergique |
| `propranolol` | 2 mg/kg | PO, IV | bradycardie, hypotension, choc cardiogénique |
| `lithium` | 1 mmol/kg | PO | tremblements, confusion, convulsions |

### Gaz, produits chimiques et agents de guerre

| Substance | Référence de scénario | Voies | Manifestations et atteintes |
|---|---|---|---|
| `monoxyde_carbone` | 20 000 ppm·min | INH | céphalées, vertiges, confusion, perte de conscience ; transport de l’oxygène réduit |
| `cyanure` | 1 mg/kg ; INH : 1 000 ppm·min | PO, IV, INH, CUT | anxiété, tachypnée, confusion, coma ; utilisation cellulaire de l’oxygène réduite |
| `chlore` | 3 000 ppm·min | INH | toux, brûlure oculaire, bronchospasme, œdème pulmonaire et lésion des voies respiratoires |
| `phosgene` | 3 000 ppm·min | INH | irritation puis œdème retardé et lésion des deux poumons |
| `ammoniac` | 5 000 ppm·min | INH | toux, brûlure oculaire, laryngospasme et lésion locale |
| `sarin` | 1 mg/kg ; INH : 100 mg·min/m³ | INH, CUT, PO, IV | myosis, salivation, bronchospasme, fasciculations, convulsions |
| `vx` | 0,1 mg/kg ; INH : 10 mg·min/m³ | INH, CUT, PO, IV | même famille cholinergique, persistance et puissance propres au scénario |
| `moutarde_soufre` | CUT : 1 mg/cm² ; OC : 0,1 mg ; INH : 1 000 ppm·min | INH, CUT, OC | érythème, brûlures retardées, détresse respiratoire et lésion locale |
| `caustique` | 1 unité/kg | PO, CUT, OC, INH | brûlure, douleur intense, risque de perforation ; cible digestive, respiratoire ou locale selon la voie |
| `methanol` | 1 g/kg | PO, IV | ébriété, acidose retardée, troubles visuels et atteinte des deux yeux |
| `ethylene_glycol` | 1 g/kg | PO, IV | ébriété, acidose retardée et atteinte des deux reins |

### Toxines biologiques

| Substance | Référence de scénario | Voies | Manifestations |
|---|---|---|---|
| `toxine_botulinique` | 1 unité/kg | PO, INH, IV | ptosis, diplopie, dysphagie, paralysie descendante, insuffisance respiratoire |
| `enterotoxine_staphylococcique` | 1 unité/kg | PO | vomissements, crampes, déshydratation |
| `toxine_cereulide` | 1 unité/kg | PO | vomissements, crampes, atteinte hépatique rare |
| `aflatoxine` | 1 mg/kg | PO | troubles digestifs et hépatotoxicité retardée |
| `saxitoxine` | 1 unité/kg | PO, INH | paresthésies, faiblesse, paralysie, insuffisance respiratoire |

Les toxines alimentaires préformées ne prolifèrent pas. `exposer_aliment()` choisit automatiquement une exposition ou une infection selon l’agent déclaré.

## 10. Effets retardés et lésions d’organe

Les effets suivants sont reliés à l’anatomie au lieu de rester des messages textuels :

| Exposition | Délai paramétré | Atteinte créée si la dose absorbée suffit |
|---|---:|---|
| paracétamol | 12 h | lésion hépatique, atténuée par une NAC précoce |
| méthanol | 6 h | lésion des deux yeux, fortement atténuée par le fomépizole précoce |
| éthylène glycol | 6 h | lésion des deux reins, avec la même logique de protection métabolique |
| phosgène | 3 h | lésion pulmonaire bilatérale |
| moutarde sulfurée | 2 h | lésion locale retardée |
| aflatoxine | 24 h | lésion hépatique retardée |
| chlore, ammoniac, caustique | selon la résorption | lésion locale adaptée à la voie |

Ces délais sont des choix de jouabilité et ne reproduisent pas toute la variabilité clinique. La lésion constituée ne disparaît pas parce qu’un antidote est administré tardivement. Une lésion irritante déjà créée peut recevoir des dommages supplémentaires si l’exposition continue.

## 11. Antidotes, décontamination et supports

Le moteur distingue quatre natures d’action :

- **étiologique** : supprime ou réduit l’agent causal, par exemple dialyse d’un composé ciblé ou élimination accélérée du CO ;
- **mécanistique** : bloque un récepteur, protège un organe, inhibe une métabolisation toxique ou réactive une enzyme sans faire disparaître l’exposition initiale ;
- **symptomatique** : améliore une manifestation sans traiter la cause ;
- **support** : réduit un réservoir, décontamine ou maintient une fonction.

| Action | Cible | Mode et limite essentielle |
|---|---|---|
| `naloxone` | opioïdes, dont tramadol | antagonisme mécanistique ; restaure la fonction sans éliminer la morphine |
| `n_acetylcysteine` | paracétamol | protection hépatique dépendant du délai, sans régénération d’une lésion constituée |
| `hydroxocobalamine` | cyanure | accélération de l’élimination |
| `atropine` | organophosphorés | réduction symptomatique des effets cholinergiques, sans élimination |
| `pralidoxime` | organophosphorés | réactivation mécanistique ; ne réduit pas directement le niveau de sarin |
| `fomepizole` | méthanol, éthylène glycol | inhibition de la formation de métabolites toxiques selon le délai |
| `glucose` | insuline | correction symptomatique de la manifestation hypoglycémique |
| `vitamine_k` | warfarine | restauration mécanistique différée de la coagulation, paramétrée à 4 h |
| `protamine` | héparine | neutralisation mécanistique de l’effet |
| `dialyse` | méthanol, éthylène glycol, lithium | accélération de l’élimination |
| `oxygene_100` | monoxyde de carbone | accélération de l’élimination, sans effacer immédiatement l’hypoxie passée |
| `antitoxine_botulinique` | toxine botulique | élimination de la fraction encore accessible, sans reconstruction anatomique |
| `charbon_active` | ingestion sélectionnée | réduit seulement le réservoir digestif, dans un délai limité et si la conscience le permet |
| `decontamination` | peau, œil ou atmosphère | réduit le réservoir externe ou arrête l’apport inhalé |

Le charbon est refusé pour une voie non digestive, une substance non adsorbée ou corrosive, une administration trop tardive ou un risque d’inhalation dans le modèle. Aucun antidote n’est un bouton de guérison générale.

## 12. Interactions médicamenteuses, toxiques et morbides

Les interactions agissent sur les capacités, les clairances ou les symptômes ; elles ne sont pas seulement des étiquettes de journal. Certaines sont une aggravation d’un effet existant, d’autres créent un syndrome qui n’appartient à aucune exposition isolée.

| Interaction | Conséquence dans le moteur |
|---|---|
| opioïde + benzodiazépine, alcool ou autre dépresseur | dépression respiratoire et baisse de conscience combinées |
| deux agents sérotoninergiques actifs | syndrome sérotoninergique, hyperthermie et clonus |
| anticoagulant + AINS ou ISRS | coagulation diminuée et risque hémorragique accru |
| cocaïne + éthanol | cardiotoxicité de l’association |
| asthme + bêta-bloquant | bronchospasme supplémentaire |
| asthme + dépresseur respiratoire | aggravation de la réserve ventilatoire |
| asthme + infection respiratoire | bronchospasme infectieux |
| diabète + infection | immunité et cicatrisation supplémentairement réduites |
| épilepsie + fièvre | convulsions sur fièvre |
| insuffisance rénale + insuffisance hépatique | réduction supplémentaire des deux clairances |
| insuffisance cardiaque + insuffisance rénale | interaction cardio-rénale |
| insuffisance cardiaque + anémie | intolérance à l’effort et transport d’oxygène aggravé |
| insuffisance hépatique + coagulopathie | saignements anormaux et hémostase aggravée |
| diabète + immunodépression | immunodéficience combinée |
| insuffisance rénale + AINS | clairance rénale encore réduite |
| coagulopathie + anticoagulant | aggravation du risque de saignement |
| insuffisance cardiaque + stimulant | aggravation cardiaque |
| anémie + monoxyde de carbone | transport d’oxygène aggravé |
| monoxyde de carbone + cyanure | asphyxie combinée par deux mécanismes distincts |
| organophosphoré + dépresseur respiratoire | aggravation respiratoire combinée |

La présence d’une interaction ne révèle pas automatiquement son étiologie au joueur. Les signes publics remplacent, par exemple, `bronchospasme_beta_bloquant` par `bronchospasme` et `cardiotoxicite_cocaine_ethanol` par une manifestation cardiaque générique. Les identifiants exacts restent accessibles au moteur par `interactions()` ou au dossier après un examen adapté.

## 13. Nerfs, amputations, prothèses et assistances

- `lesion_nerveuse()` réduit la commande d’une partie sans créer de fracture ni de dommage tissulaire.
- `amputer()` conserve une perte anatomique permanente. Les parties distales d’un membre amputé perdent aussi leur fonction biologique.
- `prothese()` est acceptée après amputation d’un membre ou de son parent. Son efficacité restaure une fonction sans effacer l’amputation, sans réparer les tissus et sans suppléer une commande cérébrale détruite. Une prothèse proximale peut fournir une fonction terminale réduite ; une prothèse spécifique distale conserve sa propre valeur.
- `assistance(..., "respiratoire")` supplée temporairement la commande ventilatoire, mais reste limitée par les poumons et les voies aériennes.
- `assistance(..., "circulatoire")` fournit un débit mécanique dépendant du remplissage. Elle peut maintenir temporairement une fonction cardiaque détruite ; son arrêt révèle la défaillance sous-jacente.
- `assistance(..., "rehydratation")` soutient transitoirement le remplissage et réduit le signe de déshydratation, sans créer de sang, arrêter une hémorragie ou supprimer un agent.
- `arreter_assistance()` interrompt immédiatement un support actif ; les dispositifs ont aussi une expiration en minutes absolues.

Ces capacités sont réelles pour le moteur et ne constituent pas un diagnostic ou une description visible du matériel.

## 14. Milieu de vie et nutrition

`regler_milieu()` conserve une gravité et un confinement. Une gravité très faible ajoute progressivement une atrophie aux membres ; un confinement élevé augmente progressivement le stress. Le retour à un environnement moins contraignant réduit lentement le stress, sans régénération instantanée des tissus.

Le moteur santé ne déduit jamais la nutrition pendant ces évolutions. Cela évite une double peine avec le moteur des repas. La nutrition reçue dans l’état santé influence déjà la réparation, l’immunité et la reproduction systémique ; son calcul reste au module nutritionnel.

## 15. Suspicion, diagnostic et matériel

`diagnostiquer()` reçoit une `competence` et un `materiel` entre 0 et 1 000, sans grade, poste ou spécialité écrit en dur. Le tirage dépend de la graine, de la personne, de la cible et de la minute.

Un échec ne confirme aucun mécanisme. Il peut néanmoins enregistrer une `suspicion` avec :

- une orientation générale, par exemple `lesion_traumatique_possible` ;
- une `confiance_examen` dérivée des moyens disponibles ;
- la minute et le nombre d’essais.

Une suspicion ne contient pas le champ `details`. Elle permet de suspecter une lésion interne sans révéler sa profondeur, son agent ou sa région exacte. Une confirmation ajoute seulement les détails propres à la catégorie identifiée.

`capacites()` expose les fonctions réelles au moteur. `signes()` expose les manifestations observables, mais masque les risques futurs et les noms d’interactions qui révéleraient directement une cause. `exporter()` est une fonction interne de persistance et contient donc l’état complet ; ce n’est pas une vue destinée au joueur.

## 16. Confidentialité, éthique et attaque informatique

`resume(c, nom, canal="observation")` filtre le dossier par canal :

| Canal | Accès au dossier enregistré |
|---|---|
| `observation` | signes seulement |
| `medical` | accès de soin |
| `patient` | accès à son propre dossier |
| `commandement` | consentement, ou indiscrétion possible si l’éthique est faible et le système non automatisé |
| `public` | consentement explicite |
| `externe` | compromission informatique active |

`regler_confidentialite()` reçoit deux valeurs d’éthique, un niveau de sécurité et un booléen d’automatisation. Aucun rôle social n’est codé en dur.

Sans automatisation, une éthique élevée refuse l’accès non consenti du commandement ; une éthique faible permet une indiscrétion déterministe. Avec automatisation, la politique est appliquée strictement : pas d’indiscrétion informelle, mais une surface d’attaque accrue.

`attaque_informatique()` combine gravité de l’attaque, sécurité et surface liée à l’automatisation. Une compromission possède un début et une fin. Le canal externe ne lit que les informations effectivement enregistrées : diagnostics confirmés et suspicions présentes. Une attaque ne crée pas un diagnostic, ne découvre pas une infection jamais examinée et ne révèle pas l’état caché complet. Chaque consultation consigne aussi le canal et l’autorisation dans le journal de confidentialité.

## 17. Interface de programmation

| Fonction | Usage |
|---|---|
| `initialiser(c, nom, minute=0, masse_kg=70, constitution=500)` | crée ou retrouve un corps, y compris après chargement d’une ancienne sauvegarde |
| `traumatisme(...)` | ajoute mécanisme, étiologie, profondeur, tissus et flux |
| `neurologique(...)` | ajoute ischémie, nécrose, déconnexion ou atteinte axonale |
| `avc_ischemique(...)`, `chaine_causale(...)` | conserve étiologie, mécanisme et manifestations |
| `infecter(...)`, `exposer_aliment(...)` | introduit un agent vivant ou distingue une toxine alimentaire |
| `maladie(...)` | ajoute une maladie active avec étiologie |
| `exposer(...)` | introduit substance, dose, unité, voie, durée et origine |
| `traiter(...)` | applique un geste, un antimicrobien ou un antidote strictement ciblé |
| `diagnostiquer(...)` | tente une confirmation et peut laisser une suspicion |
| `capacites(...)`, `debit_sanguin(...)`, `signes(...)` | fournit les données réelles ou observables au moteur |
| `interactions(...)` | rend les interactions actives pour la simulation |
| `lesion_nerveuse(...)`, `amputer(...)`, `prothese(...)` | gère pertes nerveuses, anatomiques et compensation |
| `assistance(...)`, `arreter_assistance(...)` | gère ventilation, circulation et réhydratation |
| `regler_milieu(...)`, `regler_oxygene(...)` | règle gravité, confinement et apport en oxygène |
| `regler_confidentialite(...)`, `consentir(...)`, `attaque_informatique(...)` | règle droits, éthique et compromissions |
| `resume(c, nom, canal=...)` | produit la vue filtrée correspondant au canal |
| `avancer`, `journee`, `exporter` | temps, déterminisme et persistance |

Exemple minimal :

```python
from chantier import sante

sante.initialiser(c, "Lin", minute=0, masse_kg=70)
fracture = sante.traumatisme(
    c, "Lin", "bras_gauche", "contondant", 600, "os",
    minute=0, etiologie="collision"
)
sante.traiter(c, "Lin", fracture["id"], "immobilisation", minute=0)

exposition = sante.exposer(
    c, "Lin", "monoxyde_carbone", 400, "inhalation",
    minute=0, duree=60, origine="incendie"
)
sante.avancer(c, 30)
sante.traiter(c, "Lin", exposition["id"], "decontamination", minute=30)
sante.traiter(c, "Lin", exposition["id"], "oxygene_100", minute=30)
```

## 18. Limites actuelles et raccords futurs

Cette version ne prétend pas couvrir toute la médecine. Restent notamment hors du moteur ou très simplifiés : vaisseaux et nerfs nommés, hémoglobine et transfusion, équilibre acide-base, pharmacocinétique à plusieurs compartiments, concentrations mesurées, posologies complètes, résistances microbiennes, cancérogenèse de long terme, transplantation, médecine régénérative, anatomie reproductive détaillée, brûlures par surface corporelle et dose de rayonnement cumulative.

La dépressurisation peut déjà alimenter `regler_oxygene()` et un barotraumatisme peut être décrit par `traumatisme()`, mais il n’existe pas encore de modèle couplé pression–temps. Les accélérations, l’immobilisation prolongée, le vieillissement et les séquelles radiologiques tardives demandent aussi des profils dédiés. Les cicatrices, la rééducation détaillée et les pannes ou l’entretien des prothèses restent à développer.

Le service médical complet — détection, secours, transport, triage, lits, personnel, stocks, surveillance et reprise — n’est pas raccordé à cette étape. Les fonctions numériques du moteur permettent ce raccord sans réécrire les systèmes historiques. Aucun changement n’a été fait dans `infirmerie.py`, `besoins.py`, `vie.py`, `personnel.py`, les quarts ou les interfaces.

## 19. Repères scientifiques

Ces sources guident les invariants et les modes d’action. Elles ne valident pas les seuils chiffrés du jeu.

- [NCBI Bookshelf — Ischemic Stroke](https://www.ncbi.nlm.nih.gov/books/NBK499997/) : pénombre, nécrose et intérêt de la reperfusion du tissu encore viable.
- [PMC — Open Fractures](https://pmc.ncbi.nlm.nih.gov/articles/PMC6202213/) et [revue des concepts actuels](https://pmc.ncbi.nlm.nih.gov/articles/PMC4281849/) : communication avec l’extérieur, contamination, débridement et stabilisation.
- [FDA — opioïdes, benzodiazépines et autres dépresseurs du SNC](https://www.fda.gov/drugs/food-and-drug-administration-overdose-prevention-framework/new-safety-measures-announced-opioid-analgesics-prescription-opioid-cough-products-and) : somnolence, dépression respiratoire, coma et décès lors d’associations.
- [CDC — traitement des infections à E. coli](https://www.cdc.gov/ecoli/treatment/index.html) : réhydratation et avertissement sur les antibiotiques dans les infections à STEC.
- [NCBI Bookshelf — N-Acetylcysteine](https://www.ncbi.nlm.nih.gov/books/NBK537183/) et [Acetaminophen Toxicity](https://www.ncbi.nlm.nih.gov/books/NBK441917/) : mécanisme de protection et importance du délai.
- [PMC — Diagnostic et traitement de l’intoxication au monoxyde de carbone](https://pmc.ncbi.nlm.nih.gov/articles/PMC6381775/) : transport de l’oxygène et élimination accélérée sous oxygène.
- [CDC/ATSDR — agents neurotoxiques GA, GB, GD et VX](https://wwwn.cdc.gov/Tsp/MMG/MMGDetails.aspx?mmgid=523&toxid=93) : décontamination, atropine, pralidoxime et soins de support.
- [CDC/ATSDR — phosgène](https://wwwn.cdc.gov/tsp/MMG/MMGDetails.aspx?mmgid=1201&toxid=182) : latence possible de l’œdème pulmonaire et surveillance.
- [NCBI Bookshelf — Methanol Toxicity](https://www.ncbi.nlm.nih.gov/books/NBK482121/) et [Ethylene Glycol Toxicity](https://www.ncbi.nlm.nih.gov/books/NBK537009/) : métabolites toxiques, fomépizole, atteintes visuelles ou rénales et dialyse.
- [NCBI Bookshelf — Serotonin Syndrome](https://www.ncbi.nlm.nih.gov/books/NBK482377/) : association d’agents sérotoninergiques et tableau clinique.
- [OMS — botulisme](https://www.who.int/news-room/fact-sheets/detail/botulism) : toxine, paralysie descendante et atteinte respiratoire.

## 20. Validation

```bash
python3 -m unittest tests.test_sante
python3 -m unittest
```

La suite dédiée contient **87 essais** : mécanismes et profondeurs, fractures fermées ou ouvertes, flux sanguins, traitements ciblés, cerveau et causalité, dose et voie, inhalation concentration × durée, réservoir et élimination, antidotes immédiats ou différés, effets retardés, toxines contre infections, comorbidités, interactions, nerfs, amputations, prothèses, assistances, suspicion, confidentialité, cyberattaque, déterminisme et export/import JSON.

Sur l’arbre réaligné sur `main` (`2a2eb22`), les **87 essais dédiés** réussissent. La suite complète avec `python3 -m unittest` exécute **1 042 essais**, avec **5 échecs et 12 essais ignorés**. Les cinq échecs se situent dans `tests.test_interface` : ils sont strictement reproduits sur `main` seul à `2a2eb22`, sans les trois fichiers santé, et ne constituent donc pas une régression de ce chantier. La suite complète n’est cependant pas déclarée validée tant que ces échecs du socle subsistent. Toute proposition de fusion ultérieure reste soumise à une nouvelle validation et à l’accord du responsable.
