"""LV-S4-695ef9c1-C. Horloge et gestes réels en contact préparé, hors trajet."""
from chantier import horloge as H, identifiants as IDS, parcours_familiaux as PF
from chantier import familles as F, sante as SA, temoignages as TEM
from tests.test_parcours_familiaux import ParcoursFamiliaux, reprendre


def scenario(coupure):
    cas = ParcoursFamiliaux()
    cas.setUp()
    cas.naissance()
    origine = H.instant(cas.c)
    med = IDS.personne(cas.c, "Awa")

    def services(n):
        assert n == 1
        c = cas.c
        SA.avancer(c, n)
        if H.instant_du_pas(c) <= origine + 120:
            cas.visite("Tomas")
        cas.visite("Awa", medical=True)
        c.vie["quarts"]["minute"] += n
        return []

    def passer(secondes):
        H.avancer(cas.c, secondes, lambda dt: None, services, lambda: 1)

    def recharger():
        cas.c = reprendre(cas.c)
        cas.e = F.enfants(cas.c)[cas.nom]

    if coupure:
        passer(coupure)
        recharger()
    passer(540 - coupure)
    c = cas.c
    _, geste = PF.parcours(c, cas.pere)
    assert geste["type"] == "accompagnement"
    assert (geste["date"], geste["derniere_presence"]) == (origine + 60, origine + 120)
    assert cas.e["soins_reels"]["Tomas"] == 2
    assert cas.e["visites_en_cours"]["soignant:" + med] == 9
    assert not PF.parcours(c, med)
    if coupure:
        recharger()
    passer(60)
    c = cas.c
    examen, = PF.parcours(c, med)
    assert examen["date"] == H.instant(c) == origine + 600
    assert examen["type"] == "examen" and examen["participants"]["soignant"] == med
    assert not TEM.rapports_recus(c, "medical") and not TEM.vue_connaissances(c)
    recharger()
    assert PF.parcours(cas.c, med) == [examen]
    assert PF.parcours(cas.c, cas.pere)[-1] == geste
    assert not TEM.rapports_recus(cas.c, "medical") and not TEM.vue_connaissances(cas.c)
    print(coupure, geste["date"], geste["derniere_presence"], examen["date"])
    return geste, examen


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Réactiver les assertions Python.")
    ParcoursFamiliaux.setUpClass()
    reference = scenario(0)
    for coupure in (1, 30, 60):
        assert scenario(coupure) == reference
