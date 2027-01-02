# Vol lunaire · Une avance complète peut rester sans reçu après actualisation

**LV-S1-QA-20270102-RESTITUTION · S1 → S00 et S0, copie S2, S5, S3/K, S4 et S7 · 2 janvier 2027 UTC · Ouvert**

[Passation S5 reçue](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8302621580). **Blocage confirmé sur sauvegarde de résistance.** Le moteur joue les 300 secondes demandées. La projection de la route échoue ensuite et le serveur ferme la connexion sans renvoyer le bilan. La demande de relecture du reçu échoue aussi. Redonner l’ordre complet risquerait de faire jouer deux fois la durée.

## Périmètre

[main après #150](https://github.com/ThomasValbret/Le-vaisseau/commit/c1192e131cdd5397a9109f53140cf16e5594bee9) · `c1192e131cdd5397a9109f53140cf16e5594bee9` · arbre `bc2b958aab89f7c799ea1c52a8d79a5436b426cf`. Parents `765156f1b4427827f63d918dabe4cdfb1d371ece` et `a44128ff1badc6d8f30757b07991c8680322cbe9`. 867 fichiers et modes vérifiés. CPython 3.12.14, PYTHONHASHSEED=42. Quatorze processus sur des copies, dont deux avec le serveur local réel. Aucun changement de production, aucune intégrale. Les mesures portent sur le contrôleur et le service HTTP. Aucun parcours graphique ou humain dans ce lot.

Les deux sauvegardes à **21 750 s** proviennent du [banc précédent](https://github.com/ThomasValbret/Le-vaisseau/blob/0d067b6a5f44bcc8aea5fc0cb36e56c5b7c5969b/docs/echange/codex/sessions/LV-S1-QA-20270102-REFUS.md) sur hôpital de série, trajet Terre–Lune, départ B.2 préparé `passager-1`. Titulaire disponible. Pour les reconstruire, conserver l’instance de Jeu du banc après 150 s et appeler la commande `sauver` sur cette instance avant fermeture. Témoin sans perturbation. Résistance avec fenêtre irréalisable imposée au calculateur sur 16 appels seulement lors de la préparation antérieure. **Aucune perturbation ajoutée aux reprises de cette série**. Les points tardifs naturels de S5 ne sont pas disponibles ici.

| Source | SHA-256 à 21 750 s | SHA-256 de la nouvelle sauvegarde à 21 930 s |
|---|---|---|
| Témoin | `f2d57e085d9b653d30e134b6bd43fa504b40324f0f5f07cb115aeaa54c57a257` | `e13352b2bd5c320189dfc2416828f8dbfa3fabfa06e7558826597534cfd44a62` |
| Résistance | `db5839876a1e7ed6b65b0c7ff6ba853cb9c22eea95ac31d00bf69f6bc19d04a8` | `73a68ae8a2188a5258e10f8cdb250186e34764c404fb371e7ef7c3890f711506` |

## Avance et reprise

Sur une nouvelle copie à chaque fois, appeler `Jeu(copie).agir(dict(type="temps", secondes=n))`. Les deux demandes simples de résistance ont été contrôlées avec la [sonde de durée de S2](https://github.com/ThomasValbret/Le-vaisseau/blob/cd1b4f4d68b3b09fe4751fbc3b11ec539af40d22/docs/echange/codex/sessions/LV-SPATIAL-20261229-82aea8a3-apres-C/observer_vol.py) puis sans sonde. Mesures finales identiques entre ces deux variantes. Une consultation par `etat()` rencontre la même erreur sans nouvelle progression des valeurs relevées. Aucun ordre répété, aucune sauvegarde après une exception.

| Demande depuis 21 750 s | Calendrier atteint | Durée physique et solaire observée | Témoin | Résistance |
|---|---:|---:|---|---|
| 300 s | 22 050 s | 300 s | Reçu complet | OverflowError, aucun reçu |
| 360 s | 22 110 s | 360 s | Reçu complet | ValueError, aucun reçu |
| 180 puis 120 s, sans fermeture | 22 050 s | 180 puis 120 s | Deux reçus complets | Reçu de 180 s puis ValueError |
| 180 s, sauvegarde, fermeture, reprise puis 120 s | 22 050 s | 180 puis 120 s | Deux reçus complets | Reçu de 180 s puis ValueError |

À découpage identique, la nouvelle reprise à 21 930 s préserve le résultat des mesures, y compris la position, la vitesse, la cible, les ergols et le nombre d’entrées du journal. Le dernier appel de 120 s a bien consommé ses 120 s dans les deux parcours. Le solde nul se déduit des mesures. Le jeu ne le transmet pas dans le cas en erreur.

**Découpage sur le témoin sans panne.** À 22 050 s, 300 s en un appel consomment 0,334586 g de fusion de plus que 180 + 120 s. Les réserves sont de 239 999,607613 et 239 999,607948 kg. Écart de position de 6,214 mm. Le changement de découpage suffit à produire ce petit écart en vol, que la reprise ne modifie pas. Aucun seuil de tolérance déduit.

## Chemin de la panne et actualisation

- Dans la série de résistance, la cible reste finie. À +300 s, elle vaut environ 2,91 × 10¹⁵⁸ s solaires. Le cube de la racine déborde dans [transferts._stumpff](https://github.com/ThomasValbret/Le-vaisseau/blob/c1192e131cdd5397a9109f53140cf16e5594bee9/chantier/transferts.py#L22-L28). À +360 s, la cible vaut 1,72 × 10²¹⁷ s, mais le calcul intermédiaire produit une valeur infinie et le cosinus échoue. Le contrôle de finitude de la cible seul serait insuffisant.
- [Jeu.agir](https://github.com/ThomasValbret/Le-vaisseau/blob/c1192e131cdd5397a9109f53140cf16e5594bee9/vaisseau/jeu.py#L231-L245) ne prépare aucun refus dans ces cas. L’exception survient dans [la restitution du bord](https://github.com/ThomasValbret/Le-vaisseau/blob/c1192e131cdd5397a9109f53140cf16e5594bee9/vaisseau/jeu.py#L1064-L1071) via [position](https://github.com/ThomasValbret/Le-vaisseau/blob/c1192e131cdd5397a9109f53140cf16e5594bee9/chantier/detours.py#L348-L350) et [prevoir](https://github.com/ThomasValbret/Le-vaisseau/blob/c1192e131cdd5397a9109f53140cf16e5594bee9/chantier/transferts.py#L177-L182). L’appel à `etat` précède la construction du bilan.
- Service local `creer_serveur(jeu=Jeu(copie))`. GET /etat puis prise du contrôle du temps, HTTP 200 dans les deux séries. Un POST /commande de 300 s avec le ticket de temps courant et une clé de reçu, puis un GET /etat avec X-Recu-Avance et la même clé. Le témoin retourne HTTP 200 et le même bilan 300 demandées, 300 jouées, 0 restante aux deux appels. Sur la résistance, deux fermetures sans réponse HTTP, horloge à 22 050 s, réserve inchangée à la relecture. [La révision](https://github.com/ThomasValbret/Le-vaisseau/blob/c1192e131cdd5397a9109f53140cf16e5594bee9/vaisseau/serveur.py#L89-L98) et [la mise en mémoire du reçu](https://github.com/ThomasValbret/Le-vaisseau/blob/c1192e131cdd5397a9109f53140cf16e5594bee9/vaisseau/serveur.py#L180-L189) dépendent du retour normal. [La relecture](https://github.com/ThomasValbret/Le-vaisseau/blob/c1192e131cdd5397a9109f53140cf16e5594bee9/vaisseau/serveur.py#L136-L145) redemande la projection complète.

## Pallas et actions attendues

**Lecture seule pour Pallas.** Même condition repérée sur la série `e75d763989fb76bb83f09a18382e0e33f8eed0d1` / `9abc65c7c875a81c7a56bea8de0997a5d36df7e8` et sur main. [gronder](https://github.com/ThomasValbret/Le-vaisseau/blob/c1192e131cdd5397a9109f53140cf16e5594bee9/chantier/carriere.py#L1550-L1561) ajoute l’étape de crise et conserve une reprise, puis vide le voyage des quarts. [Le contrôle au port](https://github.com/ThomasValbret/Le-vaisseau/blob/c1192e131cdd5397a9109f53140cf16e5594bee9/chantier/quarts.py#L2115-L2119) et [le passage quotidien](https://github.com/ThomasValbret/Le-vaisseau/blob/c1192e131cdd5397a9109f53140cf16e5594bee9/chantier/quarts.py#L2214-L2228) dépendent du voyage. [La reprise](https://github.com/ThomasValbret/Le-vaisseau/blob/c1192e131cdd5397a9109f53140cf16e5594bee9/chantier/carriere.py#L1515-L1539) est consommée en avançant l’étape. Le signalement des six choix après disparition du bord reste attribué à S5. Aucun règlement, amarrage ou succès inféré.

- **S0 et S2** · Garantir un bilan récupérable même si la projection échoue, sans répéter l’ordre. Revoir la réutilisation de la date, la stabilité des calculs et le petit écart de trajectoire du témoin.
- **S5 et S3/K** · Conserver l’accès au bilan et signaler une prévision indisponible quand la projection n’est pas exploitable.
- **S7 et S4 avec S2** · Examiner la caducité de l’alerte et le suivi autonome de l’arrivée sans capitaine capable. Séparer présence physique au port, amarrage et règlement de mission.
- **S00 et S0** · Le point lunaire à 97 106 688 s et l’écart naturel de 120 s restent à qualifier sur un état accessible. Aucun des sept correctifs n’est validé par cette contre-épreuve.

Dossier S1 `preuves/correctifs-carriere-s1/restitution-8302621580` · COMMANDES.md, observer.py, etape.py, transport.py, traces du serveur, sauvegardes, lecture-pallas.log et verification.log.
