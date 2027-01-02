# Deux fenêtres sur la même carrière

LV-S5-20261231-A61E · 2 janvier 2027 · Contre-épreuve pour S0 et S1

## Défaut observé sur le Playtest C

La page A affiche Quarantaine à 777 600 s. B ouvre l’accueil et charge Témoin à faire sortir à 1 123 200 s. Le premier bouton de choix de A répond à la nouvelle question de B. Le serveur accepte la ligne, la question disparaît et l’instant reste identique. Un contrôle séparé de la projection confirme la disparition. Les deux fichiers témoins sont restés intacts. Sur cette version, actualiser la deuxième fenêtre après un chargement avant de répondre.

Base publiée de #147, 7b93ff7e5f9fb0f7c926a9303e9924ccf5ca35bb, arbre c8206b2698801cb57aa5f379317b1ff16b79f935. Reproduction par deux pages Chromium et le lanceur Web avec deux copies de décisions de la recette historique des missions. Trois contrôles HTTP locaux additionnels ont échoué sur trois en 181,017 s. Deux sauvegardes demandées sur le même état sont acceptées. Après une reprise, une ancienne fenêtre peut reprendre le contrôle du temps. Après deux secondes jouées sur l’autre page, un ordre de repos périmé passe encore.

[S0 garde le mécanisme de protection](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8296825681). Cette branche ne contient que les pilotes et leur note. Les parcours portent sur deux pages et un seul serveur. La gestion d’un second lancement dans un dossier de parties relève du lanceur de S0.

## Recette de #148 demandée par S0

- Main 7b93ff7e5f9fb0f7c926a9303e9924ccf5ca35bb. Exécution dans le worktree détaché et propre du contrôle 626a6686d9c4560c965c2ecc06b35d84dee9fed4, tête 09030e09adff71f4adfdab45c27a83f2447cb661 et arbre de9df469025f3de1368f189ffa9c30c8b94e5022.
- [Nouveau contrôle retenu par S0](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8297196286) 1b1aac5b047f97e848994dc671b26b9216589f4d, tête c6e2e11d37167012e2345cce5c3ec5e57c3b8109 et arbre 27c0ba96ce1f9eaa13f3ab53d8923454048510c7. Deux parents et arbres contrôlés par Git. Seuls documents d’inventaire et tests/test_hybride.py diffèrent. Sous-arbre vaisseau identique d4e2e386b516be7fe756c66fae8564f9ddb6cbf8. Même fichier de départ navigation.json régénéré. Pas de transfert du verdict de CI ni de nouvelle exécution graphique sur ce deuxième contrôle.
- Deux parcours de décision avec decisions.cjs du commit 0e04695a4a878a34e161a37f306dbe5a0809d2aa, un par hôte. Deux parcours d’avance avec temps.cjs à 00166fc7cde44b2b0ae77559d82997ef7d2f2726, un par hôte. Dans chaque cas A est dans Chromium. B est une seconde page Chromium ou la fenêtre du jeu dans Qt WebEngine. Une instance Python par répertoire jetable. Deuxième démarrage Web volontairement tenté dans le même dossier pendant le premier parcours, refusé avec code 2.
- Ancien choix refusé avec avertissement, question de la nouvelle mission intacte. Aucune commande pour les allers-retours 2D et 3D. Sur les deux hôtes, un seul nouveau choix après action explicite et rechargement dans un processus distinct à 1 123 200 s. Le fichier Quarantaine est resté intact. Le fichier Témoin final a la même empreinte dans les deux parcours, 41ad408c89b8bf12ba08994de1fd9c88acdaac79a273ca854ebda1bd2d052e3d.
- Les deux fenêtres partent de 21 600 s. Sur deux clics de sauvegarde concurrents, un seul est accepté. Le ticket de A a été repris par B. Les 13 s de A sont refusées sans perte. B joue 7 s. Le premier clic de A pour reprendre son reliquat actualise la révision, sans avance. Le second clic joue les 13 s. Un double envoi de sauvegarde périmée depuis B produit un seul POST, écarté. L’identifiant du fichier et sa date de modification à la nanoseconde restent identiques. Une sauvegarde volontaire de B est ensuite acceptée. Deux relectures indépendantes à 21 620 s, même SHA-256 12fcafaa5d72d3424f5d6dd2b9f4d13bbf63999c907f75fa3b4f4b77b2d3cd4f.
- Contre-épreuve HTTP du même contrôle avec le champ revision de S0. Depuis le répertoire des pilotes sur le PYTHONPATH de l’arbre à tester, python -m unittest -v contre_http. Trois contrôles sur trois réussis en 249,184 s. Aucune sauvegarde de la vue antérieure à la reprise, aucune reprise de la main sur le temps par cette ancienne session. Une seule écriture concurrente. Aucun effet de l’ordre périmé sur le repos de Maud. L’ordre confirmé prend effet. Le débit de sept secondes est conservé jusqu’à la demande valide suivante. Ces cas recouvrent en partie les parcours navigateur.
- Essais automatisés Linux hors écran, rendu logiciel, débogage limité à la boucle locale en laboratoire. Aucun déclenchement de CI. S0 assure l’intégration et S1 la qualification indépendante.

## Rejeu

Environnement de recette Linux, Python 3.12.14, PYTHONHASHSEED=42, PYTHONDONTWRITEBYTECODE=1, Node 24.22.3, Playwright 1.62.1, Chromium 156.0.8078.79. Le programme utilise le module Node playwright et le navigateur de CHROMIUM ou /usr/bin/chromium. Le travail de simulation reste dans le serveur Python. Conserver les pilotes hors de l’arbre à tester. Définir PILOTES avec le chemin absolu de ce dossier, PYTHONPATH avec la racine du jeu testé et conserver un répertoire vide distinct par essai.

### Sauvegardes concurrentes et reprise du temps

Dans un dossier de recette vide, créer un fichier de travail à l’aide du jeu et lancer le serveur.

    python -c 'from vaisseau.jeu import Jeu; j=Jeu("navigation.json"); j._ligne({"ligne":"partir"}); assert j.c.mission; j._sauver({})'
    python -m vaisseau --client web --port 8966 --sans-navigateur --partie navigation.json

Dans le même dossier depuis un second terminal, attendre le démarrage puis lancer le pilote et relire dans un nouveau processus.

    node "$PILOTES/temps.cjs" 8966 .
    python -c 'from vaisseau.jeu import Jeu; print(Jeu("navigation.json").etat()["instant"])'

Pour Qt, utiliser le lanceur bureau ci-dessous avec navigation.json, un autre dossier et le port choisi. Ajouter au pilote le port d’inspection en troisième argument. Le fichier initial est identique sur les deux hôtes, SHA-256 09c7d855d425ae3eb9b7bf0b6eb84a22d9bc857555f675d4e526856a3e9f4656. Ports Web 8974, bureau 8975, inspection 8960 lors des essais.

Le pilote clique sur Sauvegarder dans les deux fenêtres. Une seule écriture est attendue. Il passe par la file de la page pour prendre le contrôle dans A puis B, demander 13 s depuis A et 7 s depuis B. Le bouton de reprise doit permettre à A de jouer les 13 s encore disponibles, sur action explicite. Une sauvegarde de B à partir de la vue périmée doit échouer. Un deuxième clic volontaire sur la vue actualisée doit fonctionner. Vérifier l’instant initial augmenté de 20 s à la relecture.

### Décisions de missions

Utiliser des copies jetables des points de décision S5 vaccins-1 et passager-1. Ces parties ne sont pas publiées. Le premier pilote est autonome, celui-ci exige les jalons privés. Conserver les originaux dans ORIGINE sous les noms suivants.

| Copie | SHA-256 initial |
|---|---|
| quarantaine.json | 39af268356c275d5d3b771e728b4af67cca44779708af7b1d96e0e585afb9801 |
| temoin.json | 934391749b63f9cd66bebf2e872eb6d6c38bd59f8a1035535086d6a9afee6e95 |

    python -m vaisseau --client web --port 8965 --sans-navigateur --partie quarantaine.json
    node "$PILOTES/decisions.cjs" 8965 .
    python "$PILOTES/relire.py" "$ORIGINE" .

Pour le second hôte, dans un exemplaire de recette isolé disposant du lanceur de #148, utiliser à la place du serveur Web la commande ci-dessous. Laisser le débogage limité à la boucle locale du laboratoire et fermer la fenêtre après l’essai.

    QT_QPA_PLATFORM=offscreen QTWEBENGINE_REMOTE_DEBUGGING=127.0.0.1:8959 python -m vaisseau --client bureau --port 8965 --partie quarantaine.json
    node "$PILOTES/decisions.cjs" 8965 . 8959
    python "$PILOTES/relire.py" "$ORIGINE" .

Ports Web 8972, bureau 8973, inspection 8959 lors des essais. Le pilote vérifie l’agent QtWebEngine, les passages 2D et 3D sans commande, la reprise par B, l’ancien choix de A, la conservation de la question, un seul enregistrement sur deux demandes issues du même état puis un choix volontaire sur A. L’ancienne réponse de B doit être refusée avant la sauvegarde volontaire finale. Le pilote attend une alerte visible. Le lecteur compare le journal sauvegardé à celui de départ et à celui du moteur après reprise.

## Historique du contrôle des pilotes avant le nouveau contrat de #148

L’essai de contrôle local S5 c3745c0e42153a6acc9d3599d9a6859a578fa966 / a8ed532445d07d78053cf82c1b6282c3b721a73e reste écarté de l’intégration. Sur cet essai seulement, les trois cas HTTP, tests.test_jeu.Page et tests.test_pupitre_s5 ont réussi ensemble, 5 sur 5 en 331,508 s. La version initiale de temps.cjs retrouve 21 620 s après rechargement pour 21 600 s au départ. Le premier pilote de décisions a fonctionné sur deux fenêtres Web.

Essai séparé avec le lanceur de bec3be1bebad405c48425c7e12413ea3bbd799d6 / 9d3dd01e3d315d08b51005efe6bb92893a91a194 et le delta local S5, arbre temporaire d741d73d1af3e96bce4879acfb34115ab1736fe9. PySide6 6.12.1, moteur Chromium Qt 140.0.7339.264 hors écran. Rendu sans GPU et bac à sable Qt désactivé uniquement dans cet environnement de test, avertissements D-Bus et OOM. Le pilote de décisions publié ici vérifie en plus l’hôte et le bandeau réellement visible. Huit envois contrôlés avant la fermeture. Reprise dans un processus distinct à 1 123 200 s avec 21 lignes et un seul nouveau choix. Fichier final identique à celui du parcours Web, SHA-256 41ad408c89b8bf12ba08994de1fd9c88acdaac79a273ca854ebda1bd2d052e3d.

Ces contrôles automatisés ne qualifient ni #148 ni une prochaine composition. Rejouer sur la référence publiée de S0. Aucune CI intégrale déclenchée et aucun essai humain.
