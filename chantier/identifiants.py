"""Références persistantes des fiches propriétaires de l'état."""


def allouer(societe, prefixe, compteur="numero_spatial"):
    numero = societe.get(compteur, 0) + 1
    societe[compteur] = numero
    return f"{prefixe}{numero}"


def assurer_personne(c, fiche):
    """À la création ou à la reprise de la fiche réelle."""
    if "personne_id" not in fiche:
        fiche["personne_id"] = allouer(c.societe, "personne-", "numero_personne")
    return fiche["personne_id"]


def personne(c, nom=None):
    """Résout une adresse de bord, sans créer d'identité à la lecture."""
    if nom is None or nom == c.capitaine["nom"]:
        return c.capitaine.get("personne_id")
    if nom in c.equipage:
        return c.equipage[nom].get("personne_id")
    enfant = (c.vie.get("familles") or {}).get("enfants", {}).get(nom)
    return enfant.get("personne_id") if enfant and enfant.get("a_bord") else None


def membre(c, identifiant):
    """Adresse actuelle d'un membre actif identifié, si toujours à bord."""
    if identifiant is None:
        return None
    return next((nom for nom, fiche in c.equipage.items()
                 if fiche.get("personne_id") == identifiant), None)


def assurer_composant(societe, tuile):
    if "composant_id" not in tuile:
        tuile["composant_id"] = allouer(societe, "composant-", "numero_composant")
    return tuile["composant_id"]
