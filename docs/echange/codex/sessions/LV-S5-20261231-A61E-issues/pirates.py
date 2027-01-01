"""Chercher le dénouement distinct de la destruction de l'adversaire, sans régler son état."""

from blocus import Barre
from issues import Carriere, H, T, coque, depot, etat, json, reprendre
from tactique import objectif, suite, tour


def controle():
    depot("pirates").mkdir(exist_ok=True)
    for i, modele in enumerate(["croiseur", "patrouilleur", "fregate", "croiseur", "fregate", "patrouilleur"]):
        g = next(
            str(n)
            for n in range(50 * i, 50 * i + 50)
            if not H.tirage(str(n), "offre", "Terre", 1, "piraterie", "cadre") % 2
            and H.tirage(str(n), "offre", "Terre", 1, "piraterie", "habitat") % 2
        )
        if (depot("pirates") / f"piraterie-{g}.json").exists():
            continue
        c = Carriere(g)
        c.rang, c.credits = 3, 50000
        coque(c, modele)
        client = next(x for x in T._clients(c, T.TYPES["piraterie"]) if T._genre(c, x) == "onu")
        m = T._offre(c, "piraterie", client, ports=["Lune"])
        assert not T.obstacles(c, m)
        c.choisie = json.loads(json.dumps(m))
        c.partir()
        r = dict(type="piraterie", alt=0, titre=m["titre"], graine=g, modele=modele, cas=[])
        b = reprendre(c)
        assert not b.choix()[0][1]
        choix = objectif(b, "1")
        j = Barre("forcer")
        y = dict(chemin=[1], ordre="forcer", objectif=choix["combat"], avant=etat(b, client))
        b, _ = tour(b, "1", j, j.ecrire)
        y.update(
            commandes=j.commandes,
            suite=choix["suite"],
            effets=choix["effets"],
            refus=sorted(set(x for x in j.textes if x.startswith("Impossible"))),
        )
        assert (
            j.commandes
            and not choix.get("combat")
            and sum(t == "Choix : " + choix["texte"] + "." for _, t in b.journal) == 1
        )
        suite(b, m, r["cas"], y)
        print(g, modele, y["suite"], y["effets"], flush=True)
        (depot("pirates") / f"piraterie-{g}.json").write_text(json.dumps(r, ensure_ascii=False, indent=1))
        if y["effets"].get("confiance_tous") == -40:
            break


if __name__ == "__main__":
    controle()
