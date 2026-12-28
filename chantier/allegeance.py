"""Pour qui le vaisseau navigue : l'ONU, un autre camp, une lettre de course, ou personne.

On ne change pas de pavillon dans un menu tant que l'on sert l'ONU. Elle renvoie un capitaine
qu'elle ne croit plus, ou l'équipage se soulève. Les raisons sont celles que la partie a déjà
retenues : paies en retard, choix qui ont blessé, liens entre les gens, tort fait à leur pays.
"""

from societe import arsenal as W
from societe.catalogue import FACTION, OU, org

from . import contenu as C
from . import histoire as H
from . import personnes as PE

ALERTE_ONU, RENVOI_ONU = -5, -15   # crédits relationnels à l'ONU
RALLIEMENT = {"onu": 10, "service": 5, "corsaire": 0, "libre": -999}
MECONTENT, ENTRAINE = 300, 420     # confiance sous laquelle on se soulève, seul ou derrière un proche
BANDE, PART = 3, 0.25              # il faut au moins tant de gens, et cette part de l'équipage
REPIT = 360                        # jours entre deux révoltes
SURSIS, RAPPEL = 25, 7             # en route : jours entre l'alerte et la révolte, et dernier rappel avant elle
ESPOIR = 0.7                       # si ce que l'on endure tombe sous cette part du mal d'avant, on attend de voir
PATIENCE = 120                     # et l'on n'attend pas plus de jours que cela après l'alerte
ECOUTE = 60                        # confiance rendue par une première réunion ; la moitié à chaque suivante
RETENUE = 0.5                      # part de l'indemnité que l'on perd au plus si l'équipage arrive révolté
RANCUNE = -15                      # crédits relationnels sous lesquels un port vous ferme ses quais


def nouvelle():
    return {"statut": "onu", "camp": None, "depuis": 1, "fait": 0, "averti": False, "revolte": -REPIT}


def nom(c):
    s, camp = c.allegeance["statut"], c.allegeance["camp"]
    return {"onu": "vaisseau garant de l'ONU", "service": f"au service {H.DE.get(camp)}", "corsaire": f"corsaire {H.DE.get(camp)}", "libre": "sans pavillon", "pirate": "pirate, sous pavillon noir"}[s] + (", sous le drapeau de l'ONU" if c.allegeance.get("masque") else "")


def arme_refusee(c, lieu):
    """Ce port a signé un traité que le vaisseau viole au grand jour : voir armurerie."""
    return lieu != "Ceinture" and lieu in W.ports_fermes(c.societe, W.BORD)


def refuse(c, lieu):
    """Ce port est-il fermé au vaisseau ? La Ceinture ne refuse personne."""
    if arme_refusee(c, lieu):
        return True
    if c.allegeance.get("masque"):  # on vous croit encore de l'ONU
        return False
    if c.societe.get("capitaine", {}).get("acces", {}).get(lieu, -1) >= c.jour:  # accordé par radio, voir communications
        return False
    f, a = C.LIEUX[lieu]["faction"], c.allegeance
    if a["statut"] == "onu" or f in ("Ceinture", a["camp"]):
        return False
    return c.relations[f] < (0 if f == "ONU" else RANCUNE)


def servi(c):
    """La faction que l'on sert ; à défaut, la Ceinture, qui prend tout le monde."""
    return "ONU" if c.onu else c.allegeance["camp"] or "Ceinture"


def hostile(c, coque):
    """Un vaisseau de course s'en prend à tout le monde, sauf aux siens ; une patrouille, à qui son camp n'aime pas."""
    o = coque["proprio"]
    if o not in c.societe["orgs"] or org(c.societe, o).genre == "onu" and c.onu:
        return False
    camp = FACTION.get(org(c.societe, o).lieu)
    if camp and camp == c.allegeance["camp"]:
        return False
    return coque["metier"] == "rodeur" or c.relations.get(camp, 0) < 0


def ouverts(c):
    return [l for l in C.LIEUX if l != c.lieu and not refuse(c, l)]


def loyaute(c, nom):
    """La confiance, et ce que le caractère y ajoute ou en retire : on se soulève aussi par nature."""
    f = PE.de(c, nom)
    return f["confiance"] + PE.somme(f, "loyaute") // 3


# --- Les griefs --------------------------------------------------------------------------
def grief(c, sorte, texte, noms=None):
    """Ce que l'on reproche au capitaine. noms : ceux que cela touche, ou tout le bord."""
    c.griefs = [*c.griefs, {"jour": c.jour, "sorte": sorte, "texte": texte, "noms": sorted(noms) if noms else None}][-30:]


def griefs_de(c, personne):
    return [g for g in c.griefs if (g["noms"] is None or personne in g["noms"]) and c.jour - g["jour"] < 720]


def ceux_du_pays(c):
    """Chaque mois, ceux dont vous avez fait du tort au pays vous en veulent."""
    for f in C.FACTIONS:
        if c.relations[f] <= RANCUNE:
            noms = [n for n in c.equipage if H.origine(c.monde, n) == f]
            for n in noms:
                c.equipage[n]["confiance"] = max(0, c.equipage[n]["confiance"] - 25)
            if noms and not any(g["sorte"] == f for g in c.griefs if c.jour - g["jour"] < 360):
                grief(c, f, f"{H.LE[f]} ne vous pardonne pas, et les siens sont à bord", noms)


def mutins(c):
    """(meneur, ceux qui suivent). Un mécontent entraîne ses proches."""
    seuls = sorted((loyaute(c, n), n) for n in c.equipage if loyaute(c, n) < MECONTENT)
    if not seuls:
        return None, []
    meneur = min(seuls, key=lambda x: (-c.equipage[x[1]]["competence"], x[1]))[1]
    bande = {n for _, n in seuls}
    for cle, lien in c.vie["liens"].items():
        a, b = cle.split("|")
        for x, y in ((a, b), (b, a)):
            if x in bande and y in c.equipage and lien >= 20 and loyaute(c, y) < ENTRAINE:
                bande.add(y)
    return meneur, sorted(bande)


def _deserte(c, meneur):
    """L'ordre auquel le meneur veut que l'on revienne, ou None : celui que l'on a abandonné malgré lui."""
    x = c.vie.get("cap")
    return x["ordre"] if x and c.mission and meneur in x["contre"] else None


def exigence(c, meneur):
    """(statut, camp) voulu par le meneur, selon son pays et ses griefs."""
    if _deserte(c, meneur):   # il ne veut pas d'un autre drapeau : il refuse de déserter
        return None
    ici = c.allegeance["statut"], c.allegeance["camp"]
    pays, hostile = H.origine(c.monde, meneur), c.monde["hostilite"]
    ennemi = max((f for f in C.FACTIONS if f != "ONU"), key=lambda f: (hostile[H.paire("ONU", f)], f))
    paie = sum(g["sorte"] == "paie" for g in griefs_de(c, meneur))
    if paie >= 2:
        voulu = "pirate", None
    elif pays != "ONU" and hostile[H.paire("ONU", pays)] >= 40:
        voulu = "service", pays
    else:
        voulu = "corsaire", ennemi
    return None if voulu == ici else voulu


def _projet(voulu):
    if not voulu:
        return "un autre capitaine"
    statut, camp = voulu
    return {"service": f"que le vaisseau serve {H.LE.get(camp)}", "corsaire": f"une lettre de course {H.DE.get(camp)}", "pirate": "que le vaisseau ne serve plus personne"}[statut]


def _liste(noms):
    return noms[0] if len(noms) == 1 else ", ".join(noms[:-1]) + " et " + noms[-1]


def assez(c, bande):
    """Sont-ils assez nombreux pour prendre la passerelle ?"""
    return len(bande) >= max(BANDE, len(c.equipage) * PART)


# --- Les deux bascules ---------------------------------------------------------------------
def etape(c):
    """La révolte ou le renvoi qui attend ce voyage, ou None."""
    a = c.allegeance
    meneur, bande = mutins(c)
    if assez(c, bande) and c.jour - a["revolte"] >= REPIT:
        a["revolte"], a["gronde"] = c.jour, 0
        return _mutinerie(c, meneur, bande)
    if a["statut"] == "onu" and (c.relations["ONU"] <= RENVOI_ONU or c.vie.get("renvoi")):
        return _renvoi(c)
    return None


def _penurie(c):
    """Ce qui manque à tout le monde."""
    from . import eau as EAU
    r, gens = [], c.vie.get("sante", {}).get("gens", {})
    if any(gens[n]["nutrition"] < 700 for n in c.equipage if n in gens):
        r.append("on ne mange plus à sa faim")
    eau = EAU.autonomie(c) if EAU.actif(c) else None
    if eau is not None and eau < 10:
        r.append("l'eau manque")
    if c.arrieres:
        r.append("les paies n'arrivent plus")
    if c.vie["fatigue"] >= 35:
        r.append("on ne dort plus assez")
    if c.vie.get("cap"):
        r.append(f"on nous attend {OU[c.vie['cap']['ordre']['vers']]}, et nous allons ailleurs")
    return r


def causes(c):
    """Ce que le bord endure en ce moment : ce que l'on peut encore changer."""
    from . import vie as V
    retards = c.vie["retards"]
    oublis = sorted((k for k, x in retards.items() if x >= V.ALERTE), key=lambda k: ((V.TACHES[k]["suite"] or [""])[0] not in ("malade", "vivres", "use"), -retards[k], k))
    if not oublis:
        return _penurie(c)
    nom = V.TACHES[oublis[0]]["nom"].lower()
    return [*_penurie(c), f"{len(oublis)} travaux sont à l'abandon, dont celui-ci : {nom}" if len(oublis) > 1 else f"un travail est à l'abandon : {nom}"]


def mal(c):
    """Ce que le bord endure, en un nombre : il sert à voir si le capitaine y change quelque chose."""
    return sum(c.vie["retards"].values()) / 100 + 5 * len(_penurie(c))


def en_route(c):
    """Un jour de trajet. Le bord gronde, quelqu'un prévient le capitaine, et le temps passe : l'alerte, la révolte, ou None.

    Parler gagne quelques jours. Changer ce que l'on endure arrête le compte : la confiance, elle, revient lentement.
    """
    a = c.allegeance
    meneur, bande = mutins(c)
    if c.jour - a["revolte"] < REPIT:
        return None
    mieux = c.jour - a.get("alerte", -REPIT) <= PATIENCE and mal(c) < ESPOIR * a["mal"]
    if not assez(c, bande) or mieux:
        a["gronde"] = max(0, a.get("gronde", 0) - 1)   # on ne repart pas de zéro : une rechute vient plus vite
        return None
    a["gronde"] = a.get("gronde", 0) + 1
    if a["gronde"] > SURSIS and c.jour - a.get("alerte", -REPIT) >= RAPPEL:   # jamais sans avoir été prévenu
        a["revolte"], a["gronde"] = c.jour, 0
        return _mutinerie(c, meneur, bande)
    if c.jour - a.get("alerte", -REPIT) > SURSIS:
        a["alerte"], a["mal"], a["gronde"] = c.jour, round(mal(c), 1), min(a["gronde"], SURSIS // 2)
        return _alerte(c, bande)
    if a["gronde"] == SURSIS - RAPPEL + 1:
        a["rappel"] = f"On ne vous salue plus dans les coursives. Dans {RAPPEL} jours, il sera trop tard pour parler." + _plaintes(c)
        c.noter(a["rappel"])
    return None


def _plaintes(c):
    r = causes(c)
    return " Ce qui revient : " + " ; ".join(r) + "." if r else ""


def _alerte(c, bande):
    """Quelqu'un vient vous le dire tant qu'il est temps. Le second d'abord, s'il n'en est pas. Personne n'est nommé."""
    from . import dossiers as D
    from . import vie as V
    second, reste = c.postes.get("second"), SURSIS - c.allegeance["gronde"] + 1
    loyal = second if D.murmures(c, bande) else max((n for n in c.equipage if n not in bande), key=lambda n: (loyaute(c, n), n), default=None)
    dit = f"{loyal} demande à vous parler, et ferme la porte. " if loyal else "Un mot sans signature a été glissé sous votre porte. "
    texte = dit + f"« On parle de vous prendre la passerelle. Ils sont assez pour le faire. Vous avez {reste} jours, peut-être. »" + _plaintes(c) + " Un seul geste ne règle qu'une part du mal : les quarts, l'eau, les vivres et le repos se règlent aussi depuis le bord."
    ecoute = ECOUTE // 2 ** c.allegeance.get("ecoutes", 0)
    choix = [{"texte": "Réunir le bord, et écouter jusqu'au bout", "effets": {"apaiser": "ecouter", "confiance_tous": ecoute},
              "suite": "Personne ne parle, puis tout le monde. Vous notez." if ecoute >= ECOUTE else "On vous a déjà dit tout cela. On attend de voir."}]
    if "quarts" in c.vie:
        if any(x >= V.ALERTE for x in c.vie["retards"].values()):
            choix.append({"texte": f"Faire répartir les quarts par {loyal or 'le plus gradé'}, pour que tout soit entretenu", "effets": {"apaiser": "quarts", "confiance_tous": 20},
                          "suite": "Une liste est affichée au mess. Chacun y cherche son nom."})
            choix.append({"texte": "Prendre vous-même les travaux que personne ne fait", "effets": {"apaiser": "travail", "confiance_tous": 35},
                          "suite": "On vous regarde passer avec la caisse à outils. Quelqu'un finit par tenir la lampe."})
    choix += [{"texte": "Alléger le service, et donner un jour de relâche", "effets": {"apaiser": "repos", "confiance_tous": 25},
               "suite": "Les quarts raccourcissent. Ce qui n'est pas fait attendra."},
              {"texte": "Faire garder la passerelle", "poste": "securite", "effets": {"apaiser": "garde", "confiance_tous": -15},
               "suite": "Deux personnes devant la porte, jour et nuit. Tout le bord a compris."},
              {"texte": "Ne rien changer", "effets": {}, "suite": "Vous remerciez. La porte se rouvre."}]
    return {"moment": "route", "prive": True, "texte": texte, "choix": choix}


def _apaiser(c, comment):
    """Ce que le capitaine change vraiment, après l'alerte."""
    from . import quarts as Q
    from . import service as SE
    from . import vie as V
    a = c.allegeance
    if comment == "ecouter":
        a["ecoutes"] = a.get("ecoutes", 0) + 1
    elif comment == "quarts":
        Q.accepter(c)
    elif comment == "travail":
        connues, retards = V.besoins(c), c.vie["retards"]
        Q.affecter(c, c.capitaine["nom"], sorted((k for k in connues if retards.get(k, 0) >= V.ALERTE), key=lambda k: (-retards[k], k))[:4])
    elif comment == "repos":
        c.regler_rythme("calme")
        if c.jour - SE.etat(c)["relache"] >= SE.ENTRE_RELACHES:
            SE.relacher(c)
    elif comment == "garde":
        a["garde"] = c.jour


def retenue(c):
    """Part de l'indemnité que l'on perd : à l'arrivée, l'équipage raconte son voyage à celui qui paie."""
    bande = mutins(c)[1]
    return min(RETENUE, len(bande) / max(1, len(c.equipage))) if assez(c, bande) else 0


def _mutinerie(c, meneur, bande):
    raisons = list(dict.fromkeys([*(g["texte"] for g in reversed(griefs_de(c, meneur))), *causes(c)]))[:3]
    voulu = exigence(c, meneur)
    du = c.arrieres
    commun = {"meneur": meneur, "mutins": bande, "voulu": list(voulu) if voulu else None}
    choix, ordre = [], _deserte(c, meneur)
    if ordre:
        choix.append({"texte": f"Céder, et reprendre la route de {ordre['vers']}", "effets": {"cap": True, "confiances": [[n, 200] for n in bande]},
                      "suite": "On vous ouvre la passerelle. Le cap ordonné est déjà affiché."})
    if voulu:
        choix.append({"texte": "Céder, et garder le commandement", "effets": {"allegeance": list(voulu), "confiances": [[n, 250] for n in bande]},
                      "suite": f"{meneur} vous tend le carnet de route. « Alors écrivez-le vous-même. »"})
    choix += [
        {"texte": "Rendre le commandement à celui qu'ils ont choisi", "effets": {"mutinerie": {**commun, "issue": "ceder"}, "confiances": [[n, 250] for n in bande]},
         "suite": f"Vous posez la clé de la passerelle sur la table. {meneur} met du temps à la prendre."},
        {"texte": "Faire reprendre la passerelle par la sécurité", "poste": "securite", "effets": {"mutinerie": {**commun, "issue": "securite"}},
         "suite": "Une coursive, une porte, et des gens qui se connaissent des deux côtés."},
        {"texte": "Leur faire face, seul", "effets": {"mutinerie": {**commun, "issue": "seul"}}, "suite": "Vous avancez dans la coursive. Personne ne sait encore ce qu'il va faire."}]
    if du:
        choix.insert(0, {"texte": f"Payer ce que vous devez : {du} crédits", "effets": {"mutinerie": {**commun, "issue": "payer"}, "credits": -du, "confiances": [[n, 200] for n in bande]},
                         "suite": "On compte deux fois. Puis chacun reprend son quart, sans vous regarder."})
    return {"moment": "route", "texte": f"La passerelle est fermée de l'intérieur. {_liste(bande[:4])}{f' et {len(bande) - 4} autres' if len(bande) > 4 else ''} ne prennent plus vos ordres. "
                                       + (f"{meneur} lit vos torts à voix haute : {' ; '.join(raisons)}. " if raisons else f"{meneur} parle pour tous. ")
                                       + f"Ils veulent {'que l’on reprenne la route de ' + ordre['vers'] if ordre else _projet(voulu)}.", "choix": choix}


def _renvoi(c):
    menti = [n for n in c.monde["faits"] if n["type"] == "decouvert"]
    motif = f"Motif : {c.vie['renvoi']}." if c.vie.get("renvoi") else f"Le dossier cite un mensonge : {H.texte(c.monde, menti[-1])}" if menti else "Le dossier énumère des ordres mal suivis et des quais trop longtemps occupés."
    amis = sorted((f for f in C.FACTIONS if f != "ONU"), key=lambda f: (-c.relations[f], f))
    from . import commandement as COM  # il a besoin d'une partie de ce fichier
    choix = [{"texte": f"Rendre le commandement, et le confier à {n}", "effets": {"renvoi": n}, "suite": f"Vous signez. La clé de la passerelle passe dans la main de {n}, qui commence lieutenant."} for n in COM.pretendants(c)[:4]]
    choix = choix or [{"texte": "Rendre le commandement", "effets": {"renvoi": True}, "suite": "Vous signez. La clé de la passerelle passe dans une autre main."}]
    signer = len(choix)
    choix += [{"texte": "Refuser, et naviguer sans pavillon", "effets": {"allegeance": ["libre", None]}, "suite": "Vous coupez les amarres avant la fin de la lecture. On efface l'emblème de la coque."},
              {"texte": "Refuser, et hisser le pavillon noir", "effets": {"allegeance": ["pirate", None]}, "suite": "Les deux officiers redescendent sans leurs papiers. Le vaisseau n'obéira plus à personne."}]
    f = amis[0]
    if c.relations[f] >= RALLIEMENT["service"]:
        choix.insert(signer, {"texte": f"Refuser, et vous mettre au service {H.DE[f]}", "effets": {"allegeance": ["service", f]}, "suite": "Un autre drapeau attendait déjà, plié dans une caisse."})
    if c.relations[f] >= RALLIEMENT["corsaire"]:
        choix.insert(-2, {"texte": f"Refuser, et prendre une lettre de course {H.DE[f]}", "effets": {"allegeance": ["corsaire", f]}, "suite": "Une page, un sceau, et des ennemis choisis par d'autres."})
    return {"moment": "arrivee", "texte": f"Deux officiers de l'ONU montent à bord avec un ordre de renvoi. {motif} Le vaisseau doit rester, et vous devez partir.", "choix": choix}


def appliquer(c, e):
    """Les suites d'un choix sur le commandement et le pavillon. Renvoie les lignes à lire."""
    lignes = []
    if "allegeance" in e:
        lignes += changer(c, *e["allegeance"])
    if e.get("renvoi"):
        c.relations["ONU"] = 5
        lignes += c.succeder(e["renvoi"] if e["renvoi"] in c.equipage else None, "commandement retiré par l'ONU")
        c.relations["ONU"] = 5
        c.echelon, c.quais = 1, []  # le nouveau commence lieutenant, sans les affaires de l'ancien, sauf ce qui est à bord
        lignes.append("L'ONU vous nomme lieutenant. Les vaisseaux et les dossiers de l'ancien capitaine ne sont pas à vous.")
    if "renvoi" in e or "allegeance" in e:
        c.vie.pop("renvoi", None)
    if e.get("cap"):
        lignes += _reprendre(c)
    if "mutinerie" in e:
        lignes += _issue(c, e["mutinerie"])
    if "apaiser" in e:
        _apaiser(c, e["apaiser"])
    return lignes


def _reprendre(c):
    """L'équipage a obtenu que l'on revienne à l'ordre abandonné, si une route y mène encore."""
    from . import insoumission as INS
    try:
        return [INS.revenir(c, crise=True)]
    except INS.Interdit as x:
        return [f"{x} Le vaisseau garde son cap."]


def _issue(c, m):
    bande = [n for n in m["mutins"] if n in c.equipage]
    if m["issue"] == "payer":
        c.arrieres = 0
        for n, du in c.dus.items():
            c.crediter(n, du)
        c.dus = {}
        c.griefs = [g for g in c.griefs if g["sorte"] != "paie"]
        return []
    if m["issue"] != "ceder":
        loyaux = [p["confiance"] for n, p in c.equipage.items() if n not in bande]
        chance = 100 * sum(loyaux) / max(1, sum(loyaux) + 700 * len(bande))
        if m["issue"] == "securite":
            chance += 15 + 20 * c.talent("securite") + 15 * (c.jour - c.allegeance.get("garde", -REPIT) <= SURSIS)   # elle s'y attendait
        sort = H.tirage(c.graine, "mutinerie", c.jour)
        if sort % 100 < chance:
            meneur = m["meneur"] if m["meneur"] in c.equipage else bande[0] if bande else None
            for n in bande:
                c.equipage[n]["confiance"] = 400
                if n != meneur:  # le capitaine peut encore les faire juger, ou laisser passer
                    c.vie.setdefault("manquements", []).append({"nom": n, "sorte": "mutinerie", "texte": f"{n} a pris part à la mutinerie", "jour": c.jour})
            if meneur:
                c._quitter(meneur)
            return [f"Le bord vous suit. {meneur} quitte le vaisseau en capsule, à portée d'un cargo."] if meneur else ["Le bord vous suit."]
        if sort // 100 % 100 < 35:
            cause = "victime de la mutinerie"
        else:
            cause = "départ forcé par les mutins"
        for n in bande:
            c.equipage[n]["confiance"] = 600
    else:
        cause = "commandement retiré par l'équipage"
    c.arrieres, c.dus = 0, {}  # ceux qui prennent le vaisseau effacent l'ardoise
    ordre = _deserte(c, m["meneur"])
    lignes = c.succeder(m["meneur"] if m["meneur"] in c.equipage else None, cause)
    if ordre:   # le nouveau commandant fait ce que le bord demandait
        lignes += _reprendre(c)
    return lignes + (changer(c, *m["voulu"]) if m["voulu"] else [])


def changer(c, statut, camp):
    """Le vaisseau change de pavillon. Le monde l'apprend, et s'en souvient."""
    a, avant = c.allegeance, c.allegeance["statut"]
    ancien = a["camp"] or ("ONU" if avant == "onu" else None)
    causes = [n["id"] for n in c.monde["faits"] if n["f"] == H.PAROLE][-2:]
    but = {"onu": "revient au service de l'ONU", "service": f"passe au service {H.DE.get(camp)}", "corsaire": f"prend une lettre de course {H.DE.get(camp)}", "libre": "navigue sans pavillon", "pirate": "hisse le pavillon noir"}[statut]
    n = H.ajouter(c.monde, "parole", H.PAROLE, camp or ancien or "ONU", causes, texte=f"La Parole {but}")
    a.update(statut=statut, camp=camp, depuis=c.jour, fait=n["id"], averti=False, masque=False)
    c.reportee, c.choisie = False, None
    c.vie.pop("cap", None)   # les ordres d'hier ne sont plus les nôtres
    if avant == "onu":
        c.propriete = "bord"  # on part avec le vaisseau
    if ancien and ancien != camp and statut != "onu":
        c.relations[ancien] = min(c.relations[ancien], 0) - 20
        H.modifier(c.monde, f"{ancien}.credit", -10, n["id"])
        if camp:
            H.modifier(c.monde, H.paire(ancien, camp), 12, n["id"])
    if camp and statut != "onu":
        c.relations[camp] += 5
    if statut == "onu":
        c.contrats = [*c.contrats, "service_onu"] if "service_onu" not in c.contrats else c.contrats
        c.relations["ONU"] = max(5, c.relations["ONU"])
    else:
        c.contrats = [k for k in c.contrats if k != "service_onu"]
    lignes = [f"La Parole {but}."]
    if avant == "onu":  # ceux de la Terre ne suivent pas tous
        partent = [x for x in sorted(c.equipage) if H.origine(c.monde, x) == "ONU" and c.equipage[x]["confiance"] < 450]
        for x in partent:
            c.equipage[x]["confiance"] = max(0, c.equipage[x]["confiance"] - 60)
        if partent:
            grief(c, "drapeau", "vous avez quitté l'ONU sans leur demander", partent)
            lignes.append(f"{_liste(partent)} ne vous le {'pardonne' if len(partent) == 1 else 'pardonnent'} pas.")
    c.noter(lignes[0])
    from . import cameras   # il lit les quarts, qui lisent ce module
    cameras.changer_d_equipage(c, avant)
    if c.mission and refuse(c, c.mission["contenu"]["vers"]):
        lignes.append(c.detourner(refuge(c)))
    return lignes


def refuge(c):
    """Le port où l'on se réfugie : celui du camp, sinon la Ceinture."""
    return H.LIEU.get(c.allegeance["camp"], "Ceinture")


def offres(c):
    """[(statut, camp, raison du refus ou None)] : à qui l'on peut se rallier depuis ce port."""
    a = c.allegeance
    f = C.LIEUX[c.lieu]["faction"]
    corsaire = None if c.relations[f] >= RALLIEMENT["corsaire"] else f"il faut {RALLIEMENT['corsaire']} crédits relationnels ({f}), vous en avez {c.relations[f]}"
    if a["statut"] == "onu":  # une lettre de course se signe aussi en secret
        return [("corsaire", f, corsaire)] if f != "ONU" and c.echelon else []
    r = [("onu", None, None if c.relations["ONU"] >= RALLIEMENT["onu"] else f"il faut {RALLIEMENT['onu']} crédits relationnels à l'ONU, vous en avez {c.relations['ONU']}")]
    if f != "ONU":
        r += [(s, f, None if c.relations[f] >= RALLIEMENT[s] else f"il faut {RALLIEMENT[s]} crédits relationnels ({f}), vous en avez {c.relations[f]}") for s in ("service", "corsaire")]
    r += [("libre", None, None), ("pirate", None, None)]
    return [o for o in r if o[:2] != (a["statut"], a["camp"])]


# --- Les missions sans l'ONU ------------------------------------------------------------------
CARGAISONS = ("des lentilles d'azote", "du titane raffiné", "des semences sous scellés", "des pièces de réacteur", "de l'eau, simplement", "des serveurs éteints")


def _tirage(c, *cles):
    return H.tirage(c.graine, "libre", c.courriers, c.jour - c.quai, *cles)


def mission(c):
    """Le travail que trouve un vaisseau sans l'ONU."""
    s, camp = c.allegeance["statut"], c.allegeance["camp"]
    ports = ouverts(c) or ["Ceinture" if c.lieu != "Ceinture" else "Mars"]
    vers = ports[_tirage(c, "vers") % len(ports)]
    if s == "service" and _tirage(c, "sorte") % 2:
        nee = H.mission(c.monde, c.lieu, c.mois(c.jour - c.quai), c.equipage)
        if nee and not refuse(c, nee["vers"]):
            return {**nee, "indemnite": round(nee["indemnite"] * C.STATUTS[s]["indemnite"])}
    genres = {"service": ("convoi", "contrebande"), "corsaire": ("prise", "prise", "convoi"), "libre": ("contrebande", "contrebande", "prise"), "pirate": ("prise", "contrebande")}[s]
    genre = genres[_tirage(c, "genre") % len(genres)]
    cibles = sorted((f for f in C.FACTIONS if f != camp), key=lambda f: (-(c.monde["hostilite"][H.paire(camp, f)] if camp else _tirage(c, f) % 100), f))
    cible, chose = cibles[0], CARGAISONS[_tirage(c, "chose") % len(CARGAISONS)]
    m = {"id": "libre", "source": c.allegeance["fait"], "de": c.lieu, "vers": vers, "delai": 60, "indemnite": 0}
    titre, ordre, etape_, indemnite = {"prise": _prise, "contrebande": _contrebande, "convoi": _convoi}[genre](c, cible, chose, camp)
    m.update(titre=titre, ordre=ordre, indemnite=indemnite, etapes=[etape_, *_chasseur(c)])
    return m


def _butin(c, *cles):
    return 2000 + 500 * c.rang + _tirage(c, "butin", *cles) % 2500


def _prise(c, cible, chose, camp):
    n = _butin(c)
    d, h = H.DE[cible], H.paire(camp, cible) if camp and camp != cible else None
    tort = {"rel": {cible: -6}, "monde": {f"{cible}.reserve": -6, **({h: 5} if h else {})}, "parole": {"type": "parole", "g": cible, "texte": f"La Parole arraisonne un cargo {d}"}}
    return ("La prise", f"Un cargo {d} transporte {chose}. " + (f"Votre lettre de course vous autorise à le prendre au nom {H.DE[camp]}." if camp else "Rien ne vous y autorise."),
            {"moment": "route", "decouvre": ["epave", "attaque"], "texte": f"Le cargo est là, lent et trop chargé. Il porte {chose} et onze personnes. Son capitaine demande qui vous êtes.",
             "choix": [{"texte": "Tirer devant sa proue, puis prendre la cargaison", "exige": "arme", "effets": {**tort, "butin": n, "service": 4}, "suite": "Un éclair, un silence, puis un sas qui s'ouvre. Personne n'est blessé."},
                       {"texte": "Aborder par le sas", "exige": "sas", "effets": {**tort, "butin": n, "service": 3, "choc": 400, "jours": 2}, "suite": "La coque racle, les portes cèdent. On se bat à mains nues, et peu de temps."},
                       {"texte": "Tromper son pilote automatique", "poste": "hacker", "effets": {"rel": {cible: -2}, "butin": n // 2, "service": 5}, "suite": "Il largue la moitié de sa cargaison en croyant obéir à son armateur."},
                       {"texte": "Se présenter, et le laisser passer", "effets": {"rel": {cible: 3}, "service": 1, "confiance_tous": -20}, "suite": "« Bonne route, La Parole. » À bord, on compte ce que cela coûte."}]}, 0)


def _contrebande(c, cible, chose, camp):
    n = _butin(c, "contrebande")
    return ("Sans questions", f"Une caisse scellée, un acompte, aucun nom. On vous dit que ce sont {chose}. Le reste se paie à l'arrivée." if chose.startswith("des") else
            f"Une caisse scellée, un acompte, aucun nom. On vous dit que c'est {chose}. Le reste se paie à l'arrivée.",
            {"moment": "route", "decouvre": ["drone_croise"], "texte": f"Un patrouilleur {H.DE[cible]} vous demande d'ouvrir la soute.",
             "choix": [{"texte": "Pousser les moteurs", "effets": {"choc": 350, "rel": {cible: -4}, "service": 2, "butin": n}, "suite": "Il tire une fois, pour le rapport. Le client paie le prix convenu."},
                       {"texte": "Payer pour qu'il regarde ailleurs", "effets": {"butin": n // 2, "service": 2}, "suite": "La moitié du bénéfice change de poche."},
                       {"texte": "Ouvrir la caisse devant lui", "effets": {"rel": {cible: 5}, "service": 2, "confiance_tous": -10}, "suite": "Des médicaments périmés, avec de nouvelles étiquettes. Il vous remercie. Le client, non."}]}, 400)


def _convoi(c, cible, chose, camp):
    return ("Le convoi", f"Trois cargos {H.DE[camp]} portent {chose}. Restez entre eux et {H.LE[cible]}.",
            {"moment": "route", "decouvre": ["attaque", "drone_croise"], "texte": "Des drones se détachent d'un point qui n'était pas sur la carte. Ils visent le dernier cargo.",
             "choix": [{"texte": "Les abattre", "exige": "antimissile", "effets": {"service": 7, "butin": 1500, "rel": {camp: 4}, "choc": 200}, "suite": "Trois sur quatre. Le quatrième rate de peu."},
                       {"texte": "Se placer devant le cargo", "effets": {"service": 6, "rel": {camp: 5}, "choc": 800, "confiance_tous": 10}, "suite": "Vous prenez le choc à sa place. On vous salue par les hublots."},
                       {"texte": "Couvrir les deux autres et abandonner le dernier", "effets": {"service": 1, "rel": {camp: -3}, "monde": {f"{camp}.reserve": -6}, "confiance_tous": -30},
                        "suite": "Deux cargos arrivent. On vous demande des nouvelles du troisième."}]}, 2500)


def _chasseur(c):
    """Une faction que vous avez trop volée envoie quelqu'un."""
    f = min(C.FACTIONS, key=lambda f: (c.relations[f], f))
    if c.relations[f] > -25 or _tirage(c, "chasseur") % 3:
        return []
    rancon = 1000 + 500 * c.rang
    return [{"moment": "route", "texte": f"Un chasseur de primes vous attend. {H.maj(H.LE[f])} le paie, et il a votre signature thermique.",
             "choix": [{"texte": "Racheter son contrat", "effets": {"credits": -rancon, "rel": {f: 4}}, "suite": "« Rien de personnel. » Il vous vend même le nom de son client."},
                       {"texte": "Répondre par la tourelle", "exige": "arme", "effets": {"service": 6, "choc": 400}, "suite": "Il rompt le combat le premier. Il reviendra peut-être."},
                       {"texte": "Fuir en serrant les dents", "effets": {"choc": 1100, "service": 2}, "suite": "La coque tient. Vous apprenez à l'écouter autrement."}]}]
