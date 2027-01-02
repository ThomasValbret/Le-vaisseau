# Le-vaisseau

Le vaisseau : 2156-2256

## Jouer à la carrière intégrée

Ouvrez **Le Vaisseau.cmd** sous Windows ou **Le Vaisseau.command** sous macOS et Linux avec Python 3.12. La commande équivalente est `python -m vaisseau`.

Choisissez **Jouer dans le navigateur** ou **Jouer sur le bureau · Qt**. La première ouverture sur le bureau propose l’installation locale de Qt WebEngine si nécessaire. Pour changer le choix mémorisé, ouvrez **Accueil → Paramètres → Au prochain lancement** ou relancez avec `--choisir`.

Les deux modes partagent le panneau de commandement, les vues 2D, 3D, tactique et stellaire et les mêmes sauvegardes. Sauvegardez puis quittez depuis l’accueil avant de changer de mode.

Pour commencer, générez un monde, lisez son histoire puis choisissez **Nouvelle partie → Prendre le commandement**. Pour reprendre, utilisez **Charger**.

[Installer le raccourci et dépanner le démarrage](DESKTOP.md) · [Guide de carrière](PLAYTEST.md) · [Contrat de la passerelle](docs/clients-graphiques.md)

Le [Playtest C livré par #147](https://github.com/ThomasValbret/Le-vaisseau/commit/7b93ff7e5f9fb0f7c926a9303e9924ccf5ca35bb) reste la référence historique. Les instructions ci-dessus s’appliquent à ce code de développement.

## Règles et systèmes

- [Règles du jeu (version 0.5)](docs/regles.md)
- [Équipage et histoires](docs/equipage_et_histoires.md)
- [Le monde autour du vaisseau](docs/monde.md)
- [Organisations et flux](docs/organisations_et_flux.md) : `python3 -m societe`
- [L'information](docs/information.md) : réseaux saturés, lignes piratées et dépêches officielles, `python3 -m societe 7 5 ondes`
- [Habitats sur mesure et évènements du monde](docs/habitats_et_evenements.md) : origine, objectif, budget, défenses ; ce dont naissent les missions
- [Factions et réserves](docs/factions_et_reserves.md) : à qui est chaque station, ce qu'elle pense des autres et de quoi elle vit, `python3 -m societe 7 5 factions`
- [Le trafic](docs/trafic.md) : navettes, taxis, yachts, livraisons, convois et escortes, `python3 -m societe 7 5 trafic`
- [Populations, politiques et communautés](docs/populations_et_politiques.md) : comment vont les gens, ce que l'on décide pour eux, ce qui les divise, `python3 -m societe 7 5 populations`
- [La recherche et la société](docs/recherche_et_societe.md) : ce que l'on cherche, et ce que les découvertes changent, `python3 -m societe 7 5 recherche`
- [Système solaire, personnalités et habitats](docs/systeme_et_volontes.md)
- [Évolution](docs/evolution.md)
- [Arbre des technologies](docs/technologies.md)
- [Comment pousse chaque moteur](docs/moteurs.md) : 54 façons de pousser, des dizaines de versions de chacune, et ce qui reste une hypothèse
- [Filière de propulsion](docs/filiere-propulsion.md) : de quel moteur vient chaque moteur, et d'où viennent les chiffres
- [Objets et drones](docs/objets.md) : ce que les technologies permettent, `python3 -m objets`
- [Annexe : ce que nimGen_pyGen peut apporter](docs/annexe_nimgen.md)
- [Jouer à bord, avec pause active](vaisseau/README.md)
- [Intégration hybride](docs/integration-hybride/README.md) et physique 3D
- [Carrière et chantier](docs/carriere_et_chantier.md)
- [Les gens du bord et le commandement](docs/equipage_et_commandement.md) : ce que chacun est, ce qui les lie, et qui relaie vos ordres
- [Communications, occasions de tricher et fautes](docs/communications_et_fautes.md) : ce que dit le capitaine, ce qu'on lui offre, et ce qui finit par se savoir
- [Ce qui compte, et les missions qui en naissent](docs/enjeux_et_missions.md) : les sujets de l'heure, leurs échéances, `python3 -m societe 7 5 enjeux`
- [Les doctrines](docs/doctrines.md) : la ligne de chacun, domaine par domaine, `python3 -m societe 7 5 doctrines`
- [Système de combat](docs/systeme-de-combat.md) : analyse du document préparatoire, ce qui est entré et ce qui reste
- [Le catalogue des pièces](docs/pieces.md) : machines, murs, sols et blindage ; chaleur, courant et tenues d'EVA
- [Les étages et la pesanteur](docs/etages.md) : le format des cases, les tours, les tambours, les montages
- [Dépêches et garants](docs/depeches.md) : porter un acte officiel, et ceux qui veulent l'arrêter
- [Les interdits et les entorses](docs/interdits_et_entorses.md) : ce qui est défendu, et ceux qui le font quand même
- [Le renseignement](docs/renseignement.md) : ce que l'on croit savoir, ce que cela vaut, et ceux qui en vivent
- [Transporter ce que tout le monde veut](docs/convoitises.md) : des armes à convoyer, et ceux qu'elles tentent, dehors comme à bord
- [Tracer sa route, et ne pas suivre les ordres](docs/navigation.md) : étapes en tout point de l'espace, et ce qu'il en coûte de désobéir
- [Moteurs et façons de voler](docs/propulsions.md) : quel moteur, quand le couper, ce qu'il brûle, et ce que les corps supportent
- [Missions, grades et vaisseaux](docs/missions_et_vaisseaux.md) : ce que l'on gagne et ce que cela ouvre
- [La vie personnelle](docs/vie_personnelle.md) : matériel, implants, logement, études
- [Le commandement](docs/commandement.md) : pavillons, révoltes et succession
- [Échange entre Claude et Codex](docs/echange/README.md) : décisions et messages des deux équipes
