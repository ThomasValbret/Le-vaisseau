"""Cartographie d'issues sur Carriere au jour. Ce banc ne qualifie ni la navigation en quarts ni une victoire tactique.
En mode port, on accepte une offre produite au port. En mode cible, on fixe un type, un cadre et une destination
dans le générateur réel. Les ajustements d'effectif et de grade précèdent la mission, jamais le choix.
Les embranchements de combat sont conservés comme dépendances, jamais remplacés par un choc forfaitaire."""

import itertools
import json
import sys
import time
import traceback
from concurrent.futures import ProcessPoolExecutor
from copy import deepcopy
from pathlib import Path

from chantier import contenu as C
from chantier import conversions as CV
from chantier import flotte as F
from chantier import histoire as H
from chantier import travaux as T
from chantier.carriere import Carriere
from societe import catalogue as O
from vaisseau.campagne import objectif

racine = Path(__file__).parent


def depot(mode):
    return racine / ("resultats-" + mode)


def versions():
    for k, t in T.TYPES.items():
        yield k, 0, t
        if k in CV.AUTRE:
            yield k, 1, CV.version(k, t, "habitat" if CV.CADRE[k] == "vaisseau" else "vaisseau")


def table(t):
    return [t["choix"], *(l for _, l in t.get("suites", ()))]


def chemins(t):
    return list(itertools.product(*[range(1, len(q) + 1) for q in table(t)]))


def reprendre(c):
    return Carriere.importer(json.loads(json.dumps(c.exporter())))


def etat(c, cl):
    return dict(
        jour=c.jour,
        lieu=c.lieu,
        credits=c.credits,
        dette=c.dette,
        service=c.service,
        acte=c.acte,
        courriers=c.courriers,
        contact=T.contact(c, cl),
        relations=c.relations.copy(),
        echelon=c.echelon,
        eclats=c.eclats,
        confiance={n: p["confiance"] for n, p in c.equipage.items()},
        quetes=list(c.quetes),
        drapeaux=list(c.drapeaux),
        flotte=[[q["modele"], q["lieu"], q["coque_bord"]] for q in c.quais],
        coque=sum(1000 - t["etat"] for _, t in c.vaisseau.tuiles()),
        journal=len(c.journal),
    )


def coque(c, m):
    F.ranger(c, m, F.composer(m), "attribue")
    F.embarquer(c, m)
    renforcer(c, F.equipage_minimal(c))


def renforcer(c, n):
    while c.personnes() < n:
        if c.places() == 0:
            c.recrues = 0
        assert c.places()
        c.recruter("machines", min(c.places(), n - c.personnes()))


def port(k, r):
    s = next(x for x in json.loads((racine / "situations.json").read_text()) if k in x["attendu"])
    c = Carriere(s["germe"])
    c.rang, c.lieu = s["rang"], s["lieu"]
    if s["source"] == "types":
        for t in T.TYPES.values():
            if "quete" in t:
                c.contacts[t["client"]] = t["contact"]
    elif s["contact"]:
        c.contacts = {o: -15 for o in O.au(c.societe, c.lieu) if o != s["contact"]}
        if s["source"] == "cibles":
            c.contacts[s["contact"]] = -14
    if k in ["sommet", "ligne"]:
        c.credits = 50000
        coque(c, "casques" if k == "sommet" else "fregate")
    n = next(n for n, m in enumerate(c.offres(), 1) if m.get("type") == k)
    r.update(situation=s["n"], numero=n)
    c.accepter(n)
    return c


def equipe(c, k):
    requis = {
        "otages": "tharsis",
        "assaut": "fregate",
        "convoi": "fregate",
        "evacuation": "patrouilleur",
        "piraterie": "fregate",
        "blocus": "fregate",
        "ligne": "fregate",
        "sommet": "casques",
        "flotte_blanche": "patrouilleur",
        "passager": "casques",
        "pacification": "douanier",
        "enquete": "aviso",
    }
    if k in requis:
        coque(c, requis[k])
    postes = {
        "otages": ["securite", "transmissions", "renseignement"],
        "vaccins": ["medecin"],
        "sommet": ["securite"],
        "passager": ["securite"],
        "enquete": ["hacker"],
        "mediation": ["transmissions"],
        "piraterie": ["securite"],
    }
    for p in postes.get(k, []):
        if p == "hacker":
            while not any(
                f["specialite"] == "piratage" and f["competence"] >= C.COMPETENCE_OFFICIER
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


def cible(k, alt, r):
    t = T.TYPES[k]
    lieu = O.ORGS[t["client"]].lieu if "quete" in t else "Terre"
    for i in range(500):
        g = str(i)
        h = lambda tag: H.tirage(g, "offre", lieu, 1, k, tag)
        cadre = ["vaisseau", "habitat"][h("cadre") % 2]
        if (k in CV.AUTRE and (cadre != CV.CADRE[k]) != bool(alt)) or ("rare" in t and h("rare") % t["rare"]):
            continue
        if cadre == "vaisseau" and not h("habitat") % 2:
            continue
        if T.ECARTS[h("niveau") % len(T.ECARTS)] > 0:
            continue
        c = Carriere(g)
        c.lieu = lieu
        c.rang = 3
        c.credits = 50000
        if "quete" in t:
            c.contacts[t["client"]] = t["contact"]
        clients = T._clients(c, t)
        if not clients:
            continue
        equipe(c, k)
        cl = next((x for x in clients if T._genre(c, x) != "onu"), clients[0])
        m = T._offre(c, k, cl, ports=["Mars" if k == "noms_de_pallas" else "Lune"])
        assert not T.obstacles(c, m), T.obstacles(c, m)
        c.choisie = json.loads(json.dumps(m))
        return c
    raise RuntimeError(k)


def branches(c, m, r, chemin=(), notes=(), a_cote=0):
    k = m["type"]
    if not c.mission:
        fin = etat(c, m["client"])
        x = dict(
            choix=chemin, actions=notes, fin=fin, arrivees=[z for _, z in c.journal if z.startswith("Arrivée :")]
        )
        r["cas"].append(x)
        assert not c.choisie and c.courriers == 1 and not c.acte and c.lieu == m["vers"] and len(x["arrivees"]) == 1
        assert len(chemin) == len(m["etapes"]), chemin
        for a in notes:
            assert sum(t == "Choix : " + a["texte"] + "." for _, t in c.journal) == 1
            g = a["effets"]
            if "drapeau" in g:
                assert c.drapeaux.count(g["drapeau"]) == 1
            if g.get("epave") or g.get("prise"):
                assert len(c.quais) == len(r["debut"]["flotte"]) + 1
        if "quete" in T.TYPES[k]:
            assert c.quetes.count(T.TYPES[k]["quete"]) == 1 and not T._clients(c, T.TYPES[k])
        for _ in range(2):
            c2 = reprendre(c)
            assert not c2.mission and not c2.choisie and fin == etat(c2, m["client"]) and c.journal == c2.journal
            c = c2
        x.update(etat="arrivée", reprises=2)
        return
    assert a_cote < 10
    e = c.etape()
    attendu = len(chemin) < len(m["etapes"]) and e["texte"] == m["etapes"][len(chemin)]["texte"]
    if not attendu:
        i = next(i for i, (a, obs) in enumerate(c.choix(), 1) if not obs and not a.get("combat"))
        t = c.choix()[i - 1][0]["texte"]
        r.setdefault("annexes", []).append(t)
        c.choisir(i)
        return branches(c, m, r, chemin, notes, a_cote + 1)
    for i, (a, obs) in enumerate(c.choix(), 1):
        p = chemin + (i,)
        dest = notes + (dict(texte=a["texte"], effets=a["effets"]),)
        try:
            b = reprendre(c)
            assert b.etape()["texte"] == e["texte"] and b.choix()[i - 1][0]["texte"] == a["texte"]
            if obs:
                from chantier.vaisseau import Interdit

                avant = etat(b, m["client"])
                try:
                    b.choisir(i)
                except Interdit:
                    pass
                else:
                    raise AssertionError("obstacle non opposé")
                assert avant == etat(b, m["client"])
                r["cas"].append(dict(choix=p, actions=dest, etat="refus", motif=obs))
                continue
            if a.get("combat"):
                assert objectif(b, str(i))["combat"] == a["combat"]
                r["cas"].append(dict(choix=p, actions=dest, etat="combat", motif=a["combat"]))
                continue
            dest[-1]["avant"] = etat(b, m["client"])
            dest[-1]["retour"] = b.choisir(i)
            dest[-1]["apres"] = etat(b, m["client"])
            branches(b, m, r, p, dest, a_cote)
        except Exception:
            r["cas"].append(dict(choix=p, etat="erreur", motif=traceback.format_exc()))


def executer(arg):
    mode, k, a = arg
    fichier = depot(mode) / f"{k}-{a}.json"
    if fichier.exists():
        return
    r = dict(type=k, alt=a, mode=mode, cas=[])
    t = time.monotonic()
    try:
        c = port(k, r) if mode == "port" else cible(k, a, r)
        assert "quarts" not in c.vie
        m = deepcopy(c.choisie)
        assert m["type"] == k
        r.update(
            graine=c.graine,
            modele=c.modele,
            effectif=c.personnes(),
            postes=c.postes.copy(),
            client=m["client"],
            titre=m["titre"],
            vers=m["vers"],
            indemnite=m["indemnite"],
            debut=etat(c, m["client"]),
            duree=c.trajet(m),
        )
        c = reprendre(c)
        assert c.choisie == m
        c.partir()
        assert c.mission["contenu"]["type"] == k and "quarts" not in c.vie
        branches(c, m, r)
    except Exception:
        r["erreur"] = traceback.format_exc()
    r["secondes"] = round(time.monotonic() - t, 1)
    fichier.write_text(json.dumps(r, ensure_ascii=False, indent=1))
    print(
        mode,
        k,
        a,
        r.get("titre"),
        r["secondes"],
        [z.get("etat", "?") for z in r["cas"]],
        r.get("erreur", "")[-170:],
        flush=True,
    )


if __name__ == "__main__":
    mode = sys.argv[1]
    depot(mode).mkdir(exist_ok=True)
    jobs = [
        (mode, k, a)
        for k, a, t in versions()
        if (not a or mode != "port") and (len(sys.argv) == 3 or k in sys.argv[3:])
    ]
    with ProcessPoolExecutor(int(sys.argv[2])) as pool:
        list(pool.map(executer, jobs))
