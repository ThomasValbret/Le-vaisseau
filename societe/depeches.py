"""Les dépêches de premier ordre : ce que l'on ne confie ni aux ondes, ni aux machines.

Un traité, un ordre militaire, une peine ou un décès n'ont de valeur officielle que portés et dits par un humain.
La dépêche peut mentir : le garant répond de ce qui a été scellé, pas de ce qui est vrai. Et l'on sait en général
ce qu'il transporte avant qu'il n'arrive. Ceux que cela gêne ont donc le temps de s'organiser.

chantier/ écrit le voyage. Ici on fait naître les dépêches, on dit qui s'y oppose, et ce que change leur arrivée.
"""

from random import Random

from chantier import histoire as H
from technologies.catalogue import TECHNOS

from . import ames as A
from . import habitats as B
from . import ondes as O
from .catalogue import BESOINS, FACTION, LIEUX, OU, a as a_, au, de, org

FAMILLES = {"diplomatie": "Diplomatie", "marche": "Marché protégé", "armee": "Ordre militaire", "technologie": "Technique réglementée", "etat_civil": "État civil", "justice": "Décision de justice"}
MOYENS = {"pression": "faire pression sur ceux qui la portent", "corruption": "acheter quelqu'un à bord", "faux_ordre": "envoyer un faux ordre", "substitution": "remplacer le pli",
          "piratage": "s'introduire dans les systèmes du bord", "interception": "arrêter le vaisseau"}
PAR_PORT = 4       # dépêches qui attendent au plus dans un port
PATIENCE = 4       # mois avant qu'un autre vaisseau garant ne l'emporte
OUBLI = 60         # mois pendant lesquels un pli faux ou changé peut encore se découvrir


def _tete(s, lieu):
    f = FACTION.get(lieu)
    return s["pouvoir"][f] if f else max(au(s, lieu), key=lambda o: s["orgs"][o]["influence"])


def _entente(s, x, y):
    return 100 if x == y else s["ententes"].get(H.paire(x, y), 0)


def _verbe(s, a, un, plusieurs):
    return A.verbe(s, a, un, plusieurs) if a in s["orgs"] else un


def _vivant(s, a):
    return a in s["orgs"] or a in s["ames"]


# --- Naissance ---------------------------------------------------------------------------
def _sceller(s, m, r, famille, objet, emetteur, destinataire, vise=None, enjeu=40, fait=None, habitat=None, vrai=None, **effet):
    """Un pli de plus. Un émetteur peu franc scelle parfois ce qu'il sait faux."""
    de_, vers = org(s, emetteur).lieu, org(s, destinataire).lieu
    if de_ == vers or vers not in FACTION or sum(d["de"] == de_ and d["etat"] == "attend" for d in s["depeches"].values()) >= PAR_PORT:
        return None
    if any(d["objet"] == objet for d in s["depeches"].values()):
        return None
    id_ = f"d{s['naissances']}"
    s["naissances"] += 1
    if vrai is None:
        vrai = r.random() * 100 < 70 + 0.3 * s["orgs"][emetteur]["franchise"]
    s["depeches"][id_] = {"id": id_, "famille": famille, "objet": H.maj(objet), "de": de_, "vers": vers, "habitat": habitat, "emetteur": emetteur, "destinataire": destinataire, "vise": vise, "vrai": vrai,
                          "enjeu": round(A.borne(enjeu + r.gauss(0, 6), 10, 100)), "connue": r.randint(15, 60), "ne": m["mois"], "limite": m["mois"] + r.randint(6, 10), "fait": fait, "etat": "attend", "effet": effet}
    return id_


def _diplomatie(s, m, r, lieu=None):
    f = FACTION.get(lieu) or r.choice(list(H.LIEU))
    g = r.choice([x for x in H.LIEU if x != f])
    x, y = s["pouvoir"][f], s["pouvoir"][g]
    h = m["hostilite"][H.paire(f, g)]
    if h > 55:
        return _sceller(s, m, r, "diplomatie", r.choice((f"une offre de trêve {de(org(s, x))} {a_(org(s, y))}", f"une demande de rencontre secrète {de(org(s, x))} {a_(org(s, y))}")), x, y, enjeu=45 + h / 2, hostilite=-12)
    if h > 35 and r.random() < 0.5:
        return _sceller(s, m, r, "diplomatie", f"le rappel de l'ambassade {de(org(s, x))} auprès {de(org(s, y))}", x, y, enjeu=50, hostilite=9)
    return _sceller(s, m, r, "diplomatie", r.choice((f"un projet de traité {de(org(s, x))} {a_(org(s, y))}", f"la reconnaissance, par {org(s, x).nom}, des lois votées {OU[org(s, y).lieu]}")), x, y, enjeu=45, hostilite=-7)


def _reconnaissance(s, m, r):
    cites = [o for o in s["orgs"] if org(s, o).genre == "cite" and s["orgs"][o].get("reconnue") is None]
    if not cites:
        return None
    o = r.choice(cites)
    par = s["pouvoir"][r.choice([f for f, x in s["pouvoir"].items() if org(s, x).lieu != org(s, o).lieu])]
    ancien = next((h["fondateur"] for h in s["habitats"].values() if h["proprio"] == o), None)
    opposant = next((x for x in s["orgs"] if org(s, x).nom == ancien), None)
    return _sceller(s, m, r, "diplomatie", f"la reconnaissance officielle {de(org(s, o))} par {org(s, par).nom}", par, o, opposant, 60, reconnait=o)


def _marche(s, m, r, lieu=None):
    ressource, lieu = r.choice([(k, l) for k, b in BESOINS.items() for l in b if lieu in (None, l)])
    acheteur, siens = _tete(s, lieu), [x.split("@")[0] for x in s["vendeurs"][ressource] if x.split("@")[1] != lieu]
    siens = [o for o in siens if o in s["orgs"] and org(s, o).lieu not in (lieu, "Confins")]
    if not siens:
        return None
    vendeur, manque = r.choice(siens), 100 - s["stocks"][lieu].get(ressource, 60)
    autres = [o for o in siens if o != vendeur]
    return _sceller(s, m, r, "marche", f"un ordre d'achat protégé {de(org(s, acheteur))} {a_(org(s, vendeur))} : {r.randint(2, 40)} kilotonnes, {ressource}, à prix secret", acheteur, vendeur, r.choice(autres) if autres else None, 30 + 0.6 * manque, stock=[lieu, ressource])


def _armee(s, m, r):
    f, g = r.sample(list(H.LIEU), 2)
    h = m["hostilite"][H.paire(f, g)]
    x = s["pouvoir"][f]
    loin = [o for l in LIEUX if l != org(s, x).lieu for o in au(s, l) if org(s, o).genre in ("etat", "onu", "parti") and _entente(s, x, o) > 0]
    if not loin:
        return None
    y, repli = r.choice(loin), h < 60 or r.random() < 0.4
    quoi = f"l'ordre de repli des patrouilles tournées vers {H.LE[g]}" if repli else f"l'ordre de mettre en alerte les vaisseaux tournés vers {H.LE[g]}"
    return _sceller(s, m, r, "armee", f"{quoi}, signé par {org(s, x).nom}", x, y, s["pouvoir"][g], 50 + h / 2, tension=[f, g, -10 if repli else 10])


def _technologie(s, m, r):
    """Une technique que l'on ne laisse pas passer par les ondes, parce qu'un camp la craint."""
    libres = [(t, o) for t, connus in s["savoirs"].items() if TECHNOS[t].palier >= 2 and not TECHNOS[t].generique for o, k in connus.items() if k >= 90 and o in s["orgs"]]
    if not libres:
        return None
    t, o = r.choice(sorted(libres))
    ailleurs = [x for l in LIEUX if l != org(s, o).lieu for x in au(s, l) if org(s, x).genre in ("laboratoire", "corporation", "etat", "onu") and s["savoirs"][t].get(x, 0) < 50 and _entente(s, o, x) > -10]
    if not ailleurs:
        return None
    peurs = TECHNOS[t].camps()
    return _sceller(s, m, r, "technologie", f"les plans complets de « {TECHNOS[t].nom} »", o, r.choice(ailleurs), None, 35 + 8 * TECHNOS[t].palier - 4 * min([0, *peurs.values()]), techno=t)


def _etat_civil(s, m, r, lieu=None):
    recents = [n for n in m["faits"][-80:] if n["type"] == "catastrophe" and m["mois"] - n["mois"] < 8 and n.get("ou") in LIEUX and n.get("qui") in s["orgs"] and lieu in (None, n["ou"])]
    if recents and r.random() < 0.6:
        n = r.choice(recents)
        temoin = max(au(s, n["ou"]), key=lambda o: s["orgs"][o]["franchise"])
        ailleurs = r.choice([l for l in FACTION if l != n["ou"]])
        proche = max(au(s, ailleurs), key=lambda o: s["orgs"][o]["culture"]["vie"])
        return _sceller(s, m, r, "etat_civil", f"la liste nominative des morts {OU[n['ou']]} en {H.date(n['mois'])}, {n['morts']} noms", temoin, proche, n["qui"], 40 + min(45, n["morts"] / 12), n["id"], opinion=[n["qui"], -8])
    lieux = [(k, h) for k, h in s["habitats"].items() if h["region"] != "Terre" and not h.get("secret") and lieu in (None, h["region"])]
    if not lieux:
        return None
    h_id, h = r.choice(lieux)
    ici, la = _tete(s, h["region"]), s["pouvoir"]["ONU"]
    nes, morts, nom = max(1, round(h["population"] * r.uniform(8, 14))), max(1, round(h["population"] * r.uniform(5, 12) * (1.6 - h["sante"] / 100))), h["nom"]
    if h["valeurs"]["corps"] > 25 and r.random() < 0.6:
        return _sceller(s, m, r, "etat_civil", f"{r.randint(3, 90)} changements d'état civil venus de {nom} : des corps modifiés demandent à garder leur nom", ici, la, None, 45, corps=2)
    chiffres = f"{nes:_} naissances et {morts:_} décès".replace("_", " ")
    return _sceller(s, m, r, "etat_civil", f"le registre de {nom} : {chiffres} à inscrire", ici, la, h["proprio"] if h["sante"] < 50 else None, 25 + (100 - h["sante"]) / 2, sante=h_id)


def _justice(s, m, r):
    """On juge ceux dont les actes ont été sus. Les juges, eux aussi, ont un camp."""
    fautes = [n for n in m["faits"][-120:] if n["type"] in ("catastrophe", "ecart", "devoile", "dementi", "essaim", "piratage", "detournement") and m["mois"] - n["mois"] < 18 and n.get("qui") in s["orgs"] and not n.get("juge")]
    if not fautes:
        return None
    n = r.choice(fautes)
    o = n["qui"]
    chef, f = s["orgs"][o]["dirigeant"], s["pouvoir"]["ONU"]
    juge = f if org(s, f).lieu != org(s, o).lieu else r.choice([x for g, x in s["pouvoir"].items() if org(s, x).lieu != org(s, o).lieu])
    if n["type"] == "catastrophe" and n.get("morts", 0) > 80 and chef in s["ames"] and r.random() < 0.6:
        d = _sceller(s, m, r, "justice", f"la condamnation de {s['ames'][chef]['nom']} à {r.randint(4, 25)} ans de prison, pour {n['morts']} morts {OU[n['ou']]}", juge, _executant(s, r, o), chef, 78, n["id"], peine=chef)
    else:
        d = _sceller(s, m, r, "justice", f"une amende {de(org(s, juge))} contre {org(s, o).nom}", juge, _executant(s, r, o), o, 52, n["id"], amende=o)
    if d:
        n["juge"] = True
    return d


def _executant(s, r, o):
    """Qui applique la peine : quelqu'un du lieu, et pas le condamné."""
    voisins = [x for x in au(s, org(s, o).lieu) if x != o]
    return max(voisins, key=lambda x: s["orgs"][x]["influence"] * (org(s, x).genre in ("etat", "parti", "onu")) + r.random())


SOURCES = (_diplomatie, _diplomatie, _reconnaissance, _marche, _marche, _armee, _technologie, _etat_civil, _etat_civil, _justice, _justice)


# --- Ce que l'on peut en savoir ----------------------------------------------------------
def a_porter(s, m, lieu):
    """Les dépêches qui attendent un garant dans ce port, de la plus lourde à la plus légère."""
    return sorted((d for d in s["depeches"].values() if d["etat"] == "attend" and d["de"] == lieu), key=lambda d: -d["enjeu"])


def _sait(s, m, d, a, lieu):
    """Le secret tient rarement. Ceux du départ et de l'arrivée, et les réseaux, l'apprennent plus tôt."""
    genre = org(s, B.maison(s, a)).genre
    aide = 25 * (lieu in (d["de"], d["vers"])) + 30 * (genre == "reseau") + 20 * (genre == "media") + 45 * (d["vise"] in (a, B.maison(s, a)))
    return H.tirage(m["graine"], "sait", d["id"], a) % 100 < d["connue"] + aide


def _gene(s, d, a):
    """(de 0 à 100, raison) : ce que cette dépêche coûte à quelqu'un si elle arrive telle quelle."""
    o = B.maison(s, a)
    if o in (d["emetteur"], d["destinataire"]) and a != d["vise"]:
        return 0, ""
    vise, e = d["vise"], d["effet"]
    v, x = (s["ames"][a]["valeurs"] if a in s["ames"] else s["orgs"][a]["culture"]), org(s, o)
    if vise and a == vise:
        return 95, {"justice": "c'est sa condamnation", "marche": "le marché lui échappe", "etat_civil": "ces noms l'accusent", "armee": "cet ordre vise les siens", "diplomatie": "cette ville lui appartenait"}.get(d["famille"], "son nom y figure")
    if vise and o == B.maison(s, vise) and vise in s["orgs"] | s["ames"]:
        return 62, f"par loyauté envers {B.nom_de(s, vise)}"
    notes = []
    if vise in s["orgs"] and _entente(s, o, vise) > 50:
        notes.append((0.65 * _entente(s, o, vise), f"par amitié pour {org(s, vise).nom}"))
    paix = e.get("hostilite", 0) or (e["tension"][2] if "tension" in e else 0)
    concerne = x.lieu in (d["de"], d["vers"]) and min(_entente(s, o, d["emetteur"]), _entente(s, o, d["destinataire"])) < 0
    if paix < 0 and concerne and x.genre in ("corporation", "reseau", "etat", "parti") and s["orgs"][o]["volonte"] == "dominer":
        notes.append((48 - v["vie"] / 4, "la paix ruinerait ses plans"))
    if paix > 0 and v["vie"] > 25 and x.lieu in (d["de"], d["vers"]):
        notes.append((25 + v["vie"] / 2, "pour éviter que des gens meurent"))
    if "techno" in e:
        avis = TECHNOS[e["techno"]].camps().get(x.camp, 0)
        if avis < 0:
            notes.append((min(85, 30 - 9 * avis), "cette technique lui fait peur"))
        elif s["savoirs"].get(e["techno"], {}).get(o, 0) >= 60 and x.genre == "corporation":
            notes.append((58, "d'autres sauraient le faire aussi"))
    if "corps" in e and v["corps"] < -25:
        notes.append((25 - v["corps"] / 2, "ces corps ne sont plus humains à ses yeux"))
    if "reconnait" in e and x.camp in ("Fédéralistes", "Sécuritaires"):
        notes.append((40, "d'autres villes voudraient suivre"))
    if _entente(s, o, d["emetteur"]) < -60:
        notes.append((-0.55 * _entente(s, o, d["emetteur"]), f"par haine {de(org(s, d['emetteur']))}"))
    return max(notes, default=(0, ""))


def _moyens(s, a, veut):
    o = B.maison(s, a)
    x, e = org(s, o), s["orgs"][o]
    fort, riche, louche = x.genre in ("etat", "onu", "reseau") or e["influence"] > 60, B.bourse(s, a) > 35, e["franchise"] < 45
    m = ["pression"] if e["franchise"] >= 30 else []
    m += ["corruption"] if riche and e["franchise"] < 65 else []
    m += ["faux_ordre"] if louche and veut != "changer" or x.genre in ("onu", "etat") and louche else []
    m += ["substitution"] if veut == "changer" else []
    m += ["piratage"] if x.genre in ("reseau", "corporation", "laboratoire") and louche else []
    m += ["interception"] if veut == "arreter" and fort else []
    return m or ["pression"]


def opposants(s, m, id_, combien=5):
    """Ceux qui savent, que cela gêne, et ce qu'ils veulent : [{qui, nom, genre, veut, raison, force, moyens}], du plus dangereux au moins."""
    d, liste = s["depeches"][id_], []
    for a in (*s["orgs"], *(p for p, x in s["ames"].items() if x["renom"] >= 45)):
        o = B.maison(s, a)
        if o not in s["orgs"]:
            continue
        gene, raison = _gene(s, d, a)
        if gene < 38 or not _sait(s, m, d, a, org(s, o).lieu):
            continue
        e, v = s["orgs"][o], s["ames"][a]["valeurs"] if a in s["ames"] else s["orgs"][a]["culture"]
        honnete = e["franchise"] if a in s["orgs"] else A.borne(50 + v["verite"] / 2, 0, 100)
        poids = 0.6 * e["influence"] + 0.3 * e["caisse"] if a in s["orgs"] else 0.35 * s["ames"][a]["renom"] + 0.2 * min(100, s["ames"][a]["fortune"]) + 0.2 * e["influence"]
        veut = "retarder" if honnete >= 62 else "changer" if (honnete < 40 or v["vie"] > 20) and H.tirage(m["graine"], "veut", id_, a) % 3 else "arreter"
        liste.append({"qui": a, "nom": B.nom_de(s, a), "genre": "personne" if a in s["ames"] else org(s, a).genre, "veut": veut, "raison": raison, "force": round(A.borne(0.55 * gene + 0.6 * poids - 8, 5, 100)), "moyens": _moyens(s, a, veut)})
    maisons, garde = set(), []
    for x in sorted(liste, key=lambda x: (-x["force"], x["qui"])):  # une maison n'agit qu'une fois
        if B.maison(s, x["qui"]) not in maisons:
            maisons.add(B.maison(s, x["qui"]))
            garde.append(x)
    return garde[:combien]


# --- Le voyage et l'arrivée --------------------------------------------------------------
def confier(s, m, id_):
    """La Parole l'emporte. Rend la dépêche."""
    d = s["depeches"][id_]
    d["etat"], d["connue"] = "en_route", min(100, d["connue"] + 10)
    return d


def rendre(s, m, id_):
    """Le vaisseau renonce : elle attend de nouveau."""
    s["depeches"][id_]["etat"] = "attend"


def livrer(s, m, id_, issue, par=None):
    """issue : exacte, changee, perdue ou doute (le garant lit le vrai texte, et dit en public qu'il n'y croit pas).
    par : l'opposant qui l'a emporté ; sans lui, c'est le garant qui a changé les mots."""
    d = s["depeches"].pop(id_)
    d["etat"] = "perdue" if issue == "perdue" else "livree"
    phrase = _arriver(s, m, d, issue, par)
    if issue == "changee" and par is None:  # la parole du garant est en jeu, comme pour toute autre parole
        H.ajouter(m, "mensonge", H.PAROLE, FACTION.get(d["vers"], "ONU"), secret=True, texte=f"La Parole change les mots d'une dépêche {OU[d['vers']]}")
    return phrase


def _arriver(s, m, d, issue, par=None, discret=False):
    e, x, y = d["effet"], d["emetteur"], d["destinataire"]
    objet = d["objet"][0].lower() + d["objet"][1:]
    if issue == "perdue":
        if not discret:
            _dire(s, m, d, f"{objet} {_accorder(objet)} jamais {OU[d['vers']]}", "depeche_perdue")
        if par in s["orgs"]:
            s["orgs"][par]["influence"] = min(95, s["orgs"][par]["influence"] + 1)
        return f"La dépêche est perdue. {H.maj(OU[d['vers']])}, on fera comme si elle n'avait jamais existé."
    if issue == "doute" and not d["vrai"]:
        _demasquer(s, m, x, d["vers"], f"un garant doute en public, et l'on vérifie : {B.nom_de(s, x)} {_verbe(s, x, 'avait', 'avaient')} scellé un mensonge, {objet}", 12)
        return f"On a vérifié. Vous aviez raison de douter : {objet}, c'était faux."
    sens = {"exacte": 1, "doute": 0.4, "changee": -0.6}[issue]  # changée, elle dit presque le contraire
    if discret:
        sens *= 0.4  # un pli de routine, que personne n'a remarqué
    if issue == "doute" and x in s["orgs"]:
        s["orgs"][x]["opinion"] = max(0, s["orgs"][x]["opinion"] - 5)
        _dire(s, m, d, f"un garant remet {OU[d['vers']]} {objet}, et dit ne pas y croire", "depeche")
    n = None if discret or issue == "doute" else _dire(s, m, d, f"un garant remet {OU[d['vers']]} {objet}", "depeche")
    cause = n and n["id"]
    fx, fy = FACTION.get(d["de"]), FACTION.get(d["vers"])
    if "hostilite" in e and fx and fy and fx != fy:
        H.modifier(m, H.paire(fx, fy), round(e["hostilite"] * sens), cause)
    if "tension" in e:
        f, g, k = e["tension"]
        H.modifier(m, H.paire(f, g), round(k * sens), cause)
    if "stock" in e:
        lieu, quoi = e["stock"]
        s["stocks"][lieu][quoi] = min(100, max(0, s["stocks"][lieu][quoi] + 18 * sens))
        if y in s["orgs"]:
            B.bourse(s, y, 6 * sens)
    if "techno" in e and y in s["orgs"] and e["techno"] in s["savoirs"]:
        connus = s["savoirs"][e["techno"]]
        connus[y] = max(connus.get(y, 0), 100 if sens > 0 and d["vrai"] else 15)
    if "opinion" in e and e["opinion"][0] in s["orgs"]:
        o, k = e["opinion"]
        s["orgs"][o]["opinion"] = A.borne(s["orgs"][o]["opinion"] + k * sens, 0, 100)
    if "corps" in e and sens > 0 and y in s["orgs"]:
        s["orgs"][y]["culture"]["corps"] = A.borne(s["orgs"][y]["culture"]["corps"] + e["corps"])
    if "sante" in e and e["sante"] in s["habitats"] and sens > 0 and d["vrai"]:  # enfin comptés, les gens de là-bas obtiennent de l'aide
        h = s["habitats"][e["sante"]]
        h["etat"] = min(100, h["etat"] + 5)
    if "reconnait" in e and e["reconnait"] in s["orgs"] and sens > 0:
        s["orgs"][e["reconnait"]]["reconnue"] = m["mois"]
        s["orgs"][e["reconnait"]]["influence"] += 6
    if "amende" in e and e["amende"] in s["orgs"] and sens > 0:
        o = e["amende"]
        B.bourse(s, o, -18)
        s["orgs"][o]["opinion"] = max(0, s["orgs"][o]["opinion"] - 4)
        if o != x and x in s["orgs"]:
            s["ententes"][H.paire(o, x)] = max(-100, _entente(s, o, x) - 12)
    if "peine" in e and e["peine"] in s["ames"] and sens > 0:
        _emprisonner(s, m, e["peine"], x)
    if issue == "changee" or not d["vrai"]:
        s["scelles"].append([m["mois"], {k: d[k] for k in ("objet", "de", "vers", "emetteur", "vise", "enjeu")}, par if issue == "changee" else x, issue == "changee"])
    if issue == "doute":
        return f"{d['objet']} : on a vérifié, et c'était vrai. Votre doute a sali {B.nom_de(s, x)} pour rien."
    return f"{d['objet']} : la dépêche est remise{'' if issue == 'exacte' else ', mais ce ne sont plus les mêmes mots'}."


def _accorder(objet):
    return "n'arrivent" if objet.startswith("les ") or objet[0].isdigit() else "n'arrive"


def _dire(s, m, d, texte, type_):
    return B.fait(s, m, type_, d["vers"], texte, [d["fait"]] if d["fait"] is not None else [], garanti=type_ == "depeche")


def _demasquer(s, m, o, lieu, texte, cout):
    if o in s["orgs"]:
        e = s["orgs"][o]
        e["franchise"], e["opinion"] = max(5, e["franchise"] - cout), max(0, e["opinion"] - cout * 0.75)
        B.fait(s, m, "faux_pli", lieu, texte, qui=o)


def _emprisonner(s, m, p, juge):
    from .volontes import succeder
    x, o = s["ames"][p], s["ames"][p]["org"]
    x["renom"], x["rival"] = max(5, x["renom"] - 30), juge if juge in s["orgs"] else None
    A.vivre(x, m["mois"], "a entendu sa condamnation, dite par un garant", liberte=12, verite=-6)
    if o in s["orgs"] and s["orgs"][o]["dirigeant"] == p:
        s["orgs"][o]["dirigeant"] = None
        x["org"], garde = None, o
        succeder(s, m, Random(f"peine|{s['graine']}|{p}|{m['mois']}"), o)
        x["org"] = garde


def _remplir(s, m, r):
    """Il y a toujours quelque chose à dire en personne, dans chaque port."""
    for lieu in FACTION:
        for _ in range(12):
            if a_porter(s, m, lieu):
                break
            r.choice((_diplomatie, _marche, _etat_civil))(s, m, r, lieu)


# --- Un mois -----------------------------------------------------------------------------
def avancer(s, m, r):
    """De nouveaux plis, ceux que d'autres garants emportent, et ceux dont on découvre qu'ils mentaient."""
    for _ in range(3):
        r.choice(SOURCES)(s, m, r)
    for id_, d in list(s["depeches"].items()):
        d["connue"] = min(100, d["connue"] + O.fuiter(s, d, r))
        if d["etat"] != "attend":
            continue
        if not (d["emetteur"] in s["orgs"] and d["destinataire"] in s["orgs"]) or d["vise"] and not _vivant(s, d["vise"]):
            del s["depeches"][id_]
        elif m["mois"] - d["ne"] >= PATIENCE:
            contre = opposants(s, m, id_, 1)
            force, h = (contre[0]["force"] if contre else 0), r.random()
            issue = "exacte" if not contre or contre[0]["veut"] == "retarder" or h > force / 800 else "changee" if contre[0]["veut"] == "changer" else "perdue"
            del s["depeches"][id_]
            _arriver(s, m, d, issue, contre[0]["qui"] if contre else None, discret=issue != "perdue" and d["enjeu"] < 78)
    restent = []
    for quand, d, auteur, changee in s["scelles"]:
        if m["mois"] - quand > OUBLI or not _vivant(s, auteur):
            continue
        if m["mois"] - quand >= 3 and r.random() < 0.001 + 0.00007 * d["enjeu"]:
            o = B.maison(s, auteur)
            if o in s["orgs"]:
                objet = d["objet"][0].lower() + d["objet"][1:]
                _demasquer(s, m, o, d["vers"], f"on découvre {O.que(B.nom_de(s, auteur))} {_verbe(s, auteur, 'avait', 'avaient')} {'fait changer' if changee else 'scellé un mensonge'} : {objet}", 8)
                if d["emetteur"] in s["orgs"] and d["emetteur"] != o:
                    s["ententes"][H.paire(o, d["emetteur"])] = max(-100, _entente(s, o, d["emetteur"]) - 25)
            continue
        restent.append([quand, d, auteur, changee])
    s["scelles"] = restent
    _remplir(s, m, r)

