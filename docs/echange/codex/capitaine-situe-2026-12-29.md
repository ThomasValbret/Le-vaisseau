# Capitaine situé — première correction hors santé

## Mandat et référence

Le 29 décembre 2026, le responsable demande de poursuivre les raccords hors santé et de rendre au capitaine sa place d'interlocuteur : il ne sait pas tout et n'agit pas partout instantanément. Cela confirme C-D56, C-D88, C-D90, C-D98–99, C-D109 et X-D34. La carrière, l'horloge, les personnes, les ordres et les stocks restent ceux du monde existant.

Base examinée : `main@9cb346ddc77dce88b2fec8688e62415fa0d64ac6`, après les PR 104–106. Branche de livraison : `codex/capitaine-situe-20261229`. Aucune fusion dans main, aucune reprise de la branche santé ni modification d'un coefficient physiologique. Les appels existants de capacité servent seulement à savoir qui peut observer. Ce lot ne certifie pas la suppression générale de l'omniscience.

## Défauts reproduits et correction

### Un rôle n'est pas une caméra

`cameras.suivre` ne fabrique plus une première position pour une personne que le capitaine n'a jamais vue. Le rôle et les qualifications restent consultables ; la position est inconnue. Une dernière image conserve une copie datée, pas une référence sur la file d'ordres courante. L'API ne rafraîchit plus à distance l'activité et les ordres autonomes du personnage caché.

Les images sont rattachées à l'identité du capitaine. Un successeur n'hérite pas automatiquement des images privées. Les anciennes sauvegardes sans propriétaire de ces images les invalident prudemment ; elles ne sont pas déclarées appartenir au nouveau capitaine. Les rapports reçus par le précédent restent conservés mais ne sont pas servis au successeur. Lors d'un changement de coque, même pour le même modèle, les observations positionnelles sont retirées du contexte courant ; les derniers rapports sont archivés avec leur ancien modèle et leur jour. Il n'y a pas encore d'écran de consultation de ces archives.

### Compte rendu humain, pas diagnostic omniscient

Les services machines et sécurité de `PartieHybride` ne comptent plus les fuites et les feux directement dans `Simulation3D` pour fabriquer un rapport. Sans compte rendu reçu, ils l'indiquent. Les quarts enregistrent ce que chaque personne consciente a effectivement dans son champ visuel, par les règles de regard déjà présentes : lieu, date, feu observé et dégradation grossièrement visible. Pas de pression, de pourcentage de service ni d'inventaire exact déduits d'une image.

`cameras.demander_rapport` émet un ordre `parler` vers le capitaine, dans la file existante. Il faut transmettre l'ordre, rejoindre l'interlocuteur et tenir l'entretien ; le compte rendu est alors reçu avec auteur, date, canal et observations couvertes. Le choix du témoin se fait par sa fonction connue, pas par son meilleur score caché. Un médecin ou un ingénieur supplémentaire n'est pas créé. Le premier canal livré est l'entretien en présence ; les comptes rendus par intercom et messager restent à étendre sans les transformer en lectures distantes du réel.

La consultation du rapport est en lecture seule : une panne ultérieure ne modifie pas rétroactivement le document reçu. Un rapport sans inspection exhaustive ne certifie pas que tout le vaisseau va bien. Le même chemin est proposé dans le navigateur, le client Qt 2D et le panneau de commandement Qt 3D. Les chiffres de compétence interne sont retirés des profils publics de la façade, au profit du grade, de la spécialité et de l'appréciation du dossier ; le calcul tactique garde ses compétences réelles dans `RegistreBord`.

La projection publique `bord3d.vue` et l'inspecteur de carrière Qt 3D ne livrent plus le diagnostic technique global du solveur (fuites, réseau énergétique, chaleur, stocks techniques et journal interne). Les valeurs inconnues ne deviennent pas des mesures nulles. La coloration de dommages hors de la zone observée ne révèle plus une avarie. Le banc technique explicitement hors carrière conserve ses diagnostics et ses commandes directes.

### La transmission peut être impossible

Sans intercom ni chemin, `quarts.canal` renvoie désormais `("injoignable", None)`, pas un messager de cinq minutes. `verifier_canal` refuse avant remplacement de la file. Les messages différés nouveaux gardent leur moyen et leur émetteur ; un trajet devenu impossible retient la livraison au lieu de produire une téléportation de l'ordre.

La mobilisation distingue affectation décidée et ordre reçu. Une personne isolée qui n'a pas reçu l'alerte ne prend plus magiquement son poste par le traitement automatique suivant. Les règles de maintien, relève et intervention aux postes restent appliquées.

Le messager reste une approximation du système existant, avec délai et vérification de passage, pas un agent physique distinct qui porterait une lettre. L'intercom reste testé à partir de l'équipement historique, pas par un graphe complet alimentation/données/acoustique. Les anciens messages sans métadonnées conservent leur interprétation historique. Ces limites ne sont pas présentées comme réglées.

### Cliquer n'est pas colmater

La façade de carrière ne ferme plus immédiatement une porte et ne répare plus une brèche en débitant un stock éloigné. Elle émet des ordres `porte` et `colmater` aux quarts, pour une personne réelle. Il faut un trajet et du temps de travail. Le colmatage prélève puis transporte un composant réel ; sa consommation intervient lors du geste achevé, sur place. Une absence de composant accessible ne répare rien. La vérification physique et les effets restent dans `Simulation3D`, avec le même bord ; aucun deuxième moteur de réparation.

Le réglage de travail de cette première passe est d'une minute pour la manœuvre de porte et de soixante minutes de base pour le colmatage, modulées par la compétence technique existante. Ce sont des paramètres de jeu à éprouver, pas une nouvelle loi physique ni un temps médical. Les protections des postes de combat restent actives ; le technicien peut intervenir sur une vraie avarie selon les exceptions existantes, puis reprendre son poste.

## Validation

Huit tests de comportement sont exécutés sur la base inchangée `9cb346d` : **8 échecs**, pas de dépendance manquante ni d'erreur d'import. Ils portent sur la position initiale cachée, la file autonome cachée, le messager impossible, le refus sans changement de file, le faux rapport de service, les scores publics, la porte instantanée et le diagnostic brut de la projection publique.

La première campagne ciblée a réussi **291 tests dans 14 fichiers**, avec 17 tests nouveaux à ce stade. Les **25 nouveaux tests** réussissent sur le lot final : 22 tests de comportement et trois tests Qt. Ils couvrent aussi le composant inaccessible, la réception effective des postes et le changement de coque. La répétition élargie des 16 groupes est un contrôle distinct. Les résultats des différentes campagnes ne doivent pas être additionnés comme des tests distincts.

Commandes de recette :

```sh
python -m unittest tests.test_capitaine_situe
QT_QPA_PLATFORM=offscreen python -m unittest tests.test_capitaine_situe_qt
python -m unittest tests.test_cameras tests.test_quarts tests.test_branle_bas tests.test_commandement tests.test_flotte
QT_QPA_PLATFORM=offscreen python -m unittest tests.test_hybride tests.test_jeu tests.test_page tests.test_campagne tests.test_campagne3d tests.test_desktop tests.test_desktop_3d tests.test_raccords_desktop_carriere tests.test_simulation3d
python -m compileall -q chantier vaisseau tests
node --check vaisseau/jeu.js
git diff --check
```

Qt fonctionne localement avec PySide6 Essentials 6.12.1 en mode hors écran : ouvertures de vrais widgets et captures de rendu non nulles, pas des tests ignorés. Ce n'est pas une séance humaine. Les tests de colmatage contrôlent la file, le déplacement, le travail et le débit des stocks par les gestes canoniques ; ils n'affirment pas qu'un équipage survit à toute brèche pendant une heure. Le test de porte et celui d'entretien avancent le temps réel des quarts.

Deux tests historiques de `test_hybride` changent d'attente, avec conservation des vérifications utiles : une vue publique ne doit pas montrer tout le rôle ; un clic de colmatage ne doit pas consommer/réparer avant le travail. Aucun test historique supprimé.

La CI intégrale distante est une validation distincte. Un résultat sur un ancien SHA ou un test partiel ne vaut pas validation de la tête publiée.

## Raccords et limites à reprendre, sans santé dans ce lot

1. **Informations restantes.** Les rapports navigation/intendance, les tableaux de stocks, certains états de matériel, les journaux historiques, les signaux d'alarme d'incendie et les annonces de rencontre ont encore des lectures directes ou des abstractions à auditer. Les observations visuelles actuelles utilisent le champ historique par grille ; elles ne constituent pas une simulation complète des instruments. Le caractère, les mensonges, les désaccords, les omissions et les contradictions entre témoignages ne sont pas implémentés par ce lot. Les ordres observés restent une description d'activité du système historique, pas une lecture psychologique exhaustive prouvée.
2. **Pouvoirs restants.** `affecter`, `horaire`, `annuler`, certaines commandes de purge, réglages, construction, délégation et tactique ne sont pas tous convertis en intentions transmises et accusées réception. Les registres de décisions du capitaine et l'exécution effective doivent être distingués, pas simplement supprimés de l'interface. Les automatismes réellement installés doivent rester utilisables, contrairement à un pouvoir magique du joueur.
3. **Boucle historique.** Les verrouillages par fil de scène (`_au_calme`), la sauvegarde en scène et certains ordres radio restent à reprendre séparément. Cette PR ne prétend pas achever la disparition du cycle de bataille.
4. **Santé parallèle.** Aucun fichier médical ni aucun paramètre sanitaire n'est modifié. Les changements de `quarts.py`, `jeu.py`, `bord3d.py` et des clients recoupent les chemins de la PR 94 : rapprocher les modifications, pas remplacer ces fichiers en bloc. Les appelants de `Q.canal` doivent accepter le nouveau cas sans délai ; utiliser `verifier_canal` avant mutation quand une transmission est nécessaire. Le compte rendu machines/sécurité n'est pas un substitut au dossier médical ni une permission de le révéler. La combinaison finale avec la tête mouvante de la PR 94 n'est pas testée ici.
5. **Branches anciennes.** Aucun import du prototype TypeScript, de la PR 100 ou des anciennes branches déjà intégrées. Les idées d'enquête et de loyauté doivent utiliser les personnes, objets, preuves et horloge de la carrière actuelle ; ne pas créer un second univers de secrets.
