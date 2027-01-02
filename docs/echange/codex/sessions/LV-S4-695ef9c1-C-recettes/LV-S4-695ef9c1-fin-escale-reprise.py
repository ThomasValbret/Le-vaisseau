"""S4 · Dernières minutes à quai. Préparation conforme à l’approche S2, avec choix à destination."""
from pathlib import Path
import sys
from chantier import horloge as H, organisation as ORG, identifiants as IDS
from chantier import bord3d as B, detours as DT
from tests.test_trajets import partir
from vaisseau.jeu import Jeu

def agir(j, **d):
    e=j.agir(d)
    assert not e["refus"], e["refus"]
    return e

def preparation(f):
    c=partir(etapes=[{"moment":"arrivee","texte":"Remise","choix":[{"texte":"Lire","suite":"","effets":{}}]}])
    s=c.vie["solaire"]
    for phase in ("evasion","spirale","plongee"):
        s.pop(phase,None)
    p,v=B._port(c,"Lune",s["jour0"])
    s.update(entraine=True,coupe=3600,position=p,vitesse=v,escale=s["secondes"]+120)
    c.bord3d.vol.position=tuple(p)
    c.bord3d.vol._vitesse(tuple(v))
    assert B.au_port(c) and DT.amarre(c) and c.vie["quarts"]["voyage"]
    agir(Jeu(carriere=c),type="sauver",fichier=str(f))

def lire(f, actif, dt):
    source=f.read_bytes()
    j=Jeu(f)
    c=j.c
    avant=H.instant(c)
    if actif:
        agir(j,type="homme",action="planifier",noms=["Maud"],jour=c.jour,
             minute=360,duree=20,tache="menage")
    g=c.vie["quarts"]["gens"]["Maud"]
    x=ORG.courant(c,g)
    if actif:
        assert x and x["personne"]==IDS.personne(c,"Maud") and x["tache"]=="menage"
        assert any(r["id"]==x["id"] and r["etat"]=="Reçu" and r["en_plage"] for r in ORG.connus(c))
    else:
        assert not x
    assert H.instant(c)==avant and B.au_port(c) and DT.amarre(c) and not c.etape()
    s=c.vie["solaire"]
    attendu=H.instant(c)+s["escale"]-s["secondes"]
    assert attendu==avant+120
    e=agir(j,type="temps",secondes=dt)
    print("planning",actif,"demande",dt,"échéance",attendu,"instant",H.instant(c),
          "avance",e["avance"],"choix",bool(e.get("decision")), "au_port",B.au_port(c),flush=True)
    assert e["avance"]["jouees"]+e["avance"]["restantes"]==dt
    assert H.instant(c)==avant+e["avance"]["jouees"]
    assert c.etape() and e["decision"]
    assert f.read_bytes()==source
    assert H.instant(c)==attendu,(H.instant(c),attendu)

if __name__=="__main__":
    f=Path(sys.argv[1])
    if len(sys.argv)==2:
        assert not f.exists()
        preparation(f)
    else:
        lire(f,bool(int(sys.argv[2])),int(sys.argv[3]))
