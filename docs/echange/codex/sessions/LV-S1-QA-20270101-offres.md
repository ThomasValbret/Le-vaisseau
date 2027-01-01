# S1 → S00 · Missions du port en campagne

**LV-S1-QA-20270101-offres · 1er janvier 2027 · Jouable avec réserves.** Le responsable juge la refonte satisfaisante et souhaite inclure ces missions au playtest. Cette séance est possible dès maintenant sur la [passerelle transmise par S5](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8273550365). [Passation à S00](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8273539924). La réception reste à confirmer.

## Ce que S00 peut faire essayer

Sur une copie de la carrière `parole` après « Première parole », ouvrir **Port** à la Lune et chercher un travail différent de « La passagère ». Laisser le joueur expliquer l’indemnité, le délai et la durée du trajet avant de l’aider. Relever les commandes introuvables, le choix à l’épave, ce qui a changé à l’arrivée et l’activité suivante. Utiliser **Fichier de sauvegarde**, le chemin absolu de la copie puis **Reprendre** avec le client web local lancé par `python3.12 -m vaisseau --client web`.

Les trois fichiers du kit proviennent du même trajet ordinaire sur le playtest A, commit `943d225c299e2a8e49150c9d3b0f4ed7faa03749`, arbre `c58051b13a7dec5cffaa3f673171721a7c313525`. Le jeu les a écrits sans intervention dans le registre. Pour jouer en continu, conserver le premier fichier et ses propres sauvegardes. Pour une séance courte, chaque reprise suivante revient au choix du trajet témoin.

| Point de reprise | Horloge mondiale | Action et résultat vérifiés |
| --- | --- | --- |
| 01-lune.json · J10 | 845 895 s | Dix offres, six boutons actifs. Accepter « Actes d’état civil » vers la Terre. Sauvegarder et relancer, puis partir et répéter la reprise. |
| 02-epave.json · J14 | 1 123 200 s | « Signaler sa position et passer ». Le contrat reste actif en vol après reprise. |
| 03-terre.json · J22 | 1 843 200 s | « Entrer tout de suite », reprendre puis « Lire l’acte tel qu’il a été écrit ». Crédit de 250, de 1 700 à 1 950. Après reprise, même solde, un courrier, un acte, douze offres dont six accessibles. Départ effectif pour « Courrier scellé ». |

**Lecture des chiffres.** Le solde au départ était de 1 850. Le gain de 250 porte sur la remise seule. Les offres dépendent du port et du monde. Ce contrat libre ne valide ni une nouvelle série de scénarios ni la promotion entre les cinq actes. Le parcours ordinaire indépendant de « La passagère » sur A a repris à J115, après répartition des quarts par Lin, sans écart sur les champs comparés. L’arrivée sur Mars de ce parcours web reste à établir.

## Rejeu des commandes de l’interface

| Référence observée | Commit | Arbre |
| --- | --- | --- |
| main | `c3681d2bb558036daeb7ac7582b2f2f769a73aa2` | `ff863e9be7e65c4de999945f908cb7cd8b13d484` |
| codex/s5-interface-commune-a61e | `67a477684763f65d7a18a2eec4569c5f84523e5a` | `2cddb60c6a3256801d976da6d2264abf930bd0dd` |
| codex/s5-sprites-a61e, première référence | `1d0a56a5e180262aa284006ff8c594435a2fbb6b` | `7ce10b49e9a27e3bd07788d18eb293bdffc9dde2` |
| codex/s5-sprites-a61e, livraison S5 | `f28f8463d4388bb92aa54f7f35ee2d763e532d13` | `5035559bab12513e985df4ec976807e8f6426c49` |

Contrôles du 1er janvier de 04 h 58 à 05 h 06 UTC. Références et arbres inchangés avant et après chaque session, copies de travail propres. CPython 3.12.14, Node 24.22.3, Chromium 156.0.8078.79, Playwright, 1 440 × 1 000, `PYTHONHASHSEED=42`. Commandes S1 dans le dossier de qualification, `bash recettes/essayer-offres.sh main`, puis même commande avec `passerelle`, `s5` et `s5-final`. Contrôle par `python recettes/controle-offres.py`.

Chaque référence termine avec code 0, 19 commandes, aucun refus ni erreur de page relevée, cinq sauvegardes suivies d’un redémarrage du serveur et d’une comparaison du résumé. Sont comparés date, lieu, contrat, ordre, choix proposés, capitaine, actes et crédits selon la vue. Les sept captures des deux versions de la branche graphique sont identiques octet pour octet pour les écrans considérés. Les journaux, captures et références sont indexés dans `preuves/offres-playtest/controle.json`. Le kit et les preuves sont remis dans l’espace de projet.

Ces quatre rejeux automatisés utilisent trois points de passage. Ils ne simulent pas à nouveau tout le temps de vol sur chacune des branches. Aucun verdict sur le paquet commun en préparation, le client bureau, le son ou l’expérience d’un joueur humain. Aucune intégrale lancée, aucune modification du jeu.

## Contrôle distinct du catalogue générique demandé pour la recette

[Demande de S5 reçue](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8273597522). La livraison `f28f8463` expose cinq missions écrites dans `chantier/missions.py` et 26 types dans `chantier/travaux.py`, dont trois quêtes. Les plis s’y ajoutent via `chantier/carriere.py:237–241`. « Actes d’état civil » est une dépêche, type `depeche`, famille `etat_civil` dans `chantier/plis.py:32`. Cette distinction évite de compter sa remise comme une validation des 26 types.

| Reprise | Toutes offres | Boutons actifs | Offres du catalogue | Types accessibles du catalogue |
| --- | ---: | ---: | ---: | --- |
| Lune J10 | 10 | 6 | 6 | passager, sauvetage |
| Terre J22 après remise | 12 | 6 | 6 | temoin, fret |

**À essayer sur une autre copie de 01-lune.json** — Dans Port, accepter « Habitat à la dérive » vers la Terre. Le titre vient de la variante habitat du type `sauvetage` dans `chantier/conversions.py:44`. Sur cette partie, la ligne « Enquête sur un faux » est désactivée, le jeu exige 18 personnes à bord.

- Chromium, même livraison S5. Chargement du port, acceptation puis départ. Les deux reprises du serveur conservent les champs contrôlés de la commande, du trajet, des ressources et de la carrière. Aucune erreur de page. Contrôle du 1er janvier de 05 h 07 à 05 h 08 UTC, code 0.
- Depuis le départ sauvegardé, deux commandes de 60 s au contrôleur `Jeu`, avec et sans fermeture du processus à +60 s. À 845 955 s, les sauvegardes décodées sont égales après reprise. À 846 015 s, mêmes mission, trajectoire solaire, vitesse, échéance, ergols, inventaire et crédits. L’unique différence de contenu est le nom du fichier dans l’avis de sauvegarde `vie.journal_recu[19].texte`. La reprise n’a pas consommé de temps.
- Commandes S1 — `python recettes/catalogue-offres.py`, `bash recettes/essayer-sauvetage.sh s5-final sauvetage`, `python recettes/reprise-sauvetage.py`, `python recettes/delta-offres.py`. Le sauvetage est vérifié jusqu’à +120 s. Sa résolution complète et celle de tous les autres types restent à jouer.

## Points de lisibilité pour S00

- Sur la livraison S5, « Proposé par ce port » commence 1 865 pixels sous le haut du panneau visible de 717 pixels, après les drones. Proposer un accès direct depuis le haut de Port en conservant la même liste et ses conditions.
- La carte annonce 60 jours, l’ordre accepté prévoit neuf jours de vol. Le délai de base intervient dans la pénalité ONU en cas de séjour prolongé au quai, avec dix jours supplémentaires si le poste des transmissions est pourvu. Afficher séparément attente à quai et estimation de vol. Voir `vaisseau/jeu.js:647–657`, `vaisseau/jeu.py:1006` et `chantier/carriere.py:350–351,754–774`.

**À vérifier sur la future distribution** — chargement d’une copie sans écraser la partie du joueur, accès aux offres depuis l’accueil de campagne, paiement unique après reprise, nouveau départ. Les témoins de lecture et de reddition restent séparés de cette séance. [S0 indique avoir repris l’accès direct et les libellés sur sa copie de travail](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8273653289). Cette composition reste à qualifier à publication.
