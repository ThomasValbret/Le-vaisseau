"""Repartir des clés sans arrivée dans Jeu. Contrats préparés via le générateur avant le premier départ."""

import json, csv, sys, time, traceback, os
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from issues import CV, T, Carriere, F, H, C, O, versions, coque, renforcer, etat
from vaisseau.jeu import Jeu


def chemins_restants():
    r = {}
    with open("couverture.csv", encoding="utf-8-sig", newline="") as f:
        for ligne in list(csv.reader(f, delimiter=";"))[1:]:
            if any("Arrivée" in x for x in ligne[-2:]):
                continue
            k, titre, chemin = ligne[:3]
            a = next(a for key, a, t in versions() if key == k and t["nom"] == titre)
            r.setdefault(f"{k}-{a}", []).append(chemin)
    assert sum(map(len, r.values())) == 160
    return r


def preparer(cle):
    k, alt = cle.split("-")
    t = T.TYPES[k]
    lieu = O.ORGS[t["client"]].lieu if "quete" in t else "Terre"
    for i in [14 if alt == "0" else 11] if k == "assaut" else range(500):
        g = str(i)

        def h(tag):
            return H.tirage(g, "offre", lieu, 1, k, tag)

        cadre = ["vaisseau", "habitat"][h("cadre") % 2]
        if k in CV.AUTRE and (cadre != CV.CADRE[k]) != bool(int(alt)):
            continue
        if k not in CV.AUTRE and cadre == "habitat":
            continue
        if cadre == "vaisseau" and not h("habitat") % 2:
            continue
        if k != "assaut" and (
            h("rare") % t.get("rare", 1) or T.ECARTS[h("niveau") % len(T.ECARTS)] > 0
        ):
            continue
        c = Carriere(g)
        c.rang, c.credits, c.lieu = 3, 50000, lieu
        if "quete" in t:
            c.contacts[t["client"]] = t["contact"]
        clients = T._clients(c, t)
        if not clients:
            continue
        cl = next(
            (x for x in clients if (T._genre(c, x) == "onu") == (k == "assaut")),
            clients[0],
        )
        modele = {
            "convoi": "patrouilleur",
            "blocus": "fregate",
            "evacuation": "patrouilleur",
            "flotte_blanche": "patrouilleur",
            "ligne": "sentinelle",
            "otages": "tharsis",
            "sommet": "hopital",
            "passager": "hopital",
            "pacification": "douanier",
            "piraterie": "fourgon",
        }.get(k, "aviso")
        if k == "assaut":
            modele = "patrouilleur"
        if os.environ.get("S5_SERIE") == "initiale":
            modele = {"ligne-0": "patrouilleur", "pacification-1": "aviso"}.get(
                cle, modele
            )
        if os.environ.get("S5_CABINES") == "1":
            modele = {"passager": "fregate", "sommet": "briseur"}[k]
        v = F.composer(modele)
        if os.environ.get("S5_MONTAGE") == "sanglee":
            from objets import configurations as CF
            from objets.catalogue import sues

            config = CF.moins_chere(["apesanteur", "faible", "poussee"], sues(c.bord))
            assert config == "sanglee"
            for case, x in list(v.tuiles()):
                if (
                    C.TUILES[x["type"]]["couche"] == "equipement"
                    and C.TUILES[x["type"]]["lieu"] == "interieur"
                ):
                    v.placer(
                        case, x["type"], x["materiau"], config, x.get("face", "sol")
                    )
        F.ranger(c, modele, v, "attribue")
        F.embarquer(c, modele)
        if k == "assaut":
            c.recruter("negociation", max(19, F.equipage_minimal(c) - c.personnes()))
        else:
            renforcer(c, F.equipage_minimal(c))
        for p in {
            "sommet": ["securite"],
            "passager": ["securite"],
            "piraterie": ["securite"],
            "otages": ["securite", "transmissions", "renseignement"],
            "vaccins": ["medecin"],
            "enquete": ["hacker"],
            "mediation": ["transmissions"],
        }.get(k, []):
            if p == "hacker":
                while not any(
                    f["specialite"] == "piratage"
                    and f["competence"] >= C.COMPETENCE_OFFICIER
                    for f in c.equipage.values()
                ):
                    if c.places() == 0:
                        c.recrues = 0
                    assert len(c.equipage) < 25
                    c.recruter("piratage")
            renforcer(c, C.POSTES[p]["effectif"])
            nom = next(
                n
                for n, f in c.equipage.items()
                if C.POSTES[p]["specialite"] in (None, f["specialite"])
                and f["competence"] >= C.COMPETENCE_OFFICIER
                and n not in c.postes.values()
            )
            c.nommer(p, nom)
        m = T._offre(c, k, cl, ports=["Lune"])
        assert not T.obstacles(c, m), T.obstacles(c, m)
        assert m["titre"] == next(
            t["nom"] for key, a, t in versions() if key == k and str(a) == alt
        )
        c.choisie = json.loads(json.dumps(m))
        return c
    raise AssertionError(cle)


def sauver(j, f, cl):
    e = j.etat()
    avant = etat(j.c, cl)
    y = j.agir(dict(type="sauver", fichier=str(f.absolute())))
    if y["refus"]:
        raise RuntimeError(y["refus"])
    b = Jeu(f)
    z = b.etat()
    assert all(
        e.get(key) == z.get(key)
        for key in (
            "instant",
            "decision",
            "commandement_disponible",
            "en_route",
            "lieu",
        )
    )
    assert etat(b.c, cl) == avant and b.c.journal == j.c.journal
    assert b.c.mission == json.loads(json.dumps(j.c.mission))
    return b


def avancer(j, trace, n=86400):
    depart = j.etat()["instant"]
    y = j.agir(dict(type="temps", secondes=n))
    if y["refus"]:
        raise RuntimeError(y["refus"])
    a = y["avance"]
    assert a["jouees"] + a["restantes"] == n and y["instant"] == depart + a["jouees"]
    trace.append([depart, n, a["jouees"], a["restantes"], y["commandement_disponible"]])
    if not a["jouees"]:
        raise RuntimeError("Avance nulle")
    return y


def ecrire(f, r):
    tmp = f.with_suffix(".tmp")
    tmp.write_text(json.dumps(r, ensure_ascii=False, indent=1) + "\n")
    tmp.replace(f)


def depart(cle):
    fin = Path("departs") / (cle + ".json")
    if fin.exists() and json.loads(fin.read_text()).get("pret"):
        return
    debut = time.monotonic()
    d = Path("local") / cle
    d.mkdir(exist_ok=True, parents=True)
    r = dict(cle=cle, pas=[], chemins=chemins_restants()[cle])
    try:
        c = preparer(cle)
        m = c.choisie
        cl = m["client"]
        j = Jeu(carriere=c)
        r.update(
            config=os.environ.get("S5_MONTAGE", "catalogue"),
            modele=c.modele,
            graine=c.graine,
            titre=m["titre"],
            vers=m["vers"],
            origine=c.lieu,
            escale=m.get("etape"),
            plan=c.trajet(m),
            client=cl,
            avant=etat(c, cl),
            etapes=[x["texte"] for x in m["etapes"]],
        )
        assert "quarts" in c.vie
        print(cle, c.graine, c.modele, r["plan"], flush=True)
        j = sauver(j, d / "partie-quai.json", cl)
        e = j.agir(dict(type="ligne", ligne="partir"))
        assert (
            not e["refus"]
            and j.c.mission
            and j.c.mission["contenu"]["type"] == m["type"]
        ), e.get("refus")
        j = sauver(j, d / "partie-vol.json", cl)
        r["depart"] = j.etat()["instant"]
        ecrire(fin, r)
        for _ in range(450):
            e = j.etat()
            if e.get("decision"):
                break
            assert j.c.mission and e["en_route"] and not j.fil and not j.b
            avancer(j, r["pas"])
            ecrire(fin, r)
        assert (
            e.get("decision") and e["decision"]["texte"] == m["etapes"][0]["texte"]
        ), str(e.get("decision"))[:140]
        j = sauver(j, d / "partie-choix.json", cl)
        r.update(
            pret=True,
            instant=e["instant"],
            apte=e["commandement_disponible"],
            choix=[x["texte"] for x in e["decision"]["choix"]],
        )
    except Exception:
        r["erreur"] = traceback.format_exc()
    r["duree"] = round(time.monotonic() - debut, 1)
    ecrire(fin, r)
    print(cle, r.get("pret"), r.get("instant"), r.get("erreur", "")[-150:], flush=True)


if __name__ == "__main__":
    Path("departs").mkdir(exist_ok=True)
    todo = [
        cle
        for cle in chemins_restants()
        if not cle.startswith(("noms_de_pallas-", "essai_moteur-"))
    ]
    with ProcessPoolExecutor(int(sys.argv[1])) as pool:
        list(pool.map(depart, sys.argv[2:] or todo))
