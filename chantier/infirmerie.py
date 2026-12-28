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
        if s["ou"] == "lit" and tuple(s["case"]) in libres:
            libres.remove(tuple(s["case"]))
        elif s["ou"] != "lit" and s["choisi"]:
            _coucher(c, plan, nom)
        else:
            attente.append(nom)
    for nom in sorted(attente, key=lambda n: (-jours(c, n), n)):
        s = gens[nom]["soin"]
        neuf = s["ou"] in (None, "lit")
        _coucher(c, plan, nom, libres.pop(0) if libres else None)
        if neuf and s["ou"] != "lit" and jours(c, nom) > LEGER:
            exclus.append(nom)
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


def soigner(c, nom, patient, medicament=True):
    """Un soin par jour compte : le meilleur. Renvoie sa qualité, de 0 à 1000."""
    g = c.vie["quarts"]["gens"][patient]
    s = g.get("soin")
    if not s:
        return 0
    f = c.capitaine if nom == c.capitaine["nom"] else c.equipage[nom]
    q = f["competence"] if f["specialite"] == "medecine" else f["competence"] // 4
    q = q if medicament else q // 2
    q = q * {"lit": 100, "couchette": 75, "pont": 50}[s["ou"]] // 100
    s["qualite"] = max(q, s["qualite"] if s["jour"] == c.jour else 0)
    s["jour"] = c.jour
    corps = ((c.vie.get("sante") or {}).get("gens") or {}).get(patient)
    if corps and not corps.get("decede") and corps.get("lesions"):
        lesion = max(corps["lesions"], key=lambda l: l.get("hemorragie_externe", 0) + l.get("hemorragie_interne", 0))
        minute = int(corps.get("minute", 0))
        action = "compression" if medicament and lesion.get("hemorragie_externe", 0) > 0 else "analgesie"
        try:
            SA.traiter(c, patient, None if action == "analgesie" else lesion["id"], action, minute, effet=max(200, q))
        except (KeyError, ValueError):
            pass
    examiner(c, nom, patient)
    if corps:
        MB.traiter(c, patient, q, s["ou"] == "lit", medicament)
    if medicament and corps:
        from . import repas as RP
        # La prescription dépend d’un examen et le stock est débité par intendance.
        if "repas" in c.vie:
            for carence in RP.diagnostiquer(c, patient, c.jour - 1, min(1000, q)):
                k = carence["nutriment"]
                suivi = c.vie["repas"]["gens"][patient].get("traitements", {})
                if k not in suivi:
                    RP.prescrire(c, patient, k, c.jour - 1, jours=3)
    return q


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
        voir("a de la fièvre")
    if s["douleur"] >= 200:
        voir("souffre beaucoup" if s["douleur"] >= 600 else "a mal", s["douleur"] >= 600)
    if s["mobilite"] < 700:
        voir("ne peut plus se déplacer" if s["mobilite"] < 250 else "se déplace avec peine", s["mobilite"] < 250)
    if s["etat"] == "conscient" and s["communication"] < 600:
        voir("a du mal à parler")
    for k in s["symptomes"]:
        if k != "fievre" or not s["fievre"]:
            voir(SYMPTOMES.get(k, "présente ce signe : " + k.replace("_", " ")))
    return r


def examiner(c, nom, patient, minute=None):
    """Qui soigne regarde aussi ce qu'il y a. Un bon médecin, à l'infirmerie, trouve plus souvent."""
    corps = SA.corps(c, patient) if SA.presente(c) else None
    if not corps or corps.get("decede"):
        return
    f = c.capitaine if nom == c.capitaine["nom"] else c.equipage[nom]
    s = c.vie["quarts"]["gens"][patient].get("soin") or {}
    competence = f["competence"] if f["specialite"] == "medecine" else f["competence"] // 4
    minute = int(corps["minute"] if minute is None else minute)
    for categorie in ("lesions", "infections", "neurologiques", "maladies", "expositions"):
        for fiche in corps.get(categorie, ()):
            if not fiche.get("resolue"):
                SA.diagnostiquer(c, patient, fiche["id"], minute, competence=min(1000, competence), materiel=MB.materiel(c, fiche["categorie"], s.get("ou") == "lit", patient))


def diagnostics(c, nom):
    """Ce que l'examen a établi, si le commandement y a accès. None : le médecin garde le secret."""
    corps = SA.corps(c, nom) if SA.presente(c) else None
    if not corps or not corps["diagnostics"]:
        return []
    if nom != c.capitaine["nom"] and not SA._acces_diagnostics(c, nom, "commandement", int(corps["minute"])):
        return None
    r = []
    for d in corps["diagnostics"].values():
        x = d.get("details")
        if not x:
            texte = SOUPCONS[d["suspicion"]["orientation"]] if d.get("suspicion") else ""
        elif x["type"] == "traumatisme":
            texte = f"{MECANISMES.get(x['mecanisme'], x['mecanisme'])} {_ou(x['partie'])}" + (", os touché" if "os" in x["tissus"] else "")
        elif x["type"] == "infection":
            texte = f"infection {AGENTS.get(x['agent']) or 'à ' + x['agent'].replace('_', ' ')} {_ou(x['partie'])}".strip()
        else:
            texte = {"exposition": "intoxication", "maladie": "maladie", "neurologique": "atteinte neurologique"}[x["type"]] + " : " + str(x.get("substance") or x.get("maladie") or x.get("mecanisme")).replace("_", " ")
        if texte and texte not in r:
            r.append(texte)
    return r


def a_soigner(c):
    """Les patients que personne n'a vus aujourd'hui, les plus atteints d'abord."""
    gens = c.vie["quarts"]["gens"]
    return sorted((n for n, g in gens.items() if g.get("soin") and g["soin"]["jour"] != c.jour), key=lambda n: (not AP.urgent(c, n), -gens[n]["soin"]["infection"], -jours(c, n), n))


def nuit(c, hier):
    """À minuit, une fois le jour compté : ce que chacun a vraiment guéri. Renvoie [(nom, texte, pause)]."""
    r = []
    anatomie = SA.presente(c)
    if anatomie:
        # Migration unique de l'ancien compteur, avant l'avancement du corps.
        for nom, g in list(c.vie["quarts"]["gens"].items()):
            s = g.get("soin") or {}
            corps = SA.corps(c, nom)
            charge = s.get("infection", 0)
            if corps and not corps["decede"] and charge and not s.get("infection_migree"):
                if not any(not i["resolue"] for i in corps["infections"]):
                    inf = SA.infecter(c, nom, "bacterie", min(1000, int(charge)), corps["minute"], source="migration_infirmerie")
                    if s.get("jour") == hier:
                        SA.traiter(c, nom, inf["id"], "antibiotique", corps["minute"], duree=1440, effet=max(200, s["qualite"]))
                s["infection_migree"] = True
        SA.avancer_nuit_si_besoin(c)
    for nom, g in list(c.vie["quarts"]["gens"].items()):
        s = g.get("soin")
        if not s or nom != c.capitaine["nom"] and nom not in c.equipage:
            continue
        reste, soigne = jours(c, nom), s["jour"] == hier
        q = s["qualite"] / 1000 if soigne else 0
        _, base, plus = LIEUX[s["ou"]]
        if s["ou"] == "couchette" and reste <= LEGER and not s["infection"]:
            base = 1.0
        f = c.capitaine if nom == c.capitaine["nom"] else c.equipage[nom]
        if anatomie:
            # Le repos ne guérit plus à côté du corps : le lit et le soin retirent du dommage réversible.
            SA.assister_cicatrisation(c, nom, base + plus * q)
            corps = SA.corps(c, nom)
            if corps:
                if corps["decede"]:
                    if not corps.get("carriere"):
                        c.mourir(nom, corps.get("cause") or "des suites de sa maladie")
                        corps["carriere"] = True
                    continue
                charge = max((i["charge"] for i in corps["infections"] if not i["resolue"]), default=0)
                s["infection"] = round(charge)  # projection uniquement
                s["infection_migree"] = True
                SA.projeter_repos(c, nom)
                continue
        else:
            s["avance"] += base + plus * q - 1
            n = int(s["avance"])
            s["avance"] -= n
            f["repos"] = max(c.jour, f.get("repos", 0) - n)
        if s["infection"]:
            s["infection"] += 220 - round((300 + (100 if s["ou"] == "lit" else 0)) * (0.5 + q) if soigne else 0)
            corps = SA.corps(c, nom) if anatomie else None
            if corps and not corps.get("decede") and not any(i.get("source") == "infirmerie" and not i.get("resolue") for i in corps.get("infections", ())):
                try:
                    SA.infecter(c, nom, "bacterie", max(1, int(s["infection"])), int(corps.get("minute", 0)), source="infirmerie")
                except ValueError:
                    pass
            if s["infection"] <= 0:
                s["infection"] = 0
                if corps:
                    for infection in corps.get("infections", ()):
                        if infection.get("source") == "infirmerie":
                            infection["resolue"] = True
                            infection["charge"] = 0
                r.append((nom, f"L'infection de {nom} est vaincue.", False))
            elif s["infection"] >= MORTELLE and nom in c.equipage:
                if anatomie:
                    SA.declarer_deces(c, nom, "une infection que personne n'a arrêtée")
                c.mourir(nom, "une infection que personne n'a arrêtée")
                r.append((nom, f"{nom} est mort·e de son infection.", True))
                continue
            else:
                if not anatomie:
                    f["repos"] = max(f["repos"], c.jour + 3)
                elif SA.corps(c, nom):
                    SA.projeter_repos(c, nom)
                if s["infection"] >= 600:
                    r.append((nom, f"L'infection de {nom} gagne. Sans soins, c'est une affaire de jours.", True))
        elif reste >= GRAVE and tirage(c.graine, "infection", nom, c.jour) % 100 < INFECTION[s["ou"]] * (1 - q):
            s["infection"] = 250
            r.append((nom, f"La plaie de {nom} s'infecte.", True))
        elif anatomie:
            SA.projeter_repos(c, nom)
    return r


def vue(c, plan):
    """Ce que le capitaine voit de l'infirmerie."""
    gens = c.vie["quarts"]["gens"]
    return {"lits": len(lits(plan)), "poses": len(plan.tuiles.get("medical", ())), "patients": [
        {"nom": n, "jours": jours(c, n), "ou": LIEUX[g["soin"]["ou"]][0], "lit": g["soin"]["ou"] == "lit", "vu": g["soin"]["jour"] == c.jour, "infection": g["soin"]["infection"], "arrive": g["case"] == g["soin"]["case"]}
        for n, g in gens.items() if g.get("soin")]}
