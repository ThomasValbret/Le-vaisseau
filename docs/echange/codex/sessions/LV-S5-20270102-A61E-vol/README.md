# Vol · Trois défauts reproductibles sur la passerelle

LV-S5-20261231-A61E · 2 janvier 2027 · S5 pour S0 et S1

**Verdict P0 en échec.** Sous charge, la marche à 60 secondes simulées par seconde réelle donne entre 0,505 et 2,064 s/s dans ces courtes fenêtres. Un clic de navigation peut disparaître. Une actualisation peut masquer le solde d’une avance interrompue ou abandonner des ordres en file sans avertissement. L’évolution effectivement confirmée par le contrôleur concorde ici avec le calendrier. Les valeurs de débit ne sont ni des garanties ni une comparaison de puissance entre hôtes.

## Références et environnement

- Playtest C du 2 janvier, ZIP extrait de 25 627 395 octets, SHA-256 `8664e42f2104d464b297ccb55c59f2e878d36ab868967995f46eb920d03acf30`. Les 866 entrées du manifeste ont été vérifiées par `tail -n+8 MANIFESTE.txt | sha256sum --quiet -c -`. Le jeu d’origine et main à l’ouverture sont `7b93ff7e5f9fb0f7c926a9303e9924ccf5ca35bb`, arbre `c8206b2698801cb57aa5f379317b1ff16b79f935`. Le test du ZIP porte sur Web.
- Tête de #148 `c6e2e11d37167012e2345cce5c3ec5e57c3b8109` testée en Qt, puis main publié `b32f129576bab3aab4f781765e5d471af3e60e6b` testé sur les deux hôtes, même arbre `27c0ba96ce1f9eaa13f3ab53d8923454048510c7`. Branche de preuves `codex/s5-vol-recette-a61e` depuis ce main. Aucun changement de production. S0 tient le raccord unique selon #7, commentaire 8299064315.
- Linux, CPython 3.12.14, Node 24.22.3, Playwright 1.62.1, Chromium 156.0.8078.79 sans fenêtre et vrai bureau PySide6 6.12.1 Qt WebEngine 6.140.0 sur Chromium 140, rendu logiciel hors écran et inspection CDP locale. Avertissements OpenGL et D-Bus. Tests automatisés dans le contenu Web, sans gestes natifs du gestionnaire de fenêtres. Aucun playtest humain ni intégrale. S1 garde sa qualification.
- Quota partagé de quatre processeurs, calculs de missions en parallèle. Le coût inclut une projection d’état à chaque commande. Un seul échantillon par ligne, pas de performance extrapolée. Les traces ne contiennent ni tickets, ni carrière, ni rapports.

## Ce qui a été exécuté

Même sauvegarde de départ de Première parole, Terre vers Lune, jour 1 à 06 h 00, instant 21 600 s. Chaque parcours instrumenté a son serveur et sa copie indépendants. Les séries se recouvrent, ne pas sommer leurs comptes. Les assertions rouges des pilotes indépendants de la CI signalent les défauts observés.

1. **Cadence et navigation** · `mesure.cjs`. Touche 3 puis espace après environ 6,5 s de marche. Intervalle depuis le constat de vitesse active jusqu’à la fin des réponses, pause comprise. Vitesse obtenue = somme des secondes jouées sur cette durée réelle. L’objectif non envoyé n’est jamais une dette. Après un contrôle de stabilité à l’arrêt, demande distincte de 600 s par la file de la page, clic Passerelle et Entrée sur `aide` pendant la requête. Dans les huit lignes de cadence.csv, clic perdu, clavier traité sans refus et 600 jouées. Les cinq premières lignes utilisent les lanceurs sans sonde et une version exploratoire du pilote. Les trois lignes ms utilisent le pilote avec assertion finale du clic et observateur. Trois échecs sur le clic. Sur le ZIP, 20 s en 10,007 s. Sur main, 4 s en 7,928 s Web et 4 s en 7,890 s Qt. L’écran à la minute peut donc encore afficher 06 h 00. Les valeurs de cadence.csv incluent séparément la durée HTTP de la demande distincte.
2. **Commande métier, interruption et actualisation** · `commandes.cjs`, séries obs. Touche 4, clic de convocation Machines et saisie de `etat` pendant le traitement, pause après les deux gestes. Une seule convocation confirmée, puis lecture, sans rattrapage. En vol, `jours 1` est refusé avec zéro seconde jouée et tout le solde. Une deuxième fenêtre conserve cette révision. Demande de 600 s dans la première suivie d’une actualisation sous traitement. Le contrôleur s’arrête sur la rencontre à 21 660 s. ZIP depuis 21 620 s, 40 jouées et 560 restantes. Main Web et Qt depuis 21 610 s, 50 jouées et 550 restantes. Après actualisation, bonne heure, arrêt effectif et aucune répétition du POST, mais solde absent sur les trois. Le ZIP accepte la sauvegarde demandée par la vue périmée, échec de cette assertion. Main la refuse et accepte l’écriture à jour une seule fois, puis échec du contrôle du solde. Le pilote initial supposait 600 s pleines. La sonde a établi l’alerte, raison de comparer le résultat réel à la restitution sans supprimer cet arrêt.
3. **Réouverture** · `relire.py`, autre processus. Trois succès sur les trois fichiers des séries obs. JSON brut, projection et horloge mondiale à 21 660 s, vol à 60 s depuis le départ au quart du jour, une convocation Machines conservée, compte rendu encore inconnu. La sauvegarde C correspond à la demande acceptée de la fenêtre périmée. Elle contient bien l’état courant du serveur.
4. **Actualisation avant émission des ordres** · `file.cjs`, séries pile. Demande unique de 600 s à 21 600 s. Une fois le témoin de traitement visible, convocation et Entrée sur `etat`, puis actualisation avant la fin. Les trois serveurs traitent seulement l’avance, 600 jouées, zéro restante, instant 22 200 s. Aucun refus ni avertissement détecté, trois échecs. Qt a même signalé un début de requête homme sans traitement dans Jeu.agir. L’annonce d’une requête réseau ne prouve pas sa réception. Ce test contrôle un avertissement minimal, son texte et sa pertinence devront être relus sur la correction.

## Interprétation et limites

Dans jeu.js, horloge tourne sur requestAnimationFrame, borne l’intervalle à 500 ms et exclut le traitement occupé du cumul. La demande est plafonnée à 120 s en bataille ou 86 400 s ailleurs. Le premier pas est amorcé à une seconde. ouvrirSection abandonne le clic pendant occupe. La file de promesses et derniereAvance vivent dans le document. Le GET de reprise de serveur.py ne publie pas le reçu de la dernière avance. Les révisions ajoutées dans #148 protègent l’écriture concurrente.

Le contrôleur de jeu.py compare les instants avant et après. Dans traitements.csv, temps de traitement monotone autour de Jeu.agir, date Unix de retour avant sérialisation et date de la mutation du chronomètre observée dans la page pendant la marche ms. Les champs vides ne sont pas mesurés ou sont sans objet. Les lectures GET, tickets et refus antérieurs au contrôleur ne sont pas des traitements de Jeu.agir. L’animation ne fait pas foi.

L’ETA de organisation.arrivee est absente au premier écran puis issue de chantier.detours.position, jour de départ et rendez-vous projeté avec descente. mission.duree est un décompte en jours, ajusté par detours.prevoir. Lors des séries pile, la valeur calculée est le jour 9,79036186 sur les trois hôtes. Aucune arrivée observée dans ces parcours. Ni son erreur ni son incertitude ne sont mesurables ici. Aucune lecture d’état privé n’est ajoutée à l’interface. Le constat de S2 sur la dépendance de la trajectoire au découpage (#7, 8299202032) est distinct de ces contrôles de calendrier. Ne pas transférer un résultat entre découpages.

## Reproduire sur des copies jetables

Prérequis de la distribution, Node et Playwright dans les dépendances accessibles depuis les pilotes, Chromium local, et PySide6 pour le bureau. Utiliser uniquement des répertoires neufs avec des ports locaux libres. Définir RACINE sur le dossier contenant vaisseau, PILOTES sur ce dossier de preuves et LABO sur un dossier de recette vide. Utiliser des chemins absolus.

```sh
export PYTHONPATH="$RACINE" PYTHONDONTWRITEBYTECODE=1 PYTHONHASHSEED=42
cd "$LABO"
python "$PILOTES/preparer.py"
mkdir essai
cd essai
cp ../depart.json nav.json
export XDG_CONFIG_HOME="$PWD/config"
python "$PILOTES/tracer.py" --client web --sans-navigateur --port 9270 --partie nav.json
```

Le lanceur sans mesure Python emploie `python -m vaisseau` à la place de `python "$PILOTES/tracer.py"`. Pour le bureau choisir `--client bureau`, retirer sous cet hôte `--sans-navigateur` et exporter `QTWEBENGINE_REMOTE_DEBUGGING=127.0.0.1:9280` dans le laboratoire isolé. Ici Qt a été lancé avec offscreen, GPU désactivé et bac à sable Chromium désactivé uniquement dans le laboratoire jetable. Ne pas exposer l’inspection ni désactiver les protections d’une distribution.

Dans un autre terminal du même dossier essai, mêmes variables. Exécuter un seul pilote par copie, en indiquant 9280 au lieu de 0 pour Qt. Les pilotes JS font avancer et sauvegardent une vraie carrière. Les captures et les journaux sont locaux. Les assertions peuvent échouer sur le jeu non corrigé.

```sh
node "$PILOTES/mesure.cjs" 9270 0 60
# Ou sur une autre copie avec tracer.py
node "$PILOTES/commandes.cjs" 9270 0
python "$PILOTES/relire.py"
# Ou sur une troisième copie avec tracer.py
node "$PILOTES/file.cjs" 9270 0
```

Pour la recette humaine, répéter sur les deux hôtes avec et sans actualisation. Vérifier la lisibilité du débit, la différence entre saisie et confirmation de l’ordre, l’absence de nouveau POST après pause, la possibilité de reprendre explicitement un solde, le refus des vues périmées et l’absence de double effet. Distinguer une convocation d’un entretien effectué.

## Suite proposée, hors décisions de conception

- S0 garde le correctif commun. Après actualisation, rapprocher une demande de sa session, sa révision et son résultat côté serveur. Un clic en attente, un envoi incertain et un ordre confirmé doivent être distinguables. Aucune réémission automatique ni récupération d’un ticket par une autre fenêtre.
- Pour le prototype Plan de vol de S0, vérifier avec S3/K que chaque version reçue conserve auteur, date, sources et incertitude. Comparer à l’arrivée réellement constatée, à objectif inchangé, avec erreur signée, erreur absolue et couverture des intervalles annoncés. Isoler les changements d’objectif, les vols non terminés et les annonces manquantes. Aucune calibration sur les seuls jours du plan.
- Proposition H−6 à tester sur une manœuvre connue et une alerte reçue. Tester avant, au seuil et en avance traversante, puis reprise libre, actualisation, même événement avec ETA rafraîchie, nouvelle manœuvre et absence d’information. Pas d’arrêt répété, de réponse imposée ni d’alerte déduite d’une date privée.
- Les objectifs de 12, 24 et 48 h/s ne sont pas offerts par ces versions, limitées ici à 6 h/s. Aucune qualification de ces cadences. À comparer à découpage identique avec S2, y compris échéances et acteurs tiers. Délégation et validation à définir avec S4, poste réel et ressources S6, contact à destination et accès S7, approche physique S2. L’économie d’ergols ne prime pas sur la sécurité.
