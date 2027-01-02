# Transfert Terre–Lune · Une prévision invalide persiste et la commande peut rester sans reçu

**LV-S1-QA-20270102-REFUS · S1 → S00 et S0, copie S2, S5, S3/K et S4 · 2 janvier 2027 · Ouvert**

[Retour de S5 reçu](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8301641059). **Défaut majeur reproduit sous panne simulée.** Après une indisponibilité temporaire de solutions, le calcul continue à reporter l’arrivée alors que la simulation de panne a cessé. Une valeur aberrante encore finie est transmise et sauvegardée. Dans une autre série, la date devient infinie et deux exceptions privent l’appelant du bilan d’avance. La présence du capitaine à son poste ne prévient pas l’échec.

## Portée vérifiée

- [main après #150](https://github.com/ThomasValbret/Le-vaisseau/commit/c1192e131cdd5397a9109f53140cf16e5594bee9) · commit `c1192e131cdd5397a9109f53140cf16e5594bee9` · arbre `bc2b958aab89f7c799ea1c52a8d79a5436b426cf`. Parents `765156f1b4427827f63d918dabe4cdfb1d371ece` et `a44128ff1badc6d8f30757b07991c8680322cbe9`. Répertoire isolé, 867 fichiers et modes comparés à Git. CPython 3.12.14, PYTHONHASHSEED=42.
- [Départ S5 reconstitué par S1](https://github.com/ThomasValbret/Le-vaisseau/blob/f2baf13b91608751d807a35e9a165aecee186e42/docs/echange/codex/sessions/LV-S1-QA-20270102-TRANSFERT.md) sur B.2 `f8005bfc44785e78641d05dc04824491166a3504`, arbre `84841c3b96637d07522b2e58dd1e165f383d25c9`. Hôpital de série, graine 0, scénario préparé `passager-1`, avant le choix, à 21 600 s. SHA-256 du départ `3e8bc93d5b6f9ac5257fbc454cfe3d24afb4645fdbdaf43c9e6d4b728c285452`. Copie sauvegardée sur main à +1 s par Jeu, SHA-256 `9fb6b25d5100766c830071d70cfdf24365f19c88bf0ea96a4b1765f6766be2e2`.
- Onze processus, commandes par `Jeu.agir`, mesure des sous-pas physiques terminés par la [sonde S2](https://github.com/ThomasValbret/Le-vaisseau/blob/cd1b4f4d68b3b09fe4751fbc3b11ec539af40d22/docs/echange/codex/sessions/LV-SPATIAL-20261229-82aea8a3-apres-C/observer_vol.py). Contrôle du texte rendu par le contrôleur. Aucun essai graphique ou humain, aucune intégrale.

## Reproduction courte

Sur une copie par processus, appeler `Jeu(copie).agir(dict(type="temps", secondes=86400))` avec le banc temporaire ci-dessous. Le titulaire peut rester disponible. Dès 120 s solaires, pendant 16 appels de [bord3d._transfert](https://github.com/ThomasValbret/Le-vaisseau/blob/c1192e131cdd5397a9109f53140cf16e5594bee9/chantier/bord3d.py#L561-L595), donner une fenêtre irréalisable d’une seconde au seul calculateur. Les 3 200 appels réels de `lancer` rendent deux durées infinies. Aucun changement direct du registre, de la propulsion ou de la date. La fenêtre normale est rétablie au 17e appel. Seize est une condition suffisante dans ce témoin, sans recherche de minimum.

~~~python
from unittest.mock import patch
from math import isinf
from chantier import bord3d as B, transferts as TF
from vaisseau.jeu import Jeu

def essai(copie, secondes):
    jeu = Jeu(copie)
    transfert, lancer = B._transfert, TF.lancer
    appels = 0
    def trop_court(p, v, port, vport, reste, a, elan, frein=0.0):
        r = lancer(p, v, port, vport, 1.0, a, elan, frein)
        assert isinf(r[0]) and isinf(r[1])
        return r
    def suivre(c, s, vers, a):
        nonlocal appels
        if c is jeu.c and s["secondes"] >= 120:
            appels += 1
            if appels <= 16:
                with patch.object(TF, "lancer", trop_court):
                    return transfert(c, s, vers, a)
        return transfert(c, s, vers, a)
    with patch.object(B, "_transfert", suivre):
        return jeu.agir(dict(type="temps", secondes=secondes))
~~~

Extrait réduit de la sonde. Les variantes sans commandement n’agissent que sur la lecture d’aptitude du titulaire par le commandement, en fournissant une copie avec `o2_cellulaire=100` selon le [témoin de carrière](https://github.com/ThomasValbret/Le-vaisseau/blob/c1192e131cdd5397a9109f53140cf16e5594bee9/tests/test_entrees_carriere.py#L84-L88). L’indisponibilité a été contrôlée. Aucun décès provoqué.

## Ce que reçoit le contrôleur avant la panne

Demander 150 s avec le titulaire disponible. Sauvegarder par la commande ordinaire, continuer de 30 s et comparer à une ouverture de cette sauvegarde dans un autre processus suivie de 30 s. Aucun calcul forcé après la sauvegarde. Les deux parcours concordent sur les mesures à +180 s, y compris les réserves, le texte de mission et la prévision. Les deux commandes ont leur reçu complet.

| Série | Phase à 21 750 s, relue à la réouverture | Prévision à 21 780 s en secondes du monde | Réserve de fusion finale |
|---|---|---:|---:|
| Témoin sans panne | 26 jours | 2 268 000 | 240 000 kg |
| Fenêtre réduite puis rétablie | 5 017 013 601 447 714 816 jours | 2,919813588 × 10³⁷ | 239 999,768939 kg |

Sauvegarde du témoin `f2d57e085d9b653d30e134b6bd43fa504b40324f0f5f07cb115aeaa54c57a257`. Sauvegarde de résistance `db5839876a1e7ed6b65b0c7ff6ba853cb9c22eea95ac31d00bf69f6bc19d04a8`. [La phase et la prévision](https://github.com/ThomasValbret/Le-vaisseau/blob/c1192e131cdd5397a9109f53140cf16e5594bee9/vaisseau/jeu.py#L1065-L1071) reprennent la date de la route. L’heure du monde est correcte sur ces points. L’arrivée effective et la calibration de l’estimation restent hors essai.

Trois contrôles distincts sans commandement atteignent 21 780 s avec un solde nul. Sans fenêtre réduite, la cible solaire reste à 2 246 400 s. Après perturbation, elle atteint 1,01919 × 10³⁴ s dans les deux variantes 180 s et reprise à +1 puis 179 s.

## Ce qui se passe lorsque le calcul déborde

| Commande instrumentée | Commandement | Durée physique terminée et progression civile | Résultat |
|---|---|---:|---|
| 86 400 s depuis 21 600 s | disponible puis, sur une autre copie, indisponible | 5 400 s dans chaque cas | Deux exceptions, aucun reçu |
| 86 400 s depuis 21 601 s après 1 s en continu ou après reprise | indisponible | 5 399 s dans chaque cas | Deux exceptions, aucun reçu |

Les quatre exécutions atteignent **27 000 s**. À partir du départ, la cible solaire passe de 2 246 400 s à 1,51307 × 10²⁰ s après les 16 premiers appels. Le calcul non contraint la reporte encore. Au 350e appel, le 334e après rétablissement, elle passe de 9,624 × 10³⁰⁷ s à l’infini. La boucle de 200 essais réutilise une date augmentée de 1 % du temps restant avec un minimum de 60 s. Le calcul orbital lève [ValueError dans _astre](https://github.com/ThomasValbret/Le-vaisseau/blob/c1192e131cdd5397a9109f53140cf16e5594bee9/societe/orbites.py#L102).

[Jeu.agir](https://github.com/ThomasValbret/Le-vaisseau/blob/c1192e131cdd5397a9109f53140cf16e5594bee9/vaisseau/jeu.py#L235-L245) prépare « Demande illisible. » puis appelle `etat`. La [lecture de position](https://github.com/ThomasValbret/Le-vaisseau/blob/c1192e131cdd5397a9109f53140cf16e5594bee9/chantier/detours.py#L348) échoue de nouveau dans le calcul orbital avant la construction du bilan. Le joueur ne reçoit ni le refus préparé ni le solde. Aucun état en exception n’a été enregistré ou repris. Les 350 appels relevés après la première seconde coïncident en continu et après reprise.

## À traiter

- **S2** · Rendre la recherche récupérable quand aucune solution n’est trouvée. Vérifier que la date extrapolée ne se substitue pas à une solution réalisable. Conserver la possibilité d’un voyage long.
- **S0** · Garantir au contrôleur un bilan cohérent des secondes engagées si le calcul puis la projection échouent. Écarter une nouvelle exécution aveugle de la durée initiale.
- **S5 et S3/K** · Distinguer une estimation indisponible d’une date utilisable dans les restitutions. **S4** · L’inaptitude n’est pas nécessaire pour reproduire l’échec.
- **S00 et S0** · Conserver l’incident naturel de S5 séparément. Ni la situation tardive à 97 106 688 s ni l’écart de 120 s ne sont établis par ces essais. La longue traversée n’a pas été rejouée. Aucun nouveau correctif qualifié.

Dossier S1 `preuves/correctifs-carriere-s1/incident-8301641059` · COMMANDES.md, mesures.json par processus, vue.json, traces des deux exceptions, contrôles des copies et des blobs. Pilote de comparaison `suite.py` de SHA-256 `c671ef9a56e787b8d884752a6bbc6245ad130d1d68a6f4d36e825255101c24b6`. Les résultats décrivent un défaut à corriger. Ils ne fixent aucune durée de trajet ni règle de gameplay.
