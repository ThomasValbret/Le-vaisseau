"""Contre-épreuve du contrat administratif à état matériel constant."""

import json
from copy import deepcopy

from chantier import detours as DT, horloge as H, intendance as IN
from chantier import objets_bord as OB, quarts as Q, repas as RP, sante as SA, service as SE
from chantier.carriere import Carriere


def sauvegarde(*, amarre):
    c = Carriere("parole")
    Q.activer(c)
    if amarre:
        c.vie["solaire"] = {"secondes": 0.0, "quai": 2}
        assert DT.accoster(c)
    else:
        c.vie["solaire"] = {"secondes": 0.0}
    return json.loads(json.dumps(c.exporter()))


def paire(etat):
    a, b = [Carriere.importer(deepcopy(etat)) for _ in range(2)]
    assert a.exporter() == b.exporter()
    b.mission = {"contenu": {"etapes": [], "de": b.lieu, "vers": b.lieu},
                 "etape": -1, "duree": 1, "jours": 0, "plan": None}
    assert H.instant(a) == H.instant(b) and DT.amarre(a) == DT.amarre(b)
    return a, b


def plage_sommeil(c, dette):
    nom = c.capitaine["nom"]
    g = c.vie["quarts"]["gens"][nom]
    corps = SA.corps(c, nom)
    if corps is None:
        corps = SA.initialiser(c, nom)
    corps.setdefault("profil_sommeil", {})["besoin_heures"] = 8.0
    corps.setdefault("sommeil", {})["dette"] = dette
    minute0 = c.vie["quarts"]["minute"]
    creneau = []
    for t in range(Q.JOUR):
        c.vie["quarts"]["minute"] = (Q.QUARTS[g["quart"]] + t) % Q.JOUR
        if Q.moment(c, nom) == "dormir":
            creneau.append(t)
    c.vie["quarts"]["minute"] = minute0
    return SE.heures(c, nom), len(creneau), min(creneau)


def service(c):
    nom = c.capitaine["nom"]
    RP.journee(c, 0, lambda n: n)
    gens = c.vie["repas"]["gens"]
    gens[nom].setdefault("diagnostics", {})["fer"] = {"jour": 0, "qualite": 1000}
    RP.prescrire(c, nom, "fer", 1)
    stock = {objet: OB.nombre(c, objet) for objet in ("rations", "medicaments", "supplements_nutritionnels")}
    services = IN.avancer(c, RP.JOUR, RP.JOUR)
    debit = {objet: nombre - OB.nombre(c, objet) for objet, nombre in stock.items()}
    doses = c.vie["repas"]["hier_traitements"]
    assert all(n >= 0 for n in debit.values())
    assert len(doses) == 1 and doses[0]["demande"] == 1
    return sum(len(x["servis"]) for x in services), debit, doses[0]["recu"], stock


for amarre in (True, False):
    etat = sauvegarde(amarre=amarre)
    for dette in (0.0, 16.0):
        resultats = [plage_sommeil(c, dette) for c in paire(etat)]
        assert resultats[0][0] == resultats[1][0]
        print(json.dumps({"cas": "sommeil", "amarre": amarre, "dette": dette,
                          "sans_contrat": resultats[0], "avec_contrat": resultats[1]}))
    resultats = [service(c) for c in paire(etat)]
    print(json.dumps({"cas": "intendance", "amarre": amarre,
                      "sans_contrat": resultats[0], "avec_contrat": resultats[1]}))
