"""Les blessés et les malades : un lit médical par tuile, pas un de plus.

Les autres guérissent sur leur couchette, ou à même le pont, moins vite et moins sûrement. Qui est
gravement atteint ne marche pas : on le porte. Le médecin fait sa tournée seul ; donner un lit à l'un
plutôt qu'à l'autre, ou envoyer quelqu'un d'autre soigner, c'est l'affaire du capitaine.

L'état tient dans q["gens"][nom]["soin"] = {ou, case, choisi, jour, qualite, avance, infection}.
"""

from . import sante as SA
from .histoire import tirage
from .vaisseau import Interdit

GRAVE = 6                # jours de repos au-delà desquels on ne se lève plus
LEGER = 2                # en dessous, une couchette suffit
# Jours de guérison par jour passé : sans soin, et ce qu'ajoute un soin parfait.
LIEUX = {"lit": ("un lit de l'infirmerie", 1.0, 0.5), "couchette": ("sa couchette", 0.6, 0.4), "pont": ("à même le pont", 0.3, 0.3)}
INFECTION = {"lit": 2, "couchette": 14, "pont": 30}   # % de risque par jour pour une plaie grave sans soin
MORTELLE = 1000
COUCHAGES = {"couchette": 2, "dortoir": 6, "cabine": 1}
SEUIL = 300


def malade(c, nom):
    return jours(c, nom) > 0


def marquer(c, nom, jours):
    """Inscrit une atteinte. Quand le corps est suivi, c'est lui qui porte la blessure."""
    jours = max(1, int(round(jours)))
    if SA.presente(c):
        return SA.blesser_jours(c, nom, jours)
    f = c.capitaine if nom == c.capitaine["nom"] else c.equipage[nom]
    f["repos"] = max(f.get("repos", 0), c.jour + jours)
    return jours


def jours(c, nom):
    f = c.capitaine if nom == c.capitaine["nom"] else c.equipage[nom]
    histo = max(0, f.get("repos", 0) - c.jour)
    if SA.presente(c) and SA.corps(c, nom):
        # Le corps décide de la blessure. Un repos plus long ne reste que s'il n'y a plus d'atteinte, pour une sanction.
        anatomie = SA.jours_projetes(c, nom)
        if anatomie:
            return anatomie
        return 0 if f.get("repos_corps") else histo
    return histo


def lits(plan):
    """Lits médicaux en état, dans une pièce qui garde son air."""
    return [k for k, t in plan.tuiles.get("medical", ()) if t["etat"] >= SEUIL and k in plan.air]


def bannettes(plan):
    return [k for type_, n in COUCHAGES.items() for k, t in plan.tuiles.get(type_, ()) if t["etat"] >= SEUIL and k in plan.air for _ in range(n)]


def bannette(c, plan, nom):
    """La couchette de quelqu'un, toujours la même ; None s'il n'y en a pas pour lui."""
    b, noms = bannettes(plan), list(c.vie["quarts"]["gens"])
    i = noms.index(nom)
    return b[i] if i < len(b) else None


def _coucher(c, plan, nom, case=None):
    s = c.vie["quarts"]["gens"][nom]["soin"]
    if case is None:
        b = bannette(c, plan, nom)
        s.update(ou="couchette" if b else "pont", case=list(b or min(plan.air or plan.sol or {(0, 0)})))
    else:
        s.update(ou="lit", case=list(case))


def placer(c, plan):
    """Donne une place à chaque patient. Renvoie ceux qui viennent de se voir refuser un lit."""
    gens, libres, attente, exclus = c.vie["quarts"]["gens"], lits(plan), [], []
    for nom, g in gens.items():
        if not malade(c, nom):
            g.pop("soin", None)
            continue
        s = g.setdefault("soin", {"ou": None, "case": None, "choisi": False, "jour": 0, "qualite": 0, "avance": 0.0, "infection": 0})
        if s["ou"] == "lit" and tuple(s["case"]) in libres:
            libres.remove(tuple(s["case"]))
        elif s["ou"] != "lit" and s["choisi"]:
            _coucher(c, plan, nom)
        else:
            attente.append(nom)
    for nom in sorted(attente, key=lambda n: (-jours(c, n), n)):
        s = gens[nom]["soin"]
        neuf = s["ou"] in (None, "lit")
        _coucher(c, plan, nom, libres.pop(0) if libres else None)
        if neuf and s["ou"] != "lit" and jours(c, nom) > LEGER:
            exclus.append(nom)
    return exclus


def aliter(c, plan, nom, lit, a_la_place=None):
    """Le capitaine décide qui occupe un lit. À la place de quelqu'un s'ils sont tous pris."""
    gens = c.vie["quarts"]["gens"]
    placer(c, plan)
    s = gens[nom].get("soin")
    if not s:
        raise Interdit(f"{nom} n'a pas besoin de soins.")
    if not lit:
        if s["ou"] != "lit":
            raise Interdit(f"{nom} n'occupe aucun lit de l'infirmerie.")
        _coucher(c, plan, nom)
        s["choisi"] = True
        return
    if s["ou"] == "lit":
        raise Interdit(f"{nom} a déjà un lit.")
    pris = {tuple(g["soin"]["case"]): n for n, g in gens.items() if g.get("soin") and g["soin"]["ou"] == "lit"}
    libre = next((k for k in lits(plan) if k not in pris), None)
    if libre is None:
        autre = gens.get(a_la_place, {}).get("soin")
        if not autre or autre["ou"] != "lit":
            raise Interdit("Tous les lits sont pris. Dites à la place de qui.")
        libre = tuple(autre["case"])
        _coucher(c, plan, a_la_place)
        autre["choisi"] = True
    _coucher(c, plan, nom, libre)
    s["choisi"] = True


def soigner(c, nom, patient, medicament=True):
    """Un soin par jour compte : le meilleur. Renvoie sa qualité, de 0 à 1000."""
    g = c.vie["quarts"]["gens"][patient]
    s = g.get("soin")
    if not s:
        return 0
    f = c.capitaine if nom == c.capitaine["nom"] else c.equipage[nom]
    q = f["competence"] if f["specialite"] == "medecine" else f["competence"] // 4
    q = q if medicament else q // 2
    q = q * {"lit": 100, "couchette": 75, "pont": 50}[s["ou"]] // 100
    s["qualite"] = max(q, s["qualite"] if s["jour"] == c.jour else 0)
    s["jour"] = c.jour
    corps = ((c.vie.get("sante") or {}).get("gens") or {}).get(patient)
    if corps and not corps.get("decede") and corps.get("lesions"):
        lesion = max(corps["lesions"], key=lambda l: l.get("hemorragie_externe", 0) + l.get("hemorragie_interne", 0))
        minute = int(corps.get("minute", 0))
        action = "compression" if medicament and lesion.get("hemorragie_externe", 0) > 0 else "analgesie"
        try:
            SA.traiter(c, patient, None if action == "analgesie" else lesion["id"], action, minute, effet=max(200, q))
        except (KeyError, ValueError):
            pass
    return q


def a_soigner(c):
    """Les patients que personne n'a vus aujourd'hui, les plus atteints d'abord."""
    gens = c.vie["quarts"]["gens"]
    return sorted((n for n, g in gens.items() if g.get("soin") and g["soin"]["jour"] != c.jour), key=lambda n: (-gens[n]["soin"]["infection"], -jours(c, n), n))


def nuit(c, hier):
    """À minuit, une fois le jour compté : ce que chacun a vraiment guéri. Renvoie [(nom, texte, pause)]."""
    r = []
    anatomie = SA.presente(c)
    if anatomie:
        SA.avancer_nuit_si_besoin(c)
    for nom, g in list(c.vie["quarts"]["gens"].items()):
        s = g.get("soin")
        if not s or nom != c.capitaine["nom"] and nom not in c.equipage:
            continue
        reste, soigne = jours(c, nom), s["jour"] == hier
        q = s["qualite"] / 1000 if soigne else 0
        _, base, plus = LIEUX[s["ou"]]
        if s["ou"] == "couchette" and reste <= LEGER and not s["infection"]:
            base = 1.0
        f = c.capitaine if nom == c.capitaine["nom"] else c.equipage[nom]
        if anatomie:
            # Le repos ne guérit plus à côté du corps : le lit et le soin retirent du dommage réversible.
            SA.assister_cicatrisation(c, nom, base + plus * q)
        else:
            s["avance"] += base + plus * q - 1
            n = int(s["avance"])
            s["avance"] -= n
            f["repos"] = max(c.jour, f.get("repos", 0) - n)
        if s["infection"]:
            s["infection"] += 220 - round((300 + (100 if s["ou"] == "lit" else 0)) * (0.5 + q) if soigne else 0)
            corps = SA.corps(c, nom) if anatomie else None
            if corps and not corps.get("decede") and not any(i.get("source") == "infirmerie" and not i.get("resolue") for i in corps.get("infections", ())):
                try:
                    SA.infecter(c, nom, "bacterie", max(1, int(s["infection"])), int(corps.get("minute", 0)), source="infirmerie")
                except ValueError:
                    pass
            if s["infection"] <= 0:
                s["infection"] = 0
                if corps:
                    for infection in corps.get("infections", ()):
                        if infection.get("source") == "infirmerie":
                            infection["resolue"] = True
                            infection["charge"] = 0
                r.append((nom, f"L'infection de {nom} est vaincue.", False))
            elif s["infection"] >= MORTELLE and nom in c.equipage:
                if anatomie:
                    SA.declarer_deces(c, nom, "une infection que personne n'a arrêtée")
                c.mourir(nom, "une infection que personne n'a arrêtée")
                r.append((nom, f"{nom} est mort·e de son infection.", True))
                continue
            else:
                if not anatomie:
                    f["repos"] = max(f["repos"], c.jour + 3)
                elif SA.corps(c, nom):
                    SA.projeter_repos(c, nom)
                if s["infection"] >= 600:
                    r.append((nom, f"L'infection de {nom} gagne. Sans soins, c'est une affaire de jours.", True))
        elif reste >= GRAVE and tirage(c.graine, "infection", nom, c.jour) % 100 < INFECTION[s["ou"]] * (1 - q):
            s["infection"] = 250
            r.append((nom, f"La plaie de {nom} s'infecte.", True))
        elif anatomie:
            SA.projeter_repos(c, nom)
    return r


def vue(c, plan):
    """Ce que le capitaine voit de l'infirmerie."""
    gens = c.vie["quarts"]["gens"]
    return {"lits": len(lits(plan)), "poses": len(plan.tuiles.get("medical", ())), "patients": [
        {"nom": n, "jours": jours(c, n), "ou": LIEUX[g["soin"]["ou"]][0], "lit": g["soin"]["ou"] == "lit", "vu": g["soin"]["jour"] == c.jour, "infection": g["soin"]["infection"], "arrive": g["case"] == g["soin"]["case"]}
        for n, g in gens.items() if g.get("soin")]}
