"""Les vaisseaux que l'on peut obtenir. Le premier est toujours le même ; les autres se méritent.

Un modèle se décrit par ce qu'il doit faire (équipage, vitesse, autonomie, équipements).
composer() en tire un plan en tuiles complet, étanche et alimenté, qui obéit aux mêmes règles
que tout vaisseau bâti à la main.
"""

from math import ceil

from objets import configurations as CF
from societe import catalogue as O
from technologies.catalogue import TECHNOS

from . import allegeance as A
from . import contenu as C
from . import histoire as H
from . import pesanteur as PS
from . import savoir as S
from . import travaux as T
from .modeles import MODELES, VARIANTES
from .vaisseau import COTE, HAUTEUR, TOUR, Interdit, Vaisseau, case, de_tuile, recette

QUETES = {"quete_blanche": "la flotte blanche", "quete_pallas": "les voix de Pallas", "quete_tharsis": "l'essai d'un moteur", "escorte": "l'escorte de L'Aurore"}
ORIGINE = "garant"                # le premier vaisseau, toujours le même
REVENTE = 0.5
AMENDE = 0.1                      # du prix neuf, quand on reconnaît une coque volée
EQUIPAGE_MINIMAL = 0.4            # part de l'équipage prévu sans laquelle on ne quitte pas le quai


def fiche(id_):
    """Les caractéristiques d'un modèle, ou d'une variante écrite « modèle:variante »."""
    modele, _, variante = id_.partition(":")
    if not variante:
        return MODELES[modele]
    m, x = MODELES[modele], VARIANTES[variante]
    plus = {k: n for k, n in m["plus"].items() if k not in x.get("sans", ())}
    for k, n in x.get("plus", {}).items():
        plus[k] = plus.get(k, 0) + n
    garde = {k: v for k, v in m.items() if k not in ("influence", "contact", "quete", "technos", "pavillon")}  # rien de tout cela ne se demande à un receleur
    return {**garde, "nom": f"{m['nom']}, {x['nom']}", "texte": f"{m['texte']} {x['texte']}", "plus": plus, "acceleration": m["acceleration"] * x.get("acceleration", 1),
            "jours": round(m["jours"] * x.get("jours", 1)), **{k: x[k] for k in ("parois", "pavillon") if k in x}}


# --- Dessiner -------------------------------------------------------------------------------
def _pieces(n):
    """Pièces du vaisseau, de la proue à la poupe : (tuiles posées)."""
    def lot(*types):
        return [t for t in types for _ in range(n.get(t, 0))]
    dortoirs, reste = lot("couchette", "dortoir"), []
    quartiers = [dortoirs[i:i + 12] for i in range(0, len(dortoirs), 12)]
    soutes = lot("soute")
    reste += [soutes[i:i + 16] for i in range(0, len(soutes), 16)]
    autres = [lot("automate"), lot("salle_repos"), lot("magasin_munitions", "armurerie")]
    return [p for p in ([*lot("pilotage", "transmissions", "poste_tir", "poste_drones")], lot("archive", "baie_intrusion"), *quartiers, lot("cuisine", "carre", "sanitaires"), lot("alcove", "cabine"), lot("medical"), lot("serre"),
                        lot("recycleur"), *reste, *autres, lot("atelier"), lot("navette", "hangar"), lot("bouclier"), lot("reservoir", "reservoir_liquide"), lot("reacteur")) if p]


def _dessiner(n, parois):
    """Deux rangées de pièces le long d'une coursive. Machines, capteurs et armes contre la coque."""
    pieces, total = _pieces(n), sum(n.values())
    h = 2 if total < 45 else 3 if total < 110 else 4 if total < 220 else 5  # hauteur d'une rangée
    haut, bas = [], []
    for p in pieces:  # la rangée la plus courte prend la pièce suivante
        largeur = max(2, ceil(len(p) / (h - 1)))
        rangee = haut if sum(x for _, x in haut) + len(haut) <= sum(x for _, x in bas) + len(bas) else bas
        rangee.append([p, largeur])
    dehors = sum(n.get(t, 0) for t in ("capteur", "arme", "antimissile", "lance_missiles", "affut_missiles", "lance_leurres", "radiateur", "tuyeres_liquides")) + max(0, sum(n.get(t, 0) for t in ("moteur", "moteur_plasma", "moteur_chimique")) - 2 * h - 2)
    longueur = max(ceil(dehors / 2), *(sum(x for _, x in r) + len(r) - 1 for r in (haut, bas)))  # la coque doit porter tout ce qui se pose dehors
    for r in (haut, bas):  # la dernière pièce s'étire jusqu'à la poupe
        r[-1][1] += longueur - (sum(x for _, x in r) + len(r) - 1)
    x0, y0 = 3, 3
    x1, y1 = x0 + longueur + 1, y0 + 2 * h + 4
    couloir = y0 + h + 2
    v = Vaisseau({}, x1 + 4, y1 + 4)
    metal = parois if parois in C.METAUX else "acier"
    for x in range(x0, x1 + 1):
        for y in range(y0, y1 + 1):
            bord = x in (x0, x1) or y in (y0, y1)
            v.placer((x, y), "coque" if bord else "cloison" if y in (couloir - 1, couloir + 1) else "pont", parois)
    for r, lignes, porte in ((haut, range(y0 + 1, couloir - 1), couloir - 1), (bas, range(y1 - 1, couloir + 1, -1), couloir + 1)):
        x = x0 + 1
        for i, (p, largeur) in enumerate(r):
            v.placer((x + largeur // 2, porte), "porte", metal)
            for c, t in zip([(cx, cy) for cy in lignes for cx in range(x, x + largeur)], p):
                v.placer(c, t, _materiau(t, parois))
            x += largeur
            if i < len(r) - 1:
                for y in lignes:
                    v.placer((x, y), "cloison", parois)
                x += 1
    v.placer((x0, couloir), "sas", metal)
    v.placer((x1, couloir), "sas", metal)
    # Les moteurs occupent la poupe, puis les flancs arrière ; radiateurs ensuite ; armes et capteurs depuis la proue.
    moteurs = [t for t in ("moteur_chimique", "moteur", "moteur_plasma") for _ in range(n.get(t, 0))]
    poupe = [(x1 + 1, couloir + s * d) for d in range(1, h + 2) for s in (-1, 1)]
    flancs = [(x, y) for x in range(x0 + 1, x1) for y in (y0 - 1, y1 + 1)]
    avant = [t for t in ("tuyeres_liquides", "capteur", "arme", "antimissile", "lance_missiles", "affut_missiles", "lance_leurres") for _ in range(n.get(t, 0))]
    arriere = moteurs[len(poupe):] + ["radiateur"] * n["radiateur"]
    if len(avant) + len(arriere) > len(flancs):
        raise ValueError("Plus de place contre la coque.")
    for c, t in [*zip(poupe, moteurs), *zip(flancs, avant), *zip(reversed(flancs), arriere)]:
        v.placer(c, t, "aluminium" if t == "radiateur" else _materiau(t, parois))
    return v


def _tour(n, parois, bras=0):
    """Une pile d'étages au-dessus des moteurs : la poussée fait le sol. Deux rangées de pièces par étage, une échelle au bout de la coursive."""
    pieces, total = _pieces(n), sum(n.values())
    vie = lambda p: bool(bras) and p[0] in PS.VIVRE
    if bras:  # ce qui tournera fait des étages à part, entre la passerelle et les machines
        pieces = [p for p in pieces if p[0] in ("pilotage", "transmissions", "archive", "baie_intrusion")] + [p for p in pieces if vie(p)] + [p for p in pieces if not vie(p) and p[0] not in ("pilotage", "transmissions", "archive", "baie_intrusion")]
    h = 2 if total < 60 else 3 if total < 160 else 4 if total < 320 else 5
    salle = (h - 1) * (2 * h + 3)  # une longue file de réservoirs se répartit sur plusieurs étages
    pieces = [p[i:i + salle] for p in pieces for i in range(0, len(p), salle)]
    cote = max(2 * h + 3, *(ceil(len(p) / (h - 1)) for p in pieces))
    dehors = sum(n.get(t, 0) for t in ("capteur", "arme", "antimissile", "lance_missiles", "affut_missiles", "lance_leurres", "radiateur", "tuyeres_liquides"))
    while True:
        rangees = [[]]
        for p in pieces:  # de la proue vers les machines
            large = max(2, ceil(len(p) / (h - 1)))
            if rangees[-1] and vie(p) != vie(rangees[-1][-1][0]):  # on change d'étage
                rangees += [[[[], cote]], []] if len(rangees) % 2 else [[]]
            if rangees[-1] and sum(x for _, x in rangees[-1]) + len(rangees[-1]) + large > cote:
                rangees.append([])
            rangees[-1].append([p, large])
        rangees += [[[[], cote]]] if len(rangees) % 2 else []
        etages = len(rangees) // 2
        if 2 * cote * etages >= dehors:
            break
        cote += 1
    x0, y0 = 3, 3
    x1, y1, couloir = x0 + cote + 1, y0 + 2 * h + 4, y0 + h + 2
    v = Vaisseau({}, x1 + 4, y1 + 4)
    v.etages, v.axe = etages + 1, list(TOUR)
    metal = parois if parois in C.METAUX else "acier"
    for i in range(etages):
        z = etages - i
        for x in range(x0, x1 + 1):
            for y in range(y0, y1 + 1):
                bord = x in (x0, x1) or y in (y0, y1)
                v.placer((x, y, z), "coque" if bord else "cloison" if y in (couloir - 1, couloir + 1) else "pont", parois)
        for r, lignes, porte in ((rangees[2 * i], range(y0 + 1, couloir - 1), couloir - 1), (rangees[2 * i + 1], range(y1 - 1, couloir + 1, -1), couloir + 1)):
            r[-1][1] += cote - (sum(x for _, x in r) + len(r) - 1)
            x = x0 + 1
            for j, (p, large) in enumerate(r):
                v.placer((x + large // 2, porte, z), "porte", metal)
                for c, t in zip([(cx, cy, z) for cy in lignes for cx in range(x, x + large)], p):
                    v.placer(c, t, _materiau(t, parois))
                x += large
                if j < len(r) - 1:
                    for y in lignes:
                        v.placer((x, y, z), "cloison", parois)
                    x += 1
        if i:
            v.placer((x0 + 1, couloir, z), "echelle", metal)
        if i in (0, etages - 1):
            v.placer((x1, couloir, z), "sas", metal)
    # Moteurs sous le dernier étage, du centre vers les bords et deux par deux ; armes et capteurs en haut, radiateurs en bas.
    mx, my = (x0 + x1) / 2, couloir
    dessous = sorted((((x, y), (x0 + x1 - x, 2 * couloir - y)) for x in range(x0, x1 + 1) for y in range(y0, couloir + 1) if (y, x) < (couloir, mx)), key=lambda p: ((p[0][0] - mx) ** 2 + (p[0][1] - my) ** 2, p))
    moteurs = [t for t in ("moteur_chimique", "moteur", "moteur_plasma") for _ in range(n.get(t, 0))]
    flancs = [(x, y, z) for z in range(etages, 0, -1) for x in range(x0 + 1, x1) for y in (y0 - 1, y1 + 1)]
    avant = [t for t in ("tuyeres_liquides", "capteur", "arme", "antimissile", "lance_missiles", "affut_missiles", "lance_leurres") for _ in range(n.get(t, 0))]
    if len(moteurs) > 2 * len(dessous):
        raise ValueError("Plus de place sous la coque.")
    for c, t in [*zip([c for p in dessous for c in p], moteurs), *zip(flancs, avant), *zip(reversed(flancs), ["radiateur"] * n["radiateur"])]:
        v.placer(c, t, "aluminium" if t == "radiateur" else _materiau(t, parois))
    if bras:
        PS.tourner(v, bras)
    return v


def _materiau(type_, parois):
    return parois if parois in C.TUILES[type_]["materiaux"] else C.TUILES[type_]["materiaux"][0]


_plans = {}


def composer(modele):
    """Le vaisseau neuf d'un modèle du catalogue."""
    if modele == ORIGINE:
        return Vaisseau.depart()
    if modele not in _plans:
        _plans[modele] = batir(fiche(modele), modele).exporter()
    return Vaisseau.importer(_plans[modele])


def batir(m, nom):
    """Un vaisseau neuf d'après sa fiche. On ajuste machines, moteurs et réserves jusqu'à ce que tout suffise. Sans équipage ni passagers, rien de ce qui fait vivre."""
    gens, moteur, parois = m["equipage"], m.get("moteur", "moteur"), m.get("parois", "acier")
    bord = gens + m["plus"].get("cabine", 0)
    n = {"pilotage": 2 + gens // 60, "transmissions": 1 + gens // 80, "archive": 1, "cuisine": 1 + gens // 50, "medical": 1, "atelier": 1, "capteur": 1,
         "dortoir": ceil(gens / 6), "reacteur": 1, "radiateur": 2, moteur: 2}
    if not bord:
        n.update(pilotage=1, cuisine=0, medical=0, atelier=0)
    for k, x in m["plus"].items():
        n[k] = n.get(k, 0) + x if k not in ("archive", "capteur", "medical", "atelier") else x
    # Qui porte des armes ou des drones a de quoi les commander : sans leur poste, ils valent moins.
    armes = sum(n.get(k, 0) for k in ("arme", "lance_missiles", "affut_missiles", "antimissile"))
    if armes:
        n["poste_tir"] = 1 + armes // 8
        n["moteur_chimique"], n["reservoir_liquide"] = 2, 2   # la fusion pousse trop peu pour esquiver
    if n.get("hangar"):
        n["poste_drones"] = 1
    n["recycleur"] = n.get("recycleur", 0) + ceil(bord / C.TUILES["recycleur"]["air"])
    n["soute"] = n.get("soute", 0) + ceil(bord * m["jours"] / C.TUILES["soute"]["rations"])
    n["sanitaires"] = n.get("sanitaires", 0) + ceil(bord / C.TUILES["sanitaires"]["hygiene"])
    n["carre"] = n.get("carre", 0) + bord // C.TUILES["carre"]["reunit"]
    n["alcove"] = n.get("alcove", 0) + bord // 30
    n["reservoir"] = 1
    if m.get("debattement", 1) == 0:
        n["tuyeres_liquides"] = 4  # sans tuyère orientable, il faut des rétrofusées pour se retourner
    # La série doit être réalisable sans découverte en cours de partie.
    montage = CF.moins_chere(m.get("regimes", ()), {k for k, t in TECHNOS.items() if not t.palier})
    if montage is None:
        raise ValueError(f"Aucun montage de série compatible avec les régimes de {nom}.")
    for _ in range(300):
        v = (_tour if m.get("forme", "tour") == "tour" else _dessiner)(n, parois, **({"bras": m.get("bras", 0)} if m.get("forme", "tour") == "tour" else {}))
        if montage != "fixe":
            for _, t in v.tuiles():
                tuile = C.TUILES[t["type"]]
                if tuile["couche"] == "equipement" and tuile["lieu"] == "interieur":
                    t["config"] = montage
        b = v.bilan(personnes=bord)
        if b["energie_utilisee"] > 0.95 * b["energie_produite"]:
            n["reacteur"] += 1
        elif b["chaleur"] > 0.95 * b["evacuation"]:
            n["radiateur"] += 1
        elif b["acceleration"] < m["acceleration"]:
            n[moteur] += max(1, int((m["acceleration"] - b["acceleration"]) * b["masse"] / C.TUILES[moteur]["poussee"] / 2))
        elif b["ergols"] < m["jours"]:
            n["reservoir"] += max(1, int((m["jours"] - b["ergols"]) * v.debit() / C.TUILES["reservoir"]["tonnes"]))
        else:
            break
    else:
        raise ValueError(f"Plan impossible : {nom}.")
    v.debattement = float(m.get("debattement", 1))
    return v


def cout(v):
    """Valeur des tuiles aux prix de base, selon leur état."""
    total = 0
    for _, t in v.tuiles():
        tonnes, comp = recette(t["type"], t["materiau"])
        valeur = tonnes * C.MATERIAUX[t["materiau"]]["prix"] + comp * C.PRIX_COMPOSANT
        total += valeur * CF.CONFIGURATIONS[t.get("config", "fixe")].prix * t["etat"] / 1000
    return total


def prix(c, modele):
    """(montant, monnaie) : l'influence d'un vaisseau attribué, ou les crédits d'un vaisseau vendu."""
    m, variante = fiche(modele), modele.partition(":")[2]
    if "influence" in m:
        return m["influence"], "influence"
    return round(cout(composer(modele)) * 1.2 * (VARIANTES[variante]["prix"] if variante else 1) * c.statut()["pieces"] * H.cout_de_l_ere(c.monde) / 100) * 100, "credits"


# --- Obtenir ---------------------------------------------------------------------------------
def obstacles(c, modele):
    """Tout ce qui manque pour l'obtenir, en clair."""
    m, p = fiche(modele), []
    if ":" in modele and modele not in occasions(c):
        return ["personne n'en vend ici aujourd'hui"]
    o = O.ORGS[m["origine"]]
    faction = O.FACTION[o.lieu]
    if c.rang < m["grade"]:
        p.append(f"grade : {C.GRADES[m['grade']]['nom'].lower()}")
    if c.allegeance["statut"] not in m.get("pavillon", C.STATUTS):
        p.append("réservé aux " + ("vaisseaux de l'ONU" if m["pavillon"] == ("onu",) else "corsaires et aux pirates"))
    if "contact" in m and T.contact(c, m["origine"]) < m["contact"]:
        p.append(f"confiance {O.de(m['origine'])} : {T.contact(c, m['origine'])} sur {m['contact']}")
    if "quete" in m and not quete_faite(c, m["quete"]):
        p.append(f"quête : {QUETES[m['quete']]}")
    if "technos" in m and not any(c.bord.monde.disponible(t, H.LIEU[f]) for t in m["technos"] for f in {A.servi(c), faction}):
        p.append("technologie : " + " ou ".join(TECHNOS[t].nom.lower() for t in m["technos"]))
    if c.lieu != o.lieu and ":" not in modele:
        p.append(f"se trouve {O.OU[o.lieu]}")
    n, monnaie = prix(c, modele)
    if monnaie == "influence" and c.relations[faction] < n:
        p.append(f"influence {H.DE[faction].replace('de ', 'auprès de ', 1)} : {c.relations[faction]} sur {n}")
    if monnaie == "credits" and c.credits < n:
        p.append(f"crédits : {c.credits} sur {n}")
    return p


def quete_faite(c, q):
    return c.acte >= 5 if q == "escorte" else q in c.drapeaux


def occasions(c):
    """Ce que l'on propose à voix basse pendant cette escale : un ou deux vaisseaux sans papiers, parfois aucun."""
    r = []
    for i in range(2):
        n = H.tirage(c.graine, "receleur", c.lieu, c.jour - c.quai, i)
        choix = [f"{k}:{v}" for k, m in MODELES.items() if m["grade"] <= c.rang + 1 and k != "amiral"
                 for v, x in VARIANTES.items() if c.allegeance["statut"] in x.get("pavillon", C.STATUTS)]
        if n % 5 < 2:
            r.append(choix[n // 5 % len(choix)])
    return list(dict.fromkeys(r))


def user(v, bornes, *cles):
    """Donne à chaque tuile l'état d'un vaisseau qui a vécu."""
    bas, haut = bornes
    for k, t in list(v.tuiles()):
        t["etat"] = bas + H.tirage(*cles, *k, t["type"]) % (haut - bas)
    return v


def controler(c):
    """À l'arrivée : dans le port qui l'a construit, une coque volée se reconnaît une fois sur trois."""
    modele, _, variante = c.modele.partition(":")
    if variante != "vole" or c.lieu != O.ORGS[MODELES[modele]["origine"]].lieu or H.tirage(c.graine, "coque", c.jour) % 3:
        return
    n = min(c.credits, round(cout(composer(modele)) * AMENDE / 10) * 10)
    c.credits -= n
    c.relations[C.LIEUX[c.lieu]["faction"]] -= 4
    T.lier(c, MODELES[modele]["origine"], -8)
    c.noter(f"Un mécanicien du port a reconnu la coque. Amende : {n} crédits. Pour en finir : regulariser.")


def regulariser(c):
    """On paie au propriétaire ce que le receleur n'a pas demandé, et la coque retrouve son nom."""
    c._a_quai()
    modele, _, variante = c.modele.partition(":")
    if variante != "vole":
        raise Interdit("Ce vaisseau n'a rien à se reprocher.")
    n = round(cout(composer(modele)) * (1 - VARIANTES["vole"]["prix"]) / 100) * 100
    if n > c.credits:
        raise Interdit(f"Le propriétaire demande {n} crédits, vous en avez {c.credits}.")
    c.credits -= n
    c.modele = modele
    T.lier(c, MODELES[modele]["origine"], 6)
    return n


def connus(c):
    """Ceux dont on parle à quelqu'un de votre grade."""
    return [k for k, m in MODELES.items() if m["grade"] <= c.rang + 1 and c.allegeance["statut"] in m.get("pavillon", C.STATUTS)]


def obtenir(c, modele):
    c._a_quai()
    if modele not in MODELES and modele not in occasions(c):
        raise Interdit("Modèles : " + ", ".join(connus(c)) + ".")
    manque = obstacles(c, modele)
    if manque:
        raise Interdit("Il vous manque :\n- " + "\n- ".join(manque))
    n, monnaie = prix(c, modele)
    if monnaie == "influence":
        c.relations[O.FACTION[O.ORGS[fiche(modele)["origine"]].lieu]] -= n
    else:
        c.credits -= n
    v, variante = composer(modele), modele.partition(":")[2]
    if variante:
        user(v, VARIANTES[variante]["etat"], c.graine, "occasion", modele, c.jour)
    ranger(c, modele, v, "attribue" if monnaie == "influence" else "bord")
    c.noter(f"{nom(modele)}, à quai, contre {n} crédits{' relationnels' if monnaie == 'influence' else ''}.")
    return n, monnaie


def coque_bord(c):
    """Référence du bâtiment actuellement occupé, sans création à la lecture."""
    return c.vie.get("coque_bord")


def _nouvelle_reference_coque(c):
    """Identité d'une coque du parc de carrière, dans l'espace d'identifiants commun.

    Ce n'est ni son modèle ni le nom que l'équipage emporte avec lui.
    Les coques externes du monde restent sous leur fournisseur existant.
    """
    from . import identifiants as IDS
    return IDS.allouer(c.societe, "coque-bord-", "numero_coque_bord")


def assurer_coque(c):
    """À un acte physique ou de flotte, jamais à l'ouverture d'un panneau.

    Sur une sauvegarde héritée, identifier la coque à partir de maintenant ;
    ne pas réattribuer rétroactivement les observations sans référence.
    """
    ident = coque_bord(c)
    if ident is None:
        ident = c.vie["coque_bord"] = _nouvelle_reference_coque(c)
    return ident


def ranger(c, modele, v, propriete):
    """Un vaisseau nouvellement acquis attend à quai, ici."""
    assurer_coque(c)
    v = v.copie()
    for _, tuile in v.tuiles():
        tuile.pop("composant_id", None)
    v.rattacher_composants(c.societe)
    c.quais.append({"modele": modele, "lieu": c.lieu, "propriete": propriete, "installees": None,
                    "coque_bord": _nouvelle_reference_coque(c), "vaisseau": v.exporter(avec_echeances=True)})


def nom(modele):
    return "Vaisseau garant" if modele == ORIGINE else fiche(modele)["nom"]


def _ici(c, modele):
    i = next((i for i, q in enumerate(c.quais) if q["lieu"] == c.lieu and q["modele"] == modele), None)
    if i is None:
        ici = [q["modele"] for q in c.quais if q["lieu"] == c.lieu]
        raise Interdit("À quai ici : " + (", ".join(ici) if ici else "aucun autre vaisseau") + ".")
    return i


def embarquer(c, modele):
    """L'équipage change de vaisseau. Le nom, La Parole, le suit. Un vaisseau attribué se rend quand on le quitte."""
    c._a_quai()
    i = _ici(c, modele)
    if c.travaux:
        raise Interdit("Des travaux sont en cours : finissez-les ou annulez-les.")
    gene = Vaisseau.importer(c.quais[i]["vaisseau"]).problemes(c.personnes())
    if gene:
        raise Interdit("Ce vaisseau ne peut pas encore vous porter :\n- " + "\n- ".join(gene) + (f"\nPour le remettre en état : restaurer {modele}" if abime(c.quais[i]) else ""))
    q = c.quais.pop(i)
    ancienne_coque = assurer_coque(c)
    nouvelle_coque = q.get("coque_bord") or _nouvelle_reference_coque(c)
    rendu = c.propriete == "attribue"
    if not rendu:
        c.quais.append({"modele": c.modele, "lieu": c.lieu, "propriete": c.propriete,
                        "coque_bord": ancienne_coque, "installees": sorted(c.bord.installees),
                        "vaisseau": c.vaisseau.exporter(avec_echeances=True)})
    ancien = c.modele
    # Un reçu garde son histoire, mais ses coordonnées ne décrivent pas la
    # nouvelle coque. Ne pas importer les observations de l'ancien bord.
    rapports = c.vie.get("rapports_bord")
    if rapports:
        from . import temoignages as TEM
        TEM.conserver_cache_bord(c)
        c.vie.setdefault("archives_rapports_bord", []).append(
            {"modele": ancien, "coque_bord": ancienne_coque, "jour": c.jour, "rapports": rapports})
    for cle in ("vues", "piles_vues", "capitaine_vues", "observations_bord", "rapports_bord", "mesures_bord", "inventaire_vu"):
        c.vie.pop(cle, None)
    c.vie["generation_coque"] = c.vie.get("generation_coque", 0) + 1
    c.vaisseau, c.modele, c.propriete = Vaisseau.importer(q["vaisseau"]), q["modele"], q["propriete"]
    c.vaisseau.rattacher_composants(c.societe)
    c.vie["coque_bord"] = nouvelle_coque
    # Logiciels et formations suivent l'équipage ; pièces et circuits restent dans la coque.
    suivent = {k for k in c.bord.installees if TECHNOS[k].installation in ("logiciel", "equipage", "monde")}
    c.bord.installees = suivent | (set(q["installees"]) if q["installees"] is not None else S.installees_au_depart(c.graine))
    for _, t in c.vaisseau.tuiles():
        for techno in (C.TUILES[t["type"]].get("techno"), C.MATERIAUX[t["materiau"]]["techno"]):
            if techno and not c.technos[techno]:
                c.bord.etats[techno] = C.UTILISE  # on s'en sert sans encore la comprendre
    c.vie["perdues"] = []
    c._agrandir_cale()
    c._actualiser()
    c.noter(f"L'équipage quitte le {nom(ancien).lower()}" + (", rendu à son propriétaire" if rendu else ", laissé à quai") + f". La Parole est maintenant : {nom(modele).lower()}.")
    return rendu


def abime(q):
    return sum(t["etat"] < 1000 for t in q["vaisseau"]["tuiles"])


ESSENTIEL = ("coque", "cloison", "porte", "sas", "pont", "reacteur", "reacteur_fission", "radiateur", "recycleur", "moteur", "moteur_plasma", "pilotage")


def restaurer(c, modele):
    """Répare un vaisseau à quai, l'essentiel d'abord, autant que la caisse le permet. Le reste attendra."""
    c._a_quai()
    q = c.quais[_ici(c, modele)]
    if any(t["action"] == "restaurer" for t in c.travaux):
        raise Interdit("L'équipage y travaille déjà.")
    ordre = {t: i for i, t in enumerate(ESSENTIEL)}
    abimees = sorted((t for t in q["vaisseau"]["tuiles"] if t["etat"] < 1000), key=lambda t: (ordre.get(t["type"], 99), de_tuile(t)))
    if not abimees:
        raise Interdit("Rien à réparer.")
    total, heures, prises = 0, 0, []
    for t in abimees:
        part, (tonnes, comp) = (1000 - t["etat"]) / 1000, recette(t["type"], t["materiau"])
        cout_ = part * (tonnes * c.prix(t["materiau"]) + comp * c.prix_composant())
        if total + cout_ > c.credits:
            break
        total, heures = total + cout_, heures + part * C.TUILES[t["type"]]["heures"]
        prises.append([*de_tuile(t), t["couche"]])
    if not prises:
        raise Interdit("La caisse ne permet pas de réparer la première pièce.")
    total = min(c.credits, ceil(total))
    c.credits -= total
    equipes = min(len(prises), max(1, len(c.equipage) // 2))
    c.travaux += [{"action": "restaurer", "modele": modele, "cases": prises[i::equipes], "reste": heures / equipes} for i in range(equipes)]
    return {"tuiles": len(prises), "reste": len(abimees) - len(prises), "cout": total}


def restaurees(c, tache):
    """Une équipe a fini sa part."""
    q, cases = c.quais[_ici(c, tache["modele"])], {tuple(x) for x in tache["cases"]}
    for t in q["vaisseau"]["tuiles"]:
        if (*de_tuile(t), t["couche"]) in cases:
            t["etat"] = 1000


def vendre(c, modele):
    c._a_quai()
    i = _ici(c, modele)
    if c.travaux:
        raise Interdit("Des travaux sont en cours.")
    if c.quais[i]["propriete"] != "bord":
        raise Interdit("Ce vaisseau vous est attribué : il ne se vend pas.")
    n = round(cout(Vaisseau.importer(c.quais[i]["vaisseau"])) * REVENTE / 100) * 100
    del c.quais[i]
    c.encaisser(n)
    return n


def equipage_minimal(c):
    return 0 if c.modele == ORIGINE else ceil(fiche(c.modele)["equipage"] * EQUIPAGE_MINIMAL)


def epave(c):
    """Un vaisseau trouvé éventré. Le réparer coûte moins cher que l'acheter, mais ce n'est pas rien."""
    n = H.tirage(c.graine, "epave", c.jour)
    choix = [k for k, m in MODELES.items() if c.rang - 1 <= m["grade"] <= c.rang and k != "amiral"]
    modele = choix[n % len(choix)] + ("", "", ":pirate", ":rebelle")[n // 100 % 4]
    return modele, user(composer(modele), (0, 600), c.graine, "epave", c.jour)


def prise(c):
    """Un vaisseau volé que l'on reprend, à peine abîmé."""
    n = H.tirage(c.graine, "prise", c.jour)
    choix = [k for k, m in MODELES.items() if c.rang - 1 <= m["grade"] <= c.rang and k != "amiral"]
    modele = choix[n % len(choix)] + ":vole"
    return modele, user(composer(modele), (400, 1000), c.graine, "prise", c.jour)
