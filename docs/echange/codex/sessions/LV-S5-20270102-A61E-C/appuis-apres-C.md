# Du dossier aux gestes d’équipement

LV-S5-20261231-A61E · 2 janvier 2027 · codex/s5-appuis-c-a61e

## Ordre de reprise pour S0

Le main publié du Playtest C est 7b93ff7e5f9fb0f7c926a9303e9924ccf5ca35bb, arbre c8206b2698801cb57aa5f379317b1ff16b79f935. La branche part du correctif de navigation 69987950d9f5f09a955810605de177414485f87d, arbre f3c48d4d0b2308799b86d74a3b0643c12e8c5069. Il contient déjà le focus de c24902e7.

| Commit de code après navigation | Arbre testé | Modification |
| --- | --- | --- |
| 291d581901a62bc21c0117de855c3750465af107 | dd9b89433394079ce39f52539eb63fec91fd1604 | vaisseau/jeu.js, panneau individuel dans la page commune |
| 676fc6bacbab900b161ed2e0ffcd37aba821a100 | e82c9459156cd19345adb23895754b6e0f85445d | vaisseau/jeu.py, libellés de dire_ordre et tests/test_appuis_s5.py |

Dans Ordres, choisir la personne, puis ouvrir « Appuis et protections ». Le choix seul ne transmet rien. « Donner cet ordre » emprunte le circuit individuel existant et respecte la case « à la suite des autres ordres ». L’équipier doit pouvoir accomplir le geste sur place. La page ne déduit aucun stock, état physique ou succès du seul envoi. Le menu est disponible aussi bien en 2D qu’en 3D. Les axes suivent le repère de coque. Aucun contrôle du temps, commande serveur, horloge, format de sauvegarde ou règle de simulation ajouté.

Sur 291d5819 la chaîne de transmission fonctionnait, mais la file résumait « Se détacher » par « équipement : attacher ». Les deux sens des bottes et les six faces étaient également confondus. Les trois nouveaux tests de libellés ont échoué sur cette version, avec 14 sous-cas en échec. Le complément 676fc6ba utilise uniquement les champs de l’intention déjà envoyée à dire_ordre. Une intention incomplète reste non précisée.

## Reproduction

Linux, Python 3.12.14, Node 24.22.3, Playwright 1.62.1, Chromium 156.0.8078.79 sans écran, 1600 × 1000. Depuis la racine du commit testé, REC pointe sur les pilotes joints à cette note. SORTIE désigne un dossier de laboratoire neuf. VOL désigne vol-s5.json en vol à 21 600 s, obtenu avec la recette Web de 7048defc8393039cd4fe9e30791953919ff1c3d8 sur le diagnostic C corrigé de #147. Toujours travailler sur copie. Aucune sauvegarde personnelle n’est requise.

~~~sh
export PYTHONHASHSEED=42 PYTHONDONTWRITEBYTECODE=1 QT_QPA_PLATFORM=offscreen CHROMIUM=/usr/bin/chromium
node --check vaisseau/jeu.js
python3.12 -m unittest -v tests.test_appuis_s5 \
  tests.test_interface_commandement.Intentions.test_detacher_passe_par_une_personne_et_un_geste \
  tests.test_interface_commandement.Intentions.test_mettre_des_bottes_absentes_n_en_cree_pas \
  tests.test_pupitre_s5
cp "$VOL" "$SORTIE/vol.json"
python3.12 -u -m vaisseau --client web --port 8961 --sans-navigateur --partie "$SORTIE/vol.json"
# Dans un autre terminal, avec le même environnement
node "$REC/appuis.cjs" 8961 "$SORTIE"
PYTHONPATH=. python3.12 "$REC/verifier_appuis.py" "$SORTIE/vol.json"
~~~

## Contrôles et limites

Sur 291d5819, le premier pilote utilisait 8960 et vérifiait l’envoi et la sauvegarde, sans les assertions ultérieures de libellés et de rechargement de la page. Les deux tests ciblés de tests.test_interface_commandement ci-dessus sont passés en 10,938 s. Onze ordres relus dans un autre processus, un détachement effectué et dix blocages dans cette situation particulière.

Sur 676fc6ba, les six tests ciblés ci-dessus sont passés en 14,683 s, sans erreur, saut ni annulation. Les séries se recouvrent. Seule la dernière version du pilote est jointe.

Chromium Web, sur 676fc6ba lancé depuis le worktree. Maud sélectionnée depuis le dossier. Le bouton demeure inactif jusqu’au choix du geste. Le premier ordre est immédiat, les dix autres sont placés à sa suite. Passage en 3D avant la première orientation. Pour 11 clics explicites, 11 commandes homme/ordonner et une commande sauver. Aucun POST dû au choix du geste, au changement de vue ou au rechargement, aucune erreur JavaScript. Les 11 formulations sont distinctes à 21 600 s et identiques au rechargement. Les deux fichiers de sauvegarde après ordre, avant et après correction des libellés, sont identiques octet pour octet.

Le pilote Python ouvre le fichier dans un processus distinct et vérifie les intentions, leurs charges utiles et leur rang. La face diagonale est volontairement testée dans Jeu, jamais proposée dans le menu. Il vérifie ensuite le temps réellement écoulé, la file vide et l’absence de création de bottes au premier pas. Il ne sauvegarde pas la progression du banc.

Résultat après relecture de 676fc6ba dans le second processus. « Indiquez une face. » sans changement de l’ordre ni de la file. De 21 600 à 22 260 s, onze pas de soixante secondes. À 21 900 s l’ordre de détachement a rendu « fait ». Les quatre tentatives précédentes et les six suivantes ont rendu « bloque ». Les bottes absentes ne sont pas apparues. Même trace que sur 291d5819. Fichier inchangé.

## Intégration et comparaison

La passerelle commune conserve les refus du moteur. Les dix blocages observés ici ne constituent pas une règle de jeu. Les conditions positives de chaque geste sur un autre plan, une nouvelle recette sur Bureau et la qualification indépendante du futur assemblage restent à couvrir. Aucun retrait de client effectué par S5. L’accostage est suivi par S2. S0 conserve les passages, la marche autonome, le colmatage, les services, la localisation médicale et la table de dessin. Les parcours de technologies restent à contrôler au-delà des commandes textuelles.

Le décompte « Première parole » est indépendant, b5f63479edeadd84461b6ca4a99e409058518eef sur le lecteur S7. Le contrôle git apply --check a réussi sur le lot appuis. Aucune composition publiée par S5. Les résultats de cette autre branche figurent dans lecture-apres-C.md à 0364831c. Complément de diagnostic uniquement, sur la version locale a68059cf896c1113b71f3ae81cfe98e6af634625, arbre 50a30b6d83364eacbbdf872657e91ba8bc9689a5, avant déplacement du formateur JS. Les 28 tests de la commande suivante ont réussi en 495,068 s. Cette exécution ne qualifie ni le commit final de lecture ni les appuis.

~~~sh
python3.12 -m unittest -v \
  tests.test_pupitre_lecture_s5.PupitreLecture.test_releve_avant_actualisation \
  tests.test_pupitre_lecture_s5.PupitreLecture.test_consulter_reprendre_et_finir \
  tests.test_interface_commandement tests.test_pupitre_s5
~~~

Aucun lancement d’intégrale ni essai humain. Les captures directes et les fichiers de travail de la recette restent hors du dépôt.
