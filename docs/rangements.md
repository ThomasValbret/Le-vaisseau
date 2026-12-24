# Pièces, tuiles et rangements

Une boite de pansements peut aller dans un casier de l’infirmerie ou dans une caisse arrimée en soute. Un réactif réfrigéré demande une pharmacie ou une infirmerie équipée. Une cartouche qui dégage des vapeurs dangereuses en cas de fuite demande son armoire de confinement, même si elle sert à des soins.

## Pièces proposées

Les nouveaux identifiants ci-dessous sont destinés au catalogue commun. Le lit médical, la cuisine, l’atelier et la soute existants servent déjà d’exemples pour tester les règles.

| Pièce | Ce qu’on y range | Aménagement |
|---|---|---|
| Pharmacie de bord | Médicaments, pansements et réactifs de diagnostic | Casier verrouillé et, selon les stocks, réfrigérateur médical |
| Magasin de maintenance | Outils, pièces, électronique, matériaux et machines de rechange | Casiers à calage et rails pour caisses. Prises d’appui à portée des fixations |
| Garde-manger | Vivres et eau conditionnée | Casier sec pour les rations et armoire froide séparée pour les vivres périssables |
| Local des produits volatils | Produits techniques ou médicaux qui exigent un confinement | Armoire étanche et détection de fuite. Extraction indépendante de la ventilation commune si le produit et l’installation l’exigent |
| Magasin d’explosifs | Objets classés comme explosifs | Local dédié et coffre fermé. Stockage distinct de la soute à vivres et de l’atelier à munitions |

## Supports à poser

Les charges et volumes utiles sont des valeurs initiales de jeu. Le volume de construction déjà défini par les tuiles du chantier garde son sens. Les fiches ci-dessous identifient les supports à installer lors d’une étape ultérieure.

| Tuile d’équipement | Retenue | Limite | Conditions |
|---|---|---|---|
| Casier arrimé | Verrou et calage intérieur | 50 kg, 80 L | Ambiant |
| Casier sec | Verrou et calage intérieur | 40 kg, 60 L | Ambiant, sec |
| Rack d’arrimage | Sangles sur rails | 500 kg, 600 L | Ambiant, colis secs protégés |
| Armoire froide médicale | Verrou et calage intérieur | 30 kg, 50 L | Froid médical adapté au produit. Un profil de 2 à 8 °C convient aux réactifs d’essai |
| Armoire froide alimentaire | Verrou et calage intérieur | 60 kg, 110 L | Froid alimentaire adapté au produit. Un profil de 0 à 4 °C convient aux portions d’essai |
| Armoire confinée | Berceau avec verrou | 25 kg, 30 L | Ambiant et confinement |
| Armoire froide confinée | Berceau avec verrou | 20 kg, 20 L | Froid et confinement simultanés |
| Coffre d’explosifs | Berceaux avec verrous | 40 kg, 40 L | Magasin dédié, à température ambiante |

## Objets proposés

Une fiche représente une unité de stockage, comme une boite de pansements ou une caisse de pompe. Les masses et les volumes intègrent l’emballage. Le catalogue commun pourra préciser l’usure, l’inflammabilité et la durée de conservation de chaque article.

| Objet | Catégorie et conditions | Exemples de rangement | kg / L |
|---|---|---|---|
| Boite de pansements scellée | `medicament`, `ambiant` | Casier en infirmerie ou rack en soute | 1 / 4 |
| Cassette de joints | `piece`, `sec` | Casier sec à l’atelier ou rack en soute | 2 / 6 |
| Poche repas à valve | `vivres`, `ambiant` | Casier en cuisine ou rack en soute | 0,5 / 0,6 |
| Portion repas réfrigérée | `vivres`, `froid` | Armoire froide alimentaire en cuisine ou au garde-manger | 0,45 / 0,7 |
| Kit de réactifs de diagnostic | `medicament`, `froid` | Armoire froide médicale en pharmacie ou infirmerie | 0,8 / 2 |
| Cartouche de diagnostic volatile | `medicament`, `froid`, danger `toxique` | Armoire froide confinée dans le local des produits volatils | 0,4 / 1 |
| Caisse de pompe de rechange | `machine`, `ambiant` | Rack à sangles en soute ou dans le magasin de maintenance | 45 / 70 |

## Règles à brancher sur l’inventaire

1. **Catégorie.** Le local doit accepter la catégorie de l’objet. La soute ordinaire accepte les catégories usuelles. Un même compartiment peut contenir plusieurs pièces. L’inventaire indique le local du support et conserve les limites physiques du compartiment.
2. **Conservation et danger.** La soute ordinaire reste accessible aux objets ambiants et secs, à condition d’avoir un support approprié. Le froid, la cryogénie et les autres conditions spéciales demandent un local compatible et un support actif. Un danger impose aussi une protection dédiée. Une cartouche volatile froide exige à la fois le froid et le confinement. Les conditions présentes peuvent être réévaluées après une panne.
3. **Arrimage.** Le support doit être utilisable et fixé à un pont habitable. Une boite est calée dans un casier, une caisse lourde est sanglée aux rails, une cartouche dangereuse est immobilisée dans un berceau. Un casier ouvert ou une caisse libre en coursive ne constituent pas un rangement. La capacité porte sur la masse et le volume de tout ce qu’il contient. Les capacités indiquées supposent l’enveloppe de vol pour laquelle ces supports seront qualifiés.
4. **Répartition.** Parmi les emplacements accessibles donnés par l’inventaire, le local adapté passe avant la soute. Dans une même catégorie de local, on préserve les équipements spécialisés quand un support ordinaire suffit. Ensuite l’ordre fourni par l’appelant départage les emplacements, par exemple selon le trajet de l’équipage.

Le module `chantier.rangements` expose `peut_ranger(vaisseau, objet, case)`. Il prend les champs `categorie`, `conservation`, `danger`, `masse` en kg et `litres` de `objets.physique.physique(id)`. Pour un lot, l’appelant fournit sa masse et son volume totaux. Il peut aussi préciser `fixations`, la liste des modes permis pour l’objet (`casier`, `sangle`, `berceau`). La fixation de la charge à son support et celle du support à la structure sont toutes deux nécessaires.

L’argument facultatif `emplacement=Emplacement(...)` décrit le local, la tuile de rangement, le stock déjà présent, l’état de l’arrimage et les conditions perdues (`froid`, `toxique` pour une perte de confinement, etc.). Sans cet argument, le module s’appuie sur les tuiles existantes et leurs supports d’essai. `rangements_possibles(vaisseau, objet, emplacements)` ordonne les cases qui satisfont la règle. L’inventaire de C-T16 fournit les stocks réels, la disponibilité et les emplacements accessibles. Les essais se lancent avec `python3 -m unittest tests.test_rangements`.

## Lignes proposées pour le catalogue commun

Les valeurs entre crochets suivent les conventions du catalogue. Les limites de charge et le volume utile sont indiqués séparément dans le tableau des tuiles.

```text
S | pharmacie_bord | Pharmacie de bord | chirurgie, +reanimation | Tenir les médicaments à portée des soins [soin+3]
S | magasin_maintenance | Magasin de maintenance | conteneurs, +automatismes | Trouver les pièces et les outils pendant une avarie [entretien-3]
S | garde_manger | Garde-manger | conteneurs, +echangeurs_compacts | Préserver les vivres de réserve [rations+3]
S | local_volatils | Local des produits volatils | cloisonnement, chimie_industrielle | Confiner les vapeurs en cas de fuite [securite+3]
S | magasin_explosifs | Magasin d'explosifs | cloisonnement, conteneurs | Isoler les stocks classés explosifs [securite+3]
M | casier_arrime | Casier arrimé | conteneurs | Retenir les petites boites et les outils [securite+1] dans=magasin_maintenance
M | casier_sec | Casier sec | conteneurs, isolation_multicouche | Maintenir le stock au sec [rations+2] dans=garde_manger
M | rack_arrimage | Rack d'arrimage | conteneurs | Immobiliser les caisses et les pièces de rechange [securite+2] dans=soute
M | armoire_froide_medicale | Armoire froide médicale | echangeurs_compacts, chirurgie | Tenir les médicaments réfrigérés séparés des repas [soin+2] dans=pharmacie_bord
M | armoire_froide_alimentaire | Armoire froide alimentaire | echangeurs_compacts, conteneurs | Garder les portions périssables à température [rations+2] dans=garde_manger
M | armoire_confinee | Armoire confinée | cloisonnement, chimie_industrielle | Retenir les cartouches et isoler leurs vapeurs [securite+2] dans=local_volatils
M | armoire_froide_confinee | Armoire froide confinée | echangeurs_compacts, chimie_industrielle, cloisonnement | Confiner les vapeurs et garder le stock au froid [securite+2] dans=local_volatils
M | coffre_explosifs | Coffre d'explosifs | conteneurs, cloisonnement | Retenir les colis du magasin dédié [securite+2] dans=magasin_explosifs
O | boite_pansements | Boite de pansements scellée | chirurgie | Protéger les pansements jusqu'aux soins [soin+2] place=main
O | cassette_joints | Cassette de joints | polymeres | Remplacer les joints d'un équipement [travail+2] place=main
O | poche_repas | Poche repas à valve | polymeres | Servir une portion sans libérer de liquide [humeur+1] place=main
O | portion_fraiche | Portion repas réfrigérée | echangeurs_compacts | Servir une portion conservée au froid [humeur+1] place=main
O | kit_reactifs_froids | Kit de réactifs de diagnostic | microfluidique | Utiliser un réactif dont la chaîne du froid est intacte [soin+2] place=main
O | cartouche_diagnostic_volatile | Cartouche de diagnostic volatile | microfluidique, chimie_industrielle | Alimenter un analyseur en circuit fermé [soin+2] place=main
M | caisse_pompe | Caisse de pompe de rechange | automatismes, conteneurs | Stocker une pompe prête à remplacer une unité défaillante [entretien-2] dans=magasin_maintenance
```

Le champ `dans=` indique le local de référence dans le catalogue. Le tableau des compatibilités et les conditions du support déterminent le rangement en partie. Les lignes `O` donnent une forme utilisable par le catalogue actuel pour les consommables portables. C-T17 choisira leur type définitif avec les propriétés physiques.
