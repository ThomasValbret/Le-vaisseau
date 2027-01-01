"""Produits sanguins du catalogue existant, groupes ABO/Rh du corps.
Une poche est une unité fictive de jeu, pas une prescription clinique.
Le stock générique 'sang' n'est jamais supposé compatible.
"""
POCHES={f"sang_{g.lower()}_{'pos' if rh=='+' else 'neg'}":g+rh
        for g in ("O","A","B","AB") for rh in ("-","+")}

def compatible(donneur,receveur):
    if donneur not in POCHES.values() or receveur not in POCHES.values():return False
    antigenes={"O":set(),"A":{"A"},"B":{"B"},"AB":{"A","B"}}
    return antigenes[donneur[:-1]]<=antigenes[receveur[:-1]] and (donneur[-1]=="-" or receveur[-1]=="+")

def choix(groupe):
    # Préférer le groupe identique, préserver les poches les plus polyvalentes.
    return sorted((k for k,g in POCHES.items() if compatible(g,groupe)),
                  key=lambda k:(POCHES[k]!=groupe,POCHES[k]=="O-",k))

def besoin(p):
    return not p.get("decede") and p["sang_ml"]<.80*p["sang_total_ml"]

def apport(p,objet,qualite,volume_max=250.):
    """Restitution bornée après une procédure réalisée. Aucun effet sur la
    plaie ni sur les tissus détruits. Le consommable est débité par le soin.
    """
    if not compatible(POCHES.get(objet),p.get("groupe_sanguin")) or p["decede"]:return 0.
    volume=min(250.,max(0.,volume_max),max(0.,p["sang_total_ml"]-p["sang_ml"]))
    if volume<=0:return 0.
    masse=p.get("masse_erythrocytaire",p["sang_ml"]/p["sang_total_ml"])
    p["masse_erythrocytaire"]=min(1.,masse+volume/p["sang_total_ml"]*max(0.,min(1.,qualite/1000)))
    p["sang_ml"]+=volume
    return volume
