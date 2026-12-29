# Objets en vol : identité, caractéristiques et échéances persistantes

## Mandat et base

Application de X-D31 à X-D34 : les objets existent dans le monde, avec une seule identité, une seule autorité sur leur état et une seule date. Le choix d'une vue, la disparition d'un calcul tactique ou le rechargement du programme ne peuvent pas les recréer ni changer leurs propriétés.

La PR 104 est fusionnée dans `main` au commit `b917025841dce605745fb37e6c7a9abea7318d95`, après réussite des six groupes et de l'agrégateur de la CI 52380708280. Ce lot part de son arbre `06496d472300fa3ae3681f35a53564e6aa743186` et vit dans `codex/items-en-vol-20261228`. Le code est publié au commit `b3adf0ff0dd9882701ffcdd372eff9c50abf44f4`. Les choix ci-dessous sont une implémentation du mandat, pas l'adoption de nouvelles lois physiques ou de valeurs d'équilibrage.

## Réalisation

### Leurres mobiles

`chantier/leurres.py` porte les sosies physiques dans la collection spatiale déjà existante `societe["projectiles"]`, avec `mode="leurre"`. Pas de nouveau registre concurrent. Chaque exemplaire conserve identité, propriétaire, position et vitesse SI, date d'échantillonnage, direction, accélération, réserve de delta-v, fin de poussée, fin d'émission et événement de destruction. Les caractéristiques du contenu historique sont réutilisées.

Le lancement hérite de l'état réel du vaisseau ; le lanceur existant consomme la munition une seule fois. La fin de la poussée ne supprime pas l'objet ; l'extinction met fin à l'émission, non à la matière. Une destruction enregistrée coupe ses fonctions et laisse une trajectoire de débris agrégée. Il ne s'agit pas encore d'une simulation de fragmentation.

Le calendrier appelle le même intégrateur solaire que les autres mobiles du registre. Le pas est fin tant qu'une fonction reste active ; une fois inerte, le dernier échantillon sert d'origine à la propagation balistique à la date demandée. Lire une position ou prévisualiser une trajectoire ne consomme ni réserve ni temps. Une demande d'avancement à une autre date que celle du calendrier est refusée.

`vaisseau/leurres_registre.py` est une sélection et une projection des objets connus du bord. Elle ne contient pas une deuxième position. La sélection tactique peut disparaître puis être recréée sans changer l'identité ni l'état des leurres ; les émetteurs éteints ne trompent plus, mais demeurent au registre.

### Munitions réalisées

`chantier/charges_vol.py` fige au lancement les caractéristiques réalisées de chaque type présent dans la salve, y compris le chercheur d'une munition assemblée. Le dessin modifiable n'est plus relu à chaque impact. Les descripteurs sont sérialisables et indépendants du catalogue Python chargé en mémoire. La physique de vol, les effets de charge et le chercheur utilisent cette fiche ; une nouvelle version du dessin ne modifie pas une munition déjà partie.

La fiche persistante ne partage pas ses dictionnaires mutables avec le tampon de lancement. Les tests démarrent un nouveau processus où le modèle personnalisé n'existe pas dans `MISSILES` : le projectile poursuit néanmoins sa course et inscrit son impact dans la coque réelle.

Cette capture se fait au lancement, pas encore lors de la fabrication ou de l'achat. Les stocks de soute restent agrégés ; ce lot ne fournit donc pas une traçabilité individuelle complète de la chaîne de production. Une ancienne salve sans descripteur conserve un repli explicite vers un modèle connu. Si son modèle personnalisé a disparu, la reprise signale l'absence de caractéristiques ; elle ne les invente pas.

### Un seul pas, une seule dépense

La date d'allumage est lue comme une échéance mondiale. La vérification a montré que l'ancien délai restait stable dans le cas usuel ; le défaut reproduit était le double appel de propulsion au cours du même pas. La position n'avançait qu'une fois, mais la réserve et l'orientation pouvaient être modifiées deux fois.

La garde porte désormais sur toute la fonction de vol, avant calcul et consommation. Une seconde invocation à la même date est sans effet. Un échantillon dans le futur ou décalé du pas attendu est refusé. Le compteur local de délai reste réservé au banc autonome, tandis que la carrière lit l'échéance sauvegardée.

### Coordination sans fusion physique

Deux salves enregistrées qui allument ensemble conservent leurs identités, positions, vitesses, réserves et charges. La coordination ne fusionne plus les objets, n'efface plus un exemplaire et ne le déplace pas sur la position d'un autre. Les regroupements d'affichage pourront être dérivés sans devenir des écritures physiques.

## Validation

Arbre source et tests figé : **`26cec22026cfc3f671794b55d2943d6801eca5a9`**. Patch brut de 41 107 octets ; SHA-256 `a179c4fc685a1e8a7ade7e8cdc1769d0f430158840824e2d3f56d6ed77f28d18`. Le transport et l'application sont conditionnés à ces empreintes ; aucune différence entre le code testé localement et le code publié n'est acceptée.

**330 tests réussis, 20 modules**, sur l'arbre figé sous Python 3.13. Compilation Python et `git diff --cached --check` réussis. Les dix nouveaux tests couvrent les échéances, l'absence de double consommation, les sauvegardes et reprises dans un autre processus, l'extinction et la destruction d'un leurre, la consommation au lancement, le registre unique, la conservation de caractéristiques et la coordination sans fusion.

```sh
python -m unittest tests.test_objets_vol_persistants tests.test_espace tests.test_veille tests.test_missiles tests.test_engins tests.test_registre_spatial tests.test_impacts_monde tests.test_temporalite tests.test_ancrage_combat tests.test_tirs tests.test_tirs_recus tests.test_groupes tests.test_exercices tests.test_jeu tests.test_hybride tests.test_alerte_bord tests.test_interventions_alerte tests.test_branle_bas tests.test_registre_combat tests.test_univers_desktop
```

Un contrôle supplémentaire sous Python 3.12 a réussi les 13 essais des modules `test_objets_vol_persistants` et `test_salves_monde` avant publication (workflow 52388260927). Ces essais recouvrent en partie le total local : ils ne s'y additionnent pas comme 13 cas distincts.

Ce ne sont pas la suite intégrale ni un playtest graphique humain. PySide6 n'est pas installé dans l'environnement local ; la CI du dépôt couvre les clients Qt. Le contrôle complémentaire de publication emploie Python 3.12, comme la CI existante. Une tentative en 3.11 a révélé des f-strings déjà incompatibles dans le socle (`renseignement.py`, `combat.py`, `espace.py`) : l'annonce « 3.11 ou plus » d'AGENTS.md ne suffit pas à certifier cette version ; aucun changement de ces fichiers étrangers au lot n'a été fait pour masquer l'écart.

## Limites restantes

- Les salves restent des agrégats de munitions ayant une trajectoire commune. Le catalogue et les stocks avant lancement ne sont pas encore des inventaires individuels persistants.
- Drones, contre-missiles, nuages de leurres ordinaires et certains états d'armes restent partiellement attachés au solveur historique. Ce lot n'annonce pas leur migration.
- Le rendu stellaire ordinaire des sosies n'est pas ajouté ; la vue tactique retrouve les leurres propres encore émetteurs. Une observation adverse ne devient pas omnisciente.
- Les paramètres historiques de poussée et d'autonomie d'émission restent ceux du jeu. L'énergie électrique en joules, la fragmentation et les collisions générales des débris ne sont pas modélisées par ce lot.
- Les calculs d'impact avec et sans solveur ne sont pas encore unifiés jusqu'aux lésions et pénétrations détaillées. La sauvegarde complète d'un calcul actif et les comportements de tous les tiers restent ouverts.
- Le noyau universel n'est ni importé ni modifié ; aucune contribution concurrente n'est fusionnée en bloc.
