"""Reconstitue les relevés de QA (jamais de fichier de carrière) dans un dossier temporaire."""

import sys, json, os, shutil, tempfile
from pathlib import Path
from matrice import exporter


def controler():
    ici = Path(__file__).resolve().parent
    with tempfile.TemporaryDirectory() as td:
        cible = Path(td)
        shutil.copyfile(ici / "couverture.csv", cible / "couverture.csv")
        dossiers = {
            "etapes",
            "departs",
            "arrivees",
            "mesures",
            "vols",
            "options/etapes",
            "options/departs",
            "options/arrivees",
            "options/mesures",
            "interrompus",
            "reseau",
        }
        for f in (ici / "preuves").glob("*.jsonl"):
            for ligne in f.read_text().splitlines():
                entree = json.loads(ligne)
                rel = Path(entree["chemin"])
                assert rel.parent.as_posix() in dossiers and rel.suffix == ".json"
                t = cible / rel
                t.parent.mkdir(exist_ok=True, parents=True)
                assert not t.exists()
                t.write_text(json.dumps(entree["donnees"], ensure_ascii=False))
        cwd = Path.cwd()
        try:
            os.chdir(cible)
            exporter()
            for f in ("matrice.csv", "ecarts.csv", "par-version.csv"):
                if "--ecrire" in sys.argv:
                    shutil.copyfile(f, ici / f)
                assert Path(f).read_bytes() == (ici / f).read_bytes(), f
            for k in ("noms_de_pallas", "essai_moteur"):

                def lire(nom):
                    return json.loads(Path("mesures", nom + k + ".json").read_text())

                a = lire("")
                assert len(a["essais"]) == 3 and all(
                    x["export_identique"] and x["decision_identique"] and x["refus"]
                    for x in a["essais"]
                )
                assert a["lendemain"]["instant"] == a["essais"][0]["instant"] + 86400
                assert (
                    not a["lendemain"]["effets"]
                    and a["lendemain"]["decision_identique"]
                )
                assert all(x[2] + x[3] == x[1] for x in a["pas"])
                for x, y in zip(a["pas"], a["pas"][1:]):
                    assert x[0] + x[2] == y[0]
                b = lire("bascule-")
                assert (
                    not b["ecarts"]
                    and not b["diagnostic"]["apte"]
                    and not b["diagnostic"]["decision"]
                )
                s = lire("sangles-")
                assert (
                    s["reprise"]["instant"] == b["apres"]["instant"]
                    and s["observations"][-1]["apte"]
                )
                for tag in ("choix", "attente"):
                    r = lire("releve-")[tag]
                    assert (
                        r["titulaire_initial"]
                        and r["archive_initiale"]
                        and not r["successeur_propose"]
                    )
                    assert r["etats"] == {"deces": 10} and r["motifs"] == {
                        "anoxie cérébrale prolongée": 10
                    }
                assert len(lire("table-")["cas"]) == 4
            print(
                "Les trois tableaux sont identiques aux relevés. Les contrôles des deux vols concordent."
            )
        finally:
            os.chdir(cwd)


if __name__ == "__main__":
    controler()
