"""Captures du véritable client Qt hors écran, sur des exercices reproductibles."""
import os
os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
import sys
import traceback
from pathlib import Path
from html import escape
from PySide6.QtWidgets import QApplication
from vaisseau.partie3d import Partie3D
from vaisseau.desktop_3d import Atelier3D
from vaisseau.desktop_carte3d import FenetreCarte3D
from chantier.spatial3d import Objet
from objets.atelier import modele
from technologies.catalogue import TECHNOS

def flotte(p):
    for c,cell in p.sim.plan.cases.items():
        if cell.accessible and not cell.objets and cell.surface((-1,0,0)) and cell.surface((-1,0,0)).ferme:
            p.sim.poser(c,Objet("Hangar d'exercice",(-1,0,0),0,"arrime","hangar",1500));break
    else:raise ValueError("Aucune place pour le hangar d'exercice")
    h=p.hangars()[0]
    for k in ("eclaireur","garde"):
        d=modele(k,set(TECHNOS))
        if not d.problemes() and p.place_libre(d):p._nouvel_appareil(d,h.uid)
    if not p.drones_3d:raise ValueError("Aucun drone d'exercice valide")

def main():
    app=QApplication.instance() or QApplication(["captures"]);app.setStyle("Fusion")
    dest=Path(sys.argv[1] if len(sys.argv)>1 else "captures-3d");dest.mkdir(parents=True,exist_ok=True)
    noms=[];erreurs=[]
    def capture(w,nom,titre):
        w.resize(1600,1000);w.show();app.processEvents();app.processEvents()
        if not w.grab().save(str(dest/(nom+".png"))):raise RuntimeError("Échec capture "+nom)
        noms.append((nom,titre))
    p=Partie3D.nouvelle("captures-2026");a=Atelier3D(p.sim.plan,p.sim.vol,partie=p)
    capture(a,"01-commandement","Commandement et intérieur 3D")
    a.toile.changer_angle(1);a.toile.niveau=0;a.actualiser()
    capture(a,"02-pont","Coupe axiale du pont de commandement")
    a.toile.niveau=1;a.actualiser();capture(a,"03-pont-vie","Coupe du pont de vie commune")
    a.toile.basculer("orbite");a.toile.azimut=1.3;a.toile.elevation=.48
    capture(a,"04-interieur-relief","Intérieur du pont en relief, mobilier détaillé")
    a.coque.setChecked(True)
    capture(a,"04b-coque","Perspective extérieure")
    a.coque.setChecked(False)
    a.toile.changer_angle(1);a.toile.niveau=1;a.onglets.setCurrentIndex(3);a.actualiser()
    capture(a,"04c-equipage","Personnages pixel art, coupe du pont de vie et dossier")
    a.onglets.setCurrentIndex(0)
    try:
        carte=FenetreCarte3D(p);capture(carte,"05-carte","Carte du système solaire");carte.close()
    except Exception:erreurs.append(traceback.format_exc())
    try:
        flotte(p);a.synchroniser();a.actualiser();a.onglets.setCurrentIndex(2)
        capture(a,"06-drones","Hangar et flotte d'exercice : plans matériels")
    except Exception:erreurs.append(traceback.format_exc())
    try:
        p.liberer();p.engager_combat();a.synchroniser();a.actualiser()
        capture(a,"07-combat","Combat spatial et intérieur simultanés")
    except Exception:erreurs.append(traceback.format_exc())
    page="<html lang='fr'><meta charset='utf-8'><title>Le Vaisseau — captures Qt</title><style>body{background:#121c29;color:#e5edf5;font:16px sans-serif;max-width:1600px;margin:32px auto}img{width:100%;height:auto}h2{margin-top:32px}</style><h1>Le Vaisseau — captures réelles</h1><p>Scénarios d'exercice, rendu natif Qt. Commit "+escape(os.environ.get("GITHUB_SHA","local"))+"</p>"
    for n,t in noms:page+=f"<h2>{escape(t)}</h2><img src='{n}.png' alt='{escape(t)}'>"
    if erreurs:page+="<h2>Vues non produites</h2><pre>"+escape("\n".join(erreurs))+"</pre>"
    (dest/"index.html").write_text(page,encoding="utf-8")
    (dest/"rapport.txt").write_text("\n".join(n for n,t in noms)+"\n\n"+"\n".join(erreurs),encoding="utf-8")
    print("Captures :",len(noms),"; erreurs :",len(erreurs))
    a.close()
    return int(bool(erreurs))

if __name__=="__main__":sys.exit(main())
