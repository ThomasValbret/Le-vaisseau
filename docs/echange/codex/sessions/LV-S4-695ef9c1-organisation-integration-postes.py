"""S4 · X-D32. Lancer depuis la copie du jeu à qualifier avec PYTHONPATH=$PWD."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile

from chantier import branle_bas as BR, horloge as H, identifiants as IDS
from chantier import infirmerie as INF, objets_bord as OB, organisation as ORG, quarts as Q
from chantier.carriere import Carriere


def initial():
    c = Carriere("parole")
    q = Q.activer(c)
    # Origine du scénario avant l'appel. Ensuite seul Q avance l'heure.
    q["minute"] = 825
    ORG.designation(c, dict(nom="Maud", poste="machines", periode="matin"))
    ORG.designation(c, dict(nom="Idriss", poste="machines", periode="soir"))
    BR.sonner(c)
    while q["minute"] < 839:
        Q.avancer(c)
    assert BR.occupants(c)["machines"] == "Maud"
    assert not BR.attendus(c)
    assert ORG.quart(q["minute"]) == "matin"
    return c


def declencher(c, cas):
    plan = Q.Plan(c)
    gens = c.vie["quarts"]["gens"]
    nom = "Maud"
    cible = BR.occupants(c)["tir"]
    if cas == "relever":
        entrant = next(n for n, a in BR.affectations(c).items() if a[1] == "avaries")
        BR.reaffecter(c, "machines", entrant)
        assert BR.occupants(c)["machines"] == nom
        return nom, entrant
    if cas in ("reparer", "eteindre"):
        place = gens[nom]["case"]
        postes = BR.cases_pupitre(plan, "machines")
        k, t = max(((k, t) for k, t in c.vaisseau.tuiles()
                    if c.vaisseau.dessus(k) is t and k not in postes and t["type"] != "coque"
                    and k in plan.sol and plan.chemin(tuple(place), plan.pres(k), nom)),
                   key=lambda a: (Q.ecart(a[0], place), a[0]))
        if cas == "reparer":
            t["etat"] = Q.remise(t["type"]) - 5
            ordre = dict(quoi=cas, case=k)
        else:
            OB.allumer(c, k, 70)
            ordre = dict(quoi=cas)
        cible = k
    else:
        INF.marquer(c, cible, INF.GRAVE + 1 if cas == "porter" else 4)
        INF.placer(c, plan)
        if cas == "porter":
            assert INF.jours(c, cible) >= INF.GRAVE
            assert gens[cible]["case"] != gens[cible]["soin"]["case"]
        poste = "avaries" if cas == "porter" else "infirmerie"
        nom = next(n for n, a in BR.affectations(c).items() if a[1] == poste)
        ordre = dict(quoi=cas, cible=cible)
    assert BR.intervention(c, nom, ordre)
    Q.ordonner(c, nom, ordre)
    assert gens[nom]["ordre"]["quoi"] == cas, gens[nom]["ordre"]
    return nom, cible


def controler(c, cas, nom, cible):
    q = c.vie["quarts"]
    g = q["gens"][nom]
    affectation = BR.affectations(c)[nom]
    ident = IDS.personne(c, nom)
    assert q["minute"] == 839
    if cas == "relever":
        for i in range(25):
            assert BR.etat(c) and BR.protege(c, nom)
            entrant = q["gens"][cible]
            o = entrant["ordre"] or {}
            if o.get("pupitre") == "machines" and o["arrive"]:
                assert i and ORG.quart(q["minute"]) == "soir"
                assert BR.occupants(c)["machines"] == cible
                assert tuple(entrant["case"]) in BR.cases_pupitre(Q.Plan(c), "machines")
                assert BR.affectations(c)[nom][1] == "avaries"
                return [cas, ident, i, H.instant(c), entrant["case"], BR.occupants(c)]
            assert BR.occupants(c)["machines"] == nom
            assert BR.affectations(c)[nom][0] == "machines"
            Q.avancer(c)
        raise AssertionError("Relève sans arrivée")
    assert g["ordre"].get("intervention") and g["ordre"]["quoi"] == cas
    assert g["file"][0]["poste"] == affectation[1]
    assert not g["file"][0]["arrive"]
    depart = H.instant(c)
    for i in range(101):
        assert BR.etat(c) and BR.protege(c, nom)
        assert IDS.personne(c, nom) == ident
        assert BR.affectations(c)[nom] == affectation
        assert BR.affectations(c)["Maud"][0] == "machines"
        assert BR.protege(c, c.capitaine["nom"])
        assert H.instant(c) == depart + i * 60
        o = g["ordre"] or {}
        if i:
            assert ORG.quart(q["minute"]) == "soir"
        if o.get("quoi") == "poste" and o["arrive"]:
            assert i and o["poste"] == affectation[1]
            assert g["case"] == list(o["case"])
            if affectation[0]:
                assert BR.occupants(c).get(affectation[0]) == nom
            break
        assert nom not in BR.occupants(c).values()
        if affectation[0]:
            assert affectation[0] not in BR.occupants(c)
        Q.avancer(c)
    else:
        raise AssertionError((cas, g["ordre"], g["fait"]))
    if cas == "reparer":
        t = c.vaisseau.dessus(tuple(cible))
        assert t["etat"] >= Q.remise(t["type"])
    elif cas == "eteindre":
        assert not OB.etat(c)["feux"]
    elif cas == "porter":
        patient = q["gens"][cible]
        assert patient["case"] == patient["soin"]["case"]
    elif cas == "soigner":
        assert q["gens"][cible]["soin"]["jour"] == c.jour
    return [cas, ident, i, H.instant(c), g["case"], BR.occupants(c), q["veille_postes"]]


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "reprise":
        donnees, cas, nom, cible = json.loads(Path(sys.argv[2]).read_text(encoding="utf-8"))
        print(json.dumps(controler(Carriere.importer(donnees), cas, nom, cible)))
        return
    base = json.dumps(initial().exporter())
    with tempfile.TemporaryDirectory() as dossier:
        chemin = Path(dossier) / "cas.json"
        for cas in sys.argv[1:] or ("reparer", "eteindre", "porter", "soigner", "relever"):
            c = Carriere.importer(json.loads(base))
            nom, cible = declencher(c, cas)
            chemin.write_text(json.dumps([c.exporter(), cas, nom, cible]), encoding="utf-8")
            direct = controler(c, cas, nom, cible)
            lu = subprocess.check_output([sys.executable, __file__, "reprise", str(chemin)])
            assert json.loads(lu) == direct
            print(cas, "continu et reprise identiques, fin après", direct[2], "min")


if __name__ == "__main__":
    main()
