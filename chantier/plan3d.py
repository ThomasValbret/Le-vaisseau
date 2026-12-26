"""Traduit un vaisseau du chantier vers le plan du moteur 3D (spatial3d.Plan3D.importer, version 1).

    python3 -m chantier.plan3d DOSSIER             tous les modèles
    python3 -m chantier.plan3d PARTIE.json SORTIE  le vaisseau d'une partie enregistrée

Le moteur compte en cases de 2 m, x de la proue vers la poupe, et la normale d'une paroi pointe vers l'intérieur du volume.
Une tour donne x = étage compté depuis la proue ; une coque couchée garde x. Les deux axes en travers sont retournés pour que
le pont vu dans le moteur soit celui que dessine le chantier, et non son reflet.

Un tambour arrêté ou replié laisse les étages empilés. Un tambour qui tourne est écrit déployé : un anneau de modules, quatre au plus
par couronne, chacun au bout d'un rayon qui part du moyeu, le plancher vers le dehors. Ce module n'importe pas le moteur.
"""

import json
import sys
from dataclasses import asdict
from math import ceil, hypot
from pathlib import Path

from objets import configurations as CF

from . import capacites3d as CAP
from . import contenu as C
from . import machines as MA
from . import pesanteur as PS
from .pieces import tonnes_blindage
from .vaisseau import COTE, etage

AXES = ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))
# Le moteur 3D lit désormais les montages du catalogue (fixe, sanglee, …).
VARIANTES = {"fixe": "fixe", "sanglee": "sanglee", "renforcee": "renforcee", "cardan": "cardan", "integrale": "integrale"}
# La paroi du chantier, comme direction (x, y, haut) pointant vers l'intérieur de la case.
PAROIS = {"sol": (0, 0, 1), "plafond": (0, 0, -1), "nord": (0, 1, 0), "sud": (0, -1, 0), "ouest": (1, 0, 0), "est": (-1, 0, 0)}
HABITABLES = ("pont", "porte", "sas")
PART_EN_TRAVERS = 0.29  # le moteur refuse un sol si plus de 0,3 g le tire de côté


def _plus(a, b):
    return tuple(x + y for x, y in zip(a, b))


def _fois(a, k):
    return tuple(x * k for x in a)


def _croix(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


class _Coque:
    """La place et l'orientation de chaque case quand rien ne tourne."""

    def __init__(self, v):
        self.tour = bool(v.axe[2])
        self.xmax = max(c[0] for c in v.cases)
        self.ymax = max(c[1] for c in v.cases)
        self.zmax = max(etage(c) for c in v.cases)

    def case(self, c):
        if self.tour:
            return (self.zmax - etage(c), self.xmax - c[0], self.ymax - c[1])
        return (c[0], self.ymax - c[1], etage(c))

    def direction(self, c, d):
        dx, dy, dz = d
        return (-dz, -dx, -dy) if self.tour else (dx, -dy, dz)


class _Plan:
    def __init__(self, v):
        self.v = v
        self.coque = _Coque(v)
        self.modules = {}  # étage emporté par l'anneau -> (centre de la case de référence, radiale)
        self.cases = {}    # case 3D -> cellule
        self.ou = {}       # case du chantier -> case 3D

    # --- Placer -----------------------------------------------------------------------------
    def direction(self, c, d):
        m = self.modules.get(etage(c))
        if not m:
            return self.coque.direction(c, d)
        axial, radiale = (1, 0, 0), m[1]
        travers = _croix(radiale, axial)
        return _plus(_plus(_fois(axial, d[0]), _fois(travers, d[1])), _fois(radiale, -d[2]))

    def case(self, c, ref):
        m = self.modules.get(etage(c))
        if not m:
            return self.coque.case(c)
        return _plus(m[0], self.direction(c, (c[0] - ref[0], c[1] - ref[1], 0)))

    # --- L'anneau ---------------------------------------------------------------------------
    def anneau(self, t):
        """Déploie les étages du tambour autour de la colonne des échelles. Rend le tambour du moteur."""
        v, etages = self.v, range(t["etages"][0], t["etages"][1] + 1)
        echelles = [c for c, d in v.cases.items() if etage(c) in etages and d["structure"] and C.TUILES[d["structure"]["type"]].get("monte")]
        sous = [c for c, d in v.cases.items() if etage(c) == etages[0] - 1 and v.monte(c)]
        ref = min(echelles or sous)[:2]
        pont = [c for c in v.cases if etage(c) in etages]
        travers = max(abs(c[1] - ref[1]) for c in pont)
        longueur = max(c[0] for c in pont) - min(c[0] for c in pont) + 1
        coque = [self.coque.case(c) for c in v.cases if etage(c) not in etages]
        x0, y0, z0 = self.coque.case((*ref, etages[-1]) if etages[-1] else ref)
        dedans = max((hypot(p[1] - y0, p[2] - z0) for p in coque), default=0)
        r = max(round(t["rayon"] / COTE), ceil((travers + 0.5) / PART_EN_TRAVERS), ceil(dedans) + travers + 3)
        radiales = ((0, 1, 0), (0, 0, 1), (0, -1, 0), (0, 0, -1))
        for i, z in enumerate(etages):
            radiale, x = radiales[i % 4], x0 + (i // 4) * (longueur + 1)
            self.modules[z] = (_plus((x, y0, z0), _fois(radiale, r)), radiale)
        self.ref, self.rayon, self.axe_x = ref, r, (y0, z0)
        xs = [self.case(c, ref)[0] for c in pont]
        return {"axe": (1, 0, 0), "tr_min": round(min(30.0, PS.tours_pour(r * COTE, t["g"])), 3),
                "rayon_min": (r - 1.5) * COTE, "rayon_max": hypot(r, travers + 0.5) * COTE + 1,
                "demi_longueur": (max(xs) - min(xs) + 1) * COTE / 2 + 0.5, "_milieu": ((max(xs) + min(xs)) / 2, y0, z0)}

    def rayons(self, etages):
        """Le moyeu et les rayons : là où les étages sont partis, on passe encore."""
        y0, z0 = self.axe_x
        premiers = {self.coque.case((*self.ref, z) if z else self.ref)[0] for z in etages}
        entree = self.coque.case((*self.ref, etages[0]) if etages[0] else self.ref)[0]
        x0 = self.modules[etages[0]][0][0]
        hauts = [m[0][0] for m in self.modules.values()]
        for x in premiers | set(range(min(min(premiers), x0), max(max(hauts), entree) + 1)):
            self.couloir((x, y0, z0), "Moyeu")
        for centre, radiale in self.modules.values():
            for i in range(1, self.rayon):
                self.couloir(_plus((centre[0], y0, z0), _fois(radiale, i)), "Rayon de l'anneau")

    def couloir(self, p, nom):
        if p not in self.cases:
            self.cases[p] = {"type": "pont", "materiau": "aluminium", "nom": nom, "etat": 1000, "compartiment": "", "surfaces": [], "objets": []}

    # --- Remplir ----------------------------------------------------------------------------
    def paroi(self, p, normale, materiau, ouverture=False, etat=1000, sorte="coque"):
        s = self.cases[p]["surfaces"]
        if not any(x["normale"] == normale for x in s):
            s.append({"normale": normale, "materiau": materiau, "ouverture": ouverture, "etat": etat, "sorte": sorte})


def _metal(tuile):
    """Ce que le moteur tient pour magnétique : l'acier. Les portes et les sols magnétiques en sont aussi."""
    return "acier" if PS.prise(tuile) else tuile["materiau"]


def convertir(v, gens=(), tours=None):
    """(plan, propulseurs) : le dictionnaire du moteur et ses propulseurs. tours : la rotation à écrire, celle du vaisseau par défaut."""
    b = _Plan(v)
    t = v.tambours[0] if v.tambours else None
    if t and tours is not None:
        t = dict(t, tours_minute=tours, g=PS.g_rotation(t["rayon"], tours))
    tambour = b.anneau(t) if t and t["tours_minute"] else None
    ref = getattr(b, "ref", (0, 0))
    etages = sorted(b.modules)
    noms = {c: f"Compartiment {i + 1}" for i, (cases, _) in enumerate(v.compartiments()) for c in cases}
    echelles = [c for c in v.cases if v.monte(c)]
    for c, d in v.cases.items():
        s, e = d["structure"], d["equipement"]
        p = b.case(c, ref)
        b.ou[c] = p
        sorte = "pont" if s and s["type"] == "echelle" else s["type"] if s else "exterieur"
        b.cases[p] = {"type": sorte, "materiau": (s or e)["materiau"], "nom": C.TUILES[(s or e)["type"]]["nom"], "etat": (s or e)["etat"],
                      "compartiment": noms.get(c, ""), "surfaces": [], "objets": []}
        if s and s.get("blindage"):
            b.cases[p]["blindage_kg"] = tonnes_blindage(s) * 1000
    if tambour:
        b.rayons(etages)
    # Les planchers, ouverts au-dessus d'une échelle.
    trappes = {(*c[:2], etage(c) + 1) for c in echelles}
    sols = {}
    for c, d in v.cases.items():
        s = d["structure"]
        if s and (s["type"] in HABITABLES or s["type"] == "echelle"):
            normale = b.direction(c, PAROIS["sol"])
            sols[b.ou[c]] = normale
            dessous = b.cases.get(_plus(b.ou[c], _fois(normale, -1)))
            sorte = "coque" if dessous is None or dessous["type"] == "exterieur" else "pont"
            b.paroi(b.ou[c], normale, _metal(s), c in trappes, s["etat"], sorte)
    # La coque : une paroi partout où le volume donne sur le vide.
    for p, cellule in b.cases.items():
        if cellule["type"] not in HABITABLES:
            continue
        for d in AXES:
            voisine = b.cases.get(_plus(p, d))
            if voisine is None or voisine["type"] == "exterieur":
                b.paroi(p, _fois(d, -1), cellule["materiau"], sorte="coque")
    for c, d in v.cases.items():
        e = d["equipement"]
        if not e:
            continue
        p, f = b.ou[c], C.TUILES[e["type"]]
        face = b.direction(c, PAROIS[e.get("face", "sol")])
        derriere = b.cases.get(_plus(p, _fois(face, -1)))
        if e.get("face", "sol") not in ("sol", "plafond") and derriere and derriere["type"] in HABITABLES:
            face = b.direction(c, PAROIS["sol"])  # un passage, pas une paroi
        if b.cases[p]["type"] in HABITABLES:
            derriere_face = b.cases.get(_plus(p, _fois(face, -1)))
            plancher = b.direction(c, PAROIS["sol"])
            if derriere_face is None or derriere_face["type"] == "exterieur":
                sorte = "coque"
            elif face == plancher or face == tuple(-n for n in plancher):
                sorte = "pont"
            else:
                sorte = "cloison"
            b.paroi(p, face, _metal(d["structure"]) if d["structure"] else e["materiau"], sorte=sorte)
        variante = "renforce" if f["lieu"] == "exterieur" else VARIANTES[e.get("config", "fixe")]
        masse = f["volume"] * C.MATERIAUX[e["materiau"]]["densite"] + f.get("composants", 0) * 0.5
        b.cases[p]["objets"].append({"nom": f["nom"], "face": face, "prix_base": 0, "variante": variante, "type": e["type"],
                                     "masse": round(CF.masse(masse, e.get("config", "fixe")) * 1000), "etat": e["etat"], "actif": True,
                                     "uid": "", "materiau": e["materiau"], "capacites": {}})
    # Une trappe d'échelle n'ouvre que s'il y a un volume de l'autre côté.
    # Anneau déployé : l'étage emporté laisse parfois la trappe face au vide.
    for p, cellule in b.cases.items():
        if cellule["type"] not in HABITABLES:
            continue
        for s in cellule["surfaces"]:
            if not s["ouverture"]:
                continue
            voisine = b.cases.get(_plus(p, _fois(s["normale"], -1)))
            if voisine is None or voisine["type"] == "exterieur":
                s["ouverture"] = False
    xs, ys, zs = zip(*b.cases)
    origine = tuple((min(a) + max(a)) * COTE / 2 for a in (xs, ys, zs))
    if tambour:
        tambour["centre"] = tuple(n * COTE - o for n, o in zip(tambour.pop("_milieu"), origine))
    personnes = []
    for g in gens:
        c = tuple(g["case"])
        c = c[:2] if len(c) == 3 and not c[2] else c
        if c in b.ou and b.cases[b.ou[c]]["type"] in HABITABLES:
            personnes.append({"nom": g["nom"], "case": b.ou[c], "face": b.direction(c, PAROIS["sol"]), "bottes": bool(g.get("bottes")), "protection": ""})
    axe = b.direction(next(iter(v.cases)), tuple(v.axe))
    premier = next(iter(v.cases))
    plan = {"version": 1, "origine": origine, "budget": 0.0, "masse_ajoutee": 0.0, "axe": list(axe),
            "sol": list(b.direction(premier, PAROIS["sol"])),
            "sols": {str(p): list(n) for p, n in sols.items()},
            "cases": [{"case": p, **cellule} for p, cellule in sorted(b.cases.items())], "gens": personnes, "tambour": tambour}
    return plan, propulseurs(v, b, origine)


def propulseurs(v, b, origine):
    """Les jets dont la fiche porte une force, une éjection et un carburant. L'axe est celui de la force."""
    r, jets = [], MA.orientation(v)
    for liste, champ in ((jets["tuyeres"], "sens"), (jets["retrofusees"], "dir")):
        for x in liste:
            c = tuple(x["case"])
            t = v.cases[c]["equipement"]
            f = C.TUILES[t["type"]]
            lu = CAP.propulsion(f)
            if lu is None or not lu["complet"] or not any(x[champ]) or t["etat"] < 300:
                continue
            p = b.ou[c]
            axe = b.direction(c, tuple(-n for n in x[champ]))
            angle = float(x.get("angle_max", lu["angle"]))
            r.append({"nom": f"{f['nom']} ({','.join(map(str, c))})", "position": tuple(n * COTE - o for n, o in zip(p, origine)),
                      "axe": axe, "poussee": lu["force"] * 1000,
                      "ejection": lu["ejection"] * 1000, "carburant": lu["carburant"],
                      "angle": angle, "source": t["type"]})
            # Simulation3D relit l'axe sur l'objet : sans cette fiche, il prendrait la face de pose.
            for objet in b.cases[p]["objets"]:
                if objet.get("type") == t["type"]:
                    objet["capacites"] = {**objet.get("capacites", {}), "axe": list(axe), "angle": angle}
    return r


def document(v, gens=(), tours=None):
    plan, jets = convertir(v, gens, tours)
    return {"plan": plan, "propulseurs": jets}


def main(args):
    if len(args) == 1:
        from . import flotte as F
        from . import modeles as M
        dossier = Path(args[0])
        dossier.mkdir(parents=True, exist_ok=True)
        for k in M.MODELES:
            (dossier / f"{k}.json").write_text(json.dumps(document(F.composer(k)), ensure_ascii=False), encoding="utf-8")
        print(f"{len(M.MODELES)} modèles écrits dans {dossier}.")
    elif len(args) == 2:
        from . import quai
        c = quai.lire(args[0])
        Path(args[1]).write_text(json.dumps(document(c.vaisseau), ensure_ascii=False), encoding="utf-8")
    else:
        print(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
