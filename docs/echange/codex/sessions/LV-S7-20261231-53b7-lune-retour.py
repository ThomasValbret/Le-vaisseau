"""Lire le fichier après la fermeture de Qt 2D, par la façade hybride puis par HTTP."""

import json
import re
import signal
import subprocess
import sys
from pathlib import Path
from urllib.request import Request, urlopen

from chantier import evenements, horloge, passes
from societe.enjeux import decompacter
from vaisseau.partie_hybride import PartieHybride


def normaliser(a):
    return json.loads(json.dumps(a))


def empreinte(e):
    return normaliser(
        {
            k: e[k]
            for k in (
                "instant",
                "lieu",
                "capitaine",
                "vaisseau",
                "credits",
                "jour",
                "journal",
                "rapports_bord",
                "commandement_disponible",
                "medical",
                "postes",
            )
        }
        | {
            "histoires": {g["nom"]: g["gestion"]["histoire"] for g in e["gens"] if g.get("gestion")},
            "offre": e["port"]["attend"]["titre"],
        }
    )


def hybride(f, d):
    p = PartieHybride.charger(f)
    c = p.c
    assert p.jeu.c is c and c.choisie == d["choisie"] and c.mission is None
    assert c.vie["coque_bord"] == d["vie"]["coque_bord"] == "coque-bord-1"
    assert c.capitaine["personne_id"] == d["capitaine"]["personne_id"] == "personne-1"
    assert {n: v["personne_id"] for n, v in d["equipage"].items()} == {
        n: v["personne_id"] for n, v in c.equipage.items()
    }
    for k in ("passes", "journal_recu", "historique_temoignages"):
        assert d["vie"][k] == c.vie[k], k
    assert c.societe["enjeux"] == d["societe"]["enjeux"]
    premier = {"evenement": "servitude|h250", "occurrence": {"cle": "servitude|h250", "numero": 1}}
    v = evenements.lire_occurrence(c, premier)
    a = v.get("historique", v)
    assert a["echeance"]["limite"] == 144
    assert [ef["mode"] for ef in a["effets"]] == ["echeance"]
    assert (
        c.choisie["occurrence"] != premier["occurrence"]
        and evenements.lire_occurrence(c, c.choisie)["etat"] == "active"
    )
    # Les faits sont lus côté métier. Le titre affiché au port peut être réutilisé.
    faits = {fait["id"]: fait for fait in c.monde["faits"]}
    assert a["fin"] == a["effets"][0]["mois"] == a["echeance"]["limite"] + 1
    suites = a["effets"][0]["faits"]
    assert suites and all(faits[i]["occurrence"] == premier["occurrence"] for i in suites)
    origine = c.choisie["cause"]
    assert origine not in suites and faits[origine]["mois"] > a["depuis"]
    assert c.choisie["occurrence"]["cle"] == c.choisie["evenement"] == f"f{origine}"
    print("Faits de suite", suites, "fait du nouveau contrat", origine, faits[origine]["mois"])
    e = p.jeu.etat()
    assert (
        e["instant"]
        == horloge.instant(c)
        == (c.jour - 1) * 86400 + 60 * d["vie"]["quarts"]["minute"] + d["vie"]["horloge"]["seconde"]
    )
    t = empreinte(e)
    assert t["histoires"] == {n: passes.connues(c, n) for n in c.equipage}
    assert t["offre"] == c.choisie["titre"]
    print(
        "Façade hybride",
        c.jour,
        t["instant"],
        v["etat"],
        a["effets"],
        c.choisie["occurrence"],
        t["offre"],
        len(t["histoires"]),
        sum(map(len, t["histoires"].values())),
        len(c.vie["journal_recu"]),
    )
    return t


def web(f, t):
    proc = subprocess.Popen(
        [
            sys.executable,
            "-u",
            "-m",
            "vaisseau",
            "--client",
            "web",
            "--sans-navigateur",
            "--port",
            "0",
            "--partie",
            str(f),
        ],
        stdout=subprocess.PIPE,
        text=True,
    )
    try:
        url = re.search("http://127[.]0[.]0[.]1:[0-9]+/", proc.stdout.readline()).group(0)

        def req(a=None):
            u = (
                url + "etat"
                if a is None
                else Request(
                    url + "commande",
                    json.dumps({"fenetre": "relais-s7", **a}).encode(),
                    {"Content-Type": "application/json"},
                )
            )
            with urlopen(u, timeout=120) as r:
                e = json.load(r)
            assert not e["refus"], e["refus"]
            return e

        e = req()
        initial = empreinte(e)
        diff = [k for k in t if initial[k] != t[k]]
        assert not diff, diff
        for action in [
            {"type": "carte", "ouvrir": True},
            {"type": "alentours", "ouvrir": True},
            {"type": "archives", "action": "lire", "capitaine": t["capitaine"]},
            {"type": "ligne", "ligne": "monde"},
        ]:
            e = req(action)
            if action["type"] == "archives":
                assert e["archives"]
            if action["type"] == "ligne":
                assert e["console"]
            vue = empreinte(e)
            assert all(vue[k] == t[k] for k in t if k != "journal"), action
        print(
            "Reprise Web et quatre consultations", e["instant"], list(e["rapports_bord"]), e["lieu"], t["offre"]
        )
    finally:
        if proc.poll() is None:
            proc.send_signal(signal.SIGINT)
        proc.wait(timeout=45)


if __name__ == "__main__":
    f = Path(sys.argv[1])
    brut = f.read_bytes()
    d = json.loads(brut)
    decompacter(d["societe"])
    t = hybride(f, d)
    assert f.read_bytes() == brut
    web(f, t)
    assert f.read_bytes() == brut
    print("Fichier inchangé", len(brut), "octets")
