"""La température de chaque pièce du bord.

Une unité de chaleur ou d'électricité vaut ici un kilowatt. Les machines, les gens et les feux chauffent la pièce où ils
sont ; les parois laissent passer selon leur matériau, leur épaisseur et leur blindage ; la coque rayonne vers le vide.
Un circuit d'eau, que le courant du bord fait tourner, porte la chaleur aux radiateurs et réchauffe les pièces froides avec
ce que perdent les réacteurs. Sans courant, sans réacteur ou sans radiateur, chaque pièce suit donc son propre chemin.

Personne ne lit ces chiffres en jeu : l'équipage dit ce qu'il ressent, là où il est. Le chantier, lui, les montre.
Hors du compte : l'air garde sa pression quand il change de température, et l'eau ne gèle pas.
"""
from math import dist

from fiches import equilibre as EQ
from societe import orbites

from . import contenu as C
from . import pieces as PI
from .vaisseau import SEUIL_MARCHE, contact, decaler, etage

CONSIGNE = 21.0
CORPS = 100.0            # watts d'une personne
DEBIT = 150.0            # W/K que le circuit échange avec une case
OUVERT = 150.0           # W/K d'une porte ouverte ou d'une trappe
EMISSIVITE = 0.03        # coque et isolant ensemble
SOLEIL = 1361.0 / 4      # W/m² à une unité astronomique, en moyenne sur toute la coque
AIR = 10000.0            # J/K de l'air d'une case
PAS, PAS_CALME = 300.0, 21600.0   # secondes : on ne recalcule pas plus souvent, et bien moins quand rien ne change
TRANQUILLE = (15.0, 27.0)
# (au-delà de, niveau) : 1, on s'en plaint ; 2, on ne tient plus longtemps.
FROID, CHAUD = ((14.0, 1), (3.0, 2)), ((29.0, 1), (38.0, 2))
HABITABLES = ("pont", "porte", "sas", "echelle")
DIRE = {-1: "On se les gèle ici, il faut deux couvertures pour tenir.", -2: "On gèle sur place. On ne sent plus nos doigts.",
        1: "On crève de chaud ici, tout le monde est en maillot.", 2: "C'est un four. On ne peut plus rester ici."}
ATTEINT = 8.0            # heures pondérées de froid ou de chaleur extrêmes avant de tomber malade


# --- Ce qui touche quoi ---------------------------------------------------------------------------
class Lieux:
    """Les pièces du bord, vues par la chaleur : volumes, parois, dehors."""

    def __init__(self, v, ouverte=lambda case: True):
        self.ou, self.cases, self.nom = {}, {}, {}
        for cases, _ in v.compartiments():
            self._ajouter(sorted(cases))
        for case in sorted(v.cases):
            s = v.cases[case]["structure"]
            if case not in self.ou and s and s["type"] in HABITABLES:
                self._ajouter([case])
        self.locaux = {k: EQ.Local(sum(_masse_chaude(v.cases[case]) for case in cases)) for k, cases in self.cases.items()}
        for case, k in self.ou.items():
            for d in contact(case):
                self._face(v, case, k, d, ouverte)

    def _ajouter(self, cases):
        cle = ",".join(map(str, cases[0]))
        self.cases[cle] = cases
        self.ou.update(dict.fromkeys(cases, cle))

    def _face(self, v, case, k, d, ouverte):
        local, voisine = self.locaux[k], v.cases.get(d)
        s = voisine and voisine["structure"]
        if d in self.ou:
            autre = self.ou[d]
            if autre == k:
                return
            haut = max(case, d, key=etage) if etage(case) != etage(d) else None
            if haut:   # le sol de l'étage du dessus est le plafond de celui du dessous
                bas = decaler(haut, 0, 0, -1)
                w = OUVERT if v.monte(bas) else PI.paroi(v.cases[haut]["structure"])
            else:
                fermee = next((c for c in (case, d) if v.cases[c]["structure"]["type"] in ("porte", "sas") and not ouverte(c)), None)
                w = PI.paroi(v.cases[fermee]["structure"]) if fermee else OUVERT
            local.voisins[autre] = local.voisins.get(autre, 0.0) + w
        elif s and s["type"] == "cloison":
            derriere = tuple(2 * b - a for a, b in zip((*case, 0)[:3], (*d, 0)[:3]))
            derriere = derriere if derriere[2] else derriere[:2]
            autre = self.ou.get(derriere)
            if autre and autre != k:
                w = OUVERT if s["etat"] < SEUIL_MARCHE else PI.paroi(s)
                local.voisins[autre] = local.voisins.get(autre, 0.0) + w
            elif derriere not in v.cases:
                local.dehors += PI.FACE
        else:
            local.dehors += PI.FACE


def _masse_chaude(d):
    r = AIR
    for t in d.values():
        if t:
            r += PI.fiche(t["type"], t["materiau"]).masse * 0.5 * PI.MATIERES[t["materiau"]]["massique"]   # la moitié suit la pièce de près
    return r


def _lieux(c):
    sim = getattr(c, "bord3d", None)
    v = c.vaisseau
    etats = tuple(case for case, d in v.cases.items() if d["structure"] and d["structure"]["etat"] < SEUIL_MARCHE)
    fermees = () if sim is None else tuple(k for k, o in sim.portes.items() if not o)
    cle = (id(v), id(sim and sim.plan), getattr(c, "empreinte3d", None), len(v.cases), etats, fermees)
    garde = getattr(c, "_lieux_climat", None)
    if garde and garde[0] == cle:
        return garde[1]
    from . import bord3d as B3
    lieux = Lieux(v, (lambda case: sim.portes.get(B3.case_volume(c, case), True)) if sim is not None else lambda case: True)
    c._lieux_climat = (cle, lieux)
    return lieux


def etat(c):
    return c.vie.setdefault("climat", {"t": {}, "attente": 0.0, "dits": {}, "mal": {}, "gene": 0.0})


def temperatures(c, lieux=None):
    """{pièce: °C}. Une pièce que l'on n'a pas encore mesurée est à la consigne."""
    connues = (c.vie.get("climat") or {}).get("t", {})
    return {k: connues.get(k, CONSIGNE) for k in (lieux or _lieux(c)).cases}


# --- Ce qui chauffe ----------------------------------------------------------------------------------
def _machines(c, lieux):
    """[(pièce ou None, tuile, service de 0 à 1, identifiant)] de tout ce qui chauffe."""
    sim = getattr(c, "bord3d", None)
    if sim is None:
        return [(lieux.ou.get(case), t, t["etat"] / 1000 if t["etat"] >= SEUIL_MARCHE else 0.0, None) for case, t in c.vaisseau.tuiles()]
    r, inverse = [], c.cases_chantier
    for m in sim.machines.values():
        case = inverse.get(tuple(m.case))
        t = case is not None and c.vaisseau.cases.get(case, {}).get("equipement")
        if t and t["type"] == m.objet.type:
            r.append((lieux.ou.get(case), t, m.service, m.uid))
    return r


def _chaleur(c, t):
    return PI.exemplaire(t).chaleur * max(0.05, c.vaisseau.serie(t["type"], "chaleur"))


def _bilan(c, lieux):
    """(watts laissés dans chaque pièce, watts que les réacteurs donnent au circuit, unités que le vaisseau croit évacuées)."""
    sim, apports, reserve, compte = getattr(c, "bord3d", None), {}, 0.0, 0.0
    for k, t, service, _ in _machines(c, lieux):
        f = PI.exemplaire(t)
        if not f.chaleur or not service:
            continue
        w = _chaleur(c, t) * service * 1000
        if f.electricite > 0:
            w *= sim.regime if sim is not None else 1.0
            reserve += w * (1 - f.au_local)
        if k:
            apports[k] = apports.get(k, 0.0) + w * f.au_local
            compte += w * f.au_local
    for g in ((c.vie.get("quarts") or {}).get("gens") or {}).values():
        k = lieux.ou.get(tuple(g["case"]))
        if k:
            apports[k] = apports.get(k, 0.0) + CORPS
    if sim is not None:
        for p, force in sim.feux.items():
            k = lieux.ou.get(c.cases_chantier.get(tuple(p)))
            if k:
                apports[k] = apports.get(k, 0.0) + 30000.0 * force
                compte += 30000.0 * force
    return apports, reserve, compte / 1000


def _soleil(c):
    s = c.vie.get("solaire") or {}
    if s.get("position"):
        ua = dist(s["position"], (0, 0, 0)) / 149597870700.0
    else:
        ua = dist(orbites.position(c.societe, c.lieu, orbites.mois_du_jour(c.societe, c.jour)), (0, 0, 0))
    return SOLEIL / max(0.05, ua) ** 2


def _circuit(c, lieux, reserve):
    """Le circuit d'eau : il faut du courant pour les pompes. Quand les radiateurs ne suivent plus, il chauffe et ne prend plus rien."""
    sim = getattr(c, "bord3d", None)
    if sim is None:
        pompe, chaud = 1.0, 0.0
    else:
        r = sim.reseau
        pompe, chaud = min(1.0, r["servie"] / r["demande"]) if r["demande"] else float(r["production"] + r["appoint"] > 0), sim.chaleur
    return {"froid": 7 + 0.9 * chaud, "consigne": CONSIGNE, "reserve": reserve, "debit": {k: DEBIT * pompe * len(cases) for k, cases in lieux.cases.items()}}


# --- Le temps qui passe ---------------------------------------------------------------------------
def avancer(c, secondes):
    """Le bord suit : température des pièces, effet sur les machines et sur les gens."""
    e, sim = etat(c), c.bord3d
    e["attente"] += secondes
    if e["attente"] < (PAS_CALME if e.get("calme") and not sim.feux and sim.chaleur <= 0 and _empreinte(sim) == e.get("vu") else PAS):
        return
    dt, e["attente"] = e["attente"], 0.0
    lieux = _lieux(c)
    avant = temperatures(c, lieux)
    apports, reserve, compte = _bilan(c, lieux)
    circuit, soleil = _circuit(c, lieux, reserve), _soleil(c)
    t, pris, fait = avant, 0.0, 0.0
    while fait < dt - 1e-6:   # un long pas se découpe : la coque et le circuit n'ont pas le même rythme
        h = min(1800.0, dt - fait)
        t, j = EQ.pas(lieux.locaux, t, apports, h, EMISSIVITE, soleil, circuit)
        pris, fait = pris + j, fait + h
    e["t"] = {k: round(x, 3) for k, x in t.items()}
    # Même température que le circuit thermique, pas une seconde consigne.
    inverse=getattr(c,"cases_chantier",{})
    sim.temperature_air={case:t.get(lieux.ou.get(inverse.get(case)),sim.temperature_air.get(case,CONSIGNE)) for case in sim.gaz}
    sim.chaleur_locale = pris / dt / 1000 - compte
    e["calme"] = max((abs(t[k] - avant[k]) for k in t), default=0.0) < 0.02
    e["vu"] = _empreinte(sim)
    _freiner(c, lieux, t)
    _eprouver(c, lieux, t, dt / 3600)


def _empreinte(sim):
    """Ce qui, en changeant, réveille le calcul."""
    r = sim.reseau
    return [round(r["servie"]), round(r["demande"]), round(r["chaleur"]), round(sim.regime, 1), round(r["evacuation"]), sum(sim.fuites.values())]


def _freiner(c, lieux, t):
    """Une machine trop froide ou trop chaude rend moins, par dixièmes."""
    climat = {}
    if min(t.values(), default=20) < 10 or max(t.values(), default=20) > 33:
        for k, tuile, _, uid in _machines(c, lieux):
            if k and uid:
                part = round(PI.exemplaire(tuile).service(t[k]), 1)
                if part < 1:
                    climat[uid] = part
    c.bord3d.climat = climat


def niveau(t):
    """De -2 (on gèle) à 2 (on étouffe) ; 0 : on n'en parle pas."""
    froid = max((n for seuil, n in FROID if t <= seuil), default=0)
    return -froid if froid else max((n for seuil, n in CHAUD if t >= seuil), default=0)


def _eprouver(c, lieux, t, heures):
    """Le corps : on dort mal hors de sa plage, et l'on tombe malade d'y rester trop longtemps."""
    e = etat(c)
    gens = (c.vie.get("quarts") or {}).get("gens") or {}
    en_tenue, ecarts = c.bord3d.en_tenue, []
    for nom, g in gens.items():
        x = t.get(lieux.ou.get(tuple(g["case"])), CONSIGNE)
        if nom in en_tenue:
            x = CONSIGNE
        from . import sante as SA, physiologie as PH
        corps = SA.corps(c, nom)
        if corps and not corps["decede"]:
            fait = g.get("fait", "")
            effort = 1. if fait in ("combat le feu", "exercice") or fait.startswith("porte ") else .3 if fait.startswith("répare") else 0.
            fiche=c.capitaine if nom==c.capitaine["nom"] else c.equipage.get(nom,{})
            tenue=(fiche.get("perso",{}).get("objets",{}).get("corps") or {}).get("id")
            isolation=.6 if nom in en_tenue else .25 if tenue in ("scaphandre_ajuste","scaphandre_mineur") else .1 if tenue=="combinaison_g" else 0.
            personne=c.bord3d.plan.gens.get(nom)
            hr=c.bord3d.humidite_relative(personne.case,x) if personne is not None and nom not in en_tenue else None
            PH.temperature(corps,x,heures*60,effort=effort,isolation=isolation,humidite=hr)
        ecarts.append(max(TRANQUILLE[0] - x, x - TRANQUILLE[1], 0.0))
        dur = max((4.0 - x) / 6, (x - 36.0) / 4, 0.0)
        mal = e["mal"].get(nom, 0.0) + (dur * heures if dur else -heures)
        if mal >= ATTEINT:
            from . import infirmerie as INF
            from . import personnel as P
            if nom in c.equipage or nom == c.capitaine["nom"]:
                from . import sante as SA
                corps = SA.corps(c, nom)
                if corps and not corps["decede"]:
                    SA.projeter_repos(c, nom)
                else:
                    INF.marquer(c, nom, P.repos(c, nom, 3) if nom in c.equipage else 3)
                c.noter(f"{nom} s'effondre : " + ("le froid, trop longtemps." if x < CONSIGNE else "la chaleur, trop longtemps."))
            mal = 0.0
        if mal > 0:
            e["mal"][nom] = round(mal, 3)
        else:
            e["mal"].pop(nom, None)
    vise = min(30.0, 2.5 * sum(ecarts) / len(ecarts)) if ecarts else 0.0
    e["gene"] = round(e["gene"] + (vise - e["gene"]) * min(1.0, heures / 12), 3)


def gene(c):
    """Ce que le chaud et le froid ajoutent au manque de sommeil, de 0 à 30."""
    return (c.vie.get("climat") or {}).get("gene", 0.0)


# --- Ce que l'on en dit ------------------------------------------------------------------------------
def nom_lieu(c, case):
    """Une pièce, comme on la nomme à bord : « à la passerelle », « au dortoir, étage 2 »."""
    lieux = _lieux(c)
    cases = lieux.cases.get(lieux.ou.get(tuple(case))) or [tuple(case)]
    types = [d["equipement"]["type"] for k in cases if (d := c.vaisseau.cases[k])["equipement"]]
    quoi = next((nom for type_, nom in DITS.items() if type_ in types), None)
    if quoi is None:
        quoi = "à l'échelle" if any(c.vaisseau.cases[k]["structure"]["type"] == "echelle" for k in cases) else f"près de : {C.TUILES[types[0]]['nom'].lower()}" if types else "dans la coursive"
    return quoi + (f", étage {etage(case)}" if c.vaisseau.niveaux() > 1 else "")


DITS = {"pilotage": "à la passerelle", "reacteur": "à la salle du réacteur", "reacteur_fission": "à la salle des réacteurs", "medical": "à l'infirmerie", "cuisine": "à la cuisine", "carre": "au mess",
        "dortoir": "au dortoir", "chambre_commandant": "à la chambre du commandant", "couchette": "aux couchettes", "cabine": "à la cabine", "salle_repos": "à la salle de repos", "sanitaires": "aux sanitaires",
        "recycleur": "au local de survie", "atelier": "à l'atelier", "armurerie": "à l'armurerie", "poste_tir": "au poste de tir", "vestiaire": "au vestiaire", "soute": "en soute", "transmissions": "aux transmissions"}


def rapporter(c):
    """[(texte, qui, grave)] : ce que l'équipage vient dire. Une fois par pièce et par niveau, et seulement s'il y a quelqu'un."""
    e = c.vie.get("climat")
    if not e or not e["t"]:
        return []
    if not e["dits"] and all(not niveau(x) for x in e["t"].values()):
        return []
    lieux, gens, neufs = _lieux(c), {}, {}
    for nom, g in ((c.vie.get("quarts") or {}).get("gens") or {}).items():
        if nom != c.capitaine["nom"] and nom not in c.bord3d.en_tenue:
            gens.setdefault(lieux.ou.get(tuple(g["case"])), []).append(nom)
    for k, x in e["t"].items():
        n, dit = niveau(x), e["dits"].get(k, 0)
        if TRANQUILLE[0] <= x <= TRANQUILLE[1]:
            e["dits"].pop(k, None)
        elif n and k in gens and (abs(n) > abs(dit) or n * dit < 0):
            e["dits"][k] = n
            neufs.setdefault(n, []).append(k)
    r = []
    for n, lieux_dits in sorted(neufs.items(), key=lambda x: -abs(x[0])):
        pire = max(lieux_dits, key=lambda k: abs(e["t"][k] - CONSIGNE))
        qui = min(gens[pire])
        plus = len(lieux_dits) - 1
        r.append((f"{qui}, {nom_lieu(c, lieux.cases[pire][0])} : « {DIRE[n]} »" + (f" On dit la même chose dans {plus} autre{'s' if plus > 1 else ''} pièce{'s' if plus > 1 else ''}." if plus else ""), qui, abs(n) == 2))
    return r


# --- Pour le chantier -------------------------------------------------------------------------------
def vue(c, v=None):
    """[{case, t, seul}] : la température de chaque case, et celle qu'elle aurait un jour après l'arrêt du circuit. `v` : un autre plan que celui du bord."""
    if v is None or v is c.vaisseau:
        lieux = _lieux(c)
        apports, reserve, _ = _bilan(c, lieux)
        circuit = _circuit(c, lieux, reserve)
        t = temperatures(c, lieux)
    else:
        lieux, apports, reserve = Lieux(v), {}, 0.0
        for case, tuile in v.tuiles():
            f = PI.exemplaire(tuile)
            if f.chaleur and tuile["etat"] >= SEUIL_MARCHE:
                k, w = lieux.ou.get(case), f.chaleur * max(0.05, v.serie(tuile["type"], "chaleur")) * 1000
                reserve += w * (1 - f.au_local) if f.electricite > 0 else 0.0
                if k:
                    apports[k] = apports.get(k, 0.0) + w * f.au_local
        b = v.bilan()
        circuit = {"froid": 7 if b["evacuation"] >= b["chaleur"] else 97, "consigne": CONSIGNE, "reserve": reserve,
                   "debit": {k: DEBIT * (b["energie_utilisee"] - b["energie_reglable"] <= b["energie_produite"]) * len(x) for k, x in lieux.cases.items()}}
        t = EQ.regime(lieux.locaux, apports, EMISSIVITE, _soleil(c), circuit, CONSIGNE)
    seul = EQ.regime(lieux.locaux, apports, EMISSIVITE, _soleil(c), None, CONSIGNE)
    return [{"case": list(case), "t": round(t[k], 1), "seul": round(seul[k], 1), "w": round(apports.get(k, 0.0))} for case, k in sorted(lieux.ou.items())]
