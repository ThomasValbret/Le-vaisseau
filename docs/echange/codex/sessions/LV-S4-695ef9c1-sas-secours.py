"""S4 · Vérifier le contact physique avant un geste au sas, hors commande de porte.

Depuis la racine du jeu avec PYTHONPATH=$PWD. Positions, lésion et ordres
préparés. On exerce un pas de l'exécuteur des quarts, sans faire marcher
l'horloge ni présumer qu'un patient vient naturellement occuper le sas.
"""
from pathlib import Path
from tempfile import TemporaryDirectory

from chantier import bord3d, medecine_bord, quarts, sante
from vaisseau.jeu import Jeu


SAS = (2, 1, 5)
INTERIEUR = (2, 2, 5)
PONT = (2, 3, 5)


def preparer(ouvert, action):
    j = Jeu(graine="0")
    c = j.c
    gens = c.vie["quarts"]["gens"]
    med, patient = gens["Awa"], gens["Lin"]
    assert not c.bord3d.portes[SAS]
    if ouvert:
        c.bord3d.porte(SAS, True)
    med.update(case=list(c.cases_chantier[INTERIEUR]), chemin=[], trace=[])
    patient.update(case=list(c.cases_chantier[SAS]), chemin=[], trace=[])
    bord3d._replacer_gens(c)
    corps = sante.corps(c, "Lin")
    sante.traumatisme(c, "Lin", "jambe_gauche", "perforant", 800, "os", corps["minute"])
    if action == "porter":
        patient["soin"] = dict(case=list(c.cases_chantier[PONT]), ou="pont")
        med["ordre"] = dict(quoi=action, cible="Lin", reste=None)
    else:
        med["ordre"] = dict(quoi=action, cible="Lin", reste=60, premiers_secours=True)
    return j


def mesurer(j, ouvert, action):
    c = j.c
    gens = c.vie["quarts"]["gens"]
    med, patient = gens["Awa"], gens["Lin"]
    plan = quarts.Plan(c)
    plan.marcheur = "Awa"
    origine = tuple(patient["case"])
    assert origine == c.cases_chantier[SAS]
    assert tuple(med["case"]) == c.cases_chantier[INTERIEUR]
    assert (origine in plan.voisines(tuple(med["case"]))) == ouvert
    lesion = sante.corps(c, "Lin")["lesions"][-1]
    assert not lesion["compression"]["jusqua"]
    contact = medecine_bord._ensemble(c, "Lin", "Awa") if action == "soigner" else None
    quarts._executer(c, plan, "Awa", med, [])
    assert c.bord3d.portes[SAS] == ouvert
    compression = bool(lesion["compression"]["jusqua"])
    mouvement = tuple(patient["case"]) != origine
    return contact, compression, mouvement


def main():
    if not __debug__:
        raise RuntimeError("Activer les assertions.")
    ecarts = []
    for action in ("soigner", "porter"):
        for ouvert in (False, True):
            j = preparer(ouvert, action)
            with TemporaryDirectory() as dossier:
                fichier = Path(dossier) / "sas.json"
                assert not j.agir(dict(type="sauver", fichier=str(fichier)))["refus"]
                direct = mesurer(j, ouvert, action)
                reprise = mesurer(Jeu(fichier), ouvert, action)
            attendu = (ouvert, ouvert, False) if action == "soigner" else (None, False, ouvert)
            print(action, "ouvert", ouvert, "contact, compression, déplacement", direct, "reprise", reprise)
            if not direct == reprise == attendu:
                ecarts.append((action, ouvert, direct, reprise, attendu))
    assert not ecarts, ecarts


if __name__ == "__main__":
    main()
