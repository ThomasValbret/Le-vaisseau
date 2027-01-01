"""Entrées scriptées du banc au jour. Les conclusions appartiennent aux solveurs du jeu."""

from vaisseau.approche import Approche, Pourparlers
from vaisseau.assaut import Assaut
from vaisseau.campagne import objectif, tour

from issues import (
    ProcessPoolExecutor,
    cible,
    depot,
    etat,
    json,
    reprendre,
    sys,
    table,
    time,
    traceback,
    versions,
)


class Lecture:
    def __init__(self, ordre):
        self.ordre = ordre
        self.scenes = []
        self.commandes = []
        self.en_vol = False
        self.textes = []

    def ecrire(self, t):
        self.textes.append(t)
        if t.startswith("COMBAT."):
            self.en_vol = True
        if "AU RETOUR" in t:
            self.en_vol = False

    def scene(self, s):
        self.scenes.append(s)

    def __call__(self, *args):
        assert len(self.commandes) < 140, "boucle de commande"
        s = self.scenes[-1] if self.scenes else None
        if self.en_vol or s is None:
            action = "rendre" if self.ordre == "repli" else "fin"
        elif isinstance(s, Pourparlers):
            action = "rompre" if self.ordre == "repli" else self.ordre
        elif isinstance(s, Approche):
            action = "renoncer" if self.ordre == "repli" else ("avancer" if s.palier > 1 else "amarrer")
        elif isinstance(s, Assaut):
            action = "replier" if self.ordre == "repli" else ("repondre 2" if s.question else "fin")
        else:
            raise AssertionError(type(s))
        self.commandes.append(action)
        return action


def suite(c, m, r, y):
    if not c.mission:
        assert c.courriers == 1 and not c.choisie and c.lieu == m["vers"]
        y["fin"] = etat(c, m["client"])
        y["arrivee"] = [z for _, z in c.journal if z.startswith("Arrivée :")]
        assert len(y["arrivee"]) == 1
        for _ in range(2):
            c2 = reprendre(c)
            assert (
                not c2.mission and not c2.choisie and y["fin"] == etat(c2, m["client"]) and c.journal == c2.journal
            )
            c = c2
        y["reprises"] = 2
        r.append(y)
        return
    assert len(y["chemin"]) < 9
    for i, (option, obs) in enumerate(c.choix(), 1):
        if obs or option.get("combat"):
            continue
        suivant = reprendre(c)
        suivant.choisir(i)
        suite(suivant, m, r, {**y, "chemin": y["chemin"] + [i]})


def parcourir(c, m, r, numeros):
    assert c.etape()["texte"] == m["etapes"][len(numeros)]["texte"]
    for i, (op, obs) in enumerate(c.choix(), 1):
        if obs:
            continue
        chemin = numeros + [i]
        if not op.get("combat"):
            if len(chemin) < len(m["etapes"]):
                b = reprendre(c)
                b.choisir(i)
                parcourir(b, m, r, chemin)
            continue
        for ordre in ["repli", "promettre", "prouver", "menacer"] if op["combat"] == "assaut" else ["repli", "fin"]:
            y = dict(chemin=chemin, ordre=ordre, objectif=op["combat"])
            try:
                b = reprendre(c)
                choix = objectif(b, str(i))
                j = Lecture(ordre)
                indice = len(b.journal)
                y["avant"] = etat(b, m["client"])
                b, _ = tour(b, str(i), j, j.ecrire)
                y.update(
                    commandes=j.commandes,
                    scenes=[[type(s).__name__, s.fin] for s in j.scenes],
                    suite=choix["suite"],
                    effets=choix["effets"],
                    journal=b.journal[indice:],
                    bilan=[
                        x[-420:] for x in j.textes if "CE QUI RESTE" in x or "AU RETOUR" in x or "Impossible :" in x
                    ],
                )
                assert (
                    j.commandes
                    and not choix.get("combat")
                    and sum(t == "Choix : " + choix["texte"] + "." for _, t in b.journal) == 1
                )
                suite(b, m, r["cas"], y)
            except Exception:
                y["erreur"] = traceback.format_exc()
                r["cas"].append(y)


def tester(job):
    k, a = job
    debut = time.monotonic()
    f = depot("combat") / f"{k}-{a}.json"
    if f.exists():
        return
    r = dict(type=k, alt=a, cas=[])
    try:
        c = cible(k, a, r)
        m = c.choisie
        r.update(titre=m["titre"], graine=c.graine, modele=c.modele)
        c = reprendre(c)
        c.partir()
        parcourir(c, m, r, [])
        assert r["cas"]
    except Exception:
        r["erreur"] = traceback.format_exc()
    r["secondes"] = round(time.monotonic() - debut, 1)
    f.write_text(json.dumps(r, ensure_ascii=False, indent=1))
    print(
        k,
        a,
        r["secondes"],
        len(r["cas"]),
        [x["erreur"][-100:] for x in [r, *r["cas"]] if "erreur" in x][:1],
        flush=True,
    )


if __name__ == "__main__":
    depot("combat").mkdir(exist_ok=True)
    jobs = [(k, a) for k, a, t in versions() if any(x.get("combat") for q in table(t) for x in q)]
    with ProcessPoolExecutor(int(sys.argv[1])) as pool:
        list(pool.map(tester, jobs))
