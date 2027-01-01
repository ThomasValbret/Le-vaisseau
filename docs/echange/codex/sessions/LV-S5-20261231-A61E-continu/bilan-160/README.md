# Les 160 chemins restants en temps continu

**S5 · LV-S5-20261231-A61E · Recette pour S00, S0, S1, S4 et S7**

Jeu testé sur main B.2 après #143, commit `f8005bfc44785e78641d05dc04824491166a3504`, arbre `84841c3b96637d07522b2e58dd1e165f383d25c9`. Branche documentaire `codex/s5-continu-160-a61e`. [Coordination et suivi](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8278018238).

**Point du 1er janvier 2027, 15 h 31 UTC.** Les 160 chemins restants ont atteint la commande finale dans le contrôleur du jeu. Avant le départ, certains parcours nécessitent une autre coque, des montages adaptés ou des postes pourvus. La matrice indique la meilleure preuve par chemin. Les essais défavorables sont signalés séparément ci-dessous.

| Dernier résultat vérifié | Chemins |
|---|---:|
| Arrivée, mission accomplie | 65 |
| Arrivée, mission manquée | 2 |
| Décision acceptée, vol rechargé à +60 s | 93 |
| Chemin sans réponse acceptée après les contrôles | 0 |
| Total sans doublon | 160 |

**67 arrivées relues**, couvrant au moins un parcours de 20 familles sur 26. Pour 19 des 43 versions examinées, tous les chemins de ce lot ont atteint le port. Les missions manquées sont Chasse aux pirates (1), Vaisseau volé à reprendre (3). Il reste à vérifier le règlement des 93 parcours en vol. La vérification directe des 160 lignes a porté sur 160 sauvegardes distinctes.

**Avisos.** Six refus sur les deux configurations standard. Sur Essai d’un moteur équipé, trois réponses acceptées à 6 220 800 s et rechargées à 6 220 860 s. Sur Pallas, les dix personnes sont conscientes à la décision à 6 998 400 s. Les trois réponses sont acceptées et les parties rechargées à 6 998 460 s. Ces comparaisons ne changent aucune carrière existante.


[Table des 160 chemins](chemins.csv) · [Méthode et premier relevé daté](../README.md) · [Écarts de configuration](../ecarts.csv)

Le présent bilan remplace le décompte de 14 h 35. La colonne « Chemin » reprend les numéros des choix dans l’ordre, séparés par un point. Une arrivée exige un message de règlement unique, le port prévu, un courrier et un rechargement réussi. Une réponse relue à +60 secondes ne garantit aucune indemnité ni arrivée. Les 34 chemins antérieurs ont été exclus dès le départ. Ce décompte ne couvre pas toutes les trajectoires tactiques ni l’obtention des contrats dans une carrière neuve. Les prérequis, équipages et coques ont été préparés au quai.

Les écarts du tableau sont mesurés depuis le départ. Le terme « catalogue » indique le montage d’origine du modèle choisi. Le terme « sanglee » désigne la variante compatible installée avant attribution. La comparaison ci-dessous porte sur la seule minute qui suit la réponse.

## Effets persistants dans les deux missions de contrôle

Chaque ligne compare la sauvegarde juste avant de répondre à celle rechargée 60 secondes après. Pour Pallas, les instants sont 6 998 400 et 6 998 460 s. Pour Essai, 6 220 800 et 6 220 860 s. Les variations de cette table excluent donc les événements antérieurs du voyage que la matrice mesure depuis le quai.

| Mission et réponse | Service | Contact | Autre conséquence relue |
|---|---:|---:|---|
| Pallas · remettre l’enregistreur et dire qu’on sait | +9 | +10 | `quete_pallas`, éclat marqué sur la mission |
| Pallas · le remettre sans un mot | +2 | +5 | `quete_pallas` |
| Pallas · garder une copie pour l’ONU | +2 | −30 | Relation ONU +12, aucun nouveau drapeau de quête |
| Essai · donner les dix secondes | +11 | +10 | `quete_tharsis`, éclat marqué sur la mission, 1 527 points de dégâts cumulés supplémentaires sur les tuiles |
| Essai · couper à la limite prévue | +2 | +4 | `quete_tharsis`, aucun dégât supplémentaire |
| Essai · couper tout de suite | +2 | −8 | Aucun nouveau drapeau de quête ni dégât supplémentaire |

Les six choix sont inscrits une seule fois chacun dans leur propre partie. Le solde en crédits et le compteur de courriers ne bougent pas durant cette minute. La marque d’éclat est portée par la mission. Le compteur de carrière n’a pas augmenté à cette date. Son attribution reste [conditionnelle au règlement](https://github.com/ThomasValbret/Le-vaisseau/blob/f8005bfc44785e78641d05dc04824491166a3504/chantier/carriere.py#L1731). Les deux configurations équipées ont suivi leurs propres plans de vol. Elles n’annulent pas les six refus constatés sur les avisos standards.


## Diagnostic et passation

Les avisos standards perdent le commandement avant les décisions. Huit réacteurs et deux recycleurs sont refusés pour « orientation / tenue ». Les pompes ne fonctionnent plus. La conscience descend à 144 puis 142 sur les deux vols respectifs avec des températures corporelles de 28,254 °C et 29,057 °C aux premiers relevés d’inconscience. [S4](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8278781407) distingue les effets du froid et de l’oxygénation. Dix décès par anoxie cérébrale prolongée par équipage avant la décision. Les six réponses ont été refusées sans mutation sur les originaux. Une attente indépendante de 24 h par vol conserve la décision. Aucune relève forcée. [S7](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8279119112) distingue nomination et droits. Le champ `hors_bord` ne prouve pas une présence après un décès. S4 et S7, examiner son recalcul dans `quarts.activer`.

Sur les avisos équipés, la cabine reste à 21 °C et les dix personnes sont conscientes aux deux décisions. Le montage des 65 équipements intérieurs modifie aussi la masse et le plan de vol. Le contrôle court sur les dix seuls appareils ne démontre pas leur suffisance à long terme. S6 et S2 avec S0, la configuration du catalogue reste à traiter. [S2](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8283408854) confirme par relecture une dérive distincte sur hôpital. L’origine de cette dérive reste ouverte.

CPython 3.12.14, `PYTHONHASHSEED=42 QT_QPA_PLATFORM=offscreen PYTHONDONTWRITEBYTECODE=1`. Reprise du protocole publié avec `python poursuivre.py noms_de_pallas`, `python poursuivre.py essai_moteur`, prolongations par parcours et `python matrice.py`. Les sauvegardes sont rechargées dans Jeu. Une vérification séparée lit directement les fichiers et compare date, écritures de choix, relations, compteurs, dégâts et règlement éventuel. Le relevé à 15 h 31 passe les contrôles sur 160 fichiers distincts. Aucune partie ni trace individuelle d’équipage dans ce complément. Le protocole est automatisé.

## Décisions en attente dans le navigateur

Sur deux copies des vraies parties de décision des avisos standards, le Web de B.2 affichait le commandement indisponible, mais proposait encore six boutons actifs. Les six clics déclenchent un refus du serveur sans changement de date. Le [correctif S5](https://github.com/ThomasValbret/Le-vaisseau/commit/eef7d1196b8f851c275283fccf734a643d065f35) sur `codex/s5-droits-choix-a61e`, arbre `f5864ac9821cf24c7d7f739afb027e357b7915ba`, modifie exclusivement `vaisseau/jeu.js`. Les réponses restent lisibles et sont désactivées en l’absence de commandement, avec une indication sur la reprise du temps. L’affichage est recalculé quand la disponibilité change. Le serveur conserve ses contrôles. Ce correctif reste soumis à S0, hors #141. Il ne modifie ni les droits, ni les montages, ni le sort de l’équipage.

| État rechargé | B.2 | Branche de présentation |
|---|---|---|
| Pallas standard, 7 034 400 s | 3 clics refusés | 0 réponse active sur 3 |
| Essai standard, 5 909 520 s | 3 clics refusés | 0 réponse active sur 3 |
| Essai équipé, 6 220 800 s | Contrôle du moteur | 3 réponses actives sur 3 |
| Escorte de trêve, 86 400 s | Refus de tir sans tourelle | 2 réponses actives sur 3 |

Le test utilise Chromium 156.0.8078.79 sans interface visible, Node v24.22.3, Playwright Core 1.58.2 et le serveur Python 3.12.14 du jeu. Avant et après correction, il demande 60 s au serveur via la fonction de commande du navigateur sur chaque partie sans commandement. 60 s jouées, zéro restant, même décision. Les boutons de réponse ont été contrôlés dans la page. Aucun remplacement de l’état du serveur.

[CI rapide du correctif](https://github.com/ThomasValbret/Le-vaisseau/actions/runs/53158388542) sous CPython 3.12.16, 221 tests réussis en 158,834 s. La commande `python -m unittest -q tests.test_quai tests.test_hybride tests.test_sante tests.test_campagne` ne couvre pas le parcours Chromium. La [première livraison documentaire](https://github.com/ThomasValbret/Le-vaisseau/actions/runs/53152834288) a passé la même sélection. Pas de cumul, pas de CI intégrale déclenchée.
