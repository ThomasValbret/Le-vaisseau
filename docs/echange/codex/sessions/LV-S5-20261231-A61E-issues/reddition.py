"""Chercher une reddition négociée sur un autre départ. Aucune fin de combat imposée."""

import json

from vaisseau.approche import Pourparlers

from issues import CV, Carriere, F, H, T, depot, etat, reprendre
from tactique import Lecture, tour


def chercher(a):
    titre = CV.version("assaut", T.TYPES["assaut"], "vaisseau" if a else "habitat")["nom"]
    for i in [3, 11] + [j for j in range(90) if j not in (3, 11)]:
        g = str(i)
        h = lambda tag: H.tirage(g, "offre", "Terre", 1, "assaut", tag)
        if bool(h("cadre") % 2) == bool(a) or (a and not h("habitat") % 2):
            continue
        c = Carriere(g)
        c.rang, c.credits = 3, 50000
        cl = next((x for x in T._clients(c, T.TYPES["assaut"]) if T._genre(c, x) == "onu"), None)
        assert cl
        f = "patrouilleur"
        F.ranger(c, f, F.composer(f), "attribue")
        F.embarquer(c, f)
        c.recruter("negociation", max(19, F.equipage_minimal(c) - c.personnes()))
        m = T._offre(c, "assaut", cl, ports=["Lune"])
        assert m["titre"] == titre and not T.obstacles(c, m)
        force = m["etapes"][0]["force"]
        jour = c.jour + c.trajet(m) // 2
        for arg in ("prouver", "promettre", "menacer"):
            p = Pourparlers(c.exporter(), force, f"{c.graine}|{jour}")
            for _ in range(3):
                if not p.fin:
                    p.dire(arg)
            print(a, g, arg, force, p.fin, p.refus, flush=True)
            if p.fin == "rendue":
                b = reprendre(c)
                b.choisie = json.loads(json.dumps(m))
                b.partir()
                assert b.etape()["texte"] == m["etapes"][0]["texte"]
                l = Lecture(arg)
                debut = etat(b, cl)
                b, _ = tour(b, "2", l, l.ecrire)
                if not b.mission or b.etape()["texte"] != m["etapes"][1]["texte"]:
                    continue
                assert l.scenes[0].fin == "rendue" and b.mission["assaut"] == "rendue"
                r = dict(type="assaut", alt=a, titre=titre, graine=g, modele=f, cas=[])
                for n, (choix, obs) in enumerate(b.choix(), 1):
                    assert not obs and not choix.get("combat")
                    d = reprendre(b)
                    d.choisir(n)
                    annexes = []
                    while d.mission:
                        assert len(annexes) < 6
                        ix = next(i for i, (x, ob) in enumerate(d.choix(), 1) if not ob and not x.get("combat"))
                        annexes.append(d.choix()[ix - 1][0]["texte"])
                        d.choisir(ix)
                    fin = etat(d, cl)
                    for _ in range(2):
                        v = reprendre(d)
                        assert (
                            v.journal == d.journal
                            and fin == etat(v, cl)
                            and not v.mission
                            and v.courriers == 1
                            and v.lieu == m["vers"]
                        )
                        d = v
                    arrivee = [t for _, t in d.journal if t.startswith("Arrivée :")]
                    assert (
                        len(arrivee) == 1 and sum(t == "Choix : " + choix["texte"] + "." for _, t in d.journal) == 1
                    )
                    r["cas"].append(
                        dict(
                            chemin=[2, n],
                            avant=debut,
                            ordre=arg,
                            commandes=l.commandes,
                            scenes=[["Pourparlers", "rendue"]],
                            suite=choix["suite"],
                            effets=choix["effets"],
                            fin=fin,
                            arrivee=arrivee,
                            reprises=2,
                            annexes=annexes,
                        )
                    )
                (depot("accord") / f"assaut-{a}.json").write_text(json.dumps(r, ensure_ascii=False, indent=1))
                print("Branches", titre, g, [(z["chemin"], z["arrivee"]) for z in r["cas"]], flush=True)
                return
    raise AssertionError("Aucune reddition observée")


if __name__ == "__main__":
    depot("accord").mkdir(exist_ok=True)
    for n in (1, 0):
        if not (depot("accord") / f"assaut-{n}.json").exists():
            chercher(n)
