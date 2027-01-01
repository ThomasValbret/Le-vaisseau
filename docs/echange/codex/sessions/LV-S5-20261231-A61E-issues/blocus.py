"""Chercher des passages réussis avec des coques équipées avant le départ."""

from issues import Carriere, H, T, coque, depot, etat, json, reprendre
from tactique import Lecture, objectif, suite, tour


class Barre(Lecture):
    def __init__(self, ordre):
        super().__init__(ordre)
        initial = ["bouclier oui", "radiateurs sortis", "drones interception", "antimissiles 8", "leurres 1"]
        self.liste = (
            initial
            + (
                {
                    "signaler": ["missiles 0", "laser non"],
                    "riposter": ["missiles 8", "laser oui"],
                    "forcer": ["missiles 8", "laser oui", "drones attaque"],
                }[ordre]
            )
            + ["fin"]
        )

    def __call__(self, *args):
        if self.scenes and not self.en_vol:
            return super().__call__(*args)
        assert len(self.commandes) < 140
        t = self.liste[len(self.commandes) % len(self.liste)]
        self.commandes.append(t)
        return t


def controle():
    depot("blocus").mkdir(exist_ok=True)
    vus = set()
    for i, modele in enumerate(["croiseur", "briseur", "croiseur", "porte_drones"]):
        g = next(
            str(n)
            for n in range(50 * i, 50 * i + 50)
            if not H.tirage(str(n), "offre", "Terre", 1, "blocus", "cadre") % 2
            and H.tirage(str(n), "offre", "Terre", 1, "blocus", "habitat") % 2
        )
        c = Carriere(g)
        c.rang, c.credits = 3, 50000
        coque(c, modele)
        client = next(x for x in T._clients(c, T.TYPES["blocus"]) if T._genre(c, x) == "onu")
        m = T._offre(c, "blocus", client, ports=["Lune"])
        assert not T.obstacles(c, m)
        c.choisie = json.loads(json.dumps(m))
        c.partir()
        r = dict(type="blocus", alt=1, titre=m["titre"], graine=g, modele=modele, cas=[])
        for num, ordre in [(1, "signaler"), (1, "riposter"), (2, "forcer")]:
            if ordre in vus:
                continue
            b = reprendre(c)
            if b.choix()[num - 1][1]:
                print(g, modele, ordre, b.choix()[num - 1][1], flush=True)
                continue
            choix = objectif(b, str(num))
            j = Barre(ordre)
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
            if y["effets"]["manque"] == (0.3 if ordre == "riposter" else 0):
                vus.add(ordre)
            print(g, modele, ordre, y["suite"], flush=True)
        (depot("blocus") / f"blocus-{g}.json").write_text(json.dumps(r, ensure_ascii=False, indent=1))
        if len(vus) == 3:
            break


if __name__ == "__main__":
    controle()
