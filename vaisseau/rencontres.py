"""Un vaisseau du monde devant nous : ce que ses tuiles, ses technologies et ses titres donnent à la bataille.

Les armes se lisent avec armes_du_bord, les yeux avec regards.equipement : les mêmes fonctions que pour la Parole.
Le résultat est un dictionnaire, dont les champs sont ceux d'ADVERSAIRES (table) et de FICHES (fiche).
"""

from random import Random

from chantier import alentours as AL
from chantier import allegeance as A
from chantier import chantier_naval as N
from chantier import contenu as C
from chantier import tourelles as TU, munitions as MU, contre_mesures as CM
from .arsenal import choisir_tourelles
from chantier import escortes as EC
from chantier import histoire as H
from objets import detection as D
from societe import coques as Q
from societe.catalogue import FACTION, LIEUX, org

from .espace import armes_du_bord, connues
from .moteur import ECHELLE
from .regards import equipement

TEXTES = {"cargo": "un cargo : il fuit plus volontiers qu'il ne tire", "passagers": "des passagers à bord, et peu de quoi les défendre",
          "patrouille": "habité, armé, et il fait son métier", "rodeur": "il vit de ce qu'il prend : il renonce quand cela coûte trop",
          "navette": "une ligne régulière, et des gens qui rentrent chez eux", "taxi": "un pilote, quelques clients, aucune arme qui compte", "yacht": "du luxe, et quelqu'un d'important à bord"}
SEUL = "sans équipage : il ne négocie pas, mais se pirate entièrement"


def permises(savoirs, etape):
    """Ses technologies, sans celles de détection qui ont plus d'une étape d'avance sur le bord : voir detection.etape_adverse."""
    return savoirs - {t for e in D.ETAPES[etape + 2:] for t in e["technos"]}


def _elan(v):
    """m/s² en manœuvre : ce que donnent les moteurs chimiques, ou à défaut les autres poussés à leur régime de combat."""
    masse = v.bilan()["masse"]
    vif = v.somme("jet")
    lent = sum(C.TUILES[k].get("poussee", 0) * C.TUILES[k].get("regime", 1) * v.nombre(k) for k in ("moteur", "moteur_plasma"))
    return max(vif, lent) / masse if masse else 0


def dictionnaire(s, monde, coque, etape):
    """etape : celle de la détection à notre bord, de 0 à 4. La coque ne change pas ; ce qu'elle subit revient par chantier_naval.rendre."""
    v, a = N.dessiner(s, monde, coque), Q.axes(coque)
    savoirs = permises(N.sues(s, monde, coque), etape)
    b = armes_du_bord({"vaisseau": v.exporter(), "savoir": {"etats": dict.fromkeys(savoirs, 1)}, "acceleration": _elan(v)}, tuple(coque.get("interdits", ())))
    vision, seul, arme = equipement(savoirs, v.nombre("capteur")), a["automatisation"] >= Q.SEUL, N.capacites(v)
    # Le magasin range les antimissiles ; les tubes des coques sans magasin ne comptent que s'il porte vraiment un lanceur.
    tubes = b["tubes"] if arme["lanceurs"] else 0
    missiles, contre = N.missiles(coque, v) if tubes else 0, v.somme("antimissiles") if arme["antimissiles"] else 0
    contre = max(0, min(contre, coque.get("munitions", {}).get("antimissiles", contre)))
    hardi = coque["metier"] in ("patrouille", "rodeur")
    supports = TU.supports_tiers(v)
    modeles = choisir_tourelles(len(supports), savoirs, tuple(coque.get("interdits", ())))
    groupes = TU.repartir(modeles, supports)
    armes = [(k, g) for k, g in zip(modeles, groupes) if g and all(supports[x] >= 300 for x in g)] if MU.pointage(t for _, t in v.tuiles()) else []
    crocs = 18 * tubes + 14 * len(armes)
    parois = [t for _, t in v.tuiles() if t["type"] == "coque"]
    dure = sum(C.MATERIAUX[t["materiau"]]["resistance"] * t["etat"] / 1000 for t in parois) / len(parois)
    return {
        "cle": coque["id"], "coque": coque["id"], "nom": f"{Q.NOM_METIER[coque['metier']]} {coque['nom']}", "texte": SEUL if seul else TEXTES[coque["metier"]],
        "table": {"defense": min(8, 1 + arme["antimissiles"]), "esquive": max(750, min(1000, round(700 + arme["masse"] / 12))), "degats": min(200, 40 + crocs),
                  "rupture": 0 if seul else round({"cargo": 700, "passagers": 800, "patrouille": 350, "rodeur": 500, "navette": 850, "taxi": 900, "yacht": 850}[coque["metier"]] * (1.2 - a["militarisation"] / 200)),
                  "piratable": ECHELLE if seul else round(ECHELLE * (.35 + a["automatisation"] / 300)), "intrusion": min(500, 40 + 120 * arme["intrusion"] + a["technique"]),
                  **({} if hardi or seul else {"cede": "coupe ses moteurs et appelle à l'aide"})},
        "fiche": {"masse": arme["masse"], "acc": round(2 * b["acc"], 2), "missiles": missiles, "tubes": tubes, "recharge": round(380 - 1.2 * a["technique"]), "contre": contre, "canaux": b["canaux"] if contre else 0,
                  "rapprochee": b["rapprochee"], "leurres_stock": CM.reserve_tiers(coque, v), "montures": tuple(k for k, _ in armes), "montures_supports": [list(g) for _, g in armes], "montures_refonte": coque["refonte"], "cap": "approche" if hardi else "balistique"},
        "ondes": ("radio_sautante",) if seul else ("poste_radio", "faisceau_hertzien") if a["technique"] > 45 else ("poste_radio",),
        "chiffre": "chiffreur_bord" if a["technique"] > 55 or a["discretion"] > 55 else "livre_codes", "perce": min(600, round(5 * a["technique"] + 80 * arme["intrusion"])), "ruse": min(700, round(6 * a["interdits"] + 3 * a["discretion"])),
        "blindage": max(500, min(950, round(950 - dure * .45))),
        "yeux": vision["yeux"], "ombres": vision["ombres"], "leurres": vision["leurres"] if arme["leurres"] else None,
        "ia": min(900, round(a["automatisation"] * 6 + a["technique"] * 3)) if etape >= 4 else 0,
        "etat": coque["etat"], "sues": sorted(savoirs), "titres": list(coque.get("interdits", ())),
    }


# --- Qui croise notre route -----------------------------------------------------------------
METIERS = {"corsaire": ("rodeur",), "chasseur": ("patrouille", "rodeur")}      # ce que veut dire le tirage de combat.rencontre
SOUVENIRS = {"detruit": "il n'en est pas revenu", "rupture": "il a renoncé", "retourne": "elle a pris ses commandes à distance", "croisement": "les trajectoires se sont écartées",
             "treve": "un cessez-le-feu", "reddition": "elle s'est rendue", "perdu": "il l'a laissée désemparée"}


def _route(c):
    return {c.lieu, ((c.mission or {}).get("contenu") or {}).get("vers")} - {None}


def _hostile(c, coque):
    """Un vaisseau de course s'en prend à tout le monde, sauf aux siens ; une patrouille, à qui son camp n'aime pas."""
    return A.hostile(c, coque)


def choisir(c, metiers, sauf=(), hostile=True):
    """La coque du registre que l'on croise : en route entre les mêmes ports que nous d'abord, sinon à quai dans l'un d'eux. None s'il n'y en a pas."""
    s, ports = c.societe, _route(c)
    routes = {n["coque"]: n for n in s.get("navires", ()) if n.get("coque")}
    def proche(q):
        n = routes.get(q["id"])
        return 0 if n and {n["de"], n["vers"]} & ports else 1 if n and q["metier"] == "rodeur" else 2 if not n and q["lieu"] in ports else None
    ceux = [(proche(q), q["id"]) for q in s.get("coques", {}).values() if q["metier"] in metiers and q["id"] not in sauf and not q.get("fin") and q["etat"] >= 400 and (not hostile or _hostile(c, q))]
    ceux = sorted(x for x in ceux if x[0] is not None)
    if not ceux:
        return None
    r = Random(f"croise|{c.graine}|{c.jour}|{len(sauf)}")
    return s["coques"][r.choice([id_ for p, id_ in ceux if p == ceux[0][0]])]


def _inconnu(c):
    """Personne sur cette route : il en sort un que le registre ignorait, d'un réseau clandestin."""
    s, r = c.societe, Random(f"inconnu|{c.graine}|{c.jour}")
    reseaux = sorted(o for o in s["orgs"] if org(s, o).genre == "reseau")
    if not reseaux:
        return None
    from societe.navires import NOMS
    o = r.choice(reseaux)
    ici = next((l for l in (c.lieu, *sorted(_route(c))) if l in LIEUX), "Ceinture")      # il guettait près de l'un de nos ports
    return Q.nouvelle(s, c.monde, f"{r.choice(NOMS)} {r.randint(2, 99)}", o, "rodeur", ici, c.monde["mois"])


def _montrer(c, coque):
    return dictionnaire(c.societe, c.bord.monde, coque, D.etape(connues(c.exporter(avec_activite=False))))


def montrer(c, id_):
    """Cette coque du registre, dessinée et prête pour la bataille."""
    q = c.societe["coques"][id_]
    N.materialiser(c.societe, c.bord.monde, q)
    return _montrer(c, q)


def notre_escorte(c):
    """Ceux qui voyagent avec nous, tels qu'ils sont ce jour-là, usure et blessures comprises. Voir chantier/escortes.py."""
    r = []
    for q in EC.escorte(c):
        d = _montrer(c, q)
        r.append({**d, "su": "ami", "fiche": {**d["fiche"], "cap": "place"}})      # il garde sa place à nos côtés au lieu d'aller au contact
    return tuple(r)


def notre_convoi(c):
    """Les cargos que l'on nous a confiés : ils nous suivent, et ne se battent pas."""
    return tuple({**d, "su": "ami", "fiche": {**d["fiche"], "cap": "place"}} for d in (_montrer(c, q) for q in EC.convoi(c)))


def face_a(c, genre, sauf=()):
    """Pour une scène d'essai : un vaisseau du monde qui conviendrait, sans chercher d'où il vient. En voyage, voir chantier/approches.py."""
    q = choisir(c, METIERS[genre], sauf) or (None if sauf else _inconnu(c))
    return _montrer(c, q) if q else genre


# --- Celui que l'histoire d'une mission place en face -----------------------------------------
PRES = 60_000           # km
AMIS = 30                # entente à partir de laquelle on se bat pour un autre
TAILLES = (.6, .65, .7, .8)       # du vaisseau que l'on sort pour l'affaire, selon sa force ; coques.py tire les autres entre .6 et 1.8


def _commanditaire(c, choix):
    """À qui est le vaisseau d'en face, si la mission le dit : l'opposant d'une dépêche, qui convoite la soute, l'autre camp d'un évènement, le maître des lieux."""
    s, m = c.societe, c.mission["contenu"]
    lieu = s["habitats"].get((m.get("etape") or {}).get("id"), {}) if choix["combat"] == "franchir" else {}
    for o in (choix.get("effets", {}).get("hostile"), m.get("attaquant"), m.get("adverse"), lieu.get("proprio")):
        o = s["ames"][o]["org"] if o in s["ames"] else o
        if o in s["orgs"] and o != m.get("client"):
            return o
    return None


def _etranger(c, o):
    """Ni celui qui nous envoie, ni l'ONU, ni le camp que nous servons : à défaut d'un nom dans la mission, ce n'est aucun d'eux."""
    return o != c.mission["contenu"].get("client") and org(c.societe, o).genre != "onu" and (not c.allegeance["camp"] or FACTION.get(org(c.societe, o).lieu) != c.allegeance["camp"])


def _armateur(c, metier, r):
    """Personne n'est nommé : un réseau arme les vaisseaux de course ; ce qui ferme un port est à un gouvernement du lieu, ou à défaut d'ailleurs."""
    s, m = c.societe, c.mission["contenu"]
    ceux = sorted(o for o in s["orgs"] if _etranger(c, o))
    genres = ("reseau",) if metier == "rodeur" else ("etat", "cite")
    voulus = [o for o in ceux if org(s, o).genre in genres] or ceux
    ici = [o for o in voulus if org(s, o).lieu == m.get("vers")] if metier == "patrouille" else []
    return r.choice(_adverses(c, ici or voulus)) if voulus else None


def _adverses(c, ceux):
    """De ceux-là, les organisations en mauvais termes avec notre client : elles ont une raison d'être là. Toutes, si personne ne lui en veut."""
    s, client = c.societe, c.mission["contenu"].get("client")
    return [o for o in ceux if client in s["orgs"] and o != client and s["ententes"].get(H.paire(o, client), 0) < 0] or ceux


def vis_a_vis(c, choix, role, force=0):
    """Le vaisseau du monde qui tient ce rôle, prêt pour la bataille. role : voir objectifs.OBJECTIFS ; force, de 0 à 3 : à offre plus rude, coque plus forte.
    Si le registre n'a personne qui convienne, l'armateur en sort un qu'il avait gardé pour lui, bâti selon ses propres critères."""
    s, metier, seul, qui = c.societe, role["metier"], role["seul"], _commanditaire(c, choix)
    def convient(q):
        if q["metier"] != metier or (Q.axe(q, "automatisation") >= Q.SEUL) != seul or q.get("fin") or q["etat"] < 400 or q["proprio"] not in s["orgs"]:
            return False
        return q["proprio"] == qui if qui else _etranger(c, q["proprio"]) and (metier == "rodeur" or q["lieu"] in _route(c))
    ceux = sorted((q for q in s.get("coques", {}).values() if convient(q)), key=lambda q: (Q.force(q), q["id"]))
    if ceux and not qui:
        fache = set(_adverses(c, sorted({q["proprio"] for q in ceux})))
        ceux = [q for q in ceux if q["proprio"] in fache]
    if ceux:
        q = ceux[len(ceux) * max(0, min(3, force)) // 4]
    else:
        from societe.navires import NOMS
        r = Random(f"mission|{c.graine}|{c.jour}")
        ports = [l for l in (c.mission["contenu"].get("vers"), c.lieu) if l in LIEUX]
        proprio = qui or _armateur(c, metier, r)
        if not proprio:
            return "chasseur" if seul else "corsaire"
        q = Q.nouvelle(s, c.monde, f"{r.choice(NOMS)} {r.randint(2, 99)}", proprio, metier, ports[0] if ports else "Ceinture", c.monde["mois"])
        q["taille"] = TAILLES[max(0, min(3, force))]        # il envoie ce que l'affaire vaut, pas ce qu'il a de plus gros
        manque = Q.SEUL - Q.axe(q, "automatisation")
        if seul and manque > 0 or not seul and manque <= 0:
            Q.renforcer(q, "automatisation", manque if seul else manque - 1)
    d = _montrer(c, q)
    return {**d, "texte": role.get("texte", d["texte"]), "table": {**d["table"], **({"cede": role["cede"]} if "cede" in role else {})}}


def suite(c, lui, combien):
    """Ceux qui viennent avec lui : des vaisseaux armés du même bord, ou d'une organisation amie de la sienne, qui sont sur cette route. Les moins forts
    d'abord : un meneur s'entoure de plus petits que lui. S'il en manque, il n'a que les engins qu'il lance lui-même, voir batiments.GABARITS."""
    s, chef = c.societe, c.societe.get("coques", {}).get(lui.get("coque") if isinstance(lui, dict) else None)
    if not chef or combien <= 0:
        return ()
    nos, ports = {q["id"] for q in EC.compagnons(c)}, _route(c)
    routes = {n["coque"]: n for n in s.get("navires", ()) if n.get("coque")}

    def proche(q):
        n = routes.get(q["id"])
        return bool({n["de"], n["vers"]} & ports) if n else q["lieu"] in ports

    def convient(q):
        if q is chef or q["metier"] not in Q.ARMES or q.get("fin") or q["etat"] < 400 or q["id"] in nos or q["proprio"] not in s["orgs"] or not proche(q) or Q.force(q) > Q.force(chef):
            return False
        return q["proprio"] == chef["proprio"] or _etranger(c, q["proprio"]) and s["ententes"].get(H.paire(q["proprio"], chef["proprio"]), 0) > AMIS
    ceux = sorted((q for q in s["coques"].values() if convient(q)), key=lambda q: (q["proprio"] != chef["proprio"], Q.force(q), q["id"]))
    return tuple(_montrer(c, q) for q in ceux[:combien])


def pilleur(c, lui):
    """Vit-il de ses prises, avec des gens à bord pour les faire ? Alors il revient s'amarrer à qui ne peut plus se défendre."""
    q = c.societe.get("coques", {}).get(lui.get("coque"))
    return q["metier"] == "rodeur" and Q.axe(q, "automatisation") < Q.SEUL if q else lui["cle"] == "corsaire"


def passants(c, sauf=()):
    """Ceux qui passent vraiment par là : le plus proche de ceux que la vue tactique montre à cette heure, s'il est à portée d'une salve perdue."""
    ici = AL.heure(c)
    for x in AL.contacts(c, ici):
        if x["distance"] > PRES:
            break
        if x["avis"] not in ("neutre", "inconnu"):
            continue
        q = Q.coque(c.societe, AL.inscrire(c, x["id"], ici))
        if q and not q.get("fin") and q["id"] not in sauf and q["metier"] not in Q.ARMES:
            return ({**_montrer(c, q), "su": x["avis"]},)
    return ()


def solder(c, combat):
    """Après la bataille, chacun repart avec ce qu'on lui a fait : son état, une ligne d'histoire, ou sa perte."""
    for a in getattr(combat, "batiments", None) or [combat]:
        q = c.societe.get("coques", {}).get(a.gabarit.get("coque"))
        issue, allie = a.fin or combat.fin, getattr(a, "origine", "eux") == "nous"
        if not q or getattr(a, "camp", "eux") == "neutre" and a.ennemi == ECHELLE:      # un passant que rien n'a touché n'a rien à raconter
            continue
        trahi = allie and a in getattr(combat, "offenses", ())
        souvenir = "elle lui a tiré dessus" if trahi else "il s'est battu à ses côtés" if allie and issue != "detruit" else SOUVENIRS.get(issue, "un combat")
        if trahi:
            EC.quitter(c, q["id"])
        etat = None if getattr(a, "_etat_coque_commun", False) else q["etat"] * a.ennemi // ECHELLE
        N.rendre(c.societe, c.bord.monde, q, c.monde["mois"], souvenir, etat=etat, fin="detruit" if a.fin == "detruit" else None)
