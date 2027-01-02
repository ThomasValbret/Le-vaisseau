"""Le jeu à bord, dans une page : la carrière minute par minute, et ses combats sans changer d'écran.

Les clients demandent une durée à l'horloge commune de la carrière. Le moteur
décide des pas de calcul et des événements.

Les scènes de campagne.py lisent des commandes au fur et à mesure. Elles tournent dans un fil à part, qui
s'arrête chaque fois qu'il attend le capitaine : une seule des deux moitiés avance à la fois.
"""

import json
from pathlib import Path
from queue import Queue
from threading import Lock, Thread

from chantier import branle_bas as BR
from chantier import horloge as H
from chantier import identifiants as IDS
from chantier import temoignages as TEM
from chantier import bord3d as B3
from chantier import plan3d as P3
from chantier import acceleration as AC
from chantier import amenagement as AME
from chantier import besoins as B
from chantier import cameras as CAM
from chantier import alentours as AL
from chantier import carte as CA
from chantier import tirs as TI
from chantier import tirs_recus as TR
from chantier import approches as AP
from chantier import commandement as COM
from chantier import contenu as C
from chantier import detours as DT
from chantier import dossiers as D
from chantier import passes as PAS
from chantier import eau as EAU
from chantier import gravite as G
from chantier import infirmerie as INF, medecine_bord as MB
from chantier import equite as EQ
from chantier import intendance as INT
from chantier import vivres as VI
from chantier import interface as I
from chantier import liaisons as CO
from chantier import insoumission as INS
from chantier import munitions as MU
from chantier import tourelles as TU
from chantier import navigation as NAV
from chantier import objets_bord as OB
from chantier import propulsions as PR
from chantier import renseignement as RE
from chantier import interventions as IV
from chantier import quarts as Q
from chantier import organisation as ORG
from chantier import travaux as T
from chantier import vie as V
from chantier.carriere import Carriere
from chantier.fichiers import ecrire
from chantier.vaisseau import AUTRES_NOMS, MODULES, Vaisseau, Interdit
from objets.atelier import Interdit as PoseInterdite
from objets.atelier import Plan
from objets.catalogue import OBJETS, sues
from objets.drones import Refus
from societe import arsenal as SA

from . import arsenal, escadrille, espace, missiles, ondes, passerelle, quai, scenarios
from . import exercices as EX
from . import pourparlers as PP
from .abordage import DUREE
from .approche import Approche, Pourparlers, executer_parole, texte_parole
from .assaut import QUESTIONS, Assaut
from .campagne import objectif, rencontrer, reprendre_assaut, tour
from .continuations import LecteurContinu, commande_directe, contexte as contexte_interaction, reprendre as reprendre_interaction
from .interface import simplifier
from .moteur import OrdreInvalide
from .pesee import Pesee
from .section import CONSIGNES, ORDRES

MINUTES_MAX, SECONDES_MAX = 2880, 120
VERSION_PLAYTEST = "Playtest C — Monde vivant"
CONSOLE = 60       # derniers textes gardés


class Lecteur:
    """Ce que les scènes prennent pour un clavier."""

    def __init__(self, jeu):
        self.jeu = jeu

    def __call__(self, invite=""):
        self.jeu.sorties.put("attend")
        return self.jeu.entrees.get()

    def bataille(self, b):
        self.jeu.b = b
        while not b.fin or self.jeu.b is b:
            self()

    def scene(self, a):
        self.jeu.a = a


# Les effets d'un aménagement, tels que la page les dit. Tous sont en %.
GRANDEURS = {"conscience_g": "lucidité sous les g", "endurance_g": "endurance au-delà d'un g", "vaisseaux_g": "circulation sous les g", "souffle_g": "souffle sous les g", "mobilite_g": "mouvement sous les g", "tenue_g": "tenue de la structure",
             "securite": "sécurité", "energie": "énergie", "radiation": "protection contre les radiations"}


class Jeu:
    def __init__(self, fichier=None, graine="parole", accueil=False, *, carriere=None, choisir_monde=False):
        self.verrou = Lock()
        self.accueil = bool(accueil) and not (fichier and Path(fichier).exists())
        self.en_cours = not self.accueil
        if self.accueil and choisir_monde and carriere is None and not self._sauvegardes():
            # Aucun monde provisoire à faire tourner, remplacer ou sauvegarder.
            self.c = self.fil = None
            self.graine_proposee = graine
            return
        self._ouvrir(fichier, graine, carriere=carriere)

    def _ouvrir(self, fichier=None, graine="parole", *, carriere=None):
        chemin = Path(fichier) if fichier else None
        existe = chemin and chemin.exists()
        self.c = carriere if carriere is not None else (Carriere.importer(json.loads(chemin.read_text(encoding="utf-8"))) if existe else Carriere(graine))
        self.fichier = chemin
        self._fichier_enregistre = chemin if existe else None
        neuf = not Q.actif(self.c)
        Q.activer(self.c)
        if getattr(self.c, "bord3d", None) is None:
            B3.ouvrir(self.c)
        H.reprendre(self.c)
        CAM.suivre(self.c)                        # l'appel de la prise de commandement : on sait où est chacun
        self.entrees, self.sorties = Queue(), Queue()
        self.fil = self.b = self.a = self.erreur = None
        self.console = [C.PROLOGUE] if neuf and not existe else []
        self._console_capitaine = IDS.personne(self.c)
        self._archives_vue = None
        self.evenements = []
        self.missile = None                       # le missile sur la table à dessin, voir missiles.py
        self.plan, self.dessin = None, False      # le drone sur la table à dessin, et si l'écran est ouvert
        self.vue_chantier = None                  # « thermique » ou « electrique » : ce que montre le plan du chantier
        self.vitrine = None                       # « chantier », « flotte », ou le modèle de vaisseau dont on regarde le plan
        self.dernier = 1                          # tuiles du dernier ordre au chantier, pour le défaire d'un coup
        self.onde = None                          # à qui l'on parle à la radio, « » si l'on n'a choisi personne, None si elle est fermée
        self.offres_vues = (None, [])             # les missions du port telles que la page les numérote, voir _offres
        self.dit = ""                             # ce qu'a donné la dernière occasion saisie
        self.pres = False                         # la vue tactique est-elle ouverte hors combat ?
        self.ciel = None                          # jours d'avance de la carte du système, ou None si elle est fermée
        if activite := getattr(self.c, "activite_spatiale", None):
            self.b = activite["calcul"]

    # --- Le fil des scènes ----------------------------------------------------------------------
    def _lancer(self, quoi):
        """Exécute quoi(lire, ecrire) jusqu'à ce qu'il attende le capitaine, ou finisse."""
        def fil():
            try:
                quoi(Lecteur(self), self._ecrire)
            except (Interdit, OrdreInvalide) as e:
                self._ecrire(f"Impossible : {e}")
            except Exception as e:  # le fil ne doit jamais laisser la page attendre
                self.erreur = e
            Q.activer(self.c)  # des gens ont pu mourir, partir ou monter à bord
            self.fil = self.a = self.b = None
            self.sorties.put("fini")
        self.fil = Thread(target=fil, daemon=True)
        self.fil.start()
        self._attendre()

    def _attendre(self):
        self.sorties.get()
        if self.erreur:
            e, self.erreur = self.erreur, None
            raise e

    def _repondre(self, ligne):
        self.entrees.put(ligne)
        self._attendre()

    def _verifier_destinataire(self):
        # La console et le dossier ouvert sont des projections de session,
        # pas des souvenirs automatiquement transmis à un successeur.
        if not self.commandement_disponible or self._console_capitaine != IDS.personne(self.c):
            self.console = []
            self._archives_vue = None
            self._console_capitaine = IDS.personne(self.c)

    def _ecrire(self, texte, *, notice=True):
        self._verifier_destinataire()
        if str(texte).strip():
            self.console = [*self.console, str(texte).strip("\n")][-CONSOLE:]
            if notice:
                CAM.recevoir_notice(self.c, texte, "Échange avec le commandement", "dialogue")

    # --- Ce que la page demande --------------------------------------------------------------------
    def duree_demandee(self, d):
        """Secondes demandées par les commandes explicites de temps."""
        if self.c is None:
            return None
        type_ = d.get("type")
        if type_ == "temps" or (type_ == "bataille" and d.get("action") == "avancer"):
            secondes = type_ == "bataille" or "secondes" in d
            n = d.get("secondes" if type_ == "temps" and secondes else "n")
            return n * (1 if secondes else 60) if type(n) is int and n > 0 else None
        if type_ == "ligne":
            mots = str(d.get("ligne", ""))[:300].lower().split()
            if mots[:1] == ["finir"] and self.c.travaux:
                jours = self.c.estimer()
            elif mots[:1] == ["jours"] and len(mots) == 2 and mots[1].isdecimal():
                jours = int(mots[1])
            else:
                return None
            if 1 <= jours <= 400:
                return jours * H.JOUR - H.dans_le_jour(self.c)
        return None

    def agir(self, d):
        """Une demande de la page ; renvoie l'état. Une demande refusée ne change rien."""
        self.evenements, refus = [], None
        duree_demandee = None
        try:
            actions = {
                "temps": self._temps, "ligne": self._ligne, "homme": self._homme,
                "bataille": self._bataille, "sauver": self._sauver, "armement": self._armement,
                "atelier": self._atelier, "missile": self._missile, "carte": self._carte,
                "alentours": self._alentours, "depasser": self._depasser, "partie": self._partie,
                "quai": self._quai, "camera": self._camera, "radio": self._radio,
                "commander": self._commander, "medical": self._medical, "archives": self._archives,
            }
            if not isinstance(d, dict) or d.get("type") not in actions:
                raise Interdit("Demande inconnue.")
            if self.accueil and d.get("type") != "partie":
                raise Interdit("Choisissez d'abord une partie.")
            duree_demandee = self.duree_demandee(d)
            if duree_demandee is not None:
                instant_avant = H.instant(self.c)
            if not self.commandement_disponible and not self._sans_commandement(d):
                raise Interdit("Le commandement est indisponible. Aucun ordre du capitaine ne peut être donné.")
            actions[d["type"]](d)
        except (Interdit, OrdreInvalide) as e:
            refus = str(e)
        except (KeyError, TypeError, ValueError, AttributeError):
            refus = "Demande illisible."
        resultat = self.etat(d.get("plan") if isinstance(d, dict) else None, refus)
        if duree_demandee is not None:
            jouees = H.instant(self.c) - instant_avant
            resultat["avance"] = {"demandees": duree_demandee, "jouees": jouees,
                                  "restantes": max(0, duree_demandee - jouees)}
        return resultat

    def _archives(self, d):
        """Consultation structurée ; seule la demande de rapport donne un ordre."""
        self._verifier_destinataire()
        if d.get("capitaine") != self.c.capitaine["nom"]:
            raise Interdit("Le destinataire a changé. Ouvrez votre propre dossier.")
        action = d.get("action", "lire")
        if action == "fermer":
            self._archives_vue = None
            return
        if action not in ("lire", "joindre"):
            raise Interdit("Action de dossier inconnue.")
        try:
            vue = TEM.vue_consultation(self.c, d.get("service", "machines"),
                                       d.get("page", 1), d.get("a"), d.get("b"))
            if action == "joindre":
                self._au_calme()
                if not vue["joindre"]:
                    raise Interdit("Cet auteur ne peut pas être convoqué depuis cette pièce.")
                nom, moyen, delai = TEM.joindre_auteur(self.c, vue["service"], vue["a"])
                vue["message"] = f"Nouveau compte rendu demandé à {nom} par {moyen}. Le rapport reste à recevoir."
        except ValueError as e:
            raise Interdit(str(e)) from None
        self._archives_vue = vue

    def _au_calme(self):
        if self.fil:
            raise Interdit("Ce dialogue attend encore une réponse ; terminez cet échange avant cette action.")

    @property
    def commandement_disponible(self):
        return self.c is not None and COM.titulaire_peut_agir(self.c)

    def vue_medicale(self):
        """Projection du reçu courant pour le titulaire en mesure de le consulter."""
        return MB.vue_bord(self.c) if self.commandement_disponible else None

    @staticmethod
    def _sans_commandement(d):
        type_, faire = d["type"], d.get("faire")
        if type_ in ("temps", "sauver", "partie", "carte", "alentours"):
            return True
        if type_ == "bataille":
            return d.get("action") == "avancer"
        if type_ == "ligne":
            mots = str(d.get("ligne", "")).lower().split()
            return mots[:1] in (["etat"], ["journal"], ["aide"], ["sauver"], ["charger"], ["jours"])
        return ((type_ == "radio" and faire in ("ouvrir", "fermer"))
                or (type_ == "atelier" and faire in ("montrer", "fermer"))
                or (type_ == "quai" and faire in ("montrer", "vue")))

    def _temps(self, d):
        n = d["secondes"] if "secondes" in d else d["n"]
        limite = MINUTES_MAX * 60 if "secondes" in d else MINUTES_MAX
        if isinstance(n, bool) or not isinstance(n, int) or not 1 <= n <= limite:
            raise Interdit("Durée impossible.")
        secondes = n if "secondes" in d else n * 60
        if self.b:
            if self._calcul_restituable():
                # Le monde reprend sans clic de clôture. Les suites historiques
                # (dont un éventuel abordage) restent traitées par leur fil.
                self._restituer_calcul()
                if self.b or self.fil:
                    return
            elif self.b.fin == "perdu":
                # Aucun rappel historique n'avance dans ce cas. Le monde
                # continue même si le calcul ne peut pas encore être libéré.
                return self._avancer_monde(min(secondes, SECONDES_MAX))
            else:
                return self._avancer_bataille(min(secondes, SECONDES_MAX))
        # Le lecteur historique reste au point d'attente jusqu'à une réponse explicite.
        self._avancer_monde(secondes)

    def _avancer_monde(self, secondes):
        avant = ondes.ouvertes(self.c)
        q = self.c.vie["quarts"]

        def rencontre_due():
            return (not self.b and not self.fil and H.seconde(self.c) == 0
                    and bool(self.c.vie.get("rencontre") or (q.get("rencontre")
                             and (self.c.jour >= q["rencontre"][1] or not q["voyage"]))))

        pas = 1 if secondes <= 1800 else 10 if secondes <= 7200 else Q.PAS_MAX
        self.evenements = Q.avancer_secondes(
            self.c, secondes, pas, interrompre=rencontre_due, attendre_decision=False)
        self.evenements += ondes.nouvelles(self.c, avant)
        q = self.c.vie["quarts"]
        if not rencontre_due():
            return
        la = self.c.vie.pop("rencontre", None)
        if la and self.c.mission:
            return rencontrer(self.c, la, LecteurContinu(self), self._ecrire)
        if q.get("rencontre") and (self.c.jour >= q["rencontre"][1] or not q["voyage"]):
            adversaire, _, *avec = q.pop("rencontre")
            if self.c.mission:
                rencontrer(self.c, adversaire, LecteurContinu(self), self._ecrire, *avec)

    @property
    def reste_secondes(self):
        return H.seconde(self.c)

    def avancer_secondes(self, secondes):
        """Toutes les vues demandent des secondes au même calendrier sauvegardé."""
        return self.agir({"type": "temps", "secondes": secondes})

    def _calcul_restituable(self):
        """Un calcul clos ne retient que les drones sans trajectoire mondiale."""
        b = self.b
        return bool(b and b.fin and (not b.flotte or getattr(b, "_drones_amarres", False)
                    or getattr(b, "peut_liberer_drones", lambda: False)()))

    def _restituer_calcul(self):
        """Rend le contrôle au monde sans avancer sa date ni lever l'alerte.
        Le fil applique encore les conséquences historiques, une seule fois.
        """
        b = self.b
        if not b or not b.fin:
            raise Interdit("Le calcul rapproché est encore actif.")
        activite = getattr(self.c, "activite_spatiale", None)
        if activite is not None:
            contexte_interaction(self.c, activite["suite"])
        if hasattr(b, "solder_drones"):
            b.solder_drones()
        self.b = None
        if activite is not None:
            # Consommer avant la suite ; aucun deuxième appel ne peut solder
            # deux fois les mêmes pertes/indemnités. Le fil n'est utilisé que
            # si la suite ouvre encore un abordage historique.
            self.c.activite_spatiale = None
            self._lancer(lambda lire, ecrire: reprendre_interaction(self.c, b, activite["suite"], lire, ecrire))
        else:
            self._repondre("")

    def _avancer_bataille(self, n):
        b = self.b
        if hasattr(b, "evenements_bord"):
            b.evenements_bord = []
        avant = ondes.ouvertes(self.c)
        if b.fin:
            rappel = getattr(b, "rappel_apres_combat", None)
            if rappel:
                rappel(n)
            self.evenements = list(getattr(b, "evenements_bord", ())) + ondes.nouvelles(self.c, avant)
            return
        r = b.avancer(n)
        self.evenements = list(getattr(b, "evenements_bord", ())) + ondes.nouvelles(self.c, avant)
        self.evenements += [{"type": "bataille", "texte": t, "qui": None, "case": None, "pause": r["pause"]} for _, t in r["journal"]]
        if r["pause"] and not self.evenements:
            self.evenements = [{"type": "bataille", "texte": "Un officier attend votre accord.", "qui": None, "case": None, "pause": True}]

    def _ligne(self, d):
        self._verifier_destinataire()
        ligne = str(d["ligne"])[:300]
        mots = ligne.strip().lower().split()
        if mots[:1] in (["sauver"], ["charger"]):
            morceaux = ligne.split(maxsplit=1)
            fichier = morceaux[1] if len(morceaux) > 1 else None
            if mots[0] == "sauver":
                return self._sauver({"fichier": fichier})
            return self._partie({"faire": "reprendre", "fichier": fichier or self.fichier})
        if mots[:1] in (["jours"], ["finir"]):
            self.c._a_quai()
            n = self.c.estimer() if mots[0] == "finir" else int(mots[1]) if len(mots) == 2 and mots[1].isdigit() else 0
            if not 1 <= n <= 400:
                raise Interdit("Indiquez de 1 à 400 jours, ou lancez des travaux à terminer.")
            if mots[0] == "finir" and not self.c.travaux:
                raise Interdit("Aucun travail en cours.")
            cible = self.c.jour + n
            evenements = []
            while self.c.jour < cible and (mots[0] != "finir" or self.c.travaux):
                avant = H.instant(self.c)
                self._temps({"secondes": (1440 - self.c.vie["quarts"]["minute"]) * 60 - H.seconde(self.c)})
                evenements.extend(self.evenements)
                if self.b or H.instant(self.c) == avant or any(e.get("pause") for e in self.evenements):
                    break
            self.evenements = evenements
            return
        if mots[:1] == ["etat"]:
            textes=[CAM.rapport_bord(self.c,s)["rapport"] for s in CAM.SERVICES_RAPPORTS]
            self.console=textes
            return
        if mots[:1] == ["aide"]:
            self.console = [I.AIDE]
            return
        if mots[:1] == ["fiche"] and not self.fil:
            try:
                case=Q.lire_case(mots[1])
            except (IndexError, ValueError, TypeError):
                raise Interdit("Indiquez une case du plan.") from None
            vues,_,_=CAM.regard(self.c)
            if case not in vues:
                self._ecrire("Plan installé connu ; état actuel non observé. Faites inspecter cet emplacement.")
                return
        if mots == ["journal"]:
            self.console = I.journal_recus(self.c, limite=CONSOLE)
            return
        if mots[:1] == ["evenements"]:
            self.console = ["\n".join(I.evenements_recus(self.c, " ".join(mots[1:])))]
            return
        if mots == ["connaissances"]:
            self.console = TEM.exposer_connaissances(self.c)
            return
        if mots[:2] == ["renseignement", "confronter"]:
            self.console = RE.commande(self.c, "renseignement", mots[1:]).splitlines()
            return
        if mots[:1] == ["archives"]:
            if mots[1:2] == ["confronter"]:
                if len(mots) != 5 or mots[2] not in CAM.SERVICES_RAPPORTS:
                    raise Interdit("Exemple : archives confronter machines 1 2.")
                try:
                    self.console = TEM.confronter_rapports(self.c, mots[2], int(mots[3]), int(mots[4]))
                except ValueError as e:
                    raise Interdit(str(e)) from None
                return
            if mots[1:2] == ["joindre"]:
                if self.fil:
                    raise Interdit("Terminez d'abord l'entretien ou la scène en cours.")
                if len(mots) != 4 or mots[2] not in CAM.SERVICES_RAPPORTS or not mots[3].isdigit():
                    raise Interdit("Exemple : archives joindre machines 1.")
                try:
                    n, moyen, delai = TEM.joindre_auteur(self.c, mots[2], int(mots[3]))
                except ValueError as e:
                    raise Interdit(str(e)) from None
                self.console = [f"Nouveau rapport demandé à {n} par {moyen}. L'entretien reste à tenir."]
                return
            if len(mots) == 1:
                self.console = ["archives journal [page] — notices et versions d'événements reçues",
                                "archives SERVICE [version] — rapports reçus",
                                "archives medical [N] — vos rapports médicaux reçus",
                                "archives depeches [N] — actes et recoupements reçus",
                                "archives confidences [N] — entretiens privés reçus",
                                "archives inspections [N] — vos propres constats",
                                "archives occasions [N] — réponses aux propositions",
                                "archives avis_second [N] — appréciations reçues",
                                "archives relations_rapportees [N] — relations signalées",
                                "archives vivres [N] — vos recomptages de rations",
                                "archives radio [N] — vos réponses radio",
                                "connaissances — observations accessibles",
                                "archives confronter SERVICE N M — comparer deux rapports",
                                "archives joindre SERVICE N — redemander un rapport à son auteur",
                                "Services : " + ", ".join(CAM.SERVICES_RAPPORTS)]
                return
            if len(mots) > 3 or mots[1] not in ("journal", "medical", *TEM.DOCUMENTS_PRIVES, *CAM.SERVICES_RAPPORTS):
                raise Interdit("Tapez archives pour les formes de consultation.")
            try:
                numero = int(mots[2]) if len(mots) == 3 else None
                self.console = (I.journal_recus(self.c, page=1 if numero is None else numero)
                                if mots[1] == "journal" else TEM.archives(self.c, mots[1], numero))
            except ValueError as e:
                raise Interdit(str(e)) from None
            return
        if self.b:
            mots = ligne.split()
            if mots[:1] == ["branlebas"]:
                self._ecrire(BR.commande(self.c, mots[0], mots[1:]))
                if hasattr(self.b, "suivre_postes"):
                    self.b.suivre_postes()
                return
            raise Interdit("Donnez vos ordres aux pupitres, ou depuis le panneau du bord.")
        if self.fil:
            return self._repondre(ligne)
        if ligne.split()[:1] == ["quitter"]:
            raise Interdit("Fermez simplement la page.")

        reponse = simplifier(ligne).split()
        if (point := PP.point(self.c)) and reponse and reponse[0] in PP.REPONSES:
            return self._reponse_pourparlers(point, reponse)
        choix = objectif(self.c, ligne)
        if choix and choix.get("combat") == "assaut":
            p = PP.ouvrir(self.c, choix)
            cible = self.c.etape().get("cible")
            annonce = f"{choix['texte']}." + (f" Cible : {cible}." if isinstance(cible, str) else "")
            self._ecrire("\n".join((annonce, p.journal[0][1], texte_parole(p))))
            return
        if commande_directe(self.c, ligne):
            self.c, _ = tour(self.c, ligne, LecteurContinu(self), self._ecrire,
                             propager_refus_choix=choix is None and self.c.etape() is not None)
        else:
            def jouer(lire, ecrire):
                self.c, _ = tour(self.c, ligne, lire, ecrire)
            self._lancer(jouer)

    def _reponse_pourparlers(self, point, mots):
        attente = PP.reprendre(self.c, point)
        if attente is None:
            raise Interdit("Cet échange n'est pas disponible dans le contexte actuel.")
        choix, p = attente
        debut = len(p.journal)
        texte = executer_parole(p, mots)
        PP.noter(point, self.c, p)
        self._ecrire(texte or "\n".join(t for _, t in p.journal[debut:]))
        if p.fin:
            mission = self.c.mission
            def suite(lire, ecrire):
                self.c = reprendre_assaut(self.c, choix, p, lire, ecrire)
                mission.pop("pourparlers")

            self._lancer(suite)
        else:
            self.console = [*self.console, texte_parole(p)][-CONSOLE:]

    def _armer(self):
        """(tuiles de tourelle, missiles en soute, technologies, titres, ce que le capitaine a choisi, missiles dessinés à bord)."""
        d = self.c.exporter(avec_activite=False)
        # La réserve existe aussi à quai sans équipage. Aucun exercice à construire.
        total = MU.etat(self.c)["missiles"]
        sues, titres = espace.connues(d), SA.titres(self.c.societe, SA.BORD)
        # On monte sur les emplacements installés, pas seulement ceux prêts à tirer.
        return len(TU.supports_bord(self.c)), total, sues, titres, espace.armement(d), missiles.propres(d, sues, titres)

    def _vitrine_armes(self):
        nombre, total, sues, titres, voulu, siens = self._armer()
        moitie = self.c.statut()["ravitaille"]
        r = arsenal.vitrine(nombre, total, sues, titres, voulu, propres=siens)
        for x in r["missiles"]:
            x["supplement"] = missiles.supplement(siens[x["cle"]], moitie) if x["cle"] in siens else 0
        return r | {"table": missiles.table(self.missile, self.c.exporter(avec_activite=False), sues, titres, moitie)}

    def _missile(self, d):
        """La table à dessin des missiles. Un dessin gardé se charge ensuite dans la soute."""
        self._au_calme()
        _, _, sues, titres, voulu, _ = self._armer()
        q, faire = self.c.vie["quarts"], d["faire"]
        armement = q.get("armement") or {}
        modeles = armement.get("modeles") or {}
        if faire == "fermer":
            self.missile = None
        elif faire == "ouvrir":
            self.missile = {"nom": d["nom"], "pieces": list(modeles[d["nom"]])}
        elif faire == "garder":
            q["armement"] = {**armement, "modeles": missiles.garder(self.missile, modeles, voulu["soute"], sues, titres)}
        elif faire == "effacer":
            q["armement"] = {**armement, "modeles": missiles.effacer(d["nom"], modeles, voulu["soute"])}
        else:
            self.missile = missiles.dessiner(self.missile, faire, d, sues, titres)

    def _armement(self, d):
        """Monter d'autres armes, charger d'autres missiles. On ne le fait qu'à quai."""
        self._au_calme()
        if self.c.mission:
            raise Interdit("On ne change d'armes qu'à quai.")
        nombre, total, sues, titres, voulu, siens = self._armer()
        neuf = arsenal.verifier({**voulu, **{k: d[k] for k in ("tourelles", "soute") if k in d}}, nombre, total, sues, titres, siens)
        cout = missiles.facture(voulu["soute"], neuf["soute"], siens, self.c.statut()["ravitaille"])
        if cout > self.c.credits:
            raise Interdit(f"Ces missiles demandent {cout} crédits, il y en a {self.c.credits}.")
        self.c.credits -= cout
        if cout:
            self._ecrire(f"Missiles dessinés à bord : {cout} crédits payés." if cout > 0 else f"Missiles débarqués, repris à moitié prix : {-cout} crédits.")
        self.c.vie.get("munitions", {}).pop("soute", None)      # à quai, on recharge selon ce choix
        self.c.vie["quarts"]["armement"] = {**(self.c.vie["quarts"].get("armement") or {}), **neuf}

    def _carte(self, d):
        """Ouvre ou ferme la carte du système ; dans : jours d'avance, pour voir où seront les astres."""
        n = d.get("dans", 0)
        if isinstance(n, bool) or not isinstance(n, (int, float)) or not 0 <= n <= 4000:
            raise Interdit("On ne prévoit pas si loin.")
        self.ciel = n if d.get("ouvrir", True) else None

    def carte_connue(self, avance=0):
        """Les mêmes observations pour navigateur et clients natifs."""
        dans = avance + AL.heure(self.c)
        carte = {**CA.carte(self.c, dans), "tirs": TI.vue(self.c, dans),
                 "recus": TR.vue(self.c, dans), "approches": AP.vue(self.c)}
        if self.b and getattr(self.b, "ancrage", None):
            if avance:
                carte["navires"] = [n for n in carte["navires"] if n["id"] not in self.b.ancrage.acteurs.values()]
            else:
                self.b.ancrage.carte_connue(self.b, carte)
        return carte

    def _alentours(self, d):
        """Ouvre ou ferme la vue tactique du voyage ordinaire : ce qui passe assez près pour que l'on compte en kilomètres."""
        self.pres = bool(d.get("ouvrir", True))

    def _depasser(self, d):
        """Le capitaine valide un g de plus que la limite de l'IA de bord, ou y revient."""
        self._au_calme()
        try:
            Pesee(self.c).valider(d["g"])
        except ValueError as e:
            raise Interdit(str(e))

    def _quai(self, d):
        """Le chantier spatial et les vaisseaux que l'on regarde. Rien de cela ne se fait en route."""
        self._au_calme()
        self.c._a_quai()
        if d["faire"] == "montrer":
            quoi = d.get("quoi")
            if quoi not in (None, "chantier", "flotte"):
                quai.apercu(self.c, quoi)
            self.vitrine = quoi
            return
        if d["faire"] == "vue":
            if d.get("quoi") not in (None, "thermique", "electrique"):
                raise Interdit("Vue inconnue.")
            self.vue_chantier = d.get("quoi")
            return
        avant = len(self.c.travaux)
        self._ecrire(quai.travailler(self.c, {**d, "nombre": self.dernier}))
        self.dernier = max(1, len(self.c.travaux) - avant)

    def _camera(self, d):
        """Poser et déposer se fait à quai ; couper et tourner, de partout."""
        self._au_calme()
        faire, n = d["faire"], d.get("n")
        self._ecrire(CAM.poser(self.c, d["modele"], d.get("case"), d.get("porteur")) if faire == "poser" else CAM.retirer(self.c, n) if faire == "retirer" else CAM.tourner(self.c, n) if faire == "tourner"
                     else CAM.couper(self.c, n, {"couper": True, "rallumer": False}[faire]))

    def _radio(self, d):
        """Ouvrir et fermer la radio, parler, répondre à une occasion, avouer ou étouffer une faute."""
        self._au_calme()
        faire = d["faire"]
        if faire in ("ouvrir", "fermer"):
            self.onde = str(d.get("qui") or "") if faire == "ouvrir" else None
            return
        texte = ondes.agir(self.c, d)
        self._ecrire(texte)
        if faire in ("saisir", "avouer", "etouffer"):
            self.dit = texte
        Q.activer(self.c)   # quelqu'un a pu monter à bord ou en partir

    def _commander(self, d):
        """Engager, renvoyer, nommer, punir, entraîner. Les règles disent si votre grade, votre influence et l'escale le permettent."""
        self._au_calme()
        self._ecrire(passerelle.agir(self.c, d))
        if d["faire"] == "punir":
            peine = COM.PEINES[d["peine"]]
            if peine.get("jours"):
                self.c.vie["journal_recu"][-1].update(
                    jour_decision=self.c.jour,
                    sanction=dict(nom=d["nom"], peine=peine["nom"], fin=self.c.jour + peine["jours"]))
        Q.activer(self.c)

    def _visible(self, modele):
        try:
            return bool(quai.apercu(self.c, modele))
        except Interdit:
            return False

    def _elan(self):
        """L'accélération du moment, sa limite, et ce que coûterait le g suivant."""
        c = self.c
        p = Pesee(c)
        x = PR.situer(c.mission["plan"], PR.instant(c))["acceleration"] if c.mission else 0
        p.g = x / PR.G
        p._relever()
        v = p.vue(PR.utile(c, habite=False)[0])
        return {**v, "corps": {n: [round(q["base"], 1), round(AC.seuil(q), 1)] for n, q in p.corps.items()}}

    def _atelier(self, d):
        """La table à dessin des drones. On dessine partout ; on construit, répare et démonte à quai."""
        self._au_calme()
        c, faire = self.c, d["faire"]
        q = c.vie["quarts"]
        a = {"plans": {}, "drones": []} | q.get("atelier", {})
        export = c.exporter(avec_activite=False)
        sues, titres = espace.connues(export), SA.titres(c.societe, SA.BORD)
        try:
            if faire in ("montrer", "fermer"):
                self.dessin = faire == "montrer"
            elif faire == "enregistrer":
                if not self.plan:
                    raise Interdit("Il n'y a pas de plan sur la table.")
                q["atelier"] = {**a, "plans": {**a["plans"], self.plan.nom: self.plan.exporter()}}
            elif faire == "ouvrir":
                self.plan = Plan.importer(a["plans"][d["nom"]])
            elif faire == "effacer":
                q["atelier"] = {**a, "plans": {k: v for k, v in a["plans"].items() if k != d["nom"]}}
            elif faire in ("construire", "reparer", "demonter"):
                if c.mission:
                    raise Interdit("Seul l'atelier d'un port peut faire cela.")
                drones = list(a["drones"])
                if faire == "construire":
                    if not self.plan:
                        raise Interdit("Il n'y a pas de plan sur la table.")
                    exemplaire = self.plan.fabriquer(c.bord, titres)
                    pris = sum(escadrille.places(Plan.importer(x)) for x in drones)
                    if pris + escadrille.places(self.plan) > escadrille.places_du_bord(export):
                        raise Interdit("Il n'y a pas assez de place dans les hangars.")
                    cout, neuf = exemplaire.prix, exemplaire.exporter()
                else:
                    n = d["n"]
                    if isinstance(n, bool) or not isinstance(n, int) or not 0 <= n < len(drones):
                        raise Interdit("Ce drone n'est pas au hangar.")
                    brut = drones[n]
                    p = Plan.importer(brut)
                    if faire == "reparer":
                        cout = escadrille.cout_reparation(p)
                        for x in p.pieces:
                            x["etat"] = 1000
                        repare = p.exporter()
                        if isinstance(brut, dict) and brut.get("id"):
                            repare["id"] = brut["id"]
                        drones[n] = repare
                    else:
                        cout = -p.prix * escadrille.etat(p) // 2000        # la moitié de ce qui vaut encore quelque chose
                        del drones[n]
                if cout > c.credits:
                    raise Interdit(f"Il faut {cout} crédits, vous en avez {c.credits}.")
                if faire == "construire":
                    c.vie["drone_seq"] = int(c.vie.get("drone_seq") or 0) + 1
                    neuf["id"] = f"dr-{c.vie['drone_seq']}"
                    drones.append(neuf)
                c.credits -= cout
                q["atelier"] = {**a, "drones": drones}
            else:
                copie = Plan.importer(self.plan.exporter()) if self.plan else None
                self.plan = escadrille.dessiner(copie, faire, d, sues, titres, missiles.propres(export, sues, titres))
        except (PoseInterdite, Refus) as e:
            raise Interdit(str(e)) from None

    def _medical(self,d):
        self._au_calme()
        if d.get("action")=="rapport":
            r=MB.demander_rapport(self.c)
            self._ecrire(f"Rapport transmis par {r['source']}.")
            return
        if d.get("action")!="acheter":raise Interdit("Demande médicale inconnue.")
        n=MB.acheter(self.c,d["objet"],d["nombre"])
        self._ecrire(f"{n} unité(s) pharmaceutique(s) livrée(s).")

    def _homme(self, d):
        c, nom, quoi = self.c, d.get("nom"), d["action"]
        if not self.b or quoi not in ("postes", "relever", "ordonner", "ordonner_a_tous", "annuler", "aliter", "purger", "rapport"):
            self._au_calme()
        if quoi == "planifier":
            ORG.planifier(c, d)
        elif quoi == "retirer_creneau":
            ORG.retirer(c, nom, d["id"])
        elif quoi == "designation":
            ORG.designation(c, d)
        elif quoi == "relever":
            BR.reaffecter(c, d["poste"], nom)
            if self.b and hasattr(self.b, "suivre_postes"):
                self.b.suivre_postes()
        elif quoi == "ordonner":
            nom, moyen, delai = Q.ordonner(c, nom, d["ordre"], bool(d.get("ensuite")))
            if moyen == "messager":
                self._ecrire(f"L'intercom est muet : l'ordre atteindra {nom} dans {delai} minutes.")
            if d["ordre"].get("quoi") == "bidouiller":
                self._ecrire(IV.annoncer(c, nom, d["ordre"]["case"]))
        elif quoi == "ordonner_a_tous":
            poste = d.get("poste") or None
            ordre = d["ordre"] if d["ordre"].get("quoi") != "rassembler" else {"quoi": "aller", "case": c.vie["quarts"]["gens"][c.capitaine["nom"]]["case"]}
            noms = Q.ordonner_a_tous(c, ordre, poste, bool(d.get("ensuite")))
            self._ecrire((f"{c.postes[poste]} transmet : " if poste else "À tout le bord : ") + dire_ordre(ordre).lower() + ". " + (", ".join(noms) if poste else f"{len(noms)} personnes obéissent") + ".")
        elif quoi == "postes":
            self._ecrire(BR.commande(c, "branlebas", ["sonner" if d.get("tenir", True) else "rompre"]))
            if self.b and hasattr(self.b, "suivre_postes"):
                self.b.suivre_postes()
        elif quoi == "manoeuvres":
            if raison := EX.refus(c, d.get("contre")):
                raise Interdit(raison)
            self._lancer(lambda lire, ecrire: EX.mener(c, d["contre"], lire, ecrire))
        elif quoi == "compter":
            self._ecrire(VI.compter(c))
        elif quoi == "marge":
            VI.regler_marge(c, d.get("sorte"), d.get("nombre"))
        elif quoi == "vivres":
            self._ecrire(VI.choisir_type(c, d.get("sorte")))
        elif quoi == "surveiller":
            self._ecrire(VI.surveiller(c, nom))
        elif quoi == "couches":
            EQ.regler_couches(c, d.get("regle"))
        elif quoi == "annuler":
            Q.annuler(c, nom, d.get("i"))
        elif quoi == "deplacer":
            Q.deplacer(c, nom, d["i"], d["j"])
        elif quoi == "affecter":
            Q.affecter(c, nom, d["taches"])
        elif quoi == "horaire":
            Q.horaire(c, nom, d["quart"])
        elif quoi == "purger":
            Q.purger(c, d["case"])
            self._ecrire("Ordre de purge transmis. La manœuvre reste à exécuter au poste ; le local ne doit plus être occupé.")
        elif quoi == "laisser":
            Q.laisser(c, d["pile"], d.get("laisse", True))
        elif quoi == "aliter":
            Q.aliter(c, nom, bool(d.get("lit", True)), d.get("a_la_place"))
        elif quoi == "rapport":
            if d.get("service") == "medical":
                rapport = MB.demander_rapport(c, nom)
                self._ecrire(f"Rapport transmis par {rapport['source']}.")
            else:
                destinataire, moyen, delai = CAM.demander_rapport(c, d.get("service"), nom)
                self._ecrire(f"Compte rendu demandé à {destinataire} par {moyen}. L'entretien reste à tenir."
                             + (f" Transmission estimée : {delai} minutes." if delai else ""))
        elif quoi == "appeler":
            self._ecrire(Q.appeler(c, nom))
            if Q.canal(c, nom)[0] != "messager":
                CAM.retenir(c, Q._personne(c, nom))   # il répond, et dit d'où
        elif quoi == "reunir":
            self._ecrire(f"{Q.reunir(c)} personnes viennent à vous.")
        elif quoi == "accepter":
            Q.accepter(c)
            self._ecrire("Le second distribue les tâches et les quarts comme il l'a proposé.")
        else:
            raise Interdit("Demande inconnue.")

    def _bataille(self, d):
        b, quoi = self.b, d["action"]
        if not b:
            raise Interdit("Aucun combat en cours.")
        if quoi == "avancer":
            n = d["n"]
            if isinstance(n, bool) or not isinstance(n, int) or not 1 <= n <= SECONDES_MAX:
                raise Interdit("Durée impossible.")
            self._temps({"secondes": n})
        elif quoi == "forcer":
            b.forcer(d["pupitre"], d["ordre"])
        elif quoi == "valider":
            b.valider(d["id"])
        elif quoi == "refuser":
            b.refuser(d["id"])
        elif quoi == "confier":
            b.confier(d["pupitre"], d["mode"])
        elif quoi == "affecter":
            b.affecter(d["pupitre"], d["uid"])
        elif quoi == "appeler":
            b.appeler()
        elif quoi == "lancer":
            b.lancer_drone(d["n"], d["oui"])
        elif quoi == "autoriser":
            b.autoriser(d["g"])
        elif quoi == "rendre":
            b.rendre()
        elif quoi == "quitter":
            if not b.fin:
                raise Interdit("On ne quitte pas un combat.")
            # Compatibilité des anciens clients et abandon explicitement choisi.
            self._restituer_calcul()
        else:
            raise Interdit("Demande inconnue.")

    def _partie(self, d):
        """Nouvelle partie, reprise ou scénario, depuis l'accueil."""
        faire = d.get("faire")
        self._au_calme()
        if self.c is None and faire not in ("generer", "reprendre"):
            raise Interdit("Générez un monde ou chargez une partie avant de commencer.")
        if faire == "generer" and d.get("premier_lancement") and self.c is not None:
            raise Interdit("Un monde a déjà été ouvert dans une autre fenêtre.")
        if faire == "reprendre":
            fichier = Path(d.get("fichier") or "partie.json")
            if not fichier.exists():
                raise Interdit("Aucune sauvegarde à reprendre.")
            precedent = vars(self).copy()
            try:
                self._ouvrir(fichier)
            except (OSError, ValueError, KeyError, TypeError, AttributeError, IndexError) as erreur:
                # La reprise peut échouer après l’import, pendant le raccord au bord.
                vars(self).update(precedent)
                raise Interdit("Impossible de charger cette sauvegarde. Vérifiez le fichier.") from erreur
            self.en_cours = True
            self.accueil = False
            return
        if faire == "continuer" and self.accueil and self.en_cours:
            self.accueil = False
            return
        if faire == "generer" and self.accueil:
            graine = str(d.get("graine") or "").strip()
            if not graine or len(graine) > 40 or d.get("confirmation") is not True:
                raise Interdit("Confirmez la création du monde avec une graine de 1 à 40 caractères.")
            self._ouvrir(carriere=Carriere(graine))
            self.en_cours = False
            return
        if faire == "accueil":
            self._au_calme()
            self.accueil = True
            return
        if faire not in ("nouvelle", "scenario"):
            raise Interdit("Choisissez une action disponible depuis le menu de la campagne.")
        graine = str(d.get("graine") or "parole")[:40]
        fichier = Path(d.get("fichier") or "partie.json")
        if fichier.exists() or fichier.is_symlink():
            raise Interdit("Ce nom de sauvegarde est déjà utilisé. Choisissez un autre nom, ou utilisez Reprendre.")
        # Le monde tout juste généré est celui du briefing et du départ.
        if self.en_cours or not self.accueil or faire == "scenario" or self.c.graine != graine:
            self._ouvrir(carriere=Carriere(graine))
        self.en_cours = True
        self.fichier = fichier  # nom proposé, encore libre à vérifier au premier enregistrement
        if faire == "scenario":
            scenarios.appliquer(self, d.get("scenario") or "commandement")
        self.accueil = False

    def _sauver(self, d):
        self._au_calme()
        fichier = Path(str(d["fichier"])) if d.get("fichier") else self.fichier or Path("partie.json")
        try:
            ecrire(fichier, json.dumps(self.c.exporter(), ensure_ascii=False),
                   creation=fichier != self._fichier_enregistre)
        except FileExistsError as e:
            raise Interdit("Nom déjà utilisé. La sauvegarde précédente est intacte. "
                           "Utilisez sauver avec un autre nom de fichier.") from e
        except OSError as e:
            raise Interdit(f"Sauvegarde impossible : {e.strerror or e}. La sauvegarde précédente est intacte.") from e
        self.fichier = self._fichier_enregistre = fichier
        # L’accusé du système de fichiers ne constitue pas un rapport reçu en jeu.
        self._ecrire(f"Partie sauvegardée : {self.fichier}.", notice=False)

    # --- Ce que la page montre ------------------------------------------------------------------------
    def etat(self, connu=None, refus=None):
        """connu : empreinte du plan que la page a déjà ; il n'est renvoyé que s'il a changé."""
        if self.c is None:
            return {"refus": refus, "accueil": True, "mode": "accueil", "premier_lancement": True,
                    "graine": self.graine_proposee, "sauvegardes": self._sauvegardes(),
                    "en_cours": False, "version": VERSION_PLAYTEST, "console": [], "evenements": []}
        self._verifier_destinataire()
        if self.accueil:
            from chantier import histoire
            from societe import reseau
            c = self.c
            # Archives publiques antérieures à la prise de commandement uniquement.
            debut = c.societe.get("depart", 0)
            chronique = [{"date": histoire.date(f["mois"]), "texte": vu[0], "fiabilite": vu[1]}
                         for f in c.monde["faits"][:debut][-18:]
                         if f["id"] < debut and not f.get("secret")
                         and (vu := reseau.vu_du_bord(c.societe, c.monde, f))]
            return {"refus": refus, "accueil": True, "mode": "accueil", "scenarios": scenarios.liste(),
                    "sauvegardes": self._sauvegardes(),
                    "graine": c.graine, "version": VERSION_PLAYTEST, "en_cours": self.en_cours,
                    "prologue": C.PROLOGUE, "chronique": chronique, "console": [], "evenements": []}
        scene_active, attente = (self.a if self.fil else None), None
        if not self.b and not self.fil and (point := PP.point(self.c)):
            attente = PP.reprendre(self.c, point)
            if attente:
                scene_active = attente[1]
        r = {"refus": refus, "evenements": self.evenements, "console": self.console,
             "commandement_disponible": self.commandement_disponible,
             "sauvegarde_disponible": self.fil is None,
             "jour": self.c.jour, "minute": self.c.vie["quarts"]["minute"],
             "seconde": H.seconde(self.c), "instant": H.instant(self.c), "lieu": self.c.lieu,
             "mode": "bataille" if self.b else "scene" if scene_active else "bord"}
        bataille = {"bataille": self.b.tableau(), "choix": espace.choix()} if self.b else {}
        if self.vitrine and (self.c.mission or self.fil or self.vitrine not in ("chantier", "flotte") and not self._visible(self.vitrine)):
            self.vitrine = None
        plan = (self.c.prevu().exporter() if self.vitrine == "chantier" else quai.apercu(self.c, self.vitrine)) if self.vitrine not in (None, "flotte") else self.c.vaisseau.exporter()
        r["vitrine"] = self.vitrine
        if r["mode"] == "scene":
            scene = vue_scene(scene_active)
            plan = scene.pop("plan", None) or plan
            if attente:
                scene["voix"] = sorted(point["voix_proposees"])
                scene["invite"] = "Pour répondre, tapez « promettre », « prouver », « menacer » ou « rompre »."
            r["scene"] = scene
        if self.vitrine in (None, "flotte", "chantier") and (r["mode"] != "scene" or attente):
            plan = CAM.plan_connu(self.c, plan)
        volumes = {}
        if self.vitrine in (None, "flotte") and r["mode"] != "scene":
            # Repères du plan installé dans le moteur. L'état des tuiles
            # reste celui du plan autorisé, issu des observations.
            for tuile in plan["tuiles"]:
                case = (tuile["x"], tuile["y"], tuile.get("z", 0))
                volume = B3.case_volume(self.c, case)
                if volume is not None:
                    volumes[",".join(map(str, case))] = volume
        empreinte = str(hash(json.dumps((plan, volumes), sort_keys=True)))
        r["empreinte"] = empreinte
        if empreinte != connu:
            r["plan"] = plan
            r["volumes_plan"] = volumes
        if r["mode"] == "scene":
            if self.ciel is not None:
                r["carte"] = self.carte_connue(self.ciel)
            if self.pres:
                r["alentours"] = AL.vue(self.c, AL.heure(self.c))
            return r
        return {**r, **self._bord(), **bataille}

    @staticmethod
    def _sauvegardes():
        """Noms de parties locales usuelles. Un autre emplacement reste saisissable."""
        noms = []
        for chemin in Path.cwd().glob("partie*.json"):
            try:
                if chemin.is_symlink() or not chemin.is_file():
                    continue
                with chemin.open("rb") as f:
                    debut = f.read(80)
                if debut.startswith(b'{"version":') and b'"vaisseau":' in debut:
                    noms.append(chemin.name)
            except OSError:
                continue
        return sorted(noms)

    def _besoins(self):
        """Ce que tout le monde sent à bord. Qui aime qui n'y est pas : cela se devine."""
        b = B.bilan(self.c)
        pire = max(((x, s, k) for s, g in b["groupes"].items() for k, x in g["manques"].items()), default=None)
        return {"bord": [{"nom": B.NOMS[k], "manque": x} for k, x in b["bord"].items()], "pire": {"service": pire[1], "nom": B.NOMS[pire[2]], "manque": pire[0]} if pire and pire[0] >= B.DUR else None,
                "dechets": B.kilos(self.c), "place": round(b["place"] * 1000)}

    def _bord(self):
        c, q = self.c, self.c.vie["quarts"]
        plan = Q.Plan(c)
        voyage, m, e = q["voyage"], c.mission, c.etape() if c.mission else None
        noms, lieux = c.postes, self._lieux()
        if self.commandement_disponible:
            vu = CAM.suivre(c)
            gens = [n for n in q["gens"] if c._encore_la(n)]
        else:
            vu = {cle: () for cle in ("cases", "formes", "cameras", "chaleurs", "feux", "alarmes")}
            gens = []
        medical = self.vue_medicale()
        infirmerie = medical["infirmerie"] if medical else {"lits": 0, "poses": 0, "patients": []}
        r = {"credits": c.credits, "capitaine": c.capitaine["nom"], "grade": c.grade["nom"], "vaisseau": C.NOM_VAISSEAU,
             "repas": INT.vue(c), "gravite": G.situation(c)[0] if G.actif(c) else None, "bilan": self._bilan(),
             "gens": [self._personne(n, {p: C.POSTES[p]["nom"] for p, x in noms.items() if x == n}, vu["gens"][n], lieux) for n in gens],
             "organisation": ORG.vue(c) if self.commandement_disponible else None,
             "travail": [{k: v for k, v in t.items() if k != "retard"} | {"retard": t["retard"] > 25} for t in Q.tableau(c)] if m else [], "rythme": c.vie["rythme"],
             "quarts": {k: f"{k}, lever à {v // 60} h" for k, v in Q.QUARTS.items()}, "taches": {k: t["nom"] for k, t in V.TACHES.items() if k in V.besoins(c)},
             "infirmerie": infirmerie, "medical": medical, "postes": {**BR.vue(c), "exercices": EX.vue(c)}, "objets": self._objets(plan, vu), "cameras": self._cameras(vu, lieux), "officiers": [{"poste": p, "titre": C.POSTES[p]["nom"], "nom": n, "gens": len(Q.service(c, p))} for p, n in noms.items() if n in c.equipage], "besoins": self._besoins(), "elan": self._elan(),
             "bord3d": B3.vue(c, {n for n in gens if vu["gens"][n] is None or n == c.capitaine["nom"]},
                              {tuple(p) for case in (*vu["cases"], *vu["formes"]) if (p := B3.case_volume(c, case)) is not None}),
             "rapports_bord": {s: CAM.rapport_bord(c, s) for s in CAM.SERVICES_RAPPORTS},
             "archives_categories": TEM.CATEGORIES, "archives": self._archives_vue,
             "reperes_commandement": TEM.reperes_commandement(c) if self.commandement_disponible else [],
             "journal": I.journal_recus(c, limite=40), "choix": espace.choix()}
        if m:
            vol = DT.position(c)
            if r["organisation"] is not None and vol:
                r["organisation"]["arrivee"] = vol["arrivee"]
                r["organisation"]["arrivee_estimee"] = DT.arrivee_estimee(c, vol)
            r["mission"] = {"titre": m["contenu"]["titre"], "de": m["contenu"]["de"], "vers": m["contenu"]["vers"], "jours": m["jours"], "duree": m["duree"], "ordre": m["contenu"].get("ordre", ""),
                            "vol": dire_vol(m["plan"]), "phase": DT.dire_vol(c, vol) or _phase(m["plan"], (m["jours"] + (q["minute"] / 1440 if voyage else 0)) / max(1, m["duree"])),
                            "suites": [{"cle": f"{p['moteur']} {p['allure']}", "nom": f"{PR.PROPULSIONS[p['moteur']]['nom']}, {PR.ALLURES[p['allure']]['nom'].lower()}", "jours": p["jours"] and p["jours"] - m["jours"], "tonnes": round(sum((p.get("tonnes") or {}).values()), 1), "refus": p["refus"],
                                        "actuel": (p["moteur"], p["allure"]) == (m["plan"]["moteur"], m["plan"]["allure"])} for p in PR.suites_affichees(c)] if voyage and not e else []}
            if e:
                r["decision"] = {"texte": e["texte"], "audiences": [{"nom": x["nom"], "dit": x["dit"], "texte": x["texte"]} for x in PAS.audiences_recues(c) if x["nom"] in c.equipage], "choix": [{"n": i, "texte": o["texte"], "combat": "combat" in o, "obstacle": x, "prix": DT.dire(devis) if not x and (devis := c.devis(o)) else ""} for i, (o, x) in enumerate(c.choix(), 1)]}
        else:
            attend = c.mission_suivante()
            if self.vitrine == "chantier":
                r["chantier"] = quai.chantier(c, self.vue_chantier)
            elif self.vitrine:
                r["flotte"] = quai.flotte(c)
            r["port"] = {"missions": self._offres(),
                         "attend": {"titre": attend["titre"], "vers": attend["vers"], "ordre": attend.get("ordre", ""), "choisie": bool(c.choisie)}, "obstacles": c.empechements(), "travaux": len(c.travaux), **self._vols(attend), "amenagements": self._amenagements(), "munitions": MU.vue(c), "conduite": CO.vue(c), "armement": self._vitrine_armes()}
        r["renseignement"] = RE.vue(c)
        r["en_route"] = bool(voyage)
        r["navigation"], r["ordres"] = NAV.vue(c), INS.vue(c)
        r["passerelle"] = passerelle.vue(c)
        r["occasions"] = {**ondes.tentations(c), "reponse": self.dit}
        if self.onde is not None:
            r["radio"] = ondes.radio(c, self.onde)
        if self.ciel is not None:
            r["carte"] = self.carte_connue(self.ciel)
        if self.pres and not self.b:
            r["alentours"] = AL.vue(c, AL.heure(c))
        if self.dessin:
            d = c.exporter(avec_activite=False)
            sues, titres = espace.connues(d), SA.titres(c.societe, SA.BORD)
            r["atelier"] = {**escadrille.table_a_dessin(self.plan, d, sues, titres, c.credits, missiles.propres(d, sues, titres)), "a_quai": not m}
        return r

    def _offres(self):
        """Les missions du port, dans l'ordre et sous les numéros que comprend « accepter ». Longues à écrire : on ne les refait que si quelque chose a changé."""
        c = self.c
        cle = (id(c), c.jour, c.lieu, len(c.journal), len(c.equipage), c.credits, repr(c.relations), repr(c.contacts), len(c.travaux), bool(c.choisie), repr(c.vol), repr(c.postes))
        if self.offres_vues[0] != cle:
            self.offres_vues = cle, [{"n": i, "titre": o["titre"], "vers": o["vers"], "ordre": o.get("ordre", ""), "paie": o.get("indemnite", 0), "delai": o.get("delai", 0), "vol_estime": c.trajet(o), "manque": T.obstacles(c, o), "savoir": RE.dire_dossier(c, o)} for i, o in enumerate(c.offres(), 1)]
        return self.offres_vues[1]

    def _amenagements(self):
        """Les salles et le matériel posés à bord, et ce que l'on peut y installer ici."""
        c = self.c
        prises, total = AME.places(c.vaisseau)
        connues = sues(c.bord)
        dire = lambda k: ", ".join(f"{GRANDEURS.get(g, g.replace('_', ' '))} {n:+g}" for g, n in AME.valeurs(c.vaisseau, k, connues).items()) or OBJETS[k].usage
        from objets import industrie
        from objets.physique import physique

        catalogue = AME.catalogue(c)

        def fiche(k):
            item = {"id": k, "nom": OBJETS[k].nom, "salle": OBJETS[k].type == "salle", "effet": dire(k)}
            # Le devis du port renseigne les modèles accessibles, pas leur état réel.
            if k not in catalogue:
                return item
            modele = physique(k)
            if modele:
                item["technique"] = {"masse_kg": modele.masse, "litres": modele.litres}
            if k in industrie.REPRISE:
                f = industrie.fiche(k)
                cycle = industrie.REPRISE[k]
                item["technique"] = {cle: f[cle] for cle in
                                     ("masse_kg", "litres", "dimensions_cm", "matieres", "raccords", "entretien")}
                item["technique"]["cycle"] = {"composants": cycle.pieces, "heures": cycle.heures,
                                              "travail_kwh": cycle.travail_kwh, "auxiliaires_kw": cycle.auxiliaires_kw}
            return item

        return {"prises": prises, "total": total, "bord": [fiche(k) for k in c.vaisseau.amenagements],
                "choix": [{**fiche(k), "prix": AME.cout(c, k), "jours": AME.duree(k), "refus": AME.refus(c, k)} for k in catalogue if k not in c.vaisseau.amenagements]}

    def _vols(self, mission):
        """Les façons de faire le prochain voyage. Le joueur choisit ; sinon le pilote décide."""
        c, choisi = self.c, self.c.plan(mission)
        nom, _ = PR.fragile(c)
        return {"vols": [{"cle": f"{p['moteur']} {p['allure']}", "texte": dire_vol(p), "refus": p["refus"], "choisi": p == choisi} for p in PR.plans(c, mission)],
                "auto": not c.vol, "fragile": f"L'IA de bord accepte {_g(PR.limite(c, mission)(1))} pendant une heure. Le corps le plus fragile est celui de {nom}.",
                "recommandation": self._recommandation(mission, choisi)}

    def _recommandation(self, mission, choisi):
        """L'officier de navigation, s'il y en a un, peut recommander un trajet plus court. Le capitaine choisit."""
        nav = self.c.postes.get("navigation")
        if NAV.ordonnees(self.c, mission):
            return None   # la route est celle des étapes : voir navigation.vue
        if not nav or not choisi:
            return None
        rapide = next((p for p in PR.plans(self.c, mission) if not p["refus"]), None)
        if rapide and rapide.get("jours") and choisi.get("jours") and rapide["jours"] < choisi["jours"]:
            return f"{nav} recommande {dire_vol(rapide)}. Le choix reste le vôtre."
        return f"{nav} n'a pas de trajet plus court que celui retenu."

    def _bilan(self):
        """Faits connus après un voyage. Aucune note morale, aucun secret."""
        c = self.c
        if c.mission or not c.acte:
            return None
        signales = MB.repos_signales(c) if self.commandement_disponible else {}
        repos = [n for n, jours in signales.items() if jours and n in c.equipage]
        return {"lieu": c.lieu, "jour": c.jour, "credits": c.credits, "actes": c.acte, "grade": c.grade["nom"],
                "equipage": len(c.vie["quarts"]["gens"]), "repos": repos, "journal": I.journal_recus(c, limite=8)}

    def _objets(self, plan, vu):
        """Piles vues ou comptées, distinctes de la vérité des stocks."""
        from chantier import bord3d as B3
        o = OB.vue(self.c, plan)
        piles = CAM.piles_connues(self.c, plan, vu)
        vivres = VI.vue(self.c)  # registre déclaré de l'intendance, pas diagnostic
        return {"piles": piles, "tonnes": round(sum(p["kg"] for p in piles) / 1000, 3),
                "jours": vivres["jours"], "litres": o["litres"], "charge": o["charge"],
                "air": None, "eau": None, "vivres": vivres, "couches": EQ.regle(self.c),
                "feux": vu["feux"], "alarmes": vu["alarmes"],
                "couverture": "Dernières piles vues ou comptées ; inventaire partiel, daté."}

    def _cameras(self, vu, lieux):
        return {"cases": vu["cases"], "formes": vu["formes"], "chaleurs": vu["chaleurs"], "liste": [{**k, "lieu": f"Sur {k['porteur']}" if k["porteur"] else lieux.get(tuple(k["case"]), "Dans une porte")} for k in vu["cameras"]],
                "choix": [] if self.c.mission else CAM.vitrine(self.c)}

    def _lieux(self):
        """{case: nom de sa pièce}"""
        v, r = self.c.vaisseau, {}
        for cases, _ in v.compartiments():
            types = {t["type"] for k in cases for t in v.cases[k].values() if t}
            nom = "Mess" if {"cuisine", "carre"} <= types and not types & set(MODULES) else next((n for k, (_, n) in MODULES.items() if k in types), None) or next((n for k, n in AUTRES_NOMS.items() if k in types), "Local vide")
            r.update(dict.fromkeys(cases, nom))
        return r

    def _personne(self, nom, postes, vu=None, lieux=None):
        """Ce que le capitaine sait de quelqu'un : son dossier et ce qu'il voit. Jamais ce que la personne pense."""
        c, q = self.c, self.c.vie["quarts"]
        f, g = Q._fiche(c, nom), q["gens"][nom]
        dossier = D.lisible(c, nom)
        moyen, delai = Q.canal(c, nom)
        r = {"nom": nom, "grade": f["grade"], "specialite": f["specialite"], "postes": list(postes.values()), "dossier": dossier, "gestion": passerelle.personne(c, nom), "case": g["case"], "trace": g["trace"], "fait": Q.decrire(c, nom),
                "ordre": g["ordre"] and dire_ordre(g["ordre"]), "file": [dire_ordre(o) for o in g["file"]], "en_chemin": [dire_ordre(m["ordre"]) for m in g["messages"]],
                "taches": g["taches"], "quart": g["quart"], "moment": Q.moment(c, nom), "repos": INF.jours(c, nom) if nom == c.capitaine["nom"] else MB.repos_signales(c).get(nom, 0), "canal": moyen, "delai": delai,
                "porte": g.get("porte") and {"objet": g["porte"]["objet"], "nom": OB.fiche(g["porte"]["objet"]).nom, "nombre": g["porte"]["nombre"]}, "vu": None,
                "signes": INF.signes(c, nom), "diagnostics": MB.diagnostics_connus(c, nom)}
        if vu:   # ni position initiale inventée, ni file autonome révélée à distance
            connue = vu.get("case") is not None and vu.get("minute") is not None
            quand = (f"{vu['minute'] // 60:02} h {vu['minute'] % 60:02}" + ("" if vu["jour"] == c.jour else f", jour {vu['jour']}")) if connue else "position inconnue"
            r.update(signes=[], case=vu.get("case"), trace=[], porte=None, vu=quand,
                     ordre=dire_ordre(vu["ordre"]) if vu.get("ordre") else None,
                     file=[dire_ordre(o) for o in vu.get("file", ())], en_chemin=[], moment=vu.get("moment"),
                     taches=list(vu.get("taches", ())), quart=vu.get("quart"),
                     fait=(f"Hors de vue depuis {quand}. Dernière image : {(lieux or {}).get(tuple(vu['case']), 'une porte').lower()}" if connue else "Position et activité non observées."))
        return r


def _g(a):
    return f"{float(f'{a / PR.G:.2g}'):g} g".replace(".", ",")


def dire_vol(p):
    return I._vol(p) + (", bridée pour l'équipage" if p["bridee"] else "")


def _phase(p, f):
    x = PR.situer(p, max(0, min(1, f)) * p["jours"])
    return f"{x['phase']}, {_g(x['acceleration'])}" + (f", {x['vitesse']:.0f} km/s" if x["vitesse"] >= 1 else "")


def _dire_equipement(o):
    """Décrire l'intention transmise, sans consulter le plan ni présumer du résultat."""
    action = o.get("action")
    if action == "bottes" and isinstance(o.get("porter"), bool):
        return ("mettre" if o["porter"] else "retirer") + " les bottes magnétiques"
    if action == "attacher":
        gestes = {"": "se détacher", "fauteuil": "s’attacher au fauteuil", "caisson": "entrer dans le caisson"}
        if o.get("protection") in gestes:
            return gestes[o["protection"]]
    if action == "orienter":
        from chantier.spatial3d import AXES, NOMS_AXES
        face = o.get("face")
        if isinstance(face, (tuple, list)) and tuple(face) in AXES:
            return "orienter les pieds · " + NOMS_AXES[AXES.index(tuple(face))]
    return "geste d’équipement non précisé"


def dire_ordre(o):
    if o["quoi"] == "equipement":
        return _dire_equipement(o)
    x = tuple(o.get("case", ()))
    return {"consigne": "consigne : " + o.get("action", ""), "navigation": "régler la navigation", "purger": f"purger le compartiment en {x}", "porte": f"manœuvrer la porte en {x}", "colmater": f"colmater en {x}", "aller": f"aller en {x}", "reparer": f"réparer en {x}", "bidouiller": f"bidouiller en {x}", "inspecter": f"inspecter en {x}", "tache": "faire : " + V.TACHES[o["tache"]]["nom"].lower() if o["quoi"] == "tache" else "",
            "soigner": f"soigner {o.get('cible')}", "eteindre": "éteindre le feu", "poste": "gagner son poste de combat" + (f", {o['poste']}" if o.get("poste") else ""), "ranger": "ranger" + (f" en {x}" if x else " ce qui traîne"), "porter": f"porter {o.get('cible')}", "parler": f"parler à {o.get('cible')}", "etudier": "étudier", "repos": "se reposer"}[o["quoi"]].replace("(", "").replace(")", "")


def vue_scene(a):
    """Une scène de campagne, telle que les équipes la voient. La page n'apprend jamais ce qu'elles ignorent."""
    if isinstance(a, Pourparlers):
        journal = [f"Échange {tour} · {texte}" for tour, texte in a.journal[-60:]]
        return {"genre": "pourparlers", "titre": "Pourparlers", "journal": journal, "auto": None,
                "voix": sorted(a.gens), "parle": a.porte_parole}
    journal = [f"{m} min : {t}" for m, t in a.journal[-60:]]
    if isinstance(a, Approche):
        return {"genre": "approche", "titre": "Approche de la station", "journal": journal, "auto": None, "hacker": a.cyber != "aucun", "drones": a.drones}
    assaut = isinstance(a, Assaut)
    lieux = []
    for k in a.noms:
        n, quand = a.connu.get(k, (None, 0))
        lieux.append({"cle": k, "numero": k + 1, "nom": a.nom(k), "automates": n, "age": a.pas - quand if n is not None else None, "vu": a.vus(k) is not None, "explore": k in a.explores, "but": k == a.cible()})
    r = {"genre": "assaut" if assaut else "abordage", "titre": "Assaut" if assaut else "Abordage", "journal": journal, "auto": "fin", "minute": a.pas, "duree": DUREE, "lieux": lieux,
         "equipes": [{"id": k, "groupe": k[0], "lieu": e["lieu"], "vers": e["but"], "gens": [{"nom": n, "sante": a.gens[n]["sante"]} for n in e["gens"]], "robots": len(e["robots"]), "recul": e["recul"]} for k, e in a.equipes.items()],
         "groupes": [{"id": g, "chef": s["chef"], "ordre": a.dire(ORDRES[s["ordre"]]), "lieu": s["lieu"], "consigne": s["consigne"]} for g, s in a.sections.items()],
         "ordres": {k: a.dire(v) for k, v in ORDRES.items() if not (assaut and k in ("proteger", "porter"))}, "consignes": list(CONSIGNES), "verrous": [list(c) for c in a.verrous], "ouvertes": [list(c) for c in a.ouvertes],
         "percees": [list(c) for c, _ in a.percees], "materiel": a.ligne_materiel(), "central": ["pirater", "brouiller"] if assaut else ["verrouiller", "ouvrir", "brouiller"]}
    if assaut:
        r["civils"] = a.civils
        r["plan"] = _masquer(a)
        volume = _volume_scene(a.plan)
        if volume:
            r["volume"] = volume
        if a.question:
            q = QUESTIONS[a.question]
            r["question"] = {"texte": q["texte"], "reponses": list(q["reponses"]), "reste": a.posees[a.question] + q["delai"] - a.pas}
    elif getattr(a, "plan", None):
        volume = _volume_scene(a.plan)
        if volume:
            r["volume"] = volume
    return r


def _volume_scene(plan):
    """Le plan d'abordage ou d'assaut, converti en volume 3D. Une porte ne se franchit que si ce volume l'ouvre."""
    try:
        converti, _ = P3.convertir(Vaisseau.importer(plan))
    except (KeyError, TypeError, ValueError):
        return None
    cases = converti.get("cases") or []
    return {"cases": len(cases), "niveaux": int(plan.get("etages") or 1)}


def _masquer(a):
    """Le plan de la station, sans ce que contiennent les pièces où personne n'est encore entré."""
    connus = {*a.explores, a.commandement, a.quartiers}
    return {**a.plan, "tuiles": [t for t in a.plan["tuiles"] if t["couche"] == "structure" or t["compartiment"] is None or t["compartiment"] in connus],
            "compartiments": [{**k, "nom": a.nom(k["cle"]) if k["cle"] in a.noms else k["nom"], "modules": k["modules"] if k["cle"] in connus else []} for k in a.plan["compartiments"]]}
