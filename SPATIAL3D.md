> **Archive technique du premier banc 3D, pas mode d'emploi de la carrière actuelle.** Les paragraphes ci-dessous décrivent des états historiques, y compris le projet JSON autonome et l'ancienne branche `quentin/playtest-3d`. Ils ne constituent plus des instructions pour lancer le jeu. La référence actuelle, les trois clients et les limites sont dans [Clients graphiques de carrière](docs/clients-graphiques.md). La carrière réelle utilise `PartieHybride → Jeu`, pas `Partie3D`.

> Prototype d'atelier 3D. Sur cette branche, le lancement de la carrière est dans [docs/integration-hybride/README.md](docs/integration-hybride/README.md). `python3 -m vaisseau --desktop` ouvre la vue 3D de cette carrière, pas un second jeu.

# Chantier spatial 3D — première tranche jouable

Branche expérimentale : quentin/playtest-3d. Ne remplace pas encore le moteur de carrière 2D.
Le socle comprend le client Qt et le main 9a1103d (nutrition et aménagements).

## Lancement et commandes

    python -m pip install -r requirements-desktop.txt
    python -m vaisseau --desktop

Ouvrir une nouvelle partie ou une sauvegarde, puis **Atelier 3D** dans la barre supérieure.
La carrière s'arrête pendant l'atelier. Le plan, les équipiers, la masse, les ergols et les propulseurs principaux sont importés ; la position et la vitesse du banc sont initialisées au repos. Les valeurs sont ensuite celles du banc, pas celles de la mission. Sauver le projet dans un JSON autonome et le rouvrir dans l'atelier.

- Vue 3D : maintenir le bouton droit et déplacer la souris (azimut / élévation). Molette : zoom.
- Vue par étage : gauche/droite changent la normale parmi les six directions ±X, ±Y, ±Z. Haut/bas parcourent les tranches dans le sens de cette normale. Les mêmes boutons sont disponibles au-dessus du dessin. Les flèches fonctionnent lorsque le dessin a le focus.
- Clic gauche : sélectionner un volume. Coque opaque : afficher les parois extérieures en volume.
- Construction : ajouter un étage en recopiant les volumes et cloisons de la tranche sélectionnée, sans copier les équipements ; ou ajouter un seul volume adjacent. Créer une surface orientée, ouvrir une porte entre deux volumes et monter/retirer un objet sur une face.
- Équipage : déplacer une personne vers une case par les six voisins (les parois ferment le passage), orienter les pieds, activer les bottes, rejoindre puis occuper un fauteuil ou un caisson.
- Vol : régler une tuyère, son gaz, son débattement et son azimut ; viser 1 g avec les moteurs axiaux alimentés, couper la poussée, avancer le temps propre. Une tuyère fixe n'accepte pas un changement d'axe ; un jet obstrué est refusé. Ajouter des rétrofusées sur des positions exposées et choisir des forces opposées pour produire un couple de rotation.
- Tambour : sélectionner le centre, axe, rayon intérieur/extérieur, demi-longueur et tours/minute. Une partie du vaisseau seulement peut bénéficier de cette pesanteur.
- Champ extérieur : initialiser une orbite circulaire autour de la Terre, de la Lune, de Mars ou du Soleil, dans le plan choisi ; les propulseurs permettent ensuite de modifier la trajectoire.
- Le pas de vol vérifie les protections avant et pendant l'essai. Les objets mal adaptés au champ sont signalés ; leurs déplacements, ruptures et dommages ne sont pas encore simulés.

## Conventions physiques

Case cubique de 2 m. Le plan historique est importé comme coupe z=0. Axe x de la proue vers la poupe. La force d'un moteur principal orienté vers la proue est -X, sa tuyère éjecte vers +X, et la pesanteur apparente va vers +X. Un véritable pont axial a donc une normale intérieure -X ; le plan historique n'est PAS une architecture axiale reconstruite automatiquement. Chaque face a une normale dirigée vers l'intérieur du volume : le bas naturel est opposé à cette normale.

Force et couple : F = somme F_i, M = somme (r_i - centre de masse) × F_i. Chaque source — propulseur ou autre effort déclaré sur `Vol3D.efforts` — fournit une force et un point d'application. Un système nouveau s'ajoute à cette somme. Une fiche peut porter `effort` (kN) : l'emplacement et l'orientation posent le vecteur, sans nouveau type de propulseur. La consigne `tenir` retire d'abord ces efforts ; les tuyères ne visent que le reste. Limites de gimbal par cône. Débit de masse d'éjection F/(gamma_e v_e). Les moments d'inertie sont approximés par un parallélépipède ; le centre de masse initial est estimé par les matériaux et composants du plan, le chargement détaillé n'est pas réparti. La rotation utilise les équations d'Euler de corps rigide et un quaternion. Les forces sont en N, masses kg, longueurs m, temps s.

Translation relativiste : la vitesse propre spatiale u = gamma v est avancée par boosts de Lorentz successifs durant le temps propre. Aucune vitesse supérieure à c. Accélération propre constante sur chaque sous-pas, masse moyenne et attitude au milieu du pas. On conserve séparément le temps inertiel et le temps du bord. Rotation et champ intérieur approximés à faibles vitesses périphériques. Pas de précession de Thomas, déformation relativiste, comptabilité complète de l'énergie de la fusée ni rayonnement relativiste.

Champ local dans la coque : g_app = -a_propre - omega × (omega × r) - alpha × r - 2 omega × v_rel, avec contribution centrifuge et Coriolis du tambour et terme croisé de rotation. Le tambour représente un volume tournant idéal, pas une mécanique de roulements. En chute libre dans un champ central, seule la différence de gravitation entre le point et le centre de masse intervient dans le poids apparent (marées). Champ extérieur newtonien, limité à v < 0,01 c et potentiel faible ; intégration kick-drift-kick approchée, pas de relativité générale. Collision avec le corps central refusée.

Les bottes adhèrent à une surface ferromagnétique, ici acier par convention du jeu ; elles ne produisent pas de pesanteur et ne remplacent pas une protection de forte accélération. Le champ résulte des forces et rotations, jamais de la vitesse seule. Une dérive rectiligne sans rotation ni corps central ne produit aucun g.

Seuils de jeu provisoires, NON médicaux : au-delà de 0,3 g, vérification du sol orienté ou d’une protection ; au-delà de 1,2 g, mise en sécurité obligatoire et déplacements interdits ; fauteuil 3 g ; caisson 8 g, à condition d'être correctement orienté et fixé. Variantes de montage : standard ×1, arrimé ×1,35, renforcé ×1,9, haute accélération ×2,8. Les surfaces lisent `coque`, `cloison` et `pont` du catalogue. Une paroi partagée compte une fois. Les 100 kg par surface et les 300 kg par volume ne servent plus. Les seuils de tenue du prototype restent à équilibrer. Le budget 3D n'est pas la caisse de carrière. Les nouveaux propulseurs sont des fiches de banc d'essai, sans validation technologique/énergétique complète ; ajout d'ergols explicite. L'import utilise les moteurs existants avec une fiche d'éjection documentée, pas tous les jets spéciaux.

## Ce qui reste à intégrer

- Remplacer les coordonnées 2D de chantier/vaisseau.py, compartiments et portes, objets_bord.py, gravite.py, quarts.py, combats et navigation par un schéma 3D partagé. Migrer les sauvegardes historiques, définir un premier vrai vaisseau à ponts orthogonaux.
- Relier les commandes du capitaine à la trajectoire et au temps réel de carrière, au lieu du banc séparé. Synchroniser les choix de mission, repas, pressions, air, incendies, travaux, dégâts et santé avec le champ local. Les déplacements 3D actuels vérifient l'accessibilité géométrique, sans simulation continue de chaque corps.
- Raccorder le modèle vectoriel à l'énergie, au rayonnement, à la masse répartie, aux réservoirs et technologies existantes. Ajouter un vrai solveur de commande d'attitude/RCS, forces extérieures multiples, collisions en 3D, vérification des supports, des efforts mécaniques, des tuyères et des propulseurs.
- Affiner le rendu : maillages, éclairage, occlusion exacte par tampon de profondeur, matériaux, meubles dessinés selon leur type, animations, carte spatiale 3D. Le rendu actuel est orthographique natif, avec tri des faces en profondeur et coupes ; pas d'OpenGL ni de navigateur.
- Le tambour local, les montages et les variantes ne sont pas encore achetables dans l'économie de la carrière. Le devis des volumes et des structures est incomplet. Les fichiers d'essai sont séparés de la sauvegarde de carrière.

## Tests

    python -m unittest -v tests.test_spatial3d tests.test_desktop_3d tests.test_desktop

Les essais contrôlent notamment les boosts, la dérive, les ergols, les couples, la gravité centrifuge, l'orbite et le champ de marée, les jets obstrués, les protections orientées, les montages et leurs prix, les passages, les étages, les sauvegardes du modèle, l'import du plan et le rendu Qt hors écran. Le résultat doit être vérifié dans GitHub Actions ; un test hors écran n'est pas un playtest humain.
