# S1 · Les quatre missions après Première parole

**LV-S1-QA-20270101-suite • 1er janvier 2027 • Qualification partielle**

L’objectif est de finir les quatre missions dans la même carrière puis de retrouver un monde actif après une dernière reprise. Les preuves appartiennent à trois parcours distincts. Aucune promotion accordée par la recette ne vaut une promotion obtenue en jeu.

## Référence et méthode

Playtest A sur le commit `943d225c299e2a8e49150c9d3b0f4ed7faa03749`, arbre `c58051b13a7dec5cffaa3f673171721a7c313525`. Worktree détaché, CPython 3.12.14, `PYTHONHASHSEED=42`. Pendant les essais S0 a publié #138 sur `8016a4f1ef78e1e3d8910ac1d720a1d415481c13`, arbre `ecab922a48207d2239eed590aaa030cefc0f26d2`. La recette conserve la version initiale. Aucun fichier du jeu modifié et aucune intégrale relancée.

- **Carrière A**. Sauvegarde issue du navigateur après « Lire les 1 312 noms devant tous ». Farah Moreau, Lune J10, 845 895 s, 1 850 crédits, acte 1. SHA-256 `961dda4e4b88ebe0d45c92d90c0ee0f380621f71aa981672291e6b7af59ca542`. Rejeu automatisé via le serveur normal `python -m vaisseau --client web --sans-navigateur` et ses commandes HTTP. Chaque reprise ferme le serveur et ouvre un autre processus. Les actions passent par la passerelle. Pas de clics manuels sur cette série.
- **Témoin au jour**. Autre carrière `parole` créée avec le vaisseau de série. Commandes `chantier.interface.executer`, sans activer les quarts de `Jeu`. Les fichiers écrits par `sauver` sont rechargés avec `charger` dans un autre processus et comparés à l’export complet. Le trajet au jour diffère du calcul du client actuel.
- **États préparés**. Deux tests existants de `tests.test_chantier.CarriereComplete` exécutés sans changer leurs assertions. Observation des entrées de `Carriere.choisir` par `sys.monitoring` et conservation des exports. Les décisions finales sont rejouées séparément dans le client web et dans l’ancien calcul au jour sans appliquer les bonus des tests au rejeu. Les étapes préparées ne sont jamais injectées dans A.

## Ce que le port propose

Les cinq missions écrites sont dans `chantier/missions.py`. Le catalogue de `chantier/travaux.py` compte 26 types, dont trois quêtes. Les offres combinent les besoins du monde, des dépêches, des événements et des contrats de complément. Le nombre varie selon le port, la date, le grade, l’équipement et les ressources. Aucun total fixe de missions jouables ne découle du catalogue.

`chantier/carriere.py:196–238,1333–1345,1673–1695` sépare l’offre acceptée, les missions écrites, les événements, les plis et le courrier de repli. La fin d’un contrat augmente `courriers` sans consommer un acte écrit. « Deux versions » part de Mars au grade de capitaine, puis « Le témoin » de la Ceinture. « Jusqu’au bord » nécessite le rang de colonel et un aller-retour Terre–orbite de Neptune que le navire peut assurer. De lieutenant à capitaine, il faut 30 points d’influence ONU ou quatre missions d’éclat. Viennent ensuite commandant puis colonel. Voir `chantier/contenu.py:207–215` et `chantier/carriere.py:1098–1129`.

## Parcours en conditions de jeu

À la Lune, dix offres, dont six sans obstacle affiché. Sur deux copies indépendantes de la même sauvegarde, `accepter 1` puis `partir` lance « Actes d’état civil » et `accepter 9` puis `partir` lance « Habitat à la dérive ». Les deux contrats sont retrouvés après reprise. Le second a progressé jusqu’au J20 avant l’interruption de l’environnement. Son règlement reste à vérifier.

**La passagère**. Sans contrat accepté, `partir` déclenche le voyage vers Mars, initialement estimé à 292 jours. La sauvegarde en vol au J14, 1 191 495 s, a été relue et réécrite à l’identique, SHA-256 `d21ec9dc3e0dce3ba6004e395877552c5ea336cf4cdb6074c18bbc8973a21af8`. Une interruption Cloud a nécessité la reprise depuis ce point et depuis le choix sur l’épave, sans modifier le registre. Deux arrêts initiaux du collecteur sur un bilan absent en vol ont été corrigés dans le seul pilote de QA. Ils ne constituent pas des erreurs du jeu.

**Coût du vol calme, majeur pour la recette longue.** Deux jours simulés ont demandé 83,038 s pour « La passagère » et 148,384 s pour « Habitat à la dérive » au premier relevé. Ces temps sur machine partagée avec plusieurs parcours varient fortement. Échantillon de 25 s sur Mars, 510 piles dont 393 dans `quarts._pas_bord`, 254 dans `quarts._sante_pas` et 203 dans `aptitudes.urgent`. Ces valeurs inclusives se recouvrent. S0, S4 et S5 sont invités à mesurer le pas calme en série sur le même état, puis à vérifier les conséquences avant et après toute optimisation. Un ralentissement n’établit aucun gel du monde.

**Contrat réglé sur A.** « Actes d’état civil » a été rejoué jusqu’à la remise. Après le départ, l’épave apparaît à 1 123 200 s. Le choix sauvegardé « Signaler sa position et passer » est encore disponible après relance. À 1 843 200 s, J22, le jeu s’arrête au seuil de la salle après 28 800 des 172 800 secondes demandées. « Entrer tout de suite », sauvegarde et reprise, puis « Lire l’acte tel qu’il a été écrit ». La dépêche est remise sur Terre. La caisse passe de 1 700 à 1 950 crédits à la lecture. Le contrat est soldé, `courriers` vaut 1, `acte` reste à 1. Douze offres dont six sans obstacle et un courrier vers la Lune sont disponibles.

**Progression au jour sur le navire de série**. Première parole close J10, puis départ de la Lune. Au milieu du vol, le poste de médecin est vacant. Le remède demandé par radio sauve la médiatrice. Refus de livrer Jun sans preuve sur Mars. J316, acte 2, 18 points ONU. Cinq missions intercalées se terminent ensuite jusqu’au J1774, dont deux dépêches diplomatiques, « Un ordre que personne n’a donné », « Décision militaire » et « Le convoi ». L’influence atteint 23 puis redescend à 22. À cette étape, Farah est encore lieutenant. Le numéro de l’acte ne mesure donc pas le nombre de voyages. Aucune preuve d’impossibilité de promotion.

## Les quatre missions dans les conditions préparées

Deux tests réussis, aucune erreur ni exclusion dans l’exécution achevée de 120,605 s. La première tentative avait été interrompue avec la machine. `test_acte_termine_et_promotion` joue douze voyages avec le vaisseau historique et le moteur accéléré de `tests/aide.py:28–38,51–67`. Six missions s’intercalent entre les actes 2 et 3. `test_escorte_de_l_aurore` prépare séparément l’acte 4, le rang 2, 30 000 crédits, un chantier libre et une aile. Voir `tests/test_chantier.py:945–1017`. La transition 4 → 5 n’est donc pas couverte par ces tests.

| Mission | Choix suivis dans la préparation | Rejeu du dernier choix au jour, puis nouvelle lecture | Rejeu du dernier choix sur serveur web, puis nouvelle lecture |
|---|---|---|---|
| La passagère | Remède par radio, protection de Jun | Mars J52, acte 2, 4 000 cr | Mars, acte 2 |
| Deux versions | Sceaux comparés, audition commune, faux révélé | Ceinture J260, acte 3, 17 316 cr | Ceinture, acte 3 |
| Le témoin | Flanc exposé, audition, témoignage entier | Terre J512, acte 4, 21 958 cr | Témoignage conservé, acte 3, 5 jours de route encore annoncés |
| Jusqu’au bord | Aurore prévenue, départ de Lin signé, fuite et faits révélés | Terre J629, acte 5, 69 789 cr | Récit conservé, acte 4, 10 jours encore annoncés |

Les quatre couples de sauvegardes après décision sont identiques octet pour octet dans chaque mode. Ces comparaisons portent sur le même état avant et après relecture. Elles ne signifient pas que les deux modes produisent le même état. Les noms techniques `rep4-quai` et `rep5-quai` désignent des points de contrôle qui s’avèrent encore en vol.

**Risque de migration à isoler, S0 et S2.** Charger dans le client web l’export au jour avant la décision finale de Brandt, `cas4-2.json`, puis choisir 1. L’état intégré du vol repart à zéro seconde et la nouvelle échéance solaire vaut 35 819 152,818 s pour un reliquat narratif de cinq jours. `chantier/bord3d.py:298–315` place au départ une mission sans position intégrée. Pour l’Aurore, le même relevé après lecture ne donne aucune échéance solaire. Les deux approfondissements de vol de ces imports artificiels ont été arrêtés par S1 le 1er janvier à 04 h 39 min 42 s UTC avant leur premier pas de deux jours. Aucun échec imputé au trajet web natif sur cette base. Vérifier la compatibilité des anciennes sauvegardes au jour indépendamment du parcours actuel.

**Après l’acte 5**. Depuis la sauvegarde réglée du témoin au jour (SHA-256 `ede5535b98f6acf6d2867abc900d07c2561288477be0842454d8f7497971b1a6`), la mission « Ce qui fut caché » est effectivement proposée. Le client web accepte `partir`, Terre → Vénus. Sauvegarde en vol, fermeture complète du serveur, reprise, progression de 54 280 800 à 54 280 860 s. Ce témoin montre la continuité après une fin locale. Il n’établit pas l’accès ordinaire à l’escorte.

**Contrôle du redémarrage après remise.** `pli4.json` et `pli5.json` sont identiques, SHA-256 `314e08d71851b6008b94c1748d7e92924f50afe4eaa69c8eb0071453260d1ca1`. À partir de la seconde copie, le jeu accepte « Courrier scellé » vers la Lune. Nouvelle sauvegarde en vol, fermeture du serveur et reprise, puis 60 secondes effectivement jouées, de 1 843 200 à 1 843 260 s. Il n’y a pas de double règlement.

**Témoin de renvoi et de succession, S0 et S7.** Deux voyages de plus mènent à sept missions intermédiaires dans la carrière au jour, acte 2. Après « Courrier scellé », l’influence chute à −18 après réparations. À la fin de « La signature » au J2244, l’ONU renvoie Farah. J’ai choisi de confier le bord à Pavel. L’acte 2 et les sept missions annexes persistent après chargement dans un nouveau processus. Au J2245, après les travaux, cinq personnes restent pour sept requises. La condition d’arrêt du pilote au jour se déclenche (`temoin-jour-2.err`). Depuis `vol-10.json`, `completer` recrute Samir Silva et Farah Ito, l’influence passe de 8 à 6. Après sauvegarde et reprise, `partir` ouvre « Décision militaire » vers la Lune. Cette difficulté est surmontable. Le chemin de promotion et la durée des étapes méritent une recette d’équilibrage. Préserver la succession et les possibilités de continuer, sans attribuer au joueur de grade fictif.

## Contrôles distincts communiqués aux sessions

- **Accueil et histoires de l’équipage S5/S7** sur la composition `fff1efcb215fba9bb180dccef35922cb7eb293f3` / `003696544ad478be67ab35a8eaaf3f81abac7d21`. `python -m unittest -v tests.test_sauvegarde_accueil tests.test_histoires_carriere` sous CPython 3.12.14, huit réussites en 36,888 s, aucune erreur ni exclusion. Assertions relues sur la création concurrente, le nom pris après briefing, les liens, l’échec d’écriture et la stabilité des histoires à la création, à l’embauche, aux études et à la reprise. La première publication utilise un lien physique. Le stockage de `passes.attribuer` reste indexé par nom. Ces essais ne garantissent pas la gestion de deux homonymes ni le comportement de la version qui sera intégrée à main. Voir `accueil-S7.log`.
- **Poursuite ancrée #137** sur `44565b6ebcc6287ba1a36e3fcea3410e968c9c48` / `ff863e9be7e65c4de999945f908cb7cd8b13d484`. [Avis publié](https://github.com/ThomasValbret/Le-vaisseau/pull/137#issuecomment-8273284707). Intégrale 53088454925, CPython 3.12.16, six groupes et agrégateur réussis, 2 658 cas dans 200 modules. Aucun ignoré relevé. Rejeu local CPython 3.12.14, trois cas ciblés réussis en 394,668 s. Le pas de 1 s consomme 5,633 kg de liquide de plus à +3 s et 3,306 kg de plus à +12 s que le pas de 0,25 s. Réserve ouverte sur l’équivalence physique. Les essais locaux recouvrent la CI. Voir `pr137-local.log`, `pr137-ergols.json` et `pr137-53088454925.json`.

## Reproduction et suite de la qualification

Les fichiers de cette recette S1 se trouvent dans `recettes/` et `preuves/suite-carriere/` de l’archive de preuves. Utiliser une copie de travail avec des noms de sortie neufs. La source A est `preuves/playtest-A-943d225/carriere.json`. Le pilote ne réécrit pas une sauvegarde du jeu. La séquence ci-dessous reprend les noms des journaux, les fichiers de contrôle initiaux sont déjà fournis.

```bash
export PYTHONHASHSEED=42 PYTHONDONTWRITEBYTECODE=1
python recettes/suite-carriere.py A essai-mars partir reprise:depart-mars resoudre
python recettes/suite-carriere.py A essai-pli "accepter 1" partir reprise:depart-pli route
python recettes/suite-carriere.py essai-pli epave 3 resoudre
python recettes/suite-carriere.py epave remise 1 reprise:avant-lecture 1 route offres
python recettes/suite-carriere.py remise nouvelle-escale offres
python recettes/suite-carriere.py nouvelle-escale retour partir reprise:vol-retour t:60
python recettes/suite-carriere.py temoin-jour/relire5 autre-depart offres partir reprise:vers-venus t:60
python recettes/bilan-suite.py
```

Vérifier les libellés, les numéros dépendent de la sauvegarde et de la graine. Sur un répertoire vierge, `bash recettes/temoin-chaine.sh`, `python recettes/observer-missions-preparees.py` puis `bash recettes/arrivees-au-jour.sh` produisent les témoins séparés. Les traces `preparees*.coupure.log` et `rep4fin.log`, `rep5fin.log` restent des opérations interrompues. `rapprochement.json` rapproche les écritures, les relectures et les empreintes. Les mesures CPU figurent dans `profil-synthese.txt`.

**Poursuite sur A.** Le pilote de `m2c.log` poursuit le vol vers Mars. Au J38, `m2c-etape-1-12.json` est enregistré à 3 265 095 s, après 28 jours de vol. Vérifier les processus et les écritures plus récentes avant toute reprise. Le coût de la traversée et le parcours de promotion empêchent de certifier la chaîne ordinaire à ce stade. Le passage par les activités intermédiaires est légitime. S0 et S5 peuvent améliorer l’indication du grade requis et du prochain port sans imposer l’activité ni contourner les conditions de voyage.

[Passation à S0 dans la PR #7](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8273007745)
