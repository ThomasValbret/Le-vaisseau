"""Façade du client 3D : la carrière historique, vue par le moteur physique.

Le client Qt lit `sim`, `profils` et quelques commandes. Toute règle de carrière
passe par `Carriere`. Cette façade ne tient ni relations, ni budget, ni acte parallèles.
"""

import json
from pathlib import Path

from chantier import bord3d as B3
from chantier import capacites3d as CAP
from chantier import contenu as C
from chantier import cameras as CAM
from chantier import detours as DT
from chantier import dossiers as D
from chantier import infirmerie as INF
from chantier import histoire as H
from chantier import intendance as INT
from chantier import objets_bord as OB
from chantier import pesanteur as PS
from chantier import quarts as Q
from chantier import repas as RP
from chantier import savoir as S
from chantier.carriere import Carriere
from chantier.fichiers import ecrire
from chantier.interface import executer
from chantier.histoire import tirage
from chantier.spatial3d import add, mul, norme
from chantier.vaisseau import Interdit
from objets.atelier import Plan
from objets.atelier import modele as plan_modele
from objets.drones import montables
from societe import arsenal as SA
from societe import reseau as SO
from technologies.catalogue import INSTALLATIONS, TECHNOS
from vaisseau import escadrille
from vaisseau import espace
from vaisseau.campagne import appliquer
from vaisseau.combat3d import Combat3D
from vaisseau.commandement3d import MODES, SERVICES
from vaisseau.escadrille import etat as etat_drone


class PartieHybride:
    def __init__(self, carriere, fichier=None, *, jeu=None):
        self._jeu = None
        self._c = carriere
        self.fichier = fichier
        if jeu is None:
            Q.activer(self.c)
            if getattr(self.c, "bord3d", None) is None:
                B3.ouvrir(self.c, self.c.vie.get("bord3d"))
            self._preparer_drones()
        self.combat = None
        self.delegations = self.c.vie.get("delegations_services", {})
        self.propositions_bord = []
        self.sequence_bord = 0
        self.instructions = {}
        self.banc_seul = False
        if jeu is not None:
            self.raccorder(jeu)
        elif getattr(self.c, "activite_spatiale", None):
            # Une carrière reprise en vol ne doit pas revenir à Q.avancer
            # seul et abandonner son calcul déjà enregistré.
            self.raccorder()

    def raccorder(self, jeu=None):
        """Une façade native adopte le contrôleur existant. Les façades internes
        à Combat3D et les anciens bancs de tests ne fabriquent pas de contrôleur.
        """
        if self._jeu is not None:
            if jeu is not None and jeu is not self._jeu:
                raise Interdit("Cette vue appartient déjà à une autre partie.")
            return self._jeu
        if self._combat is not None:
            raise Interdit("Terminez l'exercice isolé avant de raccorder une carrière.")
        from .jeu import Jeu
        if jeu is not None and jeu.c is not self._c:
            raise Interdit("Le contrôleur et la vue doivent partager la même carrière.")
        self._jeu = jeu if jeu is not None else Jeu(self.fichier, carriere=self._c)
        return self._jeu

    @property
    def jeu(self):
        return self._jeu

    @property
    def c(self):
        return self._jeu.c if self._jeu is not None else self._c

    @c.setter
    def c(self, valeur):
        if self._jeu is not None:
            self._jeu.c = valeur
        else:
            self._c = valeur

    @property
    def combat(self):
        return self._jeu.b if self._jeu is not None else self._combat

    @combat.setter
    def combat(self, valeur):
        if self._jeu is not None:
            raise Interdit("Le contrôleur de carrière tient les engagements.")
        self._combat = valeur

    def agir(self, action):
        e = self.raccorder().agir(action)
        self.dernier_etat = e
        if e.get("refus"):
            raise Interdit(e["refus"])
        return e

    @classmethod
    def nouvelle(cls, graine="parole"):
        from .jeu import Jeu
        jeu = Jeu(graine=graine)
        return cls(jeu.c, jeu=jeu)

    @classmethod
    def charger(cls, fichier):
        p = Path(fichier)
        d = json.loads(p.read_text(encoding="utf-8"))
        if d.get("format") == "vaisseau-3d" or "simulation" in d:
            raise ValueError("Cette sauvegarde vient du banc 3D seul. Ouvrez une carrière : python3 -m vaisseau --jouer FICHIER")
        from .jeu import Jeu
        jeu = Jeu(str(p), carriere=Carriere.importer(d))
        return cls(jeu.c, str(p), jeu=jeu)

    def sauver(self, fichier):
        if self._jeu is not None:
            self.agir({"type": "sauver", "fichier": str(fichier)})
        else:
            ecrire(fichier, json.dumps(self.c.exporter(), ensure_ascii=False))
        self.fichier = str(fichier)

    @property
    def sim(self):
        return self.c.bord3d

    @property
    def bord(self):
        return self.c.bord

    @property
    def profils(self):
        r = {n: {"grade": p.get("grade", ""), "specialite": p.get("specialite", ""), "appreciation": D.lisible(self.c, n)["appreciation"]} for n, p in self.c.equipage.items()}
        cap = self.c.capitaine
        r[cap["nom"]] = {"grade": cap.get("grade", ""), "specialite": cap.get("specialite", "navigation"), "appreciation": D.lisible(self.c, cap["nom"])["appreciation"]}
        return r

    @property
    def capitaine(self):
        return self.c.capitaine["nom"]

    @property
    def graine(self):
        return self.c.graine

    @property
    def lieu(self):
        return self.c.lieu

    @property
    def societe(self):
        return self.c.societe

    @property
    def monde(self):
        return self.c.monde

    @property
    def contacts(self):
        return self.c.contacts

    def initialiser_monde(self):
        return None

    def avancer_monde(self):
        return None

    @property
    def relations(self):
        return self.c.relations

    @property
    def service(self):
        return self.c.service

    @property
    def echelon(self):
        return self.c.echelon

    @property
    def eclats(self):
        return self.c.eclats

    @property
    def acte(self):
        return self.c.acte

    @property
    def postes(self):
        return self.c.postes

    @property
    def grade(self):
        return self.c.grade["nom"]

    @property
    def jour_monde(self):
        return float(self.c.jour)

    @property
    def mission(self):
        if not self.c.mission:
            return None
        m = self.c.mission
        return {"contenu": m["contenu"], "phase": "decision" if self.c.etape() else "route", "etape": m.get("etape", 0), "auto": True,
                "cible": (0, 0, 0), "port_cible": m["contenu"].get("vers")}

    @property
    def amarre(self):
        return not bool(self.c.mission)

    @property
    def repere(self):
        return "local"

    def offre(self):
        m = self.c.mission_suivante()
        return {"id": m.get("id", m.get("titre", "mission")), "titre": m.get("titre", ""), "vers": m.get("vers", ""),
                "texte": m.get("texte", m.get("ordre", "")), "ordre": m.get("ordre", "")}

    def dossier(self, nom):
        d = self.c.dossier(nom)
        if isinstance(d, str):
            return d
        return d

    def avancer(self, dt):
        if self._jeu is not None:
            self.dernier_etat = self._jeu.avancer_secondes(dt)
            if self.dernier_etat.get("refus"):
                raise Interdit(self.dernier_etat["refus"])
            return self.sim.tableau()
        if self.combat:
            if self.combat.fin:
                self.combat.rappel_apres_combat(max(1, min(60, int(dt))))
                return self.sim.tableau()
            r = self.combat.avancer(max(1, min(60, int(dt))))
            self.combat.pause = r["pause"]
            return self.sim.tableau()
        Q.avancer_secondes(self.c, dt, 1 if dt <= 1800 else 10)
        return self.sim.tableau()

    def partir(self):
        if self._jeu is not None:
            return self.commande("partir")
        self.c.choisie = self.c.choisie or self.c.mission_suivante()
        self.c.partir()
        B3.synchroniser(self.c)

    def choisir(self, i):
        if self._jeu is not None:
            return self.commande(str(int(i) + 1))
        self.c.choisir(int(i) + 1)

    def promouvoir(self, merite=True):
        self._exiger_commandement()
        if merite:
            raise Interdit("Le grade se gagne par les missions d'éclat. Il n'y a pas de promotion au clic.")
        return self.c.promotion()

    def nommer(self, poste, nom):
        self._exiger_commandement()
        self.c.nommer(poste, nom)

    def soigner(self, nom, patient):
        """Ordonne un soin de carrière. L'infirmerie traite aussi la lésion anatomique."""
        self._exiger_commandement()
        return Q.ordonner(self.c, nom, {"quoi": "soigner", "cible": patient})

    def aliter(self, nom, lit=True, a_la_place=None):
        self._exiger_commandement()
        return INF.aliter(self.c, Q.Plan(self.c), nom, lit, a_la_place)

    def reparer_a_quai(self):
        """Commande les réparations de chantier. Le volume ne se reconstruit qu'après, et seulement si les cases changent."""
        self._exiger_commandement()
        rendu = self.c.reparer()
        B3.actualiser(self.c)
        return rendu

    def passer_a_quai(self, jours=1):
        if self._jeu is not None:
            self.commande(f"jours {int(jours)}")
            return self.c.jour
        self.c.passer(int(jours))
        B3.actualiser(self.c)
        return self.c.jour

    def liberer(self):
        self._exiger_commandement()
        if self.c.mission:
            raise ValueError("Mission en cours : le départ a déjà largué les amarres.")
        if not self.c.choisie:
            self.c.choisir(1)
        self.c.partir()
        B3.synchroniser(self.c)
        self.autoriser_navigation("prudent")

    def accoster(self):
        self._exiger_commandement()
        if DT.port_amarrage(self.c) is not None:
            return "Déjà à quai."
        voyage = (self.c.vie.get("quarts") or {}).get("voyage")
        if not voyage or voyage.get("but", "arrivee") != "arrivee":
            raise Interdit("Aucune arrivée à confirmer.")
        if Q.accoster(self.c) is None:
            raise Interdit("Hors enveloppe d'arrivée du port.")
        if DT.amarre(self.c):
            return "Amarré. Les travaux à quai se poursuivent."
        if self.c.mission:
            return "Rendez-vous atteint. Une décision reste à prendre."
        B3.synchroniser(self.c)
        return "Accostage confirmé."

    def navigation(self, actif=True):
        self._exiger_commandement()
        if actif:
            return self.autoriser_navigation(B3.delegation_navigation(self.c) or "prudent")
        return Q.naviguer(self.c, None)

    def autoriser_navigation(self, mode="prudent"):
        self._exiger_commandement()
        if mode not in ("prudent", "rapide", "economique"):
            raise ValueError("Navigation déléguée : prudent, rapide ou economique.")
        return Q.naviguer(self.c, mode)

    def distance(self):
        if not self.c.mission or not self.c.vie.get("solaire"):
            return None
        from chantier import bord3d as B3
        from societe import orbites as R
        vers = self.c.mission["contenu"].get("vers")
        if not vers:
            return None
        port = [x * B3.UA for x in R.position(self.c.societe, vers, R.mois_du_jour(self.c.societe, self.c.jour))]
        return B3.norme(B3.sub(tuple(self.c.vie["solaire"]["position"]), tuple(port)))

    def jours_restants(self):
        if not self.c.mission:
            return 0
        return max(0, int(self.c.mission["duree"]) - int(self.c.mission["jours"]))

    def allumer_incendie(self, case3d):
        case = getattr(self.c, "cases_chantier", {}).get(tuple(case3d))
        if case is None:
            raise ValueError("Cette case n'appartient pas au plan de la carrière.")
        texte = OB.allumer(self.c, case)
        B3.synchroniser(self.c)
        return texte

    def refus_choix(self, i):
        options = self.c.choix() if self.c.etape() else []
        if not 0 <= i < len(options):
            return "Choix inconnu"
        return options[i][1]

    def technologies_visibles(self):
        offres = set(S.offre(self.c.bord, self.c.lieu)) if not self.c.mission else set()
        return [{"id": k, "nom": TECHNOS[k].nom, "domaine": TECHNOS[k].domaine,
                 "etat": self.c.bord.etats.get(k, 0), "installee": k in getattr(self.c.bord, "installees", ()),
                 "vente": k in offres, "licence": S.prix_licence(k), "influence": S.prix(k),
                 "installation": INSTALLATIONS[TECHNOS[k].installation][0],
                 "etude": k in self.c.bord.file, "heures": self.c.bord.reste.get(k),
                 "effets": TECHNOS[k].texte_vaisseau}
                for k in sorted(self.c.bord.visibles(), key=lambda k: (TECHNOS[k].domaine, TECHNOS[k].palier, k))]

    @property
    def installations_3d(self):
        noms = []
        for t in self.c.travaux:
            if not isinstance(t, dict):
                continue
            titre = t.get("techno") or t.get("action") or "travail"
            noms.append({"id": t.get("techno") or titre, "nom": str(titre), "reste": float(t.get("reste", 0) or 0)})
        return noms

    def acheter_technologie(self, k):
        self._exiger_commandement()
        prix = self.c.acquerir(k)
        B3.synchroniser(self.c)
        return prix

    def etudier_technologie(self, k, nom=None):
        self._exiger_commandement()
        return self.c.etudier(k)

    def installer_technologie(self, k, nom=None):
        self._exiger_commandement()
        resultat = self.c.installer(k)
        B3.synchroniser(self.c)
        return resultat

    def regler_repas(self, mode):
        self._exiger_commandement()
        if mode not in RP.MODES:
            raise Interdit("Distribution : collectif ou personnel.")
        return INT.commande(self.c, [mode])

    def ouvrir_repas(self, creneau, ouvert):
        self._exiger_commandement()
        return INT.commande(self.c, [creneau, "oui" if ouvert else "non"])

    def porte(self, case, ouvrir, nom=None):
        """Le plan ne télécommande pas une porte : l'acteur rejoint son contrôle."""
        self._exiger_commandement()
        return Q.ordonner(self.c, nom or self.capitaine,
                         {"quoi": "porte", "case3d": list(case), "ouvrir": ouvrir})

    def colmater(self, case, face, nom=None):
        """Ordre de travail : trajet, composant transporté et temps des quarts."""
        self._exiger_commandement()
        return Q.ordonner(self.c, nom or self.capitaine,
                         {"quoi": "colmater", "case3d": list(case), "face": list(face)})

    def deplacer(self, nom, case3d):
        self._exiger_commandement()
        case = getattr(self.c, "cases_chantier", {}).get(tuple(case3d))
        if case is None:
            raise Interdit("Cette case n'appartient pas au plan de la carrière.")
        return Q.ordonner(self.c, nom, {"quoi": "aller", "case": list(case)})

    def basculer_bottes(self, nom=None):
        self._exiger_commandement()
        if not self.c.technos["bottes_magnetiques"]:
            raise Interdit("Personne ne sait encore faire des bottes magnétiques : il faut le découvrir.")
        if nom:
            voulu = not PS.bottes_de(self.c, nom)
            if voulu and not PS.bottes(self.c):
                raise Interdit("Il faut des bottes fabriquées et l'accord du bord. Le drapeau seul ne suffit pas.")
            PS.porter_bottes(self.c, nom, voulu)
            B3.synchroniser(self.c)
            return voulu
        voulu = not PS.bottes(self.c)
        if voulu and PS.paires(self.c) <= 0:
            raise Interdit("Aucune paire à bord. Fabriquez des bottes avant de les autoriser.")
        self.c.vie.setdefault("gravite", {})["bottes"] = voulu
        B3.synchroniser(self.c)
        return voulu

    def refuser_banc(self, quoi):
        raise Interdit(f"{quoi} se joue dans la carrière, pas par un essai du banc 3D.")

    def _exiger_commandement(self):
        if self._jeu is not None and not self._jeu.commandement_disponible:
            raise Interdit("Le commandement est indisponible.")

    def nouvelles_monde(self):
        """Les dépêches reçues, avec leur source, date et fiabilité ; pas le journal."""
        return [{"date": H.date(mois), "texte": texte, "fiabilite": fiab, "source": source}
                for mois, texte, fiab, source in SO.entendues(self.c.societe, self.c.monde)]

    def commande(self, ligne):
        """Une commande de carrière, la même que la page et le terminal."""
        if self._jeu is not None:
            e = self.agir({"type": "ligne", "ligne": str(ligne)})
            return "\n".join(e.get("console", ())[-8:])
        self.c, texte, _ = executer(self.c, ligne)
        if getattr(self.c, "bord3d", None) is not None:
            B3.actualiser(self.c)
        return texte

    def _responsable(self, poste):
        return self.c.postes.get(poste) or "Service de quart"

    def _proposer(self, service, code, texte, raison):
        if any(p["service"] == service and p["code"] == code for p in self.propositions_bord):
            return
        self.sequence_bord = int(getattr(self, "sequence_bord", 0)) + 1
        _, poste = SERVICES[service]
        self.propositions_bord.append({"id": self.sequence_bord, "service": service, "code": code,
                                       "qui": self._responsable(poste), "texte": texte, "raison": raison})

    def actualiser_commandement(self):
        """Lit la carrière et propose ce que le capitaine doit trancher."""
        self.delegations = self.c.vie.get("delegations_services", {})
        c = self.c
        if c.mission and B3.delegation_navigation(c) and not self.combat:
            self._proposer("navigation", "route", "Laisser la navigation suivre le plan choisi.",
                           "La délégation reste celle de la carrière. Reprendre la main la coupe.")
        else:
            self.propositions_bord = [p for p in self.propositions_bord if p["service"] != "navigation"]
        vu = CAM.suivre(c)
        if vu["feux"] or vu["alarmes"]:
            self._proposer("machines", "inspection", "Demander un compte rendu d'avaries.",
                           "Une observation ou une alarme connue justifie de consulter le service.")
        else:
            self.propositions_bord = [p for p in self.propositions_bord if p["code"] != "inspection"]
        self.propositions_bord = [p for p in self.propositions_bord if p["code"] != "soin"]
        return self.propositions_bord

    def rapports_services(self):
        c = self.c
        ret = {}
        for k, (nom, poste) in SERVICES.items():
            mode = self.delegations.get(k, "direct")
            ret[k] = {"nom": nom, "responsable": self._responsable(poste), "officier": bool(c.postes.get(poste)),
                      "mode": mode if mode in MODES else "direct"}
        for service in CAM.SERVICES_RAPPORTS:
            ret[service].update(CAM.rapport_bord(c, service))
        from chantier import medecine_bord as MB
        rapport = (self.jeu.vue_medicale() if self.jeu is not None else MB.vue_bord(c)) or {}
        source = rapport.get("source")
        texte = (f"Rapport de {source} · jour {rapport['jour']} · {rapport['statut']}"
                 if source else "Aucun rapport médical reçu.")
        ret["medical"].update(rapport=texte, source=source, date=rapport.get("date"),
                              statut=rapport.get("statut", "inconnu"))
        ret["transmissions"]["rapport"] = "Le journal du bord dit ce qui a été entendu."
        ret["securite"].update(CAM.rapport_bord(c, "securite"))
        return ret

    def demander_rapport(self, service, nom=None):
        self._exiger_commandement()
        if service == "medical":
            from chantier import medecine_bord as MB
            rapport = MB.demander_rapport(self.c, nom)
            return f"Rapport transmis par {rapport['source']}."
        return CAM.demander_rapport(self.c, service, nom)

    def confier_service(self, service, mode):
        """Confie un service. Un mode de pupitre, ou le nom de la personne à nommer."""
        self._exiger_commandement()
        if service in SERVICES and mode in MODES:
            poste = SERVICES[service][1]
            nom = self.c.postes.get(poste) or next((n for n,f in self.c.equipage.items() if f["specialite"] == service), None)
            if not nom:
                raise Interdit("Aucun interlocuteur nommé dans ce service.")
            Q._transmettre_consigne(self.c, nom, "service", {"service": service, "mode": mode})
            return mode
        poste = SERVICES[service][1] if service in SERVICES else service
        if mode in (None, "", "direct", "delegue"):
            titulaire = self.c.postes.get(poste)
            if not titulaire:
                raise ValueError("Nommez la personne à qui confier ce service.")
            return titulaire
        return self.c.nommer(poste, mode)

    def repondre_avis(self, i, oui):
        self._exiger_commandement()
        avis = next((x for x in self.propositions_bord if x["id"] == i), None)
        if avis is None:
            raise ValueError("Avis périmé")
        if oui and avis["code"] == "route":
            self.autoriser_navigation("prudent")
        elif oui and avis["code"] == "inspection":
            self.demander_rapport("machines")
        elif not oui:
            self.sim.noter("Avis refusé : " + avis["texte"])
        self.propositions_bord = [p for p in self.propositions_bord if p["id"] != i]
        return avis

    def poste_actif(self, poste):
        return bool(self.c.postes.get(poste))

    def engager_combat(self, adversaire="chasseur"):
        if self._jeu is not None:
            raise Interdit("En carrière, désignez un contact du monde avec attaquer NAVIRE.")
        if self.combat:
            raise ValueError("Combat déjà engagé")
        if not self.c.mission:
            raise ValueError("Combat spatial : il faut être en route.")
        self._preparer_drones()
        self.sim.arreter()
        self.combat = Combat3D(self, adversaire)
        self.sim.noter("Branle-bas de combat : " + adversaire)

    def terminer_combat(self):
        if not self.combat or not self.combat.fin:
            raise ValueError("Combat non terminé")
        if self._jeu is not None:
            return self.agir({"type": "bataille", "action": "quitter"}).get("console", [])
        self.combat.solder_drones()
        lignes = appliquer(self.c, self.combat)
        self.sim.arreter()
        self.combat = None
        B3.synchroniser(self.c)
        return lignes

    def choc_narratif(self, intensite):
        """Un impact de combat touche une paroi du volume. La carrière reçoit les mêmes impacts à la clôture."""
        candidates = []
        for case, cell in self.sim.plan.cases.items():
            if not cell.accessible:
                continue
            for surface in cell.surfaces:
                q = add(case, mul(surface.normale, -1))
                if surface.ferme and (q not in self.sim.plan.cases or self.sim.plan.cases[q].type == "exterieur"):
                    candidates.append((case, surface))
        if not candidates:
            return
        i = tirage(self.graine, "impact", self.acte, len(self.sim.journal)) % len(candidates)
        case, surface = candidates[i]
        surface.etat = max(0, surface.etat - intensite)
        for o in self.sim.plan.cases[case].objets:
            o.etat = max(0, o.etat - intensite * 0.25)
        self.sim.reconcilier()
        self.sim.noter(f"Impact : case {case}, paroi {surface.normale}, état {surface.etat:.0f}/1000.")

    def _preparer_drones(self):
        """Crée seulement les appareils encore inconnus. Un drone perdu ne renaît pas."""
        connus = self.c.vie.setdefault("drones", {})
        hangars = self.hangars()
        vus = set()
        atelier = self.c.vie.setdefault("quarts", {}).setdefault("atelier", {"plans": {}, "drones": []})
        for i, brut in enumerate(list(atelier.get("drones") or [])):
            if not brut.get("id"):
                self.c.vie["drone_seq"] = int(self.c.vie.get("drone_seq") or 0) + 1
                brut["id"] = f"dr-{self.c.vie['drone_seq']}"
            uid = str(brut["id"])
            vus.add(uid)
            if uid in connus and connus[uid].get("statut") in ("perdu", "abandonné", "détruit"):
                continue
            if uid in connus:
                connus[uid]["plan"] = connus[uid].get("plan") or brut
                continue
            plan = Plan.importer(brut)
            try:
                reserve = float(plan.drone().reserve)
            except (ValueError, AttributeError):
                reserve = 0.0
            hangar = hangars[i % len(hangars)].uid if hangars else None
            connus[uid] = {"id": uid, "plan": brut, "hangar": hangar, "statut": "bord", "reserve": reserve, "coups": {}, "travail": 0.0,
                           "position": None, "vitesse": None, "mission": None}
        for uid, d in connus.items():
            if uid not in vus and d.get("statut") == "bord":
                d["statut"] = "perdu"
        self._drones_3d = connus

    @property
    def drones_3d(self):
        return self.c.vie.get("drones") or {}

    def drones_embarquables(self):
        actifs = {m.uid for m in self.hangars() if m.capable}
        ret = []
        for uid, d in self.drones_3d.items():
            if d["statut"] != "bord" or d["hangar"] not in actifs or d["reserve"] <= 0:
                continue
            p = Plan.importer(d["plan"])
            if not p.problemes():
                ret.append((uid, p))
        return ret

    def _atelier(self):
        Q.activer(self.c)
        return {"plans": {}, "drones": []} | self.c.vie["quarts"].get("atelier", {})

    def hangars(self):
        return [m for m in self.sim.machines.values() if CAP.porte(m.fiche, "drones", m.objet.type, ("hangar",)) and m.objet.etat >= 300]

    def vue_flotte(self):
        r = []
        for uid, d in self.drones_3d.items():
            p = Plan.importer(d["plan"])
            try:
                bilan = p.bilan()
            except ValueError:
                bilan = {}
            r.append({"id": uid, "nom": p.nom, "statut": d["statut"], "etat": etat_drone(p), "reserve": d["reserve"],
                      "coups": sum(d.get("coups", {}).values()), "hangar": d.get("hangar"), "travail": d.get("travail", 0.0),
                      "bilan": bilan, "plan": d["plan"]})
        return r

    def catalogue_drones(self):
        export = self.c.exporter(avec_activite=False)
        sues = espace.connues(export)
        r = []
        for k in montables(sues):
            plan = plan_modele(k, sues)
            r.append({"id": k, "nom": plan.nom, "prix": plan.prix, "places": escadrille.places(plan)})
        return r

    def _poser_drone(self, plan, nom):
        self._exiger_commandement()
        if self.c.mission:
            raise ValueError("Les drones se construisent à quai.")
        plan = plan.fabriquer(self.bord, SA.titres(self.c.societe, SA.BORD))
        q = self.c.vie["quarts"]
        atelier = {"plans": {}, "drones": []} | q.get("atelier", {})
        drones = list(atelier["drones"])
        export = self.c.exporter(avec_activite=False)
        pris = sum(escadrille.places(Plan.importer(x)) for x in drones)
        if pris + escadrille.places(plan) > escadrille.places_du_bord(export):
            raise ValueError("Il n'y a pas assez de place dans les hangars.")
        if plan.prix > self.c.credits:
            raise ValueError(f"Il faut {plan.prix} crédits.")
        self.c.credits -= plan.prix
        self.c.vie["drone_seq"] = int(self.c.vie.get("drone_seq") or 0) + 1
        neuf = plan.exporter()
        neuf["id"] = f"dr-{self.c.vie['drone_seq']}"
        neuf["nom"] = nom or plan.nom
        drones.append(neuf)
        q["atelier"] = {**atelier, "drones": drones}
        self._preparer_drones()
        return neuf

    def construire_drone(self, k, nom, technicien):
        sues = espace.connues(self.c.exporter(avec_activite=False))
        if k not in montables(sues):
            raise ValueError("Ce modèle n'est pas constructible avec les technologies connues.")
        return self._poser_drone(plan_modele(k, sues), nom)

    def construire_plan(self, plan, nom, technicien):
        if not isinstance(plan, Plan):
            plan = Plan.importer(plan)
        return self._poser_drone(plan, nom)

    def entretenir_drone(self, uid, nom=None):
        """Répare et recharge un appareil encore au registre. Un drone perdu ne revient pas."""
        self._exiger_commandement()
        d = self.drones_3d.get(str(uid))
        if d is None:
            raise ValueError("Cet appareil n'est pas au registre.")
        if d.get("statut") in ("perdu", "abandonné", "détruit"):
            raise ValueError("Un drone perdu ne se répare pas.")
        if d.get("statut") != "bord":
            raise ValueError("Ce drone doit d'abord être récupéré à bord.")
        if self.c.mission:
            raise ValueError("L'entretien des drones se fait à quai.")
        besoin = 1 + sum(int(n) for n in (d.get("coups") or {}).values())
        if OB.nombre(self.c, "composants") < besoin:
            raise ValueError("Il faut des composants pour réparer ce drone.")
        OB.consommer(self.c, "composants", besoin)
        plan = Plan.importer(d["plan"])
        for piece in plan.pieces:
            piece["etat"] = 1000
        d["plan"] = plan.exporter()
        d["coups"] = {}
        d["reserve"] = float(plan.drone().reserve)
        d["travail"] = 0.0
        d["statut"] = "bord"
        return d
