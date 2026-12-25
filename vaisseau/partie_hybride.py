"""Façade du client 3D : la carrière historique, vue par le moteur physique.

Le client Qt lit `sim`, `profils` et quelques commandes. Toute règle de carrière
passe par `Carriere`. Cette façade ne tient ni relations, ni budget, ni acte parallèles.
"""

import json
from pathlib import Path

from chantier import bord3d as B3
from chantier import contenu as C
from chantier import intendance as INT
from chantier import objets_bord as OB
from chantier import pesanteur as PS
from chantier import quarts as Q
from chantier import repas as RP
from chantier import savoir as S
from chantier.carriere import Carriere
from chantier.vaisseau import Interdit
from objets.atelier import Plan
from technologies.catalogue import INSTALLATIONS, TECHNOS
from vaisseau.escadrille import etat as etat_drone


class PartieHybride:
    def __init__(self, carriere, fichier=None):
        self.c = carriere
        self.fichier = fichier
        Q.activer(self.c)
        B3.ouvrir(self.c, (self.c.vie.get("bord3d") if isinstance(self.c.vie, dict) else None))
        self.combat = None
        self.fin_partie = None
        self.delegations = {}
        self.propositions_bord = []
        self.instructions = {}
        self.banc_seul = False

    @classmethod
    def nouvelle(cls, graine="parole"):
        return cls(Carriere(graine))

    @classmethod
    def charger(cls, fichier):
        p = Path(fichier)
        d = json.loads(p.read_text(encoding="utf-8"))
        if d.get("format") == "vaisseau-3d" or "simulation" in d:
            raise ValueError("Cette sauvegarde vient du banc 3D seul. Ouvrez une carrière : python3 -m vaisseau --jouer FICHIER")
        return cls(Carriere.importer(d), str(p))

    def sauver(self, fichier):
        Path(fichier).write_text(json.dumps(self.c.exporter(), ensure_ascii=False), encoding="utf-8")
        self.fichier = str(fichier)

    @property
    def sim(self):
        return self.c.bord3d

    @property
    def profils(self):
        r = {n: {"grade": p.get("grade", ""), "specialite": p.get("specialite", ""), "competence": p.get("competence", 0)} for n, p in self.c.equipage.items()}
        cap = self.c.capitaine
        r[cap["nom"]] = {"grade": cap.get("grade", ""), "specialite": cap.get("specialite", "navigation"), "competence": cap.get("competence", 700)}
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
        return {"contenu": m["contenu"], "phase": "decision" if self.c.etape() else "route", "auto": True,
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
        minutes = max(1, int(round(dt / 60.0))) if dt >= 30 else 1
        Q.avancer(self.c, minutes, 1 if minutes <= 30 else 10)
        return self.sim.tableau()

    def partir(self):
        self.c.choisie = self.c.choisie or self.c.mission_suivante()
        self.c.partir()
        B3.synchroniser(self.c)

    def choisir(self, i):
        self.c.choisir(int(i) + 1)

    def promouvoir(self, merite=True):
        if merite:
            raise Interdit("Le grade se gagne par les missions d'éclat. Il n'y a pas de promotion au clic.")
        nom = self.c.promotion()
        B3.reconstruire(self.c)
        return nom

    def nommer(self, poste, nom):
        self.c.nommer(poste, nom)

    def liberer(self):
        if self.c.mission:
            raise ValueError("Mission en cours : le départ a déjà largué les amarres.")
        raise ValueError("Le départ se décide dans la carrière, pas en larguant les amarres à part.")

    def accoster(self):
        raise ValueError("L'arrivée se joue avec la carrière, quand le trajet est fait.")

    def navigation(self, actif=True):
        raise ValueError("La navigation se règle dans la carrière : plan de vol, allure et moteur.")

    def autoriser_navigation(self, mode="prudent"):
        raise ValueError("La délégation de navigation du banc 3D n'est pas le commandement de la carrière.")

    def distance(self):
        return None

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
        prix = self.c.acquerir(k)
        B3.synchroniser(self.c)
        return prix

    def etudier_technologie(self, k, nom=None):
        return self.c.etudier(k)

    def installer_technologie(self, k, nom=None):
        resultat = self.c.installer(k)
        B3.synchroniser(self.c)
        return resultat

    def regler_repas(self, mode):
        if mode not in RP.MODES:
            raise Interdit("Distribution : collectif ou personnel.")
        return INT.commande(self.c, [mode])

    def ouvrir_repas(self, creneau, ouvert):
        return INT.commande(self.c, [creneau, "oui" if ouvert else "non"])

    def porte(self, case, ouvrir):
        self.sim.porte(tuple(case), ouvrir)

    def deplacer(self, nom, case3d):
        case = getattr(self.c, "cases_chantier", {}).get(tuple(case3d))
        if case is None:
            raise Interdit("Cette case n'appartient pas au plan de la carrière.")
        return Q.ordonner(self.c, nom, {"quoi": "aller", "case": list(case)})

    def basculer_bottes(self):
        if not self.c.technos["bottes_magnetiques"]:
            raise Interdit("Personne ne sait encore faire des bottes magnétiques : il faut le découvrir.")
        voulu = not PS.bottes(self.c)
        self.c.vie.setdefault("gravite", {})["bottes"] = voulu
        B3.synchroniser(self.c)
        return voulu

    def refuser_banc(self, quoi):
        raise Interdit(f"{quoi} se joue dans la carrière, pas par un essai du banc 3D.")

    def nouvelles_monde(self):
        return [t for _, t in self.c.journal[-8:]]

    def actualiser_commandement(self):
        return None

    def rapports_services(self):
        r = {}
        for poste, nom in self.c.postes.items():
            if not nom:
                continue
            r[poste] = {"nom": C.POSTES.get(poste, {}).get("nom", poste), "responsable": nom,
                        "rapport": "titulaire du poste dans la carrière", "mode": "direct"}
        return r

    def confier_service(self, service, mode):
        raise ValueError("Les services se confient dans la carrière, par les postes et les ordres.")

    def repondre_avis(self, i, oui):
        raise ValueError("Les arbitrages de la carrière se décident sur la page de commandement.")

    def poste_actif(self, poste):
        return bool(self.c.postes.get(poste))

    def engager_combat(self, adversaire="chasseur"):
        raise ValueError("Le combat se joue dans la carrière, sur l'état réel du vaisseau.")

    def terminer_combat(self):
        raise ValueError("Le combat se clôt dans la carrière.")

    def _atelier(self):
        Q.activer(self.c)
        return {"plans": {}, "drones": []} | self.c.vie["quarts"].get("atelier", {})

    def hangars(self):
        return [m for m in self.sim.machines.values() if m.objet.type == "hangar" and m.objet.etat >= 300]

    def vue_flotte(self):
        r = []
        for i, brut in enumerate(self._atelier()["drones"]):
            p = Plan.importer(brut)
            try:
                bilan = p.bilan()
            except ValueError:
                bilan = {}
            reserve = 0.0
            try:
                reserve = float(p.drone().reserve)
            except (ValueError, AttributeError):
                pass
            r.append({"id": str(i), "nom": p.nom, "statut": "bord", "etat": etat_drone(p), "reserve": reserve,
                      "coups": 0, "hangar": None, "travail": 0.0, "bilan": bilan, "plan": brut})
        return r

    def catalogue_drones(self):
        raise ValueError("Les drones se dessinent et se construisent dans l'atelier de la carrière.")

    def construire_drone(self, k, nom, technicien):
        raise ValueError("Les drones se construisent dans l'atelier de la carrière, à quai.")

    def construire_plan(self, plan, nom, technicien):
        raise ValueError("Les drones se construisent dans l'atelier de la carrière, à quai.")

    def entretenir_drone(self, uid, nom):
        raise ValueError("L'entretien des drones se fait dans l'atelier de la carrière, à quai.")
