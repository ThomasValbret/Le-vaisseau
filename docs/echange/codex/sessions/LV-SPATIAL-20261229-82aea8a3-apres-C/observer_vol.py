"""S2, mesure hors jeu d'une commande sur une copie dans un processus isolé."""
from collections import Counter
from contextlib import contextmanager
from time import perf_counter, process_time
from unittest.mock import patch

from chantier import bord3d as B3, horloge as H
from chantier.spatial3d import norme


def _releve(c):
    return dict(temps=H.instant(c), rendez_vous=B3._rendez_vous(c),
                ergols=dict(c.bord3d.vol.ergols))


@contextmanager
def relever(c):
    """Ne rappelle ni le guidage, ni la prévision, ni une commande moteur."""
    pas_physique = B3._pas_physique
    durees = Counter()
    pas = Counter()
    bilan = {"debut": _releve(c), "secondes": durees, "pas": pas}

    def mesurer(carriere, h, **options):
        if carriere is not c:
            return pas_physique(carriere, h, **options)
        sim = c.bord3d
        mode = sim.mode
        if mode == "auto":
            if norme(sim.cible_acc):
                mode = "translation_demandee"
            elif norme(sim.cible_rotation):
                mode = "rotation_seule"
            else:
                mode = "maintien"
        retour = pas_physique(carriere, h, **options)
        pas[h] += 1
        durees[mode] += h
        if norme(sim.vol.acceleration):
            durees["acceleration_non_nulle_en_fin_de_pas"] += h
        return retour

    with patch.object(B3, "_pas_physique", mesurer):
        debut, cpu = perf_counter(), process_time()
        try:
            yield bilan
        finally:
            bilan.update(cpu=process_time() - cpu, duree=perf_counter() - debut,
                         fin=_releve(c))


if __name__ == "__main__":
    from tests.test_trajets import partir
    from vaisseau.jeu import Jeu
    from chantier.carriere import Carriere
    import json

    source = json.dumps(partir("garant").exporter())

    def creer():
        return Jeu(carriere=Carriere.importer(json.loads(source)))

    simple = creer()
    avance = simple.avancer_secondes(60)["avance"]
    suivi = creer()
    with relever(suivi.c) as resultat:
        assert suivi.avancer_secondes(60)["avance"] == avance
    assert avance["jouees"] == 60
    assert sum(h * n for h, n in resultat["pas"].items()) == 60
    assert simple.c.exporter() == suivi.c.exporter()
    print(resultat)
