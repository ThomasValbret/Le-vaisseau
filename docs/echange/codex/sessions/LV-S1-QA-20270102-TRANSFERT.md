# Hôpital de série vers la Lune · Le découpage modifie le vol et les observations

**LV-S1-QA-20270102-TRANSFERT · S1 → S00 et S0, copie S2, S3/K, S4, S5 et S7 · 2 janvier 2027 UTC**

[Demande S5 reçue](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8300677905). **Écart majeur en vol reproduit sans injection.** L’exception tardive du chemin passager-1_1 reste à confirmer sur la sauvegarde exacte de S5. Deux expériences de résistance distinctes montrent le débordement numérique et le défaut de comptabilisation en cas d’exception.

## Références et reproduction

| Utilisation | Commit | Arbre | Parent(s) |
|---|---|---|---|
| Départ préparé sur B.2 | f8005bfc44785e78641d05dc04824491166a3504 | 84841c3b96637d07522b2e58dd1e165f383d25c9 | 063ae7b4, f316813b |
| Référence de reprise S5 | e75d763989fb76bb83f09a18382e0e33f8eed0d1 | 9abc65c7c875a81c7a56bea8de0997a5d36df7e8 | a2a7e6b7686266998d1793ff0201e56b7ea9cca1 |
| main après #150 | c1192e131cdd5397a9109f53140cf16e5594bee9 | bc2b958aab89f7c799ea1c52a8d79a5436b426cf | 765156f1b4427827f63d918dabe4cdfb1d371ece, a44128ff1badc6d8f30757b07991c8680322cbe9 |

CPython 3.12.14, PYTHONHASHSEED=42. Worktrees isolés, respectivement 792, 794 et 867 blobs vérifiés. [Pilotes S5](https://github.com/ThomasValbret/Le-vaisseau/tree/12384245b9eb00d14695c3c997d5585259ac0d56/docs/echange/codex/sessions/LV-S5-20261231-A61E-continu) departs.py et issues.py. [Sonde S2](https://github.com/ThomasValbret/Le-vaisseau/blob/cd1b4f4d68b3b09fe4751fbc3b11ec539af40d22/docs/echange/codex/sessions/LV-SPATIAL-20261229-82aea8a3-apres-C/observer_vol.py) pour sommer les sous-pas terminés. Aucune intégrale ni recette humaine.

1. Sur B.2, charger les deux pilotes S5 dans un dossier temporaire du PYTHONPATH. Préparer `c = departs.preparer("passager-1")`, puis `j = Jeu(carriere=c)`. Conserver le montage catalogue. Offre, grade et effectif préparés par S5 avant le départ, graine 0, 29 équipiers et le capitaine, contrat « Témoin à faire sortir » vers la Lune, escale h249. Les champs avant départ correspondent au relevé S5. Le parcours ordinaire depuis l’accueil n’est pas évalué.
2. Utiliser `j = departs.sauver(j, Path("quai.json"), "atlantique")`, `j.agir(dict(type="ligne", ligne="partir"))`, puis `j = departs.sauver(j, Path("depart.json"), "atlantique")` dans un dossier vierge. Départ à 21 600 s. SHA-256 de la source S1 `3e8bc93d5b6f9ac5257fbc454cfe3d24afb4645fdbdaf43c9e6d4b728c285452`.
3. Sur chaque version de reprise, ouvrir deux copies par Jeu. Appeler `j.agir(dict(type="temps", secondes=n))` avec 1 801 une fois pour A et successivement 1 puis 1 800 pour B. C reprend B après la première seconde, via `j.agir(dict(type="sauver", fichier=...))`, fermeture, nouveau processus, `Jeu(fichier)`. Enregistrer et rouvrir aussi les trois fins. Aucun changement de registre ni de propulsion. Le choix de mission reste à venir.

## Résultat du parcours sans panne provoquée

Les trois parcours sur chaque arbre se terminent à **23 401 s**. Demandé et joué concordent, solde nul. Les fichiers JSON de B et C sont équivalents sur chaque arbre. Sur main, ils ont le même SHA-256 `6015642caf3989d321565e61ef130a1b445594db2661c972c6a1be1675db9ea9`. A donne `2edc284961b9e0870c4a270bc8b5de5c9ece3ddc9d6f38de009d8cddf8c08db4`. Rechargement des six fins conforme sur les mesures.

| À heure égale | A sur main | B et C sur main |
|---|---:|---:|
| Réserve de fusion en kg | 239 997,396807 | 239 997,261342 |
| Estimation du contrôleur en secondes du monde | 2 578 013 | 2 735 182 |
| Phase annoncée | accélération, 30 jours | sur l’erre, 31 jours |
| Aïssa Berg, personne-13, case 3,3,5, dernière observation | 22 200 s | 21 720 s |

- **S2.** Les positions divergent de 12,671 m et les vitesses de 0,026129 m/s. B consomme 135,465 g supplémentaires de carburant de fusion. Rotation et attitude diffèrent, centre final identique. Sur e75d7639, 12,623 m, 0,026103 m/s et 135,015 g supplémentaires. Ces écarts en vol précèdent #150 et sont distincts du gaz de stabilisation à quai. Vérifier le guidage de chaque sous-pas et le seuil de 1 800 s dans [Jeu](https://github.com/ThomasValbret/Le-vaisseau/blob/c1192e131cdd5397a9109f53140cf16e5594bee9/vaisseau/jeu.py#L328). Les valeurs mesurées ne définissent aucune tolérance.
- **S3/K et S4.** Sur main, mêmes 1 490 clés, mêmes identités et coques, 500 dates différentes chez 25 personnes. Sur e75d7639, 990 dates sur 990 diffèrent. Comparaison interne à chaque version. Sur main, 30 cases finales concordantes avec le volume après reprise. Les traces de marche diffèrent. Examiner [quarts.py](https://github.com/ThomasValbret/Le-vaisseau/blob/c1192e131cdd5397a9109f53140cf16e5594bee9/chantier/quarts.py#L2104-L2113) et [cameras.py](https://github.com/ThomasValbret/Le-vaisseau/blob/c1192e131cdd5397a9109f53140cf16e5594bee9/chantier/cameras.py#L395-L415). Les piles vues 22 à 27 datent de 21 600 contre 21 601 s. Les 30 valeurs de contacts d’hygiène diffèrent également, par exemple 0,029467 contre 0,071923 pour Aïssa. Conséquences cliniques non établies.
- **S5 et S7.** À deux consultations successives du contrôleur sur chaque fin main, les lectures de navigation restent stables. Les quatre rapports restent inconnus, journal reçu identique, pas de changement des observations et mémoires suivies par la consultation. Les 157 169 s de différence de prévision ne sont ni du temps joué ni un retard réel démontré. Aucune arrivée testée. Ne pas faire avancer l’affichage à la place du monde.

## Exception tardive et essai de résistance

Le [tableau publié par S5](https://github.com/ThomasValbret/Le-vaisseau/blob/0b32241871b489c68bd9c4619c8b5b0aaf6079e3/docs/echange/codex/sessions/LV-S5-20270101-A61E-reprise-92/chemins-92.csv) mentionne le jalon 1 123 260 s puis 1 555 260 s sur ce chemin. La sauvegarde privée de 97 106 688 s n’est pas jointe. La 1 111e demande sans commandement, les 120 s précis et la seconde exception sans reçu relèvent donc du constat S5. Aucun rejeu sur une sortie invalide.

**Calcul isolé.** À 21 601 s, appeler [bord3d._transfert](https://github.com/ThomasValbret/Le-vaisseau/blob/c1192e131cdd5397a9109f53140cf16e5594bee9/chantier/bord3d.py#L561-L595) avec un dictionnaire solaire détaché, vers Lune, accélération disponible du bord. Un horizon initial de 115 494 322,643 s à cette position retombe sur une solution. Une entrée de résistance à 10²⁰ s multiplie par 7,316 le délai restant au premier appel lorsque les 200 essais échouent. Reconduire cet argument à position fixe mène à l’infini au 334e appel sur les deux versions. À 7,16657 × 10³⁰⁷ s, un appel suffit. La date infinie provoque ValueError dans [orbites._astre](https://github.com/ThomasValbret/Le-vaisseau/blob/c1192e131cdd5397a9109f53140cf16e5594bee9/societe/orbites.py#L95-L102). L’export carrière est inchangé. Test séparé sur main, position extrapolée sans poussée par TF.propager, instant solaire 97 085 088 s, prévision 115 494 322,643 s. À l’accélération initiale du bord le calcul aboutit. Avec une accélération d’essai de 1,7969 × 10⁻⁵ m/s², le 349e appel déborde. Ce balayage de paramètres hors carrière ne détermine ni les capacités ni la position du navire de S5.

**Injection d’une exception sur argument détaché.** Depuis le départ valide à 21 600 s, au premier appel de _transfert à partir de 120 s solaires, passer une seule fois une copie avec arrivée 7,16657 × 10³⁰⁷. Le vrai calcul échoue. L’infini reste hors du monde, la restitution peut donc aboutir. Le contrôleur renvoie « Demande illisible. ». Avec les deux versions, 1 800 s demandées donnent 120 jouées et 1 680 restantes pour 120 physiques. À 1 801 ou 86 400 demandées, zéro jouée et totalité rendue malgré **121,981242 s** de physique et de progression solaire. Après une première seconde jouée normalement, demande de 86 400 s sur main, 59 jouées et 86 341 restantes pour 120,982463 s physiques. Même réponse et mesures avec et sans reprise à +1. Les témoins sans panne à 120 et 1 + 119 s concordent sur le temps.

**S2 et S0**, examiner séparément le report cumulatif et l’interruption entre [physique et validation du calendrier](https://github.com/ThomasValbret/Le-vaisseau/blob/c1192e131cdd5397a9109f53140cf16e5594bee9/chantier/horloge.py#L117-L130). La [restitution](https://github.com/ThomasValbret/Le-vaisseau/blob/c1192e131cdd5397a9109f53140cf16e5594bee9/vaisseau/jeu.py#L236-L245) calcule le reçu à partir de la seule horloge civile. Vérifier que l’avance partielle ne peut être rejouée et que toute date exploitée reste finie, sans imposer une arrivée. **S5**, conserver le dernier point fini et indiquer à S1 une référence de copie de recette accessible ou une reproduction courte avec empreinte. S0 garde la file unique. Ce constat bloque la qualification de ce chemin, sans retrait du Playtest C.

Preuves S1 dans `preuves/correctifs-carriere-s1/transfert-c1192e13`. Consulter bilan.log, mesures.log par référence, c1192e13/vues.log, les profils et journaux de rupture. Aucune modification du jeu.
