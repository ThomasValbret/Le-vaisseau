"""Diagnostic de conséquences. Une alerte signale une observation à revoir, sans imposer de la reproduire."""

from chantier import communications as CO

from issues import cible, depot, json, reprendre
from tactique import Lecture, objectif, tour


def detenus(c):
    return json.loads(json.dumps(CO.F.etat(c)["detenus"]))


def controler():
    c = cible("piraterie", 0, {})
    c.partir()
    r = {"modele": c.modele, "graine": c.graine, "titre": c.mission["contenu"]["titre"], "cas": []}
    for ordre in ["fin", "repli"]:
        b = reprendre(c)
        choix = objectif(b, "1")
        j = Lecture(ordre)
        initial = detenus(b)
        position = len(b.journal)
        b, _ = tour(b, "1", j, j.ecrire)
        assert not b.mission and b.courriers == 1
        final = detenus(b)
        suite = choix["suite"]
        x = dict(
            ordre=ordre,
            commandes=j.commandes,
            suite=suite,
            manque=choix["effets"]["manque"],
            scenes=[type(z).__name__ for z in j.scenes],
            avant=len(initial),
            apres=len(final),
            journal=b.journal[position:],
            alerte=bool(len(final) > len(initial) and "échappe" in suite),
        )
        for _ in range(2):
            h = reprendre(b)
            assert detenus(h) == final and h.journal == b.journal and not h.mission
            b = h
        x["reprises"] = 2
        print(c.graine, ordre, x["avant"], x["apres"], suite, x["alerte"], flush=True)
        r["cas"].append(x)
    (depot("combat").parent / "causalite.json").write_text(json.dumps(r, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    controler()
