"""Prépare le choix de départ S5 et permet de relever le titulaire par le moteur."""
import json
import sys
from threading import Thread
from unittest.mock import patch

from chantier import cameras as CAM, horloge as H, identifiants as IDS
from chantier.histoire import MOIS
from societe import enjeux as J, evenements as E
from chantier import leurres as L, quarts as Q, registre_spatial as RS, temoignages as TEM
from vaisseau.jeu import Jeu
from vaisseau.pourparlers import point
from vaisseau.serveur import creer_serveur

mode, fichier = sys.argv[1:]
marque = "Pièce privée OW-002 durable. Destinataire initial."
notice = "Notice d’échange OW-002 durable. Destinataire initial."
jeu = Jeu(fichier, graine="parole")
c = jeu.c
cle = "pirates|o51"


def occurrence():
    return next((e for e in E.en_cours(c.societe, c.monde) if e["id"] == cle), None)


if mode == "neuf":
    numero = next(n for n, o in enumerate(c.offres(), 1)
                  if o.get("evenement") == cle and o.get("besoin") == "livrer")
    c.accepter(numero)
    assert c.choisie["evenement"] == cle
    c.choisie["etapes"] = [{
        "moment": "depart", "texte": "La voilà.", "force": 0, "cible": "Sable-la-Neuve",
        "choix": [{"texte": "Négocier", "suite": "", "combat": "assaut",
                   "effets": {"choc": 900, "service": 2}}],
    }]
    with patch.object(c, "empechements", return_value=[]), patch("chantier.vie.etape", return_value=None), \
            patch("chantier.allegeance.etape", return_value=None):
        assert jeu.agir({"type": "ligne", "ligne": "partir"})["refus"] is None
    assert occurrence(), (cle, c.monde["mois"])
    TEM.recevoir_document_prive(c, "confidences", "ow002-durable", "entretien", marque,
                               "Témoin de recette", "intercom")
    CAM.recevoir_notice(c, notice, "Témoin de recette", "intercom", "dialogue")
    L.lancer(c, (0, 1, 0), {"niveau": "simple", "nombre": 1})


def faits():
    leurres = [{"id": f["id"], "p": f["p"], "instant": f["instant"]}
               for f in RS.projectiles(c).values() if f["mode"] == "leurre"]
    reception = [r for r in c.vie["journal_recu"] if r["texte"] == notice]
    echanges = [r for r in c.vie["journal_recu"] if r["source"] == "Échange avec le commandement"
                and not r["texte"].startswith("Partie sauvegardée")]
    e = occurrence()
    return {"occurrence": e, "mois": c.monde["mois"], "effet": c.societe["regles"].get(cle),
            "etape": c.etape(), "mission": c.mission["contenu"]["evenement"], "instant": H.instant(c), "capitaine": c.capitaine["nom"], "id": IDS.personne(c),
            "fil": bool(jeu.fil), "point": point(c), "leurres": leurres,
            "depart": sum(texte.startswith("Départ de ") for _, texte in c.journal),
            "recu": TEM.documents_prives(c, "confidences"), "notice": reception,
            "echanges": echanges}


with creer_serveur(0, jeu=jeu) as serveur:
    Thread(target=serveur.serve_forever, daemon=True).start()
    print(f"http://127.0.0.1:{serveur.server_address[1]}/", flush=True)
    for ligne in sys.stdin:
        with jeu.verrou:
            if ligne.strip() == "releve":
                ancien = IDS.personne(c)
                c.succeder("Maud", "relève de recette navigateur OW-002")
                Q.accorder_effectif(c)
                assert IDS.personne(c) != ancien and jeu.commandement_disponible
            elif ligne.strip() == "remplacer":
                acteur = c.societe["orgs"]["o51"]
                influence = acteur["influence"]
                acteur["influence"] = 0
                c.monde["mois"] += 1
                c.jour += MOIS
                J.avancer(c.societe, c.monde)
                assert occurrence() is None
                acteur["influence"] = influence
                c.monde["mois"] += 1
                c.jour += MOIS
                J.avancer(c.societe, c.monde)
                assert occurrence() is not None
            elif ligne.strip() != "faits":
                continue
            print(json.dumps(faits()), flush=True)
