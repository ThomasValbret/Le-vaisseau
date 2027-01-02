from pathlib import Path
from tempfile import TemporaryDirectory
import sys
from chantier import horloge as H, organisation as ORG, identifiants as IDS
from tests.test_plis import depart
from vaisseau.jeu import Jeu

def agir(j, **d):
    e=j.agir(d)
    assert not e["refus"],e["refus"]
    return e

def avancer(j,dt):
    t=H.instant(j.c)
    e=agir(j,type="temps",secondes=dt)
    assert e["instant"]==t+dt,(t,dt,e["avance"])

def verifier(j,avec,attendu=None):
    c=j.c
    g=c.vie["quarts"]["gens"]["Maud"]
    x=ORG.courant(c,g)
    if not avec:
        assert not x
        return None
    assert x and x["personne"]==IDS.personne(c,"Maud") and x["tache"]=="menage"
    recu,=[r for r in ORG.connus(c) if r["id"]==x["id"] and r["personne"]==x["personne"]]
    assert recu["etat"]=="Reçu" and recu["en_plage"]
    assert ORG.limite(c,10)==1
    cle=(x["id"],x["personne"],x["jour"],x["minute"],x["duree"])
    if attendu: assert cle==attendu
    return cle

def essai(avec,coupe):
    with TemporaryDirectory() as dossier:
        f=Path(dossier)/"approche.json"
        j=Jeu(carriere=depart())
        avancer(j,1)
        debut=H.instant(j.c)
        assert debut%86400==21601,debut
        if avec:
            agir(j,type="homme",action="planifier",noms=["Maud"],jour=j.c.jour,
                 minute=480,duree=40,tache="menage")
        if avec:
            x,=[x for x in ORG.connus(j.c) if x["nom"]=="Maud"]
            assert ORG.actif(x,(j.c.jour-1)*1440+495)
        assert H.instant(j.c)==debut
        agir(j,type="sauver",fichier=str(f))
        j=Jeu(f)
        assert H.instant(j.c)==debut
        avancer(j,coupe)
        cle=verifier(j,avec)
        avancer(j,9000-coupe)
        assert H.instant(j.c)==debut+9000
        verifier(j,avec,cle)
        f2=Path(dossier)/"apres.json"
        agir(j,type="sauver",fichier=str(f2))
        j=Jeu(f2)
        assert H.instant(j.c)==debut+9000
        verifier(j,avec,cle)
        print(avec,coupe,9000-coupe,j.c.jour,H.instant(j.c),cle,flush=True)
if __name__=="__main__":
    essai(bool(int(sys.argv[1])),int(sys.argv[2]))
