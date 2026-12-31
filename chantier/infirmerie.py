"""Les blessés et les malades : un lit médical par tuile, pas un de plus.

Les autres guérissent sur leur couchette, ou à même le pont, moins vite et moins sûrement. Qui est
gravement atteint ne marche pas : on le porte. Le médecin fait sa tournée seul ; donner un lit à l'un
plutôt qu'à l'autre, ou envoyer quelqu'un d'autre soigner, c'est l'affaire du capitaine.

L'état tient dans q["gens"][nom]["soin"] = {ou, case, choisi, jour, qualite, avance, infection}.
"""

from . import sante as SA
from . import medecine_bord as MB
from . import aptitudes as AP
from .histoire import tirage
from .vaisseau import Interdit

GRAVE = 6                # jours de repos au-delà desquels on ne se lève plus
LEGER = 2                # en dessous, une couchette suffit
# Jours de guérison par jour passé : sans soin, et ce qu'ajoute un soin parfait.
LIEUX = {"lit": ("un lit de l'infirmerie", 1.0, 0.5), "couchette": ("sa couchette", 0.6, 0.4), "pont": ("à même le pont", 0.3, 0.3)}
INFECTION = {"lit": 2, "couchette": 14, "pont": 30}   # % de risque par jour pour une plaie grave sans soin
MORTELLE = 1000
COUCHAGES = {"couchette": 2, "dortoir": 6, "cabine": 1}
SEUIL = 300


def malade(c, nom):
    return jours(c, nom) > 0


def marquer(c, nom, jours):
    """Inscrit une atteinte. Quand le corps est suivi, c'est lui qui porte la blessure."""
    jours = max(1, int(round(jours)))
    if SA.presente(c):
        return SA.blesser_jours(c, nom, jours)
    f = c.capitaine if nom == c.capitaine["nom"] else c.equipage[nom]
    f["repos"] = max(f.get("repos", 0), c.jour + jours)
    return jours


def jours(c, nom):
    f = c.capitaine if nom == c.capitaine["nom"] else c.equipage[nom]
    histo = max(0, f.get("repos", 0) - c.jour)
    if SA.presente(c) and SA.corps(c, nom):
        # Le corps décide de la blessure. Un repos plus long ne reste que s'il n'y a plus d'atteinte, pour une sanction.
        anatomie = SA.jours_projetes(c, nom)
        if anatomie:
            return anatomie
        return 0 if f.get("repos_corps") else histo
    return histo


def lits(plan):
    """Lits médicaux en état, dans une pièce qui garde son air."""
    return [k for k, t in plan.tuiles.get("medical", ()) if t["etat"] >= SEUIL and k in plan.air]


def bannettes(plan):
    return [k for type_, n in COUCHAGES.items() for k, t in plan.tuiles.get(type_, ()) if t["etat"] >= SEUIL and k in plan.air for _ in range(n)]


def bannette(c, plan, nom):
    """La couchette de quelqu'un, toujours la même ; None s'il n'y en a pas pour lui."""
    b, noms = bannettes(plan), list(c.vie["quarts"]["gens"])
    i = noms.index(nom)
    return b[i] if i < len(b) else None


def _coucher(c, plan, nom, case=None):
    s = c.vie["quarts"]["gens"][nom]["soin"]
    s.pop("isolement",None)
    if case is None:
        b = bannette(c, plan, nom)
        s.update(ou="couchette" if b else "pont", case=list(b or min(plan.air or plan.sol or {(0, 0)})))
    else:
        s.update(ou="lit", case=list(case))


def placer(c, plan):
    """Donne une place à chaque patient. Renvoie ceux qui viennent de se voir refuser un lit."""
    gens, libres, attente, exclus = c.vie["quarts"]["gens"], lits(plan), [], []
    for nom, g in gens.items():
        if not malade(c, nom):
            g.pop("soin", None)
            continue
        s = g.setdefault("soin", {"ou": None, "case": None, "choisi": False, "jour": 0, "qualite": 0, "avance": 0.0, "infection": 0})
        if not s["choisi"] and (cabine:=cabine_precautions(c,plan,nom)) is not None:
            s.update(ou="couchette",case=list(cabine),isolement=True)
            continue
        s.pop("isolement",None)
        if s["ou"] == "lit" and tuple(s["case"]) in libres:
            libres.remove(tuple(s["case"]))
        elif s["ou"] != "lit" and s["choisi"]:
            _coucher(c, plan, nom)
        else:
            attente.append(nom)
    for nom in sorted(attente, key=lambda n: (not AP.urgent(c, n), -jours(c, n), n)):
        s = gens[nom]["soin"]
        neuf = s["ou"] in (None, "lit")
        choix = max(libres,key=lambda k:MB.score_lit(c,nom,k)) if libres else None
        if choix is not None:
            libres.remove(choix)
        _coucher(c, plan, nom, choix)
        if neuf and s["ou"] != "lit" and jours(c, nom) > LEGER:
            exclus.append(nom)
    # Transfert vers un lit mieux équipé seulement s’il est libre et si le
    # commandant n’a pas imposé la place ; l’ordre porter existant fera le trajet.
    for nom,g in gens.items():
        s=g.get("soin") or {}
        if s.get("ou")!="lit" or s.get("choisi") or not libres:
            continue
        ancien=tuple(s["case"])
        choix=max(libres,key=lambda k:MB.score_lit(c,nom,k))
        if MB.score_lit(c,nom,choix)>MB.score_lit(c,nom,ancien):
            libres.remove(choix)
            libres.append(ancien)
            _coucher(c,plan,nom,choix)
    return exclus


def aliter(c, plan, nom, lit, a_la_place=None):
    """Le capitaine décide qui occupe un lit. À la place de quelqu'un s'ils sont tous pris."""
    gens = c.vie["quarts"]["gens"]
    placer(c, plan)
    s = gens[nom].get("soin")
    if not s:
        raise Interdit(f"{nom} n'a pas besoin de soins.")
    if not lit:
        if s["ou"] != "lit":
            raise Interdit(f"{nom} n'occupe aucun lit de l'infirmerie.")
        _coucher(c, plan, nom)
        s["choisi"] = True
        return
    if s["ou"] == "lit":
        raise Interdit(f"{nom} a déjà un lit.")
    pris = {tuple(g["soin"]["case"]): n for n, g in gens.items() if g.get("soin") and g["soin"]["ou"] == "lit"}
    libre = next((k for k in lits(plan) if k not in pris), None)
    if libre is None:
        autre = gens.get(a_la_place, {}).get("soin")
        if not autre or autre["ou"] != "lit":
            raise Interdit("Tous les lits sont pris. Dites à la place de qui.")
        libre = tuple(autre["case"])
        _coucher(c, plan, a_la_place)
        autre["choisi"] = True
    _coucher(c, plan, nom, libre)
    s["choisi"] = True


def soigner(c, nom, patient, medicament=True, *, porteur=None):
    """Examen suivi d'actes justifiés. La dose transportée est la seule source en quarts."""
    g = c.vie["quarts"]["gens"][patient]
    corps = SA.corps(c, patient)
    if not corps or corps["decede"]:
        return 0
    s = g.get("soin")
    f = c.capitaine if nom == c.capitaine["nom"] else c.equipage[nom]
    q = f["competence"] if f["specialite"] == "medecine" else f["competence"] // 4
    doses = MB.Doses(c, medicament, porteur=porteur)
    # porteur=None : appel du mode abstrait, sans déplacement simulé.
    lit = bool(s and s.get("ou") == "lit" and (g["case"] == s["case"] or porteur is None))
    # L'examen et les gestes non pharmacologiques ne dépendent pas d'une boîte.
    q = q * (100 if lit else 75 if s and s.get("ou") == "couchette" else 60) // 100
    examiner(c, nom, patient, communique=porteur is not None)
    actes = MB.traiter(c, patient, q, lit, medicament, doses=doses, soignant=nom)
    # Support de nursing (positionnement, surveillance, pansement), pas de dommage effacé.
    if s and SA.vivant(corps) >= 20:
        SA.soutien_tissulaire(c, patient, q)
    # Le résultat de la visite distingue compétence et soulagement effectivement administré.
    resultat = min(1000, q + (100 if "analgesie" in actes else 0))
    if s:
        s["qualite"] = max(resultat, s["qualite"] if s["jour"] == c.jour else 0)
        s["jour"] = c.jour
    suivi = corps.setdefault("suivi_medical", {})
    suivi.update(minute=corps["minute"], observation=observation(c, patient), actes=actes)
    if f["specialite"]=="medecine":
        suivi["orientation"]=MB.orientation_clinique(suivi["observation"])
        suivi["plan_soins"]=MB.plan_soins(c,patient,suivi["observation"])
    if f["specialite"]=="medecine" and s:
        suivi["rapport_patient"]={"nom":patient,"jours":jours(c,patient),"ou":LIEUX[s["ou"]][0],
                                 "lit":s["ou"]=="lit","vu":True,"arrive":g["case"]==s["case"],"jour":c.jour,
                                 "auteur":nom,"minute_observation":corps["minute"]}
    # Prescrire n'est pas administrer : intendance débite le stock au service.
    from . import repas as RP
    if "repas" in c.vie:
        for carence in RP.diagnostiquer(c, patient, c.jour - 1, min(1000, q)):
            k = carence["nutriment"]
            traitement = c.vie["repas"]["gens"][patient].get("traitements", {})
            if k not in traitement:
                RP.prescrire(c, patient, k, c.jour - 1, jours=3)
    return resultat


# --- Ce que l'on voit d'un corps, et ce que l'examen en apprend -------------------------------------------
PARTIES = {"tete": "à la tête", "thorax": "au thorax", "abdomen": "à l'abdomen", "cou": "au cou", "colonne": "au dos", "machoire": "à la mâchoire", "oeil": "à l'œil", "oreille": "à l'oreille",
           "bras": "au bras", "main": "à la main", "jambe": "à la jambe", "pied": "au pied", "coeur": "au cœur", "poumon": "au poumon", "foie": "au foie", "rein": "au rein", "estomac": "à l'estomac", "intestin": "à l'intestin",
           "pancreas": "au pancréas", "rate": "à la rate", "voies": "aux voies respiratoires"}
MECANISMES = {"contondant": "contusion", "tranchant": "coupure", "perforant": "plaie perforante", "ecrasement": "écrasement", "brulure": "brûlure", "chimique": "brûlure chimique", "froid": "gelure", "irradiation": "irradiation"}
AGENTS = {"bacterie": "bactérienne", "virus": "virale", "champignon": "à champignon"}
SOUPCONS = {"lesion_traumatique_possible": "peut-être une lésion", "processus_infectieux_possible": "peut-être une infection", "exposition_toxique_possible": "peut-être une intoxication",
            "maladie_systemique_possible": "peut-être une maladie", "deficit_neurologique_possible": "peut-être une atteinte neurologique"}
SAIGNEMENTS = {"abondant": "saigne abondamment", "modere": "saigne", "faible": "saigne un peu", "absent": "ne saigne plus"}
SYMPTOMES = {"detresse_respiratoire": "respire très mal", "depression_respiratoire": "respire trop lentement", "nausee": "a la nausée", "nausees": "a la nausée", "cephalee": "a mal à la tête", "anxiete": "ne tient pas en place",
             "diarrhee": "a la diarrhée", "diarrhee_aqueuse": "a une forte diarrhée", "diarrhee_sanglante": "a une diarrhée sanglante", "dehydratation": "est déshydraté·e", "ictere": "a le teint jaune", "crampes": "a des crampes",
             "vomissements": "vomit", "toux": "tousse", "fatigue": "est épuisé·e", "convulsions": "convulse", "confusion": "tient des propos confus", "hyperthermie": "est brûlant·e", "saignements_anormaux": "saigne sans raison visible",
             "aggravation_respiratoire": "respire de plus en plus mal", "intolerance_a_l_effort": "s'essouffle au moindre effort", "trouble_cardiaque": "a le cœur qui s'emballe", "bronchospasme": "respire en sifflant"}
SYMPTOMES_VISIBLES = {"detresse_respiratoire", "depression_respiratoire", "anxiete", "ictere", "vomissements",
                     "toux", "convulsions", "confusion", "saignements_anormaux", "aggravation_respiratoire",
                     "intolerance_a_l_effort", "bronchospasme"}


def _ou(partie):
    if not partie:
        return ""
    mot, _, cote = partie.partition("_")
    nom = PARTIES.get(mot, "sur le corps")
    return nom + ({"gauche": " gauche", "droit": " droit", "droite": " droite"}.get(cote, ""))


def signes(c, nom):
    """Ce que n'importe qui remarque en regardant cette personne : [{"texte", "grave"}]. Jamais la cause."""
    if not (SA.presente(c) and SA.corps(c, nom)):
        return []
    s, r = SA.signes(c, nom), []
    def voir(texte, grave=False):
        r.append({"texte": texte, "grave": grave})
    if s["decede"]:
        return [{"texte": "ne vit plus", "grave": True}]
    if s["etat"] != "conscient":
        voir({"inconscient": "sans connaissance", "obnubile": "répond à peine"}[s["etat"]], True)
    for x in s["plaies"]:
        if x["ouverte"] or x["saignement"] != "absent":
            voir(f"plaie {_ou(x['partie'])}, {SAIGNEMENTS[x['saignement']]}", x["saignement"] in ("abondant", "modere"))
    if s["essoufflement"]:
        voir("manque d'air", True)
    nutrition = SA.corps(c, nom)["nutrition"]
    if nutrition < 750:
        voir("affamé·e, à bout de forces" if nutrition < 350 else "a beaucoup maigri", nutrition < 350)
    if s["paleur"]:
        voir("très pâle", True)
    if s["fievre"]:
        voir("semble fébrile")
    if s["douleur"] >= 200:
        voir("souffre beaucoup" if s["douleur"] >= 600 else "a mal", s["douleur"] >= 600)
    if s["mobilite"] < 700:
        voir("ne peut plus se déplacer" if s["mobilite"] < 250 else "se déplace avec peine", s["mobilite"] < 250)
    if s["etat"] == "conscient" and s["communication"] < 600:
        voir("a du mal à parler")
    for k in sorted(SYMPTOMES_VISIBLES.intersection(s["symptomes"])):
        voir(SYMPTOMES[k])
    return r


def examiner(c, nom, patient, minute=None, *, communique=False):
    """Qui soigne regarde aussi ce qu'il y a. Un bon médecin, à l'infirmerie, trouve plus souvent."""
    corps = SA.corps(c, patient) if SA.presente(c) else None
    if not corps or corps.get("decede"):
        return
    f = c.capitaine if nom == c.capitaine["nom"] else c.equipage[nom]
    g=c.vie["quarts"]["gens"].get(patient,{})
    s = g.get("soin") or {}
    competence = f["competence"] if f["specialite"] == "medecine" else f["competence"] // 4
    minute = int(corps["minute"] if minute is None else minute)
    lit = s.get("ou") == "lit" and g.get("case") == s.get("case")
    from . import familles as FAM, protection_personnes as PP
    if f["specialite"]=="medecine":
        FAM.examiner(c,patient,competence)
        PP.visite(c,patient,competence)
    for categorie in ("lesions", "infections", "neurologiques", "maladies", "expositions"):
        for fiche in corps.get(categorie, ()):
            if not fiche.get("resolue") and fiche.get("active", fiche.get("actif", True)):
                SA.diagnostiquer(c, patient, fiche["id"], minute, competence=min(1000, competence), materiel=MB.examen(c, fiche["categorie"], lit, patient), soignant=nom)
    if f["specialite"]=="medecine" and competence>=500:
        MB.demander_groupage(c,patient)
        MB.demander_antibiogramme(c,patient)
        MB.demander_bilan_organes(c,patient,observation(c,patient))
    if communique and f["specialite"] == "medecine" and SA.capacites(c, patient)["communication"] >= 500:
        entendus = corps.setdefault("suivi_medical", {}).setdefault("diagnostics_entendus", [])
        for constat in constats_diagnostic(corps):
            if constat["auteur"] == nom and constat["minute_observation"] == minute and constat not in entendus:
                entendus.append(constat)


def diagnostics(c, nom):
    """Ce que l'examen a établi, si le commandement y a accès. None : le médecin garde le secret."""
    corps = SA.corps(c, nom) if SA.presente(c) else None
    if not corps:
        return []
    from . import familles as FAM
    obstetrique=FAM.diagnostic(c,nom)
    labo=MB.resultats_labo(corps)
    if not corps["diagnostics"] and not obstetrique and not labo:return []
    if nom != c.capitaine["nom"] and not SA._acces_diagnostics(c, nom, "commandement", int(corps["minute"])):
        return None
    textes = [r["texte"] for r in constats_diagnostic(corps)]
    return list(dict.fromkeys([*obstetrique, *labo, *textes]))


def constats_diagnostic(corps):
    """Extraits du dossier clinique avec la provenance de l'examen inscrite à sa date."""
    r = []
    for d in corps["diagnostics"].values():
        x = d.get("details")
        suspicion = d.get("suspicion") or {}
        if not x:
            texte = SOUPCONS[suspicion["orientation"]] if suspicion else ""
        elif x["type"] == "traumatisme":
            texte = f"{MECANISMES.get(x['mecanisme'], x['mecanisme'])} {_ou(x['partie'])}" + (", os touché" if "os" in x["tissus"] else "")
        elif x["type"] == "infection":
            texte = f"infection {AGENTS.get(x['agent']) or 'à ' + x['agent'].replace('_', ' ')} {_ou(x['partie'])}".strip()
        else:
            texte = {"exposition": "intoxication", "maladie": "maladie", "neurologique": "atteinte neurologique"}[x["type"]] + " : " + str(x.get("substance") or x.get("maladie") or x.get("mecanisme")).replace("_", " ")
        if texte:
            r.append({"texte": texte, "confirme": bool(x), "minute_observation": d.get("minute", suspicion.get("minute")),
                      "auteur": d.get("auteur", suspicion.get("auteur")), "fondement": "examen clinique"})
    return r


# Les intervalles sont des paramètres de jeu, non des protocoles médicaux.
DEPISTAGE = 7 * 1440
SURVEILLANCE = 6 * 60
URGENCE = 30

def observation(c, nom):
    s = SA.signes(c, nom)
    return {"etat": s["etat"], "douleur": round(s["douleur"]),
            "fievre": bool(s["fievre"]), "paleur": bool(s["paleur"]),
            "essoufflement": bool(s["essoufflement"]),
            "mobilite": s["mobilite"], "communication": s["communication"],
            "saignement": max(({"absent":0,"faible":1,"modere":2,"abondant":3}[x["saignement"]] for x in s["plaies"]), default=0),
            "symptomes": sorted(s["symptomes"])}

def deterioration(avant, apres):
    return (avant.get("etat", "conscient") != apres["etat"] and apres["etat"] != "conscient"
            or any(apres[k] and not avant.get(k) for k in ("fievre", "paleur", "essoufflement"))
            or apres["saignement"] > avant.get("saignement", 0)
            or apres["douleur"] >= avant.get("douleur", 0) + 150
            or any(apres[k] < avant.get(k, 1000)-150 for k in ("mobilite", "communication"))
            or bool(set(apres["symptomes"]) - set(avant.get("symptomes", ()))))

def besoin_soin(c, nom, signes_actuels=None):
    """Signes ou diagnostic connu, jamais sélection par maladie cachée."""
    p = SA.corps(c, nom)
    if not p or p["decede"] or p.get("hors_bord"):
        return False
    s = signes_actuels if signes_actuels is not None else observation(c, nom)
    return (malade(c, nom) or s["etat"] != "conscient" or s["fievre"] or s["paleur"]
            or s["essoufflement"] or s["saignement"] > 0 or s["douleur"] >= 200
            or bool(s["symptomes"])
            or any(i["id"] in p["diagnostics"] and p["diagnostics"][i["id"]].get("confirme")
                   and not i["resolue"] for i in p["infections"]))

def besoin_medicament(c, nom):
    """Indication connue ou douleur constatée ; aucun médicament préventif fictif."""
    p = SA.corps(c, nom)
    if not p or p["decede"]:
        return False
    return bool(MB.indications(c, nom))


def priorite(c, nom):
    """0 urgent, 1 aggravation, 2 surveillance, 3 dépistage, None pas dû."""
    p = SA.corps(c, nom)
    if not p or p["decede"] or p.get("hors_bord"):
        return None
    s = observation(c, nom)
    suivi = p.get("suivi_medical", {})
    dernier = suivi.get("minute")
    dt = p["minute"] - dernier if dernier is not None else 10**9
    grave = AP.urgent(c, nom) or s["etat"] != "conscient" or s["saignement"] == 3 or s["essoufflement"]
    degrade = dernier is not None and deterioration(suivi.get("observation", {}), s)
    if grave and (dt >= URGENCE or degrade):
        return 0
    if degrade and dt >= 5:
        return 1
    from . import familles as FAM
    if FAM.travail(c,nom) and dt>=URGENCE:return 0
    if FAM.demande_prenatale(c,nom):return 2
    from . import protection_personnes as PP
    if PP.besoin_soutien(c,nom):return 2
    if besoin_medicament(c, nom) and dt >= 30 and MB.choix_stock(c, nom):
        return 2
    if besoin_soin(c,nom,s) and p["minute"]>=suivi.get("plan_soins",{}).get("prochain_controle",10**12):
        return 2
    if besoin_soin(c, nom, s) and dt >= SURVEILLANCE:
        return 2
    # Dépistage de tous les membres, sans utiliser leurs maladies inconnues.
    # Échelonner la première tournée depuis l'arrivée du corps.
    premiere = p.get("minute_arrivee", 0) + 1440 * (1 + tirage(c.graine, "depistage", nom) % 7)
    if (dernier is None and p["minute"] >= premiere) or (dernier is not None and dt >= DEPISTAGE):
        return 3
    return None

def a_soigner(c, soignant=None):
    """Tournée déléguée, recontrôle et prévention ; éviter les visites en double."""
    gens = c.vie["quarts"]["gens"]
    assignes = {g["ordre"]["cible"] for g in gens.values()
                if g.get("ordre") and g["ordre"].get("quoi") == "soigner"}
    r = [(p, n) for n in gens if n != soignant and n not in assignes
         and (p := priorite(c, n)) is not None]
    # À priorité égale, signes les plus sévères puis délai depuis la visite.
    def tri(item):
        prior, n = item
        corps = SA.corps(c, n)
        s = observation(c, n)
        attente = corps["minute"] - corps.get("suivi_medical", {}).get("minute", corps.get("minute_arrivee", 0))
        return (prior, -s["saignement"], s["etat"] == "conscient", not s["essoufflement"], -attente, n)
    return [n for _, n in sorted(r, key=tri)]


def regler_repos(c, nom, g, *, abstrait=False):
    """Support physique réel : une place assignée n'est pas un lit occupé."""
    corps = SA.corps(c, nom)
    if not corps or corps.get("decede") or corps.get("hors_bord") or (nom != c.capitaine["nom"] and nom not in c.equipage):
        return
    s = g.get("soin")
    if s and s.get("ou") and (g.get("case") == s.get("case") or abstrait):
        base = {"pont": .55, "couchette": .85, "lit": .95}[s["ou"]]
        if s["ou"] == "couchette" and jours(c, nom) <= LEGER:
            base = 1.0
        qualite = s.get("qualite", 0) / 1000 if s.get("jour") in (c.jour, c.jour-1) else 0
        SA.regler_repos(c, nom, min(1., base + .05*qualite))
    else:
        SA.regler_repos(c, nom, .65 if s else 1.)


def nuit(c, hier):
    """À minuit, une fois le jour compté : ce que chacun a vraiment guéri. Renvoie [(nom, texte, pause)]."""
    r = []
    # Les quarts ont toujours un corps ; une sauvegarde ancienne est migrée une fois.
    for nom, g in list(c.vie["quarts"]["gens"].items()):
        if nom != c.capitaine["nom"] and nom not in c.equipage:
            continue
        s = g.get("soin") or {}
        corps = SA.corps(c, nom)
        if not corps:
            corps = SA.initialiser(c, nom, max(0, (hier-1)*1440))
            historique = jours(c, nom)
            if historique:
                SA.blesser_jours(c, nom, historique)
        charge = s.get("infection", 0)
        if not corps["decede"] and charge and not s.get("infection_migree"):
            if not any(not i["resolue"] for i in corps["infections"]):
                inf = SA.infecter(c, nom, "bacterie", min(1000, int(charge)), corps["minute"], source="migration_infirmerie")
                if s.get("jour") == hier:
                    SA.traiter(c, nom, inf["id"], "antibiotique", corps["minute"], duree=1440, effet=max(200, s["qualite"]))
            s["infection_migree"] = True
    # Le repos déjà vécu reste un facteur minute par minute ; aucun effacement nocturne.
    cible = (c.jour - 1) * 1440 + int(c.vie["quarts"].get("minute", 0))
    for nom, g in c.vie["quarts"]["gens"].items():
        corps = SA.corps(c, nom)
        # Si la journée n’a pas été jouée en continu, l’attribution de place
        # représente le séjour abstrait. Elle ne vaut jamais occupation en temps réel.
        abstrait = bool(corps and cible - corps["minute"] >= 1440)
        regler_repos(c, nom, g, abstrait=abstrait)
    SA.avancer_nuit_si_besoin(c)
    for nom, g in list(c.vie["quarts"]["gens"].items()):
        if nom != c.capitaine["nom"] and nom not in c.equipage:
            continue
        corps = SA.corps(c, nom)
        if not corps:
            continue
        if corps["decede"]:
            if not corps.get("carriere"):
                c.mourir(nom, corps.get("cause") or "des suites de sa maladie")
                corps["carriere"] = True
            continue
        s = g.get("soin")
        if not s:
            SA.projeter_repos(c, nom)
            continue
        ancien = s.get("infection", 0)
        charge = max((i["charge"] for i in corps["infections"] if not i["resolue"]), default=0)
        s["infection"] = round(charge)  # vue de l'unique infection anatomique
        s["infection_migree"] = True
        if ancien and not charge:
            r.append((nom, f"L'infection de {nom} est vaincue.", False))
        elif charge >= 600 and ancien < 600:
            r.append((nom, f"L'infection de {nom} gagne.", True))
        SA.projeter_repos(c, nom)
    return r


def vue(c, plan):
    """Ce que le capitaine voit de l'infirmerie."""
    gens = c.vie["quarts"]["gens"]
    return {"lits": len(lits(plan)), "poses": len(plan.tuiles.get("medical", ())), "patients": [
        {"nom": n, "jours": jours(c, n), "ou": LIEUX[g["soin"]["ou"]][0], "lit": g["soin"]["ou"] == "lit", "vu": g["soin"]["jour"] == c.jour, "infection": g["soin"]["infection"], "arrive": g["case"] == g["soin"]["case"]}
        for n, g in gens.items() if g.get("soin")]}

def cabine_precautions(c,plan,nom):
    """Une cabine réellement séparée et libre, jamais un isolement magique.
    Priorité au traitement d'urgence et à la place imposée par le commandant.
    """
    p=SA.corps(c,nom)
    if not p or not p.get("suivi_medical",{}).get("plan_soins",{}).get("precautions_contact") or AP.urgent(c,nom):
        return None
    gens=c.vie["quarts"]["gens"]
    occupees=set()
    for n,g in gens.items():
        if n==nom:continue
        for case in (g.get("case"),bannette(c,plan,n),(g.get("soin") or {}).get("case")):
            if case is not None:
                piece=plan.piece.get(tuple(case))
                if piece is not None:occupees.add(piece)
    candidates=[k for k,t in plan.tuiles.get("cabine",()) if k in plan.air and t["etat"]>=SEUIL and k in plan.piece and plan.piece[k] not in occupees]
    return next((k for k in sorted(candidates) if plan.chemin(tuple(gens[nom]["case"]),[k],nom) is not None),None)
