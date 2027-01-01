"""Contrôle du temps sur l'arbre B.2 après refus du commandement. Ne force aucune capacité."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory

from chantier import commandement as COM

from navigation import Jeu, etat, preparer


def parcours(k):
    c = preparer(k)
    j = Jeu(carriere=c)
    m = c.choisie
    cl = m["client"]
    r = {
        "type": k,
        "graine": c.graine,
        "modele": c.modele,
        "de": c.lieu,
        "vers": m["vers"],
        "attendu": c.trajet(m),
        "pas": [],
        "reprises": [],
        "choix": [],
    }

    def publier():
        Path("attente-" + k + ".json").write_text(json.dumps(r, ensure_ascii=False, indent=1), encoding="utf-8")

    def agir(**d):
        e = j.agir(d)
        assert not e["refus"], e["refus"]
        return e

    with TemporaryDirectory() as td:

        def reprendre():
            nonlocal j
            a = j.etat()
            f = Path(td) / ("partie-" + str(len(r["reprises"])) + ".json")
            avant = etat(j.c, cl)
            agir(type="sauver", fichier=str(f))
            b = Jeu(f)
            e = b.etat()
            assert all(
                a.get(key) == e.get(key)
                for key in ("decision", "instant", "en_route", "lieu", "commandement_disponible")
            )
            assert etat(b.c, cl) == avant and b.c.journal == j.c.journal
            assert b.c.mission == json.loads(json.dumps(j.c.mission))
            j = b
            r["reprises"].append(e["instant"])
            return e

        def avancer(n):
            instant = j.etat()["instant"]
            e = agir(type="temps", secondes=n)
            a = e["avance"]
            assert a["jouees"] > 0 and a["jouees"] + a["restantes"] == n and e["instant"] == instant + a["jouees"]
            r["pas"].append([instant, a["jouees"], a["restantes"], e["commandement_disponible"]])
            publier()
            return e

        reprendre()
        agir(type="ligne", ligne="partir")
        e = reprendre()
        for _ in range(400):
            if not j.c.mission:
                break
            assert not j.b and not j.fil
            if not e.get("decision"):
                assert e["en_route"]
                e = avancer(86400)
                continue
            e = reprendre()
            assert e["decision"]["texte"] == m["etapes"][0]["texte"]
            n = 2 if k == "essai_moteur" else 1
            lib = e["decision"]["choix"][n - 1]["texte"]
            if not e["commandement_disponible"]:
                assert not COM.titulaire_peut_agir(j.c)
                instant = e["instant"]
                avant = json.dumps(j.c.exporter(), sort_keys=True)
                b = j.agir(dict(type="ligne", ligne=str(n)))
                assert "commandement est indisponible" in b["refus"] and b["instant"] == instant
                assert json.dumps(j.c.exporter(), sort_keys=True) == avant
                assert b["decision"] == e["decision"]
                r["refus"] = [instant, b["refus"], lib]
                publier()
                for nsec in [60, 3540, 21600, 61200]:
                    e = avancer(nsec)
                    if e["commandement_disponible"]:
                        break
                e = reprendre()
                r["controle"] = {
                    "instant": e["instant"],
                    "disponible": e["commandement_disponible"],
                    "decision_conservee": e.get("decision") == b["decision"],
                    "courriers": j.c.courriers,
                    "effet_choix": any(t == "Choix : " + lib + "." for _, t in j.c.journal),
                }
                publier()
                if not e["commandement_disponible"] or e.get("decision") != b["decision"]:
                    print(k, r["refus"], r["controle"], flush=True)
                    return
            e = agir(type="ligne", ligne=str(n))
            r["choix"].append(lib)
            publier()
        assert not j.c.mission and j.c.lieu == m["vers"] and j.c.courriers == 1
        e = reprendre()
        r["fin"] = etat(j.c, cl)
        r["instant_final"] = e["instant"]
        publier()
        print(k, e["instant"], r["choix"], flush=True)


if __name__ == "__main__":
    import sys

    parcours(sys.argv[1])
