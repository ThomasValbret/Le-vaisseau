"""Procédures tactiques complémentaires au jour. Les résultats proviennent du jeu."""

import sys

from issues import (
    Carriere,
    T,
    cible,
    coque,
    depot,
    etat,
    json,
    reprendre,
    traceback,
)
from tactique import Lecture, objectif, suite, tour

exercice = "patrouille" if "--onu" in sys.argv else "renforts" if "--huit" in sys.argv else "manoeuvres"


class Pilotage(Lecture):
    def __init__(self, ordre):
        super().__init__(ordre)
        self.lignes = {
            "sans-tir": ["missiles 0", "drones interception", "laser non", "antimissiles 4", "leurres 1", "fin"],
            "sommation": ["missiles 8", "drones eclairage", "laser oui", "antimissiles 5", "appeler", "fin"],
            "salve-huit": ["missiles 8", "laser oui", "antimissiles 4", "drones attaque", "fin"],
            "ecran": ["missiles 6", "antimissiles 6", "leurres 1", "laser oui", "drones interception", "fin"],
            "conseil": ["ia", "appeler", "fin"],
            "salve": ["ia", "missiles 12", "drones attaque", "appeler", "fin"],
            "protection": ["ia", "drones interception", "laser non", "missiles 0", "antimissiles 8", "fin"],
            "attaque": ["ia", "missiles 16", "drones attaque", "fin"],
        }[ordre]

    def __call__(self, *args):
        assert len(self.commandes) < 140
        if self.scenes and not self.en_vol:
            return super().__call__(*args)
        action = self.lignes[len(self.commandes) % len(self.lignes)]
        self.commandes.append(action)
        return action


def lancer(k, a):
    c = cible(k, a, {})
    if exercice == "patrouille":
        c = Carriere(c.graine)
        c.rang, c.credits = 3, 50000
        coque(c, "patrouilleur")
        client = next(x for x in T._clients(c, T.TYPES[k]) if T._genre(c, x) == "onu")
        m = T._offre(c, k, client, ports=["Lune"])
        assert not T.obstacles(c, m)
        c.choisie = json.loads(json.dumps(m))
    m = c.choisie
    f = depot(exercice) / f"{k}-{a}.json"
    if f.exists():
        return
    r = dict(type=k, alt=a, titre=m["titre"], graine=c.graine, modele=c.modele, cas=[])
    c.partir()
    for i, (op, bloc) in enumerate(c.choix(), 1):
        if not op.get("combat") or bloc:
            continue
        for ordre in (
            ("sans-tir", "sommation", "salve-huit", "ecran")
            if exercice in ("renforts", "patrouille")
            else ("conseil", "salve", "protection", "attaque")
        ):
            y = dict(chemin=[i], ordre=ordre, objectif=op["combat"])
            try:
                b = reprendre(c)
                choix = objectif(b, str(i))
                j = Pilotage(ordre)
                y["avant"] = etat(b, m["client"])
                b, _ = tour(b, str(i), j, j.ecrire)
                y.update(
                    commandes=j.commandes,
                    scenes=[[type(s).__name__, s.fin] for s in j.scenes],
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
            except Exception:
                y["erreur"] = traceback.format_exc()
                r["cas"].append(y)
            print(k, i, ordre, y.get("suite", "")[:42], y.get("erreur", "")[-120:], flush=True)
    f.write_text(json.dumps(r, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    depot(exercice).mkdir(exist_ok=True)
    for k, a in (
        [("blocus", 1), ("piraterie", 0)]
        if exercice == "patrouille"
        else [("piraterie", 0), ("convoi", 0), ("blocus", 1)]
    ):
        lancer(k, a)
