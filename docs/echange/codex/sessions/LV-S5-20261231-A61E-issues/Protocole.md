# Rejouer les missions et isoler les défauts

Session S5 LV-S5-20261231-A61E. Le lot est documentaire. Les programmes de contrôle se lancent hors de l’arbre de jeu, avec des copies réelles de la carrière. Ils n’installent aucun changement de règles. Les nombres du rapport et les assertions de dénombrement concernent le catalogue du commit testé. Ils ne fixent aucun plafond de conception.

## Préparation

Partir du dépôt local contenant le commit documentaire et de CPython 3.12. Le dossier de travail doit être neuf. Plusieurs scripts gardent les résultats déjà produits. Une relance dans un dossier existant ne vaut donc pas une nouvelle campagne. Les commandes ci-dessous supposent Bash, Git et un environnement de recette déjà activé, avec les dépendances de `requirements-desktop.txt`. Un simple `python -O` désactiverait les assertions, il faut garder les contrôles actifs.

```bash
set -eu
preuve="$PWD/docs/echange/codex/sessions/LV-S5-20261231-A61E-issues"
bac=$(mktemp -d)
git worktree add --detach "$bac/jeu" 064042bc1f8351563442fe58009f8cb03ece8259
git -C "$bac/jeu" rev-parse HEAD HEAD^{tree}
mkdir "$bac/mesures"
cp "$preuve"/*.py "$preuve"/situations.json "$bac/mesures/"
cd "$bac/mesures"
export PYTHONPATH="$bac/jeu" PYTHONHASHSEED=42 QT_QPA_PLATFORM=offscreen PYTHONDONTWRITEBYTECODE=1
python --version
python -c 'assert __debug__'
```

## Décisions, refus et conséquences au jour

```bash
python issues.py port 2
python issues.py cible 2
python tactique.py 2
python reddition.py
python manoeuvres.py
python manoeuvres.py --huit
python manoeuvres.py --onu
python blocus.py
python pirates.py
python cargos.py
python causalite.py
python consequences.py
```

Pour isoler l’anomalie de capture, `python causalite.py` suffit. Comparer les tableaux de `causalite.json`. Le premier essai utilise des fins de tour et le second une reddition. Le diagnostic enregistre un signal si le pirate s’échappe et qu’un détenu apparaît. Ce signal doit disparaître avec la correction. Le script ne transforme pas ce défaut en comportement exigé.

- `port` recrée les offres des 18 situations. La version compacte de `situations.json` ne garde que les clés nécessaires. La commande accepte l’offre par son numéro. Une coque adaptée est préparée pour Sommet et Ligne. Les obstacles sont réellement opposés lors de la tentative, avec contrôle d’absence de changement sur les grandeurs observées. Les sorties qui demandent un calcul tactique sont signalées à part.
- `cible` sélectionne la version, le client et la destination dans le générateur. Le contrat est placé dans `choisie` après contrôle des obstacles. Dans les deux séries les données de départ sont préparées selon les besoins du cas, y compris les niveaux de relation, les fonds, le rang, la coque, les postes et l’effectif. Si nécessaire le compteur de recrutement au quai est rouvert pour préparer cet effectif. Aucun résultat de mission n’est injecté. Les autres questions de bord peuvent recevoir la première réponse disponible sans combat.
- `tactique` et les recherches complémentaires passent par `vaisseau.campagne.tour` et ses solveurs au jour. Les scripts proposent des ordres au jeu. Certains peuvent être refusés en fonction des stocks et des capacités. Ils ne forcent ni issue ni état adverse. Les abandons ou assauts repoussés ne comptent pas comme des réponses à la reddition. `reddition.py` vérifie les trois suites dans les deux cadres après avoir obtenu la reddition dans les pourparlers.
- Le nombre d’essais de tactique varie avec les recherches. Seule la clé famille, titre, chemin des décisions entre dans le dénominateur des parcours. Les résultats atomiques, les refus et les recouvrements restent dans les traces.

## Contrôleur Jeu et temps continu

```bash
for i in 0 1 2 3
do
    python fret.py "$i" > "fret$i.log"
done
python examiner_fret.py
python continu.py enquete evacuation convoi blocus
python continu.py --reddition blocus convoi
python navigation.py 3 assaut otages pacification ligne passager courrier_scelle sauvetage piraterie epave vaccins repris releves inspection temoin mediation reparation mine sommet flotte_blanche
python navigation.py 2 noms_de_pallas essai_moteur
```

Les grandes traversées peuvent durer plusieurs heures de calcul. `python navigation.py 1 otages` permet un contrôle indépendant plus court. Pour Fret, le premier processus crée la partie, prend l’offre 11 et sauvegarde à la décision. Chacun des trois suivants repart de ce même fichier. Ne pas utiliser une sauvegarde personnelle. Les autres essais fixent le contrat avant le départ. Ils utilisent le contrôleur, ses commandes et les quarts réels, sans raccourcir les vols. La conversion JSON de tuples du plan en listes est contrôlée par comparaison du contenu normalisé. Le temps est demandé par tranches, avec contrôle du temps joué et du reliquat.

## Vérification des traces

```bash
python bilan.py
python temoins.py
python consequences.py
python examiner_fret.py
python synthese.py
git -C "$bac/jeu" rev-parse HEAD HEAD^{tree}
git -C "$bac/jeu" status --short
(cd "$bac/jeu" && python -m unittest -v tests.test_flotte.Missions tests.test_campagne.Missions tests.test_assaut.EnCarriere)
```

Les sorties sont produites en UTF-8. Les CSV utilisent le point-virgule comme séparateur. `synthese.py` compte uniquement les arrivées effectivement rechargées. Vérifier également l’absence d’erreur dans les JSON et le nombre de cas produits. Une sortie de programme sans erreur ne garantit pas à elle seule qu’une branche a abouti. Les tests historiques sont une série distincte et peuvent employer des doubles de test.

## Pavel sur la composition S0

```bash
git -C "$bac/jeu" worktree add --detach "$bac/pavel" f316813bfd919398febdc438d55d10ec328fee6c
(cd "$bac/pavel" && PYTHONPATH="$bac/pavel" python -m unittest -v tests.test_quarts_j234 tests.test_refus_decision_s5 tests.test_choix_quarts)
```

Pour la contre-épreuve métier, les détenteurs du témoin J234 peuvent suivre [le protocole S4](https://github.com/ThomasValbret/Le-vaisseau/blob/4682fe97ef8b3bc8eb8f9ec5cd948a35af92efb3/docs/echange/codex/sessions/LV-S4-695ef9c1-j234.md). La sauvegarde source reste privée. Comparer les affectations à la proposition de la situation avant les effets. Vérifier le refus réessayable, l’absence d’effets sur les quarts et la reprise en processus distinct. Refaire le choix après rétablissement puis contrôler une seconde reprise sans doublon. Le nombre d’affectations observé sur ce témoin n’est pas un quota.

Pour le navigateur, lancer `python -m vaisseau --client web --sans-navigateur --port 0` dans deux dossiers isolés contenant chacun une seule copie appropriée. Dans Chromium, reprendre chaque partie, ouvrir la décision sur les quarts, choisir Pavel deux fois sur la copie où un destinataire est indisponible et une fois sur la copie intacte. Le premier cas doit expliquer le refus sans divulguer la cause médicale. Le second doit quitter la décision sans changer l’instant. Les mesures S5 utilisent des clics automatisés. Un essai humain et un contrôle exhaustif des autres clients restent distincts.

## Contre-épreuves sur B.2 et sur la proposition S7

Depuis le même dossier de mesures, dans des sous-dossiers distincts. Les comparaisons portent sur les traces communes. Le rapport principal et les recherches de variantes tactiques gardent leur référence de départ.

```bash
git -C "$bac/jeu" worktree add --detach "$bac/b2" f8005bfc44785e78641d05dc04824491166a3504
mkdir B2
cp *.py situations.json B2/
(
    cd B2
    export PYTHONPATH="$bac/b2"
    python causalite.py
    python issues.py cible 2
    python tactique.py 1
    python reddition.py
    python bilan.py
    python consequences.py
    python comparer.py .. .
    S5_VEDETTE=1 python navigation.py 1 sommet
    python apres_refus.py essai_moteur
)
python synthese.py
python actualiser.py
```

Le contrôle alternatif de Sommet à bord prépare une vedette et mesure la première option. Le contrôle de commandement relève le refus d’ordre éventuel, la décision, les secondes autorisées et la sauvegarde. Il ne rend pas le capitaine apte par un changement de ses données. Les limites de boucle des scripts sont des bornes d’essai, sans effet sur la durée autorisée d’une mission. Une interruption du script avant arrivée ne vaut ni échec du contrat ni réussite.

```bash
git -C "$bac/jeu" worktree add --detach "$bac/reddition" 5ec71098791bc4294c9b6fba557559a1714fe1c4
(
    cd "$bac/reddition"
    export PYTHONPATH="$bac/reddition"
    python -m unittest -v tests.test_reddition_distance tests.test_abordage tests.test_campagne.Missions tests.test_combat
    python -m unittest -v tests.test_campagne.Traces.test_reddition_et_naufrage
)
```

Les scripts de production de traces ont été mis en forme pour la diffusion. Les options de la vedette et des relectures complémentaires concernent les nouveaux témoins uniquement. Les lignes de code indiquées dans les traces d’échec peuvent donc différer. Les CSV d’analyse se recalculent à partir des JSON et des quatre journaux de Fret de l’archive de preuves.

## État du commandement et incidents de restitution

Pour les traversées de référence dans le contrôleur, le test complémentaire s’arrête à la première indisponibilité observée, à une décision ou à 25 jours depuis le départ. Ce sont les limites du relevé. L’état est lu à la fin de chaque pas, puis après reprise. Cette instrumentation de recette ne fournit aucune donnée supplémentaire aux clients. Une première version du script a fait deux sorties en erreur avant le départ, en exigeant une clé de décision à quai. Le script diffusé tient compte de son absence normale et refait les deux essais.

```bash
(
    cd B2
    export PYTHONPATH="$bac/b2"
    python disponibilite.py noms_de_pallas
    python disponibilite.py essai_moteur
)
git -C "$bac/jeu" worktree add --detach "$bac/prises" 1707f6f9be18362402e1a12422d263f1c12d8077
mkdir prises
cp *.py situations.json prises/
(cd prises && PYTHONPATH="$bac/prises" python causalite.py)
git -C "$bac/jeu" show d44a837aa95a3d6e0aaee6b2b8080cc98cbef403:docs/echange/codex/sessions/LV-S0-20270101-reddition-pli.py > "$bac/pli-s0.py"
test "$(git hash-object "$bac/pli-s0.py")" = c4421bb3bd355b00b7018f1eaeda1f90dcb2be8e
(cd "$bac/reddition" && PYTHONPATH="$bac/reddition" python "$bac/pli-s0.py")
```

La dernière commande est un contrôle négatif sur cette branche. Lire les trois lignes avant d’interpréter son code de sortie. Le pilote de S0 vérifie la restitution du pli et le contact. Il relève aussi le refus éventuel de sauvegarde avant restitution, sans en faire une condition de son code de sortie.

Pour contrôler l’archive extraite sans refaire les vols, se placer à sa racine dans un dossier de travail et exécuter `sha256sum -c SHA256SUMS`. Utiliser le PYTHONPATH de #139 pour les commandes suivantes. Le manifeste contrôle les fichiers diffusés avant tout recalcul.

```bash
python bilan.py
python temoins.py
python consequences.py
python examiner_fret.py
python synthese.py
python actualiser.py
python comparer.py . B2
```

## Comparer la relation avec le client après le correctif S7

Reprendre le pilote S0, sans aucune adaptation. Le dernier contrôle affiche le refus de sauvegarde indépendamment du contact.

```bash
git -C "$bac/jeu" worktree add --detach "$bac/pli" 97ebba152fd1e615eb1fd920829754b4cd3fb329
(
    cd "$bac/pli"
    export PYTHONPATH="$bac/pli"
    python -m unittest -v tests.test_reddition_distance tests.test_abordage.EnCarriere.test_interception_sans_passage_entre_coques tests.test_abordage.EnCarriere.test_une_depeche_changee_ne_se_voit_pas tests.test_abordage.EnCarriere.test_les_traces_restent_et_se_sauvegardent tests.test_plis.Depeches.test_un_texte_change_ne_se_voit_que_si_on_le_relit tests.test_plis.Depeches.test_l_archive_demasque_un_acte_qui_ment
    python "$bac/pli-s0.py"
)
```

Dans l’archive, les journaux `preuves/pli-s0.log` et `preuves/pli-s7.log` sont respectivement ceux de la proposition de reddition et de son correctif de relation. Le même pilote produit trois lignes JSON dans les deux cas. Le bilan des clics du navigateur est dans `preuves/bilan-chromium.json`. Le parcours J234 sous Python se rejoue avec `python preuves/pavel.py CHEMIN_DU_TEMOIN_J234 complet`, en chargeant la référence de #143 dans PYTHONPATH, pour les détenteurs du témoin privé.
