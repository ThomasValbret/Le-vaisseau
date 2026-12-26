# Simulation 3D — moteur physique de la carrière

Sur cette branche, la carrière historique reste le jeu. `Simulation3D` tient le plan converti, l'air, l'énergie, la chaleur, les portes et le vol du même bord. `Partie3D` n'est qu'un banc. Lancement : `python3 -m vaisseau --jouer` pour la page, `python3 -m vaisseau --desktop` pour la vue 3D de la même carrière. Voir [docs/integration-hybride/README.md](docs/integration-hybride/README.md).

Le texte ci-dessous décrit le banc 3D tel qu'il était sur le `main` dépouillé. Il n'est pas la règle de lancement de cette branche.

---

# Le Vaisseau — moteur actif 3D

Décision du responsable (25 décembre 2026) : le moteur historique est archivé, les nouvelles fonctionnalités sont développées pour le moteur 3D. Ne pas introduire de double simulation de la vie à bord.

- Branche active de développement : quentin/playtest-3d.
- Référence historique : archive/moteur-2d (ac622ed), ainsi que quentin/playtest-desktop.
- Les évolutions de main jusqu'à ac622ed sont conservées dans l'arbre de la branche 3D. Leur présence ne signifie pas que tous leurs comportements sont déjà adaptés au moteur spatial.
- Lancement : python -m pip install -r requirements-desktop.txt puis python -m vaisseau. Les aliases --desktop et --jouer ouvrent le même client natif. Aucun navigateur, aucun appel au moteur 2D pour une nouvelle partie.
- Sans interface : python -m vaisseau --texte --secondes 60 --sortie partie-3d.json.
- La sauvegarde du jeu est unique (format le-vaisseau-3d). Elle contient la simulation, les équipements avec identifiants stables, l'équipage, les stocks, les gaz, les incendies, les portes, la consigne de vol, le temps propre et les informations de mission. Reprendre par python -m vaisseau partie-3d.json.

## Simulation

Partie3D est le propriétaire de Simulation3D ; le client Qt envoie des commandes à cet état, il ne simule pas indépendamment. Le modèle autonome effectue des pas de temps propre communs pour le vol, l'atmosphère, les ressources, les besoins et les incidents. Les services sont choisis en fonction des capacités des objets, des réserves, de leur alimentation, de la géométrie, des appuis et des chemins accessibles. Les limites de protection bloquent une poussée qui mettrait en danger l'équipage.

Le nouveau garant possède trois ponts axiaux, des passages, des locaux équipés et des jets d'attitude. Les dimensions, les masses, les prix et les seuils de jeu restent provisoires. L'enveloppe des nouvelles constructions doit être fermée et l'air fourni par des stocks et des équipements opérationnels.

Un équipement peut être ajouté depuis le catalogue ou par une déclaration JSON dans l'interface. Exemple : {"nom":"Distributeur","masse":20,"prix":50,"capacites":{"services":{"soif":1},"energie":-1}}. Les capacités connues sont reconnues sans modifier la boucle de simulation. Les champs inconnus sont refusés ; un nouveau comportement physique nécessite encore une règle de moteur. Les recettes génériques utilisent production, consommation et stockage en unités par heure. Energie et chaleur sont exprimées en unités de jeu ; la pression et les trajectoires restent en SI. Les stocks sont encore globaux. Les équipements incomplets sont signalés ; aucune promesse de support universel.

## Commandement et migration

La première mission canonique Première parole utilise désormais une distance, une position et une vitesse réellement calculées. La navigation automatique vise le point de rendez-vous en commandant les propulseurs et la rotation ; elle ne téléporte pas le vaisseau. La décision lunaire modifie les relations et le service. Les courriers de liaison suivants sont provisoires. Le guidage utilise les distances moyennes du catalogue, un référentiel local et des cibles fixes, et non une véritable navigation entre éphémérides mobiles. Le trajet complet à longue durée reste à éprouver.

Les sauvegardes 2D à quai sont importables comme tranche spatiale, avec conservation du document initial dans l'archive interne. Les états stratégiques non portés ne sont pas exécutés. La migration d'une partie en vol est refusée : sa trajectoire ne peut être reconstruite fidèlement. Les anciennes commandes restent accessibles seulement dans la référence historique, non dans le lancement actif.

## Non encore portés intégralement

Le détail des repas/nutrition, des objets localisés et du rangement, la médecine anatomique, les relations, la hiérarchie et la communication, les événements politiques et l'économie du monde, les autres missions, la carte du système complète, les batailles et abordages 3D doivent encore être raccordés au modèle. Aucune exécution silencieuse du moteur 2D ne supplée ces manques. Le moteur 3D ne garantit pas la parité de toutes les mécaniques anciennes.

Les essais actifs sont tests.test_spatial3d, tests.test_simulation3d et tests.test_desktop_3d. La suite historique reste exécutée dans un job non bloquant : les anciennes vues Qt 2D divergent du format actuel des coordonnées de carte et du test des repas. Les échecs de cette référence ne valident pas la 3D.

## Lot campagne et nutrition (25 décembre 2026)

Les cinq récits historiques sont désormais interprétés par Partie3D : événements de départ, de route et d'arrivée, conditions, postes et équipements, passagers physiquement présents, retard consommant du temps et des stocks, impacts sur les parois, aller-retour de l'Aurore. Le monde historique, sa société et son arbre de recherche sont raccordés à l'horloge inertielle et sauvegardés ; les missions issues de `histoire.mission` prennent le relais après les cinq récits. Le rapport du monde n'affiche que les dépêches reçues. Nomination et promotion ont des contrôles de grade et d'effectif. Les dossiers affichent les informations de service, non les réserves nutritionnelles cachées.

Le service de repas 3D conserve le seul compteur de faim. Les rations consommées alimentent les huit réserves historiques ; créneaux collectifs/personnels, examen au lit médical et compléments sur stock sont accessibles. Ce portage est une adaptation continue : pas encore de portions nominatives, de suppléments de repas automatiques ni de modèle complet des quarts. Les effets des choix et les seuils de progression restent à équilibrer. Les missions utilisent encore des cibles fixes et leurs distances moyennes ; la navigation sur éphémérides mobiles et le combat complet ne sont pas portés. Les tests de scènes placent le vaisseau au rendez-vous pour isoler les décisions, ils ne prouvent pas un voyage autonome intégral.


## Navigation héliocentrique et carte

Les nouvelles carrières suivent les éphémérides de societe/orbites.py. À quai, le vaisseau est amarré à un point de rendez-vous idéalisé ; en route, sa position et sa vitesse sont calculées par Vol3D sous champ solaire faible. Le port cible est recalculé à la date inertielle courante, et l'arrivée demande moins de 1 km et 2 m/s **relatifs**. Le guidage anticipe le mouvement du port et évite la proximité du Soleil. Ce n'est pas encore une intégration orbitale à N corps ni une approche de surface. Les anciens vols locaux ne changent pas arbitrairement de référentiel en cours de route.

Le bouton Carte du système ouvre une carte Qt orientable : sept couches, vues XY/XZ/YZ, rotation au bouton droit, zoom, recherche, sélection et distance. Les astres utilisent leurs éphémérides ; les habitats et les gisements sont limités à ce qui est connu, les navires à la visibilité existante (capteurs, transpondeurs, alliés). Une projection future ne dévoile pas les navires futurs et indique que la position du bord est extrapolée. Le guidage physique complet et les voyages longs restent à éprouver, en particulier la consommation, le retournement et le freinage.


## Recherche et équipement

Le panneau Technologies reprend le catalogue, les prérequis, les offres par port et les états de savoir de technologies/Bord. Un achat consomme des crédits ou de l'influence ; une installation réserve des composants et du travail. Le travail avance seulement lorsqu'un équipier disponible rejoint un atelier opérationnel (ou l'archive pour les études et petites interventions). Le temps est celui du bord. Les effets effectivement mappés modifient les fiches du moteur 3D : énergie, chaleur, air, poussée, éjection, capacité des réservoirs et vivres. Les valeurs sont recalculées depuis les fiches de base, jamais cumulées à chaque tick. Les autres effets du catalogue restent à raccorder : la présence d'une technologie ne garantit pas encore que chacun de ses effets soit simulé. Les installations ne remplacent pas automatiquement une géométrie de coque, et les interventions extérieures sont encore traitées depuis l'atelier.


## Poste de commandement, flotte et captures

L'intérieur reste visible à gauche ; les onglets de commandement sont à droite. En combat, une vue tactique est ajoutée sous l'intérieur et lit le tableau public de Bataille. Les propulseurs, dommages, chaleur et munitions sont raccordés à Simulation3D. Le panneau Drones permet de commander un modèle connu ou un plan JSON, de suivre les travaux, et d'entretenir les appareils. La formation tactique partage encore une position ; les plans, dégâts, tirs et réserves sont individuels et persistants. Les abordages ne sont pas inclus.

La commande `QT_QPA_PLATFORM=offscreen python -m vaisseau.captures3d captures-3d` produit les captures du client natif et une galerie HTML. Le workflow publie l'archive `vues-playtest-3d` ; son rapport indique les éventuelles vues qui n'ont pas pu être produites. Les hangars et appareils de démonstration sont des fixtures, pas des cadeaux dans la carrière.


## Rétablissement du décor intérieur

La vue par étage devient la vue initiale. Les silhouettes vectorielles détaillées du client Qt 2D (lits, consoles, réacteurs, réservoirs, sanitaires, cuisine, etc.) sont réutilisées par desktop_decor3d : leurs primitives sont extrudées sur la véritable face de montage dans le repère du vaisseau. Les fauteuils, caissons, hangars et équipements extérieurs ont également des motifs propres. Les couches Locaux, Équipage, Noms, Matériel, Dégâts et Détail sont indépendantes ; l'option Étage isolé rend la perspective d'un pont lisible. La coque opaque permet toujours l'inspection extérieure. Les personnages sont des silhouettes vectorielles, sans interpolation ni portraits pixel art ; les textures et le véritable tampon de profondeur restent à porter. Aucune règle ni géométrie physique n'a été changée par ce rendu.


## Finition visuelle native

Les textures procédurales de rendu.js (teintes de matériaux, rainures, rivets, régolithe, composite, ciel étoilé et lumière atténuée avec l'alimentation) sont adaptées aux polygones des surfaces réelles. Le pixel art 12×16 de personnages.js est porté dans desktop_sprites3d : mêmes palettes, graine et détails de visage, blessures et galons. Les mouvements adjacents observés sont interpolés sans traverser les cloisons ; les sauts de plusieurs cases et changements de tranche ne sont pas inventés par le rendu. Le feu possède un halo et des flammes animées. Les équipements spécialisés ont leurs propres formes ; le hangar reste une représentation de son emplacement, pas un inventaire visuel d'appareils qui ne sont pas réellement présents.

Le rendu reste orthographique logiciel (tri de faces QPainter), pas un moteur GPU à tampon de profondeur. Les stocks de la simulation restent globaux, donc aucun objet de stockage local fictif n'est dessiné. Le décor ne modifie ni les caractéristiques des objets, ni les trajets, ni la géométrie physique.
