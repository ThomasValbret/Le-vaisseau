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


def rapport_texte(rapport):
    """Présenter un document reçu, sans demander un nouveau relevé."""
    texte = rapport.get("rapport") or "Aucun compte rendu reçu."
    if rapport.get("source") and rapport.get("date") is not None:
        texte += f"\nSource : {rapport['source']} · reçu à {rapport['date']:.0f} s"
    if rapport.get("statut"):
        texte += f" · {rapport['statut']}"
    return texte


def lecture_carriere(etat, nom=None):
    """Résumé de l'API publique commune ; aucun accès à la simulation physique.

    Les clients peuvent disposer autrement ces mêmes données. Une mesure absente
    ne devient ni zéro, ni une valeur lue dans Vol3D ou Simulation3D.
    """
    rapports = etat.get("rapports_bord", {})
    personne = next((p for p in etat.get("gens", ()) if p["nom"] == nom), {})
    connu = (" · ".join(str(personne.get(k) or "") for k in ("nom", "grade", "specialite"))
             + "\nActivité connue : " + personne.get("fait", "Position et activité non observées.").replace("Hors de vue", "hors de vue")) if personne else "Aucune observation pour cette sélection."
    vivres = etat.get("objets", {}).get("vivres", {})
    compte = vivres.get("compte")
    stock = "Compte de rations non reçu." if compte is None else f"Registre déclaré : {compte} rations (pas un inventaire physique)."
    return {"navigation": rapport_texte(rapports.get("navigation", {})),
            "machines": rapport_texte(rapports.get("machines", {})),
            "intendance": rapport_texte(rapports.get("intendance", {})) + "\n" + stock,
            "personne": connu, "journal": "\n".join(etat.get("journal", ())),
            "decision": etat.get("decision"), "personne_vue": personne}
