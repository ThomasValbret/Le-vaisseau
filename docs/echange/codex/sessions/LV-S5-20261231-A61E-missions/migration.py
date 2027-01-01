"""Entrée de reprise du menu commun. Une mission générée de deux manières différentes dans deux processus logiques indépendants."""
from pathlib import Path
import tempfile,json,hashlib
from chantier.carriere import Carriere
from vaisseau.jeu import Jeu
d=Path(__file__).parent
traces={}
def etat(c):
    m=c.mission
    q=c.vie.get('quarts',{})
    s=c.vie.get('solaire',{})
    return dict(titre=m['contenu']['titre'],lieu=c.lieu,jour=c.jour,jours=m['jours'],duree=m['duree'],secondes=s.get('secondes'),integre=s.get('integre'),position=s.get('position'),vitesse=s.get('vitesse'),quarts='quarts' in c.vie,en_route=bool(q.get('voyage')))
with tempfile.TemporaryDirectory() as td:
    for mode in ('ancien','natif'):
        f=Path(td)/('partie-'+mode+'.json')
        case=traces[mode]={}
        if mode=='ancien':
            c=Carriere('2')
            n=next(n for n,o in enumerate(c.offres(),1) if o['titre']=="Fret urgent" and o['vers']=='Lune')
            c.accepter(n)
            c.partir()
            assert 'quarts' not in c.vie and c.mission['jours']>0
            f.write_text(json.dumps(c.exporter(),ensure_ascii=False),encoding='utf-8')
        else:
            j=Jeu(f,graine='2')
            n=next(n for n,o in enumerate(j.c.offres(),1) if o['titre']=="Fret urgent" and o['vers']=='Lune')
            for ligne in (f'accepter {n}','partir'):
                e=j.agir(dict(type='ligne',ligne=ligne))
                assert not e['refus'],e['refus']
            e=j.avancer_secondes(86400)
            assert e['avance']['jouees']==86400
            assert not j.agir({'type':'sauver'})['refus']
            c=j.c
        case['avant']=etat(c)
        case['sha256']=hashlib.sha256(f.read_bytes()).hexdigest()
        print(mode,'avant',case['avant'],flush=True)
        j=Jeu(accueil=True)
        e=j.agir({'type':'partie','faire':'reprendre','fichier':str(f)})
        case.update(refus=e['refus'],console=e['console'][-2:],fichier_intact=case['sha256']==hashlib.sha256(f.read_bytes()).hexdigest())
        if not e['refus']:
            case['apres']=etat(j.c)
            print(mode,'apres',case['apres'],flush=True)
        (d/'migration.json').write_text(json.dumps(traces,ensure_ascii=False,indent=2))
        assert case['fichier_intact']
        if mode=='natif':assert case['avant']==case['apres']
