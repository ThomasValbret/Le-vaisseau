"""Plan du pont, une lettre par tuile. L'affichage choisit comment les dessiner.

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
