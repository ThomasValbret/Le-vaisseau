# S2 · Récupération et entretien individuel au port

Session `LV-SPATIAL-20261229-82aea8a3` du 2 janvier 2027, branche
`codex/s2-entretien-82aea8a3`. Lot distinct de #148. Base commune de
`main` et du Playtest C `7b93ff7e5f9fb0f7c926a9303e9924ccf5ca35bb`,
arbre `c8206b2698801cb57aa5f379317b1ff16b79f935`.

## Écarts reproduits

Sur C, après export et reprise des graines `trace` et `parole`, une pièce
à 200/1000 sur le drone réel pouvait rester à 200 après une réparation
acceptée. Le dessin périmé donnait 1000/1000 pour l'appareil et un devis
nul. Pour l'Éclaireur du test, le plan réel donne 867/1000 et 181 crédits.
Le démontage d'un appareil déployé était accepté. Un plan sans châssis
pouvait aussi faire échouer l'entretien après le prélèvement.

Les cinq premiers tests ajoutés seuls à C sur
`1d5a9957df1cc36ade6891fb271d56dbf36722bc`,
arbre `8793231f04211966bb61578398a49fc5c03aa8d0`, ont donné 18 échecs
et deux erreurs parmi les sous-cas. Sur
`bd3072075685fada495f5139083c3489e5407cef`,
arbre `02fe5c034bfa4e10742a3c8b19ad294c34bd8c60`, les cinq passaient,
mais deux tests du bord historique échouaient sur l'absence de hangar 3D.
Ils restent inchangés. L'atelier du port conserve son intervention sur un
appareil déjà à bord, sans affectation ni `coque_vol`. Cela ne lui crée
aucun hangar et n'autorise aucun lancement. Une affectation retirée, un
hangar arrêté ou une autre génération de coque interdisent l'intervention.

Le commit intermédiaire `7fd75925a5d84f4b93c3644a41165cb76f35ffa7`
(arbre `03d441285fdb7be4dbbc2acd8a0e7424360d9bac`) appartient à cette
session. Après capture, la fonction de position extrapolait encore le vol
libre. À +60 s le témoin avec reprise mesurait un écart de 4,451 m et
0,156 m/s avec le porteur. Les quatre variantes du test ajouté sur
`6797f4973a3c7fe1396ce3cb1fef8a33d29f7011`,
arbre `c902a699fd86af8a96cde702bdaae418c3003c4f`, échouaient dès +4 s.

## Raccord à la table existante

- `chantier/drones_monde.py` rattache les plans historiques à
  `c.vie["drones"]`. L'ordre des entrées de l'atelier est conservé.
  Après reprise, le plan de la fiche du bord fait foi. Les identifiants
  présents, y compris ceux des appareils retirés, restent réservés.
  Après capture le dernier échantillon de vol reste daté et la position
  courante est celle du porteur. Aucun rappel ni rechargement implicite.
- `vaisseau/escadrille.py` fournit le devis réel et conserve la place
  `n` de chaque appareil visible. La liste peut donc comporter des trous.
  `vaisseau/jeu.py` expose `atelier.a_quai` selon `DT.port_amarrage`,
  y compris durant une escale avec mission. Pour construire, vérifier
  aussi `atelier.plan.constructible`. La construction reste hors mission.
- `vaisseau/partie_hybride.py` et le contrôleur utilisent la même fiche
  et la même opération d'entretien. Le titulaire doit pouvoir agir.
  Le port, l'identité, le statut, le plan et les ressources sont contrôlés
  avant débit. Les composants déjà engagés en fraction sont décomptés.

| Action de type `atelier` | Désignation | Effet |
|---|---|---|
| `reparer` | `id` ou ancien `n` | Réparer les pièces contre le devis `reparer` en crédits. Conserver réserve et tirs. |
| `entretenir` | `id` obligatoire | Réparer et refaire la réserve et les tirs contre un composant plus un par coup consommé. `entretien` donne le coût en composants, zéro si prêt, null si devis impossible. |
| `demonter` | `id` ou ancien `n` | Appliquer une fois la reprise historique selon l'état, retirer du hangar et conserver la fiche marquée `démonté`. |

S5, envoyer l'identifiant de la ligne même pour les deux anciennes actions.
Si `n` est également fourni, il doit correspondre. Un numéro seul désigne
la place courante et ne protège pas un ancien écran après réordonnancement.
Le serveur conserve les tarifs et les opérations immédiates existantes.
Aucun délai d'atelier, ordre de travail ou affectation de mécanicien ajouté.
La restitution des plans, la synchronisation des fenêtres et le guidage
des vols longs restent des travaux distincts.

## Recette reproductible

Code `908c70c3a36af206f77d782295e26b84f725dc79`,
arbre `e40beff3093c96267cccb97ff1209a6c0253fa96`.
CPython 3.12.14 et PySide6 6.12.1 depuis la racine du worktree.

```sh
export QT_QPA_PLATFORM=offscreen PYTHONHASHSEED=42 PYTHONPATH="$PWD"
python -m unittest -v tests.test_entretien_drones
python -m unittest -v tests.test_drones_monde
python -m unittest -v \
  tests.test_hybride.Pesanteur.test_reparer_un_drone_consomme_et_ne_ressuscite_pas \
  tests.test_hybride.Pesanteur.test_deux_drones_du_meme_nom_restent_distincts \
  tests.test_jeu.Bord.test_dessiner_construire_et_engager_un_drone \
  tests.test_hybride.Liaison.test_hqa_08_un_drone_garde_ses_dommages \
  tests.test_hybride.Liaison.test_hqa_09_un_drone_perdu_ne_revient_pas \
  tests.test_parite_carriere.CatalogueAdditif.test_fabrication_payee_et_sauvegardee_dans_la_carriere \
  tests.test_groupes
```

Dans `tests/test_entretien_drones.py`, un drone sans réserve revient sur
son élan, à 600 m et 40 m/s relatifs au départ du témoin. Il est encore
déployé à +2 s, à bord à +4 s, et le vaisseau est amarré à la Lune à +60 s.
Les demandes de pas maximal de 1 et 20 s sont comparées en continu et avec
reprise JSON aux trois jalons. Le calendrier peut réduire le pas au voisinage
du contact. Ni la récupération ni l'arrivée ne rendent les deux coups tirés.
L'entretien explicite seul débite trois composants. Ce scénario prépare
l'approche finale et ne qualifie pas tout le trajet Terre–Lune.

Résultats locaux sur ce code, dans l'ordre des trois commandes ci-dessus,
8/8 pour le nouvel entretien, 13/13 pour le vol persistant et 28/28 pour
la compatibilité de l'atelier, des groupes et de la fabrication. Aucun
échec, test ignoré ou annulé dans ces trois suites. Un pilote complémentaire
a rejoué les quatre retours via le contrôleur. Écarts nuls en position et
vitesse avec le porteur à +4 et +60 s, 30 composants puis 27, réserve
de 0 à 2,5. Pas de second débit à la reprise. Ces contrôles se recouvrent.
Aucune intégrale déclenchée par S2.

## Assemblage de contrôle local

Le lot est autonome sur la base C. Pour éprouver les raccords, j'ai assemblé
le code ci-dessus avec, dans l'ordre, les trois contributions suivantes.

1. Amarrage au règlement S2 `c2564b926926df90e41a533762fc2d5cf720ab72`.
2. Accoster S2 `8a3c22f114f4dbef775fc463050a66aa0acefdcd`.
3. Passage autonome et contact S0 `377370a838c14d0099823e38893663656ab37d8f`.

`git merge-tree --write-tree` sans conflit à chaque étape. Dernier commit
local détaché `091133865db2cd903d678fb60001dd48f23a82d3`,
arbre `983524c90793b485e6c522405c95e6f7fb3d4076`.

```sh
python -m unittest -v tests.test_accoster_facade tests.test_amarrage_reglement tests.test_entretien_drones tests.test_escale_lunaire
```

19 réussites sur 19, dont la suite d'entretien rejouée. Cette projection
locale n'est pas publiée et ne fixe pas l'ordre d'intégration. Elle n'inclut
ni le panneau de S5 ni #148. S0 garde la composition et la fusion.
S1 garde la qualification indépendante de l'arbre d'intégration.
