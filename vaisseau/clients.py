"""Entrées de carrière supportées. Les bancs ne sont jamais des clients de jeu."""
CLIENTS = {
    "web": {"nom": "Navigateur", "controleur": "Jeu", "entree": "vaisseau.serveur"},
    "qt2d": {"nom": "Bureau 2D", "controleur": "Jeu", "entree": "vaisseau.desktop"},
    "qt3d": {"nom": "Bureau 3D", "controleur": "PartieHybride → Jeu", "entree": "vaisseau.desktop_3d"},
}

def catalogue():
    return "Une carrière, trois clients du même dépôt :\n" + "\n".join(
        f"  {k:5} {v['nom']:14} {v['controleur']}" for k,v in CLIENTS.items()) + "\nLes options --combat, --abordage, --assaut, --plan et Partie3D sont des bancs hors carrière."
