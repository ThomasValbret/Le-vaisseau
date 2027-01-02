# Le Vaisseau · Playtest C — Monde vivant

Vous commandez **La Parole**. La carrière, les contrats du port, les déplacements, les personnes et les rencontres partagent la même sauvegarde. Le temps est en pause à l’ouverture. Vous pouvez d’abord examiner le bord.

## Ouvrir le jeu

Décompressez l’archive dans un dossier accessible en écriture. Utilisez Python 3.12 et un navigateur récent. Le client Web fonctionne hors ligne avec la bibliothèque standard.

- Sous Windows, ouvrez **Lancer.cmd**.
- Sous macOS ou Linux, ouvrez un terminal dans le dossier décompressé et tapez `sh Lancer.command`.
- Autre possibilité sur les trois systèmes, lancez `python3.12 -m vaisseau --client web --port 8760`. Sous Windows, remplacez `python3.12` par `py -3.12`.

Gardez le terminal ouvert. Le navigateur doit afficher [le jeu local](http://127.0.0.1:8760/). Si ce port est occupé, utilisez `--port 0` et ouvrez l’adresse indiquée dans le terminal. La musique démarre après un premier geste. Le bouton ♪ et le volume restent accessibles en jeu. Le navigateur conserve les réglages pour l’adresse utilisée.

Une fenêtre de bureau Chromium ou Chrome est également disponible via `python3.12 -m vaisseau --client bureau`. Les clients Qt historiques ont des dépendances distinctes. Les nouveaux graphismes et la musique concernent la passerelle Web et sa fenêtre de bureau.

## Première traversée

L’archive ne contient aucune partie enregistrée. Au premier lancement Web ou bureau Chromium, gardez la graine `parole` pour le parcours de référence, saisissez la vôtre ou choisissez **Au hasard**. Cliquez sur **Générer un monde**. Lisez son histoire, puis commencez votre carrière dans ce même monde. Si vous avez déjà une partie ailleurs, **Charger** permet de saisir son chemin dès le premier écran.

1. **Nouvelle partie** puis **Prendre le commandement** démarre la campagne. Choisissez un nom de fichier libre. Le jeu écrit la partie lorsque vous choisissez **Sauvegarder**.
2. Dans **Commandement**, lisez l’ordre **Première parole**. Ouvrez un portrait pour consulter un dossier. **Rapports** permet de solliciter un service et de comparer des témoignages. **Monde connu** montre ce qui est parvenu au bord. L’absence de compte rendu ne prouve pas l’absence de problème.
3. **Préparer le départ** ouvre le port. Pour le premier vol vers la Lune, conservez l’ordre initial, puis **Appareiller** dans Commandement. Les offres du port sont des alternatives. Elles changent selon le monde, le lieu et la date. La durée estimée du vol et le délai à quai sont deux données différentes.
4. Cliquez sur **6 h/s** pour accélérer. Les touches 1 à 6 règlent l’allure, Espace met en pause et permet de repartir. L’allure réelle dépend du calcul. Les vues **Intérieur 2D**, **Intérieur 3D**, **Vue tactique** et **Carte du système** ne créent aucune rencontre.
5. Les décisions et alertes peuvent interrompre l’avance demandée. Lisez les informations disponibles. Les acteurs continuent à agir quand vous relancez le temps. À la Lune, la résolution de votre ordre laisse la carrière ouverte.
6. Ouvrez **Missions du port** depuis Commandement ou Port. Cherchez par exemple le sauvetage **Habitat à la dérive** ou la dépêche **Actes d’état civil** lorsqu’ils sont proposés. Vérifiez les conditions, choisissez **Accepter**, puis **Appareiller**. Le bouton **Se renseigner** peut coûter des crédits ou de l’influence.

## Contacts et combat

Un vol peut rester calme. La vue tactique permet de consulter les contacts. Une identification peut être incertaine. Dans **Commandement**, le raccourci **Postes de combat** présente les ordres du capitaine. Consulter cette section ne mobilise personne. En cas d’engagement, les actions dépendent du matériel et de l’équipage. **Agrandir la tactique** donne toute la place à la carte et aux ordres de combat. **Afficher aussi le bord** rétablit les deux vues.

Pour essayer directement le combat, sauvegardez votre carrière puis choisissez **Accueil → Exercices → Combat spatial**, avec un nom de sauvegarde distinct. Cette situation préparée ne constitue pas une rencontre spontanée de votre traversée.

## Reprendre la même carrière

- **Sauvegarder** écrit le fichier dans le dossier de lancement. **Accueil → Continuer** revient à la partie en mémoire. **Charger** puis **Reprendre** relit la sauvegarde. Le menu propose les fichiers usuels `partie*.json` du dossier. Vous pouvez aussi saisir le chemin d’un autre fichier de confiance.
- **Histoire du monde** présente le prologue et un extrait des archives publiques antérieures à la prise de commandement. **Générer un monde** change la graine après confirmation. Cette opération et **Quitter** abandonnent la progression non enregistrée. Aucune sauvegarde existante n’est effacée par la génération.
- Pour charger depuis le terminal, utilisez `python3.12 -m vaisseau --client web --partie partie.json`. Travaillez sur une copie de vos anciennes parties. Évitez de faire écrire deux serveurs dans le même fichier.

## Confier les quarts à Pavel

Lors de l’alerte, la répartition tient compte des tâches que chacun peut réellement accomplir. Un travail peut rester sans titulaire. Si le bord refuse la répartition, vous pouvez réessayer après rétablissement des conditions nécessaires ou choisir une autre réponse. Un refus ne donne ni confiance ni accusé de réception. Une consigne transmise par messager peut encore être en chemin.

Si vous avez enregistré une partie après l’erreur d’une ancienne version, cette mise à jour ne peut pas identifier les gains de confiance indus déjà enregistrés. Pour retrouver l’état d’origine, reprenez si possible une copie antérieure à l’erreur.

## Limites à signaler

Le calcul des offres, les changements de jour et les reprises peuvent être longs. Certaines actions restent accessibles par le champ de commande, notamment `aide`, `postes`, `repas`, `monde` et `depeches`. La restitution des connaissances et le comportement de tous les tiers restent à qualifier. Un défaut de reddition à distance peut encore retirer des ressources sans transfert physique établi. Conservez une copie avant ce type d’essai.

Pour signaler un problème, notez la référence de l’archive, la graine, le jour, l’heure, l’action et le texte affiché. Dans un dépôt Git, `git rev-parse HEAD` identifie précisément la version.
