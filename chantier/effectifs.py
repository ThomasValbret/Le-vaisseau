"""Qui monte, qui s'en va, et qui en décide : effectif imposé, fins d'engagement, rendez-vous, tribunal et loi du bord.

Sous les drapeaux, un effectif trop court se voit : on ne part pas. Un effectif trop long se cache, et un contrôle le
trouve. Les gens signent pour un temps, puis changent de poste ou se retirent. Ceux qu'on veut prendre donnent un
rendez-vous, et n'attendent pas. Se débarrasser de quelqu'un coûte toujours quelque chose : la confiance si on
l'assume, l'influence et un secret si on ne l'assume pas, un verdict si on laisse juger, la peur si on juge soi-même.

Tout tient dans c.vie["effectifs"], et la fin d'engagement dans la fiche de chacun.
"""
from . import allegeance as A
from . import contenu as C
from . import dossiers as D
from . import flotte as F
from . import histoire as H
from . import infirmerie as INF
from . import personnes as PE
from . import relations as R
from . import service as SE
from . import vie as V
from .vaisseau import Interdit

MINIMUM = 7                  # capitaine compris ; un vaisseau plus grand en demande davantage
PREAVIS = 120                # jours entre l'annonce d'un départ et le départ
TERME = 1080                 # durée d'un nouvel engagement
AGE_PENSION = 55             # à cet âge, on ne signe plus, on se retire
RESTE = 520                  # confiance, corrigée du caractère et du poste, au-dessus de laquelle on signe encore
PRIX_DEROGATION = 2          # influence par personne au-delà du plafond, pour un an
PRIX_DEMANDE = 3             # influence pour que l'on vous cherche quelqu'un
ORDRE = 3                    # influence pour retenir quelqu'un malgré lui
LOURDE = 3                   # gravité à partir de laquelle un renvoi se comprend, et un tribunal vous reçoit
COUR = (15, 240)             # la session s'ouvre puis se ferme, en jours après le dépôt

RAISONS = {"retraite": "prend sa retraite", "poste": "change de poste", "mutation": "est appelé ailleurs"}
# dur : à comparer à la gravité de la faute ; faute : ce que cela vaut aux yeux de l'ONU, sur 100.
SENTENCES = {
    "fers": {"nom": "Aux fers", "dur": 5, "faute": 20, "texte": "Trente jours derrière une porte sans poignée."},
    "abandon": {"nom": "Abandonné", "dur": 6, "faute": 45, "texte": "Une capsule, de l'eau, une balise. Quelqu'un passera, ou non."},
    "mort": {"nom": "Exécuté", "dur": 8, "faute": 90, "texte": "On ne peut pas revenir dessus."},
}


def _neuf():
    return {"numero": 0, "departs": [], "rendezvous": [], "proces": [], "derogation": [0, 0], "decouvert": False}


def etat(c):
    return c.vie.setdefault("effectifs", _neuf())


def _lu(c):
    """Le même, pour les écrans : regarder ne crée rien."""
    return c.vie.get("effectifs") or _neuf()


def _numero(c):
    e = etat(c)
    e["numero"] += 1
    return e["numero"]


def drapeau(c):
    """La faction dont on porte le drapeau, ou None : corsaires, pirates et libres n'ont personne au-dessus d'eux."""
    if c.onu or c.allegeance.get("masque"):
        return "ONU"
    return c.allegeance["camp"] if c.allegeance["statut"] == "service" else None


def _exiger_drapeau(c, quoi):
    f = drapeau(c)
    if not f:
        raise Interdit(f"Vous ne servez plus personne : {quoi}.")
    return f


def _payer(c, f, n, quoi):
    if c.relations[f] < n:
        raise Interdit(f"{quoi} demande {n} crédits relationnels ({f}), vous en avez {c.relations[f]}.")
    c.relations[f] -= n


# --- Le tableau d'effectif ----------------------------------------------------------------------
def minimum(c):
    """Personnes sans lesquelles on ne part pas, capitaine compris."""
    n = F.equipage_minimal(c)
    return max(n, min(MINIMUM, int(c.vaisseau.somme("couchages")))) if drapeau(c) else n


def maximum(c):
    """Personnes que le drapeau admet, ou None. Au-delà, elles ne devraient pas être là."""
    n, jusque = _lu(c)["derogation"]
    return c.effectif() + (n if jusque >= c.jour else 0) if drapeau(c) else None


def surnombre(c):
    n = maximum(c)
    return max(0, c.personnes() - n) if n is not None else 0


def empechements(c):
    """Ce qui retient le vaisseau à quai. Le plancher propre au vaisseau est déjà dit par la carrière."""
    r, n = [], minimum(c)
    if c.personnes() < n and n > F.equipage_minimal(c):
        r.append(f"{H.maj(H.LE[drapeau(c)])} impose au moins {n} personnes à bord, vous êtes {c.personnes()}. Recrutez, ou tapez completer.")
    if _lu(c)["decouvert"] and surnombre(c):
        r.append(f"Le port a compté {surnombre(c)} personne(s) de trop. Tapez derogation, ou delester.")
    return r


def completer(c):
    """Le port désigne d'office ceux qui manquent. On ne les choisit pas, et ils n'ont pas choisi non plus."""
    c._a_quai()
    f, manque = _exiger_drapeau(c, "personne ne vous enverra d'équipage"), minimum(c) - c.personnes()
    if manque <= 0:
        raise Interdit("L'effectif est suffisant.")
    noms = []
    for i in range(manque):
        n = H.tirage(c.graine, "office", c.jour, c.lieu, etat(c)["numero"], i)
        nom, competence = c._nom_libre(n), 250 + n % 201
        s = C.SPECIALITES[n // 1000 % len(C.SPECIALITES)]
        c.embaucher(nom, {"specialite": s, "competence": competence, "technique": competence if s == "machines" else 100 + n // 10**4 % 251, "grade": C.MATELOT, "confiance": 350, **c._etat_civil(nom, 20, 30)})
        noms.append(nom)
    _numero(c)
    c.relations[f] -= manque
    c.noter(f"{A._liste(noms)} : désignés d'office. {'Personne ne vous a' if manque == 1 else 'Aucun ne vous a'} demandé à venir. {manque} crédit(s) relationnel(s) perdu(s).")
    return noms


def derogation(c, nombre=None):
    """Un an de tolérance pour des hommes en plus, contre de l'influence."""
    f = _exiger_drapeau(c, "il n'y a plus de plafond")
    ancien, jusque = etat(c)["derogation"]
    ancien = ancien if jusque >= c.jour else 0
    nombre = nombre or max(1, surnombre(c))
    if not 1 <= nombre <= c.effectif():
        raise Interdit("Personne ne signera pour un nombre pareil.")
    _payer(c, f, PRIX_DEROGATION * nombre, f"Une dérogation pour {nombre} personne(s)")
    etat(c)["derogation"] = [ancien + nombre, c.jour + 360]
    if not surnombre(c):
        etat(c)["decouvert"] = False
    c.noter(f"Dérogation accordée : {maximum(c)} personnes au plus, pendant un an.")
    return maximum(c)


def delester(c):
    """Le port débarque lui-même les derniers montés. Cela ne coûte rien, sauf ce que le bord en pense."""
    c._a_quai()
    if not (etat(c)["decouvert"] and surnombre(c)):
        raise Interdit("Personne ne vous demande de débarquer qui que ce soit.")
    noms = sorted(c.equipage, key=lambda n: (-c.equipage[n].get("service", {}).get("depuis", 1), n))[:surnombre(c)]
    for n in noms:
        R.reagir(c, "renvoyer_motive", n)
        c._quitter(n)
    etat(c)["decouvert"] = False
    c.noter(f"Le port débarque {A._liste(noms)}. Vous les aviez fait venir.")
    return noms


def risque(c):
    """Chances sur cent qu'un contrôle trouve les hommes en trop. Un bon intendant tient de bons registres."""
    n = surnombre(c)
    if not n or C.LIEUX[c.lieu]["faction"] == "Ceinture":
        return 0
    sous = max((f["competence"] / 1000 for f in c.equipage.values() if f["specialite"] == "intendance"), default=0)
    livres = max(c.talent("intendance"), sous / 2)
    base = 20 + 100 * n / c.personnes() + 15 * (C.LIEUX[c.lieu]["faction"] == drapeau(c)) + 5 * min(4, sum(f["confiance"] < A.MECONTENT for f in c.equipage.values()))
    return round(min(90, base * (1 - 0.6 * livres)))


def _controler(c):
    from . import commandement as COM
    f, n = drapeau(c), surnombre(c)
    if not f:
        etat(c)["decouvert"] = False
    elif c.personnes() < minimum(c):
        c.relations[f] -= 1
        c.noter(f"Le quai compte ceux qui descendent : {c.personnes()} pour {minimum(c)} au tableau. Un sous-effectif ne se cache pas.")
    elif n and H.tirage(c.graine, "controle", c.jour, c.lieu) % 100 < risque(c):
        etat(c)["decouvert"] = True
        c.noter(f"Contrôle au quai : {n} personne(s) de trop, et des couchettes que personne n'avait déclarées.")
        COM.sanctionner(c, min(45, 8 + 4 * n), "avoir caché des hommes en trop")


# --- Ceux qui s'en vont -------------------------------------------------------------------------
def fin(c, nom):
    """Le jour où l'engagement s'achève. Les premiers du bord ont signé avant vous, chacun pour un temps différent."""
    f = c.equipage[nom]
    if "fin" not in f:
        depuis, n = f.get("service", {}).get("depuis", 1), H.tirage(c.graine, "engagement", nom)
        f["fin"] = 240 + n % 1261 if depuis <= 1 else depuis + TERME + n % 721
    return f["fin"]


def _attache(c, nom):
    """Ce qui retient quelqu'un le jour où il peut partir. Un officier attend un poste comme un matelot attend une couchette."""
    f = PE.de(c, nom)
    tient = nom in (n for k, n in c.postes.items() if not C.POSTES[k].get("libre"))
    attend = f["competence"] >= C.COMPETENCE_OFFICIER and not tient
    return f["confiance"] + PE.somme(f, "loyaute") // 2 + 100 * tient - 40 * attend - 80 * (attend and "ambitieux" in f["traits"]) + H.tirage(c.graine, "signer", nom, f["fin"]) % 401 - 200


def depart(c, nom):
    return next((d for d in etat(c)["departs"] if d["nom"] == nom), None)


def _annoncer(c, nom, raison, jour):
    etat(c)["departs"].append({"nom": nom, "raison": raison, "jour": jour, "retenu": False})


def mois(c):
    """Les engagements qui s'achèvent. Hors des drapeaux, personne n'a rien signé : on reste, ou l'on se révolte."""
    if not drapeau(c):
        return
    for nom in list(c.equipage):
        if depart(c, nom) or fin(c, nom) - c.jour > PREAVIS:
            continue
        f = c.equipage[nom]
        jour = max(c.jour + 30, f["fin"])
        if c.age(f) >= AGE_PENSION:
            _annoncer(c, nom, "retraite", jour)
            c.noter(f"{nom} a {c.age(f)} ans et demande sa retraite pour le jour {jour}.")
        elif _attache(c, nom) >= RESTE:
            f["fin"] += TERME
            c.noter(f"{nom} signe pour trois ans de plus.")
        else:
            _annoncer(c, nom, "poste", jour)
            c.noter(f"{nom} ne signera pas de nouveau : un autre poste l'attend, jour {jour}.")


def retenir(c, nom, moyen):
    """« prime » : six mois de paie, s'il vous fait encore confiance. « ordre » : un an de plus, qu'il le veuille ou non."""
    nom = c._personne(nom)
    d, f = depart(c, nom), PE.de(c, nom)
    if not d or d["raison"] == "mutation":
        raise Interdit(f"{nom} n'a pas demandé à partir." if not d else f"L'ordre de mutation de {nom} est signé.")
    if d["retenu"]:
        raise Interdit(f"{nom} a déjà répondu.")
    if moyen == "prime":
        prix = 6 * C.SOLDES[f["grade"]]
        if prix > c.credits:
            raise Interdit(f"Il faut {prix} crédits, vous en avez {c.credits}.")
        if f["confiance"] < (600 if d["raison"] == "retraite" else 350):
            d["retenu"] = True
            c.noter(f"{nom} repousse l'argent. « Ce n'est pas une question de paie. »")
            return False
        c.credits -= prix
        c.crediter(nom, prix)
        f["fin"] = c.jour + (360 if d["raison"] == "retraite" else TERME)
        c.noter(f"{nom} reste, contre {prix} crédits.")
    elif moyen == "ordre":
        _payer(c, _exiger_drapeau(c, "vos ordres ne retiennent plus personne"), ORDRE, f"Retenir {nom}")
        f["fin"] = c.jour + 360
        R._bouger(c, nom, -150)
        A.grief(c, "retenu", "un départ promis, puis refusé", [nom])
        c.noter(f"{nom} reste un an de plus, sur ordre. Sa valise était faite.")
    else:
        raise Interdit("Exemple : retenir Maud prime, ou retenir Maud ordre.")
    etat(c)["departs"].remove(d)
    return True


def parti(c, nom, specialite, raison):
    """Un départ en règle. Il coïncide parfois avec une arrivée, ici ou dans un autre port."""
    n = H.tirage(c.graine, "releve", nom, c.jour)
    if n % 100 < 55:
        proposer(c, specialite, c.lieu, c.jour + 1, c.jour + 6 + n // 100 % 5, f"pour remplacer {nom}")
    elif n % 100 < 80:
        ailleurs = [l for l in C.LIEUX if l != c.lieu and not A.refuse(c, l)]
        if ailleurs:
            debut = c.jour + 30 + n // 100 % 60
            proposer(c, specialite, ailleurs[n // 10**4 % len(ailleurs)], debut, debut + 60, f"pour remplacer {nom}")


def _faire_partir(c):
    e = etat(c)
    e["departs"] = [d for d in e["departs"] if d["nom"] in c.equipage]
    if not drapeau(c):  # plus personne ne signe les congés
        e["departs"] = []
        return
    for d in [d for d in e["departs"] if d["jour"] <= c.jour]:
        nom, f = d["nom"], c.equipage[d["nom"]]
        e["departs"].remove(d)
        c._quitter(nom)
        c.noter(f"{nom} {RAISONS[d['raison']]} et quitte le bord ({c.lieu}).")
        parti(c, nom, f["specialite"], d["raison"])


# --- Les rendez-vous ----------------------------------------------------------------------------
def proposer(c, specialite, lieu, du, au, motif, relevement=0):
    """Quelqu'un vous attendra, à un endroit et pendant quelques jours. Après, il aura signé ailleurs."""
    i = _numero(c)
    n = H.tirage(c.graine, "rendez-vous", i, c.jour)
    nom, competence = c._nom_libre(n), 400 + n // 1000 % 301 + relevement
    fiche = {"specialite": specialite, "competence": competence, "technique": competence if specialite == "machines" else 100 + n // 10**4 % 251,
             "grade": C.SOUS_OFFICIER if competence >= 550 and n // 10**8 % 2 else C.MATELOT, "confiance": 520, **c._etat_civil(nom, 22, 24)}
    r = {"id": i, "nom": nom, "fiche": PE.de(c, nom, fiche), "lieu": lieu, "du": du, "au": au, "motif": motif, "vu": False}
    etat(c)["rendezvous"].append(r)
    c.noter(f"Rendez-vous : {lieu}, du jour {du} au jour {au}. Spécialité {specialite}, {motif}.")
    return r


def demander(c, specialite):
    """Dépenser de l'influence pour qu'on vous trouve quelqu'un, au-delà de ce que le port propose."""
    c._a_quai()
    if specialite not in C.SPECIALITES:
        raise Interdit("Spécialités : " + ", ".join(C.SPECIALITES) + ".")
    if sum(r["motif"] == "à votre demande" for r in etat(c)["rendezvous"]) >= 2:
        raise Interdit("On cherche déjà deux personnes pour vous. Le vivier n'est pas sans fond.")
    f = A.servi(c)
    _payer(c, f, PRIX_DEMANDE, "Cette recherche")
    n = H.tirage(c.graine, "demande", c.jour, specialite)
    return proposer(c, specialite, c.lieu, c.jour + 3 + n % 4, c.jour + 9 + n % 4, "à votre demande", 120)


def _rendezvous(c, id_):
    r = next((r for r in etat(c)["rendezvous"] if r["id"] == id_), None)
    if not r:
        raise Interdit("Aucun rendez-vous ne porte ce numéro. Tapez rendezvous.")
    c._a_quai()
    if r["lieu"] != c.lieu:
        raise Interdit(f"On vous attend ailleurs : {r['lieu']}.")
    if c.jour < r["du"]:
        raise Interdit(f"Le rendez-vous est pour le jour {r['du']}, nous sommes le jour {c.jour}.")
    if c.jour > r["au"]:
        raise Interdit("Plus personne n'attend.")
    return r


def rencontrer(c, id_):
    """S'y rendre. On voit enfin à qui l'on a affaire."""
    r = _rendezvous(c, id_)
    r["vu"] = True
    return r


def signer(c, id_):
    """Engager la personne rencontrée. Hors du nombre de places du port, pas hors du tableau d'effectif."""
    from . import commandement as COM
    r = _rendezvous(c, id_)
    if not r["vu"]:
        raise Interdit("Il faut d'abord vous rendre au rendez-vous.")
    p, f = COM._prix(c, r["fiche"]), A.servi(c)
    if p["credits"] > c.credits:
        raise Interdit(f"Il faut {p['credits']} crédits, vous en avez {c.credits}.")
    _payer(c, f, p["influence"], f"Engager {r['nom']}")
    c.credits -= p["credits"]
    etat(c)["rendezvous"].remove(r)
    recrues = c.recrues
    c.embaucher(r["nom"], r["fiche"])
    c.recrues = recrues  # un rendez-vous ne prend la place d'aucun autre candidat
    c.noter(f"{r['nom']} signe et monte à bord ({c.lieu}).")
    return r["nom"]


def _oublis(c):
    """Le jour passé, on ne vous attend plus. L'officier des transmissions vous le rappelle à temps ; sinon, c'est à vous."""
    e = etat(c)
    for r in list(e["rendezvous"]):
        if c.jour > r["au"]:
            e["rendezvous"].remove(r)
            if not r["vu"]:
                c.relations[A.servi(c)] -= 1
                c.noter(f"{r['nom']} vous a attendu ({r['lieu']}) jusqu'au jour {r['au']}, puis a signé ailleurs.")
        elif not r["vu"] and not r.get("rappel") and not c.mission and r["lieu"] == c.lieu and c.jour >= r["du"] and (qui := c.postes.get("transmissions")):
            r["rappel"] = True
            c.noter(f"{qui} vous le rappelle : {r['nom']} vous attend au quai, jusqu'au jour {r['au']}.")


# --- Se débarrasser de quelqu'un sans se montrer --------------------------------------------------
def prix_mutation(c, nom):
    from . import commandement as COM
    return 3 + 2 * COM.cout_renvoi(c, nom)["influence"]


def muter(c, nom):
    """Un ordre venu d'en haut l'appelle ailleurs. Le bord n'y voit rien, sauf si quelqu'un raconte qui l'a demandé."""
    from . import fautes as FA
    nom, f = c._personne(nom), _exiger_drapeau(c, "personne ne signera l'ordre à votre place")
    if (d := depart(c, nom)) and d["raison"] == "mutation":
        raise Interdit("L'ordre est déjà parti.")
    _payer(c, f, prix_mutation(c, nom), f"Faire muter {nom}")
    if d:
        etat(c)["departs"].remove(d)
    jour = c.jour + 10 + H.tirage(c.graine, "mutation", nom, c.jour) % 21
    _annoncer(c, nom, "mutation", jour)
    x = FA.commettre(c, "abus", 24, f"avoir fait muter {nom} sous un faux motif", temoins=[n for n in FA._temoins(c) if n != nom], preuve=35)
    x["cible"] = nom
    c.noter(f"Un ordre de mutation arrive pour {nom}, jour {jour}. Il ne porte pas votre nom.")
    return jour


def trahi(c, faute):
    """Le bord apprend qui a vraiment demandé la mutation. C'est pire que de l'avoir assumée."""
    nom = faute.get("cible")
    if nom in c.equipage:
        R._bouger(c, nom, -200)
    for n in c.equipage:
        if n != nom:
            R._bouger(c, n, -30 - max(0, R.lien(c, n, nom)) // 2)
    A.grief(c, "abus", f"{nom} a été écarté dans votre dos à tous")


# --- Le tribunal militaire ------------------------------------------------------------------------
def _reproche(c, nom, seuil=0):
    from . import commandement as COM
    liste = [m for m in PE.manquements(c) if m["nom"] == nom and COM.GRAVITE.get(m["sorte"], 0) >= seuil]
    return max(liste, key=lambda m: COM.GRAVITE.get(m["sorte"], 0), default=None)


def _influer(c, points):
    from . import commandement as COM
    c.vie["discipline"] = max(0, min(100, COM.discipline(c) + points))


def poursuivre(c, nom):
    """Déposer un dossier. La cour siège au port du drapeau, pendant quelques mois, et il faudra y être."""
    nom, f = c._personne(nom), _exiger_drapeau(c, "aucun tribunal ne vous recevra. Reste la loi du bord")
    if any(p["nom"] == nom for p in etat(c)["proces"]):
        raise Interdit(f"{nom} attend déjà son audience.")
    m = _reproche(c, nom, LOURDE)
    if not m:
        raise Interdit(f"Rien d'assez grave contre {nom} pour une cour militaire.")
    _payer(c, f, 1, "Ouvrir un dossier")
    c.vie["manquements"].remove(m)
    SE.repare(c, m)
    preuve = m.get("preuve", 20 + round(40 * c.talent("securite")))
    p = {"id": _numero(c), "nom": nom, "sorte": m["sorte"], "texte": m["texte"], "preuve": preuve, "lieu": H.LIEU[f], "du": c.jour + COUR[0], "au": c.jour + COUR[1]}
    etat(c)["proces"].append(p)
    R.reagir(c, "poursuivre", nom)
    c.noter(f"Dossier déposé contre {nom} : {m['texte']}. La cour siège ({p['lieu']}) du jour {p['du']} au jour {p['au']}.")
    return p


def chances(c, p):
    """Chances sur cent d'une condamnation : la faute, les preuves, et ceux qui parleront pour l'accusé."""
    from . import commandement as COM
    amis = sum(R.lien(c, n, p["nom"]) >= V.AMIS for n in c.equipage if n != p["nom"])
    n = 15 + 10 * COM.GRAVITE.get(p["sorte"], 3) + p["preuve"] / 2 + max(-10, min(10, c.relations[drapeau(c)] / 5)) - 12 * PE.poids(PE.de(c, p["nom"])) - 5 * amis
    return round(max(10, min(95, n)))


def audience(c, nom=""):
    """Le jour du jugement. L'accusé parle aussi, et il sait parfois des choses sur vous."""
    from . import fautes as FA
    c._a_quai()
    f = _exiger_drapeau(c, "la cour ne vous entendra pas")
    tous = etat(c)["proces"]
    p = next((p for p in tous if p["nom"].lower().startswith(nom.lower())), None)
    if not p:
        raise Interdit("Aucune affaire de ce nom devant la cour.")
    if p["lieu"] != c.lieu:
        raise Interdit(f"La cour siège ailleurs : {p['lieu']}.")
    if c.jour < p["du"]:
        raise Interdit(f"La cour ne vous entendra pas avant le jour {p['du']}.")
    tous.remove(p)
    nom, lignes = p["nom"], []
    n = H.tirage(c.graine, "verdict", p["id"], nom, c.jour)
    condamne = n % 100 < chances(c, p)
    su = next((x for x in FA.secretes(c) if nom in x["temoins"]), None)
    if su and (c.equipage[nom]["confiance"] < FA.DECU or n // 100 % 2):
        c.noter(f"À la barre, {nom} parle de vous.")
        c.noter(FA.apprendre(c, su, nom))
        lignes += [t for _, t in c.journal[-2:]]
    if condamne:
        R.reagir(c, "condamner", nom)
        _influer(c, 10)
        c.relations[f] -= PE.poids(c.equipage[nom])
        s = c.equipage[nom]["specialite"]
        c._quitter(nom)
        c.noter(f"La cour condamne {nom}. On l'emmène par une autre porte. Le bord sait que ce n'est pas vous qui avez jugé.")
        lignes.append(c.journal[-1][1])
        parti(c, nom, s, "condamne")
    else:
        R.reagir(c, "punir_a_tort", nom)
        _influer(c, -8)
        c.relations[f] -= 2
        c.noter(f"La cour acquitte {nom}, qui remonte à bord et reprend sa couchette en face des autres.")
        lignes.append(c.journal[-1][1])
    return "\n".join(lignes)


def _prescriptions(c):
    e = etat(c)
    for p in list(e["proces"]):
        if p["nom"] not in c.equipage or not drapeau(c):
            e["proces"].remove(p)
        elif c.jour > p["au"]:
            e["proces"].remove(p)
            _influer(c, -6)
            c.relations[drapeau(c)] -= 2
            R._bouger(c, p["nom"], -40)
            c.noter(f"La cour a classé l'affaire de {p['nom']} : le capitaine n'est pas venu.")


# --- La loi du bord -------------------------------------------------------------------------------
def _voix(c, juge, accuse, gravite, dur):
    """Pour qui vote quelqu'un du bord. Vrai : il approuve la peine."""
    f = PE.de(c, juge)
    n = 12 * gravite - 8 * (dur - 4) - R.lien(c, juge, accuse) / 2 + (f["confiance"] - 500) / 10
    n += 10 * ("discipline" in f["traits"]) - 10 * ("indiscipline" in f["traits"]) - 10 * ("protecteur" in f["traits"]) - 40 * (dur >= 8 and f["idee"] == "pacifiste")
    return n + H.tirage(c.graine, "vote", c.jour, juge, accuse) % 41 - 20 > 25


def juger(c, nom, sentence, assemblee=False):
    """Rendre la justice soi-même, seul ou devant le bord réuni. Sous un drapeau, c'est un crime de plus, et il a des témoins."""
    from . import commandement as COM
    from . import fautes as FA
    if sentence not in SENTENCES:
        raise Interdit("Peines : " + ", ".join(SENTENCES) + ".")
    nom, s = c._personne(nom), SENTENCES[sentence]
    if sentence == "fers" and INF.malade(c, nom):
        raise Interdit(f"{nom} n'est pas en état d'être enfermé.")
    m = _reproche(c, nom)
    if not m:
        if assemblee:
            raise Interdit(f"Le bord ne se réunira pas sans rien reprocher à {nom}.")
        gravite = 0
    else:
        gravite = COM.GRAVITE.get(m["sorte"], 0)
    if assemblee:
        jures = [n for n in c.equipage if n != nom]
        oui = sum(_voix(c, n, nom, gravite, s["dur"]) for n in jures)
        c.vie["manquements"].remove(m)
        if 2 * oui <= len(jures):
            R._bouger(c, nom, -60)
            _influer(c, -3)
            c.noter(f"Le bord vote : {oui} voix sur {len(jures)} contre {nom}. Ce n'est pas assez. Vous aviez promis de vous y tenir.")
            return c.journal[-1][1]
    elif m:
        c.vie["manquements"].remove(m)
    if m:
        SE.repare(c, m)
    juste = assemblee or gravite and s["dur"] <= gravite + (2 if drapeau(c) else 3)
    R.reagir(c, ("voter" if assemblee else {"fers": "punir", "abandon": "renvoyer_motive", "mort": "executer"}[sentence]) if juste else "tyrannie", nom)
    if sentence == "mort":
        for n, f in PE.toutes(c):
            if n in c.equipage and n != nom and f["idee"] == "pacifiste":
                R._bouger(c, n, -60)
    _influer(c, {"fers": 8, "abandon": 12, "mort": 20}[sentence])  # la peur obéit, juste ou non
    if drapeau(c):
        FA.commettre(c, "justice", s["faute"], f"avoir rendu justice soi-même ({s['nom'].lower()} : {nom})", temoins=[n for n in FA._temoins(c) if n != nom], preuve=25 + 25 * (sentence == "mort"))
    par = f"par {oui} voix sur {len(jures)}" if assemblee else "sur votre seule parole"
    if sentence == "fers":
        f = c.equipage[nom]  # enfermé, pas blessé : le corps n'a rien
        f["repos"] = max(f.get("repos", 0), c.jour + 30)
    elif sentence == "abandon":
        c._quitter(nom)
        c.noter(f"{nom} est laissé derrière, {par}. {s['texte']}")
    else:
        c.mourir(nom, f"exécution {par}")
    if sentence == "fers":
        c.noter(f"{nom} est mis aux fers {par}. {s['texte']}")
    if not juste:
        A.grief(c, "tyrannie", f"ce que vous avez fait à {nom}")
    return c.journal[-1][1]


# --- Le temps ---------------------------------------------------------------------------------------
def jour(c):
    """Chaque jour, à quai comme en route. En route, personne ne part : ceux qui devaient partir attendent le port."""
    _oublis(c)
    _prescriptions(c)
    if not c.mission:
        _faire_partir(c)


def escale(c):
    """À l'arrivée : on compte, puis ceux dont le temps est fini descendent."""
    _controler(c)
    jour(c)


# --- L'écran et les commandes -------------------------------------------------------------------------
def candidat(c, r):
    """Ce que l'on sait d'un rendez-vous : presque rien avant d'y être allé."""
    x = {"id": r["id"], "lieu": r["lieu"], "du": r["du"], "au": r["au"], "specialite": r["fiche"]["specialite"], "motif": r["motif"], "vu": r["vu"], "ici": not c.mission and r["lieu"] == c.lieu and r["du"] <= c.jour <= r["au"]}
    if r["vu"]:
        from . import commandement as COM
        f, p = r["fiche"], COM._prix(c, r["fiche"])
        x |= {"nom": r["nom"], "age": c.age(f), "grade": f["grade"], "formations": D.formations(c, r["nom"], f), "appreciation": PE.appreciation(f), "prix": {k: p[k] for k in ("influence", "credits")}}
    return x


def vue(c):
    """Ce que la page montre. Regarder ne change rien à la partie."""
    e, f = _lu(c), drapeau(c)
    n = risque(c)
    return {"drapeau": f, "personnes": c.personnes(), "minimum": minimum(c), "maximum": maximum(c), "surnombre": surnombre(c), "decouvert": e["decouvert"], "derogation": PRIX_DEROGATION * max(1, surnombre(c)),
            "risque": None if not surnombre(c) else "nul ici" if not n else "faible" if n < 25 else "sérieux" if n < 50 else "presque certain", "jour": c.jour, "demande": PRIX_DEMANDE,
            "departs": [{"nom": d["nom"], "raison": RAISONS[d["raison"]], "jour": d["jour"], "retenir": d["raison"] != "mutation" and not d["retenu"], "prime": 6 * C.SOLDES[c.equipage[d["nom"]]["grade"]], "ordre": ORDRE} for d in e["departs"] if d["nom"] in c.equipage],
            "rendezvous": [candidat(c, r) for r in e["rendezvous"]], "sentences": {k: {"nom": s["nom"], "texte": s["texte"]} for k, s in SENTENCES.items()},
            "proces": [{**{k: p[k] for k in ("nom", "texte", "lieu", "du", "au")}, "ici": not c.mission and p["lieu"] == c.lieu and p["du"] <= c.jour} for p in e["proces"]]}


def personne(c, nom):
    """Ce que l'on peut faire de quelqu'un, dans son dossier."""
    from . import commandement as COM
    graves = [m for m in c.vie.get("manquements", ()) if m["nom"] == nom and c.jour - m["jour"] <= PE.OUBLI]
    juge = any(p["nom"] == nom for p in _lu(c)["proces"])
    f = drapeau(c)
    return {"mutation": prix_mutation(c, nom) if f else None, "motif": bool(graves), "tribunal": bool(f) and not juge and any(COM.GRAVITE.get(m["sorte"], 0) >= LOURDE for m in graves)}


AIDE = """
EFFECTIF  effectif                            minimum, maximum, départs, rendez-vous et procès
          completer | derogation [N] | delester
          retenir NOM prime|ordre             garder quelqu'un qui s'en va
          demander SPECIALITE                 de l'influence pour qu'on vous trouve quelqu'un
          rendezvous [N] | signer N           s'y rendre, puis engager
          muter NOM                           le faire partir sans que cela vienne de vous
JUSTICE   poursuivre NOM | audience [NOM]     le tribunal militaire, au port du drapeau
          loi NOM fers|abandon|mort [vote]    juger vous-même, seul ou devant le bord"""


def _ligne(c, r):
    tete = f"  {r['id']:3} {r['lieu']:9} jours {r['du']} à {r['au']}  {r['specialite']}, {r['motif']}"
    if not r["vu"]:
        return tete + ("  [on vous attend]" if r["ici"] else "")
    prix = ", ".join([f"{n} {k}" for k, n in (("infl.", r["prix"]["influence"]), ("cr.", r["prix"]["credits"])) if n]) or "gratuit"
    return tete + f"\n      {r['nom']}, {r['age']} ans, {r['grade']}. {r['appreciation']}. {prix}\n      " + " ; ".join(r["formations"])


def ecran(c):
    v = vue(c)
    lignes = [f"À bord : {v['personnes']}. " + (f"{H.maj(H.LE[v['drapeau']])} impose au moins {v['minimum']} personnes, et n'en admet que {v['maximum']}." if v["drapeau"] else f"Aucun drapeau : il en faut {v['minimum']} pour mener le vaisseau." if v["minimum"] else "Aucun drapeau, aucune règle.")]
    if v["surnombre"]:
        lignes.append(f"  {v['surnombre']} de trop. " + ("Le port le sait." if v["decouvert"] else f"Personne ne le sait. Risque au prochain contrôle : {v['risque']}."))
    lignes += [f"  {d['nom']} {d['raison']}, jour {d['jour']}." for d in v["departs"]]
    lignes += ["Rendez-vous :", *(_ligne(c, r) for r in v["rendezvous"])] if v["rendezvous"] else []
    lignes += [f"Cour militaire ({p['lieu']}), jours {p['du']} à {p['au']} : {p['texte']}." for p in v["proces"]]
    return "\n".join(lignes)


def agir(c, d):
    """Une demande de la page. Rend ce qu'il faut dire, ou None si elle n'est pas d'ici."""
    quoi, nom = d["faire"], d.get("nom", "")
    if quoi == "completer":
        completer(c)
    elif quoi == "derogation":
        derogation(c, d.get("nombre"))
    elif quoi == "delester":
        delester(c)
    elif quoi == "retenir":
        retenir(c, nom, d.get("moyen"))
    elif quoi == "demander":
        demander(c, d.get("specialite"))
    elif quoi == "rencontrer":
        r = rencontrer(c, d.get("id"))
        return f"{r['nom']} vous attendait. À vous de voir."
    elif quoi == "signer":
        signer(c, d.get("id"))
    elif quoi == "muter":
        muter(c, nom)
    elif quoi == "poursuivre":
        poursuivre(c, nom)
    elif quoi == "audience":
        return audience(c, nom)
    elif quoi == "juger":
        return juger(c, nom, d.get("sentence"), bool(d.get("vote")))
    else:
        return None
    return c.journal[-1][1]


def commande(c, cmd, args):
    if cmd not in ("effectif", "effectifs", "completer", "derogation", "delester", "retenir", "demander", "rendezvous", "signer", "muter", "poursuivre", "audience", "loi"):
        return None
    if cmd in ("effectif", "effectifs") or cmd == "rendezvous" and not args:
        return ecran(c)

    def numero():
        if not args or not args[0].isdigit():
            raise Interdit(f"Exemple : {cmd} 3. Les numéros sont dans effectif.")
        return int(args[0])

    def manque(n, exemple):
        if len(args) < n:
            raise Interdit(f"Exemple : {exemple}.")
    if cmd == "derogation":
        return agir(c, {"faire": cmd, "nombre": numero() if args else None})
    if cmd == "retenir":
        manque(2, "retenir Maud prime")
        return agir(c, {"faire": cmd, "nom": " ".join(args[:-1]), "moyen": args[-1]})
    if cmd == "demander":
        manque(1, "demander medecine")
        return agir(c, {"faire": cmd, "specialite": args[0]})
    if cmd == "rendezvous":
        id_ = numero()
        return agir(c, {"faire": "rencontrer", "id": id_}) + "\n" + _ligne(c, candidat(c, _rendezvous(c, id_)))
    if cmd == "signer":
        return agir(c, {"faire": cmd, "id": numero()})
    if cmd == "loi":
        vote = bool(args) and args[-1] == "vote"
        args = args[:-1] if vote else args
        manque(2, "loi Jun fers, ou loi Jun abandon vote")
        return agir(c, {"faire": "juger", "nom": " ".join(args[:-1]), "sentence": args[-1], "vote": vote})
    if cmd in ("muter", "poursuivre"):
        manque(1, f"{cmd} Jun")
    return agir(c, {"faire": cmd, "nom": " ".join(args)})
