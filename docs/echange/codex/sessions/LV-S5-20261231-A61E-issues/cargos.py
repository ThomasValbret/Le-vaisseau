"""Rechercher les nombres de cargos perdus qui manquent encore aux deux tactiques."""

from issues import Carriere, H, T, coque, depot, etat, json, reprendre
from manoeuvres import Pilotage
from tactique import Lecture, objectif, suite, tour


def controle():
    depot("cargos").mkdir(exist_ok=True)
    demandes = {1: {0.4, 0.6}, 2: {0.8}}
    graines = [
        str(i)
        for i in range(20, 500)
        if not H.tirage(str(i), "offre", "Terre", 1, "convoi", "cadre") % 2
        and H.tirage(str(i), "offre", "Terre", 1, "convoi", "habitat") % 2
    ]
    for g in graines[:10]:
        if not any(demandes.values()):
            break
        c = Carriere(g)
        c.rang, c.credits = 3, 50000
        coque(c, "fregate")
        client = next(x for x in T._clients(c, T.TYPES["convoi"]) if T._genre(c, x) != "onu")
        m = T._offre(c, "convoi", client, ports=["Lune"])
        if T.obstacles(c, m):
            continue
        c.choisie = json.loads(json.dumps(m))
        c.partir()
        r = dict(type="convoi", alt=0, titre=m["titre"], graine=g, modele=c.modele, cas=[])
        for num, ordres in [(1, ["fin", "sans-tir", "salve-huit"]), (2, ["fin"])]:
            for ordre in ordres:
                if not demandes[num]:
                    break
                b = reprendre(c)
                assert not b.choix()[num - 1][1]
                choix = objectif(b, str(num))
                j = Pilotage(ordre) if ordre != "fin" else Lecture("fin")
                y = dict(chemin=[num], ordre=ordre, objectif=choix["combat"], avant=etat(b, client))
                b, _ = tour(b, str(num), j, j.ecrire)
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
                print(g, num, ordre, y["suite"], flush=True)
                if not choix["suite"].startswith("Sans vous"):
                    demandes[num].discard(choix["effets"]["manque"])
        (depot("cargos") / f"convoi-{g}.json").write_text(json.dumps(r, ensure_ascii=False, indent=1))
    print("Non observé", demandes)


if __name__ == "__main__":
    controle()
