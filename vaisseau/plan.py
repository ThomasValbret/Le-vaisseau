"""Plan du pont, une lettre par tuile, et sa traduction dans le format d'un vaisseau construit.

# mur   . sol   + porte   c console   A antenne   b couchette   m lit médical
R réacteur   p pompe   t réservoir   f culture   s siège   k caisse
"""

_SALLES = [
    [("com", ["AA..cccc...AA.", "AA..........A.", "......k.......", ".c..........c.", ".c..........c."]),
     ("passerelle", ["..ccccccccccc..", "...............", "....s..s..s....", "...............", "c.............c"]),
     ("infirmerie", [".m..m..m..m...", ".m..m..m..m..k", ".............k", "....tt........", "..........cc.."])],
    [("reacteur", ["..pp......pp..", ".....RRRR.....", ".c...RRRR...c.", ".c...RRRR...c.", "..pp......pp.."]),
     ("vie", ["fff.fff.fff.fff", "...............", "tt..fff.fff..tt", "tt...........tt", "...c..ccc..c..."]),
     ("quartiers", ["b.b.b.b.b.b...", "b.b.b.b.b.b...", "..............", "...tt......kk.", "..s..s.....kk."])],
]
LARGEUR = 47


def _construire():
    """Assemble les salles autour d'un couloir et relève leurs rectangles."""
    grille, salles = ["#" * LARGEUR], {}
    porte = "".join("+" if x in (7, 23, 39) else "#" for x in range(LARGEUR))
    for rang, bande in enumerate(_SALLES):
        haut = len(grille)
        x = 1
        for cle, lignes in bande:
            salles[cle] = {"x": x, "y": haut, "l": len(lignes[0]), "h": len(lignes)}
            x += len(lignes[0]) + 1
        for i in range(5):
            grille.append("#" + "#".join(lignes[i] for _, lignes in bande) + "#")
        if rang == 0:
            grille += [porte, "#" + "." * (LARGEUR - 2) + "#", "#" + "." * (LARGEUR - 2) + "#", porte]
    grille.append("#" * LARGEUR)
    return grille, salles


GRILLE, SALLES = _construire()


def places(cle):
    """Six tuiles de sol où se tenir dans une salle, réparties et stables."""
    s = SALLES[cle]
    sols = [(x, y) for y in range(s["y"], s["y"] + s["h"]) for x in range(s["x"], s["x"] + s["l"])
            if GRILLE[y][x] == "."]
    if cle == "quartiers":  # au pied des couchettes
        return [(s["x"] + 2 * i, s["y"] + 2) for i in range(6)]
    pas = len(sols) / 6
    return [sols[int(pas * i + pas / 2)] for i in range(6)]


EQUIPEMENTS = {
    "c": ("console", "Console"), "A": ("antenne", "Baie radio"), "b": ("couchette", "Couchette"),
    "m": ("medical", "Lit médical"), "R": ("reacteur", "Réacteur"), "p": ("pompe", "Pompe"),
    "t": ("reservoir", "Réservoir"), "f": ("serre", "Cultures"), "s": ("siege", "Siège"), "k": ("soute", "Caisse"),
}


def exporter(noms):
    """Le pont au format de Vaisseau.exporter() du chantier : un seul dessin sert aux deux."""
    hauteur, cles = len(GRILLE), list(SALLES)
    compartiments = [{"cle": i, "nom": noms.get(k, "Quartiers"), "modules": [k], "etanche": True} for i, k in enumerate(cles)]
    compartiments.append({"cle": len(cles), "nom": "Couloir", "modules": [], "etanche": True})

    def compartiment(x, y):
        for i, k in enumerate(cles):
            s = SALLES[k]
            if s["x"] <= x < s["x"] + s["l"] and s["y"] <= y < s["y"] + s["h"]:
                return i
        return len(cles)

    tuiles = []
    for y, ligne in enumerate(GRILLE):
        for x, c in enumerate(ligne):
            bord = x in (0, LARGEUR - 1) or y in (0, hauteur - 1)
            type_, nom = {"#": ("coque", "Coque") if bord else ("cloison", "Cloison"), "+": ("porte", "Porte étanche")}.get(c, ("pont", "Pont"))
            sol = type_ == "pont"
            commun = {"x": x, "y": y, "materiau": "acier", "etat": 1000, "compartiment": compartiment(x, y) if sol else None}
            tuiles.append({**commun, "couche": "structure", "type": type_, "nom": nom, "franchissable": type_ in ("pont", "porte")})
            if c in EQUIPEMENTS:
                t, nom = EQUIPEMENTS[c]
                tuiles.append({**commun, "couche": "equipement", "type": t, "nom": nom, "franchissable": t == "siege"})
    return {"version": 1, "largeur": LARGEUR, "hauteur": hauteur, "tuiles": tuiles, "compartiments": compartiments}
