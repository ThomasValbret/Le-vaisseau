"""Le renseignement, vu du bord : ce que l'on croit savoir, ce que cela vaut, et ce que l'on en fait.

Une note est une affirmation datée, avec sa source. Le capitaine voit une cote, comme dans les armées : une lettre pour la source
(A, sûre, à F, inconnue) et un chiffre pour l'information (1, confirmée, à 5, douteuse). Il ne voit jamais la vérité du jeu ; il
l'apprend en allant voir. Une source prise en faute perd sa lettre.

Trois usages : savoir à peu près à quoi une mission expose (`dossier`), en faire commerce (`marche`, `vendre`), et servir ceux dont
c'est le métier (`offres`). L'ONU n'envoie pas ses vaisseaux dans l'inconnu : `regle_onu`. Les sujets et les erreurs des sources sont
dans societe/renseignements.py. Un autre système demande ce que le bord croit par `croit(c, sujet, *cle)`.
"""

from random import Random

from societe import arsenal as SA
from societe import catalogue as O
from societe import habitats as B
from societe import renseignements as W
from technologies.catalogue import TECHNOS

from . import allegeance as A
from . import contenu as C
from . import escortes as EC
from . import fautes as F
from . import histoire as H
from . import temoignages as TEM
from . import travaux as T
from .conversions import choix as _c
from .vaisseau import Interdit

BORD = "bord"            # source : ce que nous avons vu nous-mêmes
AGENT = "agent"          # source : quelqu'un que nous avons déposé
GARDEES = 60             # notes au plus
PERIME = 36              # mois au bout desquels une note ne dit plus rien
AU_MARCHE = 5            # notes à vendre dans un port
PRIX_INFLUENCE, PRIX_CREDITS = 3, 260
VERIFIER = {"influence": 3, "credits": 300}
RETOUR = 2               # mois avant qu'un acheteur trompé s'en aperçoive
DOUBLE = 0.45            # ce que vaut encore une note déjà vendue une fois
SUR_PLACE = 0.16         # ce qu'en donne le port où on l'a achetée : c'est le voyage qui paie
AGENTS = 4               # en place à la fois
DANGERS = ("aucun combat attendu", "opposition faible", "opposition moyenne", "opposition forte", "opposition écrasante")
LETTRES = ((85, "A", "source sûre"), (70, "B", "source en général sûre"), (55, "C", "source assez sûre"), (40, "D", "source peu sûre"), (0, "E", "source trompeuse"))
CHIFFRES = {1: "confirmée", 2: "probable", 3: "possible", 4: "peu probable", 5: "douteuse"}
EXCEPTION = 8            # une mission dans l'inconnu sur tant est quand même ordonnée telle quelle
CONNU = {"onu": 80, "etat": 60, "cite": 50}   # chances sur 100 que le client sache quelque chose ; 45 pour les autres
RANG_LOURD = 2           # grade à partir duquel l'ONU confie une mission à l'aveugle, avec une escorte
LOURD = ("arme", "antimissile")
RAISONS = ("Personne d'autre n'arrivera avant la fin du mois, et des gens attendent.", "Le vaisseau qui devait vous renseigner ne répond plus. On vous demande d'y aller quand même.",
           "Le Bureau a voté cette exception à une voix, et demande que votre journal le mentionne.", "Attendre d'en savoir plus coûterait plus de vies que d'y aller. On vous l'écrit noir sur blanc.")

AIDE = """\
SAVOIR    renseignement                       ce que l'on croit savoir, ce qui se vend ici, qui achète
          renseignement acheter N             une note de plus, contre de l'influence ou des crédits ; elle se revend mieux ailleurs
          renseignement vendre N A            vend la note N à l'acheteur A de la liste
          renseignement verifier N            un second avis sur la mission N de ce port, avant d'accepter"""


# --- Ce que l'on garde --------------------------------------------------------------------
def etat(c):
    return c.vie.setdefault("renseignement", {"numero": 0, "notes": [], "sources": {}, "avis": {}, "agents": [], "retours": [], "achats": []})


def _lire(c):
    """Comme etat, sans rien écrire : regarder ne change pas la partie."""
    return c.vie.get("renseignement") or {"numero": 0, "notes": [], "sources": {}, "avis": {}, "agents": [], "retours": [], "achats": []}


DOSSIER_ARCHIVE = "dossier du bord"


def _contenu_archive(c, n):
    """Le texte affirmé, figé au versement, sans comparaison avec la vérité."""
    source = n["source"]
    connue = source in (BORD, AGENT) or source in c.societe["orgs"] or source in c.societe.get("nees", {})
    return {k: n[k] for k in ("sujet", "cle", "valeur", "source", "mois", "precision", "secrete")} | {
        "source_lue": nom_source(c, source) if connue else str(source),
        "texte": W.dire(c.societe, n["sujet"], n["cle"], n["valeur"])
                 if W.existe(c.societe, n["sujet"], n["cle"]) else None}


def _archiver(c, n, nature, donnees, ancien=False):
    TEM.verser_document(c, "renseignement", n["id"], nature, donnees,
                        destinataire=DOSSIER_ARCHIVE, ancien=ancien)


def _reprendre_note(c, n):
    if n["id"] not in TEM.references_documents(c, "renseignement", DOSSIER_ARCHIVE):
        _archiver(c, n, "reprise_ancienne", _contenu_archive(c, n), ancien=True)


def _verser(c, note, *, provenance=None, **plus):
    """Range une note au dossier du bord. Rend sa fiche."""
    e = etat(c)
    e["numero"] += 1
    n = {**note, "id": e["numero"], "secrete": False, "vendue": [], "juge": None, "doute": False, "relue": False, **plus}
    for ancienne in e["notes"][:max(0, len(e["notes"]) + 1 - GARDEES)]:
        _reprendre_note(c, ancienne)
    e["notes"] = [*e["notes"], n][-GARDEES:]
    _archiver(c, n, "versement", _contenu_archive(c, n))
    if provenance:
        TEM.fait(c, "renseignement", n["id"], "falsification_deliberee", provenance)
    return n


def _maintenant(c):
    return c.monde["mois"]


def bureau(c):
    """L'organisme de l'ONU qui tient les dossiers."""
    s = c.societe
    return max((o for o in s["orgs"] if O.org(s, o).genre == "onu"), key=lambda o: (O.org(s, o).lieu == "Terre", s["orgs"][o]["influence"], o), default=s["pouvoir"]["ONU"])


# --- Ce que vaut une source, ce que vaut une note -------------------------------------------
def valeur_source(c, source, domaine="militaire"):
    """De 0 à 100 : son métier, puis ce que l'on a vérifié d'elle. Jamais sa vraie franchise."""
    if source == BORD:
        return 97
    juste, faux = _lire(c)["sources"].get(source, (0, 0))
    base = 84 if source == AGENT else W.metier(c.societe, source, domaine) if source in c.societe["orgs"] or source in c.societe.get("nees", {}) else 45
    return max(5, min(97, base + 4 * juste - 14 * faux))


def lettre(n):
    return next((l, texte) for seuil, l, texte in LETTRES if n >= seuil)


def nom_source(c, source):
    return {BORD: "vu de nos yeux", AGENT: "un agent en place"}.get(source) or O.org(c.societe, source).nom


def age(c, note):
    return max(0, _maintenant(c) - note["mois"])


def dire_age(n):
    return "ce mois-ci" if n < 1 else "il y a un mois" if n < 2 else f"il y a {n} mois" if n < 24 else f"il y a {n // 12} ans"


def poids(c, note):
    """De 0 à 1 : la source, la précision qu'elle annonce, l'âge, et ce qu'en a dit notre officier."""
    if note["juge"] is False:
        return 0
    p = valeur_source(c, note["source"], W.SUJETS[note["sujet"]]["domaine"]) / 100 * (1.05, 0.95, 0.8, 0.6, 0.4)[note["precision"] - 1]
    return min(0.97, p) * max(0.1, 1 - age(c, note) / PERIME) * (0.3 if note["doute"] else 1)


def notes(c, sujet=None, cle=None):
    s = c.societe
    return [n for n in _lire(c)["notes"] if sujet in (None, n["sujet"]) and (cle is None or list(cle) == n["cle"]) and W.existe(s, n["sujet"], n["cle"])]


def croit(c, sujet, *cle):
    """Ce que le bord croit savoir, ou None s'il n'en sait rien : {valeur, texte, surete, sources, age}. Ce n'est pas la vérité.

    Deux sources différentes qui disent la même chose se renforcent ; deux qui se contredisent s'affaiblissent. La même source
    entendue deux fois ne compte qu'une fois, avec ce qu'elle a dit de plus récent."""
    par_source = {}
    for n in sorted(notes(c, sujet, cle), key=lambda n: (n["mois"], n["id"])):
        if n["juge"] is not False:
            par_source[n["source"]] = n
    if not par_source:
        return None
    pour = {}
    for n in par_source.values():
        pour.setdefault(n["valeur"], []).append(n)
    force = {}
    for v, liste in pour.items():
        reste = 1.0
        for n in liste:
            reste *= 1 - poids(c, n)
        force[v] = 1 - reste
    v = max(force, key=lambda v: (force[v], str(v)))
    contre = max((f for x, f in force.items() if x != v), default=0)
    return {"valeur": v, "texte": W.dire(c.societe, sujet, cle, v), "surete": round(100 * force[v] * (1 - contre / 2)), "sources": [nom_source(c, n["source"]) for n in pour[v]], "age": min(age(c, n) for n in pour[v])}


# --- À quoi une mission expose ----------------------------------------------------------------
def cle_mission(m):
    return m.get("cle_rens") or "|".join(str(m.get(k, "")) for k in ("type", "evenement", "besoin", "camp", "pli", "titre", "client", "de", "vers")) + "|" + str((m.get("etape") or {}).get("id", ""))


def danger(c, m):
    """La vérité, de 0 à 4. Ne se montre pas : c'est ce que les dossiers cherchent à dire."""
    combats = [e for e in m.get("etapes") or () if any("combat" in x for x in e.get("choix", ()))]
    if m.get("type") in ("depeche", "personnalite"):     # leurs scènes s'écrivent au départ
        return min(3, 1 + m.get("niveau", 0) // 2)
    if not combats:
        return 0
    h = (m.get("etape") or {}).get("id")
    onu = m.get("client") in c.societe["orgs"] and T._genre(c, m["client"]) == "onu"
    if h in c.societe["habitats"] and not onu and any(x.get("combat") == "assaut" for e in combats for x in e["choix"]):
        return min(4, 1 + B.defense(c.societe, h)["force"] // W.FORCE)
    return min(4, 1 + max(e.get("force", 0) for e in combats))


def _avis_du_client(c, m):
    """Ce que dit celui qui vous envoie, ou None s'il ne dit rien : {source, valeur, precision}. Il peut se tromper, ou vous laisser y aller sans prévenir."""
    s, o, vrai = c.societe, m.get("client"), danger(c, m)
    if o not in s["orgs"]:
        o = bureau(c)
    genre, r = T._genre(c, o), Random(f"{c.graine}|dossier|{cle_mission(m)}")
    sait = 100 if m.get("type") in ("depeche", "personnalite", "renseignement") or "client" not in m or not vrai else CONNU.get(genre, 45)
    if r.random() * 100 >= sait:
        return None
    v, q = vrai, W.metier(s, o, "militaire")
    if genre != "onu" and vrai > 1 and r.random() * 100 < (70 - s["orgs"][o]["franchise"]) * 0.8:
        return {"source": o, "valeur": max(0, vrai - 2), "precision": 2}       # on vous le dira après
    if r.random() * 100 < (100 - q) * 0.7:
        v = max(0, min(4, v + r.choice((-1, 1))))
    return {"source": o, "valeur": v, "precision": r.choice((2, 2, 3))}


def avis(c, m):
    """Tous les avis sur le danger de cette mission, le client d'abord."""
    x = _avis_du_client(c, m)
    return ([x] if x else []) + _lire(c)["avis"].get(cle_mission(m), [])


def dossier(c, m):
    """Ce que l'on croit savoir d'une mission avant d'y aller : {connu, niveau, texte, avis, cote, exception, escorte}. Sans avis, connu est faux."""
    liste = avis(c, m)
    r = {"connu": bool(liste), "niveau": None, "texte": "Personne ne sait ce qui vous attend.", "avis": [], "exception": m.get("exception"), "escorte": m.get("escorte", 0)}
    if liste:
        def valeur(x):
            return valeur_source(c, x["source"]) * (1.05, 0.95, 0.8, 0.6, 0.4)[x["precision"] - 1]
        total = sum(map(valeur, liste))
        moyenne = sum(valeur(x) * x["valeur"] for x in liste) / total
        haut, bas = max(x["valeur"] for x in liste), min(x["valeur"] for x in liste)
        r["niveau"] = round(moyenne)
        r["texte"] = H.maj(DANGERS[r["niveau"]]) + (f", mais les avis vont de « {DANGERS[bas]} » à « {DANGERS[haut]} »" if haut - bas > 1 else "") + "."
        r["avis"] = [{"source": nom_source(c, x["source"]), "texte": DANGERS[x["valeur"]], "cote": f"{lettre(valeur_source(c, x['source']))[0]}{x['precision']}"} for x in liste]
    h = (m.get("etape") or {}).get("id")
    if h in c.societe["habitats"]:
        y, o = c.societe["habitats"][h], B.maison(c.societe, c.societe["habitats"][h]["proprio"])
        lieux = [("defense", h), ("sante", h), *(("arme", o, g) for g in SA.REGIMES)]
        r["lieu"] = [f"{x['texte']} ({surete(x['surete'])}, {dire_age(x['age'])})" for k in lieux if (x := croit(c, *k))]
        r["ou"] = y["nom"]
    return r


def surete(n):
    return "presque certain" if n >= 88 else "probable" if n >= 65 else "possible" if n >= 40 else "très incertain"


def dire_dossier(c, m):
    """En lignes, pour l'écran d'une mission."""
    d = dossier(c, m)
    seul = len(d["avis"]) == 1
    selon = " ; ".join(f"{x['source']} [{x['cote']}]" + ("" if seul else f", {x['texte']}") for x in d["avis"])
    lignes = [f"Ce que l'on croit savoir : {d['texte'][0].lower() + d['texte'][1:-1]}" + (f", selon {selon}." if seul else f". Selon {selon}." if selon else ".")]
    lignes += [f"  {x}" for x in d.get("lieu", ())]
    if d["exception"]:
        lignes.append(f"  Exception : {d['exception']}")
    if d["escorte"]:
        a_quai = EC.attendent(c, m)
        lignes.append(f"  Escorte de l'ONU : {d['escorte']} vaisseau{'x' if d['escorte'] > 1 else ''} avec vous." + (f" Déjà à quai : {' ; '.join(EC.dire(c, q) for q in a_quai)}." if a_quai else ""))
    return lignes


def verifier(c, numero):
    """Un second avis sur une mission du port. L'ONU le vend contre de l'influence ; ailleurs, cela se paie."""
    c._a_quai()
    offres_ = c.offres()
    if not 1 <= numero <= len(offres_):
        raise Interdit("Cette mission n'existe pas. Tapez missions.")
    m, e = offres_[numero - 1], etat(c)
    cle = cle_mission(m)
    if e["avis"].get(cle):
        raise Interdit("On vous a déjà dit tout ce que l'on savait ici.")
    monnaie, prix = ("influence", VERIFIER["influence"]) if c.onu else ("credits", VERIFIER["credits"])
    _payer(c, monnaie, prix, "ONU")
    s, r = c.societe, Random(f"{c.graine}|verifier|{cle}")
    sources = [o for o in s["orgs"] if O.org(s, o).genre == "reseau" and o != m.get("client")]
    source = bureau(c) if c.onu and bureau(c) != m.get("client") else r.choice(sorted(sources)) if sources else bureau(c)
    q, v = 88 if c.onu else 78, danger(c, m)
    if r.random() * 100 >= q:
        v = max(0, min(4, v + r.choice((-1, 1))))
    e["avis"][cle] = [{"source": source, "valeur": v, "precision": r.choice((1, 2))}]
    return f"{m['titre']} : {DANGERS[v]}, selon {nom_source(c, source)}."


# --- La règle de l'ONU ----------------------------------------------------------------------
def regle_onu(c, liste):
    """L'ONU n'envoie pas ses vaisseaux dans l'inconnu. Une mission dangereuse dont elle ne sait rien n'est ordonnée que par une exception
    écrite, rare, ou à un vaisseau lourdement armé qu'elle fait escorter. Sinon, elle demande d'abord d'aller voir."""
    r = []
    for m in liste:
        m = {**m, "cle_rens": cle_mission(m)}
        if m["client"] in c.societe["orgs"] and T._genre(c, m["client"]) == "onu" and danger(c, m) and not avis(c, m):
            n = H.tirage(c.graine, "inconnu", m["cle_rens"])
            if n % EXCEPTION == 0:
                m["exception"] = RAISONS[n // EXCEPTION % len(RAISONS)]
            elif c.rang >= RANG_LOURD:
                m |= {"escorte": min(3, 1 + danger(c, m) // 2), "requis": list(dict.fromkeys([*m.get("requis", ()), *LOURD]))}
                if T.obstacles(c, m):
                    continue
            else:
                m = _reconnaissance(c, m)
                if not m or any(x["titre"] == m["titre"] and x.get("etape") == m["etape"] for x in r):
                    continue
        r.append(m)
    return r


def _reconnaissance(c, m):
    """À la place d'un ordre à l'aveugle : aller voir, et revenir le dire."""
    h = (m.get("etape") or {}).get("id")
    if h not in c.societe["habitats"]:
        return None
    x = _mission(c, "reconnaitre", m["client"], h, m["vers"], "avant")
    return x and not T.obstacles(c, x) and {**x, "cle_rens": cle_mission(x)} or None


# --- Acheter et vendre ------------------------------------------------------------------------
def _payer(c, monnaie, prix, faction="ONU"):
    if monnaie == "influence":
        if c.relations[faction] < prix:
            raise Interdit(f"Il faut {prix} crédits relationnels ({faction}), vous en avez {c.relations[faction]}.")
        c.relations[faction] -= prix
    else:
        if c.credits < prix:
            raise Interdit(f"Il faut {prix} crédits, vous en avez {c.credits}.")
        c.credits -= prix


def _credit_ici(c):
    """La faction auprès de qui l'on dépense son influence dans ce port."""
    return C.LIEUX[c.lieu]["faction"]


def marche(c):
    """Ce qui se vend dans ce port ce mois-ci : [{id, vendeur, monnaie, prix, faction, note}]. Toujours pareil si l'on revient le même mois."""
    if c.mission:
        return []
    cle = (c.lieu, _maintenant(c), c.onu, len(c.societe["orgs"]))
    if getattr(c, "_marche", (None,))[0] != cle:
        c._marche = cle, _composer_marche(c)
    pris = set(_lire(c)["achats"])
    return [x for x in c._marche[1] if x["id"] not in pris and W.existe(c.societe, x["note"]["sujet"], x["note"]["cle"])]


def _composer_marche(c):
    s, m, r = c.societe, c.monde, Random(f"{c.graine}|marche|{c.lieu}|{_maintenant(c)}")
    vendeurs = [o for o in sorted(O.au(s, c.lieu)) if O.org(s, o).genre in W.VENDEURS and T.contact(c, o) > -15]
    r.shuffle(vendeurs)
    if c.onu:       # il a un guichet dans chaque port
        vendeurs = [bureau(c), *(o for o in vendeurs if o != bureau(c))]
    regions = [l for l in (*H.LIEU.values(), "Confins")]
    liste, vus = [], set()
    for i, o in enumerate(vendeurs[:2 * AU_MARCHE]):
        genre = O.org(s, o).genre
        x = W.choisir(s, m, r, r.choice([c.lieu, *regions]), rare=genre in ("onu", "etat", "reseau", "media"))
        if not x or x in vus or len(liste) >= AU_MARCHE:
            continue
        vus.add(x)
        provenance = {}
        note = W.observer(s, m, r, o, *x, provenance=provenance)
        sujet = W.SUJETS[x[0]]
        frais = max(0.3, 1 - (m["mois"] - note["mois"]) / 18)
        par_influence = genre in ("onu", "etat", "cite", "parti")
        prix = max(1, round(PRIX_INFLUENCE * sujet["prix"] * frais)) if par_influence else round(PRIX_CREDITS * sujet["prix"] * frais * (1 + 0.25 * c.rang) / 10) * 10
        offre = {"id": f"{c.lieu}|{m['mois']}|{i}", "vendeur": o, "monnaie": "influence" if par_influence else "credits", "prix": prix, "faction": "ONU" if genre == "onu" else _credit_ici(c), "note": note}
        if provenance:
            offre["_provenance"] = {**provenance, "occasion": offre["id"],
                                    "lieu": c.lieu, "prix": prix, "monnaie": offre["monnaie"]}
        liste.append(offre)
    return liste


def acheter(c, numero):
    c._a_quai()
    liste = marche(c)
    if not 1 <= numero <= len(liste):
        raise Interdit("Rien de tel à vendre ici. Tapez renseignement.")
    x = liste[numero - 1]
    _payer(c, x["monnaie"], x["prix"], x["faction"])
    e = etat(c)
    e["achats"] = [*e["achats"], x["id"]][-GARDEES:]
    # Ce que l'ONU et les États confient n'est pas à vous : le revendre est une fuite.
    n = _verser(c, x["note"], provenance=x.get("_provenance"),
                secrete=O.org(c.societe, x["vendeur"]).genre in ("onu", "etat"), achetee=c.lieu)
    return f"Au dossier : {dire(c, n)}"


def acheteurs(c, note):
    """Ceux qui, dans ce port, paieraient pour cette note : [{qui, credits, influence, faction, fuite}], du plus généreux au moins."""
    if c.mission or note["juge"] is False:
        return []
    s, sujet = c.societe, W.SUJETS[note["sujet"]]
    ici = [o for o in O.au(s, c.lieu) if T.contact(c, o) > -15] + ([bureau(c)] if c.onu else [])
    base = sujet["prix"] * max(0.1, 1 - age(c, note) / 24) * (0.4 + poids(c, note)) * DOUBLE ** len(note["vendue"])
    base *= 1 if W.region(s, note["sujet"], note["cle"]) != c.lieu else 0.6        # on paie peu ce qui se voit d'ici
    base *= SUR_PLACE if note.get("achetee") == c.lieu else 1
    r = []
    for o in dict.fromkeys(ici):
        n = W.interet(s, o, note["sujet"], note["cle"])
        if not n or o == note["source"] or o in note["vendue"]:
            continue
        public = O.org(s, o).genre in ("onu", "etat", "cite", "parti")
        valeur = base * n * (0.5 + min(1, s["orgs"][o]["caisse"] / 80))
        credits_, influence = round(valeur * PRIX_CREDITS * (0.5 if public else 1) / 10) * 10, round(valeur * 2.5) if public else 0
        if credits_ >= 20 or influence:
            r.append({"qui": o, "credits": credits_, "influence": influence, "faction": "ONU" if O.org(s, o).genre == "onu" else _credit_ici(c), "fuite": note["secrete"] and o != bureau(c)})
    return sorted(r, key=lambda x: (-x["credits"] - 100 * x["influence"], x["qui"]))[:4]


def _note(c, id_):
    n = next((n for n in etat(c)["notes"] if n["id"] == id_), None)
    if not n or not W.existe(c.societe, n["sujet"], n["cle"]):
        raise Interdit("Aucune note ne porte ce numéro. Tapez renseignement.")
    return n


def vendre(c, id_, numero=1):
    """Une note change de mains. Elle reste au dossier, mais vaut moins : ce que deux personnes savent n'est plus un secret."""
    c._a_quai()
    n = _note(c, id_)
    liste = acheteurs(c, n)
    if not 1 <= numero <= len(liste):
        raise Interdit("Personne n'en veut ici." if not liste else "Cet acheteur n'existe pas. Tapez renseignement.")
    x, s = liste[numero - 1], c.societe
    nom = O.org(s, x["qui"]).nom
    _reprendre_note(c, n)
    n["vendue"].append(x["qui"])
    _archiver(c, n, "cession", {"acheteur": x["qui"], "nom": nom, "valeur": n["valeur"]})
    c.encaisser(x["credits"])
    c.relations[x["faction"]] += x["influence"]
    T.lier(c, x["qui"], 2)
    r = [f"{H.maj(nom)} : {x['credits']} crédits" + (f", et {x['influence']} d'influence ({x['faction']})" if x["influence"] else "") + "."]
    if x["fuite"]:
        F.commettre(c, "fuite", 38, f"avoir vendu un renseignement confié par {O.org(s, n['source']).nom}" if n["source"] in s["orgs"] else "avoir vendu un renseignement confié", envers=n["source"] if n["source"] in s["orgs"] else None, complice=x["qui"], preuve=35)
        r.append("Cette note ne vous appartenait pas. Quelqu'un, un jour, demandera d'où elle vient.")
    if n["valeur"] == W.verite(s, c.monde, n["sujet"], n["cle"]):
        fait = W.reveler(s, c.monde, n, x["qui"])
        if fait:
            r.append(f"{H.maj(fait['texte'])}.")
            for o in W.concernes(s, n["sujet"], n["cle"]):
                T.lier(c, o, -8)
    elif n["source"] != x["qui"]:
        e = etat(c)
        e["retours"].append({"qui": x["qui"], "mois": _maintenant(c) + RETOUR, "note": n["id"], "credits": x["credits"]})
    c.noter(f"Renseignement vendu à {nom}.")
    return " ".join(r)


# --- Vérifier de ses yeux -----------------------------------------------------------------------
def _juger(c, n, juste, motif="constat"):
    """On sait maintenant. La source y gagne un peu, ou y perd beaucoup."""
    _reprendre_note(c, n)
    n["juge"] = juste
    _archiver(c, n, "evaluation", {"avis": juste, "motif": motif})
    if n["source"] not in (BORD, AGENT):
        x = etat(c)["sources"].setdefault(n["source"], [0, 0])
        x[0 if juste else 1] += 1


def constater(c, habitat=None):
    """En arrivant quelque part, on compare ce que l'on croyait à ce que l'on voit : les magasins du port, et l'habitat où l'on s'est arrêté. Rend des phrases."""
    r, s = [], c.societe
    for n in notes(c):
        vu = n["sujet"] == "stock" and n["cle"][0] == c.lieu or n["sujet"] in ("defense", "sante") and n["cle"][0] == habitat
        if vu and n["juge"] is None and n["source"] != BORD:
            constat = W.verite(s, c.monde, n["sujet"], n["cle"])
            _reprendre_note(c, n)
            _archiver(c, n, "constat_sur_place",
                      {"sujet": n["sujet"], "cle": n["cle"], "valeur": constat,
                       "mois": _maintenant(c), "texte": W.dire(s, n["sujet"], n["cle"], constat),
                       "source": BORD, "lieu": c.lieu, "habitat": habitat})
            juste = n["valeur"] == constat
            vieux = not juste and age(c, n) > 6      # le monde a pu changer : on ne condamne pas la source
            if vieux:
                _reprendre_note(c, n)
                n["juge"] = False
                _archiver(c, n, "perime", {"motif": "constat différent, monde possiblement changé"})
            else:
                _juger(c, n, juste)
            r.append(f"Vérifié : {W.dire(s, n['sujet'], n['cle'], n['valeur'])}. " + (f"{H.maj(nom_source(c, n['source']))} disait vrai." if juste else "Ce n'est plus vrai." if vieux else f"C'était faux au moment du constat, par rapport à la note de {nom_source(c, n['source'])}. L'intention de sa source n'est pas établie."))
    return r


def _observer(c, habitat, combien=2, source=BORD, qualite=96):
    """Des notes prises sur place : l'habitat, son maître, sa région. Rend les fiches."""
    s, m, r = c.societe, c.monde, Random(f"{c.graine}|vu|{source}|{habitat}|{c.jour}")
    y = s["habitats"][habitat]
    maitre = B.maison(s, y["proprio"])
    sujets = [("defense", (habitat,)), ("sante", (habitat,))]
    if maitre in s["orgs"]:      # ce que l'on cache d'abord, s'il y a quelque chose
        sujets = [("arme", (maitre, g)) for g in SA.REGIMES if (x := SA.titre(s, maitre, g)) and x["secret"]][:1] + [("programme", (maitre, g)) for g in SA.REGIMES if f"{maitre}|{g}" in s["armes"]["programmes"]][:1] + sujets
    while len(sujets) < combien:
        x = W.choisir(s, m, r, y["region"], rare=True)
        if not x:
            break
        if x not in sujets:
            sujets.append(x)
        else:
            combien -= 1
    return [_verser(c, W.observer(s, m, r, source, *x, qualite=qualite, age=0), secrete=bool(c.onu)) for x in sujets[:combien]]


# --- Un mois ---------------------------------------------------------------------------------------
def mois(c):
    """Les agents écrivent, ou se taisent ; l'officier relit ; les acheteurs trompés reviennent. Rend des phrases."""
    if "renseignement" not in c.vie:
        return []
    e, s, r = etat(c), c.societe, []
    maintenant = _maintenant(c)
    gardees = []
    for n in e["notes"]:
        if maintenant - n["mois"] <= PERIME and W.existe(s, n["sujet"], n["cle"]):
            gardees.append(n)
        else:
            _reprendre_note(c, n)
            _archiver(c, n, "retrait_dossier_actif", {})
    e["notes"] = gardees
    for a in list(e["agents"]):
        n = H.tirage(c.graine, "agent", a["nom"], maintenant) % 100
        if a["habitat"] not in s["habitats"]:
            e["agents"].remove(a)
            r.append(f"Plus personne ne répond là où se trouvait {a['nom']}.")
        elif a["etat"] == "brule" and maintenant - a["depuis"] > 8:
            e["agents"].remove(a)
            c.relations["ONU"] -= 2 if c.onu else 0
            r.append(f"{a['nom']} a été pris {O.a_ville(s['habitats'][a['habitat']]['nom'])}. On ne l'a pas dit : on a cessé de répondre à nos lettres.")
        elif a["etat"] == "place" and n < 4:
            a["etat"], a["depuis"] = "brule", maintenant
            r.append(f"{a['nom']} vous fait passer trois mots : « On me suit. » Quelqu'un doit aller {O.a_ville(s['habitats'][a['habitat']]['nom'])}, et vite.")
        elif a["etat"] == "place" and n < 34:
            for x in _observer(c, a["habitat"], 3, AGENT, 86)[-1:]:
                r.append(f"Un message de {a['nom']} : {W.dire(s, x['sujet'], x['cle'], x['valeur'])}.")
    r += _relire(c)
    for x in [x for x in e["retours"] if x["mois"] <= maintenant]:
        e["retours"].remove(x)
        if x["qui"] in s["orgs"]:
            T.lier(c, x["qui"], -9)
            n = next((n for n in e["notes"] if n["id"] == x["note"]), None)
            if n and n["juge"] is None:
                _juger(c, n, False, motif="retour_acheteur")
            r.append(f"{H.maj(O.org(s, x['qui']).nom)} : « Ce que vous nous avez vendu était faux. » On ne vous demande pas de rembourser. On vous demande de vous en souvenir.")
    return r


def _divergences(n, origines):
    """Références des affirmations incompatibles au même mois déclaré.

    Même auteur ou plusieurs auteurs : une divergence n'identifie jamais
    l'erreur, encore moins un mensonge. Une absence de données n'est pas
    une preuve négative ; les états présents du monde sont hors sujet.
    """
    return sorted(d["reference"] for d in origines
                  if d["reference"] != n["id"]
                  and (d["donnees"]["sujet"], d["donnees"]["cle"], d["donnees"]["mois"])
                  == (n["sujet"], n["cle"], n["mois"])
                  and d["donnees"]["valeur"] != n["valeur"])


def _relire(c):
    """L'officier recoupe les affirmations réellement au dossier.

    L'aptitude détermine si la divergence est remarquée, pas l'accès à
    une vérité cachée. Un nouveau document peut motiver une nouvelle
    relecture, sans répétition gratuite d'un même tirage.
    """
    talent, r = c.talent("renseignement"), []
    if not talent:
        return r
    origines = _origines_archive(c)
    travail = 0
    for n in _lire(c)["notes"]:
        if n["juge"] is not None or n["source"] == BORD:
            continue
        refs = _divergences(n, origines)
        nouvelles = [k for k in refs if k not in n.get("relecture_refs", ())]
        if not nouvelles:
            continue
        _reprendre_note(c, n)
        deja = n.get("relecture_refs", [])
        tirage = H.tirage(c.graine, "relire", n["id"], *nouvelles) if deja else H.tirage(c.graine, "relire", n["id"])
        n["relue"] = True
        n["relecture_refs"] = sorted(set([*deja, *nouvelles]))
        remarque = tirage % 100 < 75 * talent
        if remarque:
            n["doute"] = True
            autres = ", ".join(str(k) for k in nouvelles)
            r.append(f"{c.postes['renseignement']} signale une divergence entre la note {n['id']} et les notes {autres}. Aucun auteur n'est confondu.")
        _archiver(c, n, "relecture", {"officier": c.postes.get("renseignement"),
                                     "documents": nouvelles, "divergence_remarquee": remarque,
                                     "doute": n["doute"]})
        travail += 1
        if travail >= 3:
            break
    return r


# --- Les missions dont c'est le métier ----------------------------------------------------------------
NOMS = {"deposer": "Déposer un agent", "recuperer": "Ramener un agent", "reconnaitre": "Aller voir de près", "porter": "Porter ce que l'on sait"}
BAREME = {"deposer": (1500, 7), "recuperer": (1800, 9), "reconnaitre": (1700, 7), "porter": (900, 5)}
CLIENTS = ("onu", "etat", "cite", "parti", "reseau", "corporation", "media")

PATROUILLE = ("Une patrouille du lieu vous suit depuis une heure. Elle demande ce que vous faites sous son pavillon.", (
    _c("Dire que vous êtes en avarie, moteurs coupés", "On vous croit, puis on vous propose un remorqueur. Il faut deux jours pour le refuser poliment.", jours=2),
    _c("Vous laisser contrôler", "Ils ouvrent tout, sauf ce qu'ils ne pensent pas à ouvrir. L'officier vous souhaite bon voyage, sans sourire.", contact=-1, manque=0.15),
    _c("Tenir le cap, sans répondre", "Un tir devant l'étrave. Puis un autre, plus près. Puis la frontière.", eclat=True, combat="franchir", choc=400, contact=3)))
SCENES = {
    "deposer": (("Votre passager a appris un métier, un accent et un deuil. Au moment de sortir, ses mains tremblent.", (
        _c("Le faire descendre avec les dockers, au changement d'équipe", "Personne ne compte les dockers. Au bout de la coursive, il ne se retourne pas.", eclat=True, contact=4, rens={"agent": "depose"}),
        _c("Attendre un jour de plus, et répéter avec lui", "Au matin, ses mains ne tremblent plus. Les vôtres, un peu.", jours=1, contact=2, rens={"agent": "depose"}),
        _c("Le garder à bord", "Il dit merci si bas que vous n'êtes pas sûr d'avoir entendu.", manque=0.9, contact=-6, confiance_tous=10))),),
    "recuperer": (("L'agent n'est pas au rendez-vous. À sa place, un enfant tient un mot : « Pas ici. Le sas des déchets, à la relève. »", (
        _c("Aller au sas des déchets", "Il sort d'un conteneur, couvert de cendre, et demande d'abord quel jour on est.", eclat=True, contact=5, choc=100, rens={"agent": "repris"}),
        _c("Faire vérifier l'écriture par votre officier de renseignement", "C'est bien sa main. La cinquième lettre penche, comme convenu.", poste="renseignement", jours=1, contact=5, rens={"agent": "repris"}),
        _c("Repartir : cela sent le piège", "Vous ne saurez pas. C'est la partie du métier dont on parle le moins.", manque=0.9, contact=-5, confiance_tous=-15, rens={"agent": "perdu"}))),),
    "reconnaitre": (("De loin, l'endroit ressemble à ce que l'on vous a décrit. Il faudrait passer plus près pour en être certain.", (
        _c("Passer tout près, capteurs ouverts", "Onze minutes. Tout est enregistré, y compris le moment où l'on vous a vus.", eclat=True, exige="capteur", choc=250, contact=4, rens={"vu": 4}),
        _c("Rester loin, et compter les lumières", "On apprend beaucoup d'une fenêtre qui ne s'allume jamais.", jours=2, contact=2, rens={"vu": 2}),
        _c("Écrire ce que votre client croit déjà", "Le rapport est clair, bien tourné, et ne vient de nulle part.", contact=1, confiance_tous=-20, rens={"invente": True}))),),
    "porter": (("Vous portez une enveloppe et une phrase apprise par cœur. En route, quelqu'un qui connaît la phrase vous en demande la fin.", (
        _c("Dire que vous n'avez pas compris la question", "Un rire bref, puis plus rien. La phrase est encore à vous.", contact=2),
        _c("Lire l'enveloppe, et la recopier", "Le papier se referme bien. Désormais, vous savez aussi.", confiance_tous=-10, rens={"copie": True}),
        _c("Lui donner une fausse fin", "Il remercie. Quelqu'un, demain, attendra longtemps au mauvais endroit.", eclat=True, poste="transmissions", contact=5))),),
}


def _cible(c, r, client, portee):
    """Un habitat sous le pavillon le plus hostile au client, à portée ; None s'il n'y en a pas."""
    s, m = c.societe, c.monde
    f = O.FACTION.get(O.org(s, client).lieu, "ONU")
    lieux = [h for h in B.escales(s) if h["region"] in portee and h["region"] != O.org(s, client).lieu and B.maison(s, h["proprio"]) != client]
    # Ennemi, c'est le pays, ou seulement celui à qui l'habitat appartient.
    notes_ = sorted(lieux, key=lambda h: (-(m["hostilite"].get(H.paire(f, O.FACTION.get(h["region"], "Ceinture")), 0) - (s["ententes"].get(H.paire(client, x), 0) if (x := B.maison(s, h["proprio"])) in s["orgs"] else 0) / 2), h["id"]))[:12]
    r.shuffle(notes_)
    return [h["id"] for h in notes_]


def _mission(c, genre, client, h, vers, cle, agent=None, note=None):
    """Une mission de renseignement, écrite comme un contrat ordinaire. None si l'habitat a disparu."""
    s = c.societe
    niveau = T.niveau(c, f"rens|{cle}", T._genre(c, client) == "onu")
    detour = {}
    if h:
        y = s["habitats"].get(h)
        if not y:
            return None
        detour = {"etape": {"id": h, "nom": y["nom"]}, "troncons": [max(0.003, B.trajet(s, a, b, c.monde["mois"])) for a, b in ((c.lieu, h), (h, vers))]}
    ua = sum(detour["troncons"]) if h else C.DISTANCES.get((c.lieu, vers)) or C.DISTANCES[vers, c.lieu]
    argent, credit = T.gain(*BAREME[genre], niveau, ua)
    force = T.force(c, niveau, T._genre(c, client) == "onu")
    scenes = [*([PATROUILLE] if h and genre != "porter" else []), *SCENES[genre]]
    nom, ou = O.org(s, client).nom, h and O.a_ville(s["habitats"][h]["nom"])
    pavillon = h and f"sous le pavillon {B.de_qui(s, s['habitats'][h]['proprio'])}"
    ordre = {"deposer": lambda: f"Conduisez quelqu'un {ou}, {pavillon}, et repartez sans lui.", "recuperer": lambda: f"{agent or 'Un agent'} attend {ou}, {pavillon}. Il faut l'en faire sortir.",
             "reconnaitre": lambda: f"On ne sait pas assez ce qui se passe {ou}, {pavillon}. Allez voir, et revenez le dire." + (" Personne ne sera envoyé là-bas avant votre rapport." if cle == "avant" else ""),
             "porter": lambda: "Des choses que l'on sait ici doivent être sues là-bas, et ne passeront pas par les ondes."}[genre]()
    m = {"id": "contrat", "type": "renseignement", "genre": genre, **detour, "client": client, "niveau": niveau, "titre": NOMS[genre], "de": c.lieu, "vers": vers, "delai": 60, "indemnite": round(argent * c.statut()["indemnite"]),
         "influence": credit, "ordre": f"Client : {nom}. {ordre}", "objet": ordre, "etapes": [T._etape(t, x, niveau, min(1, force)) for t, x in scenes]}
    if genre in ("deposer", "recuperer"):
        m["passagers"] = 1
    if agent:
        m["agent"] = agent
    if note:
        m["note"] = note
    return T.exiger(c, m)


def offres(c):
    """Deux missions de renseignement au plus par escale. Un agent en danger passe avant tout."""
    if c.mission or len(A.ouverts(c)) < 2 or not c.acte and not c.courriers:
        return []
    s, r = c.societe, Random(f"{c.graine}|agents|{c.lieu}|{c.jour - c.quai}")
    clients = [o for o in sorted(O.au(s, c.lieu)) if T._genre(c, o) in CLIENTS and T.contact(c, o) > -15 and (c.onu or c.allegeance["statut"] == "service" or T._genre(c, o) != "onu")]
    ports = clients and T._a_portee(c)
    if not ports:
        return []
    r.shuffle(clients)
    if c.onu:
        clients.sort(key=lambda o: T._genre(c, o) != "onu")
    liste = []

    def ajouter(genre, client, h, cle, **plus):
        # On rend compte dans la région même, si elle a un port ouvert : personne ne veut retraverser le système pour parler.
        l = h and s["habitats"][h]["region"]
        m = _mission(c, genre, client, h, l if l in ports else ports[r.randrange(len(ports))], cle, **plus)
        if m and not T.obstacles(c, m):
            liste.append(m)
            return True
    for a in _lire(c)["agents"]:
        if a["etat"] == "brule" and a["habitat"] in s["habitats"]:
            ajouter("recuperer", a["client"] if a["client"] in s["orgs"] else clients[0], a["habitat"], a["nom"], agent=a["nom"])
    genres = ["deposer", "recuperer", "reconnaitre", "porter"]
    r.shuffle(genres)
    if len(_lire(c)["agents"]) >= AGENTS:
        genres.remove("deposer")
    for i, client in enumerate(clients[:1 + r.randrange(2)]):
        genre = genres[i]
        if genre == "porter":
            x = W.choisir(s, c.monde, r, c.lieu, rare=True)
            ajouter(genre, client, None, f"{genre}{i}", note=x and W.observer(s, c.monde, r, client, *x, qualite=90, age=0))
        else:
            any(ajouter(genre, client, h, f"{genre}{i}") for h in _cible(c, r, client, ports)[:4])
    return liste[:2]


def au_depart(c, m):
    """On retient à quoi l'on s'expose vraiment, et ce que l'on nous en a dit, pour juger ensuite. À prendre avant que la route n'y ajoute ses imprévus."""
    return {"danger": danger(c, m), "avis": avis(c, m)}


def appliquer(c, effets):
    """La suite d'un choix de ces missions. Rend des phrases."""
    x = effets.get("rens")
    if not x or not c.mission:
        return []
    m = c.mission["contenu"]
    h = (m.get("etape") or {}).get("id")
    if x.get("agent"):
        c.mission["agent"] = x["agent"]
    if x.get("vu") and h in c.societe["habitats"]:
        return [f"{W.dire(c.societe, n['sujet'], n['cle'], n['valeur'])}." for n in _observer(c, h, x["vu"])]
    if x.get("copie") and m.get("note"):
        n = _verser(c, m["note"], secrete=True)
        F.commettre(c, "fuite", 30, "avoir recopié ce que l'on vous avait confié", envers=m["client"], preuve=25)
        return [dire(c, n)]
    if x.get("invente"):
        F.commettre(c, "mensonge", 40, "avoir écrit un rapport sans être allé voir", envers=m["client"], preuve=45)
    return []


def terminer(c, m):
    """L'arrivée : on juge ceux qui nous avaient renseignés, et les agents changent de place. Rend des phrases."""
    r, s = [], c.societe
    vrai, etape = c.mission.get("danger"), (m.get("etape") or {}).get("id")
    if vrai:
        for x in c.mission.get("avis", ()):
            if x["source"] in s["orgs"]:
                y = etat(c)["sources"].setdefault(x["source"], [0, 0])
                y[0 if abs(x["valeur"] - vrai) < 1 else 1] += 1 if abs(x["valeur"] - vrai) != 1 else 0      # un cran d'écart n'est pas une faute
                if vrai - x["valeur"] > 1:
                    r.append(f"{H.maj(nom_source(c, x['source']))} avait annoncé : {DANGERS[x['valeur']]}. On s'en souviendra.")
    if "renseignement" in c.vie:
        c.vie["renseignement"]["avis"].clear()       # on repart d'un autre port, avec d'autres offres
    r += constater(c, etape)
    if m.get("type") != "renseignement":
        return r
    sort, e = c.mission.get("agent"), etat(c)
    if m["genre"] == "deposer" and sort == "depose" and etape in s["habitats"] and len(e["agents"]) < AGENTS:
        n = H.tirage(c.graine, "legende", c.jour)
        pris = {a["nom"] for a in e["agents"]} | set(c.equipage)
        noms = [f"{p} {q}" for p in C.PRENOMS for q in C.NOMS]
        nom = next(noms[(n + i) % len(noms)] for i in range(len(noms)) if noms[(n + i) % len(noms)] not in pris)
        e["agents"].append({"nom": nom, "habitat": etape, "client": m["client"], "depuis": _maintenant(c), "etat": "place"})
        r.append(f"{nom} vit désormais {O.a_ville(s['habitats'][etape]['nom'])}. Ses lettres vous parviendront quand elles pourront.")
    if m["genre"] == "recuperer" and sort in ("repris", "perdu"):
        e["agents"] = [a for a in e["agents"] if a["nom"] != m.get("agent")]
        if sort == "repris" and etape in s["habitats"]:
            vues = _observer(c, etape, 3, AGENT, 90)
            r.append("L'agent a parlé pendant tout le trajet : " + " ; ".join(W.dire(s, n["sujet"], n["cle"], n["valeur"]) for n in vues) + ".")
    return r


# --- L'écran ------------------------------------------------------------------------------------------
def dire(c, n):
    l = lettre(valeur_source(c, n["source"], W.SUJETS[n["sujet"]]["domaine"]))[0]
    return f"{W.dire(c.societe, n['sujet'], n['cle'], n['valeur'])}. {H.maj(nom_source(c, n['source']))}, {dire_age(age(c, n))} [{l}{n['precision']}]"


def _fiche(c, n):
    s, d = c.societe, W.SUJETS[n["sujet"]]["domaine"]
    l, sens = lettre(valeur_source(c, n["source"], d))
    return {"domaine": W.DOMAINES[d], "texte": W.dire(s, n["sujet"], n["cle"], n["valeur"]), "source": nom_source(c, n["source"]), "age": dire_age(age(c, n)), "cote": f"{l}{n['precision']}", "sens": f"{sens}, information {CHIFFRES[n['precision']]}"}


def _enseigne(x):
    return f"{x['prix']} d'influence ({x['faction']})" if x["monnaie"] == "influence" else f"{x['prix']} crédits"


def vue(c):
    """Tout ce que la page montre. Aucune vérité cachée n'y passe."""
    s, liste = c.societe, []
    for n in reversed(notes(c)):
        x = croit(c, n["sujet"], *n["cle"])
        liste.append({**_fiche(c, n), "id": n["id"], "secrete": n["secrete"], "doute": n["doute"], "juge": n["juge"], "surete": surete(x["surete"]) if x and x["valeur"] == n["valeur"] else "contredit" if x else "",
                      "acheteurs": [{"n": i, "nom": O.org(s, a["qui"]).nom, "credits": a["credits"], "influence": a["influence"], "faction": a["faction"], "fuite": a["fuite"]} for i, a in enumerate(acheteurs(c, n), 1)]})
    e = _lire(c)
    return {"notes": liste, "marche": [{**_fiche(c, x["note"]), "n": i, "prix": _enseigne(x), "possible": (c.relations[x["faction"]] if x["monnaie"] == "influence" else c.credits) >= x["prix"],
                                        # avant de payer, on sait de quoi il s'agit, pas ce qui en est dit
                                        "texte": annonce(c, x["note"])} for i, x in enumerate(marche(c), 1)],
            "agents": [{"nom": a["nom"], "ou": s["habitats"][a["habitat"]]["nom"], "danger": a["etat"] == "brule"} for a in e["agents"] if a["habitat"] in s["habitats"]],
            "sources": [{"nom": O.org(s, o).nom, "lettre": lettre(valeur_source(c, o))[0], "juste": x[0], "faux": x[1]} for o, x in sorted(e["sources"].items(), key=lambda y: (-sum(y[1]), y[0])) if sum(x)][:8]}


def annonce(c, note):
    """De quoi parle une note que l'on n'a pas encore payée."""
    s, cle = c.societe, note["cle"]
    return {"defense": lambda: f"Les défenses {O.de_ville(s['habitats'][cle[0]]['nom'])}", "sante": lambda: f"L'état des habitants {O.de_ville(s['habitats'][cle[0]]['nom'])}",
            "arme": lambda: f"Les armes {O.de(O.org(s, cle[0]))} : {SA.REGIMES[cle[1]][0]}", "programme": lambda: f"Un programme {O.de(O.org(s, cle[0]))} : {SA.REGIMES[cle[1]][0]}",
            "cache": lambda: f"Un habitat absent des cartes, {O.OU[W.region(s, 'cache', cle)]}", "savoir": lambda: f"Ce que {O.org(s, cle[0]).nom} {'savent' if O.pluriel(O.org(s, cle[0])) else 'sait'} faire : {TECHNOS[cle[1]].nom.lower()}",
            "stock": lambda: f"Les réserves {"d'" if cle[1][0] in 'aeéhiou' else 'de '}{cle[1]} {O.OU[cle[0]]}", "tension": lambda: f"Ce que se disent {H.LE[cle[0]]} et {H.LE[cle[1]]}"}.get(note["sujet"], lambda: "Un renseignement " + W.DOMAINES[W.SUJETS[note["sujet"]]["domaine"]].lower())()


def ecran(c):
    v = vue(c)
    lignes = ["Entre crochets : la source, de A (sûre) à E (trompeuse), puis l'information, de 1 (confirmée) à 5 (douteuse).", "AU DOSSIER"]
    for n in v["notes"][:25]:
        marques = ["démenti" if n["juge"] is False else "vérifié" if n["juge"] else n["surete"], *(["votre officier en doute"] if n["doute"] else []), *(["confié, à ne pas revendre"] if n["secrete"] else [])]
        lignes.append(f"  {n['id']:3}. {n['domaine']:13} {n['texte']}. {H.maj(n['source'])}, {n['age']} [{n['cote']}] ({', '.join(x for x in marques if x)})")
        lignes += [f"         {a['n']}. {a['nom']} en donne {a['credits']} crédits" + (f" et {a['influence']} d'influence ({a['faction']})" if a["influence"] else "") + (", et ce serait une fuite" if a["fuite"] else "") for a in n["acheteurs"][:3]]
    if not v["notes"]:
        lignes.append("  Rien. Vous savez ce que tout le monde sait.")
    if not c.mission:
        lignes += [f"À VENDRE {O.OU[c.lieu].upper()}", *(f"  {x['n']}. {x['domaine']:13} {x['texte']}. {H.maj(x['source'])}, {x['age']} [{x['cote']}] : {x['prix']}" for x in v["marche"])]
        if not v["marche"]:
            lignes.append("  Rien ce mois-ci.")
    if v["agents"]:
        lignes.append("EN PLACE : " + " ; ".join(f"{a['nom']}, {a['ou']}" + (" (en danger)" if a["danger"] else "") for a in v["agents"]))
    if v["sources"]:
        lignes.append("SOURCES ÉPROUVÉES : " + " ; ".join(f"{x['nom']} [{x['lettre']}], {x['juste']} fois juste, {x['faux']} fois faux" for x in v["sources"]))
    return "\n".join([*lignes, "renseignement acheter N | vendre N A | verifier N (une mission du port) | archives [N] | confronter N M"])


def _origines_archive(c):
    """Les affirmations reçues, avec repli sur les seules anciennes notes encore disponibles."""
    docs = TEM.documents(c, "renseignement", DOSSIER_ARCHIVE)
    origine = [d for d in docs if d["nature"] in ("versement", "reprise_ancienne")]
    connus = {d["reference"] for d in origine}
    for n in _lire(c)["notes"]:
        if n["id"] not in connus:
            origine.append({"reference": n["id"], "date": None, "nature": "reprise_ancienne",
                            "donnees": _contenu_archive(c, n)})
    return sorted(origine, key=lambda d: d["reference"])


def confronter(c, a, b):
    """Comparer les affirmations déjà reçues, jamais les faits privés du monde."""
    if a == b:
        raise Interdit("Choisissez deux documents différents.")
    docs = {d["reference"]: d for d in _origines_archive(c)}
    if a not in docs or b not in docs:
        raise Interdit("Une des notes n'a pas été reçue au dossier.")
    x, y = (docs[k]["donnees"] for k in (a, b))
    lignes = [f"Note {k} · {d['source_lue']} · mois déclaré {d['mois']} : "
              + (d["texte"] or f"{d['sujet']} {d['cle']} : {d['valeur']}")
              + f" [précision {d['precision']}]"
              for k, d in ((a, x), (b, y))]
    if (x["sujet"], x["cle"]) != (y["sujet"], y["cle"]):
        lignes.append("Objets distincts : ces affirmations ne se comparent pas.")
    elif x["mois"] != y["mois"]:
        lignes.append("Dates déclarées différentes : une évolution est possible, pas de contradiction établie.")
    elif x["valeur"] == y["valeur"]:
        lignes.append("Affirmations concordantes à la date déclarée.")
    else:
        lignes.append("Affirmations divergentes sur le même objet et au même mois déclaré.")
    if x["source"] == y["source"]:
        lignes.append("Même source : deux versions, pas deux confirmations indépendantes.")
    for d in TEM.documents(c, "renseignement", DOSSIER_ARCHIVE):
        if d["reference"] in (a, b) and d["nature"] == "constat_sur_place":
            constat = d["donnees"]
            lignes.append(f"Constat reçu sur place · mois {constat['mois']} : {constat['texte']}.")
    lignes.append("Ni la vérité passée ni l'intention d'un auteur ne sont établies par cette comparaison.")
    return "\n".join(lignes)


def archives(c, numero=None):
    """Documents du service, déjà versés à son dossier institutionnel.

    Ce n'est pas la mémoire privée d'un capitaine : aucune réception
    personnelle n'est inventée. Une note archivée n'alimente pas croit().
    Les anciennes évaluations ne sont pas recalculées.
    """
    docs = TEM.documents(c, "renseignement", DOSSIER_ARCHIVE)
    origine = _origines_archive(c)
    if numero is not None:
        origine = [d for d in origine if d["reference"] == numero]
        if not origine:
            raise Interdit("Aucune note archivée ne porte ce numéro.")
    lignes = ["ARCHIVES DU DOSSIER DE RENSEIGNEMENT — affirmations historiques, pas état actuel."]
    for d in origine:
        n = d["donnees"]
        date = f"{d['date']} s" if d["date"] is not None else "date précise inconnue (note héritée)"
        texte = n["texte"] or f"{n['sujet']} {n['cle']} : valeur déclarée {n['valeur']}"
        lignes.append(f"{d['reference']} · {date} · {n['source_lue']} · mois déclaré {n['mois']} : {texte} [précision {n['precision']}]"
                       + (" (confié, à ne pas revendre)" if n["secrete"] else ""))
        if numero is not None:
            for x in docs:
                if x["reference"] != numero or x["nature"] in ("versement", "reprise_ancienne"):
                    continue
                lignes.append(f"  {x['date']} s · {x['nature']} : {x['donnees']}")
    return "\n".join(lignes if origine else [*lignes, "Aucune note archivée."])


def commande(c, cmd, args):
    if cmd != "renseignement":
        return None
    if not args:
        return ecran(c)
    faire, n = args[0].lower(), args[1:]
    if faire == "confronter":
        if len(n) != 2 or not all(x.isdigit() for x in n):
            raise Interdit("Exemple : renseignement confronter 2 3.")
        return confronter(c, *map(int, n))
    if faire == "archives":
        if len(n) > 1 or n and not n[0].isdigit():
            raise Interdit("Exemple : renseignement archives 14.")
        return archives(c, int(n[0]) if n else None)
    if faire not in ("acheter", "vendre", "verifier") or not n or not all(x.isdigit() for x in n) or len(n) > (2 if faire == "vendre" else 1):
        raise Interdit("Exemples : renseignement acheter 2, renseignement vendre 14 1, renseignement verifier 3.")
    return {"acheter": acheter, "vendre": vendre, "verifier": verifier}[faire](c, *map(int, n))
