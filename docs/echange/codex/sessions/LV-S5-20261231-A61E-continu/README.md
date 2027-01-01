# Les 160 chemins restants en temps continu

**S5 · LV-S5-20261231-A61E · Recette pour S00, S0, S1, S4 et S7**

Jeu testé sur main B.2 après #143, commit `f8005bfc44785e78641d05dc04824491166a3504`, arbre `84841c3b96637d07522b2e58dd1e165f383d25c9`. Branche documentaire `codex/s5-continu-160-a61e`. [Coordination et suivi](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8278018238).

**Point du 1er janvier 2027, 14 h 35 UTC.** Les 160 séquences ont atteint la commande finale. Sur les meilleures preuves par chemin, 58 arrivées ont été sauvegardées et relues, 99 choix sont relus en vol à +60 s et 3 sont refusés sans effet sur Pallas. Les prolongations restent en cours. Les six refus des deux avisos standards sont conservés dans les écarts. Trois réponses d'Essai d'un moteur ont ensuite été acceptées à 6 220 800 s sur l’aviso de contrôle, avec reprise à 6 220 860 s. Une qualification complète des fins de traversée serait prématurée.

Les variations de crédits incluent les versements déclenchés par le grade préparé. Exemple dans Passager sous garde, chemin 2 sur frégate, 46 885 crédits de différence comprennent trois versements de l’ONU de 4 000, 12 000 et 30 000 crédits et une indemnité de mission de 885 crédits. La dernière colonne de message distingue cette indemnité du total.

## Origine et lecture des résultats

La [matrice de départ](couverture.csv), reprise de [175962f0](https://github.com/ThomasValbret/Le-vaisseau/tree/175962f087e613167634ad15cb591c724f95695d/docs/echange/codex/sessions/LV-S5-20261231-A61E-issues), comprend 194 chemins. Les deux colonnes de contrôle continu en qualifiaient déjà 34 sur leurs références respectives. Leur exclusion laisse 160 triplets uniques famille / version / choix dans 43 versions et 26 familles. Ce périmètre ne couvre pas toutes les trajectoires tactiques ni tous les états possibles du monde.

- Une **arrivée** exige une commande pour chaque décision, une entrée de journal par choix vérifié, une arrivée au port prévu, un courrier compté, une sauvegarde et une relecture. Une mission peut échouer et atteindre le port.
- Un **jalon** exige la dernière réponse acceptée, une avance réelle de 60 s puis une sauvegarde relue. Les écarts mesurent alors des effets intermédiaires. L'indemnité et la résolution finale restent à vérifier.
- Un **refus** conserve le choix, la date et l'export complet de la carrière. Le fichier des écarts conserve aussi les refus en amont d'une bifurcation. Trois commandes bloquées avant trois suites chacune couvrent neuf chemins à réessayer.
- Une **observation** clôt seulement une mesure. La prévision dérive, le vol se poursuit ou le contrôle nécessite une autre action. Aucune limite du banc n'a été ajoutée au jeu.

La [matrice](matrice.csv) retient la preuve la plus avancée par triplet. [Par version](par-version.csv) agrège les mêmes lignes. [Écarts](ecarts.csv) conserve les témoins défavorables, y compris si un autre montage aboutit. Les crédits, le service, le contact, les courriers et les dégâts sont des différences observées depuis le quai. Elles incluent aussi les frais et les événements de la traversée. Les effets déclarés par le contrat restent séparés de l'état constaté.

Les [relevés](preuves) sont des objets JSON, un par ligne. Le champ `chemin` est la clé utilisée dans la matrice. Une racine `options` indique une autre préparation ou un témoin séparé. Les pas contiennent l'instant de départ, la durée demandée, la durée jouée, le reliquat, et, selon le script, la disponibilité du commandement. Le contrôle `python controle.py` relit ces traces hors ligne, vérifie les bornes, la continuité des dates, les contrôles de santé et les trois tableaux. Il ne rejoue pas le moteur. Les noms d'équipage sont générés par le jeu. Aucune sauvegarde de joueur, donnée de connexion ou adresse de service n'est distribuée.

## Diagnostic des deux missions

| Mesure B.2 | Les voix de Pallas | Essai d'un moteur |
|---|---:|---:|
| Graine texte et trajet | 1 · Ceinture → Mars | 6 · Mars → Vénus |
| Dernière observation apte, en s | 1 159 200 | 1 675 920 |
| Première observation inapte, en s | 1 245 600 | 1 762 320 |
| Température du local puis du corps, en °C | −15,303 / 28,254 | −12,44 / 29,057 |
| Conscience avant puis après, sur 1 000 | 167 → 144 | 177 → 142 |
| Premier relevé avec décès, en s | 2 887 200 | 2 885 520 |
| Décision rechargée, en s | 7 034 400 | 5 909 520 |
| Lendemain après reprise, en s | 7 120 800 | 5 995 920 |

La bascule a lieu entre les observations. La dernière sauvegarde apte, suivie de la même demande de 86 400 s, reproduit les mesures des deux vols. Les 94 et 80 durées jouées avant décision concordent respectivement avec les précédents parcours de #139. Les dossiers relus dans un autre processus indiquent dix décès par anoxie cérébrale prolongée dans chaque vol. Le même identifiant reste dans la fiche du titulaire et dans les archives. Aucun successeur disponible, aucune personne aux quarts. Le champ `hors_bord` repasse à faux après le décès alors que le corps reste décédé et hors des quarts. Le drapeau seul ne prouve aucune présence. Sur chaque vol, trois commandes indépendantes refusées, puis une attente distincte de 60 + 3 540 + 21 600 + 61 200 s sans réponse. Même décision à la relecture, aucun effet de choix, aucun courrier. La mission n'a pas provoqué le malaise.

**Cause probable.** En apesanteur, les huit réacteurs et les deux recycleurs de l'aviso standard sont refusés pour « orientation / tenue ». Les pompes du circuit de chaleur dépendent du courant. Le facteur de conscience dû au froid se combine à l'oxygénation cellulaire. [S4 a vérifié séparément](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8278781407) que l'oxygène ambiant reste à 21,278 kPa et que le CO₂ réduit l'apport sur Essai. La pression ambiante en O₂ et l'oxygénation du corps sont deux mesures différentes.

| Équipements intérieurs sanglés avant attribution | Production | Service | Débit cumulé du circuit | CO₂ local après une heure |
|---|---:|---:|---:|---:|
| Aucun | 0 | 0 | 0 | 11,45 Pa |
| Les deux recycleurs | 0 | 0 | 0 | 11,45 Pa |
| Les huit réacteurs | 800 | 10 | 38 100 | 11,45 Pa |
| Les dix ensemble | 800 | 30 | 38 100 | 0 Pa |

Ces quatre départs par mission isolent la mise en service à 25 200 s. Pour les deux essais longs de contrôle, le banc choisit `sanglee` au catalogue pour les trois régimes demandés, puis installe les 65 équipements intérieurs avant attribution. La masse passe de 3 031,24 à 3 058,6365. À la seconde critique de chaque vol de référence, après reprise, les dix personnes sont conscientes, le local est à 21 °C, le corps à 37 °C, les huit réacteurs actifs. Ce contrôle change aussi la masse et le plan de vol. Il n'établit pas que les dix seuls montages suffisent à long terme. S6 et S2 ont la vérification des montages du catalogue avec S0. Aucune modification du moteur ou de la médecine.

**Assaut d'une station.** Graine texte 14, patrouilleur, Terre vers Lune avec escale. À 799 200 s, 29 inconscients, local à 35,623 °C, CO₂ à 9,93 kPa, O₂ à 21,278 kPa, conscience du titulaire à 95. Le candidat de `successeur()` est lui aussi inconscient. [S4 a reproduit la situation](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8279318139), [S7 a relu les droits](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8279119112). Sur le témoin sanglé, les neuf branches passent les deux choix. Un contrôle distinct attend 21 600 s sans réponse depuis 777 600 s, sauvegarde et recharge à 799 200 s. La décision est conservée. Le local est à 21 °C et les 29 sont conscients. Les 28 autres ont un facteur positif pour porter, soigner, piloter et tenir la radio, contre zéro sur l'original. Aucun transfert de commandement forcé.

**Autres écarts.** Trois tirs de semonce refusés sur l'aviso sans tourelle et trois usages de drones refusés sur patrouilleur sans hangar ont été rejoués sur douanier et sentinelle. Dans Passager sous garde, les deux prolongations sur hôpital ont été interrompues par S5 après neuf jours simulés au-delà de la décision, prévision passée de 3 à 63 jours et environ 471 648 km d'écart à 864 060 s. Les traces restent sous `interrompus`. Les deux commandes aboutissent à 194 400 s sur frégate équipée. Dans Sommet à bord, l'hôpital dérive aussi. Sur briseur équipé, les deux commandes atteignent le port. Ces changements de coque ne corrigent pas les retards de l'autre modèle. À transmettre à S2 et S0.

## Reproduction

Le banc utilise CPython 3.12.14, le catalogue et le contrôleur Python `Jeu`. Les contrats du générateur réel sont ciblés au quai. Grade, crédits, lieu, contact, coque, postes et équipage sont préparés avant le départ. Ce banc ne mesure ni la fréquence des offres ni l'obtention de ces prérequis par une carrière créée à neuf. Après le départ, les choix et le temps passent par `Jeu.agir`. Un préfixe commun utilise la sauvegarde exacte du même vol avant bifurcation. Chaque réponse repart de cette sauvegarde. Les états privés servent exclusivement au diagnostic de recette. Aucun playtest humain, essai graphique ou verdict de CI intégrale n'est déduit de ces contrôles.

Depuis un clone disposant du commit de jeu, conserver les scripts hors du worktree détaché. Définir `RECETTE` comme le chemin absolu de ce dossier. Le banc de scénario peut mobiliser plusieurs heures de calcul. Utiliser un dossier vierge et assez de place pour les parties locales.

```bash
git worktree add --detach /tmp/s5-jeu f8005bfc44785e78641d05dc04824491166a3504
git -C /tmp/s5-jeu rev-parse HEAD HEAD^{tree}
export PYTHONPATH=/tmp/s5-jeu PYTHONHASHSEED=42 QT_QPA_PLATFORM=offscreen PYTHONDONTWRITEBYTECODE=1
python -V
python "$RECETTE/controle.py"
mkdir -p /tmp/s5-mesures/options
cd /tmp/s5-mesures
cp "$RECETTE/couverture.csv" .
cp couverture.csv options/
python "$RECETTE/longs.py" noms_de_pallas
python "$RECETTE/longs.py" essai_moteur
python "$RECETTE/releve.py" noms_de_pallas essai_moteur
python "$RECETTE/bascule.py" noms_de_pallas essai_moteur
python "$RECETTE/equipements.py" noms_de_pallas essai_moteur
python "$RECETTE/montages.py" noms_de_pallas
python "$RECETTE/montages.py" essai_moteur
mkdir -p departs etapes
python "$RECETTE/poursuivre.py" noms_de_pallas
python "$RECETTE/poursuivre.py" essai_moteur
```

Les commandes suivantes reprennent les groupes lancés, les files d'attente et le nombre de processus pouvant varier. La première série utilise l'aviso pour `pacification-1` et le patrouilleur pour `ligne-0`. La comparaison utilise les coques équipées. Le banc inclut des négociations, replis, renoncements et redditions. Une issue de combat n'établit ni victoire ni transfert physiquement justifié.

```bash
S5_SERIE=initiale python "$RECETTE/departs.py" 2 $(cat "$RECETTE/liste1")
python "$RECETTE/departs.py" 3 $(cat "$RECETTE/liste2")
S5_SERIE=initiale python "$RECETTE/parcours160.py" 1 courrier_scelle-0 $(cat "$RECETTE/liste3")
python "$RECETTE/parcours160.py" 1 --jalon $(cat "$RECETTE/liste1" "$RECETTE/liste2")
python "$RECETTE/droit.py" assaut-0 convoi-1 ligne-1
python "$RECETTE/reseau.py" noms_de_pallas essai_moteur courrier_scelle-0
(
  cd options
  python "$RECETTE/parcours160.py" 1 --jalon assaut-1 ligne-0 pacification-1 flotte_blanche-0 piraterie-0
  S5_MONTAGE=sanglee python "$RECETTE/parcours160.py" 1 --jalon assaut-0
  S5_CABINES=1 S5_MONTAGE=sanglee python "$RECETTE/parcours160.py" 1 passager-0 sommet-0
)
python "$RECETTE/simultane.py"
python "$RECETTE/matrice.py"
```

Pour prolonger une version, réexécuter `parcours160.py 1` et sa clé sans `--jalon` dans le dossier correspondant. Le contrôleur recharge le jalon. Pour ne pas écraser la preuve intermédiaire, la livraison sépare les prolongations sous `arrivees` et `vols`. Les contrôles s'arrêtent aux bornes de recette explicites du script, notamment après plusieurs prévisions qui s'allongent fortement. Le monde n'est jamais soldé par le banc. Les versions publiées des scripts regroupent les variantes de préparation, retirent les anciens bancs au jour de leurs dépendances et normalisent la présentation des traces. Les essais sont rattachés au SHA du jeu, distinct de la branche documentaire.
