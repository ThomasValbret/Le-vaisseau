"""Une histoire qui se crée seule : des états, des règles, et des faits qui gardent leurs causes.

Chaque mois, les factions regardent leur situation et agissent. Tout fait modifie
le monde et note les faits qui l'ont rendu possible. Les missions naissent de ces
faits ; les choix du capitaine deviennent des faits à leur tour.

Le monde est un simple dictionnaire, sauvegardé tel quel.
"""

from hashlib import sha256

from technologies.calendrier import MOIS_DE_DEPART, ORIGINE, mois as rang

LIEU = {"ONU": "Terre", "Lune": "Lune", "Vénus": "Vénus", "Mars": "Mars", "Ceinture": "Ceinture"}
LE = {"ONU": "l'ONU", "Lune": "la Lune", "Vénus": "Vénus", "Mars": "Mars", "Ceinture": "la Ceinture"}
DE = {"ONU": "de l'ONU", "Lune": "de la Lune", "Vénus": "de Vénus", "Mars": "de Mars", "Ceinture": "de la Ceinture"}
A = {"ONU": "à l'ONU", "Lune": "à la Lune", "Vénus": "à Vénus", "Mars": "à Mars", "Ceinture": "à la Ceinture"}
SUR = {"ONU": "sur Terre", "Lune": "sur la Lune", "Vénus": "sur Vénus", "Mars": "sur Mars", "Ceinture": "dans la Ceinture"}
# faction : (ce qui lui manque, qui le lui vend, avec « de »)
BESOINS = {"ONU": ("métaux", "Ceinture", "de métaux"), "Lune": ("eau", "Ceinture", "d'eau"), "Vénus": ("pièces", "Mars", "de pièces"), "Mars": ("azote", "Vénus", "d'azote"), "Ceinture": ("vivres", "ONU", "de vivres")}
CHEFS = ("Adler", "Bose", "Castel", "Dumitru", "Eze", "Falk", "Guerra", "Holm", "Imani", "Jourdan", "Kovac", "Lindqvist", "Mbeki", "Nakano",
         "Ortega", "Pereira", "Qureshi", "Rossi", "Sato", "Tran", "Ulrich", "Vance", "Wolff", "Yilmaz", "Zeman")
INCIDENT = rang(2151)  # le mois de l'Incident de Pallas
MOIS = 30
PAROLE = "Parole"
OUBLI = 60       # en mois : au-delà, un fait n'explique plus une situation


def tirage(*cles):
    return int.from_bytes(sha256("|".join(map(str, cles)).encode()).digest()[:6], "big")


def paire(a, b):
    return "|".join(sorted((a, b)))


def annee(mois):
    return ORIGINE + int(mois // 12)


def date(mois):
    noms = ("janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre")
    return f"{noms[mois % 12]} {annee(mois)}"


def nouveau(graine, *, jusqu_a=MOIS_DE_DEPART):
    """Depuis 2145. Le réseau peut prendre le relais après Pallas, sur ce même monde."""
    if not INCIDENT <= jusqu_a <= MOIS_DE_DEPART:
        raise ValueError("Le relais doit se faire entre Pallas et le départ.")
    m = {"graine": str(graine), "mois": 0, "faits": [], "sources": {}, "embargos": {}, "echos": [], "factions": {}}
    for f in LIEU:
        n = tirage(graine, "faction", f)
        m["factions"][f] = {"chef": CHEFS[n % len(CHEFS)], "soutien": 45 + n // 100 % 30, "credit": 50 + n // 10**4 % 30, "reserve": 35 + n // 10**6 % 35}
    noms = list(LIEU)
    m["rancunes"] = {paire(a, b): 20 + tirage(graine, "paire", a, b) % 36 for i, a in enumerate(noms) for b in noms[i + 1:]}  # l'hostilité de fond
    m["hostilite"] = dict(m["rancunes"])
    while m["mois"] < jusqu_a:
        avancer(m)
        if m["mois"] == INCIDENT:  # le seul fait imposé ; son auteur et ses causes ne le sont pas
            auteur = max((f for f in LIEU if f != "Ceinture"), key=lambda f: (m["hostilite"][paire(f, "Ceinture")], tirage(graine, "auteur", f)))
            agir(m, "faux_message", auteur, "Ceinture", [paire(auteur, "Ceinture")], morts=1312, lieu="Pallas")
    return m


def fait(m, i):
    return m["faits"][i]


# --- L'époque : ce que les technologies changent au monde -----------------------------------
def _douce(v, plafond):
    """Un cumul qui grandit toute la partie, ramené à un effet borné."""
    return plafond * v / (abs(v) + 100)


def entrer_dans_l_ere(m, effets):
    """effets : {variable de civilisation: points depuis le début de la partie}, venus de l'arbre des technologies."""
    m["ere"] = {k: round(v, 1) for k, v in effets.items() if v}


def _ere(m, **poids):
    return sum(p * m.get("ere", {}).get(k, 0) for k, p in poids.items())


def cout_de_l_ere(m):
    return 1 + _douce(_ere(m, couts=1), 0.5)


def equilibre(m, cle):
    """Niveau vers lequel tendent réserves, soutien et hostilité, selon l'époque."""
    if "|" in cle:
        separes = "ONU" in cle and ("Mars" in cle or "Ceinture" in cle)
        return min(95, max(5, round(m["rancunes"][cle] + _douce(_ere(m, conflits=2), 25) + _douce(_ere(m, autonomie=2), 20) * separes)))
    if cle == "reserve":
        return round(50 + _douce(_ere(m, prosperite=1, ressources=-2, ecologie=1), 25))
    return round(50 + _douce(_ere(m, sante=2, demographie=1, inegalites=-3, surveillance=-1), 25))


def ajouter(m, type_, f, g=None, causes=(), **plus):
    n = {"id": len(m["faits"]), "mois": m["mois"], "type": type_, "f": f, "g": g, "causes": sorted(set(causes)), **plus}
    m["faits"].append(n)
    return n


def modifier(m, cle, delta, cause=None):
    """cle : « Mars.soutien » ou « Lune|Mars » (hostilité). Une dégradation retient sa cause."""
    if "|" in cle:
        m["hostilite"][cle] = min(100, max(0, m["hostilite"][cle] + delta))
        pire = delta > 0
    else:
        f, champ = cle.split(".")
        m["factions"][f][champ] = min(100, max(0, m["factions"][f][champ] + delta))
        pire = delta < 0
    if pire and cause is not None:
        m["sources"][cle] = cause


def causes_de(m, cles):
    return [i for i in (m["sources"].get(c) for c in cles) if i is not None and m["mois"] - fait(m, i)["mois"] <= OUBLI]


# --- Les règles ----------------------------------------------------------------------
# Effets d'un acte de f envers g. « secret » : la vérité du fait n'est pas publique.
def _effets(f, g):
    h = paire(f, g) if g else None
    return {
        "accident": {f"{f}.reserve": -40},
        "penurie": {f"{f}.soutien": -14, paire(f, BESOINS[f][1]): 14} if f in BESOINS else {},  # on en veut au vendeur
        "refugies": {f"{g}.soutien": -8, h: 10},
        "secours": {f"{g}.reserve": 30, f"{g}.soutien": 6, h: -18},
        "accusation": {f"{f}.soutien": 12, h: 16, f"{g}.credit": -5},
        "embargo": {h: 6},
        "faux_message": {f"{g}.soutien": -16, f"{g}.credit": -12, **({f"{g}.reserve": -15} if g else {})},
        "revelation": {f"{f}.credit": -25, f"{f}.soutien": -14, h: 18},
        "chute": {f"{f}.credit": 10},
        "traite": {h: -35},
    }


def agir(m, type_, f, g=None, cles=(), causes=(), **plus):
    n = ajouter(m, type_, f, g, [*causes_de(m, cles), *causes], **plus)
    if type_ == "faux_message":
        n["secret"] = True
    if type_ == "chute":
        chefs = [c for c in CHEFS if c not in {x["chef"] for x in m["factions"].values()}]
        n["ancien"], m["factions"][f]["chef"] = m["factions"][f]["chef"], chefs[tirage(m["graine"], "chef", n["id"]) % len(chefs)]
        n["nouveau"] = m["factions"][f]["chef"]
        m["factions"][f]["soutien"] = 60
        for autre in LIEU:
            if autre != f:
                modifier(m, paire(f, autre), -8)
    elif type_ == "embargo":
        m["embargos"][g] = n["id"]
        m["sources"][f"{g}.reserve"] = n["id"]
    elif type_ == "traite":
        m["embargos"].pop(g, None)
    for cle, delta in _effets(f, g).get(type_, {}).items():
        if cle and "None" not in cle:
            modifier(m, cle, delta, n["id"])
    return n


def _recent(m, type_, f, mois):
    return any(n["type"] == type_ and n["f"] == f and m["mois"] - n["mois"] < mois for n in reversed(m["faits"]))


def possibles(m, f):
    """[(type, contre, situations qui l'expliquent, faits qui l'expliquent)], du plus pressant au moins pressant."""
    e, p = m["factions"][f], []
    autres = sorted((x for x in LIEU if x != f), key=lambda x: (-m["hostilite"][paire(f, x)], x))
    ennemi, ami = autres[0], autres[-1]
    haine = m["hostilite"][paire(f, ennemi)]
    if e["soutien"] < 20 and not _recent(m, "chute", f, 18):
        p.append(("chute", None, [f"{f}.soutien"], []))
    for n in m["faits"]:
        if n.get("secret") and n["f"] == f and "lieu" not in n and m["mois"] - n["mois"] >= 12 and tirage(m["graine"], "fuite", n["id"], m["mois"]) % 100 < 2:
            p.append(("revelation", n["g"], [], [n["id"]]))
    if e["reserve"] < 25 and not _recent(m, "penurie", f, 18):
        p.append(("penurie", None, [f"{f}.reserve"], []))
    if e["reserve"] < 10 and not _recent(m, "refugies", f, 24):
        p.append(("refugies", ami, [f"{f}.reserve"], []))
    for g, i in m["embargos"].items():
        if f == BESOINS[g][1] and m["mois"] - fait(m, i)["mois"] >= 5 and m["factions"][g]["reserve"] < 30:
            p.append(("traite", g, [f"{g}.reserve"], [i]))
    if haine > 74 and not _recent(m, "faux_message", f, 72):
        p.append(("faux_message", ennemi, [paire(f, ennemi)], []))
    for g, (_, vendeur, _) in BESOINS.items():
        if vendeur == f and g not in m["embargos"] and m["hostilite"][paire(f, g)] > 55 and not _recent(m, "embargo", f, 24):
            p.append(("embargo", g, [paire(f, g)], []))
    if e["soutien"] < 42 and haine > 30 and not _recent(m, "accusation", f, 18):
        p.append(("accusation", ennemi, [f"{f}.soutien", paire(f, ennemi)], []))
    for g in LIEU:
        if g != f and m["factions"][g]["reserve"] < 25 and e["reserve"] > 45 and m["hostilite"][paire(f, g)] < 40 and not _recent(m, "secours", f, 18):
            p.append(("secours", g, [f"{g}.reserve"], []))
    return p


def avancer(m):
    """Un mois. Renvoie les faits nouveaux."""
    m["mois"] += 1
    avant, g0 = len(m["faits"]), m["graine"]
    for f, e in m["factions"].items():
        hasard = tirage(g0, "mois", m["mois"], f)
        vendeur = BESOINS[f][1]
        a_sec = m["factions"][vendeur]["reserve"] < 20  # un vendeur en crise livre mal : la pénurie se propage
        if a_sec and m["sources"].get(f"{vendeur}.reserve") is not None:
            m["sources"][f"{f}.reserve"] = m["sources"][f"{vendeur}.reserve"]
        modifier(m, f"{f}.reserve", (-7 if f in m["embargos"] else (-2 if e["reserve"] > 25 else 1) if a_sec else 2 * (e["reserve"] < equilibre(m, "reserve")) - (e["reserve"] > equilibre(m, "reserve"))) + hasard % 5 - 2)
        modifier(m, f"{f}.soutien", -2 if e["reserve"] < 20 else (e["soutien"] < equilibre(m, "soutien")) - (e["soutien"] > equilibre(m, "soutien")))
        modifier(m, f"{f}.credit", (e["credit"] < 60) - (e["credit"] > 60))
        if hasard // 10 % 1000 < 12:
            agir(m, "accident", f)
        choix = possibles(m, f)
        if choix and hasard // 10**4 % 100 < 45:  # une faction hésite, puis agit
            type_, g, cles, causes = choix[0]
            plus = {"morts": 20 + hasard // 10**6 % 600} if type_ == "faux_message" else {}
            if type_ == "accusation" and hasard // 10**6 % 100 < 60:
                plus["secret"] = True  # elle sait que c'est faux
            agir(m, type_, f, g, cles, causes, **plus)
            if type_ == "revelation":
                fait(m, causes[0])["secret"] = False
                fait(m, causes[0])["su"] = True
    for h, v in m["hostilite"].items():
        modifier(m, h, (v < equilibre(m, h)) - (v > equilibre(m, h)) if m["mois"] % 2 else 0)
    for n in list(m["faits"][:avant]):  # les mensonges du capitaine peuvent aussi se savoir
        if n["type"] == "mensonge" and n["secret"] and m["mois"] - n["mois"] >= 3 and tirage(g0, "parole", n["id"], m["mois"]) % 100 < 6:
            n["secret"] = False
            ajouter(m, "decouvert", PAROLE, n["g"], [n["id"]])
    return m["faits"][avant:]


# --- Raconter --------------------------------------------------------------------------
def maj(texte):
    return texte[0].upper() + texte[1:]


def texte(m, n):
    """Ce que le bord sait du fait, et rien de plus."""
    f, g, t = n["f"], n["g"], n["type"]
    if t == "accident":
        s = f"un accident détruit des réserves {SUR[f]}"
    elif t == "penurie":
        s = f"{LE[f]} manque {BESOINS[f][2]}"
    elif t == "refugies":
        s = f"des familles quittent {LE[f]} et demandent asile {A[g]}"
    elif t == "secours":
        s = f"{LE[f]} envoie des secours {A[g]}"
    elif t == "accusation":
        s = f"{LE[f]} accuse {LE[g]} de tous ses maux" + (" ; l'accusation est fabriquée" if n.get("su") else "")
    elif t == "embargo":
        s = f"{LE[f]} cesse de vendre {A[g]} : {BESOINS[g][0]}"
    elif t == "faux_message":
        ou = f"à {n['lieu']}" if "lieu" in n else SUR[g]
        s = f"un faux ordre tue {n['morts']:_} personnes {ou} ; ".replace("_", " ") + (f"il venait {DE[f]}" if n.get("su") else "auteur inconnu")
    elif t == "revelation":
        s = f"un mensonge {DE[f]} est révélé"
    elif t == "chute":
        s = f"le gouvernement {n['ancien']} tombe {SUR[f]} ; {n['nouveau']} le remplace"
    elif t == "traite":
        s = f"{LE[f]} et {LE[g]} signent : le commerce reprend"
    elif t == "decouvert":
        s = f"{LE[g]} découvre que La Parole lui avait menti"
    else:  # paroles et mensonges du capitaine
        s = n["texte"]
    return maj(s) + "."


def cache(n):
    return bool(n.get("secret") and not n.get("su") and n["type"] == "faux_message")


def pourquoi(m, i, niveau=0, vus=None):
    """La chaîne des causes, en lignes indentées."""
    vus = set() if vus is None else vus
    n = fait(m, i)
    lignes = ["  " * niveau + ("parce que : " if niveau else "") + f"[{i}] {date(n['mois'])}. {texte(m, n)}"]
    if i in vus:
        return [lignes[0] + " (déjà cité)"]
    vus.add(i)
    if cache(n):
        return lignes + ["  " * (niveau + 1) + "cause inconnue tant que l'auteur n'est pas identifié"]
    for c in n["causes"]:
        lignes += pourquoi(m, c, niveau + 1, vus)
    return lignes


# --- Les missions nées des faits ---------------------------------------------------------
# type : (titre, ordre, ce qui attend à l'arrivée, la vérité, sa suite, le mensonge, sa suite)
# {d} la faction de destination ; {f} et {g} celles du fait ; {fait} son résumé.
RECITS = {
    "accident": ("Le bilan exact", "{fait} Les chiffres qui circulent sont inventés. Portez les vrais {a_d}.",
                 "Une foule attend. Certains ont de la famille sur la liste, d'autres espèrent un complot.",
                 "Lire le bilan, sans rien retirer", "Le silence dure. Puis quelqu'un organise une collecte.",
                 "Annoncer un bilan plus léger", "On respire. Votre second carnet, lui, garde le vrai chiffre."),
    "penurie": ("Les réserves", "{fait} Dites {a_d} combien de semaines il reste réellement.",
                "Les entrepôts sont gardés. On vous demande si l'on doit commencer à stocker.",
                "Donner le nombre de semaines", "On rationne tôt, et mal. Mais on rationne.",
                "Assurer que tout ira bien", "Les étals se vident moins vite. Pour l'instant."),
    "refugies": ("Ceux qui arrivent", "{fait} Portez {a_d} la liste de ceux qui sont en route.",
                 "Le quai est partagé entre des couvertures et des pancartes.",
                 "Dire combien ils sont et pourquoi ils partent", "Des portes s'ouvrent, d'autres se ferment. Au moins, on sait pour qui.",
                 "Diviser le nombre par deux", "Le quai se calme. Il sera trop petit dans un mois."),
    "accusation": ("L'accusation", "{fait} Faites-le entendre {a_d}, pièces du dossier à l'appui.",
                   "On écoute la charge debout. Un huissier note chacun de vos mots.",
                   "Lire l'accusation et préciser qu'elle n'est pas prouvée", "La nuance agace tout le monde. Elle évite une riposte.",
                   "Présenter l'accusation comme un fait établi", "Vous sentez la salle basculer."),
    "embargo": ("La route fermée", "{fait} Annoncez-le {a_d} avant les rumeurs.",
                "Des marchands tiennent des contrats qui ne valent plus rien depuis votre arrivée.",
                "Expliquer la mesure et ses raisons", "On vous en veut, mais on se prépare.",
                "Parler d'un simple retard", "On vous offre à boire. Personne ne se prépare."),
    "faux_message": ("Un ordre que personne n'a donné", "{fait} Dites {a_d} ce que l'on sait, et ce que l'on ignore.",
                     "On vous demande un nom. On vous le demande encore.",
                     "Répéter ce qui est prouvé, et s'arrêter là", "La colère reste, sans cible. C'est peut-être mieux.",
                     "Parler d'une panne", "Une panne, on sait vivre avec. Les familles rentrent chez elles."),
    "revelation": ("Ce qui fut caché", "{fait} Portez les preuves {a_d}.",
                   "Les preuves tiennent dans une main. On les regarde comme une arme.",
                   "Tout montrer", "Le débat dure la nuit. Au matin, rien n'est réparé, mais tout est dit.",
                   "Écarter les pièces les plus graves", "Le scandale rétrécit jusqu'à une taille acceptable."),
    "chute": ("Un nouveau nom", "{fait} Confirmez-le {a_d}, où l'on croit encore à un montage.",
              "On vous demande si vous l'avez vu de vos yeux.",
              "Raconter la passation telle qu'elle fut", "Un drapeau est changé dans l'heure.",
              "Passer sous silence les heurts de rue", "La transition paraît exemplaire, vue d'ici."),
    "traite": ("La signature", "{fait} Lisez le texte {a_d}, clause par clause.",
               "La douzième clause est une concession. Personne ne l'a annoncée.",
               "Lire les douze clauses", "On proteste, puis on relit, puis on signe le registre.",
               "Lire onze clauses", "On applaudit. La douzième attendra."),
    "secours": ("Le convoi", "{fait} Dites {a_d} ce que contient vraiment le convoi.",
                "On compte les caisses avant même de vous saluer.",
                "Dire que l'aide ne suffira pas", "On remercie quand même, et l'on partage plus serré.",
                "Laisser croire que l'aide suffira", "Il y a une fête. Elle est belle."),
    "decouvert": ("Répondre de soi", "{fait} Allez vous en expliquer {a_d}.",
                  "Pas de foule, cette fois. Trois personnes, une table, et votre ancienne déclaration.",
                  "Reconnaître le mensonge", "« Pourquoi vous croirait-on demain ? » Vous n'avez pas de bonne réponse, et vous le dites.",
                  "Accuser une erreur de transmission", "Ils notent votre réponse, avec la date."),
}


def origine(m, nom):
    return list(LIEU)[tirage(m["graine"], "origine", nom) % len(LIEU)]


def destinations(m, n, ici):
    """Ceux à qui porter la nouvelle. L'auteur caché d'un faux ne doit pas s'y deviner."""
    if n["type"] == "chute" or n["type"] == "faux_message" and LIEU[n["g"]] == ici:
        autres = [f for f in LIEU if LIEU[f] != ici and f != n["f"] or cache(n) and LIEU[f] != ici]
        return [autres[tirage(m["graine"], "destination", n["id"]) % len(autres)]]
    concernes = [n["g"], n["f"]] if n["type"] in ("traite", "revelation") else [n["g"] or n["f"]]
    return [f for f in concernes if LIEU[f] != ici]


def mission(m, ici, mois, equipage, vers=None):
    """La mission née du fait récent le plus lourd, ou None. mois : ce que l'on savait en accostant."""
    poids = {"decouvert": 9, "faux_message": 8, "revelation": 7, "chute": 6, "embargo": 5, "traite": 5, "accusation": 4}
    # Pallas ne s'oublie pas : son dossier revient quand le reste se calme.
    choix = [(1 if "lieu" in n else poids.get(n["type"], 3) - (mois - n["mois"]) / 6, n["id"], d) for n in m["faits"]
             if n["type"] in RECITS and not n.get("porte") and n["mois"] <= mois and (mois - n["mois"] <= 24 or "lieu" in n)
             for d in destinations(m, n, ici)[:1 if vers is None else None] if vers in (None, LIEU[d])]
    if not choix:
        return None
    _, i, d = max(choix)
    n = fait(m, i)
    r = [s.format(fait=texte(m, n), a_d=A[d], d=LE[d]) for s in RECITS[n["type"]]]
    return {"id": "histoire", "fait": i, "titre": r[0], "de": ici, "vers": LIEU[d], "delai": 60, "indemnite": 800,
            "ordre": r[1], "etapes": [*_verifier(n), *_bord(m, n, d, equipage), *_rencontre(m, n), _arrivee(m, n, d, r)]}


def _verifier(n):
    if n["type"] not in ("accusation", "faux_message") or n.get("su"):
        return []
    preuve = ("Les dates du dossier ne concordent pas. L'accusation est fabriquée, et ses auteurs le savent." if n.get("secret") else
              "Tout concorde. Pour une fois, l'accusation repose sur quelque chose.") if n["type"] == "accusation" else \
        f"La même faute revient dans deux codes. Elle désigne un bureau précis : l'ordre venait {DE[n['f']]}."
    savoir = {"savoir": n["id"], "drapeau": f"su_{n['id']}"} if n.get("secret") else {}
    return [{"moment": "route", "decouvre": ["message_douteux"], "texte": "Le dossier scellé tient en quelques pages. Tomas y trouve une signature qui lui rappelle quelque chose.",
             "choix": [{"texte": "Comparer avec l'archive du bord", "exige": "archive", "effets": {"jours": 3, "service": 2, **savoir}, "suite": preuve},
                       {"texte": "Porter le dossier tel quel", "effets": {}, "suite": "Vous n'êtes pas juge. C'est ce que vous vous dites."}]}]


def _bord(m, n, d, equipage):
    """À bord aussi : un ancien silence qui revient, ou quelqu'un que la nouvelle touche."""
    for e in m["echos"]:
        if e["nom"] in equipage and m["mois"] - e["mois"] >= 1:
            nom, ancien = e["nom"], texte(m, fait(m, e["fait"]))
            return [{"moment": "route", "texte": f"{nom} pose une feuille devant vous. « {ancien} Vous le saviez avant moi. »",
                     "choix": [{"texte": "Reconnaître votre silence", "effets": {"confiance": [nom, 120], "echo_clos": nom}, "suite": f"{nom} reprend la feuille. « D'accord. »"},
                               {"texte": "Répondre que le devoir passait avant", "effets": {"confiance": [nom, -120], "service": 2, "echo_clos": nom},
                                "suite": f"{nom} ne discute pas. Au quart suivant, personne ne plaisante."}]}]
    if n["type"] == "decouvert":
        return []
    touches = sorted(nom for nom in equipage if origine(m, nom) in ((n["g"],) if cache(n) else (n["f"], n["g"])))
    if not touches:
        return []
    nom = touches[tirage(m["graine"], "touche", n["id"]) % len(touches)]
    return [{"moment": "route",
             "texte": f"{nom} a grandi {SUR[origine(m, nom)]}. La nouvelle que vous portez concerne les siens, et {nom} l'ignore encore.",
             "choix": [{"texte": "Lui en parler maintenant", "effets": {"confiance": [nom, 80], "jours": 1}, "suite": f"{nom} écoute jusqu'au bout, puis demande à finir son quart."},
                       {"texte": "Attendre l'arrivée, comme le veut le sceau", "effets": {"service": 2, "echo": nom}, "suite": f"{nom} vous parle du pays toute la soirée."}]}]


# Ce que l'on croise en route : (situation, ce que l'on trouve en montant à bord). Un abordage n'est pas forcément un assaut.
EPAVES = {
    "refugies": ("Un transport de familles dérive, moteurs froids. Trop de monde à bord, plus assez d'air.", "Quarante personnes, et une seule couverture pour deux."),
    "penurie": ("Un cargo de ravitaillement appelle. Son pilote automatique refuse de livrer sans une autorité humaine.", "La machine lit votre sceau, puis cède."),
    "accident": ("Une balise faible : une capsule de survie, éjectée le jour de l'accident.", "Trois survivants. Le quatrième siège est vide."),
    "embargo": ("Un drone de blocus barre la route et exige d'inspecter le bord.", "L'inspecteur était un programme. Il salue le sceau de l'ONU, faute d'instruction contraire."),
    "chute": ("Un ministre du gouvernement déchu demande à passer sur votre bord. Sa navette n'ira pas plus loin.", "Il tient une valise vide. « C'est tout ce qu'ils m'ont laissé. »"),
    "faux_message": ("Une épave tourne lentement. Son journal est intact, et son équipage a obéi à un ordre.", "Le journal s'arrête au milieu d'un mot. Vous l'emportez."),
}


def _rencontre(m, n):
    """Un appontage en route, ou une intrusion dans les réseaux du bord. Une mission sur trois reste calme."""
    sort = tirage(m["graine"], "rencontre", n["id"]) % 3
    if sort == 0:
        return []
    if sort == 1 or n["type"] not in EPAVES:
        savoir = {"savoir": n["id"], "drapeau": f"su_{n['id']}"} if n.get("secret") else {}
        return [{"moment": "route", "decouvre": ["drone_croise", "piratage_subi"],
                 "texte": "Un drone se cale dans votre sillage, à une accélération qui tuerait un humain. Puis les écrans du bord changent de cap tout seuls.",
                 "choix": [{"texte": "Couper les réseaux et piloter à la main", "effets": {"jours": 2, "service": 4},
                            "suite": "Le vaisseau redevient lent, sourd, et à vous. C'est pour cela qu'il y a quelqu'un à bord."},
                           {"texte": "Laisser le hacker de bord fermer la porte", "poste": "hacker", "effets": {"service": 5}, "suite": "Onze minutes. Le drone décroche."},
                           {"texte": "Laisser entrer, et remonter la piste", "poste": "equipe_rouge", "exige": "baie_intrusion", "effets": {"service": 8, **savoir},
                            "suite": "L'équipe rouge lui montre un faux vaisseau. " + (f"Elle suit ses ordres jusqu'à leur source : {LE[n['f']]}." if savoir else "Elle remonte jusqu'à un relais abandonné.")},
                           {"texte": "Lancer vos drones", "exige": "hangar", "effets": {"service": 4, "choc": 250}, "suite": "Tout se joue en deux secondes. Les vôtres reviennent, sauf un éclat."}]}]
    situation, trouve = EPAVES[n["type"]]
    vecu = {"faux_message": ["epave", "message_douteux"], "embargo": ["ia_rencontree", "drone_croise"], "penurie": ["ia_rencontree"], "refugies": ["colons", "epave"],
            "chute": ["personnalite"]}.get(n["type"], ["epave"])
    return [{"moment": "route", "decouvre": vecu, "texte": situation,
             "choix": [{"texte": "Accoster par le sas", "exige": "sas", "effets": {"jours": 3, "service": 5, "confiance_tous": 20, "choc": 200}, "suite": "La manœuvre racle la coque. " + trouve},
                       {"texte": "Envoyer la navette", "exige": "navette", "effets": {"jours": 1, "service": 6, "confiance_tous": 20}, "suite": trouve},
                       {"texte": "Envoyer un drone, sans ralentir", "exige": "hangar", "effets": {"service": 2}, "suite": "Le drone fait ce qu'il peut. Il n'a pas de visage à montrer."},
                       {"texte": "Signaler la position et poursuivre", "effets": {"confiance_tous": -30}, "suite": "Personne ne commente. On entend l'appel encore une heure."}]}]


def _arrivee(m, n, d, r):
    f, g, lieu = n["f"], n["g"], LIEU[d]
    h = paire(f, g) if f in LIEU and g in LIEU else None
    rel = d
    vrai = {"rel": {rel: 2, "ONU": 2}, "service": 5, "monde": {f"{d}.credit": 6}}
    faux = {"rel": {rel: 5}, "service": 2, "monde": {f"{d}.soutien": 8}}
    if n["type"] in ("penurie", "embargo", "secours", "refugies"):
        vrai["monde"][f"{d}.reserve"] = 8   # prévenus, ils se préparent
        faux["monde"][f"{d}.reserve"] = -12
    if n["type"] == "accusation" and h:
        vrai["monde"][h], faux["monde"][h] = -6, 14
    vrai["parole"] = {"type": "parole", "g": d, "texte": f"La Parole dit la vérité {A[d]} : « {r[0]} »"}
    faux["parole"] = {"type": "mensonge", "g": d, "texte": f"La Parole ment {A[d]} : « {r[0]} »"}
    choix = [{"texte": r[3], "effets": vrai, "suite": r[4]}, {"texte": r[5], "effets": faux, "suite": r[6]}]
    if h and n["type"] in ("accusation", "embargo", "refugies", "revelation") and not cache(n):
        choix.append({"texte": f"Rester, et faire parler {LE[f]} avec {LE[g]}", "poste": "transmissions",
                      "effets": {"jours": 8, "service": 7, "rel": {f: 3, g: 3}, "monde": {h: -20},
                                 "parole": {"type": "parole", "g": d, "texte": f"La Parole réunit {LE[f]} et {LE[g]}"}},
                      "suite": "Huit jours de couloirs. Ils ne s'aiment pas davantage, mais ils se répondent."})
    if n.get("secret"):
        choix.append({"texte": "Rendre publique la preuve trouvée dans l'archive", "si": f"su_{n['id']}",
                      "effets": {"service": 10, "rel": {f: -8, g: 8}, "reveler": n["id"]},
                      "suite": f"Le nom {DE[f]} fait le tour du système avant vous."})
    return {"moment": "arrivee", "texte": r[2], "choix": choix}


def appliquer(m, effets, source):
    """Les suites d'un choix sur le monde. source : le fait que la mission portait."""
    n = None
    if "savoir" in effets:
        fait(m, effets["savoir"])["su"] = True
    if "parole" in effets:
        p = effets["parole"]
        n = ajouter(m, p["type"], PAROLE, p["g"], [source], texte=p["texte"], secret=p["type"] == "mensonge")
    for cle, delta in effets.get("monde", {}).items():
        modifier(m, cle, delta, n and n["id"])
    if "reveler" in effets:
        s = fait(m, effets["reveler"])
        s["secret"], s["su"] = False, True
        p = ajouter(m, "parole", PAROLE, s["g"], [s["id"]], texte=f"La Parole prouve un mensonge {DE[s['f']]}")
        agir(m, "revelation", s["f"], s["g"], causes=[s["id"], p["id"]])
    if "echo" in effets:
        m["echos"].append({"nom": effets["echo"], "fait": source, "mois": m["mois"]})
    if "echo_clos" in effets:
        m["echos"].remove(next(e for e in m["echos"] if e["nom"] == effets["echo_clos"]))
