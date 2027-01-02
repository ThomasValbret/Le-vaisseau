"""S4 · QA seule. Lire les deux sauvegardes artificielles de S5 dans un processus neuf."""
import json, sys
from pathlib import Path
from chantier import aptitudes as AP, horloge as H, sante as SA, climat as CLI, infirmerie as INF
from vaisseau.jeu import Jeu

k = sys.argv[1]
def instantane(j):
    c = j.c
    q = c.vie['quarts']['gens']
    nom = c.capitaine["nom"]
    g = q[nom]
    p = SA.corps(c, nom)
    s = SA.signes(c, nom)
    lieu = CLI._lieux(c).ou.get(tuple(g["case"]))
    cap = SA.capacites(c,nom)
    return dict(t=H.instant(c), chef=nom, apte=j.commandement_disponible,
        t_air=CLI.temperatures(c).get(lieu), t_corps=p.get("temperature_centrale"),
        conscience=cap["conscience"], mobilite=cap["mobilite"], etat=s["etat"], symptomes=s["symptomes"],
        o2=p["apport_o2"], cellules=p["o2_cellulaire"], priorite=INF.priorite(c,nom),
        derniere_visite=p.get("suivi_medical",{}).get("minute"), fait=g["fait"],
        alite=bool("soin" in g and g["soin"]["case"]==g["case"]), case=g["case"],
        membres=[dict(n=n, med=c.equipage.get(n,{}).get("specialite")=="medecine",
                       etat=SA.signes(c,n)["etat"], repos="soin" in x,
                       soigner=AP.facteur(c,n,"soigner"), porter=AP.facteur(c,n,"porter"),
                       fait=x["fait"], ordre=(x["ordre"] or {}).get("quoi"),
                       cible=(x["ordre"] or {}).get("cible"))
                       for n,x in q.items() if n!=nom])
f=Path(k+'-reprise.json')
avant=f.read_bytes()
j=Jeu(f)
e=j.etat()
a=instantane(j)
assert a["t"]==json.loads(Path("disponibilite-"+k+".json").read_text())["observations"][-1]["instant"]
assert not a["apte"] and a["etat"]=="inconscient"
assert not e["commandement_disponible"] and e["medical"] is None and not e["infirmerie"]["patients"]
print("Début",k,{u:v for u,v in a.items() if u not in ('membres','chef')},flush=True)
series=[a]
for i in range(60):
    e=j.avancer_secondes(60)
    assert not e['refus'] and e['avance']['jouees']==60 and e['avance']['restantes']==0
    b=instantane(j)
    assert b["t"]==a["t"]+(i+1)*60
    if not b["apte"]:
        assert e["medical"] is None and not e["infirmerie"]["patients"]
    series.append(b)
assert avant==f.read_bytes()
Path(k+"-secours.json").write_text(json.dumps(series,ensure_ascii=False))
print("Fin",k,{u:v for u,v in b.items() if u not in ('membres','chef')})
for cle in ("soigner","porter"):
    print(cle,"aptitudes non nulles",sorted({sum(m[cle]>0 for m in r['membres']) for r in series}),
          "ordres vers titulaire",sum(any(m["ordre"]==cle and m["cible"]==a["chef"] for m in r["membres"]) for r in series))
print("Visites",sorted({str(r['derniere_visite']) for r in series}))
print("Médecin",sorted({(m["etat"],m["repos"],m["fait"],m["soigner"]>0) for r in series for m in r['membres'] if m["med"]}))
