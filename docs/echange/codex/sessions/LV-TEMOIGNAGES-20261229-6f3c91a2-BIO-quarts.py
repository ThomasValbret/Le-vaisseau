"""Entretien en quarts et écarts de date à rapporter au lot de l'horloge."""
import json
from chantier import interface, quarts, temoignages, horloge, passes
from chantier.carriere import Carriere


def reprendre(c):
    return Carriere.importer(json.loads(json.dumps(c.exporter())))


def essai(pas, couper):
    c = Carriere("famille-test")
    c.passer(2)
    quarts.activer(c)
    assert "faux_rapport" in passes.histoires(c, "Maud")
    assert not passes.connues(c, "Maud")
    debut = horloge.instant(c)
    interface.executer(c, "convoquer Maud")
    assert not temoignages.documents_prives(c, "confidences")
    if couper:
        quarts.avancer_secondes(c, 1, pas=pas)
        c = reprendre(c)
    while horloge.instant(c) < debut + 900:
        avant = horloge.instant(c)
        retours = quarts.avancer_secondes(c, debut + 900 - avant, pas=pas)
        if horloge.instant(c) < debut + 900:
            print("pause", horloge.instant(c), [e.get("texte") for e in retours if e.get("pause")])
            assert horloge.instant(c) > avant and any(e.get("pause") for e in retours)
    recus = temoignages.documents_prives(c, "confidences")
    print("pas", pas, "reprise à +1 s", couper, "début", debut, "fin", horloge.instant(c),
          "date des reçus", [d["date"] for d in recus])
    assert horloge.instant(c) == debut + 900
    doc, = recus
    assert doc["donnees"]["source"] == "Maud" and "faux rapport" in doc["donnees"]["texte"]
    assert doc["donnees"]["texte"] in interface.executer(c, "confidences")[1]
    assert temoignages.documents_prives(c, "confidences") == [doc]
    c = reprendre(c)
    assert temoignages.documents_prives(c, "confidences") == [doc]
    c.succeder("Tomas", "relève de contrôle")
    assert not temoignages.documents_prives(reprendre(c), "confidences")
    return doc


if __name__ == "__main__":
    reference = essai(1, False)
    dates = {reference["date"]}
    for pas, reprise in ((1, True), (5, False), (5, True)):
        autre = essai(pas, reprise)
        assert autre["donnees"] == reference["donnees"]
        dates.add(autre["date"])
    assert len(dates) == 1, f"Dates de réception divergentes selon le pas {sorted(dates)}"
