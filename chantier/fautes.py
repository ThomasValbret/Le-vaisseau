"""Ce que le capitaine a fait, et qui finira peut-être par l'apprendre.

Une faute a une gravité de 1 à 100, des témoins à bord, des complices dehors, des gens qu'elle lèse, et des traces.
Tant que personne ne parle, il ne se passe rien. Un témoin déçu, un complice fâché, une victime obstinée ou un
simple contrôle suffisent. Une faute sue abîme la réputation ici ; la sanction de carrière est prononcée ailleurs :
elle lit `apprises(c)`, puis appelle `juger(c, id, peine)`.
"""

from societe import catalogue as O
from societe import habitats as B

from . import histoire as H
from . import temoignages as TEM

PALIERS = ((25, "légère"), (50, "sérieuse"), (75, "grave"), (101, "impardonnable"))  # au-dessous de chaque seuil
SORTES = {"mensonge": "information falsifiée", "trahison": "mission trahie", "traite": "personne vendue", "corruption": "argent reçu", "contrebande": "marchandise interdite", "fuite": "secret livré", "vol": "bien détourné",
          "arme": "arme cachée", "usurpation": "fausse identité", "reserve": "devoir de réserve", "violence": "violence inutile", "abus": "abus d'autorité", "justice": "justice rendue sans droit", "desertion": "ordre abandonné",
          "tir_ami": "tir sur les nôtres", "tir_neutre": "tir sur un neutre"}
DECU = 420          # confiance au-dessous de laquelle un témoin finit par parler
OUBLI = 120         # mois au bout desquels plus personne ne cherche
GARDEES = 60


def etat(c):
    """Ce que ce capitaine traîne avec lui. Rangé dans la société, donc dans la sauvegarde."""
    return c.societe.setdefault("capitaine", {"numero": 0, "fautes": [], "occasions": [], "vues": {}, "calme": 0, "detenus": [], "soute": {}, "acces": {}, "paroles": {}, "pretexte": None})


def numero(c):
    e = etat(c)
    e["numero"] += 1
    return e["numero"]


def palier(gravite):
    return next(nom for seuil, nom in PALIERS if gravite < seuil)


def commettre(c, sorte, gravite, texte, envers=None, complice=None, temoins=None, preuve=40, fait=None):
    """Une faute de plus, encore secrète. Rend sa fiche.

    texte : ce qui a été fait, sans sujet (« avoir vendu un prisonnier »). envers, complice : organismes. temoins : noms, ou None
    pour ceux qui étaient forcément là. preuve : de 0 à 100, ce qui reste d'écrit. fait : le mensonge du monde que cette faute recouvre."""
    f = {"id": numero(c), "sorte": sorte, "gravite": max(1, min(100, round(gravite))), "texte": texte, "jour": c.jour, "lieu": c.lieu, "qui": c.capitaine["nom"], "envers": envers, "complice": complice,
         "temoins": _temoins(c) if temoins is None else [n for n in temoins if n in c.equipage], "preuve": max(0, min(100, preuve)), "fait": fait, "sue": None, "par": None, "peine": None}
    anciennes = etat(c)["fautes"]
    for sortie in anciennes[:max(0, len(anciennes) + 1 - GARDEES)]:
        TEM.reprendre_faute(c, sortie)
    etat(c)["fautes"] = [*anciennes, f][-GARDEES:]
    TEM.archiver_faute(c, f, "commission")
    return f


def _temoins(c):
    """Le second et les transmissions voient presque tout ; un autre passait par là."""
    postes = [c.postes[p] for p in ("second", "transmissions", "securite") if c.postes.get(p) in c.equipage]
    autres = sorted(n for n in c.equipage if n not in postes)
    hasard = [autres[H.tirage(c.graine, "temoin", c.jour, etat(c)["numero"]) % len(autres)]] if autres else []
    return list(dict.fromkeys([*postes, *hasard]))


# --- Comment cela se sait ----------------------------------------------------------------
def sources(c, f):
    """[(chance par mois sur 1000, qui parle)] : le détail du risque. Le joueur ne le voit jamais tel quel."""
    s, r = c.societe, []
    for n in f["temoins"]:
        p = c.equipage.get(n)
        if p is None:  # parti, il n'a plus rien à perdre
            r.append((9, n))
        elif p["confiance"] < DECU:
            r.append((round((DECU - p["confiance"]) / 8), n))
    x = f["complice"]
    if x in s["orgs"]:
        fache = max(0, -c.contacts.get(x, 0))
        r.append((round(2 + fache / 4 + (s["orgs"][x]["franchise"] - 40) / 12), O.org(s, x).nom))
    v = f["envers"]
    if v in s["orgs"]:
        r.append((round(s["orgs"][v]["influence"] * f["preuve"] / 400), O.org(s, v).nom))
    r.append((round(f["preuve"] / 12), "un contrôle des registres"))
    age = (c.jour - f["jour"]) / H.MOIS
    return [(max(0, round(n * (1 - age / OUBLI))), qui) for n, qui in r if n > 0]


def mois(c):
    """Chaque mois, quelqu'un parle, ou non. Rend des phrases pour le journal."""
    lignes = []
    for f in etat(c)["fautes"]:
        if f["sue"] is not None or f["fait"] is not None and _mensonge_su(c, f, lignes):
            continue
        hasard = H.tirage(c.graine, "faute", f["id"], c.monde["mois"]) % 1000
        for n, qui in sources(c, f):
            if hasard < n:
                lignes.append(apprendre(c, f, qui))
                break
            hasard -= n
    return lignes


def _mensonge_su(c, f, lignes):
    """Un mensonge public suit l'histoire du monde : c'est elle qui décide du jour où il se découvre."""
    n = next((n for n in c.monde["faits"] if n["id"] == f["fait"]), None)
    if n and n.get("secret"):
        return True
    if n:
        lignes.append(apprendre(c, f, H.LE.get(n["g"], "le port trompé"), annoncer=False))
    return True


def apprendre(c, f, par, annoncer=True):
    """La faute est sue. Les gens lésés, puis tous les autres, revoient ce qu'ils pensaient du vaisseau. Rend une phrase."""
    from . import travaux as T
    TEM.reprendre_faute(c, f)
    f["sue"], f["par"] = c.jour, par
    TEM.archiver_faute(c, f, "divulgation")
    g, s = f["gravite"], c.societe
    if annoncer:
        lieu = O.org(s, f["envers"]).lieu if f["envers"] in s["orgs"] else f["lieu"]
        B.fait(s, c.monde, "faute", lieu, f"on reproche à La Parole d'{f['texte']}", du_bord=True)
    if f["envers"] in s["orgs"]:
        T.lier(c, f["envers"], -round(g / 3))
        lieu = O.FACTION.get(O.org(s, f["envers"]).lieu)
        if lieu and lieu != "ONU":
            c.relations[lieu] -= round(g / 12)
    if c.onu and f["qui"] == c.capitaine["nom"]:
        c.relations["ONU"] -= max(1, round(g / 14))
    for n, p in c.equipage.items():
        if n not in f["temoins"]:
            p["confiance"] = max(0, p["confiance"] - round(g / 3))
    if f["sorte"] == "abus":
        from . import effectifs as EF
        EF.trahi(c, f)
    return f"Cela se sait : on reproche à {f['qui']} d'{f['texte']}. Cela vient de {par}. Faute {palier(g)}."


def apprises(c):
    """Les fautes sues et pas encore jugées de ce capitaine : ce que lit la sanction."""
    return [{k: f[k] for k in ("id", "sorte", "gravite", "texte", "par", "envers")} | {"jour": f["sue"]} for f in etat(c)["fautes"] if f["sue"] is not None and f["peine"] is None and f["qui"] == c.capitaine["nom"]]


def juger(c, id_, peine):
    """La sanction est tombée : on ne juge pas deux fois."""
    for f in etat(c)["fautes"]:
        if f["id"] == id_:
            TEM.reprendre_faute(c, f)
            f["peine"] = peine
            TEM.archiver_faute(c, f, "jugement")
            return f
    return None


# --- Ce que cela change dans le monde -----------------------------------------------------
def _borne(v, bas=0, haut=100):
    return round(min(haut, max(bas, v)), 2)


def peser(c, gagnant, perdant, force, techno=None, ressource=None, lieu=None):
    """Le même acte ne change pas la même chose selon à qui il profite : un État y gagne du pouvoir, une compagnie de l'argent, un
    laboratoire un savoir, un média du silence. Rend des phrases que le capitaine peut entendre."""
    s, m, r = c.societe, c.monde, []
    if gagnant in s["orgs"]:
        e, x = s["orgs"][gagnant], O.org(s, gagnant)
        k = O.pluriel(x)
        if techno:
            connus = s["savoirs"].setdefault(techno, {})
            connus[gagnant] = max(connus.get(gagnant, 0), min(100, 50 + 12 * force))
            r.append(f"{H.maj(x.nom)} {'savent' if k else 'sait'} désormais ce qu'{'ils ne devaient' if k else 'on ne devait'} pas savoir.")
        elif x.genre in ("etat", "parti", "cite", "onu"):
            e["influence"] = _borne(e["influence"] + 1.5 * force, 1, 95)
            r.append(f"{H.maj(x.nom)} {'pèsent' if k else 'pèse'} un peu plus lourd.")
        elif x.genre in ("corporation", "banque", "syndicat"):
            B.bourse(s, gagnant, 3 * force)
            r.append(f"{H.maj(x.nom)} s'{'enrichissent' if k else 'enrichit'}.")
        elif x.genre in ("media", "reseau", "culte"):
            e["opinion"] = _borne(e["opinion"] + 2 * force)
            p = s["peuples"][x.lieu]
            p["information"] = _borne(p["information"] - force)
            r.append(f"{H.maj(O.OU[x.lieu])}, on sait un peu moins bien ce qui est vrai.")
        else:
            e["influence"], e["opinion"] = _borne(e["influence"] + force, 1, 95), _borne(e["opinion"] + force)
    if perdant in s["orgs"]:
        e, x = s["orgs"][perdant], O.org(s, perdant)
        f, autre = O.FACTION.get(x.lieu), gagnant in s["orgs"] and O.FACTION.get(O.org(s, gagnant).lieu)
        if x.genre in ("corporation", "banque", "syndicat"):
            B.bourse(s, perdant, -3 * force)
        elif x.genre == "laboratoire":
            e["opinion"] = _borne(e["opinion"] - 2 * force)
            B.bourse(s, perdant, -force)
        else:
            e["influence"] = _borne(e["influence"] - force, 1, 95)
        if f and autre and f != autre and force >= 2:
            H.modifier(m, H.paire(f, autre), force)
    if ressource and lieu and ressource in s["stocks"].get(lieu, {}):
        s["stocks"][lieu][ressource] = _borne(s["stocks"][lieu][ressource] - 4 * force)
        r.append(f"{H.maj(O.OU[lieu])}, il en manquera ({ressource}).")
    return r


# --- Ce que le capitaine peut y faire ------------------------------------------------------
def secretes(c):
    return [f for f in etat(c)["fautes"] if f["sue"] is None and f["qui"] == c.capitaine["nom"]]


def bruit(c, f):
    """Ce que le capitaine devine du danger, en mots."""
    n = sum(x for x, _ in sources(c, f))
    return "personne n'en parle" if n < 6 else "quelques regards" if n < 16 else "on en parle à table" if n < 35 else "tout le bord attend que cela sorte"


def _secrete(c, id_):
    from .vaisseau import Interdit
    f = next((f for f in secretes(c) if f["id"] == id_), None)
    if not f:
        raise Interdit("Aucune faute secrète ne porte ce numéro. Tapez fautes.")
    return f


def avouer(c, id_):
    """Dire soi-même ce que l'on a fait. C'est moins grave, et le bord s'en souvient."""
    f = _secrete(c, id_)
    TEM.reprendre_faute(c, f)
    f["gravite"] = max(1, round(f["gravite"] * 0.6))
    TEM.archiver_faute(c, f, "aveu")
    if f["fait"] is not None:
        n = next((n for n in c.monde["faits"] if n["id"] == f["fait"]), None)
        if n:
            n["secret"] = False
    phrase = apprendre(c, f, "votre propre aveu")
    for p in c.equipage.values():
        p["confiance"] = min(1000, p["confiance"] + 45)
    return phrase


def prix_du_silence(c, f):
    return 40 * f["gravite"] + 10 * f["preuve"]


def etouffer(c, id_):
    """Payer pour que les traces disparaissent. Les témoins, eux, comprennent."""
    from .vaisseau import Interdit
    f = _secrete(c, id_)
    prix = prix_du_silence(c, f)
    if prix > c.credits:
        raise Interdit(f"Il faut {prix} crédits, vous en avez {c.credits}.")
    if not f["preuve"]:
        raise Interdit("Il ne reste rien d'écrit. Il ne reste que des gens.")
    TEM.reprendre_faute(c, f)
    c.credits -= prix
    f["preuve"] = 0
    f["gravite"] = min(100, f["gravite"] + 5)
    TEM.archiver_faute(c, f, "etouffement")
    for n in f["temoins"]:
        if n in c.equipage:
            c.equipage[n]["confiance"] = max(0, c.equipage[n]["confiance"] - 25)
    return f"{prix} crédits, et les registres n'ont jamais existé. Ceux qui savent ont vu passer l'argent."



def aptitude(c, competence):
    """De 0 à 1 : la meilleure personne du bord pour cela, capitaine compris."""
    from . import personnel as P
    if hasattr(P, "aptitude"):  # l'équipage détaillé, quand il est là
        return P.aptitude(c, competence)
    if competence == "charisme":
        return 0.3 + (H.tirage(c.graine, "charisme", c.capitaine["nom"]) % 41) / 100
    metiers = {"negociation": ("negociation", "intendance"), "communication": ("transmissions",), "politique": ("negociation",), "informatique": ("piratage", "transmissions"), "furtivite": ("piratage", "securite"),
               "recherche": ("science",), "medecine": ("medecine",), "droit": ("negociation", "intendance"), "histoire_terrienne": ("science",)}.get(competence, (competence,))
    gens = [p["competence"] / 1000 * (1 if p["specialite"] == metiers[0] else 0.7) for p in (c.capitaine, *c.equipage.values()) if p["specialite"] in metiers and p.get("repos", 0) <= c.jour]
    return max(gens, default=0.15)


AIDE = """\
FAUTES    fautes                              ce que vous cachez, ce que l'on sait, ce qui a été jugé
          avouer N | etouffer N               le dire vous-même, ou payer pour effacer les traces"""


def ecran(c):
    lignes = ["Ce que vous avez fait et que l'on ignore encore :"]
    lignes += [f"  {f['id']:3}. avoir {f['texte'].removeprefix('avoir ')} ({SORTES[f['sorte']]}, faute {palier(f['gravite'])}) : {bruit(c, f)}. Effacer les traces : {prix_du_silence(c, f)} crédits." for f in secretes(c)] or ["  Rien."]
    sues = [f for f in etat(c)["fautes"] if f["sue"] is not None and f["qui"] == c.capitaine["nom"]]
    if sues:
        lignes += ["Ce que l'on sait :", *(f"  avoir {f['texte'].removeprefix('avoir ')}, appris par {f['par']} ; {f['peine'] or 'pas encore jugé'}." for f in sues)]
    return "\n".join(lignes)


def commande(c, cmd, args):
    from .vaisseau import Interdit
    if cmd not in ("fautes", "avouer", "etouffer"):
        return None
    if cmd == "fautes":
        return ecran(c)
    if not args or not args[0].isdigit():
        raise Interdit(f"Exemple : {cmd} 3. Les numéros sont dans fautes.")
    return (avouer if cmd == "avouer" else etouffer)(c, int(args[0]))
