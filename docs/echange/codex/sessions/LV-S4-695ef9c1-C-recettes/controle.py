from pathlib import Path
import json
from chantier import sante as sa
for rep in [Path('.'),Path('proposition')]:
 for base in ["noms_de_pallas","essai_moteur"]:
    fichier=rep/(base+"-mesures.jsonl")
    rows=[json.loads(l) for l in fichier.read_text().splitlines() if l.strip()]
    docs=json.loads((rep/("disponibilite-"+base+".json")).read_text())
    assert docs['reprise'] and docs["observations"][-3]["disponible"] and not docs["observations"][-2]["disponible"]
    assert rows[-1]["g"]==rows[-2]["g"] and rows[-1]["p"]=={**rows[-2]["p"],"exercice_charge_g":0.0}
    assert rows[-1]["t"]==rows[-2]["t"]
    court=json.loads((rep/(base+"-secours.json")).read_text());long=json.loads((rep/(base+"-bloc.json")).read_text())
    assert court[0]==long[0] and len(court)==61 and len(long)==2
    assert court[0]['t']==rows[-1]['t'] and court[-1]['t']==long[-1]['t']==court[0]['t']+3600
    assert all(r['etat']=='inconscient' and not r['apte'] and r['priorite']==0 and len(r["membres"])==9 and all(m["repos"] and not m["soigner"] and not m["porter"] for m in r["membres"]) and r['derniere_visite']==court[0]['derniere_visite'] for r in court+long)
    assert not any(m['ordre'] in ('soigner','porter') and m['cible']==r['chef'] for r in court+long for m in r["membres"])
    diff={k:[court[-1][k],long[-1][k]] for k in court[-1] if court[-1][k]!=long[-1][k]}
    print(rep,base,rows[-3]['t'],court[0]['t'],court[0]['conscience'],court[0]['t_air'],court[0]['t_corps'],court[0]['o2'],court[0]['cellules'],diff)
