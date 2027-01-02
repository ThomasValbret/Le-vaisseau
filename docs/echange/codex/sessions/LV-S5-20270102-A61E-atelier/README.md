# L’atelier des drones pendant une mission

LV-S5-20261231-A61E · 2 janvier 2027 · À reprendre par S0 après [le lot de S2](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8297149237), hors #148

## Changement de la passerelle

Sur C, l’onglet Port est remplacé par Mission au départ. C’était le seul accès à l’atelier. Les deux panneaux proposent maintenant la même table. Le joueur peut lire et ouvrir les plans en vol. L’ouverture et la fermeture passent toujours par le contrôleur. La page n’accorde aucune escale et ne crée ni temps ni stock.

Deux Éclaireurs en apparence identiques sont désormais distingués par les identifiants fournis par S2. La réparation des pièces coûte des crédits. Le service complet répare et ravitaille en composants. Le devis vient du moteur, zéro indique que l’appareil est prêt, null qu’il n’y a aucun devis disponible. Le serveur juge de l’accès et des ressources à l’instant de l’ordre. Le contrôle de construction conserve aussi plan.constructible.

Le service complet utilise entretenir et l’identifiant. Réparation des pièces et démontage envoient le numéro d’atelier d’origine et l’identifiant. Sur un serveur de C dépourvu de ce contrat, les deux opérations historiques restent disponibles avec le numéro fourni et sans offre d’entretien. Aucun rang de la liste visible n’est utilisé. Aucun changement de modèle, d’autorité, d’équipement, de trajectoire, de prix ou de sauvegarde. Aucun client retiré.

## Références et limites

- Base après #147, 7b93ff7e5f9fb0f7c926a9303e9924ccf5ca35bb / c8206b2698801cb57aa5f379317b1ff16b79f935. Branche codex/s5-atelier-drones-a61e.
- S5 f5fdb0860f61c6efe341191b6eda685ebd709865 / e9ce07660e6305b4078cfa8611ec0dc0dcd80e65 pour les deux panneaux et les opérations. Puis 462471f1b64f54ea9215195e69aa6ad889e3ed3d / 3ddc172289c898521760919df2623b6e96beca96 pour distinguer visuellement les exemplaires. Seuls vaisseau/jeu.js et vaisseau/atelier.js changent dans le jeu.
- Projection locale contrôlée par index Git séparé. À partir de S2 f368673e9aef6ad4da4e374e9df5d2da692e15ef / 47758f8c3e5136c0f935832f3d6200073dbdf217, appliquer les deux fichiers S5 de 462471f1. Arbre testé 903159cb38772b4425130eb7e798337706110833, extrait par git archive, fichiers JavaScript comparés octet par octet. Aucun commit commun publié. Le delta S5 seul passe git apply --check sur 1b1aac5b. La composition de #148 avec S2 et S5 reste à vérifier par S0 et S1.
- Essais automatisés Chromium 156.0.8078.79, Playwright 1.62.1, Node 24.22.3, CPython 3.12.14, PYTHONHASHSEED=42, PYTHONDONTWRITEBYTECODE=1, QT_QPA_PLATFORM=offscreen. Les navigateurs utilisent le serveur Python et les commandes de la page. Les parties de recette sont préparées. Ce sont des contrôles ciblés sous Linux, sans CI intégrale, sans essai humain et sans essai Qt distinct de cet atelier. Le modèle reste celui de S2, sans programmation de chantier.

## Reproduire les essais

Définir PILOTES avec le chemin absolu de ce dossier et PYTHONPATH avec la racine du moteur à tester. Utiliser un dossier vide pour les fichiers produits et le module Node playwright. Le navigateur est donné par CHROMIUM ou /usr/bin/chromium. Les fichiers de jeu locaux restent privés.

### Compatibilité du port et des plans

Sur f5fdb086, préparer les deux parties de contrôle avec les prérequis, le budget et l’avarie du banc Garde. Dans un second terminal, exécuter le pilote correspondant pendant que chaque serveur est ouvert.

    python "$PILOTES/placer.py"
    python -m vaisseau --client web --sans-navigateur --port 8970 --partie vol.json
    node "$PILOTES/atelier.cjs" 8970 vol
    python -m vaisseau --client web --sans-navigateur --port 8971 --partie port.json
    node "$PILOTES/atelier.cjs" 8971 port

À 21 600 s, devis annoncé de 147 crédits et intégrité de 892/1000. À quai, 97 512 crédits, puis 97 365 après réparation à 1000/1000 et 98 609 après démontage. Le plan est toujours disponible. En vol, ouverture de Dogue et retour à bord, aucun changement de date ni de budget. Construction, réparation et démontage indisponibles. Empreintes des deux fichiers inchangées.

Sur la projection S2 et S5, même copie de vol et même commande sur le port 8980. Le pilote vérifie aussi l’identité dr-1 et l’absence de devis de service en vol. Le plan enregistré reste lisible et le retour à bord conserve la mission.

### Services de l’escale lunaire

Sur la projection S2 et S5, dans un autre dossier vide, utiliser la préparation approche du module tests.test_entretien_drones de S2. Ce banc positionne la carrière près de l’escale. Le moteur joue les 60 secondes suivantes avant la relecture.

    python -u "$PILOTES/escale.py"
    python -u "$PILOTES/rang.py"

À 21 660 s, en mission, deux Éclaireurs. Le clic sur dr-1 prélève trois composants, de 30 à 27, sans toucher aux crédits ni à dr-2. Les dégâts sont réparés, les coups effacés et la réserve reconstituée. Même escale et même résultat à la reprise. En pénurie avec une fraction déjà engagée, l’ordre est refusé avec un bandeau visible et le bilan complet du banc reste identique.

Dans le dernier cas, dr-1 est déclaré déployé dans la préparation du banc. Le premier appareil visible est dr-2, numéro 1 dans la liste du moteur. Les deux commandes transmettent cette paire. La réparation des seules pièces coûte 181 crédits, de 1 500 à 1 319. La réserve reste à 0,125 et le service complet reste proposé. Le démontage ramène le solde à 2 110. Après export et import, dr-1 est inchangé, dr-2 est démonté et le stock de composants reste à 30.
