"""Transporter des armes que tout le monde veut : une mission qui exige un équipage humain, et ceux que la cargaison tente.

Le traité ne confie ces caisses ni à un drone ni à une machine : il faut des gens à bord, et deux clés. Mais les gens se laissent tenter.
Dehors, un ennemi du client veut la prendre. Au-dessus, notre propre camp en voudrait bien une. À bord, celui qui tient la seconde clé peut
se servir, et n'importe qui peut vendre la route. Le commandant aussi : en garder une, la vendre, ou mettre le cap ailleurs avec tout.

Rien de cela n'est propre aux armes : QUOI dit, pour chaque cargaison, ce qu'elle éveille et ce qui retient d'y toucher. Le fret et les
remèdes passent par les mêmes règles, plus rarement. Ennemis et alliés aussi : ils ont la même envie et le même calcul, seule l'entente
avec le client décide s'ils demandent ou s'ils prennent.

La cargaison est tenue dans c.vie["convoi"], du départ à la remise, même si l'on change de cap. Ce qui a disparu sans témoin ne
s'affiche pas : on l'apprend en comptant. Qui passe à l'acte se décide dans entorses.py, comme pour tout interdit. Les règles des armes sont dans societe/arsenal.py.
"""
from random import Random

from societe import arsenal as W
from societe import entorses as ES
from societe.catalogue import FACTION, OU, au, de, org
from societe.reseau import entente

from . import allegeance as A
from . import armurerie as AM
from . import entorses as EN
from . import fautes as F
from . import histoire as H
from . import personnes as PE
from . import travaux as T
from .conversions import choix as _c
from .vaisseau import Interdit

RARE = 3                 # une escale sur tant, là où quelqu'un détient de telles armes
GRADE = 1                # l'ONU n'envoie pas un capitaine qui débute
PERSONNES = 8            # à bord au moins : le traité veut des gens
CREDITS, INFLUENCE = 3200, 7
CAISSES = (3, 4, 6)
SECRET = 1.6             # ce que paie en plus celui qui n'avoue pas ce qu'il détient
PRENDRE, DEMANDER = 70, 50   # le risque, de 0 à 100 : attaquer un vaisseau, ou poser une question que l'on niera
AUTRES = {"souverainiste", "autonomiste", "militariste"}   # idées pour lesquelles on armerait son pays

# Une cargaison : son nom, ce qui retient d'y toucher (valeurs de la culture d'un organisme), l'envie qu'elle éveille à bord (de 0 à 1),
# la gravité d'un détournement, et ce que vaut une caisse au marché noir. « regime » : une arme, avec ce que cela change dans le monde.
def _arme(regime, nom_):
    return {"nom": nom_, "retient": {"vie": 1.0, "verite": 0.5, "ecologie": 0.2}, "envie": 1.0, "poids": 60 + W.REGIMES[regime][3] // 3, "prix": 0, "regime": regime}


QUOI = {
    "nucleaire": _arme("nucleaire", "ogives de missiles intercontinentaux"), "antimatiere": _arme("antimatiere", "charges à antimatière"),
    "relativiste": _arme("relativiste", "projectiles relativistes"), "autonome": _arme("autonome", "cerveaux d'armes autonomes"),
    "chimique": _arme("chimique", "ogives chimiques"), "biologique": _arme("biologique", "ogives biologiques"),
    "fret": {"nom": "marchandises sous scellés", "retient": {"verite": 0.6, "partage": 0.3}, "envie": 0.5, "poids": 25, "prix": 250, "caisses": 12},
    "vaccins": {"nom": "remèdes sous froid", "retient": {"vie": 1.0, "partage": 0.6}, "envie": 0.6, "poids": 45, "prix": 300, "caisses": 10}}

AIDE = """\
CONVOI    cargaison                           ce que l'on vous a confié : le registre, et qui en tient la clé
          cargaison compter                   ouvrir les caisses et compter vous-même ; cela se remarque"""

CLE = ("Les caisses sont arrimées. Le traité veut deux clés, et deux personnes. La première est à votre cou. À qui confiez-vous la seconde ?", (
    _c("À l'officier de sécurité", "Il signe, et la passe sous sa chemise sans la regarder.", poste="securite", convoi={"cle": "securite"}),
    _c("Au second", "Il demande ce qui arrive si vous mourez tous les deux. C'est prévu, page neuf.", poste="second", convoi={"cle": "second"}),
    _c("À celui en qui vous avez le plus confiance", "On n'a pas eu besoin de vous demander pourquoi. Les autres, si.", convoi={"cle": "fidele"}),
    _c("Garder les deux", "Le traité l'interdit. Personne ne le dit, et tout le monde l'a vu.", confiance_tous=-15, convoi={"cle": "seul"})))
DEHORS = ("Un vaisseau s'aligne sur votre route, sans pavillon. Il connaît le nombre de caisses. Il ne demande qu'elles.", (
    _c("Tenir la route, et défendre la soute", "Il tire pour percer, pas pour détruire. Il veut la soute entière, et c'est ce qui vous sauve.", eclat=True, combat="soute", choc=500, contact=4, convoi={"defendre": True}),
    _c("Annoncer à toutes les radios ce que vous portez, et qui le veut", "En une heure, onze ports regardent. Il s'éloigne. Votre client aurait préféré le silence.", poste="transmissions", jours=2, contact=-4),
    _c("Ouvrir le sas, et tout jeter vers le Soleil", "Les caisses tournent longtemps dans la lumière. Plus personne n'aura rien à demander.", contact=-10, convoi={"jeter": True}),
    _c("Accepter de lui remettre les caisses", "Vous acceptez la demande. Reste à organiser le passage.", contact=-15, confiance_tous=-25, convoi={"prendre": True})))
CAMP = ("{qui_maj}. « Ces caisses changeraient tout, chez nous. Il en manquerait une au registre, et personne ne poserait la question. » L'officier de liaison précise que cette conversation n'a pas lieu.", (
    _c("Leur en laisser une", "On décharge à l'heure où les caméras du quai redémarrent. On vous remercie d'un prénom, le vôtre.", confiance_tous=-15, convoi={"camp": "ceder"}),
    _c("Demander l'ordre par écrit", "L'écrit ne vient pas. L'officier non plus.", confiance_tous=10, convoi={"camp": "refuser"}),
    _c("Prévenir ceux à qui elles appartiennent", "On vous fait répéter le nom deux fois. Puis on vous remercie, sans chaleur.", contact=6, convoi={"camp": "denoncer"})))
REMISE = ("Des gens en blouse attendent au pied de la rampe, avec leur propre registre. Avant de tourner les deux clés, vous êtes seul une minute avec les caisses.", (
    _c("Tourner les clés, et compter avec eux", "On compte à voix haute, dans deux langues.", convoi={"remise": "compter"}),
    _c("Signer pour le compte entier, sans ouvrir", "On vous croit. C'est pour cela que l'on avait demandé un humain.", convoi={"remise": "signer"}),
    _c("En garder une, et signer pour le compte entier", "Une couverture, une caisse à outils vide, et une signature qui ne tremble pas.", confiance_tous=-20, convoi={"remise": "garder"})))
SCENES = {"cle": CLE, "dehors": DEHORS, "camp": CAMP, "remise": REMISE}


# --- Lire ---------------------------------------------------------------------------------
def cargaison(c):
    """Ce que l'on nous a confié, ou None. « pertes » porte la vérité : ne jamais l'afficher tant que « su » est faux."""
    return c.vie.get("convoi")


def nom(g):
    return QUOI[g]["nom"]


def _porte(m):
    """Ce que cette mission met en soute (une clé de QUOI), ou None."""
    return m["regime"] if m.get("type") == "armes" else m.get("type") if m.get("type") in QUOI and m.get("client") else None


def _attendue(c, m):
    """Cette mission est-elle celle de la cargaison à bord ?"""
    x = cargaison(c)
    return bool(x and m and (m.get("type"), m.get("client")) == (x["type"], x["client"]))


def registre(c):
    """Le nombre de caisses que l'on croit avoir."""
    x = cargaison(c)
    return x["total"] - sum(p["nombre"] for p in x["pertes"] if p["su"])


def reste(c):
    x = cargaison(c)
    return x["total"] - sum(p["nombre"] for p in x["pertes"])


def _tirage(c, *cles):
    return H.tirage(c.graine, "convoi", *cles)


def _vivant(c, o):
    return o if o in c.societe["orgs"] else None


# --- Qui passe à l'acte -------------------------------------------------------------------
# La règle est celle de tous les interdits du jeu : societe/entorses.py pour un organisme, entorses.py pour quelqu'un du bord.
def ose(c, o, quoi, tentation, risque, cle):
    """None si cet organisme laisse passer ; « tete » si ses chefs décident de passer outre ; « dos » si quelqu'un le fait sans eux.
    La même question pour un ennemi, un allié ou celui que l'on sert."""
    return ES.ose(c.societe, c.monde, o, QUOI[quoi]["retient"], tentation, risque, Random(f"{c.graine}|convoi|{o}|{cle}|{c.jour}"))


def cede(c, nom_, tentation, risque, mobile=None):
    """Cette personne passe-t-elle à l'acte ? Ce qui retient un voleur est ce qui pousse celui qui jette la caisse par conscience."""
    retient = QUOI[cargaison(c)["quoi"]]["retient"]
    return EN.ose(c, nom_, {k: -p for k, p in retient.items()} if mobile == "conscience" else retient, tentation, risque, "convoi")


def tentation(c, nom_, acces):
    """(de 0 à 100, mobile) : ce que la cargaison éveille chez cette personne. acces : tient-elle une clé ?
    Presque personne ne cède pour une seule raison : deux mobiles comptent bien plus qu'un."""
    from . import equite as EQ
    f, pays, q = PE.de(c, nom_), H.origine(c.monde, nom_), QUOI[cargaison(c)["quoi"]]
    m = {k: x for k, x in EQ.motifs(c, nom_).items() if k in ("cupidite", "revolte", "froideur")}
    m["pays"] = 0.4 * bool(q.get("regime") and f["idee"] in AUTRES and pays not in ("ONU", FACTION.get(cargaison(c)["region"])))
    m["conscience"] = 0.45 * bool(q.get("regime") and f["idee"] == "pacifiste" and acces)
    n = sum(m.values()) * (150 if sum(v >= 0.2 for v in m.values()) > 1 else 90) * (1 if acces else 0.6) * q["envie"]
    return min(100, round(n)), max(m, key=m.get)


# --- La mission ---------------------------------------------------------------------------
def _pourvu(s, o, g):
    """En a-t-il déjà ? On ne convoite guère l'arme que l'on détient."""
    return bool(QUOI[g].get("regime") and W.titre(s, o, g))


def _veut(c, o, client, g):
    """Ce que cette cargaison vaut pour un organisme, de 0 à 100."""
    e = c.societe["orgs"][o]
    return max(0, min(100, round(55 + e["influence"] / 3 - min(0, entente(c.societe, client, o)) / 3 + 15 * (org(c.societe, o).genre == "reseau") - 40 * _pourvu(c.societe, o, g))))


def convoiteux(c, client, g):
    """Ceux de dehors qui la voudraient, le plus avide d'abord. Un ami du client n'attaque pas, l'ONU non plus."""
    s = c.societe
    servi = s["pouvoir"].get(A.servi(c))
    liste = [o for o in s["orgs"] if o not in (client, servi) and org(s, o).genre in ("etat", "parti", "cite", "reseau", "corporation", "culte") and entente(s, client, o) < 10]
    return sorted(liste, key=lambda o: (-_veut(c, o, client, g), o))[:5]


def _attaquant(c, client, g, cle):
    """Celui qui viendra la prendre en route, ou None."""
    liste = convoiteux(c, client, g)
    o = liste[_tirage(c, "dehors", client, cle, c.jour) % len(liste)] if liste else None
    return o if o and ose(c, o, g, _veut(c, o, client, g), PRENDRE, cle) else None


def _patron(c, client, g):
    """(qui, « tete » ou « dos ») : dans notre camp, celui que la cargaison tente ; ou None. Celui que l'on sert, un proche du client,
    ou quelqu'un chez le client même, dans le dos de ses chefs."""
    s = c.societe
    servi = s["pouvoir"].get(A.servi(c))
    amis = [o for o in s["orgs"] if o != client and org(s, o).genre in W.ETATS and entente(s, client, o) >= 30 and not _pourvu(s, o, g)]
    amis = sorted(amis, key=lambda o: (o != servi, -_veut(c, o, client, g), o))[:4]
    if servi in s["orgs"] and servi != client and servi not in amis and not _pourvu(s, servi, g):
        amis = [servi, *amis[:3]]
    for o in [*amis, client]:
        comment = ose(c, o, g, _veut(c, o, client, g), DEMANDER, "camp")
        if comment and (o != client or comment == "dos"):
            return o, comment
    return None


def offres(c):
    """Au plus un transport par escale, chez qui détient de telles armes."""
    if c.mission or cargaison(c) or c.rang < GRADE or not A.ouverts(c):
        return []
    s, jour = c.societe, c.jour - c.quai
    if _tirage(c, "offre", c.lieu, jour) % RARE:
        return []
    ici = [(o, g) for o in sorted(au(s, c.lieu)) for g in W.titres(s, o) if T.contact(c, o) > -15]
    if not ici:
        return []
    ports = T._a_portee(c)
    if not ports:
        return []
    proprio, g = ici[_tirage(c, "qui", c.lieu, jour) % len(ici)]
    m = _mission(c, proprio, g, ports[_tirage(c, "vers", c.lieu, jour) % len(ports)], jour)
    return [] if m["onu"] and T.obstacles(c, m) else [m]


def _mission(c, proprio, g, vers, jour=0):
    s, secret = c.societe, W.titre(c.societe, proprio, g)["secret"]
    demonter = not secret and _tirage(c, "motif", proprio, jour) % 2 == 0
    client = s["pouvoir"]["ONU"] if demonter and c.onu else proprio
    onu = T._genre(c, client) == "onu"
    niveau = T.niveau(c, f"convoi|{proprio}", onu, GRADE)
    ua = T.C.DISTANCES.get((c.lieu, vers)) or T.C.DISTANCES[vers, c.lieu]
    argent, credit = T.gain(CREDITS, INFLUENCE, niveau, ua)
    n = CAISSES[_tirage(c, "caisses", proprio, jour) % len(CAISSES)]
    attaquant = _attaquant(c, proprio, g, "offre")
    objet = (f"{n} caisses à conduire {OU[vers]}, où l'on doit les démonter devant témoins : des {nom(g)}, rendues par {org(s, proprio).nom}." if demonter
             else f"{n} caisses à conduire {OU[vers]}, dans un dépôt plus sûr : des {nom(g)}, à {org(s, proprio).nom}." + (" Personne ne doit savoir qu'elles existent." if secret else ""))
    m = {"id": "contrat", "type": "armes", "regime": g, "caisses": n, "proprio": proprio, "demonter": demonter, "secret": secret, "onu": onu, "client": client, "niveau": niveau, "grade": GRADE,
         "titre": "Transport d'armes stratégiques", "de": c.lieu, "vers": vers, "delai": 60, "indemnite": round(argent * (SECRET if secret else 1) * c.statut()["indemnite"]), "influence": credit,
         "objet": objet, "ordre": f"Client : {org(s, client).nom}. {objet} Le traité n'admet ni drone ni machine pour les garder : {PERSONNES} personnes à bord au moins, et deux clés. D'autres que vous s'y intéressent.",
         "etapes": [{**_scene(c, "cle", niveau), "moment": "depart"}]}
    if attaquant:
        m["attaquant"] = attaquant
        m["etapes"].append(_scene(c, "dehors", niveau, T.force(c, niveau, onu)))
    m["etapes"] += [{"moment": "route", "scene": "convoi_camp", "choix": []}, {"moment": "arrivee", "scene": "convoi_remise", "choix": []}]   # écrites le moment venu
    T.exiger(c, m)
    m["personnes"] = max(PERSONNES, m.get("personnes", 0))
    return m


def _scene(c, cle, niveau, force=None, **mots):
    texte, choix = SCENES[cle]
    return T._etape(texte.format(**mots) if mots else texte, choix, niveau, force)


def embarquer(c, m):
    """Les caisses montent à bord. Rend la mission telle quelle."""
    quoi = _porte(m)
    if not quoi or cargaison(c) or m["client"] not in c.societe["orgs"]:
        return m
    from . import commandement as COM
    soute = COM.domaine(c, "intendance")
    arme, proprio = m["type"] == "armes", m.get("proprio", m["client"])
    # une cargaison ordinaire n'a qu'une clé : celle de qui tient l'intendance
    c.vie["convoi"] = {"quoi": quoi, "type": m["type"], "total": m.get("caisses") or QUOI[quoi]["caisses"], "proprio": proprio, "client": m["client"], "region": org(c.societe, proprio).lieu,
                       "titre": m["titre"], "cle": None if arme else soute["officier"] or soute["sous_officier"], "tente": False, "pertes": []}
    if m.get("secret") and arme:
        F.commettre(c, "contrebande", 45, f"avoir transporté des {nom(quoi)} que personne n'avouait", envers=c.societe["pouvoir"]["ONU"], complice=proprio, preuve=30)
    return m


def scene(c, etape):
    """L'étape écrite au moment de la vivre ; None si elle n'a plus lieu d'être."""
    x, m = cargaison(c), c.mission["contenu"]
    if not x or not registre(c):
        return None
    if etape["scene"] == "convoi_remise":
        e = _scene(c, "remise", m["niveau"])
        plein = sum(AM.soute(c).values()) >= AM.places(c)
        return {**e, "moment": "arrivee", "prive": True, "choix": [y for y in e["choix"] if not plein or y["effets"]["convoi"].get("remise") != "garder"]}
    g, client = x["quoi"], _vivant(c, x["proprio"])
    if not client:
        return None
    o, comment = _patron(c, client, g) or (None, None)
    if not o:
        return None
    m["patron"], m["dos"] = o, comment == "dos"
    qui = f"on vous appelle d'un bureau {de(org(c.societe, o))}, dans le dos de ses chefs" if m["dos"] else f"on vous appelle de la part {de(org(c.societe, o))}"
    return {**_scene(c, "camp", m["niveau"], qui_maj=H.maj(qui)), "prive": True}


# --- Ce qui disparaît ----------------------------------------------------------------------
def _perdre(c, nombre, a=None, qui=None, su=True, comment="cedee"):
    """Des caisses quittent la soute. a : l'organisme qui les reçoit. Rend le nombre vraiment parti."""
    nombre = min(nombre, reste(c))
    if nombre > 0:
        x = cargaison(c)
        x["pertes"].append({"nombre": nombre, "a": a, "qui": qui, "su": su, "comment": comment, "jour": c.jour})
        if _vivant(c, a) and QUOI[x["quoi"]].get("regime"):
            W.detourner(c.societe, c.monde, a, x["quoi"], _vivant(c, x["proprio"]))
    return nombre


def _poids(c):
    """Gravité d'une telle faute, selon ce que l'on portait."""
    return QUOI[cargaison(c)["quoi"]]["poids"]


def ceder(c, o):
    """Vendre une caisse à qui vous l'a demandé tout bas : voir occasions.py. La faute y est déjà écrite."""
    if not cargaison(c) or not _perdre(c, 1, o, c.capitaine["nom"]):
        return ["La soute est vide. L'acheteur le savait peut-être."]
    return ["Une caisse de moins. Le registre, lui, attend votre signature."]


def appliquer(c, effets):
    """La suite d'un choix de cette mission. Rend des phrases."""
    y, x = effets.get("convoi"), cargaison(c)
    if x and not y and effets.get("manque") and c.mission and x["type"] != "armes" and _attendue(c, c.mission["contenu"]):   # largué, trié, laissé : le registre suit, la paie l'a déjà compté
        _perdre(c, round(x["total"] * effets["manque"]), comment="choix")
    if not y or not x or not c.mission:
        return []
    m = c.mission["contenu"]
    if "cle" in y:
        if y["cle"] == "fidele":
            x["cle"] = max(c.equipage, key=lambda n: (c.equipage[n]["confiance"], n), default=None)
        else:
            x["cle"] = c.postes.get(y["cle"])
        return [f"{x['cle']} porte la seconde clé."] if x["cle"] else []
    if y.get("prendre"):
        # L'accord peut précéder le passage. Un éventuel nouvel ordre doit
        # viser cette cargaison et ce destinataire, même après une reprise.
        from . import flotte, identifiants as IDS
        o = _vivant(c, m.get("attaquant"))
        if not o or o == x["proprio"] or not _attendue(c, m) or not reste(c):
            return ["Aucune remise possible."]
        if "remise_proposee" not in x:
            x["remise_proposee"] = {
                "reference": IDS.allouer(c.societe, "remise-", "numero_remise"),
                "de": flotte.assurer_coque(c), "a": o,
            }
        return ["Les caisses restent à bord. Consultez la cargaison pour confirmer la remise à quai."]
    if y.get("jeter"):
        _perdre(c, reste(c), comment="jetee")
        c.mission["manque"] = 1
        return ["Personne ne les aura. À bord, certains respirent mieux, et d'autres font le compte de ce que cela coûtera."]
    if "camp" in y:
        return _repondre_au_camp(c, x, m.get("patron"), y["camp"])
    return _remettre(c, x, y["remise"]) if "remise" in y else []


def remettre_caisses(c, reference):
    """Exécuter une remise acceptée, au quai de l'organisme qui la demandait."""
    from . import flotte, identifiants as IDS, prises as PR, temoignages as TEM

    x = cargaison(c)
    offre = (x or {}).get("remise_proposee")
    if not offre or offre["reference"] != reference or not reste(c):
        raise Interdit("Cette remise n'est plus disponible.")
    bord = flotte.coque_bord(c)
    if not bord or offre.get("de") != bord:
        raise Interdit("Cette remise concerne un autre vaisseau.")
    o = _vivant(c, offre["a"])
    if not o or o == x["proprio"]:
        raise Interdit("Aucun destinataire adverse disponible.")
    lieu = org(c.societe, o).lieu
    refus = PR.refus(c, lieu)
    if refus:
        raise Interdit(refus)
    n = _perdre(c, reste(c), o, c.capitaine["nom"], comment="prise")
    x["pertes"][-1]["operation"] = reference
    del x["remise_proposee"]
    depot = c.societe["orgs"][o].setdefault("caisses_recues", {})
    depot[x["quoi"]] = depot.get(x["quoi"], 0) + n
    TEM.verser_document(c, "convoi", reference, "remise", {
        "source": bord, "destination": o, "lieu": lieu, "moyen": "sas",
        "case": list(PR.sas(c)), "objet": x["quoi"], "quantite": n,
    }, destinataire=IDS.personne(c))
    if c.mission and _attendue(c, c.mission["contenu"]):
        c.mission["manque"] = 1
    texte = f"Remise à quai de {n} caisse{'s' if n > 1 else ''} à {org(c.societe, o).nom}."
    c.noter(texte)
    return texte


def _repondre_au_camp(c, x, o, reponse):
    o, chez_lui = _vivant(c, o), o == x["proprio"]
    f = o and FACTION.get(org(c.societe, o).lieu, "ONU")
    if reponse == "ceder":
        _perdre(c, 1, None if chez_lui else o, c.capitaine["nom"])
        F.commettre(c, "trahison", _poids(c) - 15, f"avoir laissé disparaître une caisse que l'on vous avait confiée : {nom(x['quoi'])}", envers=_vivant(c, x["proprio"]), complice=o, preuve=35)
        if o:
            T.lier(c, o, 8)
            c.relations[f] += 3
        return ["Une caisse de moins. Il faudra encore signer à l'arrivée."]
    if o and not chez_lui and not (c.mission["contenu"].get("dos") and reponse == "refuser"):   # ses chefs n'en savent rien
        T.lier(c, o, -8 if reponse == "denoncer" else -3)
        c.relations[f] -= 2 if reponse == "denoncer" else 1
    return []


def _remettre(c, x, comment):
    """La dernière signature. Elle engage pour ce que l'on savait, et pour ce que l'on n'a pas voulu vérifier."""
    r, g, proprio, porte = [], x["quoi"], _vivant(c, x["proprio"]), x["cle"]
    absentes, su = x["total"] - reste(c), any(p["su"] for p in x["pertes"])
    if comment == "garder" and _perdre(c, 1, qui=c.capitaine["nom"], comment="gardee"):
        _s_armer(c, x, 1)
        F.commettre(c, "vol", _poids(c), f"avoir gardé une caisse de votre cargaison : {nom(g)}", envers=proprio, temoins=[porte] if porte else None, preuve=50)
        r.append("Une caisse reste à bord. Personne d'autre ne le sait, sauf peut-être celui qui portait la seconde clé. Tapez armurerie.")
    if comment == "compter":
        r += _decouvrir(c, x)
        c.mission["manque"] = max(c.mission.get("manque", 0), min(1, 1.5 * absentes / x["total"]))
        if not absentes:
            c.mission["eclat"] = True
            r.append("Le compte y est.")
        elif proprio:
            T.lier(c, proprio, -4 * absentes)
    elif absentes:   # la signature couvre tout ce qui manque, que l'on s'en doute ou non
        F.commettre(c, "mensonge", _poids(c) - 20 if su else 35, "avoir signé pour des armes qui n'étaient plus à bord", envers=proprio, preuve=70)
        r += [] if su else ["Le lendemain, on ouvre les caisses sans vous."]
    return r


def _decouvrir(c, x):
    """On compte : ce qui avait disparu se voit, et l'on regarde celui qui portait la clé, coupable ou non."""
    caches = [p for p in x["pertes"] if not p["su"]]
    if not caches:
        return []
    n = sum(p["nombre"] for p in caches)
    for p in caches:
        p["su"] = True
    r = [f"Il manque {n} caisse{'s' if n > 1 else ''}."]
    cle = "la seconde clé" if x["type"] == "armes" else "la clé de la soute"
    if x["cle"] in c.equipage:
        _accuser(c, x["cle"], f"tenait {cle} quand {n} caisse{'s ont' if n > 1 else ' a'} disparu", 30)
        r.append(f"{x['cle']} portait {cle}. Ce n'est pas une preuve.")
    return r


def _accuser(c, nom_, texte, preuve):
    PE.manquements(c).append({"nom": nom_, "sorte": "vol", "texte": f"{nom_} {texte}", "jour": c.jour, "preuve": preuve})


def _s_armer(c, x, nombre):
    """Ces armes sont désormais les nôtres, en secret : voir armurerie.py. Rend le nombre que la soute peut cacher."""
    g = x["quoi"]
    W.detourner(c.societe, c.monde, W.BORD, g, _vivant(c, x["proprio"]))
    n = max(0, min(nombre, AM.places(c) - sum(AM.soute(c).values())))
    if n:
        AM.soute(c)[AM.PREMIERE[g]] = AM.soute(c).get(AM.PREMIERE[g], 0) + n
    return n


# --- Pendant le voyage -----------------------------------------------------------------------
def jour(c):
    """Chaque jour : quelqu'un du bord se laisse tenter, une fois au plus par voyage. Et des caisses que plus personne n'attend sont volées."""
    x = cargaison(c)
    if not x:
        return
    if not (c.mission and _attendue(c, c.mission["contenu"])):
        from . import insoumission as INS
        e = INS.etat(c)
        if not e or not _attendue(c, e["ordre"]):
            _detourner(c, x)
        return
    if not x["tente"] and c.mission["jours"] * 3 >= c.mission["duree"]:
        x["tente"] = True
        _tenter(c, x)


def _tenter(c, x):
    """Le plus tenté passe à l'acte, ou non."""
    gens = [(*tentation(c, n, n == x["cle"]), n) for n in sorted(c.equipage) if c.equipage[n].get("repos", 0) <= c.jour]
    envie, mobile, qui = max(gens, default=(0, None, None))
    risque = 30 + round(40 * c.talent("securite"))
    if not envie or not cede(c, qui, envie, risque, mobile):
        return
    vu, preuve = _surpris(c, qui, _tirage(c, "surpris", qui, c.jour))
    if qui != x["cle"]:
        return _vendre_la_route(c, x, qui, vu, preuve)
    if vu:
        texte = "a ouvert une caisse de la cargaison avec sa clé"
        _accuser(c, qui, texte, preuve)
        x["cle"] = None
        c.noter(f"{qui} {texte}. {vu} l'a vu, et a donné l'alarme. Rien ne manque, et la clé vous revient. À vous de voir : punir, ou laisser passer.")
        return
    s, a, proprio = c.societe, None, _vivant(c, x["proprio"])
    if mobile == "pays":
        a = s["pouvoir"].get(H.origine(c.monde, qui))
    elif mobile != "conscience":
        a = c.mission["contenu"].get("attaquant") or next(iter(convoiteux(c, proprio, x["quoi"]) if proprio else ()), None)
    _perdre(c, 1, a, qui, su=False, comment="jetee" if mobile == "conscience" else "volee")


def _surpris(c, qui, t):
    """(qui l'a vu, preuve sur cent), ou (None, 0) : la sécurité, puis les caméras si quelqu'un les regarde."""
    from . import vivres as VI
    garde, yeux = c.postes.get("securite"), VI.surveillant(c)
    if garde and garde != qui and t % 100 < 20 + 45 * c.talent("securite"):
        return garde, 85
    if yeux and yeux != qui and t // 100 % 100 < 40:
        return f"{yeux}, aux caméras,", 70
    autres = [n for n in sorted(c.equipage) if n != qui]
    return (autres[t // 10**4 % len(autres)], 50) if autres and t // 10**6 % 100 < 15 else (None, 0)


def _vendre_la_route(c, x, qui, vu, preuve):
    """Sans clé, on a encore quelque chose à vendre : l'heure et l'endroit."""
    if vu:
        texte = "a essayé de vendre la route des caisses"
        _accuser(c, qui, texte, preuve)
        c.noter(f"{qui} {texte}. {vu} l'a entendu avant que le message ne parte. À vous de voir : punir, ou laisser passer.")
        return
    m = c.mission["contenu"]
    etapes, i = m["etapes"], c.mission["etape"]
    prevue = next((j for j, e in enumerate(etapes) if j >= i and e and e.get("texte") == DEHORS[0]), None)
    if prevue is not None:
        e = etapes[prevue]
        m["etapes"] = [*etapes[:prevue], {**e, "force": min(3, e["force"] + 1)}, *etapes[prevue + 1:]]
        return
    dehors = convoiteux(c, x["proprio"], x["quoi"]) if _vivant(c, x["proprio"]) else []
    if dehors and not m.get("attaquant"):   # personne ne serait venu ; maintenant, si
        m["attaquant"] = dehors[0]
        fin = next((j for j, e in enumerate(etapes) if j >= i and e and e["moment"] == "arrivee"), len(etapes))
        m["etapes"] = [*etapes[:fin], _scene(c, "dehors", m["niveau"], T.force(c, m["niveau"], m["onu"])), *etapes[fin:]]


def _detourner(c, x):
    """On ne reviendra pas les rendre : l'ordre est tombé, et les caisses sont encore là."""
    n, g, proprio = reste(c), x["quoi"], _vivant(c, x["proprio"])
    c.vie.pop("convoi")
    if not n:
        return
    arme = QUOI[g].get("regime")
    gardees = _s_armer(c, x, n) if arme else n
    F.commettre(c, "vol", QUOI[g]["poids"] + 5, f"avoir détourné toute une cargaison : {nom(g)}", envers=proprio, temoins=list(c.equipage), preuve=90)
    if proprio:
        T.lier(c, proprio, -30)
    if not arme:
        gain = n * QUOI[g]["prix"]
        c.encaisser(gain)
        c.noter(f"Plus personne n'attend les {n} caisses : vous les vendez sans facture, {gain} crédits.")
        return
    c.noter(f"Plus personne n'attend les {n} caisses : elles sont à vous. " + (f"La soute en cache {gardees}. Les autres partent dans le vide. " if gardees < n else "") + "Tapez armurerie.")


def arriver(c):
    """Au port où l'on attendait les caisses, mais par un autre chemin : on les remet quand même, sans être payé."""
    from . import insoumission as INS
    e = INS.etat(c)
    if e and _attendue(c, e["ordre"]) and e["ordre"]["vers"] == c.lieu:
        _decouvrir(c, cargaison(c))
        return terminer(c, e["ordre"])
    return None


def peser(c):
    """Sur le quai, avant d'être payé : une cargaison ordinaire est comptée par ceux qui l'attendaient."""
    x = cargaison(c)
    if not x or x["type"] == "armes" or not _attendue(c, c.mission["contenu"]):
        return
    parties = sum(p["nombre"] for p in x["pertes"] if p["comment"] != "choix")   # un choix fait en route est déjà compté
    if parties:
        c.mission["manque"] = 1 - (1 - c.mission.get("manque", 0)) * (1 - parties / x["total"])
        for phrase in _decouvrir(c, x):
            c.noter(phrase)


def terminer(c, m):
    """La remise est faite. Une phrase pour le journal, ou None."""
    if not _attendue(c, m):
        return None
    x, n = cargaison(c), reste(c)
    c.vie.pop("convoi")
    s, proprio = c.societe, _vivant(c, x["proprio"])
    if x["type"] != "armes":   # rien à raconter si tout s'est bien passé
        return None if n else "Vous arrivez la soute vide. On regarde les sangles, puis vous."
    if not n:
        return "Vous arrivez la soute vide. On vous fait raconter trois fois, dans trois bureaux."
    if m["demonter"] and proprio and n == x["total"] and W.titre(s, proprio, x["quoi"]):
        fait = W.rendre(s, c.monde, proprio, x["quoi"])
        if fait:
            return f"{H.maj(fait['texte'])}. Vous étiez l'un des témoins."
    return f"{n} caisse{'s' if n > 1 else ''} sur {x['total']} remise{'s' if n > 1 else ''} : {nom(x['quoi'])}."


# --- L'écran ---------------------------------------------------------------------------------
def compter(c):
    """Le commandant ouvre les caisses. Le chiffre est juste ; celui qui tient la clé se sait soupçonné."""
    x = cargaison(c)
    if not c.mission:
        raise Interdit("On compte en route, pas devant les dockers.")
    if x.get("compte") == c.jour:
        raise Interdit("Vous avez déjà compté aujourd'hui.")
    x["compte"] = c.jour
    if x["cle"] in c.equipage:
        c.equipage[x["cle"]]["confiance"] = max(0, c.equipage[x["cle"]]["confiance"] - 20)
    r = _decouvrir(c, x)
    texte = " ".join(["Vous ouvrez les caisses une à une.", *(r or ["Le compte y est."])])
    c.noter(texte)
    return texte


def ecran(c):
    x = cargaison(c)
    lignes = [f"Au registre : {registre(c)} caisses sur {x['total']}, des {nom(x['quoi'])}."]
    armes = x["type"] == "armes"
    lignes.append(f"{'Seconde clé' if armes else 'Clé de la soute'} : {x['cle']}." if x["cle"] in c.equipage else "Les deux clés sont à votre cou." if armes else "La clé de la soute est à votre cou.")
    lignes += [f"  Jour {p['jour']} : {p['nombre']} de moins." for p in x["pertes"] if p["su"]]
    offre = x.get("remise_proposee")
    if offre and _vivant(c, offre["a"]):
        # La demande radio ne révèle ni le commanditaire ni sa position.
        lignes.append(f"Pour confirmer la remise au quai du demandeur, tapez cargaison remettre {offre['reference']}.")
    return "\n".join([*lignes, "Le registre dit ce que l'on a écrit. Pour en être sûr : cargaison compter."])


def commande(c, cmd, args):
    if cmd != "cargaison":
        return None
    if not cargaison(c):
        raise Interdit("On ne vous a rien confié de tel.")
    if len(args) == 2 and args[0].lower() == "remettre":
        return remettre_caisses(c, args[1])
    if args and args[0].lower() != "compter":
        raise Interdit("Exemples : cargaison, cargaison compter.")
    return compter(c) if args else ecran(c)
