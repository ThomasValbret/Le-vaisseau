# S1 · Reddition, dépêche et remises à quai

**LV-S1-QA-20270101-reddition · 1er janvier 2027 · S00 et S0, copie S7, S5, S2 et S4**

**Avis favorable pour la suppression du débit automatique à distance. Qualification globale avec réserves.** Le capitaine conserve les 1 500 crédits et le stock. Deux obstacles subsistent pour une recette complète, le traitement du pli et la commande du sas. La lecture des noms dépend d’un autre lot. Aucune intégrale, modification de production ou fusion par S1.

## Références réellement exécutées

| Portée | Commit | Arbre |
| --- | --- | --- |
| Base publiée commune, témoin du pli et du sas | `f8005bfc44785e78641d05dc04824491166a3504` | `84841c3b96637d07522b2e58dd1e165f383d25c9` |
| [Restitution proposée à S5](https://github.com/ThomasValbret/Le-vaisseau/compare/f8005bfc44785e78641d05dc04824491166a3504...5ec71098791bc4294c9b6fba557559a1714fe1c4) · `codex/s7-reddition-53b7` | `5ec71098791bc4294c9b6fba557559a1714fe1c4` | `fec25d00df1934bfe3382e7d1341ec4d87e05a9d` |
| [Garde et caisses](https://github.com/ThomasValbret/Le-vaisseau/compare/f8005bfc44785e78641d05dc04824491166a3504...1707f6f9be18362402e1a12422d263f1c12d8077) · `codex/s7-prises-effectives-53b7` | `1707f6f9be18362402e1a12422d263f1c12d8077` | `7f6673f65d34e74f1b0749cc15e8a74929e1fdf6` |
| Projection S1 des deux changements de code selon la [recette S7](https://github.com/ThomasValbret/Le-vaisseau/blob/1707f6f9be18362402e1a12422d263f1c12d8077/docs/echange/codex/sessions/LV-S7-20261231-53b7-prises.md) | Index temporaire sans commit S1 | `4f54e32bb8b5179f19eac06277440d4e19b3b107` |

Les deux parents intermédiaires sont respectivement `6a8077e8b18ed6610a6c645d8869d75caa8f38ac` et `de3bc92c1a37f9adfcbefdf03ad64a628a3dada5`. La projection applique le diff du premier lot à ce dernier commit, avant la note documentaire. L’arbre recalculé correspond à celui annoncé par S7. Aucun transfert de qualification vers une future composition de S0. Références contrôlées avant et après. Les fichiers des quatre copies ont été rapprochés des blobs Git.

## Reddition dans la carrière

1. Dans le scénario préparé « Combat spatial », graine `parole`, avancer de 60 s puis de 1 s. À 21 661 s, distance 59 978,820 km, choisir « Se rendre » et confirmer. Conserver une copie à cet instant avant la restitution. Aucun changement de registre par le pilote.
2. Comparer à un départ identique sans interruption. Fermer le processus du parcours sauvegardé, reprendre la copie puis avancer deux fois de 1 s. À 21 662 s, le calcul est restitué, sans abordage ni récit de prise. À 21 663 s, la mission Première parole continue. Les deux fichiers sont identiques octet pour octet, SHA-256 `c074a0802f0a727959e4c40e45471b07c4f8270a4353c07046eabc88242e7f1c`. Après nouvelle reprise, une seconde restitution est refusée et l’horloge atteint 21 664 s.
3. Les 1 500 crédits et les six valeurs de `c.stock` restent identiques. L’oxygène, le carbone et les ergols gazeux évoluent au fil des secondes. Les deux exécutions aboutissent aux mêmes valeurs.
4. Le client Web automatisé sous Chromium 156.0.8078.79 reprend aussi la copie historique du playtest A, commit `943d225c299e2a8e49150c9d3b0f4ed7faa03749`, arbre `c58051b13a7dec5cffaa3f673171721a7c313525`. Clics de reddition, sauvegarde immédiate, redémarrage du serveur, reprise, progression, sauvegarde puis nouveau redémarrage. Trois processus de jeu. Aucun refus ni erreur de page. Le fichier final est identique au parcours continu sur cette même copie, SHA-256 `2d98cd9b9c67316df874d3da196c94c119335f357b6bb38b0e0b044f9aa4bd3b`. Il s’agit d’automatisation, sans essai humain.
5. Le [pilote S0](https://github.com/ThomasValbret/Le-vaisseau/blob/53e0808d9e1e1294b00578e48dfab13b84d287b3/docs/echange/codex/sessions/LV-S0-20270101-campagne.py) exécuté par S1 sur `5ec71098` rend 0. Avec et sans voyage ancré, les reprises avant et après concordent. La même coque adverse s’éloigne de 63 952,636 à 63 952,998 km.

## Deux obstacles à traiter

### Pli identifié · majeur pour la causalité et la reprise

Exécuter le [pilote de dépêche S0](https://github.com/ThomasValbret/Le-vaisseau/blob/d44a837aa95a3d6e0aaee6b2b8080cc98cbef403/docs/echange/codex/sessions/LV-S0-20270101-reddition-pli.py) depuis chaque racine. Il prépare le contrat par `tests.test_plis.depart`, graine texte `0`, pli `d362`, client `est`. Choix 1, reddition à 60 000 km puis une seconde. Sortie 1 sur les deux arbres. Aucun résultat de combat forcé.

| Intention | Base à 367 201 s | Proposition `5ec71098` à 367 201 s |
| --- | --- | --- |
| Retarder | 750 crédits, volée, contact −4 | 1 500 crédits, intacte, contact +4 |
| Changer | 750 crédits, changée, contact 0 | 1 500 crédits, intacte, contact +4 |
| Arrêter | 750 crédits, détruite, contact −4 | 1 500 crédits, intacte, contact +4 |

Le contact initial vaut 0. Le registre du pli reste identique et en route. S7 corrige le débit et les trois sorts fictifs. L’état intact déclenche désormais systématiquement +4 dans ces trois parcours, sans transmission établie au client. [conclure_scene](https://github.com/ThomasValbret/Le-vaisseau/blob/5ec71098791bc4294c9b6fba557559a1714fe1c4/vaisseau/objectifs.py#L149-L157) attribue cet effet même si `gagne` est faux, puis [la carrière le consomme](https://github.com/ThomasValbret/Le-vaisseau/blob/5ec71098791bc4294c9b6fba557559a1714fe1c4/chantier/carriere.py#L1587-L1588). La règle de contact préexistait. Le changement de statut la rend visible ici.

Sur les deux arbres, [le lecteur historique](https://github.com/ThomasValbret/Le-vaisseau/blob/5ec71098791bc4294c9b6fba557559a1714fe1c4/vaisseau/continuations.py#L49-L55) provoque le [refus](https://github.com/ThomasValbret/Le-vaisseau/blob/5ec71098791bc4294c9b6fba557559a1714fe1c4/vaisseau/jeu.py#L270-L272) de sauvegarder après reddition avant restitution. La sauvegarde ultérieure se recharge dans un nouvel objet du même processus. Aucune validation interprocessus à cet instant intermédiaire. S0, S7 et S5, rattacher la réputation à une information réellement reçue et rendre la continuation du pli sauvegardable.

### Sas fermé · majeur pour une remise ordinaire à quai

Sur la base et sur `1707f6f9`, ouvrir `Jeu(graine="0")` à Terre. Demander au capitaine d’ouvrir le sas de volume `[2,1,5]` par `Jeu.agir`, type `homme`, action `ordonner`, ordre `{"quoi":"porte","case3d":[2,1,5],"ouvrir":true}`. Avancer de 60 s, sauvegarder et comparer avec une copie relue dans un nouveau processus. Avancer de 60 s, répéter l’ordre et avancer encore de 60 s.

À 21 720 puis 21 780 s, la personne reste en `[15,8,2]`, l’ordre est retiré et le message indique qu’elle ne peut plus rejoindre l’intervention. [Plan.pres](https://github.com/ThomasValbret/Le-vaisseau/blob/1707f6f9be18362402e1a12422d263f1c12d8077/chantier/quarts.py#L149-L155) vise la case du sas `[16,8,2]`. [Le passage 3D](https://github.com/ThomasValbret/Le-vaisseau/blob/1707f6f9be18362402e1a12422d263f1c12d8077/chantier/bord3d.py#L1995-L2013) est fermé et [l’intervention](https://github.com/ThomasValbret/Le-vaisseau/blob/1707f6f9be18362402e1a12422d263f1c12d8077/chantier/quarts.py#L1252-L1266) n’atteint pas la manœuvre. La radio de la base accepte alors la demande. S7 la refuse à raison faute de passage. **S0, S4 et S5**, prévoir un accès effectif au contrôle du sas depuis une position adjacente praticable. Garder les contrôles physiques et la vérification S7.

## Transferts et unicité

- Sur `1707f6f9`, la fuite et la reddition du témoin de piraterie ne créent aucun détenu. Les tests de changement de dépositaire et de coque passent. Une autorisation seule ne vaut pas passage.
- Garde, état préparé comme `test_remise_a_quai_avec_passage_reel_et_reprises`, sas déjà ouvert. Par commandes radio et sauvegardes dans des processus distincts, `personne-11` fait l’objet d’un reçu à l’entrée et d’un à la sortie. Nouvelle demande d’entrée immédiatement refusée par le délai radio de 45 jours. Nouvelle sortie refusée après reprise sans nouveau reçu. Ce témoin ne valide pas l’accès au sas depuis l’état initial ni la justification de ce délai.
- Terminal, états préparés de `test_refus_en_vol_et_transfert_du_reliquat_au_quai`. En vol, `cargaison remettre remise-1` est refusé avec les quatre caisses conservées. À l’escale préparée à la Lune après une perte antérieure, le même ordre livre exactement trois caisses à Port-Libre. Après fermeture et reprise, l’ordre est refusé, un seul reçu à 777 600 s et trois caisses au destinataire. Aucun trajet complet d’approche ou transfert physique entre deux vaisseaux qualifié.
- Projection locale, essai de convoi S7 rejoué par S1. La retenue de 100 % laisse quatre caisses, 1 500 crédits, aucun titre adverse et aucun détenu après deux cycles JSON. Horloge de 345 600 à 777 600 s. Les assertions remplacées dissocient le montant contractuel, la garde et la prise. La tenue d’une cible dans la section d’abordage reste testée. L’accès initial dans les scènes d’abordage direct reste une abstraction.

## Exécutions distinctes

CPython 3.12.14, `PYTHONHASHSEED=42`, `PYTHONDONTWRITEBYTECODE=1`, Qt hors écran. Sélections sans cumul, sans échec, erreur, saut ni annulation dans les trois sorties unittest. Les résultats des pilotes différentiels sont détaillés à part.

| Arbre | Commande depuis la copie du jeu | Résultat indépendant |
| --- | --- | --- |
| `fec25d00` | `python -m unittest -v tests.test_reddition_distance tests.test_abordage tests.test_campagne tests.test_combat` | 67 réussis en 335,691 s |
| `7f6673f6` | `python -m unittest -v tests.test_prises_effectives tests.test_communications tests.test_convoitises` | 41 réussis en 67,176 s |
| `4f54e32b` | `python -m unittest -v tests.test_jeu.Combats.test_la_defaite_avec_equipage_ne_cree_pas_un_abordage tests.test_jeu.Combats.test_un_abordage_se_joue_sur_le_plan tests.test_continuations_spatiales.Continuations.test_solder_une_seule_fois_avant_ou_apres_reprise tests.test_continuations_spatiales.Continuations.test_objectif_repris_ne_rejoue_pas_le_depart_et_ne_repaye_pas` | 4 réussis en 30,292 s |

Dossier S1 sous `preuves/correctifs-carriere-s1/`. Sous-dossiers `5ec71098` (parcours, navigateur, vérification de sauvegardes et témoins S0), `1707f6f9` (sas, garde et caisses) et `4f54e32b` (projection, contrôle des blobs, croisement). Deux erreurs initiales des pilotes S1 ont été corrigées uniquement dans l’espace de recette. L’observateur consultait une activité spatiale absente au départ et le pilote de chargement terminal omettait la carrière initiale. Journaux initiaux conservés. Les tests de régression éventuels restent à proposer séparément.

S0 garde l’intégration. S2 doit encore qualifier tout passage entre coques. S5 et S7, conserver les refus légitimes et les transferts fondés. Aucune décision sur la file #141 ou #140. Aucun avis sur une version non testée.
