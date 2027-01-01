"""Rejeu natif, sans changement de carrière. Utiliser un dossier vide pour les sauvegardes."""
from pathlib import Path
import json,time,tempfile,os
from vaisseau.jeu import Jeu
d=Path(__file__).parent
a=json.loads((d/'naturel.json').read_text())
r={"depart":a,"temps":[],"decisions":[],"pid":os.getpid()}
start=time.monotonic()
def note(e,phase):
    m=e.get('mission') or {}
    r[phase]={"lieu":e["lieu"],"instant":e["instant"],"credits":j.c.credits,"courriers":j.c.courriers,"titre":m.get("titre"),"acte":j.c.acte}
    print(phase,r[phase],flush=True)
    (d/'vol.json').write_text(json.dumps(r,ensure_ascii=False,indent=2))
def agir(ligne):
    e=j.agir(dict(type='ligne',ligne=ligne))
    assert not e['refus'],e['refus']
    return e
with tempfile.TemporaryDirectory() as temp:
    f=Path(temp)/"partie-vol.json"
    j=Jeu(f,graine=a['g'])
    e=j.etat()
    note(e,'origine')
    assert e["port"]["missions"][a["n"]-1]["titre"]==a["titre"]
    e=agir("accepter "+str(a["n"]))
    assert j.c.choisie["type"]==a["type"] and e['port']['attend']['choisie']
    e=agir("partir")
    assert e['en_route'] and e['mission']['titre']==a['titre'] and 'quarts' in j.c.vie
    note(e,'appareillage')
    assert not j.agir({'type':'sauver'})['refus']
    j=Jeu(f)
    e=j.etat()
    assert e["mission"]["titre"]==a["titre"]
    for i in range(55):
        if not e.get('mission'):break
        assert not j.fil and not j.b,(e.get('console') or [])[-2:]
        if e.get('decision'):
            q=e['decision']
            choisis=[c for c in q['choix'] if not c['combat'] and not c['obstacle']]
            assert choisis,q
            c=choisis[0]
            print('Choix',c['texte'],flush=True)
            r['decisions'].append(dict(texte=q['texte'],choix=c['texte']))
            e=agir(str(c['n']))
        else:
            assert e['en_route'],e.get('console',[])[-2:]
            avant=e['instant']
            e=j.avancer_secondes(86400)
            av=e['avance']
            assert av['jouees']+av['restantes']==av['demandees']==86400 and av['jouees']==e['instant']-avant
            r['temps'].append(av)
            print(i,round(time.monotonic()-start,1),av,e['lieu'],flush=True)
        (d/'vol.json').write_text(json.dumps(r,ensure_ascii=False,indent=2))
    note(e,'arrivee')
    assert not j.c.mission and j.c.lieu=='Lune' and j.c.courriers==1 and not j.c.choisie
    assert not j.agir({'type':'sauver'})['refus']
    j=Jeu(f)
    r['secondes']=round(time.monotonic()-start,1)
    note(j.etat(),'reprise')
    assert r['arrivee']==r['reprise']
