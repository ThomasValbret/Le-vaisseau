"""Le commandement à bord : le capitaine donne des objectifs, ses gens conduisent le combat.

Le capitaine nomme un responsable, de n'importe quel grade, divise les groupes et fixe leur
objectif. Le chef d'un groupe répartit ses équipes ; chacune suit son propre chef. Tous décident
d'après ce qu'ils ont vu, jamais d'après ce qui est. Ce module décide où vont les équipes ;
abordage.py et assaut.py disent ce qui leur arrive.
"""

from chantier.contenu import RANGS_COMBAT
from chantier.personnes import au_combat

from .moteur import ECHELLE, OrdreInvalide, clamp, pct
from .sauvegarde import EN_MARCHE

ARMES = {"combat": 1150, "securite": 1000, "armement": 800}  # part de la compétence utile au combat ; un tiers pour les autres
MENEURS = ("combat", "securite", "armement")
AUTORITE = {"officier": 400, "sous-officier": 350, "matelot": 250}
SANG_FROID = 500       # commandement à partir duquel un chef garde ses équipes groupées
MEMOIRE = 4            # minutes pendant lesquelles un chef croit encore ce que l'on a vu
ARMES_DU_BORD = 30     # armes et scaphandres
ROBOT = 500            # état d'une armurerie que représente chacun de ses deux robots de chaque sorte
PAR_ARMURERIE = 2
PV_ROBOT, TIR_ROBOT = 2, 500
PERTE_ECLAIREUR = 250  # chances sur mille d'y rester, en entrant chez des automates
STABILISE = 100

ORDRES = {
    "proteger": "protéger la dépêche",
    "tenir": "aller à un compartiment et le tenir",
    "nettoyer": "chercher les automates et les arrêter",
    "porter": "emporter la dépêche ailleurs",
    "reculer": "se mettre à l'abri",
}
# Part de l'équipe qui doit rester debout pour qu'elle ne rompe pas d'elle-même.
CONSIGNES = {"prudent": 700, "normal": 400, "coute": 0}
AIDE_ORDRES = """VOS ORDRES (vous fixez le but, les chefs font le reste)
  A tenir 3            le groupe A va au compartiment 3 et le tient
  A nettoyer           le groupe A cherche les automates et les arrête
  A reculer            le groupe A se met à l'abri
  A prudent            il se retire dès les premiers blessés ; ou « A normal », « A coute » que coûte
  diviser A Nour       la moitié des équipes de A forme un nouveau groupe, mené par Nour
  reunir B             le groupe B rejoint le groupe A
  confier A Nour       Nour prend le commandement du groupe A"""


def commandement(q):
    """Ce que vaut une personne à la tête des autres, de 0 à 1000. Le grade aide ; il ne suffit pas."""
    metier = 40 if q.get("specialite") in MENEURS else 20
    return clamp(AUTORITE.get(q.get("grade"), 250) + q["competence"] * metier // 100 + q.get("confiance", 500) // 10 + min(150, 30 * q.get("feu", 0)))


def titre(q):
    """Le grade, tel qu'on le dit entre combattants."""
    grade = q.get("grade", "matelot")
    return RANGS_COMBAT.get(grade, grade) if q.get("specialite") == "combat" else grade


def dotation(d):
    """Robots et matériel d'abordage, d'après les armureries en état de marche."""
    tuiles = [t["etat"] for t in d["vaisseau"]["tuiles"] if t["type"] == "armurerie" and t["etat"] >= EN_MARCHE]
    robots = sum(min(PAR_ARMURERIE, (e + ROBOT // 2) // ROBOT) for e in tuiles)
    return {"eclaireurs": robots, "robots": robots, "charges": 2 * len(tuiles), "boucliers": 2 * len(tuiles)}


class Section:
    """Ce que partagent l'abordage et l'assaut. Attend de la classe qui l'emploie : plan, chemins, cible(), nom(), intrus()."""

    # --- Former ---------------------------------------------------------------------
    def _former(self, d):
        jour, fatigue = d.get("jour", 0), d.get("vie", {}).get("fatigue", 20)
        self.gens = {}
        for nom, q in d["equipage"].items():
            if q.get("repos", 0) > jour:
                continue
            utile = max(au_combat(q, g, q["competence"] * ARMES.get(q["specialite"], 333) // ECHELLE) for g in ("tir", "melee"))
            soin = au_combat(q, "soin", q["competence"] if q["specialite"] == "medecine" else 0)
            self.gens[nom] = {"tir": (300 + utile * 45 // 100) * (200 - fatigue) // 200, "sante": ECHELLE, "dur": q.get("constitution", 60), "commande": commandement(q),
                              "titre": titre(q), "soin": soin if soin >= 300 else 0}
        rang = sorted(self.gens, key=lambda n: (-self.gens[n]["tir"], n))
        nomme = d.get("postes", {}).get("abordage")
        self.nomme = nomme if nomme in self.gens else None
        partent = rang[:ARMES_DU_BORD]
        if self.nomme and self.nomme not in partent:
            partent[-1] = self.nomme
        self.dotation = d.get("dotation") or dotation(d)
        self.materiel = dict(self.dotation)
        self.sections, self.equipes = {}, {}
        if not partent:
            return
        chef = self.nomme or self._meneur(partent)
        # Un bon chef mène plus d'équipes à la fois ; un mauvais fait de gros paquets.
        n = max(1, min((len(partent) + 1) // 3, 1 + self.gens[chef]["commande"] // 200))
        menent = [chef, *sorted((x for x in partent if x != chef), key=lambda x: (-self.gens[x]["commande"], x))[:n - 1]]
        suivent = [x for x in partent if x not in menent]
        for i, m in enumerate(menent):
            self.equipes[f"A{i + 1}"] = {"gens": [m, *suivent[i::n]], "robots": [], "bouge": False, "but": None, "coupe": 0, "vu": None, "recul": False, "attente": 0, "lieu": None}
        for i in range(self.materiel.pop("robots")):
            list(self.equipes.values())[i % n]["robots"].append(PV_ROBOT)
        for e in list(self.equipes.values())[:self.materiel["boucliers"]]:
            e["bouclier"] = True
        self.sections["A"] = {"chef": chef, "ordre": self.PREMIER_ORDRE, "lieu": None, "consigne": "normal"}

    def _meneur(self, noms):
        return max(sorted(noms), key=lambda n: self.gens[n]["commande"])

    def elan(self, equipe):
        """Ce que le chef du groupe apporte au tir de ses gens, en pour mille : on tire mieux quand on sait sur quoi."""
        return 850 + self.gens[self.sections[equipe[0]]["chef"]]["commande"] // 4

    def membres(self, groupe):
        return [k for k in self.equipes if k[0] == groupe]

    def valides(self, groupe):
        return [k for k in self.membres(groupe) if self.debout(k)]

    def debout(self, equipe):
        return [n for n in self.equipes[equipe]["gens"] if self.gens[n]["sante"] > 400]

    # --- Ce que l'on sait ------------------------------------------------------------------
    def _observer(self, *aussi):
        """Lève le brouillard là où l'on est, là où un robot regarde, et partout où une caméra nous obéit."""
        for lieu in self.noms:
            if self.vus(lieu) is not None or lieu in aussi:
                self.explores.add(lieu)
                self.connu[lieu] = self.intrus(lieu), self.pas

    def _eclairer(self):
        """Un robot d'exploration passe devant chaque équipe en marche : elle n'entre plus à l'aveugle."""
        libres = self.materiel["eclaireurs"]
        for k, e in self.equipes.items():
            e["vu"] = None
            if not libres or e["but"] is None or not self.debout(k):
                continue
            suivant = self._etape(e)
            if suivant is None:
                continue
            libres -= 1
            e["vu"] = suivant
            neuf = suivant not in self.explores
            self._observer(suivant)
            n = self.intrus(suivant)
            if n and self._de("eclaireur", self.pas, k) < PERTE_ECLAIREUR:
                self.materiel["eclaireurs"] -= 1
                self._noter(f"Le robot d'exploration de {k} montre {n} automate(s) dans {self.nom(suivant)}, puis plus rien.")
            elif n or neuf:
                self._noter(f"Le robot d'exploration de {k} entre dans {self.nom(suivant)} : " + (f"{n} automate(s)." if n else "personne."))

    def menaces(self):
        """{compartiment: automates} selon ce que l'on a vu récemment."""
        return {l: n for l, (n, quand) in self.connu.items() if n and self.pas - quand <= MEMOIRE}

    # --- Les ordres du capitaine -------------------------------------------------------------
    def _groupe(self, groupe):
        self._verifier()
        if groupe not in self.sections:
            raise OrdreInvalide("Groupes : " + (", ".join(self.sections) or "aucun, personne n'est valide") + ".")
        if not self.valides(groupe):
            raise OrdreInvalide(f"Le groupe {groupe} n'a plus personne debout.")
        return self.sections[groupe]

    def ordonner(self, groupe, ordre, lieu=None):
        s = self._groupe(groupe)
        if ordre not in ORDRES:
            raise OrdreInvalide("Objectifs : " + ", ".join(ORDRES) + ".")
        if ordre in ("tenir", "porter"):
            if lieu is None:
                raise OrdreInvalide("Quel compartiment ? Exemple : A tenir 3.")
            if any(self.equipes[k]["lieu"] != lieu and self.chemin(self.equipes[k]["lieu"], lieu) is None for k in self.valides(groupe)):
                raise OrdreInvalide("Aucune porte n'y mène.")
        if ordre in ("porter", "proteger") and self.PREMIER_ORDRE != "proteger":
            raise OrdreInvalide("Il n'y a rien à protéger ici.")
        if ordre == "porter" and self.but == "prendre":
            raise OrdreInvalide("Vous ne portez pas de dépêche.")
        s.update(ordre=ordre, lieu=lieu)
        for k in self.membres(groupe):
            self.equipes[k]["recul"] = False

    def consigner(self, groupe, consigne):
        if consigne not in CONSIGNES:
            raise OrdreInvalide("Consignes : " + ", ".join(CONSIGNES) + ".")
        self._groupe(groupe)["consigne"] = consigne

    def personne_de(self, groupe, mot):
        from .interface import simplifier
        trouves = [n for k in self.membres(groupe) for n in self.debout(k) if simplifier(n).startswith(simplifier(mot))]
        if len(trouves) != 1:
            raise OrdreInvalide(f"{'Plusieurs personnes' if trouves else 'Personne'} de ce nom, debout, dans le groupe {groupe}.")
        return trouves[0]

    def confier(self, groupe, mot):
        s = self._groupe(groupe)
        s["chef"] = self.personne_de(groupe, mot)
        return s["chef"]

    def diviser(self, groupe, mot=""):
        """La moitié des équipes, ou des gens s'il n'y a qu'une équipe, suit un autre chef."""
        s, ks = self._groupe(groupe), self.valides(groupe)
        libre = next((x for x in "ABCDEF" if x not in self.sections), None)
        if libre is None:
            raise OrdreInvalide("Six groupes au plus.")
        chef = self.personne_de(groupe, mot) if mot else None
        if chef == s["chef"]:
            raise OrdreInvalide(f"{chef} mène déjà le groupe {groupe}.")
        if len(ks) == 1:
            e = self.equipes[ks[0]]
            if len(self.debout(ks[0])) < 4:
                raise OrdreInvalide("Il faut au moins quatre personnes debout.")
            garde = [s["chef"]] if s["chef"] in e["gens"] else []
            partent = ([chef] if chef else []) + [n for n in self.debout(ks[0]) if n not in (*garde, chef)]
            partent = partent[:len(self.debout(ks[0])) // 2]
            e["gens"] = [n for n in e["gens"] if n not in partent]
            self.equipes[f"{libre}1"] = {**e, "gens": partent, "robots": [e["robots"].pop() for _ in range(len(e["robots"]) // 2)]}
        else:
            du_chef = [k for k in ks if s["chef"] in self.equipes[k]["gens"]]
            de_l_autre = [k for k in ks if chef in self.equipes[k]["gens"]]
            if chef and du_chef == de_l_autre:  # il change d'équipe pour prendre la sienne
                nouvelle = next(k for k in ks if k not in du_chef)
                self.equipes[du_chef[0]]["gens"].remove(chef)
                self.equipes[nouvelle]["gens"].insert(0, chef)
                de_l_autre = [nouvelle]
            partent = (de_l_autre + [k for k in reversed(ks) if k not in (*du_chef, *de_l_autre)])[:len(ks) // 2]
            for i, k in enumerate(partent, 1):
                if self.porteur == k:
                    self.porteur = f"{libre}{i}"
                self.equipes[f"{libre}{i}"] = self.equipes.pop(k)
        gens = [n for k in self.valides(libre) for n in self.debout(k)]
        self.sections[libre] = {**s, "chef": chef or self._meneur(gens)}
        return libre

    def reunir(self, groupe):
        self._groupe(groupe)
        vers = next((g for g in self.sections if g != groupe and self.valides(g)), None)
        if vers is None:
            raise OrdreInvalide("Il n'y a pas d'autre groupe.")
        n = max(int(k[1:]) for k in self.membres(vers))
        for i, k in enumerate(self.membres(groupe), n + 1):
            if self.porteur == k:
                self.porteur = f"{vers}{i}"
            self.equipes[f"{vers}{i}"] = self.equipes.pop(k)
        del self.sections[groupe]
        return vers

    # --- Ce que décident les chefs ----------------------------------------------------------------
    def _conduire(self):
        """Une minute de commandement : chaque chef de groupe donne un but à ses équipes, qui le suivent plus ou moins vite."""
        for g, s in self.sections.items():
            ks = self.valides(g)
            if not ks:
                continue
            if self.gens[s["chef"]]["sante"] <= 400:
                ancien, s["chef"] = s["chef"], self._meneur([n for k in ks for n in self.debout(k)])
                self._noter(f"{ancien} ne répond plus. {s['chef']} prend le groupe {g} : une minute de flottement.")
                continue
            talent = self.gens[s["chef"]]["commande"]
            buts = self._repartir(s, ks, talent >= SANG_FROID)
            for k in ks:
                e = self.equipes[k]
                if self._rompre(k, CONSIGNES[s["consigne"]]):
                    continue
                suit = 400 + talent * 2 // 5 + self.gens[self._meneur(self.debout(k))]["commande"] // 5
                if self._de("ordre", self.pas, k) < suit:
                    e["but"] = buts[k] if buts[k] != e["lieu"] else None

    def _rompre(self, k, seuil):
        """Une équipe trop touchée se retire d'elle-même, et ne revient que sur un nouvel ordre."""
        e = self.equipes[k]
        if not e["recul"] and len(self.debout(k)) * ECHELLE < seuil * len(e["gens"]) and self.menaces().get(e["lieu"]):
            e["recul"] = True
            self._noter(f"L'équipe {k} se retire vers {self.nom(self.refuge())}.")
        if e["recul"]:
            e["but"] = self.refuge() if self.refuge() != e["lieu"] else None
        return e["recul"]

    def _pres(self, de, lieux):
        return min(sorted(lieux), key=lambda l: 0 if l == de else len(self.chemin(de, l) or range(99)), default=None)

    def _repartir(self, s, ks, sang_froid):
        ordre, menaces, tete = s["ordre"], self.menaces(), self.equipes[ks[0]]["lieu"]
        if ordre == "reculer":
            return dict.fromkeys(ks, self.refuge())
        if ordre == "porter":
            if self.porteur is None:
                if any(self.equipes[k]["lieu"] == self.cible() for k in ks):
                    self.porteur = next(k for k in ks if self.equipes[k]["lieu"] == self.cible())
                    self._noter(f"L'équipe {self.porteur} prend la dépêche.")
                else:
                    return dict.fromkeys(ks, self.cible())
            return dict.fromkeys(ks, s["lieu"])
        if ordre == "nettoyer":
            if not menaces:  # on fouille : d'abord l'inconnu, puis ce que l'on n'a plus vu depuis longtemps
                vieux = sorted(self.noms, key=lambda l: (self.connu[l][1] if l in self.connu else -1, l))
                return {k: vieux[i % len(vieux)] for i, k in enumerate(ks)} if not sang_froid else dict.fromkeys(ks, vieux[0])
            if sang_froid:
                return self._ensemble(ks, self._pres(tete, menaces), menaces)
            return {k: self._pres(self.equipes[k]["lieu"], menaces) for k in ks}
        but = self.cible() if ordre == "proteger" else s["lieu"]
        if sang_froid or not menaces or ordre == "tenir":
            return self._ensemble(ks, but, menaces) if sang_froid else dict.fromkeys(ks, but)
        # Sans sang-froid, une équipe reste et les autres courent au bruit.
        return {k: but if k == ks[0] else self._pres(self.equipes[k]["lieu"], menaces) for k in ks}

    def _ensemble(self, ks, but, menaces):
        """On n'entre pas seul chez des automates : la première équipe attend les autres, deux minutes au plus."""
        r = dict.fromkeys(ks, but)
        for k in ks:
            e = self.equipes[k]
            suivant = self._etape({**e, "but": but}) if e["lieu"] != but else None
            derriere = [x for x in ks if x != k and self.equipes[x]["lieu"] not in (e["lieu"], but)]
            if suivant is not None and menaces.get(suivant) and derriere and not menaces.get(e["lieu"]) and e["attente"] < 2:
                r[k], e["attente"] = e["lieu"], e["attente"] + 1
            elif suivant is not None and not menaces.get(suivant):
                e["attente"] = 0
        return r

    # --- Robots de combat et soins ---------------------------------------------------------------
    def _soigner(self):
        """Un soignant debout, au calme, remet une personne sur pied par minute."""
        for lieu in {e["lieu"] for e in self.equipes.values()}:
            if self.intrus(lieu):
                continue
            ici = [n for e in self.equipes.values() if e["lieu"] == lieu for n in e["gens"]]
            blesses = sorted((n for n in ici if 0 < self.gens[n]["sante"] <= 400), key=lambda n: (-self.gens[n]["sante"], n))
            soignants = [n for n in ici if self.gens[n]["soin"] and self.gens[n]["sante"] > 400]
            for soignant, n in zip(soignants, blesses):
                if self._de("soin", self.pas, soignant) < self.gens[soignant]["soin"]:
                    self.gens[n]["sante"] = 450
                    self._noter(f"{soignant} remet {n} debout.")

    def _blesser(self, lieu, i, nom):
        """Un coup reçu. Un soignant présent peut retenir une vie. Renvoie de quoi le dire."""
        q = self.gens[nom]
        q["sante"] = clamp(q["sante"] - (250 + self._de("gravite", self.pas, lieu, i) * 45 // 100) * (260 - q["dur"]) // 200)
        if q["sante"]:
            return f"{nom} {pct(q['sante'])}"
        soignant = next((n for k, e in self.equipes.items() if e["lieu"] == lieu for n in self.debout(k) if self.gens[n]["soin"] and n != nom), None)
        if soignant and self._de("sauve", self.pas, lieu, i) < self.gens[soignant]["soin"]:
            q["sante"] = STABILISE
            return f"{nom}, que {soignant} garde en vie"
        return f"{nom} mort·e"

    # --- Écran --------------------------------------------------------------------------------------
    def tableaux_du_bord(self):
        groupes, equipes = [], []
        for g, s in self.sections.items():
            but = {"tenir": f"tenir {self.nom(s['lieu'])}", "porter": f"emporter vers {self.nom(s['lieu'])}"}[s["ordre"]] if s["ordre"] in ("tenir", "porter") else self.dire(ORDRES[s["ordre"]])
            q = self.gens[s["chef"]]
            groupes.append([g, f"{s['chef']}, {q['titre']}", pct(q["commande"]), but, {"coute": "coûte que coûte"}.get(s["consigne"], s["consigne"])])
        for k, e in self.equipes.items():
            avec = [f"{len(e['robots'])} robot(s)"] * bool(e["robots"]) + ["boucliers"] * bool(e.get("bouclier")) + ["la dépêche"] * (self.porteur == k)
            etat = "hors de combat" if not self.debout(k) else "se retire" if e["recul"] else f"vers {self.nom(e['but'])}" if e["but"] is not None else "en place"
            equipes.append([k, ", ".join(f"{n} {pct(self.gens[n]['sante'])}" for n in e["gens"]), self.nom(e["lieu"]), etat, self.dire(", ".join(avec))])
        return [{"titre": "Groupes", "colonnes": ["", "Mené par", "Commande", "Objectif", "Consigne"], "lignes": groupes},
                {"titre": "Équipes", "colonnes": ["", "Qui", "Où", "Fait quoi", "Avec"], "lignes": equipes}]

    def ligne_materiel(self):
        m = self.materiel
        return f"Matériel : {m['eclaireurs']} robot(s) d'exploration, {sum(len(e['robots']) for e in self.equipes.values())} de combat, {m['charges']} charge(s) de découpe." if any(self.dotation.values()) else "Aucun matériel d'abordage : il se range dans une armurerie."


def executer_ordre(a, mots):
    """Les ordres du capitaine, communs à l'abordage et à l'assaut. Renvoie None si ce n'en est pas un."""
    cle, reste = mots[0], mots[1:]
    if cle == "diviser" and reste:
        g = a.diviser(reste[0].upper(), " ".join(reste[1:]))
        return f"Groupe {g} : {a.sections[g]['chef']} le mène, avec {', '.join(n for k in a.membres(g) for n in a.equipes[k]['gens'] if n != a.sections[g]['chef']) or 'personne'}."
    if cle == "reunir" and reste:
        return f"Tous suivent le groupe {a.reunir(reste[0].upper())}."
    if cle == "confier" and len(reste) > 1:
        return f"{a.confier(reste[0].upper(), ' '.join(reste[1:]))} mène le groupe {reste[0].upper()}."
    if len(cle) == 1 and reste:
        g, ordre = cle.upper(), reste[0]
        if ordre in CONSIGNES:
            a.consigner(g, ordre)
            return f"Groupe {g} : consigne reçue."
        if ordre not in ORDRES and ordre[0].isdecimal():
            reste = ["tenir", *reste]
        lieu = a.lieu(" ".join(reste[1:])) if len(reste) > 1 else None
        a.ordonner(g, reste[0], lieu)
        s = a.sections[g]
        return a.dire(f"{s['chef']} a compris : {ORDRES[s['ordre']]}" + (f", {a.nom(lieu)}" if lieu is not None and s["ordre"] in ("tenir", "porter") else "") + ".")
    return None
