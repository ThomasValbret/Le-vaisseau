"""Les choses que l'on range, porte, use, perd et voit brûler.

Une pile est un tas d'objets pareils sur une case : {id, objet, case, nombre, etat}. Son poids, son volume, ce
qu'elle craint viennent de objets/physique.py. L'état tient dans q["objets"] = {suite, piles, feux} ; un feu est
[x, y, force], ou [x, y, étage, force] ; la force va de 0 à 1000.
"""

from bisect import bisect_right
from dataclasses import replace
from types import SimpleNamespace

from objets.physique import abime, physique

from . import besoins as B, hematologie as HEM, immunologie as IM
from . import rangements as R
from .contenu import LIEUX, TUILES
from .rangements import froid, specialises
from .histoire import tirage
from .vaisseau import VOISINS, Interdit, decaler

CHARGE = 30              # kg que l'on porte d'un coup, ou un seul objet s'il pèse plus
SEUIL = 300
# Où chaque chose a sa place, du meilleur endroit au pire ; la soute accepte tout.
PLACES = {"rations": ("soute", "cuisine"), "medicaments": ("medical",), "composants": ("atelier",), "outils": ("atelier",), "extincteur": ("recycleur", "pilotage", "cuisine"),
          "combinaison": ("vestiaire", "armurerie"), "livres": ("couchette", "dortoir"), "tissus": ("couchette", "dortoir"), "dechets": ()}
PLACES.update({k: ("medical",) for k in ("antibiotiques","antalgiques","antiviraux","antifongiques","supplements_nutritionnels","boite_pansements","sang")})
AU_MUR = {"extincteur": 1, "combinaison": 2}   # accrochés près de là où ils servent : combien par tuile
PRIX = {"medicaments": 8, "composants": 10, "outils": 20, "extincteur": 10, "combinaison": 60, "tissus": 2}


PLACES.update({"contraceptifs":("medical",),"lait_infantile":("cuisine","medical")})
PRIX.update({"contraceptifs":1,"lait_infantile":4,"boite_pansements":5,"antibiotiques":12,"antalgiques":4,"antiviraux":20,"antifongiques":12,"supplements_nutritionnels":3})
PLACES.update({k:("medical",) for k in HEM.POCHES})
PRIX.update({k:25 for k in HEM.POCHES})
PLACES.update({k:("medical",) for k in IM.VACCINS})
PRIX.update({k:15 for k in IM.VACCINS})


def fiche(id_):
    """La fiche physique d'une unité. Voir objets/physique.py."""
    p = physique(id_)
    if p is None:
        raise Interdit("Objet inconnu.")
    return p


def charge_de(c, objet):
    """(kg, litres) d'une unité à bord. Une ration pèse et tient selon ce que l'on a choisi d'embarquer."""
    f = fiche(objet)
    if objet != "rations":
        return f.masse, f.litres
    from . import vivres as VI  # il a besoin de ce fichier
    return VI.kilos(c, f.masse), VI.litres(c, f.litres)


def etat(c):
    return c.vie["quarts"].setdefault("objets", {"suite": 1, "piles": [], "feux": []})


def dotation(c):
    """Ce qu'un port remet à bord, pour cet équipage et ces soutes."""
    n = len(c.equipage) + 1
    from . import vivres as VI  # il a besoin de ce fichier
    return {"rations": VI.voulu(c), "medicaments": 2 * n, "composants": 10 + 2 * n, "outils": 1 + n // 6, "extincteur": 2 + n // 10, "combinaison": max(2 + n // 12, 2 * c.vaisseau.nombre("vestiaire")), "livres": 2 * n, "tissus": 2 * n}


def nombre(c, objet):
    return sum(p["nombre"] for p in etat(c)["piles"] if p["objet"] == objet)


def poids(c):
    """Tonnes de choses à bord."""
    return round(sum(p["nombre"] * charge_de(c, p["objet"])[0] for p in etat(c)["piles"]) / 1000, 2)


# --- Ranger -----------------------------------------------------------------------------------
def _support(objet, type_):
    """Le support de chantier/rangements.py où va cet objet sur cette tuile, ou None s'il se pend au mur, sans support."""
    if type_ in specialises.LOCAUX:
        return specialises.support(type_, fiche(objet))
    return "rack_arrimage" if type_ == "soute" else None if objet in AU_MUR else "casier_sec"


def _rangement(objet):
    """La fiche, comme la lit chantier/rangements.py : les déchets sont en sacs scellés, les livres sont à quelqu'un."""
    f = fiche(objet)
    return {"categorie": {"livres": "souvenir"}.get(objet, f.categorie), "conservation": f.conservation, "danger": "" if objet == "dechets" else f.danger, "masse": f.masse, "litres": f.litres}


def peut_ranger(vaisseau, objet, case, kg=0, litres=0):
    """None si cet objet a sa place sur cette case, sinon pourquoi. kg, litres : ce qui s'y trouve déjà."""
    case = tuple(case)
    d = vaisseau.cases.get(case) or {}
    t = d.get("equipement")
    if not t:
        return "Il n'y a rien ici pour ranger."
    if t["etat"] < SEUIL:
        return "Ce rangement est hors d'usage."
    if objet in HEM.POCHES or objet in IM.VACCINS:
        if t["type"]!="armoire_froide_medicale":return "Produit à conserver dans une armoire froide médicale."
    if t["type"] in specialises.LOCAUX:
        return froid.motif(vaisseau, fiche(objet), case, t["type"])
    if t["type"] != "soute" and t["type"] not in PLACES.get(objet, ()):
        return f"{TUILES[t['type']]['nom']} : ce n'est pas la place de ça."
    support = _support(objet, t["type"])
    # L'air d'une pièce change vite et la nuit en tient compte ; ici on ne regarde que le rangement.
    return support and R.peut_ranger(SimpleNamespace(cases={case: d}, compartiments=lambda: [((case,), True)]), _rangement(objet), case, emplacement=R.Emplacement("tuile:" + t["type"], support, kg, litres))


def libre(c, case, objet):
    """Unités de cet objet qui tiennent encore sur cette case, en poids et en volume."""
    f, case = fiche(objet), tuple(case)
    f = replace(f, masse=charge_de(c, objet)[0], litres=charge_de(c, objet)[1])
    la = [(p["nombre"], replace(fiche(p["objet"]), **dict(zip(("masse", "litres"), charge_de(c, p["objet"])))), p["objet"]) for p in etat(c)["piles"] if tuple(p["case"]) == case]
    type_ = ((c.vaisseau.cases.get(case) or {}).get("equipement") or {}).get("type")
    if type_ in specialises.LOCAUX:
        return specialises.capacite(c.vaisseau, f, case, type_, [(n, g) for n, g, _ in la])
    support = _support(objet, type_)
    if not support:
        return max(0, AU_MUR[objet] - sum(n for n, _, x in la if x == objet))
    la, s = [(n, g) for n, g, x in la if _support(x, type_) == support], R.SUPPORTS[support]     # une tuile peut porter plusieurs supports
    return max(0, int(min((s.volume_l - sum(n * g.litres for n, g in la)) / f.litres, (s.charge_kg - sum(n * g.masse for n, g in la)) / f.masse) + 1e-9))


def places(c, plan, objet):
    """Rangements où il reste de la place, les meilleurs d'abord."""
    connus = {"soute", *specialises.LOCAUX}.union(*PLACES.values())
    speciaux = [t for t in specialises.LOCAUX if t in plan.tuiles]
    types = dict.fromkeys((*speciaux, *PLACES.get(objet, ()), *sorted(set(plan.tuiles) - connus), "soute"))     # un local spécialisé, puis une tuile nouvelle, passe avant la soute
    return [k for t in types for k, _ in plan.tuiles.get(t, ()) if not peut_ranger(c.vaisseau, objet, k) and libre(c, k, objet)]


def refus(c, objet, case):
    """Pourquoi on ne peut rien poser de plus ici, ou None. Par terre, on peut toujours."""
    if not (c.vaisseau.cases.get(tuple(case)) or {}).get("equipement"):
        return None
    return peut_ranger(c.vaisseau, objet, case) or (None if libre(c, case, objet) else "Ce rangement est plein.")


def accueil(c, objet, case):
    """Unités que l'on peut poser ici, au plus une charge."""
    n = une_charge(objet)
    if not (c.vaisseau.cases.get(tuple(case)) or {}).get("equipement"):
        return n
    return 0 if peut_ranger(c.vaisseau, objet, case) else min(n, libre(c, case, objet))


def range_(c, pile):
    return peut_ranger(c.vaisseau, pile["objet"], pile["case"]) is None


def trouver(c, id_):
    p = next((p for p in etat(c)["piles"] if p["id"] == id_), None)
    if not p:
        raise Interdit("Cet objet n'est plus là.")
    return p


def poser(c, objet, n, case, etat_=1000):
    """Pose n unités sur une case ; elles rejoignent la pile semblable qui s'y trouve."""
    o = etat(c)
    if n <= 0:
        return
    p = next((p for p in o["piles"] if p["objet"] == objet and tuple(p["case"]) == tuple(case)), None)
    if p:
        p["etat"] = (p["etat"] * p["nombre"] + etat_ * n) // (p["nombre"] + n)
        p["nombre"] += n
    else:
        o["piles"].append({"id": o["suite"], "objet": objet, "case": list(case), "nombre": n, "etat": etat_})
        o["suite"] += 1


def retirer(c, pile, n):
    n = min(n, pile["nombre"])
    pile["nombre"] -= n
    if pile["nombre"] <= 0:
        etat(c)["piles"].remove(pile)
    return n


def consommer(c, objet, n):
    """Prend n unités où elles se trouvent. Renvoie ce que l'on a vraiment eu."""
    eu = 0
    for p in sorted((p for p in etat(c)["piles"] if p["objet"] == objet), key=lambda p: (p["etat"], p["id"])):
        if eu >= n:
            break
        eu += retirer(c, p, n - eu)
    return eu


def prendre_case(c, objet, n, case):
    """Prend d'abord sur cette case, puis ailleurs. Renvoie ce que l'on a vraiment eu."""
    eu = 0
    pile = next((p for p in etat(c)["piles"] if p["objet"] == objet and tuple(p["case"]) == tuple(case)), None)
    if pile:
        eu += retirer(c, pile, n)
    if eu < n:
        eu += consommer(c, objet, n - eu)
    return eu


def une_charge(objet):
    return max(1, int(CHARGE // fiche(objet).masse))


def ravitailler(c, plan, payer=True):
    """Le port complète ce qui manque et reprend les déchets. L'ONU paie pour les siens. Renvoie le prix."""
    o, cout = etat(c), 0
    o["piles"], o["sacs"] = [p for p in o["piles"] if p["objet"] != "dechets"], 0
    for objet, voulu in dotation(c).items():
        manque = voulu - nombre(c, objet)
        if payer and not c.onu and PRIX.get(objet):
            manque = min(manque, max(0, c.credits - cout) // PRIX[objet])
            cout += max(0, manque) * PRIX[objet]
        cases = places(c, plan, objet)
        par = {"rations": TUILES["soute"]["rations"], "extincteur": 1}.get(objet, voulu)
        while manque > 0 and cases:
            for k in list(cases):
                n = min(manque, par, libre(c, k, objet))
                if n <= 0:
                    cases.remove(k)
                    continue
                poser(c, objet, n, k)
                manque -= n
                if manque <= 0:
                    break
    c.credits -= cout
    return cout


# --- S'user, se gâter ----------------------------------------------------------------------------
def user(c, porte, jours):
    """Use ce que quelqu'un tient. Vrai si l'objet vient de rendre l'âme."""
    u = fiche(porte["objet"]).usure
    if u:
        porte["use"] = porte.get("use", 0) + 1000 * jours / u
        n = int(porte["use"])
        porte["use"] -= n
        porte["etat"] = max(0, porte["etat"] - n)
    return porte["etat"] <= 0


def _sacs(c, plan):
    """Met en sacs ce que besoins.py a compté depuis hier, et reprend ce que l'on a largué."""
    o, kg = etat(c), B.kilos(c)
    n = kg - o.get("sacs", 0)
    if n < 0:
        consommer(c, "dechets", -n)
    elif n and (cases := places(c, plan, "dechets") or plan.libres):
        poser(c, "dechets", n, cases[-1])
    o["sacs"] = kg


def nuit(c, plan):
    """Une journée de plus : on mange, on jette, et ce qui traîne se gâte. Renvoie [(texte, pause)]."""
    r, bouches = [], len(c.equipage) + 1
    if c.mission:
        from . import intendance as INT
        if INT.couvert(c):
            manques = sum(len(s.get("manques", ())) for s in (c.vie.get("repas", {}).get("hier") or {}).values())
            if manques:
                r.append((f"Il n'y a plus à manger pour tout le monde : {manques} portion(s) ont manqué.", True))
        else:
            bouches -= min(bouches, c.vaisseau.somme("nourrit"))
            eu = consommer(c, "rations", bouches)
            if eu < bouches:
                c.vie["fatigue"] = min(100, c.vie["fatigue"] + 6)
                r.append((f"Il n'y a plus à manger pour tout le monde : {eu} rations pour {bouches} personnes.", True))
        _sacs(c, plan)
    for p in list(etat(c)["piles"]):
        f = fiche(p["objet"])
        dehors = tuple(p["case"]) not in plan.air
        if p["objet"] in HEM.POCHES and not dehors and range_(c,p):
            # Produit biologique périssable même sous conservation correcte.
            p["etat"]=max(0,p["etat"]-20)
            if p["etat"]<=0:
                etat(c)["piles"].remove(p)
                kg=max(1,round(p["nombre"]*f.masse))
                poser(c,"dechets",kg,p["case"])
                if c.mission:
                    B.jeter(c,kg)
                    etat(c)["sacs"]=B.kilos(c)
                r.append((f"{f.nom} : {p['nombre']} de périmés.",False))
            continue
        if dehors or not range_(c, p):
            jours = 1 if dehors or f.garde < 50 else 10 * ((c.jour + p["id"]) % 10 == 0)      # l'état est entier : une perte lente se compte par dix jours
            p["etat"] = abime(f, p["etat"], jours, conserve=False, subit=("vide", "froid") if dehors else ())
            if p["etat"] <= 0:
                r.append((f"{f.nom} : {p['nombre']} de perdus, à traîner au mauvais endroit.", False))
                etat(c)["piles"].remove(p)
                kg = max(1, round(p["nombre"] * f.masse))
                poser(c, "dechets", kg, p["case"])
                if c.mission:
                    B.jeter(c, kg)
                    etat(c)["sacs"] = B.kilos(c)
    # Une machine abîmée peut prendre feu.
    for k, t in plan.tuiles_electriques():
        if k in plan.air and SEUIL // 3 < t["etat"] < 500 and tirage(c.graine, "feu", *k, c.jour) % 1000 < (500 - t["etat"]) // 12:
            r.append((allumer(c, k), True))
    return r


# --- Le feu --------------------------------------------------------------------------------------------
def allumer(c, case, force=150):
    feux = etat(c)["feux"]
    if not any(f[:-1] == list(case) for f in feux):
        feux.append([*case, force])
    t = c.vaisseau.dessus(tuple(case))
    return "Au feu : " + (TUILES[t["type"]]["nom"].lower() if t else "à bord") + "."


def combustible(c, case):
    """Ce qu'il y a à brûler ici, de 0 à 100 et plus."""
    t = (c.vaisseau.cases.get(tuple(case)) or {}).get("equipement")
    return (25 if t and t["etat"] > 0 else 0) + min(150, sum(fiche(p["objet"]).inflammable * min(1, p["nombre"] * fiche(p["objet"]).masse / 20) for p in etat(c)["piles"] if tuple(p["case"]) == tuple(case)))


def bruler(c, plan):
    """Une minute de feu : il grandit, abîme, gagne les cases voisines. Renvoie [(texte, case)]."""
    o, r, minute = etat(c), [], c.vie["quarts"]["minute"]
    for f in list(o["feux"]):
        case = tuple(f[:-1])
        reste = combustible(c, case)
        f[-1] += -200 if case not in plan.air else round(reste / 4) - 4
        if f[-1] <= 0:
            o["feux"].remove(f)
            continue
        f[-1] = min(1000, f[-1])
        for tuile in (c.vaisseau.cases.get(case) or {}).values():
            if tuile and tirage(c.graine, "brule", *case, c.jour, minute) % 1000 < f[-1]:
                tuile["etat"] = max(0, tuile["etat"] - 4)
        for p in [p for p in o["piles"] if tuple(p["case"]) == case]:
            x = fiche(p["objet"])
            if x.danger == "explosif" and f[-1] > 500:
                r.append((f"{x.nom} : ça explose !", case))
                o["piles"].remove(p)
                f[-1] = 1000
                for tuile in (c.vaisseau.cases.get(case) or {}).values():
                    if tuile:
                        tuile["etat"] = max(0, tuile["etat"] - 400)
                continue
            p["etat"] -= x.inflammable * f[-1] // 3000
            if p["etat"] <= 0:
                o["piles"].remove(p)
                r.append((f"{x.nom} : {p['nombre']} partis en fumée.", case))
        n = tirage(c.graine, "gagne", *case, c.jour, minute)
        if getattr(c, "bord3d", None) is not None:
            # Import tardif : le volume 3D lit les feux de la carrière.
            from . import bord3d as B3
            voisins = [k for k in (B3.pas_volume(c, case) or ()) if k in plan.sol]
            b = voisins[n % len(voisins)] if voisins else None
        else:
            b = decaler(case, *VOISINS[n // 1000 % 4])
            if n // 4000 % 8 == 0 and plan.vaisseau.monte(case):  # par la trappe, il monte
                b = decaler(case, 0, 0, 1)
        if b is not None and n % 1000 < f[-1] // 12 and b in plan.sol and combustible(c, b) and not any(tuple(x[:-1]) == b for x in o["feux"]):
            o["feux"].append([*b, 60])
            r.append(("Le feu gagne.", b))
    return r


def purger(c, plan, case):
    """Ouvrir une pièce sur le vide : plus d'air, plus de feu. Ce qui craint le vide en souffre."""
    n = plan.piece.get(tuple(case))
    if n is None:
        raise Interdit("Cette pièce ne se vide pas.")
    cases = {k for k, i in plan.piece.items() if i == n}
    dedans = [x for x, g in c.vie["quarts"]["gens"].items() if tuple(g["case"]) in cases]
    if dedans:
        raise Interdit(f"Il y a encore quelqu'un dedans : {', '.join(dedans)}.")
    o = etat(c)
    o["feux"] = [f for f in o["feux"] if tuple(f[:-1]) not in cases]
    for p in list(o["piles"]):
        if tuple(p["case"]) in cases:
            p["etat"] = abime(fiche(p["objet"]), p["etat"], 5, subit=("vide", "froid"))
            if p["etat"] <= 0:
                o["piles"].remove(p)


def vue(c, plan):
    """Ce que la page montre."""
    o = etat(c)
    piles = []
    for p in o["piles"]:
        f = fiche(p["objet"])
        piles.append({"id": p["id"], "objet": p["objet"], "nom": f.nom, "case": p["case"], "nombre": p["nombre"], "kg": round(p["nombre"] * charge_de(c, p["objet"])[0], 1), "litres": round(p["nombre"] * charge_de(c, p["objet"])[1]), "etat": p["etat"],
                      "inflammable": f.inflammable, "danger": f.danger, "range": range_(c, p)})
    return {"piles": piles, "feux": o["feux"], "tonnes": poids(c), "jours": nombre(c, "rations") // max(1, len(c.equipage) + 1 - c.vaisseau.somme("nourrit")), "litres": R.SUPPORTS["rack_arrimage"].volume_l, "charge": R.SUPPORTS["rack_arrimage"].charge_kg}


def sources_pharmacie(c):
    """Le port atteint, sa réserve et son producteur de médicaments, selon leur disponibilité."""
    from . import allegeance as A, detours as DT

    lieu = DT.port_amarrage(c)
    if lieu not in LIEUX or A.refuse(c, lieu):
        return None
    reserve = c.societe.get("stocks", {}).get(lieu, {})
    vendeurs = c.societe.get("vendeurs", {}).get("médicaments", {})
    for site, quantite in sorted(vendeurs.items()):
        vendeur, _, region = site.rpartition("@")
        if quantite > 0 and region == lieu and vendeur in c.societe.get("orgs", {}):
            return lieu, reserve, vendeur
    return (lieu, reserve, None) if reserve.get("médicaments", 0) > 0 else None


def _recu_pharmacie(c, lieu, vendeur, objet, livre, cout):
    from societe.catalogue import org
    from . import identifiants as IDS, temoignages as TEM

    origine = org(c.societe, vendeur).nom if vendeur else "la réserve régionale"
    article = fiche(objet)
    texte = f"{origine} livre {livre} unité(s) de {article.nom} à {lieu} pour {cout} crédits."
    reference = IDS.allouer(c.societe, "pharmacie-", "numero_achat_pharmacie")
    TEM.verser_document(c, "pharmacie", reference, "livraison", {
        "source": vendeur or lieu, "lieu": lieu, "objet": objet, "nombre": livre,
        "masse_kg": livre * article.masse, "credits": cout, "texte": texte,
    }, destinataire=IDS.personne(c))
    c.noter(texte)


def commander_pharmacie(c, objet, nombre):
    """Approvisionnement explicite au port, débité et limité par le rangement réel."""
    from . import bord3d as B3, communications as CO, quarts as Q

    if type(nombre) is not int or not 1 <= nombre <= 10000:
        raise Interdit("Quantité pharmaceutique invalide.")
    if objet not in ("antibiotiques", "antalgiques", "antiviraux", "antifongiques",
                     "supplements_nutritionnels", "boite_pansements", "contraceptifs",
                     "lait_infantile", *HEM.POCHES, *IM.VACCINS):
        raise Interdit("Article pharmaceutique indisponible.")
    sources = sources_pharmacie(c)
    if sources is None:
        raise Interdit("Le service pharmaceutique local n'est pas accessible.")
    lieu, reserve, vendeur = sources
    prix = 0 if c.onu else PRIX[objet]
    restant = min(nombre, int(max(0, c.credits) // prix)) if prix else nombre
    points = fiche(objet).masse / (1000 * CO.TONNES_PAR_POINT_STOCK)
    stock = max(0., reserve.get("médicaments", 0))
    # Employer le même produit pour borner la livraison et débiter la réserve.
    disponibles = bisect_right(range(restant + 1), stock, key=lambda unites: unites * points) - 1
    if vendeur is None:
        restant = min(restant, disponibles)
    if not restant:
        return 0
    if "solaire" not in c.vie:
        B3.placer_solaire(c)
    if not Q.actif(c):
        Q.activer(c)
    plan = Q.Plan(c)
    livre = 0
    for case in places(c, plan, objet):
        n = min(restant, accueil(c, objet, case))
        if n > 0:
            poser(c, objet, n, case)
            livre += n
            restant -= n
        if not restant:
            break
    de_la_reserve = min(livre, disponibles)
    du_producteur = livre - de_la_reserve
    c.credits -= livre * prix
    if de_la_reserve:
        # Un achat de quelques unités est inférieur à l'arrondi du commerce à la tonne.
        reserve["médicaments"] = max(0., reserve["médicaments"] - de_la_reserve * points)
        _recu_pharmacie(c, lieu, None, objet, de_la_reserve, de_la_reserve * prix)
    if du_producteur:
        _recu_pharmacie(c, lieu, vendeur, objet, du_producteur, du_producteur * prix)
    return livre
