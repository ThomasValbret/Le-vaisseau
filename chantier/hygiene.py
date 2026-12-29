"""Contamination agrégée, voies de transmission et risque par dose.
Pas de simulation de bactéries individuelles. Les infections vivent dans santé.
"""
from math import exp
from .histoire import tirage
from . import sante as SA

# Profils de transmission agrégés : poids relatifs de jeu, non doses infectieuses cliniques.
# Contact est conservé comme clé de sauvegarde des expositions fécales-orales et cutanées.
PROFILS = {
    "bacterie": {"contact":1., "plaie":1., "instrument":1., "survie":.65},
    "virus": {"air":1., "contact":.25, "survie":.45},
    "champignon": {"contact":.5,"plaie":.8,"air":.1,"survie":.8},
    "salmonella": {"contact":.7,"aliment":1.,"eau":.7,"survie":.7},
    "campylobacter": {"contact":.2,"aliment":1.,"eau":.5,"survie":.35},
    "e_coli_stec": {"contact":.8,"aliment":1.,"eau":.9,"survie":.75},
    "listeria": {"contact":.2,"aliment":1.,"survie":.85},
    "shigella": {"contact":1.,"aliment":.7,"eau":1.,"survie":.6,"classe_contagion":"forte"},
    "vibrio_cholerae": {"contact":.15,"aliment":.4,"eau":1.,"survie":.55},
    "clostridium_perfringens": {"aliment":1.,"survie":.9},
    "norovirus": {"contact":1.,"aliment":1.,"eau":.8,"survie":.9,"classe_contagion":"forte"},
    "hepatite_a": {"contact":.8,"aliment":1.,"eau":1.,"survie":.85},
    "candida": {"contact":.1,"plaie":.6,"instrument":.7,"survie":.5},
    "aspergillus": {"air":.8,"plaie":.1,"survie":.9},
    "hepatite_b": {"sang":1.,"instrument":1.,"survie":.8},
}


def profil(agent):
    return PROFILS.get(agent, PROFILS["bacterie"])


def dose_agent(c,nom,agent,dose,voie):
    if dose<=0 or agent not in SA.AGENTS:
        return
    e=etat(c)
    e["contacts"].setdefault(nom,0.)
    # Conserve le registre historique comme agrégat lisible, pas un deuxième risque.
    a=e.setdefault("agents_contacts",{}).setdefault(nom,{})
    a[agent]=a.get(agent,0.)+dose
    v=e.setdefault("doses_voies",{}).setdefault(nom,{}).setdefault(agent,{})
    v[voie]=v.get(voie,0.)+dose

def etat(c):
    return c.vie.setdefault("hygiene", {"locaux": {}, "contacts": {}, "dernier_jour": -1})

def lavage_moyen(manque):
    """Fraction d'une minute consacrée au lavage en mode agrégé, sans geste fictif."""
    return 15./1440 * (1.-max(0.,min(100.,manque))/100.)


def contact(c, nom, case, minutes, *, lavage=False, nettoyage=False, eau=1.0):
    """Compatibilité : un seul occupant. Pour un bord entier utiliser pas()."""
    pas(c, {nom: {"case": case, "lavage": lavage, "nettoyage": nettoyage}}, minutes, eau=eau)


def pas(c, activites, minutes, *, eau=1.0):
    """Échanges simultanés par case. Une minute canonique, quelle que soit la vitesse UI.

    Le dépôt de tous les occupants précède l'exposition de tous les occupants.
    Aucun micro-organisme individuel ; charge agrégée par agent et surface.
    """
    if minutes < 0 or int(minutes) != minutes:
        raise ValueError("Durée entière non négative requise")
    eau = min(1., max(0., eau))
    e = etat(c)
    groupes = {}
    for nom, a in sorted(activites.items()):
        p = SA.corps(c, nom)
        if not p or p.get("decede") or p.get("hors_bord"):
            continue
        cle = ",".join(map(str, a["case"]))
        groupes.setdefault(cle, []).append((nom, a, p))
    expositions = e.setdefault("agents_contacts", {})
    for cle, occupants in sorted(groupes.items()):
        local = e["locaux"].setdefault(cle, {"charge": 0.0})
        agents = local.setdefault("agents", {})
        # Conditions constantes sur ce pas ; somme dans un ordre stable.
        depot = .02 * len(occupants)
        emissions = {}
        for _, _, p in occupants:
            for i in p["infections"]:
                if not i["resolue"]:
                    agent = i["agent"]
                    poids = profil(agent).get("contact",0.)
                    if poids:
                        depot += .4*poids
                        emissions[agent] = emissions.get(agent, 0.) + .4*poids*min(1., i["charge"]/200)
        nettoyeurs = sum(bool(a.get("nettoyage")) for _, a, _ in occupants)
        facteur = exp(-.025*eau*nettoyeurs)
        for _ in range(int(minutes)):
            local["charge"] = min(1000., local["charge"] + depot) * facteur
            for agent in sorted(set(agents) | set(emissions)):
                agents[agent] = min(1000., agents.get(agent, 0.) + emissions.get(agent, 0.)) * facteur
            for nom, a, p in occupants:
                main = p.get("souillure", 0.)
                lavage = max(0.,min(1.,float(a.get("lavage",0))))
                main = min(1000.,main + (1.-lavage)*local["charge"]/14400)
                main *= exp(-.08*eau*lavage)
                p["souillure"] = main
                e["contacts"][nom] = e["contacts"].get(nom, 0.) + (main+local["charge"])/1440
                expositions.setdefault(nom, {})
                for agent in sorted(agents):
                    dose_agent(c,nom,agent,agents[agent]/1440*(1.-.75*lavage),"contact")
                # Plaie ouverte : le moteur anatomique reste propriétaire du risque local.
                for l in p["lesions"]:
                    if l["ouvert"] and not l["ferme"]:
                        l["contamination"] = min(1000.,l["contamination"] + local["charge"]/14400)
    # Les activités sont constantes sur ce bloc. Dans les quarts on appelle pas(1),
    # les émissions changent donc avec l’état physiologique à chaque minute.
    for _ in range(int(minutes)):
        _air(c,activites)
        _sang(c,activites)

def risque_exposition(agent,doses,eau,immunite):
    """Probabilité de jeu en unités d’exposition fictives, pas un modèle de dose infectieuse réelle."""
    categorie=profil(agent).get("classe_contagion","ordinaire")
    sensibilite={"ordinaire":1.,"forte":12.}[categorie]
    return 1-exp(-sensibilite*sum(v*(2-eau if k in ("contact","eau") else 1.) for k,v in doses.items())/18000*(2-immunite/1000))


def retour_escale(c):
    """Importation exceptionnelle après une escale vécue, pas de maladie créée en mer."""
    if c.mission or not getattr(c,"quai",0) or not SA.presente(c):return
    cle=(c.lieu,c.jour)
    e=etat(c)
    if e.get("derniere_importation") == list(cle):return
    e["derniere_importation"]=list(cle)
    # Probabilité narrative de rencontre avec une source extérieure, indépendante de la contagion à bord.
    noms=[n for n in sorted(c.equipage) if (p:=SA.corps(c,n)) and not p["decede"] and not p.get("hors_bord") and not any(not i["resolue"] for i in p["infections"])]
    if noms and tirage(c.graine,"exposition_exterieure",*cle)%1000==0:
        n=noms[tirage(c.graine,"retour_escale",*cle)%len(noms)]
        SA.infecter(c,n,"norovirus",SA.AGENTS["norovirus"]["charge_cas"],SA.corps(c,n)["minute"],source="exposition_escale")


def infection_deja_couverte(p,agent):
    """Protection de jeu contre la répétition immédiate du même épisode.

    Pas d'immunité à vie, ni de généralisation aux autres agents.
    Durée conventionnelle, à remplacer si le jeu distingue les souches.
    """
    for i in p["infections"]:
        if i["agent"]!=agent:continue
        if not i["resolue"]:return True
        if agent=="norovirus" and "minute_resolution" in i and p["minute"]-i["minute_resolution"]<30*1440:
            return True
    return False


def journee(c, jour, eau=1.0):
    e = etat(c)
    if jour <= e["dernier_jour"]:
        return
    e["dernier_jour"] = jour
    for nom in sorted(e["contacts"]):
        p = SA.corps(c, nom)
        if not p or p.get("decede") or p.get("hors_bord"):
            continue
        dose = e["contacts"][nom]
        cap = SA.capacites(c, nom)
        # La saleté seule n’est pas une source d’infection systémique.
        # La flore opportuniste peut contaminer les plaies dans pas()/sante.
        # Les infections transmissibles exigent une dose d’un agent identifié.
        for agent, dose_agent in sorted(e.get("agents_contacts", {}).get(nom, {}).items()):
            if infection_deja_couverte(p,agent):
                continue
            voies = e.get("doses_voies",{}).get(nom,{}).get(agent,{})
            # Un seul tirage pour toutes les voies du même agent ; attribution à la voie dominante.
            doses = dict(voies) or {"contact":dose_agent}
            risque_agent = risque_exposition(agent,doses,eau,cap["immunite"])
            if tirage(c.graine, "transmission", nom, agent, jour) % 1000000 < risque_agent*1000000:
                voie = max(sorted(doses),key=doses.get)
                SA.infecter(c, nom, agent, SA.AGENTS[agent].get("charge_cas",30), p["minute"], source="transmission_"+voie)
    # Ne rapporter que les signes publics de maladie, jamais l'agent caché.
    signalements = e.setdefault("signalements", {})
    for nom in sorted(e["contacts"]):
        p = SA.corps(c, nom)
        if not p or p.get("decede") or p.get("hors_bord"):
            continue
        signes=SA.signes(c,nom)
        malade = signes["fievre"] or bool(set(signes["symptomes"]) & {"vomissements","diarrhee","diarrhee_aqueuse","diarrhee_sanglante","dehydratation"})
        if malade and not signalements.get(nom) and hasattr(c, "noter"):
            c.noter(f"{nom} présente des signes de maladie.")
        signalements[nom] = malade
    e["contacts"].clear()
    e.pop("agents_contacts", None)
    e.pop("doses_voies",None)
    for local in e["locaux"].values():
        local["charge"] *= .85
        for agent in list(local.get("agents", {})):
            local["agents"][agent] *= profil(agent).get("survie",.65)
            if local["agents"][agent] < .01:
                del local["agents"][agent]


def exposition(c, nom, dose, agent=None, voie="contact"):
    """Une mauvaise hygiène augmente la dose, sans décider une infection."""
    contacts = etat(c)["contacts"]
    contacts[nom] = contacts.get(nom, 0.) + max(0., dose)
    if agent is not None:
        dose_agent(c,nom,agent,max(0.,dose),voie)


def _air(c,activites):
    """Charge d’aérosols par compartiment connecté, répartie sur les cases pour
    conserver la contamination lorsqu’une porte divise ou fusionne les zones.
    Les recycleurs actifs sont un proxy de renouvellement/filtration ; pas un CFD.
    """
    sim=getattr(c,"bord3d",None)
    if sim is None:
        return
    e=etat(c)
    air=e.setdefault("air",{})
    if not air and not any(profil(i["agent"]).get("air",0.) and not i["resolue"] for nom in activites for i in (SA.corps(c,nom) or {}).get("infections",())):
        return
    groupes={}
    for nom in sorted(activites):
        g=sim.plan.gens.get(nom)
        p=SA.corps(c,nom)
        if not p or p["decede"] or p.get("hors_bord") or nom in getattr(sim,"en_tenue",()):
            continue
        case=g.case if g is not None else getattr(sim,"dependants",{}).get(nom,(None,0))[0]
        if case is None:continue
        zone=sim.zone_case.get(case)
        if zone is not None:
            groupes.setdefault(zone,[]).append((nom,p))
    for zi,z in enumerate(sim.zones):
        cases=[",".join(map(str,k)) for k in sorted(z)]
        if not cases:
            continue
        charges={}
        for cle in cases:
            for a,x in air.get(cle,{}).items():
                charges[a]=charges.get(a,0.)+x
        for _,p in groupes.get(zi,()):
            for i in p["infections"]:
                if not i["resolue"]:
                    a=i["agent"]
                    emission=profil(a).get("air",0.)*min(1.,i["charge"]/200)*.5
                    if emission:
                        charges[a]=charges.get(a,0.)+emission
        if not charges:
            continue
        recycle=sum(m.service*m.fiche.get("air",0) for m in sim.machines.values() if sim.zone_case.get(m.case)==zi)
        fuite=getattr(sim,"fuites",{}).get(zi,0.)
        # Paramètres d’équilibrage ; les gaz physiques demeurent dans simulation3d.
        propres={a:x*exp(-.005-.02*recycle/len(cases)-.01*fuite/len(cases)) for a,x in charges.items()}
        repartition={a:x/len(cases) for a,x in propres.items() if x/len(cases)>1e-8}
        for cle in cases:
            if repartition:
                air[cle]=dict(repartition)
            else:
                air.pop(cle,None)
        for nom,_ in groupes.get(zi,()):
            for a,x in repartition.items():
                dose_agent(c,nom,a,x/60.,"air")


def _sang(c,activites):
    """Sang déposé par une plaie qui saigne ; exposition seulement par plaie ouverte."""
    e=etat(c)
    groupes={}
    for nom,a in sorted(activites.items()):
        p=SA.corps(c,nom)
        if p and not p["decede"] and not p.get("hors_bord"):
            groupes.setdefault(",".join(map(str,a["case"])),[]).append((nom,a,p))
    for cle,occupants in groupes.items():
        local=e["locaux"].setdefault(cle,{"charge":0.})
        sang=local.setdefault("sang",{})
        for nom,_,p in occupants:
            if not any(profil(i["agent"]).get("sang",0.) for i in p["infections"] if not i["resolue"]):
                continue
            debit=SA.debit_sanguin(c,nom).get("externe",0.)
            for i in p["infections"]:
                a=i["agent"]
                if not i["resolue"] and profil(a).get("sang") and debit>0:
                    sang[a]=min(1000.,sang.get(a,0.)+debit*profil(a)["sang"])
        nettoyage=sum(bool(a.get("nettoyage")) for _,a,_ in occupants)
        for a in list(sang):
            sang[a]*=exp(-.001-.04*nettoyage)
        for nom,_,p in occupants:
            if any(l["ouvert"] and not l["ferme"] for l in p["lesions"]):
                for a,x in sang.items():
                    dose_agent(c,nom,a,x/1440,"sang")


def aliment(c,nom,case,portions=1):
    """Exposition issue de la charge de la surface où a été stocké le lot consommé."""
    local=etat(c)["locaux"].get(",".join(map(str,case)),{})
    for a,x in local.get("agents",{}).items():
        dose_agent(c,nom,a,x*profil(a).get("aliment",0.)*portions/20,"aliment")


def instrument(c,identifiant,nom,sterile=False):
    """Contact invasif avec un instrument identifié ; un emballage stérile
    effectivement consommé par l’appelant permet de repartir d’une charge nulle.
    """
    p=SA.corps(c,nom)
    if not p or p["decede"]:
        return
    charge=etat(c).setdefault("instruments",{}).setdefault(identifiant,{})
    if sterile:
        charge.clear()
    for a,x in sorted(charge.items()):
        dose_agent(c,nom,a,x*profil(a).get("instrument",0.),"instrument")
    for i in p["infections"]:
        a=i["agent"]
        if not i["resolue"] and profil(a).get("instrument",0.):
            charge[a]=min(1000.,charge.get(a,0.)+.1*i["charge"])


def eau_journee(c,e,potable_avant,prise,traite,propre_final,usee_avant):
    """Masses relatives d’agents dans les deux volumes réellement gérés par eau.py.
    Les agents proviennent de porteurs ; la pénurie d’eau n’est pas à elle seule une source microbienne.
    Traitement multibarrière réduit la charge, efficacité approximative et bornée.
    """
    sanitaire=etat(c).setdefault("eau",{"propre":{},"usee":{}})
    propre,usee=sanitaire["propre"],sanitaire["usee"]
    fraction=min(1.,prise/max(1e-9,potable_avant))
    personnes=[(n,p) for n,p in sorted((c.vie.get("sante") or {}).get("gens",{}).items()) if not p["decede"] and not p.get("hors_bord")]
    for a,x in list(propre.items()):
        preleve=x*fraction
        propre[a]=x-preleve
        usee[a]=usee.get(a,0.)+preleve
        for nom,_ in personnes:
            dose_agent(c,nom,a,preleve/max(1,len(personnes))*profil(a).get("eau",0.),"eau")
    for _,p in personnes:
        for i in p["infections"]:
            a=i["agent"]
            if not i["resolue"] and profil(a).get("eau",0.):
                usee[a]=usee.get(a,0.)+i["charge"]*.1
    fraction_traitement=min(1.,traite/max(1e-9,usee_avant+prise))
    for a,x in list(usee.items()):
        traite_a=x*fraction_traitement
        usee[a]=max(0.,x-traite_a)
        propre[a]=propre.get(a,0.)+traite_a*.001
    if propre_final<=0:
        propre.clear()
