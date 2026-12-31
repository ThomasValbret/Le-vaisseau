"""Les tenues d'EVA à bord : quelques heures de plus quand l'air ne nourrit plus.

Chaque tenue est un objet du bord, avec son oxygène. Quand l'air d'une pièce tue, ceux qui peuvent en atteindre une
l'enfilent sans attendre d'ordre. Le capitaine dit seulement qui passe d'abord, ou à qui en donner une pour entrer dans une
pièce vidée. De retour dans un air sain, on la quitte, et le vestiaire la recharge avec l'oxygène du bord.
"""
from . import objets_bord as OB
from . import pieces as PI
from .vaisseau import SEUIL_MARCHE, Interdit, ecart

FICHE = PI.objet("combinaison")
AUTONOMIE = FICHE.propre["autonomie"] * 60    # minutes
# Choix de modèle du scaphandre : 30 kPa d’O2, proche d’une tenue EVA basse pression.
# L’autonomie et la recharge restent régies par la fiche existante.
PRESSION_INTERNE_PA = 30000.
RECHARGE = FICHE.propre["recharge"] * 60      # minutes pour la remplir
OXYGENE = FICHE.contenance["oxygene"]         # kg
VITE = 6        # cases : on n'a que quelques secondes quand la pièce se vide
SAIN, MORTEL = 800, 300   # apport d'oxygène, sur 1000 : on quitte sa tenue au-dessus du premier, on l'enfile sous le second


def etat(c):
    return c.vie.setdefault("tenues", {"portees": {}, "rangees": [], "priorite": [], "ordre": []})


def _lire(c):
    return c.vie.get("tenues") or {"portees": {}, "rangees": [], "priorite": [], "ordre": []}


def portees(c):
    """{nom: minutes d'air qui restent dans sa tenue}."""
    return dict(_lire(c)["portees"])


def _compter(c, e):
    """Accorde les tenues suivies à celles que le bord possède : une neuve est pleine, une perdue disparaît."""
    libres = max(0, OB.nombre(c, "combinaison") - len(e["portees"]))
    e["rangees"] = sorted(e["rangees"], reverse=True)[:libres]
    e["rangees"] = [float(AUTONOMIE)] * (libres - len(e["rangees"])) + e["rangees"]


def _rang(c, nom, e, panne):
    """Qui passe d'abord : ceux que le capitaine a choisis, puis ceux qui savent rétablir l'air."""
    fiche = c.capitaine if nom == c.capitaine["nom"] else c.equipage.get(nom, {})
    return (e["priorite"].index(nom) if nom in e["priorite"] else len(e["priorite"]), not (panne and fiche.get("specialite") == "machines"), -fiche.get("technique", 0) if panne else 0, nom)


def _a_portee(c, case, vide):
    piles = [tuple(p["case"]) for p in OB.etat(c)["piles"] if p["objet"] == "combinaison"]
    return bool(piles) and (not vide or min(ecart(case, k) for k in piles) <= VITE)


def avancer(c, minutes, souffle):
    """souffle : {nom: apport de l'air où il est, de 0 à 1000}. Renvoie {nom: apport} pour ceux que leur tenue nourrit."""
    sim, e = c.bord3d, c.vie.get("tenues")
    gens = (c.vie.get("quarts") or {}).get("gens") or {}
    danger = [n for n, a in souffle.items() if a < MORTEL]
    if e is None and not danger:
        sim.en_tenue = frozenset()
        return {}
    e = etat(c)
    for nom in list(e["portees"]):
        reste = e["portees"][nom] - minutes
        if nom not in souffle or souffle[nom] >= SAIN and nom not in e["ordre"]:
            e["rangees"].append(max(0.0, e["portees"].pop(nom)))
        else:
            e["portees"][nom] = max(0.0, reste)
            if e["portees"][nom] <= 0:
                e["rangees"].append(e["portees"].pop(nom))
                if nom in e["ordre"]:
                    e["ordre"].remove(nom)
                if souffle[nom] < MORTEL:
                    c.noter(f"La tenue de {nom} est vide.")
    _compter(c, e)
    panne = not any(m.service > 0 for m in sim.machines.values() if m.fiche.get("air"))
    neufs = []
    for nom in sorted(danger, key=lambda n: _rang(c, n, e, panne)):
        if nom in e["portees"] or nom not in gens or not e["rangees"] or max(e["rangees"]) < 5:
            continue
        personne = sim.plan.gens.get(nom)
        if personne is None or not _a_portee(c, tuple(gens[nom]["case"]), not sim.respirable(personne.case) and sim.p(personne.case) < 60000):
            continue
        _enfiler(e, nom)
        neufs.append(nom)
    if neufs:
        manque = [n for n in danger if n not in e["portees"]]
        c.noter(f"L'air ne se respire plus : {', '.join(neufs)} {'enfilent leur tenue' if len(neufs) > 1 else 'enfile une tenue'} d'EVA, pour {round(min(e['portees'][n] for n in neufs) / 60)} heures."
                + (f" Il n'y en a pas pour {', '.join(manque)}." if manque else ""))
    _recharger(c, e, minutes)
    sim.en_tenue = frozenset(e["portees"])
    if not e["portees"] and not e["priorite"] and all(m >= AUTONOMIE for m in e["rangees"]):
        c.vie.pop("tenues")
    return dict.fromkeys(e["portees"], 1000)


def _enfiler(e, nom):
    e["rangees"].sort()
    e["portees"][nom] = e["rangees"].pop()


def _recharger(c, e, minutes):
    """Le vestiaire remplit les tenues rangées, avec l'oxygène du bord."""
    if not any(t["type"] == "vestiaire" and t["etat"] >= SEUIL_MARCHE for _, t in c.vaisseau.tuiles()):
        return
    sim = c.bord3d
    for i, reste in enumerate(e["rangees"]):
        voulu = min(AUTONOMIE - reste, minutes * AUTONOMIE / RECHARGE)
        if voulu > 0:
            kg = sim.prendre("oxygene", voulu / AUTONOMIE * OXYGENE)
            e["rangees"][i] = reste + kg / OXYGENE * AUTONOMIE


# --- Les ordres -----------------------------------------------------------------------------------
def commande(c, args):
    """tenues | tenues d'abord NOM | tenues mettre NOM | tenues quitter NOM"""
    if not args:
        return decrire(c)
    if len(args) < 2 or args[0] not in ("abord", "mettre", "quitter"):
        raise Interdit("tenues, tenues abord NOM, tenues mettre NOM, ou tenues quitter NOM.")
    from . import quarts as Q
    nom = Q._personne(c, " ".join(args[1:]))
    e = etat(c)
    if args[0] == "abord":
        e["priorite"] = [nom, *(n for n in e["priorite"] if n != nom)]
        return f"{nom} passera en premier s'il faut enfiler les tenues."
    if args[0] == "quitter":
        if nom in e["ordre"]:
            e["ordre"].remove(nom)
        return f"{nom} quittera sa tenue dès que l'air sera sain."
    _compter(c, e)
    if nom not in e["portees"]:
        if not e["rangees"] or max(e["rangees"]) < 30:
            raise Interdit("Aucune tenue n'est prête.")
        _enfiler(e, nom)
    if nom not in e["ordre"]:
        e["ordre"].append(nom)
    if getattr(c, "bord3d", None) is not None:
        c.bord3d.en_tenue = frozenset(e["portees"])
    return f"{nom} est en tenue, avec {e['portees'][nom] / 60:.0f} heures d'air."


def decrire(c):
    e, n = _lire(c), OB.nombre(c, "combinaison")
    lignes = [f"{n} tenue(s) d'EVA à bord. Chacune fait respirer une personne {AUTONOMIE // 60:.0f} heures."]
    lignes += [f"  {nom} : encore {round(m / 60, 1):g} h" for nom, m in sorted(e["portees"].items())]
    vides = [m for m in e["rangees"] if m < AUTONOMIE]
    if vides:
        lignes.append(f"  {len(vides)} en recharge au vestiaire.")
    if e["priorite"]:
        lignes.append("D'abord pour : " + ", ".join(e["priorite"]) + ".")
    return "\n".join(lignes)


AIDE = """TENUES    tenues                              les tenues d'EVA, et qui en porte une
          tenues abord NOM                    qui passe en premier quand l'air manque
          tenues mettre|quitter NOM           pour entrer dans une pièce vidée"""
