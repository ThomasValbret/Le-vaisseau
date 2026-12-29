"""Noms de lecture du plan installé, sans accès aux états cachés."""
ARMES = frozenset(("arme", "antimissile", "lance_missiles", "affut_missiles"))
NOMS_COURTS = {
    "arme": "Tourelle", "antimissile": "Défense rapprochée",
    "lance_missiles": "Tubes missiles", "affut_missiles": "Affût missiles",
    "pilotage": "Navigation", "transmissions": "Transmissions", "capteur": "Capteurs",
    "reacteur": "Réacteur", "recycleur": "Recyclage d’air", "recycleur_eau": "Recyclage d’eau",
    "reserve_eau": "Eau", "oxygene": "Oxygène", "atelier": "Atelier",
    "medical": "Infirmerie", "cuisine": "Cuisine", "soute": "Soute",
    "batteries": "Batteries", "hangar": "Hangar", "archive": "Archives",
}
REPÈRES = ARMES | {"pilotage", "transmissions", "reacteur", "recycleur", "atelier", "medical", "reserve_eau", "capteur"}

def nom_court(type_, nom):
    return NOMS_COURTS.get(type_, nom.split(" (")[0])

def description(type_, nom, observe):
    return f"{nom}\n{type_.replace('_', ' ')} · " + ("emplacement observé" if observe else "plan installé · état non observé")
