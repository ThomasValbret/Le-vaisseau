"""Ce qui se passe en ce moment, sous une forme dont une mission peut naître.

Le moteur lit les faits et les situations sociales. Les enjeux gardent l'identité et l'échéance des occurrences.
en_cours() sélectionne les affaires à présenter. lire_occurrence() vérifie une référence de contrat sans faire avancer le monde.
"""

from copy import deepcopy

from chantier import histoire as H

from . import ames as A
from . import apprentissage as AP
from . import habitats as B
from . import factions as FA
from . import servitude as SV
from .catalogue import FACTION, LIEUX, OU, a_ville, au, de, org, pretendants
from .plans import OBJECTIFS
from .reseau import CROIRE, EXACTE, entente, temoigner
from .systeme import generer

FAMILLES = {"politique": "Politique", "financier": "Finance", "matiere": "Matières premières", "industriel": "Industrie", "militaire": "Sécurité", "social": "Vie des gens"}
BESOINS = {
    "livrer": "apporter ce qui manque", "escorter": "protéger un convoi", "evacuer": "sortir des gens de là", "soigner": "amener des soignants", "enqueter": "établir ce qui s'est passé", "negocier": "faire se parler les gens",
    "transporter": "conduire quelqu'un en personne", "inspecter": "aller voir sur place", "proteger": "tenir un lieu", "attaquer": "prendre ou détruire un lieu", "saboter": "faire échouer sans être vu", "convoyer_fonds": "porter de l'argent ou des titres", "reparer": "remettre en état",
}
APAISE = {"livrer": {"aisance": 6, "espoir": 2}, "soigner": {"sante": 8, "espoir": 3}, "enqueter": {"information": 6}, "transporter": {"information": 3}, "negocier": {"espoir": 5, "repression": -4}, "evacuer": {"espoir": 2}, "reparer": {"espoir": 4}}
# Fait du monde : (famille, mois qu'il dure, gravité, qui paie, besoins, besoins de ceux d'en face)
FAITS = {
    "reemploi": ("industriel", 12, 48, "qui", ("inspecter",), ()),
    "apprentissage": ("social", 12, 42, "qui", ("inspecter", "transporter"), ()),
    "programme_arme": ("militaire", 12, 80, "pouvoir", ("enqueter", "saboter", "negocier"), ("proteger", "transporter", "livrer")), "essai": ("militaire", 8, 78, "aide", ("negocier", "transporter", "inspecter"), ("proteger", "transporter")),
    "proliferation": ("militaire", 9, 80, "pouvoir", ("inspecter", "negocier", "saboter"), ("transporter", "proteger")), "vol_arme": ("militaire", 12, 90, "contre", ("enqueter", "attaquer", "proteger"), ("transporter", "proteger")),
    "titre_arme": ("militaire", 6, 50, "qui", ("escorter", "transporter", "proteger"), ("inspecter", "enqueter")), "demantelement": ("militaire", 6, 45, "aide", ("inspecter", "escorter", "transporter"), ("saboter",)),
    "traite_armes": ("politique", 8, 55, "qui", ("transporter", "inspecter", "negocier"), ("saboter",)), "traite_rompu": ("politique", 8, 70, "aide", ("negocier", "transporter"), ()), "frappe": ("militaire", 12, 100, "aide", ("soigner", "evacuer", "livrer", "enqueter"), ("negocier",)),
    "loi": ("politique", 6, 40, "qui", ("transporter", "negocier", "proteger"), ("negocier", "enqueter", "evacuer")), "mesure": ("industriel", 5, 36, "qui", ("transporter", "proteger"), ("enqueter", "negocier", "saboter")),
    "abrogation": ("politique", 4, 34, "qui", ("transporter", "negocier"), ("enqueter",)), "interdiction": ("politique", 8, 50, "qui", ("inspecter", "transporter"), ("livrer", "negocier", "evacuer")),
    "querelle": ("politique", 9, 52, "qui", ("proteger", "negocier", "escorter"), ("enqueter", "saboter", "transporter")), "attentat": ("militaire", 6, 66, "contre", ("soigner", "enqueter", "proteger"), ("evacuer", "negocier")),
    "soulevement": ("social", 8, 78, "pouvoir", ("negocier", "proteger", "evacuer"), ("livrer", "transporter", "soigner")), "emeute": ("social", 5, 56, "pouvoir", ("negocier", "proteger", "soigner"), ("transporter", "enqueter")),
    "purge": ("social", 7, 62, "aide", ("evacuer", "enqueter", "transporter"), ("proteger", "inspecter")), "epidemie": ("social", 7, 70, "aide", ("soigner", "livrer", "evacuer"), ("inspecter", "negocier")),
    "exode": ("social", 7, 54, "aide", ("evacuer", "livrer", "transporter"), ("negocier",)), "panique": ("social", 4, 46, "pouvoir", ("transporter", "livrer", "enqueter"), ("saboter",)),
    "fuite_cerveaux": ("social", 6, 40, "pouvoir", ("negocier", "transporter", "livrer"), ("evacuer", "transporter")), "renouveau": ("social", 6, 28, "pouvoir", ("transporter", "livrer"), ("inspecter", "saboter")),
    "communaute": ("social", 8, 34, "qui", ("livrer", "transporter", "escorter"), ("inspecter", "negocier")), "scandale": ("politique", 9, 64, "contre", ("inspecter", "enqueter", "evacuer"), ("saboter", "transporter", "negocier")),
    "majorite": ("politique", 5, 42, "pouvoir", ("transporter", "negocier", "proteger"), ("enqueter", "transporter")), "chute": ("politique", 6, 70, "pouvoir", ("proteger", "negocier", "evacuer"), ("transporter", "saboter")),
    "traite": ("politique", 4, 45, "pouvoir", ("transporter", "negocier"), ("enqueter", "saboter")), "accusation": ("politique", 5, 55, "pouvoir", ("enqueter", "negocier"), ("transporter", "negocier")),
    "embargo": ("politique", 8, 65, "pouvoir", ("livrer", "negocier", "escorter"), ("inspecter", "attaquer")), "independance": ("politique", 10, 70, "proprio", ("negocier", "livrer", "proteger"), ("negocier", "saboter", "attaquer")),
    "renversement": ("politique", 3, 38, "pouvoir", ("transporter", "enqueter"), ("evacuer", "enqueter")), "saisie": ("politique", 5, 50, "pouvoir", ("proteger", "inspecter"), ("negocier", "saboter", "enqueter")),
    "opposition": ("politique", 5, 42, "aide", ("inspecter", "enqueter"), ("negocier", "saboter")), "revelation": ("politique", 4, 48, "aide", ("transporter", "proteger"), ("saboter", "enqueter")),
    "krach": ("financier", 9, 72, "qui", ("convoyer_fonds", "negocier", "proteger"), ("enqueter", "saboter")), "fin": ("financier", 5, 45, "pouvoir", ("convoyer_fonds", "evacuer", "enqueter"), ("convoyer_fonds",)),
    "rachat": ("financier", 4, 36, "qui", ("convoyer_fonds", "transporter", "inspecter"), ("enqueter", "saboter")), "accaparement": ("financier", 7, 56, "pouvoir", ("livrer", "enqueter", "negocier"), ("escorter", "proteger")),
    "epuisement": ("matiere", 8, 48, "qui", ("inspecter", "evacuer", "reparer"), ("enqueter",)), "gisement": ("matiere", 6, 40, "qui", ("inspecter", "escorter", "transporter"), ("enqueter", "saboter")), "mirage": ("matiere", 6, 42, "pouvoir", ("enqueter", "inspecter"), ("negocier",)),
    "germe": ("industriel", 8, 30, "pouvoir", ("livrer", "inspecter"), ("saboter", "inspecter")), "fondation": ("industriel", 7, 38, "proprio", ("livrer", "transporter", "proteger"), ("enqueter",)), "ecart": ("industriel", 7, 50, "aide", ("inspecter", "reparer", "enqueter"), ("negocier", "saboter")),
    "silence": ("industriel", 10, 55, "pouvoir", ("inspecter", "reparer"), ("saboter",)), "catastrophe": ("industriel", 6, 75, "aide", ("soigner", "evacuer", "reparer", "enqueter"), ("negocier", "saboter")), "accident": ("industriel", 4, 58, "aide", ("soigner", "evacuer", "reparer"), ("negocier",)),
    "raid": ("militaire", 7, 66, "proprio", ("proteger", "attaquer", "reparer"), ("escorter", "transporter")), "cache": ("militaire", 12, 60, "pouvoir", ("attaquer", "inspecter", "negocier"), ("evacuer", "livrer", "proteger")), "piratage": ("militaire", 5, 44, "pouvoir", ("enqueter", "proteger"), ("evacuer",)),
    "greve": ("social", 4, 52, "syndicat", ("transporter", "negocier", "livrer"), ("negocier", "livrer")), "refugies": ("social", 7, 64, "aide", ("evacuer", "soigner", "livrer"), ("inspecter",)), "usure": ("social", 9, 52, "aide", ("soigner", "livrer", "enqueter"), ("negocier",)),
    "traite_humaine": ("social", 8, 60, "aide", ("enqueter", "evacuer", "transporter"), ("escorter", "proteger", "saboter")), "revolte_serfs": ("social", 9, 76, "aide", ("evacuer", "soigner", "negocier"), ("proteger", "attaquer", "negocier")),
    "entorse": ("politique", 8, 52, "contre", ("enqueter", "inspecter", "negocier"), ("transporter", "saboter")),
    "affranchissement": ("politique", 7, 42, "aide", ("transporter", "livrer", "evacuer"), ("negocier", "saboter")),
    "abandon": ("social", 5, 58, "aide", ("evacuer", "soigner"), ("inspecter",)), "deuil": ("social", 3, 34, "pouvoir", ("transporter", "proteger"), ("transporter",)),
}
ETATS = ("penurie", "surplus", "election", "agitation", "detresse", "faim", "garde", "colere", "chantier", "dette", "tension", "servitude", "versions", "pirates")  # ce qui se lit dans l'état du monde, sans qu'un fait l'annonce
REPOS = 8  # mois pendant lesquels une situation que l'on vient de régler ne revient pas


# --- Qui paie, qui s'oppose --------------------------------------------------------------
def _tete(s, lieu):
    return s["pouvoir"].get(FACTION.get(lieu)) or max(au(s, lieu), key=lambda o: s["orgs"][o]["influence"])


def _maison(s, a):
    o = B.maison(s, a) if a in s["orgs"] or a in s["ames"] else None
    return o if o in s["orgs"] else None


def _genre(s, lieu, *genres):
    """Le plus influent de ces genres sur place, ou à défaut sur Terre."""
    for l in (lieu, "Terre"):
        siens = [o for o in au(s, l) if org(s, o).genre in genres]
        if siens:
            return max(siens, key=lambda o: s["orgs"][o]["influence"])
    return _tete(s, lieu)


def _contre(s, pour, lieu, sauf=()):
    """Celui que cela arrange, faute d'un coupable : le pire ennemi de celui qui paie, sur place ou ailleurs."""
    autres = [o for o in s["orgs"] if o != pour and o not in sauf]
    o = min(autres, key=lambda o: (entente(s, pour, o) - 25 * (org(s, o).lieu == lieu), o))
    return o if entente(s, pour, o) < -15 else None


# --- Lire --------------------------------------------------------------------------------
def _evenement(s, m, id_, famille, type_, lieu, pour, contre, gravite, depuis, duree, texte, besoins, besoins_contre=(), habitat=None, corps=None, ressource=None, fait=None):
    if pour not in s["orgs"] or m["mois"] - s["regles"].get(id_, -999) < REPOS:
        return None
    contre = contre if contre in s["orgs"] and contre != pour else None
    return {"id": id_, "famille": famille, "type": type_, "lieu": lieu, "habitat": habitat, "corps": corps or (s["habitats"][habitat]["corps"] if habitat else None), "ressource": ressource, "pour": pour, "contre": contre,
            "gravite": round(A.borne(gravite, 5, 100)), "depuis": depuis, "fin": depuis + duree, "texte": texte, "fait": fait, "besoins": list(besoins), "besoins_contre": list(besoins_contre) if contre else []}


def _d_un_fait(s, m, n):
    famille, duree, gravite, paie, besoins, contraires = FAITS[n["type"]]
    if m["mois"] - n["mois"] >= duree or n["f"] == H.PAROLE:
        return None
    lieu = n.get("ou") or H.LIEU[n["f"]]
    h = n.get("habitat") if n.get("habitat") in s["habitats"] else None
    if n.get("habitat") and not h:
        return None
    if n["type"] == "independance" and "institution" in n:
        # L'ancien détenteur peut disparaître. Son remplaçant ne devient pas
        # partie à ce conflit et ne peut pas encaisser son contrat.
        if not h or s["habitats"][h]["proprio"] != n["institution"]:
            return None
        return _evenement(s, m, f"f{n['id']}", famille, n["type"], lieu, n["institution"], n["origine"],
                          gravite, n["mois"], duree, H.texte(m, n), besoins, contraires, h, fait=n["id"])
    if n["type"] in ("apprentissage", "reemploi"):
        if not h or not AP.ouverte(s, s["habitats"][h], n):
            return None
        # Le partenaire n'est pas un adversaire. La mission reste facultative.
        return _evenement(s, m, f"f{n['id']}", famille, n["type"], lieu, n["qui"], None,
                          gravite, n["mois"], duree, H.texte(m, n), besoins, habitat=h, fait=n["id"])
    qui, proprio = _maison(s, n.get("qui")), h and _maison(s, s["habitats"][h]["proprio"])
    vise = _maison(s, n.get("contre"))
    pour = {"contre": vise, "pouvoir": _tete(s, lieu), "aide": _genre(s, lieu, "ong", "onu"), "syndicat": _genre(s, lieu, "syndicat"), "qui": qui, "proprio": proprio}[paie] or _tete(s, lieu)
    if qui == pour and paie not in ("qui", "proprio", "contre"):  # on ne demande pas au coupable de payer l'enquête
        pour = _genre(s, lieu, "ong", "onu", "media")
    en_face = _maison(s, s["pouvoir"].get(n["g"])) if n.get("g") in s["pouvoir"] else None
    contre = next((o for o in (qui, vise, en_face, _tete(s, lieu) if paie in ("syndicat", "proprio") else None) if o and o != pour), None) or _contre(s, pour, lieu)
    morts = n.get("morts", 0)
    return _evenement(s, m, f"f{n['id']}", famille, n["type"], lieu, pour, contre, gravite + min(25, morts / 20) - 12 * (n.get("reussi") is False), n["mois"], duree, H.texte(m, n), besoins, contraires, h, n.get("corps"), n.get("ressource"), n["id"])


def _des_stocks(s, m, lieu):
    for q, v in s["stocks"].get(lieu, {}).items():
        prix, tete = s["marche"]["prix"][lieu][q], _tete(s, lieu)
        vendeurs = [x.split("@")[0] for x in s["vendeurs"][q] if x.split("@")[0] in s["orgs"]]
        if v < 44:
            yield _evenement(s, m, f"penurie|{lieu}|{q}", "matiere", "penurie", lieu, tete, max(vendeurs, key=lambda o: s["orgs"][o]["caisse"], default=None), 90 - 1.2 * v, m["mois"], 3,
                             f"Pénurie {OU[lieu]} ({q}) : le prix est à {prix}, pour 100 en temps normal.", ("livrer", "escorter", "negocier"), ("inspecter", "escorter"), ressource=q)
        elif v > 81 and vendeurs:
            o = min(vendeurs, key=lambda o: (s["orgs"][o]["caisse"], o))
            yield _evenement(s, m, f"surplus|{lieu}|{q}", "matiere", "surplus", lieu, o, _contre(s, o, lieu), 18 + 1.2 * (v - 80), m["mois"], 3,
                             f"Les entrepôts débordent {OU[lieu]} ({q}) : le prix tombe à {prix}, pour 100 en temps normal. {H.maj(org(s, o).nom)} {A.verbe(s, o, 'vend', 'vendent')} à perte et {A.verbe(s, o, 'cherche', 'cherchent')} preneur ailleurs.", ("escorter", "transporter", "livrer"), ("saboter", "enqueter"), ressource=q)


def _des_votes(s, m, lieu):
    f = FACTION.get(lieu)
    if not f:
        return
    reste = -(m["mois"] + 11 * list(H.LIEU).index(f)) % 48
    if 0 < reste <= 5:
        tete = s["pouvoir"][f]
        rival = max((o for o in pretendants(s, f) if o != tete), key=lambda o: s["orgs"][o]["influence"], default=None)
        if rival:
            yield _evenement(s, m, f"election|{lieu}|{m['mois'] + reste}", "politique", "election", lieu, tete, rival, 46 + 2 * (5 - reste), m["mois"] + reste - 5, 5,
                             f"On vote dans {reste} mois {OU[lieu]}. {H.maj(org(s, rival).nom)} {A.verbe(s, rival, 'veut', 'veulent')} la place {de(org(s, tete))}.", ("transporter", "proteger", "enqueter"), ("transporter", "enqueter", "convoyer_fonds"))


def _des_lieux(s, m, lieu):
    corps = generer(s["graine"])
    for id_, y in s["habitats"].items():
        if y["region"] != lieu or y.get("secret") or _maison(s, y["proprio"]) is None:
            continue
        o, ou = _maison(s, y["proprio"]), f"{a_ville(y['nom'])}, {B.lieu(corps[y['corps']], y['nature'])}"
        cles = {"habitat": id_}
        if y["autonomie"] >= 72 and org(s, o).genre != "cite":
            allie = _contre(s, o, lieu)
            yield _evenement(s, m, f"agitation|{id_}", "politique", "agitation", lieu, o, allie, y["autonomie"] * 0.75, m["mois"], 6, f"{H.maj(ou)}, on ne veut plus obéir {B.a_qui(s, y['proprio'])}.", ("negocier", "proteger", "transporter"), ("livrer", "transporter", "saboter"), **cles)
        if y["sante"] < 42 or y["etat"] < 35:
            quoi = "les gens s'abîment plus vite qu'on ne les soigne" if y["sante"] < 42 else "les murs tiennent encore, mais plus pour longtemps"
            yield _evenement(s, m, f"detresse|{id_}", "social", "detresse", lieu, _genre(s, lieu, "ong", "onu"), o, 85 - min(y["sante"], y["etat"]) * 0.8, m["mois"], 6, f"{H.maj(ou)}, {quoi}.", ("soigner", "reparer", "livrer", "evacuer"), ("negocier", "inspecter"), **cles)
        jours, q = FA.survie(s, id_) if id_ in FA.etat(s)["lieux"] else (99, None)
        if jours < 25:
            yield _evenement(s, m, f"faim|{id_}", "social", "faim", lieu, o, _contre(s, o, lieu), 88 - jours, m["mois"], 4, f"{H.maj(ou)}, il reste {jours:.0f} jour{'s' * (jours >= 2)} de réserve ({q}).", ("livrer", "escorter", "evacuer"), ("negocier", "inspecter"), ressource=q, **cles)
        if OBJECTIFS[y["objectif"]].parts[3] >= 0.12 and B.menace(m, lieu) > 75 and y["garde"] < 60:
            yield _evenement(s, m, f"garde|{id_}", "militaire", "garde", lieu, o, _contre(s, o, lieu), B.menace(m, lieu) * 0.7, m["mois"], 6, f"{H.maj(ou)}, les défenses vieillissent alors que la guerre approche.", ("livrer", "reparer", "proteger"), ("inspecter", "saboter"), **cles)


def _des_gens(s, m, lieu):
    """La colère qui monte, avant qu'elle n'éclate : il est encore temps de faire quelque chose."""
    corps = generer(s["graine"])
    for y in (None, *(y for y in s["habitats"].values() if y["region"] == lieu and not y.get("secret") and y["population"] >= 2)):
        p = y["peuple"] if y and "peuple" in y else s["peuples"][lieu]
        if p["colere"] < (70 if y else 64):
            continue
        o = y and _maison(s, y["proprio"]) or _tete(s, lieu)
        ou = f"{a_ville(y['nom'])}, {B.lieu(corps[y['corps']], y['nature'])}" if y else OU[lieu]
        quoi = "on a peur de parler, et l'on se tait de moins en moins" if p["repression"] > 60 else "on compte ceux qui ont tout" if p["inegalites"] > 65 else "plus personne ne croit que cela ira mieux"
        yield _evenement(s, m, f"colere|{y['id'] if y else lieu}", "social", "colere", lieu, o, _genre(s, lieu, "syndicat", "ong"), p["colere"] * 0.8, m["mois"], 6, f"{H.maj(ou)}, {quoi}.", ("negocier", "livrer", "proteger"), ("transporter", "enqueter", "evacuer"), habitat=y and y["id"])


def _des_chantiers(s, m, lieu):
    corps = generer(s["graine"])
    for p in s["chantiers"]:
        c, o = corps[p["corps"]], _maison(s, p["proprio"])
        if c.region != lieu or o is None or p.get("objectif") == "cacher" or p["quoi"] in ("installer", "agrandir") or p["fin"] - m["mois"] < 2:
            continue
        quoi = f"{B.NATURES[p['nature']].nom} ({OBJECTIFS[p['objectif']].nom})" if p["quoi"] == "habitat" else B.nommer(p)
        yield _evenement(s, m, f"chantier|{p['corps']}|{p['debut']}|{o}", "industriel", "chantier", lieu, o, _contre(s, o, lieu), 28 + p.get("budget", 20) / 4, p["debut"], p["fin"] - p["debut"],
                         f"{H.maj(org(s, o).nom)} {A.verbe(s, o, 'bâtit', 'bâtissent')} {B.lieu(c)} : {quoi}, à finir en {H.date(p['fin'])}.", ("livrer", "transporter", "escorter", "proteger"), ("saboter", "inspecter", "enqueter"), corps=p["corps"])


def _des_caisses(s, m, lieu):
    """La caisse est observable. Une caisse vide ne prouve pas une dette."""
    for o in au(s, lieu):
        if s["orgs"][o]["caisse"] < 5 and org(s, o).genre in ("corporation", "banque", "etat", "parti", "cite", "laboratoire", "media"):
            etat = "vide" if s["orgs"][o]["caisse"] <= 0 else "presque vide"
            yield _evenement(s, m, f"dette|{o}", "financier", "dette", lieu, o, _contre(s, o, lieu),
                             34 + s["orgs"][o]["influence"] / 2, m["mois"], 4,
                             f"La trésorerie {de(org(s, o))} est {etat}.",
                             ("convoyer_fonds", "negocier", "transporter"), ("convoyer_fonds", "enqueter"))


def _des_tensions(s, m, lieu):
    """Deux factions qui se comptent : on peut encore se parler."""
    f = FACTION.get(lieu)
    for cle, n in m["hostilite"].items():
        a, b = cle.split("|")
        if a != f or n < 48:
            continue
        durs = max((s["pouvoir"][x] for x in (a, b)), key=lambda o: (-s["orgs"][o]["culture"]["vie"], o))
        quoi = "la guerre n'attend plus qu'un prétexte" if n >= 80 else "un seul tir par erreur suffirait" if n >= 62 else "on se compte, et l'on se tait"
        yield _evenement(s, m, f"tension|{cle}", "militaire", "tension", lieu, _genre(s, lieu, "onu", "ong"), durs, 0.95 * n, m["mois"], 6, f"Entre {H.LE[a]} et {H.LE[b]}, {quoi}.", ("negocier", "inspecter", "transporter", *(("proteger",) if n >= 62 else ())), ("escorter", "proteger"))


def _des_pirates(s, m, lieu):
    """Un réseau qui a grandi se sert sur la route, et ceux dont c'est la cargaison cherchent quelqu'un."""
    for o in au(s, lieu):
        n = s["orgs"][o]["influence"]
        if org(s, o).genre == "reseau" and n >= 28 and s["orgs"][o]["culture"]["partage"] < 40:
            yield _evenement(s, m, f"pirates|{o}", "militaire", "pirates", lieu, _genre(s, lieu, "corporation"), o, 30 + 0.6 * n, m["mois"], 6, f"{H.maj(org(s, o).nom)} {A.verbe(s, o, 'prend', 'prennent')} un cargo par mois {OU[lieu]}, et {A.verbe(s, o, 'rend', 'rendent')} rarement l'équipage.",
                             ("attaquer", "escorter", "enqueter"), ("transporter", "livrer"))


def _de_la_servitude(s, m, lieu):
    corps = generer(s["graine"])
    for h in SV.comptoirs(s, region=lieu):
        y = s["habitats"][h]
        o, n = _maison(s, y["proprio"]), SV.lies(s, h)
        if o and n >= 100:
            yield _evenement(s, m, f"servitude|{h}", "social", "servitude", lieu, _genre(s, lieu, "ong", "syndicat"), o, 44 + 8 * SV.degre(s, o) + min(15, n / 2000), m["mois"], 6,
                             f"{H.maj(a_ville(y['nom']))}, {B.lieu(corps[y['corps']], y['nature'])}, {n:_} personnes n'ont pas le droit de partir.".replace("_", " "), ("enqueter", "evacuer", "transporter"), ("escorter", "proteger"), habitat=h)


def _des_versions(s, m, lieu):
    """Un même fait, deux récits, et des gens sérieux de chaque côté."""
    for n in reversed(s["nouvelles"]):
        if m["mois"] - n["mois"] > 4:
            return
        if n.get("lieu") != lieu or n.get("fait") is None or n["type"] in ("reponse", "abandonnes", "discours", "faute"):
            continue
        ont = [(o, x) for o, x in n["recues"].items() if o in s["orgs"] and x[1] >= CROIRE]
        faux, vrai = sorted(o for o, x in ont if x[2] != EXACTE), sorted(o for o, x in ont if x[2] == EXACTE)
        if len(faux) >= 3 and len(vrai) >= 3:
            poids = lambda o: (s["orgs"][o]["influence"], o)
            yield _evenement(s, m, f"versions|{n['fait']}", "politique", "versions", lieu, max(vrai, key=poids), max(faux, key=poids), 36 + 3 * min(len(faux), len(vrai)), n["mois"], 5,
                             f"Deux récits circulent, et l'on se bat pour le bon. {H.maj(n['texte'].rstrip('.'))} : {len(faux)} organismes sont certains que cela s'est passé autrement.", ("enqueter", "inspecter", "transporter"), ("transporter", "saboter"), fait=n["fait"])


def _recenser(s, m, lieu=None):
    for n in reversed(m["faits"]):
        if m["mois"] - n["mois"] > 12:
            break
        if n["type"] in FAITS and not n.get("secret"):
            e = _d_un_fait(s, m, n)
            if e and lieu in (None, e["lieu"]):
                yield e
    for l in [lieu] if lieu else LIEUX:
        for source in (_des_stocks, _des_votes, _des_lieux, _des_gens, _des_chantiers, _des_caisses, _des_tensions, _des_pirates, _de_la_servitude, _des_versions):
            yield from (e for e in source(s, m, l) if e)


def _identites(s):
    return s.get("enjeux", {}).get("occurrences", {})


def _unique(e):
    """Un fait ponctuel ou une élection datée ne recommencent pas après le repos."""
    return e["type"] in FAITS or e["type"] == "election"


def reference(s, e):
    """Référence JSON d'une affaire courante, à joindre au contrat accepté."""
    cle = e["id"]
    ancienne = _identites(s).get(cle)
    numero = 1 if ancienne is None else ancienne["numero"] + (ancienne["etat"] != "active")
    return {"cle": cle, "numero": numero}


def _recensement(s, m, lieu=None):
    liste = {}
    identites = _identites(s)
    for e in _recenser(s, m, lieu):
        ancienne = identites.get(e["id"])
        if _unique(e) and (e["id"] in s["regles"] or ancienne and ancienne["etat"] != "active"):
            continue
        liste.setdefault(e["id"], e)
    return liste


def selectionner(s, m, affaires):
    """Sélection d'offres et de sujets, indépendante du calendrier des occurrences."""
    liste, comptes, vus = [], {}, set()
    recents = {n["id"] for n in m["faits"][-160:]}
    for e in affaires:
        if e["type"] in FAITS and e["fait"] not in recents:
            continue
        if e["type"] in ("versions", "servitude"):
            cle = (e["lieu"], e["type"])
            if comptes.get(cle, 0) == 2:
                continue
            comptes[cle] = comptes.get(cle, 0) + 1
        liste.append(e)
    garde = []
    for e in sorted(liste, key=lambda e: (-e["gravite"], e["id"])):
        cle = (e["type"], e["lieu"], e["habitat"] or e["pour"])  # la même histoire ne compte qu'une fois
        if cle not in vus:
            vus.add(cle)
            garde.append({**e, "occurrence": reference(s, e)})
    return garde


def en_cours(s, m, lieu=None):
    """Affaires sélectionnées, du plus grave au moins grave. Lecture sans mutation."""
    return selectionner(s, m, _recensement(s, m, lieu).values())


def _ouvrir(s, m, e):
    enjeux = s["enjeux"]
    identites = enjeux.setdefault("occurrences", {})
    cle = e["id"]
    fiche = identites.get(cle)
    if fiche is None or fiche["etat"] != "active":
        if fiche is not None:
            archives = enjeux.setdefault("historique_occurrences", {}).setdefault(cle, {})
            archives[str(fiche["numero"])] = fiche
        depuis = e["depuis"] if e["type"] in AP.FAITS else m["mois"]
        fiche = identites[cle] = {"numero": reference(s, e)["numero"], "etat": "active", "depuis": depuis}
    fiche["contexte"] = {k: e[k] for k in ("type", "lieu", "fait", "pour", "contre", "habitat", "corps", "ressource")
                         if e[k] is not None}
    return fiche


def _fermer(s, m, cle, fiche, etat):
    suivi = s["enjeux"]["attendues"].pop(cle, None)
    if suivi and suivi.get("occurrence") == {"cle": cle, "numero": fiche["numero"]}:
        fiche["echeance"] = {"depuis": suivi["depuis"], "limite": suivi["limite"]}
    fiche.update(etat=etat, fin=m["mois"])


def actualiser(s, m):
    """Au pas du monde ou à la reprise, conserve ou clôt les occurrences du moteur social."""
    affaires = _recensement(s, m)
    identites = s["enjeux"].setdefault("occurrences", {})
    for cle, ancienne in identites.items():
        if ancienne["etat"] == "active" and cle not in affaires:
            _fermer(s, m, cle, ancienne, "caduque")
    for e in affaires.values():
        _ouvrir(s, m, e)
    return affaires


def lire_occurrence(s, m, ref):
    """Lecture métier interne, sans projection de connaissance ni mutation.

    Rend l'état de la référence et, si elle est active, l'affaire actuelle et son échéance.
    Une référence absente ou ancienne n'est jamais réaffectée à une affaire en cours.
    """
    if not isinstance(ref, dict) or not isinstance(ref.get("cle"), str) or type(ref.get("numero")) is not int or ref["numero"] < 1:
        return {"etat": "indeterminee"}
    cle = ref["cle"]
    ancienne = _identites(s).get(cle)
    if ancienne and ref["numero"] <= ancienne["numero"]:
        if ref["numero"] < ancienne["numero"]:
            archives = s["enjeux"].get("historique_occurrences", {}).get(cle, {})
            lecture = {"etat": "remplacee"}
            if str(ref["numero"]) in archives:
                lecture["historique"] = deepcopy(archives[str(ref["numero"])])
            return lecture
        if ancienne["etat"] != "active":
            return deepcopy(ancienne)
    e = _recensement(s, m).get(cle)
    if e is None or ref != reference(s, e):
        return {"etat": "caduque" if ancienne and ref["numero"] == ancienne["numero"] else "inconnue"}
    a = s.get("enjeux", {}).get("attendues", {}).get(cle)
    limite = a["limite"] if a and a.get("occurrence", ref) == ref else None
    debut = ancienne["depuis"] if ancienne and ancienne["numero"] == ref["numero"] else m["mois"]
    return {"etat": "active", "depuis": debut, "evenement": {**e, "occurrence": dict(ref)}, "limite": limite}


def reprendre_contrat(s, m, contrat):
    """Un contrat ancien peut être relié à un fait ponctuel qu'il désigne explicitement."""
    cle = contrat.get("evenement")
    if not isinstance(cle, str) or not cle or "occurrence" in contrat:
        return
    fait = contrat.get("fait", contrat.get("cause"))
    ancienne = _identites(s).get(cle)
    fait_ponctuel = cle.startswith("f") and cle[1:].isascii() and cle[1:].isdecimal()
    contrat["occurrence"] = {"cle": cle, "numero": ancienne["numero"]} if (
        fait_ponctuel and (fait is None or type(fait) is int and cle == f"f{fait}")
        and ancienne and ancienne["etat"] == "active" and cle not in s["regles"]
    ) else None


def enregistrer_contrat(s, m, contrat):
    """Retient l'occurrence de l'offre acceptée, même avant le prochain pas mensuel."""
    ref = contrat.get("occurrence")
    if ref is not None:
        lecture = lire_occurrence(s, m, ref)
        if lecture["etat"] == "active":
            _ouvrir(s, m, lecture["evenement"])


# --- Agir --------------------------------------------------------------------------------
def rattacher_fait_d_effet(s, ref, fait):
    """Lie un fait produit après le traitement au résultat de cette occurrence."""
    fiche = _identites(s)[ref["cle"]]
    if fiche["numero"] != ref["numero"]:
        raise ValueError("Le fait de suite ne concerne pas l’occurrence courante.")
    fiche["effets"][-1]["faits"].append(fait)


def resoudre_contrat(s, m, contrat, reussi):
    """Un effet de contrat s'applique une fois et à l'occurrence enregistrée."""
    if contrat.get("effet_occurrence_applique"):
        return None
    ref = contrat.get("occurrence")
    lecture = lire_occurrence(s, m, ref)
    if lecture["etat"] != "active":
        if lecture["etat"] == "caduque" and isinstance(ref, dict) and ref.get("cle") == contrat.get("evenement"):
            ancienne = _identites(s).get(ref["cle"])
            if ancienne and ancienne["etat"] == "active" and ancienne["numero"] == ref["numero"]:
                _fermer(s, m, ref["cle"], ancienne, "caduque")
        return None
    if ref["cle"] != contrat.get("evenement"):
        return None
    phrase = _resoudre(s, m, lecture["evenement"], contrat["besoin"], reussi, contrat["camp"], par_contrat=True)
    if phrase:
        contrat["effet_occurrence_applique"] = True
    return phrase


def resoudre(s, m, id_, besoin, reussi, camp="pour", *, a_echeance=False):
    """Action immédiate sur la situation courante, hors contrat persisté."""
    return _resoudre(s, m, _recensement(s, m).get(id_), besoin, reussi, camp, a_echeance=a_echeance)


def _resoudre(s, m, e, besoin, reussi, camp="pour", *, a_echeance=False, par_contrat=False):
    if e is None or besoin not in BESOINS or camp == "contre" and not e["contre"]:
        return None
    if e["type"] in AP.FAITS and (camp != "pour" or besoin not in e["besoins"]):
        return None
    if e["type"] == "independance" and "institution" in H.fait(m, e["fait"]):
        if camp not in ("pour", "contre") or besoin not in e["besoins" if camp == "pour" else "besoins_contre"]:
            return None
    id_ = e["id"]
    fiche = _ouvrir(s, m, e)
    premiers_faits = len(m["faits"])
    client, autre = (e["pour"], e["contre"]) if camp == "pour" else (e["contre"], e["pour"])
    k, y, lieu = 1 if reussi else -0.4, s["habitats"].get(e["habitat"]), e["lieu"]
    x, cause, f = s["orgs"][client], e["fait"], FACTION.get(lieu)
    x["opinion"], x["influence"] = A.borne(x["opinion"] + 2 * k, 0, 100), A.borne(x["influence"] + 1.5 * k, 1, 95)

    def lieu_tient(n):
        if y:
            y["etat"], y["sante"] = A.borne(y["etat"] + n, 0, 100), A.borne(y["sante"] + n / 2, 0, 100)
        elif f:
            H.modifier(m, f"{f}.soutien", round(n / 4), cause)

    p = y["peuple"] if y and "peuple" in y else s["peuples"][lieu]
    for cle, n in APAISE.get(besoin, {}).items():  # ceux qui vivent là s'en souviennent
        p[cle] = round(A.borne(p[cle] + n * k * (1 if y else 0.4), 0, 100), 1)
    if e["type"] in ("querelle", "attentat", "interdiction") and besoin == "negocier":
        for q in s["querelles"].values():
            if {client, autre} == {q["pour"], q["contre"]}:
                q["tension"] = A.borne(q["tension"] - 25 * k, 0, 100)
    if besoin == "livrer" and y and e["type"] == "faim":
        FA.ravitailler(s, e["habitat"], e["ressource"], 75 * k)
        FA.marquer(s, e["habitat"], H.PAROLE, round(20 * k))
        lieu_tient(4 * k)
    elif besoin == "livrer":
        stock = s["stocks"].get(lieu, {})
        q = e["ressource"] if e["ressource"] in stock else min(stock, key=stock.get, default=None)
        if q and e["type"] == "surplus":
            stock[q] = A.borne(stock[q] - 14 * k, 0, 100)
        elif q:
            stock[q] = A.borne(stock[q] + 16 * k, 0, 100)
        lieu_tient(4 * k)
    elif besoin in ("escorter", "convoyer_fonds"):
        B.bourse(s, client, (12 if besoin == "convoyer_fonds" else 7) * k)
    elif besoin == "inspecter" and e["type"] in AP.FAITS:
        # Le constat améliore l'information. Il ne répare ni le lieu ni ses outils.
        p["information"] = round(A.borne(p["information"] + 3 * k, 0, 100), 1)
    elif besoin in ("soigner", "evacuer", "reparer", "inspecter"):
        lieu_tient({"soigner": 10, "evacuer": 6, "reparer": 14, "inspecter": 5}[besoin] * k)
        if y and besoin == "reparer":
            y["garde"] = A.borne(y["garde"] + 20 * k, 10, 100)
    elif besoin == "proteger":
        if y:
            y["garde"], y["attaque"] = A.borne(y["garde"] + 15 * k, 10, 100), m["mois"]
        elif f:
            H.modifier(m, f"{f}.soutien", round(2 * k), cause)
    elif besoin == "negocier":
        fa, fb = FACTION.get(org(s, client).lieu), autre and FACTION.get(org(s, autre).lieu)
        if fa and fb and fa != fb:
            H.modifier(m, H.paire(fa, fb), round(-5 * k), cause)
        if y:
            y["autonomie"] = A.borne(y["autonomie"] - 18 * k * (1 if camp == "pour" else -1), 0, 100)
        if e["type"] == "tension":
            H.modifier(m, id_.split("|", 1)[1], round(-9 * k), cause)
        if autre:
            c = H.paire(client, autre)
            s["ententes"][c] = round(A.borne(s["ententes"][c] + 12 * k))
    elif autre and besoin == "enqueter" and reussi:
        z = s["orgs"][autre]
        z["franchise"], z["opinion"] = max(5, z["franchise"] - 3), max(0, z["opinion"] - 6)
    elif autre and besoin == "saboter" and reussi:
        lieu_tient(-12)
        B.bourse(s, autre, -9)
    elif besoin == "attaquer" and reussi:
        if e["habitat"]:
            B.endommager(s, m, e["habitat"], dict.fromkeys(list(y["defenses"])[:3], 2), 30, 0, y["drones"], y["automates"] // 2, y["garnison"] // 2, client)
        elif autre:
            B.bourse(s, autre, -12)
            s["orgs"][autre]["influence"] = max(1, s["orgs"][autre]["influence"] - 8)
    if e["type"] == "versions" and camp == "pour" and reussi:  # quelqu'un y est allé, et l'a dit
        temoigner(s, m, cause, lieu, True)
    if e["type"] == "servitude" and camp == "pour" and reussi and autre and s["orgs"][autre]["opinion"] < 38:
        SV.abolir(s, m, autre, "quand tout le monde a su ce qui s'y passait", lieu)
    mode = "echeance" if a_echeance else "contrat" if par_contrat else "action"
    fiche.setdefault("effets", []).append({"mois": m["mois"], "besoin": besoin, "reussi": reussi,
                                          "camp": camp, "mode": mode, "beneficiaire": client,
                                          "autre": autre, "faits": [n["id"] for n in m["faits"][premiers_faits:]]})
    if reussi or a_echeance:
        _fermer(s, m, id_, fiche, "echue" if a_echeance else "resolue")
        s["regles"][id_] = m["mois"]
    s["regles"] = {a: n for a, n in s["regles"].items() if m["mois"] - n < 24}
    verbe = A.verbe(s, client, "obtient", "obtiennent") if reussi else A.verbe(s, client, "n'obtient pas", "n'obtiennent pas")
    return f"{H.maj(org(s, client).nom)} {verbe} ce qu'on avait promis : {BESOINS[besoin]}."


assert all(set(x[4]) | set(x[5]) <= set(BESOINS) and x[0] in FAMILLES for x in FAITS.values())
