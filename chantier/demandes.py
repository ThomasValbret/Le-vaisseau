"""Les missions ordinaires, tirées de ce qui compte en ce moment.

societe/enjeux.py dit ce qui pèse, et jusqu'à quand. Ici, ceux qui sont dans ce port et que cela occupe cherchent un vaisseau. La
mission se joue comme dans travaux.py (TYPES) ; sa raison, son client, sa destination et son échéance viennent du monde, et son issue y retourne.
"""

from societe import catalogue as O
from societe import enjeux as J
from societe import evenements as E
from societe import habitats as B
from societe import orbites as R

from . import allegeance as A
from . import travaux as T

COMBIEN = 6
# Ce que l'on demande : [(type de travaux.TYPES, évènements où il a un sens, ou None pour tous)], du plus précis au plus général.
TYPES = {
    "livrer": (("blocus", "embargo independance"), ("vaccins", "epidemie detresse refugies catastrophe exode"), ("fret", None)),
    "escorter": (("convoi", None),),
    "evacuer": (("mine", "epuisement accident"), ("sauvetage", "accident refugies catastrophe exode silence"), ("evacuation", "detresse catastrophe accident refugies exode usure abandon servitude revolte_serfs attentat frappe purge soulevement"), ("passager", None)),
    "soigner": (("mine", "accident greve"), ("vaccins", None),),
    "enqueter": (("temoin", "versions servitude purge traite_humaine revelation emeute"), ("repris", "piratage saisie raid"), ("epave", "silence raid"), ("enquete", None)),
    "negocier": (("sommet", "tension traite accusation essai proliferation traite_rompu chute"), ("otages", "greve emeute soulevement revolte_serfs attentat"), ("pacification", "tension colere emeute soulevement agitation independance querelle"), ("mediation", None)),
    "transporter": (("courrier_scelle", "election majorite chute traite rachat krach dette fin renversement"), ("passager", None)),
    "inspecter": (("releves", "gisement mirage epuisement germe silence ecart"), ("temoin", "versions tension"), ("inspection", None)),
    "proteger": (("ligne", "tension raid frappe garde vol_arme"), ("pacification", "colere emeute querelle greve independance"), ("convoi", "chantier fondation gisement"), ("passager", None)),
    "attaquer": (("assaut", "cache independance vol_arme revolte_serfs"), ("piraterie", None)),
    "convoyer_fonds": (("courrier_scelle", None),),
    "reparer": (("reparation", None),),
    "saboter": (),
}
TYPES = {b: tuple((k, x and frozenset(x.split())) for k, x in l) for b, l in TYPES.items()}
DEMANDES = {
    "livrer": "On cherche de quoi tenir, et quelqu'un pour l'apporter.", "escorter": "Ceux qui partent ne partiront pas sans quelqu'un à côté d'eux.", "evacuer": "Il faut sortir des gens de là.", "soigner": "On attend des remèdes, et des mains.",
    "enqueter": "On veut savoir ce qui s'est vraiment passé, par quelqu'un qui y soit allé.", "negocier": "On cherche une table qui ne soit à personne.", "transporter": "Quelqu'un, ou quelque chose, doit arriver sans passer par les réseaux.",
    "inspecter": "On veut des yeux humains sur place.", "proteger": "On demande de tenir jusqu'à ce que cela se calme.", "attaquer": "On veut que cela cesse, et l'on ne dit pas comment.", "convoyer_fonds": "Ce que l'on vous confie ne figure sur aucun compte.", "reparer": "Il faut remettre en marche ce qui s'est arrêté.",
}


def _clients(c, e, sauf_onu):
    """[(ordre, camp, organisme)] : ceux de ce port que l'affaire touche ou occupe, les plus concernés d'abord."""
    s, r, sujet = c.societe, [], J.SUJET[e["type"]]
    for o in O.au(s, c.lieu):
        if T.contact(c, o) <= -15 or sauf_onu and T._genre(c, o) == "onu":
            continue
        for camp, autre in (("pour", "contre"), ("contre", "pour")):
            if not e[camp]:
                continue
            if o == e[camp]:
                n = 100
            elif o == e[autre] or camp == "contre":
                continue
            else:
                n = J.souci(s, o, sujet) + (E.entente(s, o, e[camp]) - (E.entente(s, o, e[autre]) if e[autre] else 0)) / 8
            if n >= 25:
                r.append((n + T.contact(c, o) / 4 + T._tirage(c, e["id"], o) % 12, camp, o))
    return sorted(r, reverse=True)


def _ou(c, e, ports):
    """Le port où cela mène. Quand l'affaire est ici, on part chercher ailleurs ce qui la réglera."""
    region = "Ceinture" if e["lieu"] == "Confins" else e["lieu"]  # on revient des Confins par la Ceinture
    if region != c.lieu:
        return region if region in ports else None
    s = c.societe
    if e["ressource"]:
        vendeurs = [v.split("@")[1] for v in s["vendeurs"].get(e["ressource"], ())]
        vendeurs = [l for l in ports if l in vendeurs]
        if vendeurs:
            return min(vendeurs, key=lambda l: s["marche"]["prix"][l].get(e["ressource"], 100))
    chez = O.org(s, e["contre"]).lieu if e["contre"] in s["orgs"] else None
    return chez if chez in ports else ports[T._tirage(c, e["id"], "ailleurs") % len(ports)]


def _type(c, e, besoins, deja, onu, garant):
    """(besoin, type) : le travail qui convient, de préférence un que ce port ne propose pas encore."""
    possibles = []
    for i in range(len(besoins)):
        b = besoins[(i + T._tirage(c, e["id"], "besoin")) % len(besoins)]
        for k, quand in TYPES.get(b, ()):
            t = T.TYPES[k]
            if (quand is None or e["type"] in quand) and (garant or t.get("libre")) and t["grade"] <= c.rang + (0 if onu else max(T.ECARTS)):
                possibles.append((deja.count(k), len(possibles), b, k))
    return min(possibles)[2:] if possibles else None


def besoins_du_monde(c, sauf=()):
    """Ce que ce port demande aujourd'hui, le plus pesant d'abord :
    sauf : évènements déjà proposés. Chaque demande transporte la référence de son occurrence."""
    ports, s = [l for l in A.ouverts(c) if l != c.lieu], c.societe
    if c.mission or not ports:
        return []
    r, clients, sujets = [], [], []
    garant = c.onu or c.allegeance["statut"] == "service"
    affaires = [(J.force(s, e) + 12 * (e["lieu"] == c.lieu) + 6 * (e["pour"] in s["orgs"] and O.org(s, e["pour"]).lieu == c.lieu), e) for e in E.en_cours(s, c.monde) if e["id"] not in sauf]
    for poids, e in sorted(affaires, key=lambda x: (-x[0], x[1]["id"])):
        vers = _ou(c, e, ports)
        jour = round(R.jour_du_mois(s, J.limite(s, e) + 1))
        if len(r) >= COMBIEN or not vers or sujets.count(J.SUJET[e["type"]]) >= 2 or jour - c.jour < 5:
            continue
        for _, camp, o in _clients(c, e, not garant):
            onu = T._genre(c, o) == "onu"
            quoi = clients.count(o) < 2 and _type(c, e, e["besoins"] if camp == "pour" else e["besoins_contre"], [m["type"] for m in r], onu, garant)
            if not quoi:
                continue
            besoin, type_ = quoi
            # Une petite affaire ne demande pas un croiseur ; l'ONU n'envoie personne au-dessus de son grade.
            niveau = max(T.TYPES[type_]["grade"], min(T.niveau(c, e["id"], onu), round(poids / 20)))
            r.append({"type": type_, "client": o, "vers": vers, "niveau": min(T.NIVEAU_MAX, niveau), "raison": e["texte"].rstrip(".") + ".", "fait": e["fait"], "jour_limite": jour, "evenement": e["id"], "occurrence": e["occurrence"], "besoin": besoin, "camp": camp, "habitat": e["habitat"], "sujet": J.SUJET[e["type"]]})
            clients.append(o)
            sujets.append(J.SUJET[e["type"]])
            break
    return r


def issue_mission(c, m, reussie):
    """Le monde apprend ce qui a été fait. Rend une phrase pour le journal, ou None si l'affaire s'est réglée sans vous."""
    if "besoin" not in m or "raison" not in m:
        return None
    phrase = E.resoudre_contrat(c.societe, c.monde, m, reussie)
    if phrase and reussie:
        rep = B.fait(c.societe, c.monde, "reponse", m["vers"], f"La Parole est venue : {J.suite(m['raison'])}",
                     du_bord=True, occurrence=m["occurrence"])
        E.rattacher_fait_d_effet(c.societe, m["occurrence"], rep["id"])
    return phrase


assert all(k in T.TYPES for l in TYPES.values() for k, _ in l) and set(TYPES) == set(E.BESOINS)
