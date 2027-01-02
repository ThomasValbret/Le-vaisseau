"""Ce que chacun fait de sa volonté : les personnes suivent leur direction, les organismes la leur.

Rien n'est écrit d'avance. Une personne prend la tête d'un organisme, le quitte, en fonde un autre, bâtit une ville
ou se tait. Un organisme grandit, se fait pardonner, se déchire, en avale un plus faible ou disparaît.
"""

from chantier import histoire as H
from technologies.catalogue import TECHNOS

from . import ames as A
from . import apprentissage as AP
from . import habitats as B
from .catalogue import FACTION, GENRES, INVENTEES, LIEUX, ORGS, TOUJOURS, a as a_, au, de, de_ville, decrire, org, pretendants

RECHERCHES = 10   # projets de recherche portés à la fois par des scientifiques
CAPITAL = 25.0    # part des trente unités investies par un fondateur qui va dans la caisse
FRAIS = 5.0


# --- Le monde de départ, différent à chaque partie -----------------------------------------
def choisir_les_organismes(s, r):
    """Une partie des organismes écrits à la main, et d'autres que l'on invente."""
    s["nees"], s["orgs"], s["presentes"], s["naissances"] = {}, {}, {l: [] for l in LIEUX}, 0
    par_place = {}
    for o, x in ORGS.items():
        par_place.setdefault((x.lieu != "Terre", x.genre), []).append(o)
    for (_, genre), liste in par_place.items():
        fixes = [o for o in liste if o in TOUJOURS]
        libres = [o for o in liste if o not in TOUJOURS]
        for o in fixes + r.sample(libres, round(len(libres) * r.uniform(0.5, 0.85))):
            _inscrire(s, r, o)
    for genre, bornes in INVENTEES.items():
        for lieux, (bas, haut) in ((("Terre",), bornes[0]), (("Lune", "Vénus", "Mars", "Mars", "Ceinture", "Confins"), bornes[1])):
            for _ in range(r.randint(bas, haut)):
                creer_organisme(s, r, genre, r.choice(lieux))
    for l, f in FACTION.items():
        while len(pretendants(s, f)) < 2:
            creer_organisme(s, r, "etat" if l == "Terre" else "parti", l)


def _inscrire(s, r, o):
    x = org(s, o)
    s["orgs"][o] = {"influence": round(max(5.0, min(90.0, x.influence + r.gauss(0, 10))), 2), "franchise": max(5, min(95, GENRES[x.genre].franchise + r.randint(-14, 14))), "caisse": float(r.randint(20, 65))}
    s["presentes"][x.lieu].append(o)


def creer_organisme(s, r, genre, lieu, **plus):
    """Un organisme qui n'existait pas. Ses ententes sont posées par reseau.nouer."""
    o = f"o{s['naissances']}"
    s["naissances"] += 1
    s["nees"][o] = decrire(s, r, genre, lieu, **plus)
    _inscrire(s, r, o)
    return o


def animer(s, m, r):
    """Cultures, personnalités, connaissances du système, infrastructures et habitats du départ."""
    s["ames"], s["sites"], s["habitats"], s["infras"], s["chantiers"], s["ruines"], s["recherches"], s["effets"], s["plein"], s["vendeurs"] = {}, {}, {}, {}, [], [], {}, {}, {}, {}
    for o in s["orgs"]:
        A.fonder_culture(s, o, r)
        nommer_a_la_tete(s, m, o, A.naitre(s, m["mois"], o, r, dirige=True))
    for o in s["orgs"]:  # d'autres comptent sans diriger : savants, héritiers, rivaux
        x = org(s, o)
        for _ in range(2 if x.genre == "laboratoire" else r.random() < 0.35):
            A.naitre(s, m["mois"], o, r)
    for f, o in s["pouvoir"].items():
        _porter_le_nom(s, m, r, f, o)
    B.decouvrir_le_systeme(s, r)
    B.peupler(s, m, r)
    B.cacher(s, m, r)
    B.equiper(s, m, r)


def nommer_a_la_tete(s, m, o, p):
    ancien = s["orgs"][o]["dirigeant"]
    s["orgs"][o]["dirigeant"] = p
    s["ames"][p]["org"], s["ames"][p]["lieu"] = o, org(s, o).lieu
    s["ames"][p]["renom"] = min(100, s["ames"][p]["renom"] + 8)
    A.combler(s["ames"][p], "pouvoir", 30)
    return ancien


def _porter_le_nom(s, m, r, f, o):
    """Le dirigeant d'une faction, nommé par histoire.py, est aussi à la tête de l'organisme au pouvoir."""
    chef = m["factions"][f]["chef"]
    p = s["orgs"][o]["dirigeant"]
    if p in s["ames"] and s["ames"][p]["nom"].endswith(" " + chef):
        return
    nommer_a_la_tete(s, m, o, A.naitre(s, m["mois"], o, r, "politique", famille=chef, dirige=True))


def au_pouvoir(s, m, r, f, o, chute):
    """Après un vote, la faction prend le nom de son nouveau dirigeant ; après une chute, histoire.py l'a déjà choisi."""
    p = s["orgs"][o]["dirigeant"]
    if chute or p not in s["ames"]:
        _porter_le_nom(s, m, r, f, o)
    else:
        m["factions"][f]["chef"] = s["ames"][p]["nom"].split(" ", 1)[1]


# --- Les personnes -----------------------------------------------------------------------

def mois_des_personnes(s, m, r, monde):
    for id_, p in list(s["ames"].items()):
        if id_ not in s["ames"]:
            continue
        for b, trait in A.BESOINS.items():
            p["besoins"][b] = round(max(0, p["besoins"][b] - 0.3 - p["traits"][trait] / 160), 1)
        ans = A.age(p, m["mois"])
        if r.random() < 0.00002 * 1.09 ** max(0, ans - 30):
            mourir(s, m, r, id_, f"à {ans} ans")
            continue
        if p["org"] not in s["orgs"]:
            _changer_de_maison(s, r, id_)
        if (m["mois"] + int(id_[1:])) % 6 == 0:
            A.orienter(p)
            p["renom"] = round(max(5, p["renom"] - 0.4), 1)
            p["fortune"] = round(p["fortune"] + (0.8 if s["orgs"][p["org"]]["dirigeant"] == id_ else 0.3), 1)
        if r.random() < 0.05 + p["traits"]["audace"] / 1000:
            _suivre(s, m, r, monde, id_, r.choice(p["directions"]))


def _changer_de_maison(s, r, id_):
    p = s["ames"][id_]
    genre = A.METIER
    choix = [o for o in au(s, p["lieu"]) if genre[org(s, o).genre] == p["metier"]] or au(s, p["lieu"])
    p["org"] = max(r.sample(choix, min(3, len(choix))), key=lambda o: A.accord(s["orgs"][o]["culture"], p["valeurs"]))


def mourir(s, m, r, id_, comment):
    """Les biens passent à un héritier de même maison, ou à la maison elle-même."""
    p = s["ames"].pop(id_)
    o = p["org"] if p["org"] in s["orgs"] else None
    suivants = [q for q, x in s["ames"].items() if x["org"] == o]
    heritier = max(suivants, key=lambda q: A.accord(s["ames"][q]["valeurs"], p["valeurs"]), default=o)
    for x in B.possessions(s):
        if x["proprio"] == id_:
            x["proprio"] = heritier or au(s, p["lieu"])[0]
    if heritier in s["ames"]:
        s["ames"][heritier]["fortune"] += round(p["fortune"] * 0.6)
        A.vivre(s["ames"][heritier], m["mois"], f"a perdu {p['nom']}", temps=5)
    for t in [t for t, q in s["recherches"].items() if q == id_]:
        del s["recherches"][t]
    if p["renom"] >= 65:
        B.fait(s, m, "deuil", p["lieu"], f"{p['nom']}, {A.TITRES[p['metier']]}, {'disparaît' if comment is None else 'meurt ' + comment}")
    if o and s["orgs"][o]["dirigeant"] == id_:
        s["orgs"][o]["dirigeant"] = None
        succeder(s, m, r, o)


def succeder(s, m, r, o):
    """Un proche si possible, sinon quelqu'un que l'on ne connaissait pas."""
    prets = [q for q, x in s["ames"].items() if x["org"] == o]
    q = max(prets, key=lambda q: s["ames"][q]["renom"] + 30 * A.accord(s["ames"][q]["valeurs"], s["orgs"][o]["culture"]), default=None)
    nommer_a_la_tete(s, m, o, q or A.naitre(s, m["mois"], o, r, dirige=True))
    for f, x in s["pouvoir"].items():
        if x == o:
            au_pouvoir(s, m, r, f, o, False)


def _suivre(s, m, r, monde, id_, direction):
    """Un geste dans la direction choisie. Il nourrit un besoin et laisse une trace."""
    p = s["ames"][id_]
    o, e = p["org"], s["orgs"][p["org"]]
    dirige = e["dirigeant"] == id_
    A.combler(p, A.DIRECTIONS[direction][0], 14)
    if direction == "s'enrichir":
        p["fortune"] += 3 if p["metier"] == "industriel" else 1
        if B.projeter(s, m, r, id_):
            A.combler(p, "securite", 20)
    elif direction == "gouverner" and not dirige:
        chef = s["ames"].get(e["dirigeant"])
        if chef and p["renom"] + 0.3 * p["traits"]["audace"] > chef["renom"] + 0.35 * e["cohesion"]:
            _renverser(s, m, r, o, id_)
        else:
            p["renom"] = min(100, p["renom"] + 2)
    elif direction == "découvrir" and monde:
        _chercher(s, r, monde, id_)
    elif direction == "protéger les gens":
        e["opinion"] = min(100, e["opinion"] + 1.5)
        faibles = [h for h in s["habitats"].values() if h["region"] == p["lieu"] and h["etat"] < 60]
        if faibles:
            min(faibles, key=lambda h: h["etat"])["etat"] += 6
    elif direction == "bâtir ailleurs":
        if not B.projeter(s, m, r, id_, elan=12) and dirige:
            B.projeter(s, m, r, o, elan=8)
    elif direction == "préserver les mondes":
        _s_opposer(s, m, r, id_)
    elif direction == "émanciper les siens":
        for h in s["habitats"].values():
            if h["region"] == p["lieu"] and h["proprio"] != o and r.random() < 0.5:
                h["autonomie"] = min(100, h["autonomie"] + 1.2 * p["renom"] / 60)
    elif direction == "révéler ce qu'on cache":
        _reveler(s, m, r, id_)
    elif direction in ("transformer l'humain", "garder l'humain tel quel"):
        sens = 2 if direction == "transformer l'humain" else -2
        e["culture"]["corps"] = A.borne(e["culture"]["corps"] + sens)
        for h in s["habitats"].values():
            if h["region"] == p["lieu"] and r.random() < 0.3:
                h["valeurs"]["corps"] = A.borne(h["valeurs"]["corps"] + sens)
    elif direction == "régler ses comptes":
        if p["rival"] in s["orgs"] and p["rival"] != o:
            _ajuster(s, o, p["rival"], -8)
            s["orgs"][p["rival"]]["opinion"] = max(0, s["orgs"][p["rival"]]["opinion"] - 3)
        if r.random() < 0.3:
            p["rival"] = None
    elif direction == "transmettre":
        jeunes = [q for q, x in s["ames"].items() if x["org"] == o and x["ne"] > p["ne"] + 120]
        if jeunes:
            q = s["ames"][r.choice(jeunes)]
            for v in A.VALEURS:
                q["valeurs"][v] = round(q["valeurs"][v] + 0.08 * (p["valeurs"][v] - q["valeurs"][v]))
            q["renom"] = min(100, q["renom"] + 2)
    if r.random() < 0.02 and not dirige and p["fortune"] >= CAPITAL + FRAIS:
        if p["fortune"] > 45 and A.accord(p["valeurs"], e["culture"]) < 0.25:
            _faire_bande_a_part(s, m, r, id_)
        else:
            _relever(s, m, r, id_, direction)


def _renverser(s, m, r, o, id_):
    ancien = nommer_a_la_tete(s, m, o, id_)
    s["orgs"][o]["cohesion"] = max(20, s["orgs"][o]["cohesion"] - 10)
    if ancien in s["ames"]:
        x = s["ames"][ancien]
        x["rival"], x["besoins"]["pouvoir"] = o, 10
        A.vivre(x, m["mois"], f"a perdu la tête {de(org(s, o))}", partage=6, verite=6)
        if r.random() < 0.6:
            _changer_de_maison(s, r, ancien)
    if s["ames"][id_]["renom"] >= 55 or s["orgs"][o]["influence"] > 50:
        B.fait(s, m, "renversement", org(s, o).lieu, f"{s['ames'][id_]['nom']} prend la tête {de(org(s, o))}")
    for f, x in s["pouvoir"].items():
        if x == o:
            au_pouvoir(s, m, r, f, o, False)


def _chercher(s, r, monde, id_):
    """Un savant porte une piste : le monde a plus de chances de la voir aboutir."""
    if id_ in s["recherches"].values() or len(s["recherches"]) >= RECHERCHES:
        return
    p = s["ames"][id_]
    pistes = [t for t in monde._eligibles if TECHNOS[t].palier >= 2 and not TECHNOS[t].generique and t not in monde._vers_les_etoiles and t not in s["recherches"]
              and (not p["domaine"] or TECHNOS[t].domaine == p["domaine"] or r.random() < 0.1)]
    if pistes:
        t = r.choice(pistes)
        s["recherches"][t] = id_
        monde.soutiens.add(t)


def recherches(s, m, r, monde):
    """Les pistes abouties font un nom ; les impasses en défont."""
    for t, id_ in list(s["recherches"].items()):
        p = s["ames"].get(id_)
        if t in monde.connues:
            del s["recherches"][t]
            monde.soutiens.discard(t)
            if p:
                p["renom"] = min(100, p["renom"] + 6 * TECHNOS[t].palier)
                A.combler(p, "reconnaissance", 40)
                A.vivre(p, m["mois"], f"a découvert : {TECHNOS[t].nom}", verite=3)
                monde.connues[t] = (monde.connues[t][0], p["lieu"] if p["lieu"] != "Confins" else monde.connues[t][1])
                s["inventeurs"][t] = [id_, p["nom"], p["org"]]
        elif t in monde.impasses or not p or r.random() < 0.01:
            del s["recherches"][t]
            monde.soutiens.discard(t)
            if p:
                A.combler(p, "sens", -25)


def _s_opposer(s, m, r, id_):
    """Arrêter un chantier qui abîmerait un monde où la vie est possible, ou demander qu'un astre reste intact."""
    p, corps = s["ames"][id_], B.generer(s["graine"])
    vises = [c for c in s["chantiers"] if "vivant" in corps[c["corps"]].traits and c["corps"] != "terre" and (c["quoi"] == "infra" and c["type"] in ("mine", "usine") or c["quoi"] == "habitat")]
    if vises and p["renom"] >= 45 and r.random() < p["renom"] / 1100:
        c = r.choice(vises)
        s["chantiers"].remove(c)
        o = B.maison(s, c["proprio"])
        if o in s["orgs"] and o != p["org"]:
            _ajuster(s, o, p["org"], -20)
        B.fait(s, m, "opposition", corps[c["corps"]].region, f"{p['nom']} fait arrêter un chantier {B.de_qui(s, c['proprio'])} {B.lieu(corps[c['corps']])}")
        A.combler(p, "reconnaissance", 25)
    elif not B.projeter(s, m, r, id_, elan=10):
        B.projeter(s, m, r, p["org"], elan=5)


def _reveler(s, m, r, id_):
    """Vérifier une annonce de gisement avant que quelqu'un ne creuse."""
    p, corps = s["ames"][id_], B.generer(s["graine"])
    faux = [(c, k) for c, x in s["astres"].items() if x["auteur"] in s["orgs"] and x["auteur"] != p["org"] for k, dit in x["annonce"].items() if dit > 25 and corps[c].gisements.get(k, 0) < 0.6 * dit]
    if not faux or r.random() > p["renom"] / 200:
        return
    c, k = r.choice(faux)
    x = s["astres"][c]
    auteur, x["annonce"], x["auteur"] = x["auteur"], dict(corps[c].gisements), None
    s["orgs"][auteur]["opinion"] = max(0, s["orgs"][auteur]["opinion"] - 10)
    s["orgs"][auteur]["franchise"] = max(5, s["orgs"][auteur]["franchise"] - 6)
    _ajuster(s, p["org"], auteur, -15)
    p["renom"] = min(100, p["renom"] + 5)
    B.fait(s, m, "devoile", corps[c].region, f"{p['nom']} démontre que {org(s, auteur).nom} {A.verbe(s, auteur, 'a', 'ont')} inventé le gisement {B.lieu(corps[c])}", qui=auteur)


def _relever(s, m, r, id_, direction):
    """Un métier sans maison locale peut mobiliser quelqu'un qui l'exerce déjà."""
    p = s["ames"][id_]
    lieu = p["lieu"]
    if s["population"][lieu] <= 0:
        return
    projets = {
        "s'enrichir": ("corporation", "banque"),
        "bâtir ailleurs": ("corporation",),
        "protéger les gens": ("ong", "syndicat"),
        "émanciper les siens": ("syndicat", "reseau"),
        "découvrir": ("laboratoire",),
        "révéler ce qu'on cache": ("media", "reseau"),
        "transmettre": ("culte", "laboratoire", "media"),
    }
    for genre in projets.get(direction, ()):
        if A.METIER[genre] != p["metier"]:
            continue
        if not any(org(s, o).genre == genre for o in au(s, lieu)):
            return _faire_bande_a_part(s, m, r, id_, service=genre)


def _faire_bande_a_part(s, m, r, id_, service=None):
    """Fonder une maison concurrente ou assurer un service absent de la région."""
    p, ancien = s["ames"][id_], s["ames"][id_]["org"]
    if s["orgs"][ancien]["dirigeant"] == id_ or p["fortune"] < CAPITAL + FRAIS:
        return
    genre = service or {"politique": "parti", "industriel": "corporation", "scientifique": "laboratoire", "militant": "ong", "religieux": "culte", "journaliste": "media", "clandestin": "reseau"}[p["metier"]]
    if genre == "parti" and p["lieu"] in ("Terre", "Confins"):
        genre = "ong"
    p["fortune"] = round(p["fortune"] - CAPITAL - FRAIS, 2)
    nom = None if service else _nom_propre(p, genre)
    o = naissance(s, m, r, genre, p["lieu"], _camp(p["valeurs"]), p["valeurs"], id_, nom,
                  parent=None if service else ancien)
    texte = f"{p['nom']} quitte {org(s, ancien).nom} et fonde {org(s, o).nom}"
    acte_fondateur(s, m, o, "creation", texte, origine=ancien, service=service, frais=FRAIS)
    return o


def _nom_propre(p, genre):
    famille = p["nom"].split(" ", 1)[1]
    return {"corporation": f"{famille} et Filles", "laboratoire": f"l'Institut {famille}", "ong": f"la Fondation {famille}", "media": f"les Carnets {famille}", "culte": f"la Maison {famille}", "reseau": f"le Cercle {famille}", "parti": f"le Mouvement {famille}"}[genre]


def _camp(valeurs):
    return max(A.CAMP, key=lambda c: A.accord({v: A.CAMP[c].get(v, 0) for v in A.VALEURS}, valeurs))


# --- Les organismes ----------------------------------------------------------------------
def _ajuster(s, a, b, delta):
    if a != b:
        k = A.cle(a, b)
        s["ententes"][k] = max(-100, min(100, s["ententes"][k] + delta))


def nouer(s, m, o):
    """Pose les ententes d'un nouvel organisme avec tous les autres."""
    from .reseau import _base
    for b in s["orgs"]:
        if b != o:
            s["ententes"][A.cle(o, b)] = _base(s, m, o, b)


def naissance(s, m, r, genre, lieu, camp, heritage, tete=None, nom=None, parent=None, *, capital=CAPITAL):
    pris = {org(s, o).nom for o in s["orgs"]}
    o = creer_organisme(s, r, genre, lieu, camp=camp, nom=nom if nom and nom not in pris else None, influence=r.randint(14, 30))
    s["orgs"][o]["caisse"] = capital
    A.fonder_culture(s, o, r, heritage)
    nouer(s, m, o)
    if parent:
        _ajuster(s, o, parent, -45)
    nommer_a_la_tete(s, m, o, tete or A.naitre(s, m["mois"], o, r, dirige=True))
    return o


def acte_fondateur(s, m, o, type_, texte, **details):
    """Un seul fait. Le mandat de ce jour reste attribué après une succession."""
    e = s["orgs"][o]
    chef = e["dirigeant"]
    personne = s["ames"][chef]
    x = org(s, o)
    n = B.fait(s, m, type_, x.lieu, texte, institution=o, dirigeant=chef,
               nom_dirigeant=personne["nom"], capital=e["caisse"], **details)
    e["fondation"] = n["id"]
    A.vivre(personne, m["mois"], f"a pris la tête {de(x)} à sa fondation [{n['id']}]")
    return n


def intouchable(s, o):
    return o in TOUJOURS or o in s["pouvoir"].values() or org(s, o).genre in ("etat", "onu") or len(au(s, org(s, o).lieu)) <= 3


def dissoudre(s, m, r, o, repreneur=None, raison="disparaît"):
    """Un organisme s'éteint : ses biens, ses gens et ses savoirs passent ailleurs."""
    x = org(s, o)
    maison = s["orgs"].pop(o)
    s["presentes"][x.lieu].remove(o)
    autres = [b for b in au(s, x.lieu) if org(s, b).genre in ("corporation", "etat", "cite", "parti", "onu")] or au(s, x.lieu)
    repreneur = repreneur or max(autres, key=lambda b: s["orgs"][b]["caisse"])
    for y in B.possessions(s):
        if y["proprio"] == o:
            y["proprio"] = repreneur
    for connus in s["savoirs"].values():
        if o in connus:
            connus[repreneur] = max(connus.pop(o), connus.get(repreneur, 0))
    s["ententes"] = {k: v for k, v in s["ententes"].items() if o not in k.split("|")}
    for n in s["nouvelles"]:
        n["recues"].pop(o, None)
        n["route"] = [y for y in n["route"] if o not in (y[1], y[4])]
        if o in (n.get("auteur"), n.get("cible")):
            n["dementi"] = True
    for a in s["astres"].values():
        a["auteur"] = None if a["auteur"] == o else a["auteur"]
    for id_, p in s["ames"].items():
        if p["rival"] == o:
            p["rival"] = None
        if p["org"] == o:
            p["org"] = repreneur
            if p["renom"] > 50:
                _changer_de_maison(s, r, id_)
    B.fait(s, m, "fin", x.lieu, f"{x.nom} {raison}", institution=o, repreneur=repreneur,
           fondation=maison.get("fondation"))


def mois_des_organismes(s, m, r):
    if m["mois"] % 3 == 0:
        A.evoluer(s, m, r)
    for o in list(s["orgs"]):
        if o not in s["orgs"]:
            continue
        e = s["orgs"][o]
        if e["dirigeant"] not in s["ames"]:
            succeder(s, m, r, o)
        if r.random() < 0.09:
            _vouloir(s, m, r, o)
    for h, y in s["habitats"].items():
        if y["autonomie"] >= 100:
            independance(s, m, r, h)
    if len(s["ames"]) < 1.4 * len(s["orgs"]) and r.random() < 0.4:
        A.naitre(s, m["mois"], r.choice(list(s["orgs"])), r, age=r.randint(28, 45))


def _vouloir(s, m, r, o):
    e, x = s["orgs"][o], org(s, o)
    w = e["volonte"]
    if w == "survivre":
        siens = [i for i, y in s["infras"].items() if y["proprio"] == o and y["type"] != "reserve"]
        acheteurs = [b for b in s["orgs"] if b != o and org(s, b).genre in ("corporation", "etat", "banque", "cite", "onu", "syndicat", "ong") and s["orgs"][b]["caisse"] > 45 and s["ententes"][A.cle(o, b)] > -30]
        if siens and acheteurs:
            b = max(r.sample(acheteurs, min(4, len(acheteurs))), key=lambda b: s["ententes"][A.cle(o, b)])
            i = s["infras"][r.choice(siens)]
            i["proprio"] = b
            if i["taille"] > 1:
                c = B.generer(s["graine"])[i["corps"]]
                B.fait(s, m, "rachat", c.region, f"{org(s, b).nom} {A.verbe(s, b, 'rachète', 'rachètent')} {a_(org(s, o))} une installation qui valait bien plus ({B.nommer(i)}, {B.lieu(c)})", qui=b, corps=c.id)
            e["caisse"] += 18
            s["orgs"][b]["caisse"] -= 18
        elif e["caisse"] < 3 and not intouchable(s, o) and r.random() < 0.35:
            dissoudre(s, m, r, o, raison=A.verbe(s, o, "ne peut plus payer et disparaît", "ne peuvent plus payer et disparaissent"))
        else:
            e["influence"] = max(3, e["influence"] - 1)
    elif w in ("grandir", "servir sa cause"):
        if x.genre in ("laboratoire", "corporation", "etat", "onu", "cite") and r.random() < 0.3:
            B.prospecter(s, m, r, o)
        elif x.genre != "media" and (x.genre != "reseau" or r.random() < 0.6):
            B.projeter(s, m, r, o, elan=6 if w == "grandir" else 0)
        else:
            e["influence"] = min(95, e["influence"] + 0.5)
    elif w == "se faire pardonner":
        e["caisse"], e["opinion"], e["franchise"] = max(0, e["caisse"] - 6), min(100, e["opinion"] + 7), min(95, e["franchise"] + 2)
        for h in s["habitats"].values():
            if h["proprio"] == o:
                h["etat"] = min(100, h["etat"] + 4)
    elif w == "se rassembler":
        _se_rassembler(s, m, r, o)
    elif w == "dominer":
        _dominer(s, m, r, o)


def _se_rassembler(s, m, r, o):
    """On change de tête, on se sépare, ou l'on se reparle."""
    e, chef = s["orgs"][o], s["ames"][s["orgs"][o]["dirigeant"]]
    membres = [q for q, y in s["ames"].items() if y["org"] == o and q != e["dirigeant"]]
    if A.accord(e["culture"], chef["valeurs"]) < 0 and membres and r.random() < 0.5:
        _renverser(s, m, r, o, max(membres, key=lambda q: A.accord(s["ames"][q]["valeurs"], e["culture"])))
    elif e["cohesion"] < 44 and membres and org(s, o).genre not in ("etat", "onu") and r.random() < 0.3:
        sur_place = [q for q in membres if s["ames"][q]["lieu"] == org(s, o).lieu and s["ames"][q]["fortune"] > 0]
        if not sur_place:
            return
        q = min(sur_place, key=lambda q: A.accord(s["ames"][q]["valeurs"], e["culture"]))
        x, p = org(s, o), s["ames"][q]
        # La dissidence engage ses propres fonds, sans saisir la caisse de la maison.
        apport = min(CAPITAL, p["fortune"])
        p["fortune"] = round(p["fortune"] - apport, 2)
        neuf = naissance(s, m, r, x.genre, x.lieu, _camp(p["valeurs"]), p["valeurs"], q, None, o, capital=apport)
        e["influence"] *= 0.8
        e["cohesion"] = 55
        A.vivre(p, m["mois"], f"a quitté {x.nom}", liberte=8)
        texte = f"{x.nom} se {A.verbe(s, o, 'déchire', 'déchirent')}. {p['nom']} fonde {org(s, neuf).nom}"
        acte_fondateur(s, m, neuf, "scission", texte, origine=o)
    else:
        e["cohesion"] = min(100, e["cohesion"] + 12)
        e["caisse"] = max(0, e["caisse"] - 3)


def _dominer(s, m, r, o):
    """Racheter un plus faible, ou saisir ce qui est à portée de main."""
    e, x = s["orgs"][o], org(s, o)
    voisins = [b for b in au(s, x.lieu) if b != o]
    if x.genre in ("corporation", "banque", "media", "reseau"):
        proies = [b for b in voisins if org(s, b).genre == x.genre and s["orgs"][b]["caisse"] < 25 and s["orgs"][b]["influence"] < e["influence"] and not intouchable(s, b)]
        if proies and e["caisse"] > 40 and r.random() < 0.4:
            b = min(proies, key=lambda b: s["orgs"][b]["caisse"])
            e["caisse"] -= 30
            e["influence"] = min(95, e["influence"] + 5)
            e["cohesion"] -= 8
            dissoudre(s, m, r, b, o, f"{A.verbe(s, b, 'est absorbé', 'sont absorbés')} par {x.nom}")
            return
    elif x.genre in ("etat", "parti", "cite") and o in s["pouvoir"].values():
        corps = B.generer(s["graine"])
        biens = [i for i in s["infras"].values() if i["type"] != "reserve" and corps[i["corps"]].region == x.lieu and B.maison(s, i["proprio"]) != o and s["ententes"][A.cle(o, B.maison(s, i["proprio"]))] < -15]
        if biens and r.random() < 0.35:
            i = r.choice(biens)
            a = i["proprio"]
            b = B.maison(s, a)
            B.fait(s, m, "saisie", x.lieu, f"{x.nom} {A.verbe(s, o, 'saisit', 'saisissent')} une installation {B.de_qui(s, a)} ({B.nommer(i)}, {B.lieu(corps[i['corps']])})")
            i["proprio"] = o
            _ajuster(s, o, b, -25)
            if a in s["ames"]:
                s["ames"][a]["rival"] = o
                A.vivre(s["ames"][a], m["mois"], f"s'est fait saisir une installation par {x.nom}", liberte=15, partage=-8)
            fa, fb = FACTION.get(x.lieu), FACTION.get(org(s, b).lieu)
            if fa and fb and fa != fb:
                H.modifier(m, H.paire(fa, fb), 6, m["faits"][-1]["id"])
            return
    e["influence"] = min(95, e["influence"] + 0.8)


def independance(s, m, r, h):
    """Un habitat trop loin et trop différent de son propriétaire décide de se gouverner."""
    y = s["habitats"][h]
    if y["autonomie"] < 100 or y.get("secret") or y["population"] <= 0 or y["etat"] <= 0:
        return
    ancien, l = B.maison(s, y["proprio"]), y["region"]
    if org(s, ancien).genre == "cite":
        return
    # La commune reprend l'habitat en l'état. Le changement de souveraineté
    # ne lui fait pas cadeau de la trésorerie de son ancien propriétaire.
    o = naissance(s, m, r, "cite", l, _camp(y["valeurs"]), y["valeurs"], None,
                  f"la Commune {de_ville(y['nom'])}", ancien, capital=0.0)
    precedent = y["proprio"]
    convention = y.get("convention_ecole")
    valide = convention is not None and AP.ouverte(s, y, H.fait(m, convention))
    y["proprio"], y["autonomie"], y["origine"]["statut"] = o, 0.0, "rebelle"
    s["orgs"][o]["influence"] = 20 + min(30, y["population"] ** 0.5)
    texte = f"{y['nom']} ne reconnaît plus l'autorité {de(org(s, ancien))} et se gouverne seule"
    n = acte_fondateur(s, m, o, "independance", texte, habitat=h, corps=y["corps"], origine=ancien,
                       ancien_proprietaire=precedent, population=y["population"])
    if convention is not None:
        AP.retirer(s, m, y, cause=n["id"] if valide else None)
    fa, fb = FACTION.get(l), FACTION.get(org(s, ancien).lieu)
    if fa and fb and fa != fb:
        H.modifier(m, H.paire(fa, fb), 7, n["id"])
    elif fa:
        H.modifier(m, f"{fa}.soutien", -4, n["id"])


def avancer(s, m, r, monde):
    """Un mois : les volontés, puis les chantiers, puis la vie des lieux."""
    for e in s["orgs"].values():
        e["caisse"] = round(max(0, min(100, e["caisse"] + 0.55 - 0.012 * e["caisse"])), 2)
    if monde:
        recherches(s, m, r, monde)
    mois_des_personnes(s, m, r, monde)
    mois_des_organismes(s, m, r)
    B.achever(s, m, r)
    B.germer(s, m, r)
    B.confier(s, m)
    B.exploiter(s, m, r)
    B.habiter(s, m, r)
    B.veiller(s, m, r)
    B.bilan(s)


