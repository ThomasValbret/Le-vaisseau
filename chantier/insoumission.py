"""Ne pas suivre les ordres : mettre le cap ailleurs, au port ou en plein vol.

Rien ne l'interdit. Mais le bord a un avis : presque personne ne veut déserter au milieu de l'espace, surtout sous un
capitaine que l'on connaît à peine. On passe outre ; ceux qui s'y opposaient perdent confiance, et allegeance.py en tire
les suites, jusqu'à la révolte. L'ordre, lui, tient encore jusqu'à son terme : tant qu'il n'est pas passé, on peut y
revenir. Après, l'absence du vaisseau se remarque, et c'est une désertion : voir fautes.py.
"""

from math import ceil

from societe.catalogue import OU

from . import allegeance as A
from . import armurerie as AM
from . import contenu as C
from . import convoitises as CV
from . import fautes as FA
from . import histoire as H
from . import navigation as NAV
from . import occasions as OC
from . import plis as PL
from . import propulsions as PR
from . import travaux as T
from .vaisseau import Interdit

SEUIL = 750          # loyauté qu'il faut pour suivre le capitaine contre un ordre
DANS_LE_VIDE = 100   # et de plus en plein vol : personne ne peut descendre
VETERAN = 20         # de moins par mission faite ensemble
VETERAN_MAX = 260
DEJA = 150           # de moins quand on a déjà déserté avec lui
IMPAYE = 80          # de moins quand les paies n'arrivent plus
PAYS = 120           # de moins quand on rentre chez soi
FORCE = 350          # de moins quand l'ordre ne peut pas être tenu
MOIS = 30            # jours entre deux pertes de confiance, tant que l'on tourne le dos à l'ordre
USURE = 20
TERME = 30           # jours de retard que l'on vous passe
AIDE = """ORDRES    cap                                 l'ordre en cours, et ce qu'en pense le bord
          cap LIEU                            ce que coûterait d'aller ailleurs, et qui s'y oppose
          cap LIEU confirmer                  y aller quand même, au port comme en vol
          cap ordres                          revenir à l'ordre abandonné, tant qu'il est temps"""


def etat(c):
    """L'ordre abandonné, tant qu'il tient encore : {ordre, jour, terme, contre, force, reste}, ou None."""
    return c.vie.get("cap")


def _commande(c, m):
    """Quelqu'un attend-il vraiment ce vaisseau à l'arrivée ?"""
    return bool(m) and not m.get("de_son_chef") and (c.allegeance["statut"] in ("onu", "service") or m["id"] == "contrat")


def ordre(c):
    """La mission que l'on nous a confiée, suivie ou non ; None pour un vaisseau qui n'obéit à personne."""
    if etat(c):
        return etat(c)["ordre"]
    m = c.mission["contenu"] if c.mission else _confiee(c)
    return m if _commande(c, m) else None


def _confiee(c):
    """La prochaine mission, sans tenir compte du cap que l'on vient de choisir soi-même."""
    cap = c.choisie
    if not (cap or {}).get("de_son_chef"):
        return c.mission_suivante()
    c.choisie = cap["laisse"]
    m, c.choisie = c.mission_suivante(), cap
    return m


def attendue(c):
    """Au port, l'ordre abandonné que l'on peut encore remplir d'ici."""
    e = etat(c)
    return {**e["ordre"], "de": c.lieu, "embarquee": True} if e and e["ordre"]["vers"] != c.lieu else None


# --- L'avis du bord ----------------------------------------------------------------------
def intenable(c, m):
    """Ce qui empêche vraiment de remplir cet ordre, ou None."""
    if c.mission:
        reste = c.mission["duree"] - c.mission["jours"]
        return "les vivres ne dureront pas jusque-là" if c.mission["contenu"]["vers"] == m["vers"] and c.autonomie(m) < reste else None
    p = PR.plan(c, {**m, "de": c.lieu}, etapes=False)
    return None if p and not p["refus"] else "aucune route n'y mène avec ce vaisseau"


def avis(c, vers, raison=None):
    """{nom: (suit-il, ce qu'il en dit)} : chacun selon sa loyauté, son pays, ses paies, et le chemin fait ensemble."""
    m, r = ordre(c), {}
    if not m or m["vers"] == vers or etat(c):
        return r   # une fois l'ordre abandonné, changer encore de cap n'en fait pas des déserteurs une seconde fois
    deja = any(f["sorte"] == "desertion" and f["qui"] == c.capitaine["nom"] for f in FA.etat(c)["fautes"])
    for n, f in c.equipage.items():
        pays, missions = H.origine(c.monde, n), f.get("service", {}).get("missions", 0)
        ensemble = min(VETERAN_MAX, VETERAN * missions)
        poids = {"force": FORCE if raison else 0, "pays": PAYS if pays != "ONU" and C.LIEUX[vers]["faction"] == pays else 0, "paie": IMPAYE if c.arrieres else 0,
                 "rancune": c.monde["hostilite"][H.paire(pays, "ONU")] if c.onu and pays != "ONU" else 0, "deja": DEJA if deja else 0}
        manque = SEUIL + (DANS_LE_VIDE if c.mission else 0) - ensemble - sum(poids.values()) - A.loyaute(c, n)
        if manque <= 0:
            fort = max(poids, key=poids.get)
            r[n] = True, {"force": "« Cet ordre, personne ne pourrait le tenir. »", "pays": "« C'est chez moi. Je ne dirai rien. »", "paie": "« Ils ne nous paient plus. Qu'ils attendent. »", "rancune": "« Je n'ai jamais aimé leurs ordres. »",
                          "deja": "« Nous l'avons déjà fait. »"}[fort] if poids[fort] else "« Je vous suis. »", 0
        else:
            dit = "« Déserter ici, au milieu de rien ? Où descendrait-on ? »" if c.mission and not missions else "« Je n'ai pas signé pour déserter. »" if missions < 3 else "« Après tout ce chemin, vous nous feriez déserteurs. »"
            r[n] = False, dit, min(300, 60 + ceil(manque / 2))
    return r


def _perdre(c, noms):
    for n, perte in noms.items():
        if n in c.equipage:
            c.equipage[n]["confiance"] = max(0, c.equipage[n]["confiance"] - perte)


# --- Aller ailleurs ----------------------------------------------------------------------
def _libre(c, vers):
    ici = c.mission["contenu"] if c.mission else {"de": c.lieu}
    garde = {k: ici[k] for k in ("passagers", "personnes", "fret", "evenement") if k in ici}
    return {**garde, "id": "libre", "type": "libre", "titre": f"Cap sur {vers}, de votre propre chef", "de": ici["de"], "vers": vers, "delai": 60, "indemnite": 0, "ordre": "Personne ne vous y attend.", "etapes": [], "de_son_chef": True}


def _verifier(c, vers):
    lieu = next((l for l in C.LIEUX if l.lower() == vers.lower()), None)
    if not lieu:
        raise Interdit("Ports : " + ", ".join(C.LIEUX) + ".")
    if not c.mission and lieu == c.lieu:
        raise Interdit("Vous y êtes déjà.")
    if c.mission:
        q = c.vie.get("quarts") or {}
        if not q.get("voyage"):
            raise Interdit("Décidez d'abord de ce qui vous attend.")
        if q["voyage"].get("but") == "passage":
            raise Interdit("Un détour est en cours : finissez-le d'abord.")
        if c.mission["contenu"]["vers"] == lieu:
            raise Interdit("C'est déjà votre route.")
    return lieu


def _route(c, m):
    """Le plan pour y aller, calculé d'ici. Interdit si aucun vol n'est possible."""
    if c.mission:
        return NAV.droit(c, m)
    p = c.plan(m)
    if not p or p["refus"]:
        raise Interdit(f"Aucune route ne mène d'ici à {m['vers']}" + (f" : {p['refus']}." if p else "."))
    return p


def aller(c, vers):
    """Met le cap ailleurs, contre l'ordre s'il y en a un. Rend une phrase."""
    vers = _verifier(c, vers)
    m = ordre(c)
    if m and m["vers"] == vers and (etat(c) or not c.mission):
        return revenir(c)
    nouvelle = _libre(c, vers)
    plan = _route(c, nouvelle)
    if not c.mission:   # rien n'est fait tant que l'on n'est pas parti
        c.choisie = {**nouvelle, "laisse": c.choisie["laisse"] if (c.choisie or {}).get("de_son_chef") else c.choisie}
        return f"Prochain départ : {vers}. " + ("L'ordre ne sera abandonné qu'en larguant les amarres. " if m else "") + "Pour y renoncer : cap ordres."
    if m and not etat(c):
        voyage, i = c.vie["quarts"]["voyage"], c.mission["etape"]
        _abandonner(c, m, vers, {"etapes": list(m["etapes"][i:]), "jours": voyage["jours"], "but": voyage["but"]})
    avant = c.mission["contenu"]
    if etat(c) and etat(c)["ordre"] is not avant and avant["id"] == "contrat":   # un travail accepté depuis, abandonné lui aussi
        T.lier(c, avant["client"], -T.CONTACT)
    c.mission["contenu"] = {**nouvelle, "etapes": list(avant["etapes"][:c.mission["etape"]])}
    NAV.changer(c, plan)
    c.vie["quarts"]["voyage"] = {"jours": max(1, c.mission["duree"] - c.mission["jours"]), "fini": True, "but": "arrivee"}
    return f"Cap sur {vers} : {c.mission['duree'] - c.mission['jours']} jours."


def _abandonner(c, m, vers, reste, force=None):
    force = force or intenable(c, m)
    tous = avis(c, vers, force)
    contre = {n: perte for n, (suit, _, perte) in tous.items() if not suit}
    prevu = c.mission["duree"] - c.mission["jours"] if c.mission else (PR.plan(c, {**m, "de": c.lieu}, etapes=False) or {}).get("jours") or m.get("delai", 60)
    c.vie["cap"] = {"ordre": m, "jour": c.jour, "terme": c.jour + max(prevu, 0 if c.mission else m.get("delai", 60)) + TERME, "contre": contre, "force": bool(force), "reste": reste}
    _perdre(c, contre)
    if contre:
        A.grief(c, "desertion", f"vous tournez le dos à l'ordre « {m['titre']} »", contre)
    c.noter(f"L'ordre « {m['titre']} » est abandonné. On vous attend encore {OU[m['vers']]} jusqu'au jour {c.vie['cap']['terme']}." + (f" {len(contre)} personne(s) s'y opposaient." if contre else ""))


def partir(c, m):
    """On largue les amarres, de son propre chef ou pour reprendre un ordre abandonné. Rend la mission, prête."""
    if m.get("de_son_chef"):
        c.choisie = m.get("laisse")
        laisse = ordre(c)
        if laisse and not etat(c):
            _abandonner(c, laisse, m["vers"], None)
            c.vie["cap"]["ordre"] = c._distribuer(OC.preparer(c, AM.preparer(c, CV.embarquer(c, PL.embarquer(c, laisse)))))   # le pli est à bord : on peut encore le porter
        c.choisie = None
        return {k: x for k, x in m.items() if k != "laisse"}
    _rendre(c)
    return {k: x for k, x in m.items() if k not in ("embarquee", "troncons", "ua", "sort")}


def _rendre(c):
    """L'ordre est repris : ceux qui s'y tenaient retrouvent une part de leur confiance."""
    e = c.vie.pop("cap")
    _perdre(c, {n: -(perte // 2) for n, perte in e["contre"].items()})
    for n in e["contre"]:
        if n in c.equipage:
            c.equipage[n]["confiance"] = min(1000, c.equipage[n]["confiance"])
    c.griefs = [g for g in c.griefs if g["sorte"] != "desertion"]
    c.noter(f"Nous reprenons l'ordre « {e['ordre']['titre']} ».")
    return e


def revenir(c, crise=False):
    """Reprend l'ordre abandonné. crise : c'est l'équipage qui l'exige, au milieu d'une révolte."""
    if not c.mission:
        if not (c.choisie or {}).get("de_son_chef"):
            raise Interdit("Vous n'avez tourné le dos à aucun ordre." if not etat(c) else "L'ordre est déjà votre prochain départ.")
        c.choisie = c.choisie["laisse"]
        return f"Prochain départ : {c.mission_suivante()['vers']}, comme prévu."
    e, m = etat(c), c.mission
    if not e:
        raise Interdit("Vous n'avez tourné le dos à aucun ordre.")
    if not crise:
        _verifier(c, e["ordre"]["vers"])
    reste = e["reste"] or {"etapes": list(e["ordre"]["etapes"]), "jours": max(1, (m["duree"] - m["jours"]) // 2), "but": "arrivee"}
    contenu = {k: x for k, x in e["ordre"].items() if k not in ("troncons", "ua")}
    plan = NAV.droit(c, contenu)
    _rendre(c)
    m["contenu"] = {**contenu, "de": m["contenu"]["de"], "etapes": [*m["contenu"]["etapes"][:m["etape"] + crise], *reste["etapes"]]}
    NAV.changer(c, plan)
    m["reprise"] = {"jours": max(1, min(reste["jours"], m["duree"] - m["jours"])), "but": reste["but"]}
    if not crise:   # sinon le choix que l'on vient de faire s'en charge
        m["etape"] -= 1
        c.vie["quarts"]["voyage"] = None
        c._avancer()
    return f"Cap sur {contenu['vers']} : {m['duree'] - m['jours']} jours."


# --- Le temps qui passe ------------------------------------------------------------------
def jour(c):
    """Chaque jour où l'on tourne le dos à un ordre."""
    e = etat(c)
    if not e:
        return
    if (c.jour - e["jour"]) % MOIS == 0:
        _perdre(c, dict.fromkeys(e["contre"], USURE))
    if c.jour <= e["terme"]:
        return
    m = c.vie.pop("cap")["ordre"]
    avant = sum(f["sorte"] == "desertion" and f["qui"] == c.capitaine["nom"] for f in FA.etat(c)["fautes"])
    gravite = (55 if c.onu and m["id"] != "contrat" else 30) + 25 * avant - (25 if e["force"] else 0)
    client = m.get("client") if m.get("client") in c.societe["orgs"] else None
    f = FA.commettre(c, "desertion", gravite, f"avoir abandonné l'ordre « {m['titre']} »", envers=client, temoins=list(c.equipage), preuve=100)
    c.noter(FA.apprendre(c, f, f"votre absence {OU[m['vers']]}"))
    _perdre(c, {n: perte // 2 for n, perte in e["contre"].items()})


def arriver(c):
    """Au port où l'ordre envoyait, par un autre chemin : il n'y a plus rien à reprocher."""
    if etat(c) and etat(c)["ordre"]["vers"] == c.lieu:
        _rendre(c)


# --- L'écran -----------------------------------------------------------------------------
def voix(c, vers):
    """[(nom, suit-il, ce qu'il dit)] : ce que le bord répond, à qui le demande."""
    m = ordre(c)
    return [(n, suit, dit) for n, (suit, dit, _) in sorted(avis(c, vers, m and intenable(c, m)).items(), key=lambda x: (x[1][0], x[0]))]


def ecran(c, vers=None):
    m, e = ordre(c), etat(c)
    lignes = [f"Ordre en cours : {m['titre']}, {OU[m['vers']]}." if m else "Personne ne vous donne d'ordre."]
    if e:
        lignes.append(f"Vous lui tournez le dos depuis le jour {e['jour']}. On vous attend jusqu'au jour {e['terme']} ; après, ce sera une désertion. Y revenir : cap ordres.")
    if vers is None:
        ailleurs = [l for l in C.LIEUX if l != (c.mission["contenu"]["vers"] if c.mission else c.lieu) and not (m and l == m["vers"])]
        return "\n".join([*lignes, "Aller ailleurs : " + ", ".join(f"cap {l}" for l in ailleurs) + "."])
    vers = _verifier(c, vers)
    p = _route(c, _libre(c, vers))
    lignes.append(f"Cap sur {vers} : {PR.PROPULSIONS[p['moteur']]['nom'].lower()}, {p['jours']} jours, " + ", ".join(f"{n:.0f} t {PR.nom_carburant(k)}" for k, n in p["tonnes"].items()) + ".")
    gens = voix(c, vers)
    contre = [x for x in gens if not x[1]]
    if gens:
        lignes.append(f"{len(contre)} sur {len(gens)} s'y opposent." if contre else "Personne ne s'y oppose.")
        lignes += [f"  {n:12} {dit}" for n, _, dit in gens]
    return "\n".join([*lignes, f"Le choix reste le vôtre : cap {vers} confirmer."])


def vue(c):
    """Pour la page : l'ordre en cours, ce qu'il en reste si on lui tourne le dos, et où l'on peut aller sans lui."""
    m, e = ordre(c), etat(c)
    ici = c.mission["contenu"]["vers"] if c.mission else c.lieu
    return {"ordre": m and {"titre": m["titre"], "vers": m["vers"]}, "terme": e and e["terme"], "libre": bool((c.mission["contenu"] if c.mission else c.choisie or {}).get("de_son_chef")),
            "caps": [l for l in C.LIEUX if l != ici and not (m and l == m["vers"])]}


def commande(c, cmd, args):
    if cmd != "cap":
        return None
    if not args:
        return ecran(c)
    if args[0].lower() == "ordres":
        return revenir(c)
    return aller(c, args[0]) if args[1:2] == ["confirmer"] else ecran(c, args[0])
