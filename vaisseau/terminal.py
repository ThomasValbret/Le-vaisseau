"""Client clavier de la carrière commune."""
from .lecture_bord import rapport_texte


AIDE = """Carrière · terminal
temps SECONDES · tactique · carte · rapports · état · quitter
rendre · valider N · refuser N
sauver [FICHIER] · charger [FICHIER]
Les autres commandes utilisent la passerelle. Tapez aide pour leur liste."""


def demander(jeu, ligne):
    """Traduit une commande de terminal vers le même contrat que les widgets."""
    mots = ligne.split()
    cmd = mots[0].lower() if mots else ""
    if cmd == "temps":
        secondes = int(mots[1]) if len(mots) == 2 and mots[1].isascii() and mots[1].isdigit() and len(mots[1]) < 12 else 0
        return jeu.agir({"type": "temps", "secondes": secondes})
    if cmd in ("rendre", "valider", "refuser"):
        action = {"type": "bataille", "action": cmd}
        if len(mots) == 2 and mots[1].isascii() and mots[1].isdigit() and len(mots[1]) < 12:
            action["id"] = int(mots[1])
        return jeu.agir(action)
    if cmd in ("etat", "état", "rapports"):
        return jeu.etat()
    if cmd in ("carte", "tactique"):
        return jeu.agir({"type": "carte" if cmd == "carte" else "alentours", "ouvrir": True})
    return jeu.agir({"type": "ligne", "ligne": ligne})


def afficher(etat, cmd, console, ecrire):
    if etat.get("refus"):
        ecrire("Impossible : " + etat["refus"])
        return
    for evenement in etat.get("evenements", ()):
        ecrire(evenement["texte"])
    nouveaux = etat.get("console", [])
    for commun in range(min(len(console), len(nouveaux)), -1, -1):
        if commun == 0 or console[-commun:] == nouveaux[:commun]:
            break
    for ligne in nouveaux[commun:]:
        ecrire(ligne)
    if "instant" in etat:
        ecrire(f"{etat['lieu']} · jour {etat['jour']} · t={etat['instant']} s")
    if avance := etat.get("avance"):
        ecrire(f"{avance['demandees']} s demandées · {avance['jouees']} s jouées · {avance['restantes']} s restantes")
    if etat.get("commandement_disponible") is False:
        ecrire("Commandement indisponible.")
    if scene := etat.get("scene"):
        ecrire(scene.get("invite", ""))
    if decision := etat.get("decision"):
        ecrire(decision["texte"])
        for choix in decision["choix"]:
            ecrire(f"{choix['n']}. {choix['texte']}" + (f" — {choix['obstacle']}" if choix.get("obstacle") else ""))
    if bataille := etat.get("bataille"):
        ecrire(f"Tactique · {bataille['adversaire']} · {bataille['distance']} km")
        for proposition in bataille["propositions"]:
            ecrire(f"{proposition['id']} · {proposition['qui']} · {proposition['texte']}")
    if cmd in ("etat", "état", "rapports"):
        for service, rapport in etat.get("rapports_bord", {}).items():
            ecrire(f"{service.capitalize()} · {rapport_texte(rapport)}")
    if cmd in ("carte", "tactique") and not etat.get("bataille"):
        contacts = etat.get("carte", {}).get("navires", []) if cmd == "carte" else etat.get("alentours", {}).get("contacts", [])
        ecrire("Contacts connus")
        for contact in contacts:
            ecrire(f"{contact['id']} · {contact['nom']}" + (f" · {contact['avis']}" if "avis" in contact else ""))
        if not contacts:
            ecrire("Aucune piste accessible.")


def jouer(jeu, lire=input, ecrire=print):
    ecrire(AIDE)
    etat = jeu.etat()
    afficher(etat, "etat", [], ecrire)
    while True:
        try:
            ligne = lire("\n> ").strip()
        except (EOFError, KeyboardInterrupt):
            return
        if not ligne:
            continue
        cmd = ligne.split()[0].lower()
        if cmd == "quitter":
            return
        console = etat.get("console", [])
        etat = demander(jeu, ligne)
        afficher(etat, cmd, console, ecrire)
