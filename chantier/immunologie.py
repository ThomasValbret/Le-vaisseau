"""Réponse immunitaire réduite du jeu, portée par les épisodes de sante.
Les paramètres sont relatifs, sans cinétique microbiologique réelle.
Aucune production de pathogène, aucun nouveau pilote temporel.
"""
from math import exp
JOUR=1440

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

def protection(p,agent,profils,minute=None):
    """Mémoire dérivée des épisodes guéris ; pas de deuxième registre infectieux."""
    minute=p["minute"] if minute is None else minute
    duree=profils[agent].get("protection_jours",0)*JOUR
    if not duree:return 0.
    for i in p.get("infections",()):
        if i["agent"]==agent and i["resolue"] and "minute_resolution" in i:
            age=minute-i["minute_resolution"]
            if 0<=age<duree:return 1.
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
    if not profil.get("soins_support"):return True
    # Maladie digestive simple : d'abord soins de support. Le moteur peut
    # encore traiter empiriquement sur ordre explicite via sante.traiter.
    vulnerable=(p.get("age_biologique",30)<5 or p.get("age_biologique",30)>65
                or bool(p.get("grossesse_physio",{}).get("jour",0))
                or any(m.get("active") and m["type"]=="immunodepression" for m in p.get("maladies",())))
    return vulnerable or i["charge"]>=900 or p.get("soif",0)>=2.
