"""S0 • Reddition et pli identifié. À exécuter depuis la racine du jeu."""
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import sys
sys.path.insert(0, str(Path.cwd()))

from chantier import horloge as H
from chantier import travaux as T
from tests.test_plis import depart, opposant, porteur
from vaisseau.jeu import Jeu


def mesurer(intention):
    c = depart([opposant(porteur(), veut=intention, moyens=["interception"])])
    pli = c.mission["contenu"]["pli"]
    assert c.etape()["choix"][0]["combat"] == "interception"
    j = Jeu(carriere=c)
    def agir(**commande):
        e = j.agir(commande)
        if e["refus"] is not None:
            raise RuntimeError(e["refus"])
        return e
    agir(type="ligne", ligne="1")
    assert j.b and not j.b.fin
    distance = j.b.nous.distance(j.b.adversaires[0].eux)
    assert not j.b.ancrage and distance > 0
    d = deepcopy(c.societe["depeches"][pli])
    assert d["etat"] == "en_route"
    t, caisse, stock = H.instant(c), c.credits, deepcopy(c.stock)
    statut = c.mission.get("depeche", "intacte")
    client = c.mission["contenu"]["client"]
    contact = T.contact(c, client)
    agir(type="bataille", action="rendre")
    assert j.b.fin == "reddition" and H.instant(c) == t
    with TemporaryDirectory() as dossier:
        chemin = Path(dossier)
        refus = j.agir({"type": "sauver", "fichier": str(chemin / "avant.json")})["refus"]
        e = agir(type="temps", secondes=1)
        assert j.b is None and j.a is None
        evenement = c.mission.get("depeche", "intacte")
        assert c.mission["contenu"]["pli"] == pli
        assert H.instant(c) == t + 1
        agir(type="sauver", fichier=str(chemin / "apres.json"))
        reprise = Jeu(chemin / "apres.json")
        k = reprise.c
        assert k.mission["contenu"]["pli"] == pli
        assert k.mission.get("depeche", "intacte") == evenement
        assert H.instant(k) == t + 1 and k.credits == c.credits and k.stock == c.stock
        assert k.mission["contenu"]["client"] == client
        assert T.contact(k, client) == T.contact(c, client)
        meme = k.societe["depeches"][pli] == c.societe["depeches"][pli] == d
        bilan = dict(intention=intention, graine=c.graine, pli=pli, distance_km=distance,
                     seconde=t, caisse=[caisse,c.credits], stock_identique=c.stock == stock,
                     statut=[statut,evenement], registre_identique=meme,
                     client=client, contact=[contact, T.contact(k, client)],
                     etat_repris=k.societe["depeches"][pli]["etat"],
                     avant_refus=refus, apres_reprise=True)
        print(json.dumps(bilan,ensure_ascii=False),flush=True)
        # Ici le client n'a reçu aucune information nouvelle pendant la seconde observée.
        return (evenement == statut and c.credits == caisse and c.stock == stock
                and meme and T.contact(k, client) == contact)


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Exécuter sans optimisation des assertions")
    mesures = [mesurer(i) for i in ("retarder", "changer", "arreter")]
    raise SystemExit(0 if all(mesures) else 1)
