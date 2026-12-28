"""VSS : événements non graphiques, prévention, aide confidentielle et transmission.
Aucun acte violent jouable. Un signalement n'est pas une condamnation.
Les probabilités sont des paramètres de scénario, pas des taux médicaux.
"""
from .familles import _u,apte
from . import psyche as PSY
from .vaisseau import Interdit

def lire(c):return c.vie.get("protection_personnes") or {}
def etat(c):return c.vie.setdefault("protection_personnes",{"suite":0,"prevention":False,"cas":{},"dernier_jour":c.jour-1})
def signalement(c,personne,nature,*,communique=False,origine="statistique"):
    """Événement interne, non accessible comme ordre au capitaine."""
    if personne not in c.equipage or nature not in ("harcelement","violence_sexiste","violence_sexuelle"):return None
    if c.age(c.equipage[personne])<18:return None
    e=etat(c);e["suite"]+=1;uid="VSS-"+str(e["suite"])
    e["cas"][uid]={"jour":c.jour,"personne":personne,"nature":nature,"origine":origine,"communique":bool(communique),
                  "etat":"signalement" if communique else "confidentiel","soutien":False,"protection":False,
                  "enquete":False,"suivi":0,"conclusion":None,"accord_repos":_u(c,uid,"repos")<.8}
    PSY.choc(c,[personne],18 if nature=="violence_sexuelle" else 8,"violence subie")
    if communique:c.noter(f"{uid} : signalement confidentiel reçu. Une prise en charge est demandée.")
    return uid

def journee(c):
    if not c.equipage:return
    e=lire(c)
    if e.get("dernier_jour",0)>=c.jour:return
    # Ne pas calculer les capacités de toute la flotte si aucun événement.
    taux=.00003*len(c.equipage)*(1+.5*c.vie.get("fatigue",0)/100)*(.4 if e.get("prevention") else 1.)
    if len(c.equipage)>=2 and _u(c,"vss",c.jour)<taux:
        adultes=[n for n in sorted(c.equipage) if apte(c,n)]
        if adultes:
            n=adultes[int(_u(c,"vss_personne",c.jour)*len(adultes))]
            nature="violence_sexuelle" if _u(c,"vss_nature",c.jour)<.10 else "harcelement"
            signalement(c,n,nature,communique=_u(c,n,"vss_signalement",c.jour)<(.8 if e.get("prevention") else .4))
    if not lire(c):return
    e=etat(c);e["dernier_jour"]=c.jour
    for uid,d in sorted(e["cas"].items()):
        if d["personne"] not in c.equipage:continue
        if d.get("origine")!="service" and not d["communique"] and _u(c,uid,"demande_aide",c.jour)<(.025 if e["prevention"] else .008):
            d.update(communique=True,etat="signalement")
            c.noter(f"{uid} : signalement confidentiel reçu.")
        if d["enquete"] and d["conclusion"] is None and c.jour-d.get("debut_enquete",c.jour)>=14 and not c.mission:
            d["conclusion"]="dossier transmis au port ; instruction externe non simulée"
            d["etat"]="transmis"

def besoin_soutien(c,n):
    return any(d["personne"]==n and d["soutien"] and c.jour-d.get("derniere_visite",-100)>=7 for d in lire(c).get("cas",{}).values())

def visite(c,n,qualite):
    if qualite<350:return
    for d in lire(c).get("cas",{}).values():
        if d["personne"]==n and d["soutien"] and c.jour-d.get("derniere_visite",-100)>=7:
            d["derniere_visite"]=c.jour;d["suivi"]+=1
            PSY.secouer(c,n,2)
            # Une consultation contribue à la récupération mais ne supprime
            # ni les séquelles ni le risque de trouble post-traumatique.

def repos_protection(c,n):
    return any(d["personne"]==n and d["protection"] and d.get("accord_repos") and c.jour<d.get("repos_jusqua",0) for d in lire(c).get("cas",{}).values())

def vue(c):
    return [{"id":uid,"jour":d["jour"],"etat":d["etat"],"soutien":d["soutien"],
             "protection":d["protection"],"enquete":d["enquete"],"conclusion":d["conclusion"]}
            for uid,d in sorted(lire(c).get("cas",{}).items()) if d["communique"]]

def commander(c,action,uid=None):
    if action=="prevention":
        etat(c)["prevention"]=True
        return "Politique de prévention et canal confidentiel de signalement instaurés."
    d=lire(c).get("cas",{}).get(uid)
    if not d or not d["communique"]:raise Interdit("Aucun signalement communiqué sous cette référence.")
    if action=="soutien":d["soutien"]=True
    elif action=="protection":
        d["protection"]=True;d["repos_jusqua"]=max(d.get("repos_jusqua",0),c.jour+7)
    elif action=="enquete":
        d["enquete"]=True;d.setdefault("debut_enquete",c.jour)
    else:raise Interdit("vss prevention | soutien ID | protection ID | enquete ID")
    return "Demande enregistrée ; confidentialité, présomption d'innocence et suivi maintenus."


def reprendre_service(c,fait,*,communique=False):
    """Associe une plainte historique à un dossier unique, sans redoubler le choc."""
    uid=fait.get("protection_id")
    if uid not in lire(c).get("cas",{}):
        uid=signalement(c,fait["victime"],"violence_sexiste",origine="service")
        if not uid:return
        fait["protection_id"]=uid
    d=etat(c)["cas"][uid]
    if communique:d.update(communique=True,etat="signalement")
def repare_service(c,faute):
    uid=faute.get("protection_id")
    d=lire(c).get("cas",{}).get(uid)
    if d:d.update(etat="traitement disciplinaire",conclusion="Mesure disciplinaire constatée.")
