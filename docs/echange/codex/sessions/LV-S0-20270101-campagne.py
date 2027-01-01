"""S0 • Rejouer la reddition à distance en campagne depuis la racine du dépôt."""
import json
import math
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path.cwd()))
from chantier import horloge as H, registre_spatial as RS
from tests.test_continuations_spatiales import Continuations
from vaisseau.jeu import Jeu


def commande(jeu, **d):
    e = jeu.agir(d)
    if e["refus"] is not None:
        raise RuntimeError(e["refus"])
    return e


def position(c, voyage):
    if voyage is None:
        return None
    t = H.instant(c)
    bord, autre = (RS.etat_cible(c, v, t)[0] for v in ("bord", voyage))
    return [RS.navire_cible(c, voyage)["coque"], round(math.dist(bord, autre)/1000, 3)]


def photographie(j, voyage):
    return {"date": H.instant(j.c), "credits": j.c.credits, "stock": dict(j.c.stock),
            "coque_et_km": position(j.c, voyage), "issue": j.b.fin if j.b else None,
            "calcul": bool(j.b)}


def reglement(j, chemin):
    b = j.b
    voyage = b.ancrage.acteurs[b.adversaires[0]] if b.ancrage else None
    avant = photographie(j, voyage)
    e = commande(j, type="temps", secondes=1)
    apres = photographie(j, voyage)
    recits = [k for k in ("console", "journal") if any(
        mot in str(e.get(k)) for mot in ("crédits de marchandises", "vide la soute"))]
    commande(j, type="sauver", fichier=str(chemin))
    return {"voyage": voyage, "avant": avant, "apres": apres, "recits": recits}


def processus(*args):
    return json.loads(subprocess.check_output([sys.executable, __file__, *args], text=True))


def temoin(scenario, dossier):
    if Path("partie.json").exists() or Path("partie.json").is_symlink():
        raise SystemExit("Utiliser une copie de travail sans partie.json à la racine")
    j = Continuations().ouvrir(scenario)
    if scenario == "combat":
        commande(j, type="temps", secondes=1)
    else:
        assert j.b.ancrage and j.b.adversaires[0] in j.b.ancrage.acteurs
    depart = (H.instant(j.c), j.c.credits, dict(j.c.stock))
    assert j.b.fin is None
    commande(j, type="bataille", action="rendre")
    assert j.b.fin == "reddition" and depart == (H.instant(j.c), j.c.credits, j.c.stock)
    avant, apres, bis = [dossier / (scenario + s + ".json") for s in ("-avant", "-apres", "-bis")]
    commande(j, type="sauver", fichier=str(avant))
    direct = reglement(j, apres)
    reprise = processus("reprendre", avant, bis)
    assert direct == reprise, (direct, reprise)
    voyage = direct["voyage"]
    fin = processus("relire", apres, voyage or "")
    assert fin == direct["apres"], (fin, direct)
    d, f = direct["avant"], direct["apres"]
    assert f["date"] == d["date"] + 1 and not f["calcul"]
    if voyage:
        assert d["coque_et_km"][0] == f["coque_et_km"][0]
        assert f["coque_et_km"][1] > d["coque_et_km"][1] > 0, "Rencontre différente du témoin lointain"
    bilan = {"scenario": scenario, "voyage": voyage, "reprise_avant_et_apres": True,
             "dates": [d["date"], f["date"]], "credits": [d["credits"], f["credits"]],
             "stock_identique": d["stock"] == f["stock"], "recits_de_prise": direct["recits"],
             "positions": [d["coque_et_km"], f["coque_et_km"]]}
    print(json.dumps(bilan, ensure_ascii=False), flush=True)
    return d["credits"] == f["credits"] and bilan["stock_identique"] and not direct["recits"]


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Exécuter sans optimisation des assertions")
    if len(sys.argv) > 1:
        mode, fichier, parametre = sys.argv[1:]
        jeu = Jeu(fichier)
        if mode == "reprendre":
            print(json.dumps(reglement(jeu, parametre)))
        else:
            assert mode == "relire"
            assert jeu.agir({"type": "bataille", "action": "quitter"})["refus"]
            print(json.dumps(photographie(jeu, parametre or None)))
    else:
        with tempfile.TemporaryDirectory() as dossier:
            conformes = [temoin(s, Path(dossier)) for s in ("voyage", "combat")]
        raise SystemExit(0 if all(conformes) else 1)
