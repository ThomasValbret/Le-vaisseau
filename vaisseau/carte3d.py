"""Vue publique du système 3D, sans état caché ni moteur historique de vol."""
from types import SimpleNamespace
from math import dist
from chantier import contenu as CT,histoire as H
from chantier.capacites3d import porte
from chantier.carte import _vu,_nom,carte as carte_carriere
from chantier.spatial3d import add,mul,sub,norme
from societe import orbites as R,trafic as TR
from societe.habitats import escales
from societe.systeme import generer
from .navigation3d import UA


def xyz(p):return dict(zip(("x","y","z"),p))
def point(x):return x["x"],x["y"],x["z"]


def carte(partie,dans=0):
    if not isinstance(dans,(int,float)) or not 0<=dans<=4000:raise ValueError("Projection entre 0 et 4000 jours")
    if not getattr(partie,"banc_seul",True):
        # La carrière possède déjà positions, capteurs, identifications et route.
        # Ne pas les reconstruire depuis le repère local de la simulation du bord.
        if getattr(partie, "jeu", None) is not None:
            d=partie.jeu.carte_connue(dans)
        else:
            d=carte_carriere(partie.c,dans)
        bord={**d["bord"],"id":"bord","nom":"Notre vaisseau","projection":bool(dans)}
        if bord["trace"]:bord["cible"]=tuple(bord["trace"][-1])
        return {**d,"projection":dans,"repere":"carriere","bord":bord,
                "ports":[{**x,"id":"port:"+x["nom"]} for x in d["ports"]],
                "navires":[] if dans else d["navires"]}
    partie.initialiser_monde()
    partie.avancer_monde()
    s=partie.societe;m=partie.monde
    maintenant=R.mois_du_jour(partie.societe, partie.jour_monde)
    quand=maintenant+dans/H.MOIS
    corps=generer(partie.graine)
    places={k:R.position(s,k,quand) for k in corps}
    v=partie.sim.vol
    if partie.amarre or partie.repere=="local" and not partie.mission:
        nous=R.position(s,partie.lieu,quand)
    elif partie.repere=="solaire":
        # Projection balistique indicative : aucun événement futur ni
        # décision future de pilotage ne sont dévoilés.
        nous=mul(add(v.position,mul(v.vitesse,dans*86400)),1/UA)
    else:
        nous=None
    oeil=.02+.06*sum(x.service for x in partie.sim.machines.values() if porte(x.fiche,"detection",x.objet.type,("capteur",)))+(0.05 if partie.amarre else 0)
    astres=[{"id":k,"nom":x.nom,"genre":x.genre,"rayon":x.rayon,"region":x.region,
             **xyz(places[k]),"parent":R.parent(k),"orbite":R.orbite(x),
             "gisements":dict(s.get("astres",{}).get(k,{}).get("annonce",{}))}
            for k,x in corps.items()]
    ports=[{"id":"port:"+l,"nom":l,"corps":R.CENTRES[l],**xyz(places[R.CENTRES[l]])} for l in CT.LIEUX]
    habitats=[{**h,"nom_proprio":_nom(s,h["proprio"]),**xyz(places[h["corps"]])} for h in escales(s)]
    navires=[]
    if not dans and nous is not None:
        adaptateur=SimpleNamespace(societe=s,monde=m,contacts=getattr(partie,"contacts",{}))
        # La fonction historique de visibilité est pure : capteurs,
        # déclarations des transpondeurs, informations des alliés.
        navires=[x for n in TR.en_route(s,m,maintenant) if (x:=_vu(adaptateur,n,maintenant,nous,oeil))]
    bord=None if nous is None else {"id":"bord","nom":"Notre vaisseau",**xyz(nous),"portee":oeil,
            "vitesse":norme(v.vitesse)/1000,"projection":bool(dans),"trace":[]}
    mission=partie.mission
    if bord and mission and partie.repere=="solaire":
        cible=partie.position_port(mission["port_cible"],v.temps+dans*86400) if mission.get("port_cible") else mission["cible"]
        _,trace=R.tracer(nous,mul(cible,1/UA))
        bord["trace"]=[list(x) for x in trace]
        bord["cible"]=mul(cible,1/UA)
    return {"date":f"{int(quand%1*H.MOIS)+1} {H.date(int(quand))}",
            "projection":dans,"astres":astres,"ports":ports,"habitats":habitats,"navires":navires,"bord":bord,
            "repere":partie.repere}
