"""Infrastructure médicale : les machines et stocks existants restent propriétaires.
Les paramètres sont ceux d'un jeu, non des protocoles cliniques.
"""
from . import sante as SA, objets_bord as OB, immunologie as IM, hematologie as HEM

MACHINES = {
    "analyse_medicale": ("Analyseur biologique", 0.08, 3, 12, 1, 0.5),
    "imagerie_medicale": ("Imagerie multimodale", 0.30, 8, 24, 5, 3),
    "bloc_medical": ("Bloc opératoire compact", 0.25, 8, 24, 4, 2),
    "ventilation_medicale": ("Ventilateur médical", 0.08, 3, 12, 1, .5),
    "reeducation_medicale": ("Station de rééducation instrumentée", 0.18, 5, 16, 2, 1),
}
def _distance(a,b):
    return sum(abs(x-y) for x,y in zip(a,b)) if len(a)==len(b) else 10**9


def _appareils(c, type_, nom=None):
    """Identité stable de l'objet réel, pas une capacité virtuelle d'hôpital."""
    sim = getattr(c, "bord3d", None)
    if sim is not None:
        personne = sim.plan.gens.get(nom) if nom else None
        if nom is not None and personne is None:
            return []
        return sorted("3d:"+str(uid) for uid, m in sim.machines.items()
                      if m.objet.type == type_ and m.objet.etat >= 500 and m.service >= .8
                      and sim.respirable(m.case)
                      and (personne is None or sim.zone_case.get(personne.case) is not None
                           and sim.zone_case.get(personne.case) == sim.zone_case.get(m.case)
                           and _distance(personne.case,m.case) <= 1))
    personne = ((c.vie.get("quarts") or {}).get("gens") or {}).get(nom)
    return sorted("2d:"+",".join(map(str, case)) for case, t in c.vaisseau.tuiles()
                  if t["type"] == type_ and t["etat"] >= 500
                  and (personne is None or _distance(tuple(personne["case"]),tuple(case)) <= 1))


MODES_ANALYSE = ("groupage","antibiogramme","bilan_organes")


def _libre(c, uid, nom):
    prise = c.vie.get("medical_appareils", {}).get(uid)
    if not prise or prise["patient"] == nom:
        return True
    p = SA.corps(c, prise["patient"])
    return not p or p["decede"] or p.get("hors_bord") or (
        prise["mode"] != "respiratoire" and prise["mode"] not in MODES_ANALYSE
        and not prise.get("procedure") and prise["jusqua"] <= p["minute"])


def disponible(c, type_, nom=None):
    return any(_libre(c, uid, nom) for uid in _appareils(c, type_, nom))


def reserver(c, type_, nom, duree, *, mode="examen", effet=0):
    p = SA.corps(c, nom)
    if not p or p["decede"] or p.get("hors_bord"):
        return None
    candidats = _appareils(c, type_, nom)
    prises = c.vie.get("medical_appareils", {})
    deja = next((uid for uid in candidats if prises.get(uid, {}).get("patient") == nom
                 and prises[uid]["mode"] == mode), None)
    if deja and (prises[deja].get("procedure") or prises[deja]["mode"] in ("respiratoire",*MODES_ANALYSE)):
        return deja  # une visite ne réinitialise pas une procédure en cours
    def admissible(u):
        prise=prises.get(u,{})
        if prise.get("patient")==nom and (prise.get("procedure") or prise.get("mode") in ("respiratoire",*MODES_ANALYSE)):
            return False
        return _libre(c,u,nom)
    uid = deja or next((u for u in candidats if admissible(u)), None)
    if uid is None:
        return None
    prises = c.vie.setdefault("medical_appareils", {})
    prises[uid] = {"patient": nom, "type": type_, "mode": mode,
                   "jusqua": p["minute"] + max(1, int(duree)), "effet": effet}
    return uid


PHASES = {"chirurgie": (("preparation",15),("intervention",60),("surveillance",30)),
          "installation_respiratoire": (("preparation",5),("connexion",5)),
          "reeducation": (("seance",30),),
          "transfusion": (("preparation",10),("administration",30),("surveillance",15))}

def procedure(c, type_, nom, soignant, mode, effet, cible=None):
    """Le médecin et le patient doivent rester au poste de soin ; aucun acte
    invasif n'est appliqué avant sa phase d'intervention.
    """
    if mode not in PHASES or not soignant or en_cours(c,soignant):
        return None
    if not _ensemble(c,nom,soignant):
        return None
    uid=reserver(c,type_,nom,sum(t for _,t in PHASES[mode]),mode=mode,effet=effet)
    if not uid:
        return None
    p=SA.corps(c,nom)
    prise=c.vie["medical_appareils"][uid]
    if prise.get("procedure"):
        return None  # ne remplace jamais le soignant ni le temps déjà joué
    prise["procedure"]={"soignant":soignant,"cible":cible,"index":0,
                       "reste":PHASES[mode][0][1],"minute":p["minute"],
                       "phase":PHASES[mode][0][0]}
    return uid

def en_cours(c,soignant,nom=None):
    return next((uid for uid,p in sorted(c.vie.get("medical_appareils",{}).items())
                 if p.get("procedure",{}).get("soignant")==soignant
                 and (nom is None or p["patient"]==nom)),None)

def _ensemble(c,patient,soignant):
    if patient==soignant:
        return False
    gens=((c.vie.get("quarts") or {}).get("gens") or {})
    a,b=gens.get(patient),gens.get(soignant)
    if a is None or b is None:
        return False
    for nom in (patient, soignant):
        corps = SA.corps(c, nom)
        if not corps or corps["decede"] or corps.get("hors_bord"):
            return False
    from . import aptitudes as AP
    if AP.urgent(c,soignant) or AP.facteur(c,soignant,"soigner")<=0:
        return False
    sim = getattr(c, "bord3d", None)
    if sim is None:
        return _distance(tuple(a["case"]), tuple(b["case"])) <= 1
    from . import bord3d as B3
    ici = B3.case_volume(c, b["case"])
    cible = B3.case_volume(c, a["case"])
    if ici is None or cible is None:
        return False
    if ici == cible:
        return ici in sim.plan.cases and sim.plan.cases[ici].accessible
    # Pouvoir commander une porte ne permet pas de toucher à travers elle.
    return (sim.plan.libre(ici, cible) and sim.portes.get(ici, True)
            and sim.portes.get(cible, True))

def _sterile(c,soignant):
    gens=((c.vie.get("quarts") or {}).get("gens") or {})
    g=gens.get(soignant)
    if g is None:
        return False
    piles=[p for p in OB.etat(c)["piles"] if p["objet"]=="boite_pansements" and p["etat"]>=500
           and _distance(tuple(p["case"]),tuple(g["case"]))<=1]
    return bool(piles and OB.retirer(c,min(piles,key=lambda p:p["id"]),1)==1)

def _trace_procedure(p,mode,etat):
    p.setdefault("suivi_medical",{}).setdefault("procedures",[]).append(
        {"minute":p["minute"],"mode":mode,"etat":etat})

def _transfusion_intervalle(p,proc,minutes):
    """Une poche payée, distribuée au fil de sa phase d'administration.
    Le reliquat non administré lors d'une interruption n'est pas recréé.
    Les anciennes sauvegardes sans volume_delivre n'avaient rien administré
    avant la fin de la phase ; leur volume restant est toujours borné.
    """
    if minutes<=0:return
    planifie=min(max(0.,250.-proc.get("volume_planifie",0.)),250.*minutes/30.)
    if planifie<=0:return
    proc["volume_planifie"]=proc.get("volume_planifie",0.)+planifie
    volume=HEM.apport(p,proc["cible"],proc.get("qualite_poche",0),volume_max=planifie)
    proc["volume_delivre"]=proc.get("volume_delivre",0.)+volume

def _journal_transfusion(p,proc,etat):
    if proc.get("transfusion_journalisee"):return
    proc["transfusion_journalisee"]=True
    if proc.get("volume_delivre",0)>0:
        p["journal"].append({"type":"transfusion","minute":p["minute"],"objet":proc["cible"],
                              "volume_jeu_ml":proc["volume_delivre"],"etat":etat})


def _clore_procedure(c, uid, prise, patient, etat):
    procedure = prise["procedure"]
    if patient:
        if prise["mode"] == "transfusion":
            _journal_transfusion(patient, procedure, etat)
        _trace_procedure(patient, prise["mode"], etat)
    soignant = (c.vie.get("quarts") or {}).get("gens", {}).get(procedure["soignant"], {})
    ordre = soignant.get("ordre") or {}
    if ordre.get("quoi") == "soigner" and ordre.get("procedure") == uid:
        ordre["issue_procedure"] = etat


def interrompre_avance_agregee(c, minute):
    """Un rattrapage physiologique ne certifie pas du temps passé à un appareil."""
    prises = c.vie.get("medical_appareils", {})
    for uid, prise in sorted(list(prises.items())):
        if not prise.get("procedure"):
            continue
        patient = SA.corps(c, prise["patient"])
        if patient and patient["minute"] >= minute:
            continue
        _clore_procedure(c, uid, prise, patient, "interrompue")
        prises.pop(uid)


def _avancer_procedure(c,uid,prise,p):
    proc=prise["procedure"]
    mode=prise["mode"]
    nom=prise["patient"]
    soignant=proc["soignant"]
    g=((c.vie.get("quarts") or {}).get("gens") or {}).get(soignant,{})
    ordre=g.get("ordre") or {}
    if not _ensemble(c,nom,soignant) or ordre.get("quoi")!="soigner" or ordre.get("cible")!=nom:
        _clore_procedure(c, uid, prise, p, "interrompue")
        return False
    elapsed=max(0,p["minute"]-proc["minute"])
    proc["minute"]=p["minute"]
    phases=PHASES[mode]
    while elapsed>=proc["reste"]:
        elapsed-=proc["reste"]
        phase=proc["phase"]
        if mode=="chirurgie" and phase=="preparation":
            from . import hygiene as HY
            HY.instrument(c,uid,nom,sterile=_sterile(c,soignant))
        if mode=="chirurgie" and phase=="intervention":
            r=SA.traiter(c,nom,proc["cible"],"chirurgie",p["minute"],effet=prise["effet"])
            _trace_procedure(p,mode,"acte effectue" if r["applique"] else "acte refuse")
        if mode=="installation_respiratoire" and phase=="connexion":
            SA.assistance(c,nom,"respiratoire",p["minute"],duree=60,effet=prise["effet"])
            _clore_procedure(c, uid, prise, p, "connecte")
            prise.pop("procedure")
            prise["mode"]="respiratoire"
            prise["jusqua"]=p["minute"]+60
            return True
        if mode=="transfusion" and phase=="administration":
            _transfusion_intervalle(p,proc,proc["reste"])
            _trace_procedure(p,mode,"poche administree" if proc.get("volume_delivre",0)>0 else "acte refuse")
            _journal_transfusion(p,proc,"administration terminee")
        if mode=="reeducation" and phase=="seance":
            from . import physiologie as PH
            programme=programme_reeducation(c,nom)
            for objectif,detail in sorted(programme.items()):
                PH.rehabiliter(p,detail["domaine"],30/max(1,len(programme)),prise["effet"],cible=detail["capacite"])
                p.setdefault("reeducation_objectifs",{}).setdefault(objectif,0.)
                p["reeducation_objectifs"][objectif]+=30/max(1,len(programme))
        proc["index"]+=1
        if proc["index"]>=len(phases):
            _clore_procedure(c, uid, prise, p, "terminee")
            return False
        proc["phase"],proc["reste"]=phases[proc["index"]]
    if mode=="transfusion" and proc["phase"]=="administration":
        _transfusion_intervalle(p,proc,elapsed)
    proc["reste"]-=elapsed
    return True

def actualiser(c, minutes=1):
    """Surveillance liée aux appareils réels : coupure, déplacement ou panne
    interrompent immédiatement l'assistance. Les examens gardent une durée."""
    prises = c.vie.get("medical_appareils", {})
    for uid, prise in sorted(list(prises.items())):
        nom = prise["patient"]
        p = SA.corps(c, nom)
        valide = bool(p and not p["decede"] and not p.get("hors_bord")
                      and uid in _appareils(c, prise["type"], nom))
        ventilation = prise["mode"] == "respiratoire"
        if prise.get("procedure"):
            if not valide:
                _clore_procedure(c, uid, prise, p, "appareil indisponible")
                prises.pop(uid, None)
            elif not _avancer_procedure(c,uid,prise,p):
                prises.pop(uid,None)
            continue
        if valide and prise["mode"]=="groupage" and p["minute"]>=prise["jusqua"]:
            if p.get("groupe_sanguin") in HEM.POCHES.values():
                p.setdefault("suivi_medical",{})["groupe_confirme"]={"groupe":p["groupe_sanguin"],"minute":p["minute"]}
            prises.pop(uid,None)
            continue
        if valide and prise["mode"] in ("antibiogramme","bilan_organes") and p["minute"]>=prise["jusqua"]:
            echantillon=prise.get("echantillon")
            if echantillon is not None:
                if prise["mode"]=="antibiogramme":
                    resultat=IM.enregistrer_antibiogramme(p,echantillon["cible"],echantillon["action"],echantillon["sensibilite"],p["minute"])
                    resultat["prelevement"]=echantillon["minute"]
                else:
                    p.setdefault("suivi_medical",{})["bilan_organes"]={**echantillon,"resultat_minute":p["minute"]}
                    p["journal"].append({"type":"bilan_organes","minute":p["minute"]})
                suivi=p.setdefault("suivi_medical",{})
                plan=suivi.get("plan_soins")
                if plan is not None:plan["prochain_controle"]=min(plan["prochain_controle"],p["minute"])
            prises.pop(uid,None)
            continue
        if not valide or (not ventilation and p["minute"] >= prise["jusqua"]):
            if ventilation and p and not p["decede"]:
                SA.arreter_assistance(c, nom, "respiratoire", p["minute"])
            prises.pop(uid, None)
            continue
        if ventilation:
            if SA._respiration(p, sans_assistance=True) >= 750:
                SA.arreter_assistance(c, nom, "respiratoire", p["minute"])
                prises.pop(uid, None)
                continue
            support = p.get("supports", {}).get("respiratoire")
            if not SA._actif(support, p["minute"]):
                SA.assistance(c, nom, "respiratoire", p["minute"], duree=max(60,int(minutes)), effet=prise["effet"])
            else:
                support["jusqua"] = max(support["jusqua"], p["minute"]+max(60,int(minutes)))
            prise["jusqua"] = p["minute"]+max(60,int(minutes))
            suivi = p.setdefault("suivi_medical", {})
            # Mesure instrumentale, pas une visite médicale ni un diagnostic public.
            suivi["mesure"] = {"minute":p["minute"], "oxygene":p["oxygenation"],
                               "respiration":SA.capacites(c,nom)["respiration"]}


def materiel(c, categorie, lit, nom=None):
    type_ = "analyse_medicale" if categorie in ("infection", "maladie", "exposition") else "imagerie_medicale"
    return 950 if disponible(c, type_, nom) else 700 if lit else 300


def examen(c, categorie, lit, nom):
    type_ = "analyse_medicale" if categorie in ("infection", "maladie", "exposition") else "imagerie_medicale"
    return 950 if reserver(c, type_, nom, 15) else 700 if lit else 300

PHARMACIE = {"analgesie":"antalgiques", "antibiotique":"antibiotiques", "antiviral":"antiviraux", "antifongique":"antifongiques"}
OBJETS_MEDICAUX = frozenset(PHARMACIE.values()) | {"medicaments"} | frozenset(HEM.POCHES) | frozenset(IM.VACCINS)


def seuil_stock(objet):
    return 700 if objet in HEM.POCHES or objet in IM.VACCINS else 300


def objets_action(action):
    # Le kit historique est un ensemble scellé d’une dose de chaque famille ;
    # une seule utilisation consomme le kit, pour conserver les vieilles sauvegardes.
    if action in HEM.POCHES or action in IM.VACCINS:return (action,)  # aucun kit ne remplace un produit spécifique
    return (PHARMACIE[action], "medicaments") if action in PHARMACIE else ("medicaments",)


def indications(c, nom):
    p = SA.corps(c,nom)
    if not p or p["decede"]:
        return []
    actions = [SA.AGENTS[i["agent"]]["traitement"] for i in p["infections"]
               if not i["resolue"] and not SA._actif(i.get("traitement"),p["minute"])
               and p["diagnostics"].get(i["id"],{}).get("confirme") and IM.indication_antimicrobienne(p,i,SA.AGENTS[i["agent"]])]
    if SA._douleur(p) >= SEUIL_ANTALGIE and not SA._actif(p["analgesie"],p["minute"]):
        actions.append("analgesie")
    # La prévention n'est proposée qu'après une visite et si une unité a été achetée.
    stocks=(c.vie.get("quarts") or {}).get("objets",{}).get("piles",[])
    vaccines=[v for v in vaccins_eligibles(p) if any(x["objet"]==v and x["nombre"]>0 and x["etat"]>=seuil_stock(v) for x in stocks)]
    return indications_transfusion(c,nom)+actions+vaccines


def choix_stock(c,nom):
    actions = indications(c,nom)
    for action in actions:
        for objet in objets_action(action):
            if any(p["objet"]==objet and p["etat"]>=seuil_stock(objet) and p["nombre"]>0 for p in OB.etat(c)["piles"]):
                return objet
    return None

SEUIL_ANTALGIE = 100  # douleur sur l’échelle de jeu 0–1000


class Doses:
    """Une seule provenance : objet porté OU stock abstrait explicite.
    Le trajet réel des quarts ne peut jamais débiter une seconde pile.
    """
    def __init__(self, c, autorise, *, porteur=None):
        self.c, self.autorise, self.porteur = c, bool(autorise), porteur

    def disponible(self, action=None):
        if not self.autorise:
            return False
        if self.porteur is not None:
            p = self.porteur.get("porte") or {}
            return p.get("objet") in (objets_action(action) if action else OBJETS_MEDICAUX) and p.get("nombre",0)>=1 and p.get("etat",1000)>=seuil_stock(p.get("objet"))
        return self._pile(action) is not None

    def _pile(self, action):
        objets = objets_action(action) if action else ("medicaments",)
        for objet in objets:
            piles = [p for p in OB.etat(self.c)["piles"] if p["objet"]==objet and p["nombre"]>0 and p["etat"]>=seuil_stock(objet)]
            if piles:
                return min(piles,key=lambda p:(p["etat"],p["id"]))
        return None

    def consommer(self, action=None):
        if not self.disponible(action):
            return False
        if self.porteur is not None:
            p = self.porteur["porte"]
            p["nombre"] -= 1
            if not p["nombre"]:
                self.porteur["porte"] = None
            return True
        return OB.retirer(self.c,self._pile(action),1)==1

    def administrer(self, nom, cible, action, minute, *, effet, duree=180):
        if not self.disponible(action):
            return False
        etat = self.porteur["porte"].get("etat",1000) if self.porteur is not None else self._pile(action)["etat"]
        r = SA.traiter(self.c, nom, cible, action, minute, effet=max(1,int(effet*etat/1000)), duree=duree)
        if not r["applique"]:
            return False
        if not self.consommer(action):
            raise RuntimeError("Dose administrée sans provenance")
        return True


def premiers_secours(c, nom, qualite):
    """À portée de la victime, avant le reste de l'examen."""
    p = SA.corps(c, nom)
    if not p or p["decede"]:
        return []
    minute = p["minute"]
    actes = []
    for fiche in p["lesions"]:
        externe, _ = SA._debits(p, fiche)
        if externe > .05 and fiche["ouvert"] and not SA._actif(fiche["compression"], minute):
            if SA.traiter(c, nom, fiche["id"], "compression", minute, effet=max(200,qualite))["applique"]:
                actes.append("compression")
    return actes


def traiter(c, nom, qualite, lit, medicament, *, doses=None, soignant=None):
    p = SA.corps(c, nom)
    if not p or p["decede"]:
        return []
    minute = p["minute"]
    actes = premiers_secours(c, nom, qualite)
    doses = doses if doses is not None else Doses(c, medicament)
    # Assistance respiratoire prioritaire avant transfusion.
    if lit and SA._respiration(p,sans_assistance=True)<650 and not SA._actif(p.get("supports",{}).get("respiratoire"),minute):
        if procedure(c,"ventilation_medicale",nom,soignant,"installation_respiratoire",qualite):
            return actes+["ventilation en installation"]
    # Une hémorragie interne identifiée et opérable doit être maîtrisée.
    # Éviter la répétition de transfusions qui mobilisent indéfiniment le bloc.
    if lit and qualite>=500:
        lesions=sorted((l for l in p["lesions"] if not l["chirurgie"]
                        and p["diagnostics"].get(l["id"],{}).get("confirme")
                        and SA._debits(p,l)[1]>.05),
                       key=lambda l:(-SA._debits(p,l)[1],l["id"]))
        if lesions and procedure(c,"bloc_medical",nom,soignant,"chirurgie",qualite,lesions[0]["id"]):
            return actes+["chirurgie programmee"]
    if lit and qualite>=500 and debut_transfusion(c,nom,soignant,doses,qualite):
        return actes+["transfusion en preparation"]
    for fiche in p["infections"]:
        if fiche["resolue"] or not p["diagnostics"].get(fiche["id"], {}).get("confirme"):
            continue
        action = SA.AGENTS[fiche["agent"]]["traitement"]
        if action and IM.indication_antimicrobienne(p,fiche,SA.AGENTS[fiche["agent"]]) and not SA._actif(fiche.get("traitement"), minute):
            if doses.administrer(nom, fiche["id"], action, minute, duree=1440, effet=qualite):
                actes.append(action)
    for fiche in p["lesions"]:
        if not p["diagnostics"].get(fiche["id"], {}).get("confirme"):
            continue
        if "os" in fiche["tissus"] and not fiche["immobilise"] and fiche["tissus"]["os"]["vivant"] > 0:
            if SA.traiter(c, nom, fiche["id"], "immobilisation", minute, effet=qualite)["applique"]:
                actes.append("immobilisation")

    if SA._douleur(p) >= SEUIL_ANTALGIE and not SA._actif(p["analgesie"], minute):
        if doses.administrer(nom, None, "analgesie", minute, effet=qualite):
            actes.append("analgesie")
    # Convention de jeu : les stocks vaccinaux achetés autorisent une campagne
    # de prévention du service ; un refus individuel enregistré reste respecté.
    f=getattr(c,"capitaine",{}) if soignant==getattr(c,"capitaine",{}).get("nom") else getattr(c,"equipage",{}).get(soignant,{})
    if f.get("specialite")=="medecine" and qualite>=500 and not actes and not en_cours(c,soignant):
        for vaccin in vaccins_eligibles(p):
            if doses.consommer(vaccin) and IM.enregistrer_vaccination(p,vaccin):
                actes.append(vaccin)
                break
    return actes


def reeduquer(c, nom, domaine, minutes, qualite, *, cible=None):
    """Séance au poste réel ; compensation, jamais suppression d'une nécrose."""
    from . import physiologie as PH
    if not reserver(c, "reeducation_medicale", nom, minutes, mode="reeducation"):
        return False
    p = SA.corps(c, nom)
    if not p or p["decede"]:
        return False
    return PH.rehabiliter(p, domaine, minutes, qualite,cible=cible)


def programme_reeducation(c,nom):
    """Objectifs par fonction déficitaire, à partir de l’examen et des capacités.
    Aucun programme de rééducation d'un sujet sain ni d'un patient instable.
    """
    from . import aptitudes as AP
    p=SA.corps(c,nom)
    if not p or p["decede"] or AP.urgent(c,nom):
        return {}
    cap=SA.capacites(c,nom)
    objectifs={}
    if cap["mobilite"]<800 or cap["equilibre"]<800:
        objectifs["marche"]={"domaine":"fonctionnel","capacite":"mobilite","cible":800}
    if cap["manipulation"]<800:
        objectifs["dexterite"]={"domaine":"fonctionnel","capacite":"manipulation","cible":800}
    if cap["communication"]<800:
        objectifs["langage"]={"domaine":"neurologique","capacite":"communication","cible":800}
    if cap["memoire"]<800 or cap["cognition"]<800:
        objectifs["cognition"]={"domaine":"neurologique","capacite":"cognition","cible":800}
    if p.get("densite_osseuse",1000)<900:
        objectifs["osseux"]={"domaine":"osseux","capacite":"mobilite","cible":900}
    if p.get("protheses"):
        objectifs["prothese"]={"domaine":"technologique","capacite":"manipulation","cible":800}
    if objectifs:
        fiche=(getattr(c,"equipage",{}) or {}).get(nom,{})
        poste={"medecine":"soigner","machines":"reparer","pilotage":"pilotage","transmissions":"radio"}.get(fiche.get("specialite"))
        if poste:
            objectifs["poste"]={"domaine":"professionnel","capacite":poste,"cible":800}
    return objectifs


def seance_personnalisee(c,nom,minutes,qualite):
    p=SA.corps(c,nom)
    programme=programme_reeducation(c,nom)
    if not programme or not p:
        return []
    p["programme_reeducation"]=programme
    faits=[]
    for objectif, detail in sorted(programme.items()):
        duree=minutes/len(programme)
        if reeduquer(c,nom,detail["domaine"],duree,qualite,cible=detail["capacite"]):
            suivi=p.setdefault("reeducation_objectifs",{})
            suivi[objectif]=suivi.get(objectif,0.)+duree
            faits.append(objectif)
    return faits


def score_lit(c,nom,case):
    """Préférer un lit réellement proche de la machine indiquée. Ne déplace
    jamais un patient dont le capitaine a choisi la place."""
    p=SA.corps(c,nom)
    if not p or p["decede"]:
        return 0
    types=[]
    if SA._respiration(p,sans_assistance=True)<650:
        types.append("ventilation_medicale")
    if HEM.besoin(p) or any(SA._debits(p,l)[1]>.05 and not l["chirurgie"] and p["diagnostics"].get(l["id"],{}).get("confirme") for l in p["lesions"]):
        types.append("bloc_medical")
    if not types:
        return 0
    return sum(1 for k,t in c.vaisseau.tuiles() if t["type"] in types and t["etat"]>=500 and _distance(tuple(case),tuple(k))<=1)


FAMILLES_PHARMACIE = ("medicaments", "antibiotiques", "antalgiques", "antiviraux", "antifongiques",
                     "supplements_nutritionnels", "boite_pansements", "contraceptifs", "lait_infantile",
                     *HEM.POCHES, *IM.VACCINS)


def _releve_local(c, source):
    """Le médecin relève les stocks et équipements à portée du poste où il répond."""
    from . import infirmerie as INF, quarts as Q
    q = c.vie["quarts"]
    plan = Q.Plan(c)
    ici = tuple(q["gens"][source]["case"])
    proches = {ici, *plan.voisines(ici)}
    piles = [p for p in (q.get("objets") or {}).get("piles", ())
             if "case" in p and tuple(p["case"]) in proches]
    stocks=[{"id":k,"nom":OB.fiche(k).nom,"nombre":sum(p["nombre"] for p in piles if p["objet"]==k),
             "utilisable":sum(p["nombre"] for p in piles if p["objet"]==k and p["etat"]>=seuil_stock(k)),
             "prix":OB.PRIX.get(k)} for k in FAMILLES_PHARMACIE if any(p["objet"] == k for p in piles)]
    sim=getattr(c,"bord3d",None)
    appareils=[]
    types={"dosimetre_medical","hygrometre_medical","analyse_medicale","imagerie_medicale","bloc_medical","ventilation_medicale","reeducation_medicale"}
    if sim:
        mesures=(c.vie.get("rayonnement_bord") or {}).get("mesures",{})
        for uid,m in sorted(sim.machines.items()):
            case = getattr(c, "cases_chantier", {}).get(tuple(m.case))
            if m.objet.type not in types or case not in proches:
                continue
            actif=m.objet.etat>=500 and m.service>=.8
            item={"id":str(uid),"nom":m.objet.nom,"type":m.objet.type,"case3d":list(m.case),
                  "case":list(case),"actif":actif}
            if actif and m.objet.type=="hygrometre_medical":
                hr=sim.humidite_relative(m.case)
                if hr is not None:item["mesure"]={"valeur":round(100*hr,1),"unite":"% HR"}
            if actif and m.objet.type=="dosimetre_medical" and str(uid) in mesures:
                d=mesures[str(uid)]
                item["mesure"]={"valeur":d["debit_mgy_j"],"unite":"mGy/j","minute":d["minute"]}
            appareils.append(item)
    return {"infirmerie": {"lits": sum(k in proches for k in INF.lits(plan)),
                           "poses": sum(k in proches for k, _ in plan.tuiles.get("medical", ()))},
            "stocks": stocks, "appareils": appareils, "emplacement_releve": list(ici)}

def acheter(c,objet,nombre):
    return OB.commander_pharmacie(c, objet, nombre)


def _rapport_recu(c):
    from . import temoignages as TEM
    recus = TEM.rapports_recus(c, "medical")
    return recus[-1] if recus else {}


def vue_bord(c):
    """Copie des seuls renseignements effectivement reçus par ce capitaine.
    L'actualisation d'une interface ne constitue pas un acte de connaissance.
    """
    from copy import deepcopy
    from . import temoignages as TEM
    if not c.vie.get("quarts"):
        return None
    d = deepcopy(_rapport_recu(c))
    if not d:
        d={"infirmerie":{"lits":0,"poses":0,"patients":[]},"stocks":[],"appareils":[],
           "diagnostics":{},"nutrition":{},"source":None,"jour":None,"minute":None}
    d["statut"] = "inconnu"
    if d["source"]:
        d["statut"] = "rapporté" if d.get("jour") == c.jour and TEM.du_bord(c, d) else "périmé"
    d["achat"] = OB.sources_pharmacie(c) is not None
    d["offre"] = [{"id": k, "nom": OB.fiche(k).nom, "prix": OB.PRIX[k]}
                  for k in FAMILLES_PHARMACIE if k in OB.PRIX and k != "medicaments"] if d["achat"] else []
    return d

def diagnostics_connus(c,nom):
    from copy import deepcopy
    return deepcopy(_rapport_recu(c).get("diagnostics", {}).get(nom))


def avis_psychologique_connu(c, nom):
    avis = _rapport_recu(c).get("avis_psychologiques", {}).get(nom)
    return avis["texte"] if avis else None


def repos_signales(c):
    rapport = _rapport_recu(c)
    return {p["nom"]: p["jours"] for p in rapport.get("infirmerie", {}).get("patients", ())}

def demander_rapport(c, medecin=None):
    """Un échange explicite avec un médecin joignable transmet un instantané.
    Les dossiers individuels restent soumis à la politique médicale canonique ;
    ni un ordre du capitaine ni une lecture de la vue ne crée un consentement.
    """
    from . import quarts as Q, infirmerie as INF, horloge as HOR, temoignages as TEM
    from .vaisseau import Interdit
    from copy import deepcopy
    q=c.vie.get("quarts")
    if not q:raise Interdit("Le service médical n'est pas actif.")
    chef=c.capitaine["nom"]
    if SA.capacites(c, chef)["communication"] < 500:
        raise Interdit("Vous ne pouvez pas recevoir un compte rendu maintenant.")
    candidats = [n for n in q["gens"] if (medecin is None or n == medecin)
                 and Q._fiche(c, n).get("specialite") == "medecine"]
    prioritaire=c.postes.get("medecin")
    candidats.sort(key=lambda n:(n!=prioritaire,n))
    source=None
    for n in candidats:
        corps=SA.corps(c,n)
        if not corps or corps["decede"] or corps.get("hors_bord") or SA.capacites(c,n)["communication"]<500:
            continue
        moyen, delai = Q.canal(c, n)
        if delai == 0 and moyen in ("lui-même", "de vive voix", "intercom"):
            source=n
            break
    if source is None:
        raise Interdit("Aucun médecin joignable. Faites venir le médecin ou rétablissez les communications.")
    d = _releve_local(c, source)
    diagnostics={}
    constats, avis_psychologiques = {}, {}
    nutrition={}
    patients=[]
    from . import repas as RP, familles as FAM, psyche as PSY
    date = HOR.instant_du_pas(c)
    for n in sorted(set(q["gens"]) | set(FAM.presents(c))):
        p=SA.corps(c,n)
        if not p:continue
        if n!=chef and not SA._acces_diagnostics(c,n,"commandement",int(p["minute"])):
            continue
        # Un diagnostic existe seulement s'il a été enregistré par un examen.
        connus=INF.diagnostics(c,n)
        if connus:
            diagnostics[n]=list(connus)
            constats[n] = INF.constats_diagnostic(p)
        avis = PSY.avis_clinique(c, n)
        if avis:
            avis_psychologiques[n] = avis
        # Reprendre uniquement les valeurs enregistrées à l’examen, jamais les
        # carences et lésions actuelles calculées en coulisse depuis cet examen.
        ns=(c.vie.get("repas") or {}).get("gens",{}).get(n,{})
        mesures={k:{"nom":RP.NUTRIMENTS[k]["nom"],"gravite":v["gravite"],"jour":v["jour"]}
                 for k,v in ns.get("diagnostics",{}).items() if k in RP.NUTRIMENTS}
        if mesures:nutrition[n]=mesures
        r=p.get("suivi_medical",{}).get("rapport_patient")
        if r:
            r=deepcopy(r);r["vu"]=r.get("jour")==c.jour
            patients.append(r)
        if connus or mesures or r or avis:
            conf = SA._conf(c)
            consent = conf["consentements"].get(n, {}).get("commandement")
            conf["journal"].append({"nom": n, "canal": "commandement", "minute": date // 60,
                                    "diagnostics": bool(connus) or bool(avis), "source": source, "destinataire": chef,
                                    "motif": "dossier propre" if n == chef else "consentement" if consent else "indiscrétion"})
    d["infirmerie"]["patients"]=patients
    d.update(diagnostics=diagnostics, constats=constats, avis_psychologiques=avis_psychologiques,
             nutrition=nutrition, source=source,
             auteur=source, capitaine=chef, canal=moyen, date=date,
             jour=c.jour, minute=q["minute"])
    TEM.recevoir_rapport(c, "medical", d)
    return vue_bord(c)

def orientation_clinique(s):
    """Hypothèses du médecin à partir des signes observés uniquement.
    Ni diagnostic confirmé, ni connaissance automatiquement transmise au capitaine.
    """
    signes=set(s.get("symptomes",()))
    pistes=[]
    if s.get("saignement",0)>=2 or s.get("paleur"):
        pistes.append("perte_sanguine_ou_anemie")
    if s.get("essoufflement"):
        pistes.append("atteinte_respiratoire_ou_circulatoire")
    if signes & {"diarrhee","diarrhee_aqueuse","diarrhee_sanglante","vomissements","crampes"}:
        pistes.append("syndrome_digestif")
    if s.get("fievre"):pistes.append("syndrome_inflammatoire")
    if s.get("etat","conscient") not in ("conscient","deces"):
        pistes.append("trouble_conscience")
    return {"hypotheses":pistes,"recontrole_urgent":bool(s.get("saignement",0)==3 or s.get("essoufflement") or s.get("etat")=="inconscient"),
            "precautions_contact":bool("syndrome_digestif" in pistes)}

def demander_groupage(c,nom):
    p=SA.corps(c,nom)
    if not p or not HEM.besoin(p) or p.get("suivi_medical",{}).get("groupe_confirme"):return None
    if not p.get("groupe_sanguin"):return None
    return reserver(c,"analyse_medicale",nom,15,mode="groupage")


def indications_transfusion(c,nom):
    p=SA.corps(c,nom)
    if not p or not HEM.besoin(p):return []
    if any(x.get("patient")==nom and x.get("mode")=="transfusion" for x in c.vie.get("medical_appareils",{}).values()):return []
    groupe=p.get("suivi_medical",{}).get("groupe_confirme",{}).get("groupe")
    return HEM.choix(groupe)


def debut_transfusion(c,nom,soignant,doses,qualite):
    """Une poche réelle, à portée et compatible, utilisée pour une procédure
    réservée. Si une panne interrompt l'acte préparé, la poche est perdue.
    """
    if not soignant or qualite<500:return False
    for objet in indications_transfusion(c,nom):
        if not doses.disponible(objet):continue
        etat=doses.porteur["porte"].get("etat",1000) if doses.porteur is not None else doses._pile(objet)["etat"]
        if etat<700:continue
        uid=procedure(c,"bloc_medical",nom,soignant,"transfusion",qualite,objet)
        if not uid:return False
        if not doses.consommer(objet):
            c.vie["medical_appareils"].pop(uid,None)
            return False
        c.vie["medical_appareils"][uid]["procedure"]["qualite_poche"]=etat
        return True
    return False

def vaccins_eligibles(p):
    observation=p.get("suivi_medical",{}).get("observation")
    if not observation or observation.get("etat")!="conscient" or observation.get("fievre") or observation.get("symptomes"):
        return []
    if observation.get("saignement",0) or observation.get("essoufflement") or observation.get("douleur",0)>=SEUIL_ANTALGIE:
        return []
    return [v for v in IM.VACCINS if IM.vaccin_du(p,v)]

def plan_soins(c,nom,observation):
    """Recommandations après examen, échéances sur la minute existante."""
    p=SA.corps(c,nom)
    orientation=orientation_clinique(observation)
    controle=30 if orientation["recontrole_urgent"] else 120 if orientation["hypotheses"] else 7*1440
    besoins=[]
    if observation.get("essoufflement"):besoins.append("ventilation_medicale")
    if observation.get("saignement",0)>=3:besoins.append("bloc_medical")
    manque=[t for t in besoins if not disponible(c,t,nom)]
    return {"prochain_controle":p["minute"]+controle,
            "precautions_contact":orientation["precautions_contact"],
            "reevaluer_evacuation":orientation["recontrole_urgent"] and (bool(manque) or (not besoins and not disponible(c,"bloc_medical",nom) and not disponible(c,"ventilation_medicale",nom))),
            "equipements_a_verifier":manque}

def demander_antibiogramme(c,nom):
    """Prélèvement fictif sur un épisode identifié, analyse différée.
    Le médecin peut traiter empiriquement pendant le délai. Pas de lecture
    de la sensibilité réelle en dehors de l'analyseur réservé.
    """
    p=SA.corps(c,nom)
    if not p or p["decede"] or p.get("hors_bord"):return None
    mesures=p.get("suivi_medical",{}).get("antibiogrammes",{})
    for i in sorted(p["infections"],key=lambda i:i["id"]):
        if i["resolue"] or SA.AGENTS[i["agent"]].get("traitement")!="antibiotique":continue
        if not p["diagnostics"].get(i["id"],{}).get("confirme"):continue
        ancien=mesures.get(i["id"])
        # Un résultat ancien n'est pas réactualisé en silence. Refaire une
        # analyse si l'épisode reste présent après un nouveau traitement.
        if ancien:
            dernier=ancien.get("prelevement",ancien["minute"])
            nouveau=any(j.get("type")=="traitement" and j.get("cible")==i["id"]
                        and j.get("action")=="antibiotique" and j.get("applique")
                        and j["minute"]>dernier for j in p["journal"])
            if not nouveau or p["minute"]-ancien["minute"]<1440:continue
        uid=reserver(c,"analyse_medicale",nom,60,mode="antibiogramme")
        if not uid:return None
        prise=c.vie["medical_appareils"][uid]
        prise.setdefault("echantillon",{"cible":i["id"],"action":"antibiotique",
                         "sensibilite":IM.sensibilite(i,"antibiotique"),"minute":p["minute"]})
        return uid
    return None

def demander_bilan_organes(c,nom,observation):
    """Indices de jeu mesurés après un examen motivé, pas des unités cliniques."""
    p=SA.corps(c,nom)
    if not p or p["decede"] or p.get("hors_bord"):return None
    if not orientation_clinique(observation)["hypotheses"]:return None
    ancien=p.get("suivi_medical",{}).get("bilan_organes",{})
    if ancien and p["minute"]-ancien["minute"]<360:return None
    uid=reserver(c,"analyse_medicale",nom,30,mode="bilan_organes")
    if not uid:return None
    prise=c.vie["medical_appareils"][uid]
    if "echantillon" not in prise:
        ctx=SA._effets_contexte(p)
        prise["echantillon"]={"minute":p["minute"],
            "indices":{"rein":round(1000*ctx["clairance_renale"]),
                       "foie":round(1000*ctx["clairance_hepatique"]),
                       "globules":round(1000*p.get("masse_erythrocytaire",p["sang_ml"]/p["sang_total_ml"])),
                       "charge_acide":round(1000*p.get("charge_acide",0.)),
                       "desequilibre_electrolytique":round(1000*p.get("charge_electrolytique",0.)),
                       "desequilibre_glycemique":round(1000*p.get("desequilibre_glycemique",0.))}}
    return uid

def resultats_labo(p):
    """Copies textuelles de mesures acquises, à filtrer via la politique médicale."""
    suivi=p.get("suivi_medical",{})
    textes=[]
    for identifiant,m in sorted(suivi.get("antibiogrammes",{}).items()):
        # Le résultat reste lié à l'épisode qui a effectivement été identifié.
        d=p["diagnostics"].get(identifiant,{})
        if d.get("confirme"):
            agent=(d.get("details") or {}).get("agent","agent identifié")
            textes.append(f"Antibiogramme {agent} : {m['categorie']} (minute {m['minute']}).")
    b=suivi.get("bilan_organes")
    if b:
        indices=", ".join(f"{k} {v}/1000" for k,v in sorted(b["indices"].items()))
        textes.append(f"Bilan biologique (indices de jeu, minute {b['resultat_minute']}) : {indices}.")
    return textes
