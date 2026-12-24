"""Drones, armements et défenses tels que le combat les lit, avec des valeurs par défaut.

Un drone est un profil : neuf capacités de 0 à 1000, 500 étant l'ordinaire, et la part de chaque
genre d'arme dans son attaque. Le catalogue des technologies fournit ces profils quand il est là :
voir groupe(). Les défenses d'une station valent plus ou moins contre chaque genre d'arme.
"""

from .moteur import ECHELLE

GENRES = ("cinetique", "faisceau", "missile", "essaim", "brouilleur", "intrusion")
CAPACITES = ("attaque", "interception", "esquive", "blindage", "detection", "discretion", "brouillage", "protection", "autonomie")
ORDINAIRE = {**dict.fromkeys(CAPACITES, 500), "genres": {"cinetique": 1000}}

# Les nôtres, faute de drones assemblés pièce par pièce.
MODELES = {
    "polyvalent": {"nom": "Polyvalents", **ORDINAIRE},
    "frappe": {"nom": "Frappe", **ORDINAIRE, "attaque": 850, "interception": 250, "blindage": 650, "discretion": 350, "brouillage": 100, "genres": {"missile": 700, "cinetique": 300}},
    "chasse": {"nom": "Chasse", **ORDINAIRE, "attaque": 300, "interception": 850, "esquive": 750, "blindage": 250, "brouillage": 100, "genres": {"faisceau": 1000}},
    "eclaireur": {"nom": "Éclaireurs", **ORDINAIRE, "attaque": 0, "interception": 200, "detection": 900, "discretion": 900, "blindage": 200, "genres": {}},
    "brouilleur": {"nom": "Brouilleurs", **ORDINAIRE, "attaque": 150, "interception": 200, "brouillage": 900, "protection": 850, "discretion": 200, "genres": {"brouilleur": 1000}},
}

# Ce que portent les drones adverses. salve, intrusion, defense : en plus ou en moins ; faisceau, impact : dégâts ;
# gene : part de nos antimissiles que leurs brouilleurs égarent.
ARMEMENTS = {
    "missiles": {"nom": "", "texte": "des missiles, vrais et faux"},
    "faisceaux": {"nom": " à faisceaux", "salve": -2, "faisceau": 230, "texte": "peu de missiles, mais des faisceaux de près : le bouclier et la distance comptent"},
    "essaim": {"nom": " en essaim", "salve": 3, "impact": 110, "texte": "beaucoup de petites charges : de quoi vider vos antimissiles"},
    "brouilleurs": {"nom": " brouilleurs", "salve": -1, "gene": 300, "intrusion": 160, "texte": "ils égarent vos antimissiles et cherchent vos liaisons"},
}


def armer(adversaire, armement):
    """La fiche d'un adversaire, une fois armé."""
    a = ARMEMENTS[armement]
    lui = {**adversaire, "nom": adversaire["nom"] + a["nom"], "texte": adversaire["texte"] + (f" ; {a['texte']}" if armement != "missiles" else "")}
    for cle in ("salve", "intrusion", "defense"):
        lui[cle] = max(0 if cle != "salve" else -9, lui.get(cle, 0) + a.get(cle, 0))
    return lui | {k: a[k] for k in ("faisceau", "impact", "gene") if k in a}


def armement(graine):
    """Ce que portent les drones d'une station, fixé d'avance."""
    from chantier.histoire import tirage
    return list(ARMEMENTS)[tirage(graine, "armement") % len(ARMEMENTS)]


def groupe(d, n, modele="polyvalent"):
    """Le profil moyen des n drones du bord. d["drones"] : profils assemblés au chantier, un par drone ; sinon un modèle par défaut."""
    profils = d.get("drones")
    if not profils and (((d.get("vie") or {}).get("quarts") or {}).get("atelier") or {}).get("drones"):
        from .escadrille import embarques
        profils = [p.drone().profil() for p in embarques(d)]
    if not isinstance(profils, list) or not profils:
        return {**MODELES[modele], "nombre": n}
    return moyenne(profils[:n] or profils[:1], n)


def moyenne(profils, n):
    """Le profil d'une escadrille de drones construits."""
    r = {k: sum(int(p.get(k, 0)) for p in profils) // len(profils) for k in CAPACITES}
    total = sum(p.get("attaque", 0) for p in profils) or 1
    r["genres"] = {g: sum(p.get("genres", {}).get(g, 0) * p.get("attaque", 0) for p in profils) // total for g in GENRES}
    return {"nom": "Assemblés à bord", **r, "nombre": n}


# --- Défenses des stations ----------------------------------------------------------------------------
# genre : l'arme qu'elle emploie. portee : palier d'approche. tirs, touche : par minute ; degats : impacts par coup.
# esquive : part de notre parade qui joue contre elle. tient : ce qu'elle arrête de chaque genre d'arme, sur 1000.
DEFENSES = {
    "canon": {"nom": "canon", "genre": "cinetique", "portee": 3, "tirs": 3, "touche": 1000, "degats": 1, "esquive": 1000, "etat": 2,
              "tient": {"missile": 0, "cinetique": 300, "faisceau": 0, "essaim": 300}, "texte": "une batterie de canons : on l'esquive de loin, moins de près"},
    "laser": {"nom": "laser", "genre": "faisceau", "portee": 2, "tirs": 2, "touche": 1500, "degats": 1, "esquive": 300, "etat": 2,
              "tient": {"missile": 500, "cinetique": 0, "faisceau": 300, "essaim": 500}, "texte": "un laser : il ne tire que de près, rien ne l'esquive, et il brûle les missiles"},
    "missiles": {"nom": "lance-missiles", "genre": "missile", "portee": 4, "tirs": 2, "touche": 1300, "degats": 1, "esquive": 700, "etat": 2,
                 "tient": {"missile": 300, "cinetique": 0, "faisceau": 0, "essaim": 0}, "texte": "un lance-missiles : il porte partout, mais vos antimissiles l'arrêtent"},
    "brouilleur": {"nom": "brouilleur", "genre": "brouilleur", "portee": 4, "tirs": 0, "touche": 0, "degats": 0, "esquive": 0, "etat": 1,
                   "tient": {"missile": 500, "cinetique": 0, "faisceau": 0, "essaim": 600}, "texte": "un brouilleur : il ne tire pas, il égare vos missiles et votre hacker, et soutient les autres"},
    "mines": {"nom": "mines", "genre": "essaim", "portee": 2, "tirs": 4, "touche": 1200, "degats": 1, "esquive": 600, "etat": 2,
              "tient": {"missile": 700, "cinetique": 300, "faisceau": 0, "essaim": 0}, "texte": "un champ de mines : il n'attaque que ce qui bouge, et n'écoute personne"},
}


def resiste(defense, genres):
    """Part, sur 1000, qu'une défense arrête d'une attaque faite de ces genres d'armes."""
    total = sum(genres.values())
    return sum(DEFENSES[defense]["tient"].get(g, 0) * n for g, n in genres.items()) // total if total else ECHELLE
