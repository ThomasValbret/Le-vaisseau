"""Les vaisseaux que l'on peut obtenir. Le premier est toujours le même ; les autres se méritent.

Un modèle se décrit par ce qu'il doit faire (équipage, vitesse, autonomie, équipements).
composer() en tire un plan en tuiles complet, étanche et alimenté, qui obéit aux mêmes règles
que tout vaisseau bâti à la main.
"""

from math import ceil

from societe import catalogue as O
from technologies.catalogue import TECHNOS

from . import allegeance as A
from . import contenu as C
from . import histoire as H
from . import savoir as S
from . import travaux as T
from .modeles import MODELES, VARIANTES
from .vaisseau import Interdit, Vaisseau, recette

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
    return [p for p in ([*lot("pilotage", "transmissions")], lot("archive", "baie_intrusion"), *quartiers, lot("cuisine", "carre", "sanitaires"), lot("alcove", "cabine"), lot("medical"), lot("serre"),
                        lot("recycleur"), *reste, lot("atelier"), lot("navette", "hangar"), lot("bouclier"), lot("reservoir"), lot("reacteur")) if p]


def _dessiner(n, parois):
    """Deux rangées de pièces le long d'une coursive. Machines, capteurs et armes contre la coque."""
    pieces, total = _pieces(n), sum(n.values())
    h = 2 if total < 45 else 3 if total < 110 else 4 if total < 220 else 5  # hauteur d'une rangée
    haut, bas = [], []
    for p in pieces:  # la rangée la plus courte prend la pièce suivante
        largeur = max(2, ceil(len(p) / (h - 1)))
        rangee = haut if sum(x for _, x in haut) + len(haut) <= sum(x for _, x in bas) + len(bas) else bas
        rangee.append([p, largeur])
    dehors = sum(n.get(t, 0) for t in ("capteur", "arme", "antimissile", "lance_missiles", "radiateur")) + max(0, n.get("moteur", 0) + n.get("moteur_plasma", 0) - 2 * h - 2)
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
    moteurs = [t for t in ("moteur", "moteur_plasma") for _ in range(n.get(t, 0))]
    poupe = [(x1 + 1, couloir + s * d) for d in range(1, h + 2) for s in (-1, 1)]
    flancs = [(x, y) for x in range(x0 + 1, x1) for y in (y0 - 1, y1 + 1)]
    avant = [t for t in ("capteur", "arme", "antimissile", "lance_missiles") for _ in range(n.get(t, 0))]
    arriere = moteurs[len(poupe):] + ["radiateur"] * n["radiateur"]
    if len(avant) + len(arriere) > len(flancs):
        raise ValueError("Plus de place contre la coque.")
    for c, t in [*zip(poupe, moteurs), *zip(flancs, avant), *zip(reversed(flancs), arriere)]:
        v.placer(c, t, "aluminium" if t == "radiateur" else _materiau(t, parois))
    return v


def _materiau(type_, parois):
    return parois if parois in C.TUILES[type_]["materiaux"] else C.TUILES[type_]["materiaux"][0]


_plans = {}


def composer(modele):
    """Le vaisseau neuf. On ajuste machines, moteurs et réserves jusqu'à ce que tout suffise."""
    if modele == ORIGINE:
        return Vaisseau.depart()
    if modele not in _plans:
        m = fiche(modele)
        gens, moteur, parois = m["equipage"], m.get("moteur", "moteur"), m.get("parois", "acier")
        n = {"pilotage": 2 + gens // 60, "transmissions": 1 + gens // 80, "archive": 1, "cuisine": 1 + gens // 50, "medical": 1, "atelier": 1, "capteur": 1,
             "dortoir": ceil(gens / 6), "reacteur": 1, "radiateur": 2, moteur: 2}
        for k, x in m["plus"].items():
            n[k] = n.get(k, 0) + x if k not in ("archive", "capteur", "medical", "atelier") else x
        bord = gens + n.get("cabine", 0)
        n["recycleur"] = n.get("recycleur", 0) + ceil(bord / C.TUILES["recycleur"]["air"])
        n["soute"] = n.get("soute", 0) + ceil(bord * m["jours"] / C.TUILES["soute"]["rations"])
        n["sanitaires"] = n.get("sanitaires", 0) + ceil(bord / C.TUILES["sanitaires"]["hygiene"])
        n["carre"] = n.get("carre", 0) + bord // C.TUILES["carre"]["reunit"]
        n["alcove"] = n.get("alcove", 0) + bord // 30
        n["reservoir"] = 1
        for _ in range(300):
            v = _dessiner(n, parois)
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
            raise ValueError(f"Plan impossible : {modele}.")
        _plans[modele] = v.exporter()
    return Vaisseau.importer(_plans[modele])


def cout(v):
    """Valeur des tuiles aux prix de base, selon leur état."""
    total = 0
    for _, t in v.tuiles():
        tonnes, comp = recette(t["type"], t["materiau"])
        total += (tonnes * C.MATERIAUX[t["materiau"]]["prix"] + comp * C.PRIX_COMPOSANT) * t["etat"] / 1000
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
    for (x, y), t in list(v.tuiles()):
        t["etat"] = bas + H.tirage(*cles, x, y, t["type"]) % (haut - bas)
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


def ranger(c, modele, v, propriete):
    """Un vaisseau attend à quai, ici."""
    c.quais.append({"modele": modele, "lieu": c.lieu, "propriete": propriete, "installees": None, "vaisseau": v.exporter()})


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
    rendu = c.propriete == "attribue"
    if not rendu:
        c.quais.append({"modele": c.modele, "lieu": c.lieu, "propriete": c.propriete, "installees": sorted(c.bord.installees), "vaisseau": c.vaisseau.exporter()})
    ancien = c.modele
    c.vaisseau, c.modele, c.propriete = Vaisseau.importer(q["vaisseau"]), q["modele"], q["propriete"]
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


ESSENTIEL = ("coque", "cloison", "porte", "sas", "pont", "reacteur", "radiateur", "recycleur", "moteur", "moteur_plasma", "pilotage")


def restaurer(c, modele):
    """Répare un vaisseau à quai, l'essentiel d'abord, autant que la caisse le permet. Le reste attendra."""
    c._a_quai()
    q = c.quais[_ici(c, modele)]
    if any(t["action"] == "restaurer" for t in c.travaux):
        raise Interdit("L'équipage y travaille déjà.")
    ordre = {t: i for i, t in enumerate(ESSENTIEL)}
    abimees = sorted((t for t in q["vaisseau"]["tuiles"] if t["etat"] < 1000), key=lambda t: (ordre.get(t["type"], 99), t["x"], t["y"]))
    if not abimees:
        raise Interdit("Rien à réparer.")
    total, heures, prises = 0, 0, []
    for t in abimees:
        part, (tonnes, comp) = (1000 - t["etat"]) / 1000, recette(t["type"], t["materiau"])
        cout_ = part * (tonnes * c.prix(t["materiau"]) + comp * c.prix_composant())
        if total + cout_ > c.credits:
            break
        total, heures = total + cout_, heures + part * C.TUILES[t["type"]]["heures"]
        prises.append([t["x"], t["y"], t["couche"]])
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
        if (t["x"], t["y"], t["couche"]) in cases:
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
