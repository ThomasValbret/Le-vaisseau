"""Rejeu QA sans mutation du titulaire. Dossier de travail vierge. Les états complets ne sont pas publiés."""

import json, sys, time
from pathlib import Path
from copy import deepcopy
from chantier import sante as sa
from navigation import Jeu, preparer, etat


def diagnostic(j, e):
    c = j.c
    nom = c.capitaine["nom"]
    p = deepcopy(sa.corps(c, nom))
    v = sa._capacites(p)
    ctx = sa._effets_contexte(p)
    obs = dict(
        instant=e["instant"],
        apte=e["commandement_disponible"],
        decision=bool(e.get("decision")),
        etat=sa.signes(c, nom)["etat"],
        conscience=v["conscience"],
        circulation=v["circulation"],
        respiration=v["respiration"],
        contexte={
            cle: round(x, 6) for cle, x in ctx.items() if isinstance(x, (int, float))
        },
        facteurs={
            n: f(p)
            for n, f in [
                ("physio", sa.PH.facteurs),
                ("sommeil", sa.SOM.facteurs),
                ("metabolisme", sa.MET.facteurs),
                ("pharmaco", sa.PK.effets),
            ]
        },
        tronc=sa._fonction_region(p, "tronc_cerebral", connectee=False),
        thalamus=sa._fonction_region(p, "thalamus"),
        lesions=len(p["lesions"]),
        infections=len(p["infections"]),
        absent=nom in c.perso["absents"],
        a_bord=not p.get("hors_bord", False),
        affecte=nom in c.vie["quarts"]["gens"],
        donnees={k: x for k, x in p.items() if isinstance(x, (int, float, bool))},
        effectifs={},
    )
    for n in c.vie["quarts"]["gens"]:
        if sa.corps(c, n):
            statut = sa.signes(c, n)["etat"]
            obs["effectifs"][statut] = obs["effectifs"].get(statut, 0) + 1
    return obs


def essayer(k):
    t = time.monotonic()
    d = Path("local") / k
    d.mkdir(parents=True, exist_ok=True)
    resultat = Path("mesures") / (k + ".json")
    resultat.parent.mkdir(exist_ok=True)

    def publier():
        r["duree"] = round(time.monotonic() - t, 1)
        tmp = resultat.with_suffix(".tmp")
        tmp.write_text(json.dumps(r, ensure_ascii=False, indent=1))
        tmp.replace(resultat)

    def action(**cmd):
        e = j.agir(cmd)
        assert not e["refus"], e["refus"]
        return e

    def reprendre(tag):
        nonlocal j
        f = d / ("partie-" + tag + ".json")
        a = j.etat()
        avant = etat(j.c, cl)
        action(type="sauver", fichier=str(f.absolute()))
        b = Jeu(f)
        e = b.etat()
        assert all(
            e.get(key) == a.get(key)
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
        j = b
        r["reprises"].append([tag, e["instant"]])
        return e

    def avancer(n):
        depart = j.etat()["instant"]
        e = action(type="temps", secondes=n)
        a = e["avance"]
        assert (
            a["jouees"] > 0
            and a["jouees"] + a["restantes"] == n
            and e["instant"] == depart + a["jouees"]
        )
        r["pas"].append([depart, n, a["jouees"], a["restantes"]])
        return e

    c = preparer(k)
    j = Jeu(carriere=c)
    m = c.choisie
    cl = m["client"]
    r = dict(
        type=k,
        titre=m["titre"],
        graine=c.graine,
        modele=c.modele,
        de=c.lieu,
        vers=m["vers"],
        pas=[],
        observations=[],
        reprises=[],
        essais=[],
    )
    reprendre("quai")
    action(type="ligne", ligne="partir")
    e = reprendre("vol")
    for _ in range(400):
        obs = diagnostic(j, e)
        r["observations"].append(obs)
        publier()
        print(
            k,
            e["instant"],
            obs["etat"],
            obs["conscience"],
            obs["effectifs"],
            flush=True,
        )
        if e.get("decision"):
            break
        assert j.c.mission and e["en_route"] and not j.fil and not j.b
        if obs["apte"] and e["instant"] <= 1900000:
            action(type="sauver", fichier=str((d / "partie-avant.json").absolute()))
        e = avancer(86400)
    assert e.get("decision") and e["decision"]["texte"] == m["etapes"][0]["texte"]
    e = reprendre("choix")
    for i, op in enumerate(e["decision"]["choix"], 1):
        j = Jeu(d / "partie-choix.json")
        assert j.etat()["decision"] == e["decision"]
        avant = deepcopy(j.c.exporter())
        y = j.agir(dict(type="ligne", ligne=str(i)))
        ligne = dict(
            i=i,
            texte=op["texte"],
            instant=y["instant"],
            refus=y.get("refus"),
            export_identique=avant == j.c.exporter(),
            decision_identique=y.get("decision") == e["decision"],
        )
        r["essais"].append(ligne)
        publier()
        if y.get("refus"):
            assert (
                ligne["export_identique"]
                and ligne["decision_identique"]
                and e["instant"] == y["instant"]
            )
    j = Jeu(d / "partie-choix.json")
    for n in (60, 3540, 21600, 61200):
        avancer(n)
    b = reprendre("attente")
    r["lendemain"] = dict(
        instant=b["instant"],
        diagnostic=diagnostic(j, b),
        decision_identique=b.get("decision") == e["decision"],
        courriers=j.c.courriers,
        effets=[t for _, t in j.c.journal if t.startswith("Choix : ")],
    )
    publier()
    print(
        k, r["essais"], b["instant"], r["lendemain"]["decision_identique"], flush=True
    )


if __name__ == "__main__":
    essayer(sys.argv[1])
