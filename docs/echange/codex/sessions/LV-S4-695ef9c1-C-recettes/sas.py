"""Rejouer le parcours à quai de S1 par les commandes normales, sans changer l'état du sas."""
from pathlib import Path
import tempfile, json, subprocess, sys
from chantier import horloge as H, quarts as Q, bord3d as B3
from vaisseau.jeu import Jeu

sas=(2,1,5)
def releve(j):
    c=j.c
    g=c.vie["quarts"]["gens"][c.capitaine["nom"]]
    k=c.cases_chantier[sas]
    ou=tuple(g["case"])
    plan=Q.Plan(c)
    return dict(t=H.instant(c),case=list(ou),porte=list(k),but=[list(x) for x in plan.pres(k)],
                ouvert=c.bord3d.portes[sas],ordre=(g.get("ordre") or {}).get("quoi"),
                position3d=list(B3.case_volume(c,ou)),joignable=k in plan.voisines(ou))
def ouvrir(j):
    e=j.agir(dict(type="homme",nom=j.c.capitaine["nom"],action="ordonner",
                  ordre=dict(quoi="porte",case3d=list(sas),ouvrir=True)))
    assert not e["refus"],e["refus"]
    return releve(j)
def avance(j):
    e=j.avancer_secondes(60)
    assert e["avance"]["jouees"]==60
    return releve(j)
def suite(j):
    return [releve(j),avance(j),ouvrir(j),avance(j)]
if len(sys.argv)>1:
    print(json.dumps(suite(Jeu(Path(sys.argv[1])))))
else:
    j=Jeu(graine="0")
    print("origine",releve(j))
    print("ordre",ouvrir(j))
    print("premier pas",avance(j))
    with tempfile.TemporaryDirectory() as td:
        f=Path(td)/"test-sas.json"
        e=j.agir(dict(type="sauver",fichier=str(f)))
        assert not e["refus"] and f.is_file()
        direct=suite(j)
        lu=json.loads(subprocess.check_output([sys.executable,__file__,str(f)]))
        print("continu",direct)
        print("reprise",lu)
        assert direct==lu
        print("Comparaison directe et reprise concordante. Ouvertures effectives",sum(r["ouvert"] for r in direct))
