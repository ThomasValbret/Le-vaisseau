"""Ce qui pousse les gens et les organismes.

Une personne a des valeurs, un tempérament et des besoins. Ce qui lui manque le plus, vu à travers ses
valeurs, lui donne une direction, parfois deux. Ce qu'elle vit peut déplacer ses valeurs.

Un organisme a les mêmes valeurs, mais plus lentes : c'est sa culture. Elle vient de son histoire, de qui le
dirige, de ses alliés et de l'époque. Sous pression, il se conduit moins bien que sa culture ne le voudrait.
"""

from random import Random

from .catalogue import FACTION, GENRES, org, pluriel

# Chaque valeur va de -100 à 100. (nom, ce que dit une valeur haute, ce que dit une valeur basse)
VALEURS = {
    "vie": ("la vie", "aucune cause ne vaut un mort", "les pertes font partie du plan"), "ecologie": ("l'écologie", "un monde intact vaut mieux qu'un monde utile", "un astre est un gisement"),
    "temps": ("le temps long", "bâtir pour ceux d'après", "ce trimestre d'abord"), "verite": ("la vérité", "le vrai, même s'il coûte", "une version utile suffit"),
    "liberte": ("la liberté", "que chacun décide", "il faut un ordre"), "partage": ("le partage", "à chacun selon ses besoins", "à chacun ce qu'il gagne"),
    "corps": ("le corps modifié", "le corps est un brouillon", "le corps ne se retouche pas"), "essor": ("l'essor", "l'avenir est ailleurs", "réparons d'abord ici"),
}
CAMP = {
    "Fédéralistes": {"partage": 20, "liberte": -10, "temps": 10, "vie": 10}, "Autonomistes": {"liberte": 50, "partage": 10}, "Essaimeurs": {"essor": 55, "temps": 25},
    "Humanistes": {"vie": 30, "corps": -45, "verite": 25}, "Transhumanistes": {"corps": 55, "essor": 10}, "Compagnies": {"partage": -40, "temps": -20, "ecologie": -25, "essor": 10},
    "Gardiens": {"ecologie": 50, "temps": 30, "essor": -15}, "Sécuritaires": {"liberte": -45, "verite": -20, "vie": -5},
}
GENRE = {
    "etat": {"liberte": -10}, "parti": {}, "corporation": {"partage": -25, "temps": -15, "ecologie": -10}, "banque": {"partage": -25, "temps": 10}, "ong": {"vie": 35, "partage": 25, "ecologie": 10},
    "laboratoire": {"verite": 35, "temps": 20}, "media": {"verite": 5, "temps": -15}, "syndicat": {"vie": 25, "partage": 30}, "culte": {"temps": 30, "partage": 10},
    "reseau": {"verite": -30, "vie": -25, "liberte": 25}, "onu": {"vie": 25, "partage": 15}, "cite": {"liberte": 20, "vie": 15, "essor": 10},
}
SOUS_PRESSION = ("vie", "ecologie", "temps", "verite")  # ce que l'on sacrifie quand l'argent ou la paix manquent

BESOINS = {"reconnaissance": "orgueil", "securite": "mefiance", "pouvoir": "orgueil", "sens": "constance", "attache": "empathie"}  # besoin : trait qui le creuse
TRAITS = ("audace", "empathie", "orgueil", "constance", "mefiance")
METIERS = ("politique", "industriel", "scientifique", "militant", "religieux", "journaliste", "clandestin")
METIER = {"etat": "politique", "parti": "politique", "corporation": "industriel", "banque": "industriel", "ong": "militant", "laboratoire": "scientifique", "media": "journaliste",
          "syndicat": "militant", "culte": "religieux", "reseau": "clandestin", "onu": "politique", "cite": "politique"}
TITRES = {"politique": "personnalité politique", "industriel": "capitaine d'industrie", "scientifique": "scientifique de renom", "militant": "figure militante", "religieux": "guide spirituel",
          "journaliste": "grande plume", "clandestin": "figure de l'ombre"}
# direction : (besoin qu'elle nourrit, valeurs qui y mènent, métiers qui peuvent la suivre, ou tous)
DIRECTIONS = {
    "s'enrichir": ("securite", {"partage": -1}, None), "gouverner": ("pouvoir", {"liberte": -0.6}, ("politique", "industriel", "clandestin", "religieux")), "découvrir": ("sens", {"verite": 0.8, "essor": 0.3}, ("scientifique",)),
    "protéger les gens": ("attache", {"vie": 0.9, "partage": 0.4}, None), "bâtir ailleurs": ("reconnaissance", {"essor": 1, "temps": 0.3}, None), "préserver les mondes": ("sens", {"ecologie": 1, "temps": 0.3}, None),
    "émanciper les siens": ("attache", {"liberte": 1}, None), "révéler ce qu'on cache": ("sens", {"verite": 1, "partage": 0.2}, None), "transformer l'humain": ("reconnaissance", {"corps": 1}, None),
    "garder l'humain tel quel": ("attache", {"corps": -1}, None), "régler ses comptes": ("pouvoir", {"vie": -0.6, "verite": -0.4}, None), "transmettre": ("reconnaissance", {"temps": 0.9}, None),
}
# volonté d'un organisme : valeurs qui y mènent
VOLONTES = {"survivre": {}, "grandir": {"essor": 0.5, "partage": -0.4}, "servir sa cause": {"temps": 0.5, "vie": 0.3, "ecologie": 0.3}, "se faire pardonner": {"verite": 0.4}, "se rassembler": {"liberte": -0.2}, "dominer": {"partage": -0.5, "liberte": -0.5}}

PRENOMS = ("Aïcha", "Alejo", "Amara", "Anouk", "Arjun", "Astrid", "Bao", "Beatriz", "Boubacar", "Camille", "Chiara", "Dalia", "Dmitri", "Eko", "Elif", "Emeka", "Esra", "Farid", "Fatou", "Goran", "Hanae", "Hugo",
           "Ilse", "Imran", "Ingrid", "Ivo", "Jamila", "Jin", "Joao", "Kalani", "Karim", "Katarina", "Keiko", "Kwame", "Leïla", "Lucas", "Maïté", "Malik", "Mei", "Milan", "Nadia", "Naïm", "Noor", "Olena", "Oumar",
           "Pablo", "Priya", "Rafael", "Rania", "Rosa", "Sami", "Sanaa", "Sefa", "Simon", "Sofia", "Tariq", "Teresa", "Thandi", "Uma", "Viktor", "Wei", "Yara", "Yusuf", "Zoé")
NOMS = ("Abara", "Acheampong", "Aguilar", "Anand", "Araujo", "Balde", "Banerjee", "Barros", "Belkacem", "Bergstrom", "Cardoso", "Chaudhry", "Chen", "Cissé", "Dalgaard", "Diop", "Duarte", "Ebadi", "Fofana", "Fournier",
        "Gomes", "Haddad", "Hakimi", "Hosseini", "Ibarra", "Ivanov", "Jansen", "Kaplan", "Kariuki", "Keita", "Kimura", "Kowal", "Larsen", "Lemaire", "Lim", "Mansour", "Marchetti", "Mendoza", "Moreau", "Mwangi",
        "Nasser", "Ndiaye", "Nguyen", "Novak", "Okafor", "Olsen", "Osei", "Park", "Petrov", "Quispe", "Rahman", "Reyes", "Sarr", "Schreiber", "Silva", "Singh", "Suzuki", "Takeda", "Toure", "Vargas", "Weiss", "Xu",
        "Yamada", "Zhou", "Ziegler")


def borne(v, bas=-100, haut=100):
    return max(bas, min(haut, v))


def _fond(camp, genre):
    return {v: 0.8 * CAMP[camp].get(v, 0) + 0.8 * GENRE[genre].get(v, 0) for v in VALEURS}


def accord(a, b):
    """De -1 à 1 : deux jeux de valeurs qui se ressemblent."""
    na, nb = (sum(x * x for x in v.values()) ** 0.5 or 1 for v in (a, b))
    return sum(a[k] * b[k] for k in VALEURS) / na / nb


# --- Les personnes -----------------------------------------------------------------------
def naitre(s, mois, o, r, metier=None, famille=None, age=None, dirige=False):
    """Une personnalité de plus, façonnée par le milieu où elle a grandi, sans en être la copie."""
    x, fond = org(s, o), _fond(org(s, o).camp, org(s, o).genre)
    pris = {p["nom"] for p in s["ames"].values()}
    for _ in range(32):
        prenom, patronyme = r.choice(PRENOMS), famille or r.choice(NOMS)
        nom = f"{prenom} {patronyme}"
        if nom not in pris:
            break
    else:
        # Le patronyme peut être imposé par une succession politique. Même
        # quand tous les prénoms sont portés, conserver le nom de famille.
        rang = 2
        while nom in pris:
            nom = f"{prenom}-{rang} {patronyme}"
            rang += 1
    metier, age = metier or METIER[x.genre], age or r.randint(38, 66)
    id_ = f"p{s['naissances']}"
    s["naissances"] += 1
    s["ames"][id_] = {"nom": nom, "metier": metier, "ne": mois - 12 * age - r.randrange(12), "org": o, "lieu": x.lieu, "renom": r.randint(35, 80) if dirige else r.randint(25, 65),
                      "fortune": round(max(2, r.gauss(45 if metier == "industriel" else 14, 10))), "valeurs": {v: round(borne(0.75 * fond[v] + r.gauss(0, 30))) for v in VALEURS},
                      "traits": {t: round(borne(r.gauss(50, 19), 2, 98)) for t in TRAITS}, "besoins": {b: round(r.uniform(35, 75)) for b in BESOINS}, "directions": [], "rival": None, "vecu": [],
                      "domaine": r.choice(x.domaines) if x.domaines else None}
    orienter(s["ames"][id_])
    return id_


def age(p, mois):
    return (mois - p["ne"]) // 12


def orienter(p):
    """Le manque le plus vif, vu à travers les valeurs. Les plus constants changent peu de cap."""
    notes = {}
    for d, (besoin, valeurs, metiers) in DIRECTIONS.items():
        if metiers and p["metier"] not in metiers or d == "régler ses comptes" and not p["rival"]:
            continue
        creux = (100 - p["besoins"][besoin]) * (0.5 + p["traits"][BESOINS[besoin]] / 100)
        elan = sum(poids * p["valeurs"][v] for v, poids in valeurs.items())
        notes[d] = 0.6 * creux + elan + (10 + 0.25 * p["traits"]["constance"]) * (d in p["directions"]) + 25 * (d == "découvrir")
    ordre = sorted(notes, key=lambda d: -notes[d])
    p["directions"] = ordre[:2] if notes[ordre[1]] > 0.88 * notes[ordre[0]] else ordre[:1]


def combler(p, besoin, combien):
    p["besoins"][besoin] = borne(p["besoins"][besoin] + combien, 0, 100)


def vivre(p, mois, texte, **valeurs):
    """Un évènement marquant : rare, daté, et il déplace durablement ce en quoi l'on croit."""
    souple = 1.3 - p["traits"]["constance"] / 100
    for v, d in valeurs.items():
        p["valeurs"][v] = round(borne(p["valeurs"][v] + d * souple))
    # Une expérience ultérieure n'efface ni la signature d'une convention
    # ni la perte d'un proche. Le format des anciennes carrières reste lisible.
    p["vecu"].append([mois, texte])


def portrait(p):
    """Les deux ou trois idées auxquelles la personne tient le plus."""
    fortes = sorted(VALEURS, key=lambda v: -abs(p["valeurs"][v]))[:3]
    return [VALEURS[v][1 if p["valeurs"][v] > 0 else 2] for v in fortes if abs(p["valeurs"][v]) >= 25]


# --- Les organismes ----------------------------------------------------------------------
def fonder_culture(s, o, r, heritage=None):
    x = org(s, o)
    fond = _fond(x.camp, x.genre)
    if heritage:
        fond = {v: 0.4 * fond[v] + 0.6 * heritage[v] for v in VALEURS}
    s["orgs"][o] |= {"culture": {v: round(borne(fond[v] + r.gauss(0, 14)), 1) for v in VALEURS}, "volonte": "servir sa cause", "opinion": round(borne(r.gauss(55, 12), 10, 90)), "cohesion": 60.0, "dirigeant": None}


def pression(s, m, o):
    """De 0 à 100 : l'argent qui manque, la guerre qui vient, la pénurie chez soi."""
    e, f = s["orgs"][o], FACTION.get(org(s, o).lieu)
    p = max(0, 25 - e["caisse"]) * 1.6
    if f:
        x = m["factions"][f]
        p += max(0, 35 - x["reserve"]) * 0.8 + max(0, max(v for k, v in m["hostilite"].items() if f in k.split("|")) - 55) * 0.7 + 10 * (f in m["embargos"])
    return borne(p, 0, 100)


def conduite(s, m, o):
    """Ce que l'organisme fait vraiment : sa culture, moins la pression, plus le regard des autres."""
    e = s["orgs"][o]
    p, regard = pression(s, m, o), max(0, 50 - e["opinion"]) * 0.4  # mal vu, il se surveille
    return {v: round(borne(x - 0.6 * p + regard if v in SOUS_PRESSION else x)) for v, x in e["culture"].items()}


def refuse_les_machines(s, a):
    """Les cultes et les Humanistes veulent des mains humaines partout, comme ceux dont c'est le combat."""
    if a in s["ames"]:
        p = s["ames"][a]
        return "garder l'humain tel quel" in p["directions"] or p["org"] in s["orgs"] and refuse_les_machines(s, p["org"])
    x = org(s, a)
    if "principes" in s["orgs"][a]:  # une communauté a dit ce qu'elle refuse
        return bool({"machine_juge", "sobriete"} & set(s["orgs"][a]["principes"]))
    return x.camp == "Humanistes" or x.genre == "culte" and x.camp != "Transhumanistes"


def part_des_machines(s, m, a, seul=False):
    """De 0 à 100 : ce que l'on confie aux machines. seul : personne ne vit sur cet astre."""
    if refuse_les_machines(s, a):
        return 20 if seul else 5
    if seul:
        return 100
    v, ia = (s["ames"][a]["valeurs"] if a in s["ames"] else s["orgs"][a]["culture"]), m.get("ere", {}).get("ia", 0)
    return round(borne(45 + 35 * ia / (abs(ia) + 100) - 0.2 * v["partage"] + 0.12 * v["corps"] - 0.1 * v["verite"], 15, 88))


def degre(v):
    return "beaucoup" if v >= 35 else "assez" if v >= 5 else "peu" if v >= -30 else "pas du tout"


EPOQUE = {"ecologie": ("ecologie", 1), "corps": ("corps", 1), "liberte": ("surveillance", -1), "essor": ("colonisation", 1), "verite": ("verite", -0.5), "partage": ("inegalites", -1), "vie": ("sante", 0.5)}


def evoluer(s, m, r):
    """Une fois par trimestre : la culture dérive, la volonté se choisit, la cohésion se tend."""
    ere, noms = m.get("ere", {}), list(s["orgs"])
    for o, e in s["orgs"].items():
        x, chef = org(s, o), s["ames"].get(e["dirigeant"])
        fond = _fond(x.camp, x.genre)
        proches = [q for q in r.sample(noms, 8) if q != o and s["ententes"][cle(o, q)] > 25][:2]
        for v in VALEURS:
            cible = 0.45 * fond[v] + 0.35 * (chef["valeurs"][v] * (0.5 + chef["renom"] / 100) if chef else fond[v])
            cible += 0.2 * (sum(s["orgs"][q]["culture"][v] for q in proches) / len(proches) if proches else e["culture"][v])
            if v in EPOQUE:
                k, sens = EPOQUE[v]
                n = ere.get(k, 0)
                cible += 18 * sens * n / (abs(n) + 100)
            e["culture"][v] = round(e["culture"][v] + 0.05 * (cible - e["culture"][v]), 2)
        e["cohesion"] = round(borne(e["cohesion"] + 0.15 * (55 + 35 * (accord(e["culture"], chef["valeurs"]) if chef else -0.5) - e["cohesion"]), 0, 100), 1)
        e["opinion"] = round(e["opinion"] + 0.04 * (55 + 0.25 * (e["culture"]["vie"] + e["culture"]["partage"]) - e["opinion"]), 2)
        notes = {w: sum(p * e["culture"][v] for v, p in poids.items()) for w, poids in VOLONTES.items()}
        notes["survivre"] = 90 - 4 * e["caisse"]
        notes["grandir"] += 0.35 * e["caisse"] + 8
        notes["servir sa cause"] += 18
        notes["se faire pardonner"] += 2.5 * (46 - e["opinion"])
        notes["se rassembler"] += 2.5 * (48 - e["cohesion"])
        notes["dominer"] += 0.6 * e["influence"] - 8
        if chef:
            for d in chef["directions"]:
                w = {"s'enrichir": "grandir", "bâtir ailleurs": "grandir", "gouverner": "dominer", "régler ses comptes": "dominer", "protéger les gens": "servir sa cause", "préserver les mondes": "servir sa cause"}.get(d)
                if w:
                    notes[w] += 0.25 * chef["renom"]
        notes[e["volonte"]] += 8
        e["volonte"] = max(notes, key=notes.get)


def cle(a, b):
    return "|".join(sorted((a, b)))


def verbe(s, o, un, plusieurs):
    return plusieurs if pluriel(org(s, o)) else un


def generateur(s, *cles):
    return Random("|".join(map(str, ("volontes", s["graine"], *cles))))


assert set(METIER) == set(GENRE) == set(GENRES)
