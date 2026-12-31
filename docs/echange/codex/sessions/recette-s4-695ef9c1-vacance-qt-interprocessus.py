"""Reprend en Qt une vacance sauvegardée dans un premier processus."""

import argparse
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from PySide6.QtWidgets import QApplication, QLabel

from chantier import horloge, temoignages
from vaisseau.desktop_3d import Atelier3D
from vaisseau.jeu import Jeu
from vaisseau.partie_hybride import PartieHybride


def preparer(fixture, dossier):
    charge = importlib.util.spec_from_file_location("vacance_qt_fixture", fixture)
    recette = importlib.util.module_from_spec(charge)
    charge.loader.exec_module(recette)
    classe = recette.VacanceMedicaleQt
    classe.setUpClass()
    cas = classe("test_le_dossier_disparait_sans_nouvelle_demande_et_sans_successeur")
    cas.setUp()
    try:
        demande = {"type": "archives", "service": "medical", "a": 1, "capitaine": cas.nom}
        piece = cas.jeu.agir(demande)["archives"]["selection"]
        assert piece["source"] == "Awa"
        cas.creer_vacance()
        assert cas.jeu.etat()["archives"] is None
        etat = cas.jeu.agir({"type": "sauver", "fichier": str(dossier / "vacance.json")})
        assert etat["refus"] is None, etat["refus"]
        temoin = {"instant": horloge.instant(cas.jeu.c), "recu": cas.recu, "demande": demande}
        (dossier / "temoin.json").write_text(json.dumps(temoin, ensure_ascii=False))
        print("Processus 1 : pièce médicale reçue et ouverte, puis vacance sauvegardée.")
    finally:
        cas.doCleanups()


def reprendre(dossier):
    app = QApplication.instance() or QApplication([])
    temoin = json.loads((dossier / "temoin.json").read_text())
    jeu = Jeu(fichier=dossier / "vacance.json")
    partie = PartieHybride(jeu.c, jeu=jeu)
    atelier = Atelier3D(partie.sim.plan, partie.sim.vol, partie=partie)
    atelier.horloge.stop()
    dialogue, fenetre = atelier.preparer_passerelle(7)
    fenetre.horloge.stop()
    try:
        assert fenetre.jeu is jeu
        assert not jeu.commandement_disponible
        assert horloge.instant(jeu.c) == temoin["instant"]
        etat = jeu.etat()
        assert etat["archives"] is None and etat["medical"] is None
        atelier.actualiser()
        fenetre.e = etat
        fenetre.afficher()
        texte = "\n".join(label.text() for label in fenetre.scroll.widget().findChildren(QLabel))
        assert "coupure au bras gauche" not in texte
        assert "coupure au bras gauche" not in atelier.panneau_medical.resume.text()
        assert partie.rapports_services()["medical"]["source"] is None
        assert "indisponible" in jeu.agir(temoin["demande"])["refus"]
        recus = json.loads(json.dumps(temoignages.rapports_recus(jeu.c, "medical")))
        assert recus == [temoin["recu"]]
        assert horloge.instant(jeu.c) == temoin["instant"]
        assert jeu.avancer_secondes(1)["refus"] is None
        assert horloge.instant(jeu.c) == temoin["instant"] + 1
        print("Processus 2 : dossier et diagnostic masqués en Qt 2D et 3D, reçu identique, temps libre.")
    finally:
        dialogue.close()
        atelier.close()
        app.processEvents()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("fixture", type=Path)
    parser.add_argument("--phase", choices=("preparer", "reprendre"))
    parser.add_argument("--dossier", type=Path)
    args = parser.parse_args()
    if args.phase == "preparer":
        preparer(args.fixture, args.dossier)
    elif args.phase == "reprendre":
        reprendre(args.dossier)
    else:
        with TemporaryDirectory() as dossier:
            for phase in ("preparer", "reprendre"):
                subprocess.run([sys.executable, __file__, str(args.fixture), "--phase", phase,
                                "--dossier", dossier], check=True)


if __name__ == "__main__":
    main()
