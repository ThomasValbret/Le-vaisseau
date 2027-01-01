"""Témoin S7 après l'arrêt du serveur de préparation de la première escale."""

import json
import sys
import time
from copy import deepcopy
from pathlib import Path

from chantier import evenements, histoire, horloge, travaux
from PySide6.QtWidgets import QApplication
from societe import evenements as moteur
from societe.enjeux import decompacter
from vaisseau.desktop import Fenetre

# Le relais met à jour la sauvegarde produite par le témoin Web.
f = Path(sys.argv[1])
if (
    not __debug__
    or f.name != "offre.json"
    or f.is_symlink()
    or not f.parent.name.startswith("s7-lune-")
    or not (f.parent / "vue-offre.json").is_file()
):
    raise SystemExit("Employer le fichier offre.json du répertoire temporaire du vol S7, sans -O.")
now = time.monotonic()


def dire(*args):
    print(round(time.monotonic() - now, 2), *args, flush=True)


def lire():
    d = json.loads(f.read_text())
    assert d["societe"]["enjeux"]["occurrences"]["encodage"] == "json-zlib-base64-1"
    decompacter(d["societe"])
    return d


def ident(d):
    return (
        d["vie"].get("coque_bord"),
        d["capitaine"]["personne_id"],
        {n: p["personne_id"] for n, p in d["equipage"].items()},
        {n: p.get("histoires") for n, p in d["vie"]["passes"]["gens"].items()},
    )


def date(d):
    return (d["jour"] - 1) * 86400 + d["vie"]["quarts"]["minute"] * 60 + d["vie"]["horloge"]["seconde"]


def egal(d, c):
    assert date(d) == horloge.instant(c) == qt.e["instant"]
    assert d["lieu"] == c.lieu == qt.e["lieu"]
    assert ident(d) == ident(vars(c))
    assert d["societe"]["enjeux"] == c.societe["enjeux"]
    assert d["vie"]["journal_recu"] == c.vie["journal_recu"]
    assert d["vie"]["historique_temoignages"] == c.vie["historique_temoignages"]
    assert d["choisie"] == c.choisie and not c.mission
    assert d["postes"] == c.postes and d["vie"]["passes"] == c.vie["passes"]


def action(t, **params):
    qt.agir({"type": t, **params})
    assert not qt.e["refus"], (t, params, qt.e["refus"])
    assert qt.jeu.c is c
    return qt.e


def ligne(a):
    return action("ligne", ligne=a)


def sauver():
    action("sauver", fichier=str(f))
    d = lire()
    assert date(d) == horloge.instant(c) and ident(d) == ident(vars(c))
    assert d["societe"]["enjeux"] == c.societe["enjeux"] and d["choisie"] == c.choisie
    return d


def repere():
    v = vars(c)
    return deepcopy(
        (ident(v), horloge.instant(c), c.lieu, c.choisie, c.postes, c.societe["enjeux"], c.vie["passes"])
    )


def lire_fiche(contrat):
    v = evenements.lire_occurrence(c, contrat)
    return v.get("historique", v)


def avancer(j):
    for i in range(1000):
        if c.jour >= j:
            break
        t = horloge.instant(c)
        n = min(5, j - c.jour)
        e = ligne("jours " + str(n))
        a = e["avance"]
        assert a["demandees"] == a["jouees"] + a["restantes"] and a["jouees"] == horloge.instant(c) - t
        assert a["jouees"] > 0, (a, e.get("decision"), e["evenements"][-2:])
        assert c.monde["mois"] == c.mois(c.jour)
        if a["restantes"]:
            dire("Interruption", [x["type"] for x in e["evenements"] if x.get("pause")])
        dire(
            "Quai",
            c.jour,
            c.monde["mois"],
            e["instant"],
            a,
            lecture(c, contrat)["etat"],
            len(c.monde["faits"]),
            len(c.equipage),
        )
        sauver()
    assert c.jour == j


lecture = evenements.lire_occurrence
d = lire()
app = QApplication([])
qt = Fenetre(fichier=str(f))
try:
    c = qt.jeu.c
    egal(d, c)
    depart = json.loads((f.parent / "terre.json").read_text())
    assert ident(depart)[1:] == ident(d)[1:]
    assert ident(depart)[0] is None and depart["societe"]["numero_coque_bord"] == 0
    assert ident(d)[0] == "coque-bord-1" and d["societe"]["numero_coque_bord"] == 1
    assert depart["modele"] == d["modele"]
    assert len(c.vie["passes"]["gens"]) and qt.e["rapports_bord"] and qt.e["medical"]
    assert all(
        r["capitaine_id"] == c.capitaine["personne_id"] and r["date"] <= horloge.instant(c)
        for r in c.vie["journal_recu"]
    )
    dire(
        "Relais",
        f,
        horloge.instant(c),
        c.lieu,
        c.credits,
        *ident(d)[:2],
        len(c.equipage),
        len(c.vie["passes"]["gens"]),
        len(c.societe["enjeux"]["occurrences"]),
        len(c.societe["enjeux"]["attendues"]),
        len(c.vie["journal_recu"]),
        list(qt.e["rapports_bord"]),
    )
    av = repere()
    for vue in [qt.voir_carte, qt.voir_tactique, qt.voir_interieur]:
        vue()
        assert av == repere()
    action("archives", action="lire", capitaine=c.capitaine["nom"])
    assert qt.e["archives"] and av == repere()
    if not c.choisie:
        offres = c.offres()
        choix = next(
            n
            for n, o in enumerate(offres, 1)
            if o.get("evenement") == "servitude|h250" and not travaux.obstacles(c, o)
        )
        assert qt.e["port"]["missions"][choix - 1]["titre"] == offres[choix - 1]["titre"]
        ligne("accepter " + str(choix))
        assert c.choisie["occurrence"] == offres[choix - 1]["occurrence"]
        sauver()
    contrat = deepcopy(c.choisie)
    ref = contrat["occurrence"]
    assert ref == dict(cle="servitude|h250", numero=1)
    limite = depart["societe"]["enjeux"]["attendues"][ref["cle"]]["limite"]
    cible = 1 + (limite - depart["monde"]["mois"] + 1) * histoire.MOIS
    if c.jour < cible:
        assert lecture(c, contrat)["limite"] == limite
    dire("Contrat", contrat["titre"], ref, limite, "cible", cible)
    avancer(cible)
    assert c.choisie == contrat and c.mission is None
    fiche = lire_fiche(contrat)
    dire("Issue", str(fiche)[:1100])
    assert fiche["echeance"]["limite"] == limite and [x["mode"] for x in fiche["effets"]] == ["echeance"]
    avant = deepcopy(c.exporter())
    assert moteur.resoudre_contrat(c.societe, c.monde, contrat, True) is None
    assert avant == c.exporter()
    avancer(cible + 1)
    ligne("renoncer")
    assert not c.choisie
    offres = c.offres()
    candidats = [
        (n, o)
        for n, o in enumerate(offres, 1)
        if o.get("occurrence")
        and o["occurrence"] != ref
        and not travaux.obstacles(c, o)
        and lecture(c, o)["etat"] == "active"
    ]
    dire("Offres", [(n, o["titre"], o["occurrence"], lecture(c, o)["depuis"]) for n, o in candidats])
    n, offre = max(candidats, key=lambda p: lecture(c, p[1])["depuis"])
    assert qt.e["port"]["missions"][n - 1]["titre"] == offre["titre"]
    ligne("accepter " + str(n))
    assert c.choisie["occurrence"] == offre["occurrence"] and lecture(c, c.choisie)["etat"] == "active"
    assert lire_fiche(contrat)["effets"] == fiche["effets"]
    fin = sauver()
    assert ident(fin) == ident(d) and ident(fin)[1:] == ident(depart)[1:]
    dire(
        "Suite",
        fin["jour"],
        date(fin),
        fin["choisie"]["titre"],
        fin["choisie"]["occurrence"],
        len(c.monde["faits"]) - len(depart["monde"]["faits"]),
        len(c.vie["journal_recu"]),
        len(c.societe["enjeux"]["occurrences"]),
    )
finally:
    qt.close()
    app.processEvents()
