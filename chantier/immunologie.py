"""Réponse immunitaire réduite du jeu, portée par les épisodes de sante.
Les paramètres sont relatifs, sans cinétique microbiologique réelle.
Aucune production de pathogène, aucun nouveau pilote temporel.
"""
from math import exp
JOUR=1440

# Unités de jeu de prévention, sans calendrier vaccinal clinique.
VACCINS={"vaccin_hepatite_a":"hepatite_a","vaccin_hepatite_b":"hepatite_b"}
DELAI_PROTECTION=14*JOUR
DUREE_PROTECTION=365*JOUR

# Fraction agrégée initialement résistante dans une nouvelle infection
# bactérienne. Aucun antibiogramme ni pourcentage clinique réel n'est déduit.
RESISTANCE_INITIALE=.001
SEUIL_RESISTANT=.2

# Familles cliniques : distinction locale/systémique et résolution spontanée.
# Les dates sont des réglages de simulation, non des délais cliniques garantis.
DIGESTIFS={
    "salmonella":(3.,.30,.42),
    "campylobacter":(4.,.27,.45),
    "shigella":(3.,.30,.50),
    "e_coli_stec":(4.,.25,.45),
    "clostridium_perfringens":(1.,.10,.30),
}
def completer(profils):
    for agent,(reponse,inflammation,perte) in DIGESTIFS.items():
        profils[agent].update(reponse_jours=reponse,inflammation_systemique=inflammation,
                              perte_hydrique=perte,localisation="digestive",soins_support=True)
    profils["norovirus"].update(localisation="digestive",soins_support=True,protection_jours=30)
    # Les agents génériques historiques restent utilisables dans les accidents.
    for agent in ("hepatite_a","hepatite_b"):
        profils[agent]["localisation"]="hepatique"
    profils["aspergillus"]["localisation"]="respiratoire"


def sensibilite(infection,action):
    """Part relative encore sensible ; l'absence de champ historique est neutre."""
    resistance=infection.get("resistances",{}).get(action,0.)
    return max(0.,min(1.,1-resistance))


def categorie_sensibilite(valeur):
    if valeur<SEUIL_RESISTANT:return "résistant"
    if valeur<.8:return "intermédiaire"
    return "sensible"


def selectionner(infection,action,effet):
    """Sélection agrégée sous antibiotique, sans créer de résistance ex nihilo.

    Les fractions sensibles et résistantes ne deviennent pas deux infections :
    seul leur rapport évolue pendant une pression effectivement présente.
    """
    if action!="antibiotique" or effet<=0 or infection.get("resolue") or infection["charge"]<=1:return
    resistances=infection.get("resistances",{})
    if action not in resistances:return  # anciennes sauvegardes : comportement inchangé
    resistant=max(0.,min(1.,resistances[action]))
    if not 0<resistant<1:return
    perte_sensible=min(.95,.004*effet)
    survie=1-perte_sensible*(1-resistant)
    if survie>0:resistances[action]=min(1.,resistant/survie)


def enregistrer_antibiogramme(p,cible,action,sensibilite_mesuree,minute):
    """Résultat du laboratoire, séparé de l'état réel postérieur de l'épisode."""
    valeur=max(0.,min(1.,sensibilite_mesuree))
    resultat={"minute":int(minute),"action":action,"sensibilite":round(valeur,6),
              "categorie":categorie_sensibilite(valeur)}
    p.setdefault("suivi_medical",{}).setdefault("antibiogrammes",{})[cible]=resultat
    p["journal"].append({"type":"antibiogramme","minute":int(minute),"id":cible,
                         "action":action,"categorie":resultat["categorie"]})
    return resultat


def protection(p,agent,profils,minute=None):
    """Mémoire dérivée des épisodes guéris ; pas de deuxième registre infectieux."""
    minute=p["minute"] if minute is None else minute
    duree=profils[agent].get("protection_jours",0)*JOUR
    for i in p.get("infections",()):
        if i["agent"]==agent and i["resolue"] and "minute_resolution" in i:
            age=minute-i["minute_resolution"]
            if 0<=age<duree:return 1.
    v=p.get("vaccinations",{}).get(agent)
    if v and DELAI_PROTECTION<=minute-v["minute"]<DUREE_PROTECTION:
        return .8  # réduction conventionnelle du risque de jeu, non efficacité clinique
    return 0.

def couverte(p,agent,profils):
    return any(i["agent"]==agent and not i["resolue"] for i in p.get("infections",())) or protection(p,agent,profils)>=1

def reponse(p,i,profil,immunite):
    """Indices de défense locale et adaptative, sans simuler les cellules.
    La réponse se développe à partir de la date déjà portée par l'épisode.
    """
    age=max(0,p["minute"]-i["minute"])
    innee=max(0.,min(1.,immunite))
    declenche=profil.get("reponse_jours")
    adaptative=0.
    if declenche is not None:
        # L'indice est progressif ; le délai nominal du socle reste le
        # seuil de résolution afin de préserver les contre-tests antérieurs.
        adaptative=innee*(1-exp(-age/max(1.,declenche*JOUR)))
    i["reponse_innee"]=innee
    i["reponse_adaptative"]=adaptative
    return bool(declenche is not None and age>=declenche*JOUR)

def indication_antimicrobienne(p,i,profil):
    """Aide au choix du médecin de jeu après diagnostic, non une prescription réelle."""
    if not profil.get("traitement") or i.get("resolue"):return False
    resultat=p.get("suivi_medical",{}).get("antibiogrammes",{}).get(i["id"])
    if (resultat and resultat.get("action")==profil["traitement"]
            and resultat.get("categorie")=="résistant"):
        return False  # résultat connu du service ; l'état réel n'est pas consulté ici
    if not profil.get("soins_support"):return True
    # Maladie digestive simple : d'abord soins de support. Le moteur peut
    # encore traiter empiriquement sur ordre explicite via sante.traiter.
    vulnerable=(p.get("age_biologique",30)<5 or p.get("age_biologique",30)>65
                or bool(p.get("grossesse_physio",{}).get("jour",0))
                or any(m.get("active") and m["type"]=="immunodepression" for m in p.get("maladies",())))
    return vulnerable or i["charge"]>=900 or p.get("soif",0)>=2.

def vaccin_du(p,objet):
    agent=VACCINS.get(objet)
    if not agent or p.get("decede") or objet in p.get("vaccins_refuses",()):return False
    v=p.get("vaccinations",{}).get(agent)
    return not v or p["minute"]-v["minute"]>=DUREE_PROTECTION

def enregistrer_vaccination(p,objet):
    """Appelé uniquement après administration et débit du consommable réel."""
    if not vaccin_du(p,objet):return False
    agent=VACCINS[objet]
    p.setdefault("vaccinations",{})[agent]={"minute":p["minute"],"objet":objet}
    p["journal"].append({"type":"vaccination","minute":p["minute"],"objet":objet})
    return True

def microbiote_actif(p):
    """Indice abstrait du déséquilibre digestif du patient, pas des bactéries."""
    return p.get("desequilibre_microbiote",0.)>1e-8

def avancer_microbiote(p,exposition):
    """Coût digestif transitoire de l'exposition médicamenteuse du jeu.
    Ne change ni les agents, ni leurs propriétés, ni leur transmission.
    Une personne non exposée et équilibrée ne développe aucun déséquilibre.
    """
    avant=p.get("desequilibre_microbiote",0.)
    exposition=max(0.,min(1.,exposition))
    nutrition=max(0.,min(1.,p["nutrition"]/750))
    v=max(0.,min(1.,avant+(.04*exposition*(1-avant)-.025*nutrition*avant)/JOUR))
    if v<1e-8:v=0.
    if v or "desequilibre_microbiote" in p:p["desequilibre_microbiote"]=v

def facteur_digestif(p):
    return 1-.15*max(0.,min(1.,p.get("desequilibre_microbiote",0.)))
