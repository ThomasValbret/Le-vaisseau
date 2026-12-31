"""Client Qt natif du playtest. Aucun serveur, HTML, JavaScript ou WebView.

Toutes les décisions passent par Jeu.agir ; seuls les états publics de Jeu.etat
sont dessinés. La pause et le cadrage relèvent uniquement de l'interface.
"""
import argparse
import json
import math
import sys

from PySide6.QtCore import Qt, QTimer, QRectF, Signal
from PySide6.QtGui import QColor, QBrush, QPen, QFont, QShortcut, QKeySequence
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QLabel, QPushButton, QLineEdit,
    QVBoxLayout, QHBoxLayout, QGridLayout, QSplitter, QScrollArea,
    QTabBar, QPlainTextEdit, QGraphicsView, QGraphicsScene, QGraphicsItem,
    QComboBox, QInputDialog, QFileDialog, QMessageBox, QTreeWidget, QCheckBox, QSpinBox,
    QTreeWidgetItem, QStackedWidget,
)

from chantier import bord3d as B3, histoire as H
from .jeu import Jeu
from .partie_hybride import PartieHybride
from .scenarios import liste as liste_scenarios
from .desktop_3d import Atelier3D
from .identification import CAMPS
from .desktop_vues import Vues, TAILLE, COUCHES_CARTE, COUCHES_BORD, objets_carte, distance_ua, normaliser
VITESSES = (1, 10, 60, 600, 3600, 21600)
FOND, BORD, ENCRE = "#10141c", "#344155", "#e7edf5"
COULEURS = {"structure": "#36475a", "equipement": "#24605d"}
STYLE = """
QWidget { background: #171d28; color: #e7edf5; font-size: 13px; }
QPushButton, QLineEdit, QComboBox { background: #29364a; border: 1px solid #495a70;
    padding: 6px; border-radius: 3px; }
QPushButton:hover { background: #3a526a; }
QPushButton:disabled { color: #8992a1; background: #222936; }
QTabBar::tab { background: #232d3b; padding: 7px; }
QTabBar::tab:selected { background: #35566d; color: white; }
QPlainTextEdit, QTreeWidget { background: #10141c; border: 1px solid #344155; }
QLabel#titre { font-size: 18px; font-weight: bold; color: #85d8d1; }
QLabel#alerte { color: #ffb585; }
"""


def texte(v):
    if v is None:
        return "—"
    if isinstance(v, bool):
        return "oui" if v else "non"
    if isinstance(v, (list, tuple)):
        return ", ".join(texte(x) for x in v)
    if isinstance(v, dict):
        return "; ".join(f"{k} : {texte(x)}" for k, x in v.items())
    return str(v)


def commandes(e):
    """Le texte de bord, les événements reçus et les journaux publics."""
    r = list(e.get("journal", [])) + list(e.get("console", []))
    if e.get("scene"):
        r += e["scene"].get("journal", [])
    if e.get("bataille"):
        r += [f"T+{t}s : {x}" for t, x in e["bataille"].get("journal", [])]
    return "\n\n".join(map(str, r))


class Toile(Vues, QGraphicsView):
    case_cliquee = Signal(int, int)
    carte_cliquee = Signal(str)

    def __init__(self):
        super().__init__()
        self.setScene(QGraphicsScene(self))
        self.setBackgroundBrush(QColor(FOND))
        self.setDragMode(QGraphicsView.DragMode.ScrollHandDrag)
        self.setTransformationAnchor(QGraphicsView.ViewportAnchor.AnchorUnderMouse)
        self.genre = ""
        self._depart = None
        self._cadre = QRectF()
        self.initialiser_vues()

    def zoomer(self, facteur):
        minimum, maximum = (.00001, 4000) if self.genre == "carte" else (.025, 25)
        if minimum <= self.transform().m11()*facteur <= maximum:
            self._auto_cadre = False
            self.scale(facteur, facteur)
            self.viewport().update()

    def wheelEvent(self, ev):
        self.zoomer(1.25 if ev.angleDelta().y() > 0 else .8)
        ev.accept()

    def mousePressEvent(self, ev):
        if ev.button() == Qt.MouseButton.LeftButton:
            self._depart = ev.position().toPoint()
        super().mousePressEvent(ev)

    def mouseReleaseEvent(self, ev):
        p = ev.position().toPoint()
        clic = (ev.button() == Qt.MouseButton.LeftButton and self._depart is not None
                and (p - self._depart).manhattanLength() < 5)
        if self._depart is not None and not clic:
            self._auto_cadre = False
        self._depart = None
        super().mouseReleaseEvent(ev)
        if clic and self.genre == "carte":
            proches = sorted(((q-p).manhattanLength(), cle) for cle,_,_,_,q in self.points_visibles()
                             if (q-p).manhattanLength() <= 20)
            cles = [k for _,k in proches]
            self.carte_cliquee.emit(cles[(cles.index(self.carte_selection)+1)%len(cles)] if self.carte_selection in cles else cles[0] if cles else "")
        elif clic and self.genre in ("bord", "scene", "atelier"):
            xy = self.mapToScene(p)
            self.case_cliquee.emit(math.floor(xy.x()/TAILLE),math.floor(xy.y()/TAILLE))

    def resizeEvent(self, ev):
        super().resizeEvent(ev)
        if getattr(self,"_auto_cadre",False):
            QTimer.singleShot(0,self._recadrer_si_auto)

    def _recadrer_si_auto(self):
        if self._auto_cadre:
            self.cadrer()

    def cadrer(self):
        if self.genre == "carte":
            self.cadrer_carte(self._cadre_carte)
        elif not self._cadre.isEmpty():
            self._auto_cadre = True
            self.fitInView(self._cadre, Qt.AspectRatioMode.KeepAspectRatio)

    def drawForeground(self, painter, rect):
        super().drawForeground(painter,rect)
        if self.genre=="carte":
            self.dessiner_carte_avant(painter)

    def _texte(self, x, y, t, couleur=ENCRE, taille=8):
        item = self.scene().addSimpleText(str(t), QFont("Sans Serif", taille))
        item.setBrush(QBrush(QColor(couleur)))
        item.setPos(x, y)
        return item

    def _rect(self, x, y, w, h, c, contour=BORD):
        return self.scene().addRect(x, y, w, h, QPen(QColor(contour)), QBrush(QColor(c)))

    def _point(self, x, y, c, r=5, nom=""):
        self.scene().addEllipse(x-r, y-r, 2*r, 2*r, QPen(QColor(c)), QBrush(QColor(c)))
        if nom:
            self._texte(x+r+2, y-r, nom, c, 8)

    def afficher(self, e, genre):
        nouveau = genre != self.genre
        centre = self.mapToScene(self.viewport().rect().center())
        premier = self._cadre.isEmpty()
        self.genre = genre
        self.scene().clear()
        if genre == "carte":
            self._carte(e)
        elif genre == "bataille":
            self._combat(e["bataille"])
        elif genre == "alentours":
            self._alentours(e["alentours"])
        else:
            self._plan(e, genre)
        cadre = self.scene().itemsBoundingRect().adjusted(-16,-16,16,16) if genre in ("bataille", "alentours") else self._cadre_plan
        self._cadre = cadre
        self.scene().setSceneRect(cadre)
        if nouveau or premier:
            self._auto_cadre=True
            if genre=="carte":
                self._cadre_carte="route"
            self.cadrer()
            QTimer.singleShot(0,self._recadrer_si_auto)
        elif self._auto_cadre:
            self.cadrer()
        else:
            self.centerOn(centre)
        self.viewport().update()

    def _positions(self, points, chemins=(), inverse=False):
        """Normalise dans un repère de dessin, sans modifier les coordonnées du moteur."""
        coords = [(p["x"], p["y"]) for p, _, _ in points]
        coords += [tuple(xy) for ch in chemins for xy in ch]
        if not coords:
            return lambda x, y: (0, 0), 1
        xmin, xmax = min(x for x, _ in coords), max(x for x, _ in coords)
        ymin, ymax = min(y for _, y in coords), max(y for _, y in coords)
        k = 680 / max(xmax-xmin, ymax-ymin, .001)
        return lambda x, y: ((x-(xmin+xmax)/2)*k, (y-(ymin+ymax)/2)*k*(-1 if inverse else 1)), k

    def _alentours(self, d):
        points=[({"x":0,"y":0},"Nous","#6fb7ff")]+[(a,a["nom"],CAMPS.get(a["avis"],"#94a9bb")) for a in d["contacts"]]
        pos,k=self._positions(points,inverse=True)
        for p,nom,c in points:
            x,y=pos(p["x"],p["y"]);self._point(x,y,c,7,nom)
        if len(points)==1:self._texte(20,35,"Aucun contact connu", "#94a9bb")

    def _combat(self, b):
        points = [(b["nous"], "Nous", "#6fb7ff")] + [(a, a["nom"], "#7d6a66" if a["fin"] else CAMPS[a["avis"]]) for a in b["adverses"]]
        points += [(c, c["id"], "#5b6070" if c["perdu"] else "#c9b98a") for c in b["convoi"]]
        points += [(p, p["id"], "#9fd0ff" if p["camp"] == "nous" else CAMPS.get(p["camp"], "#ffb09f")) for p in b.get("salves", [])]
        pos, k = self._positions(points, inverse=True)
        for p, nom, c in points:
            x, y = pos(p["x"], p["y"])
            self._point(x, y, c, 7, nom)
            if p.get("vx") is not None and p.get("vy") is not None:
                u, v = pos(p["x"]+p["vx"]*60, p["y"]+p["vy"]*60)
                self.scene().addLine(x, y, u, v, QPen(QColor(c), 1))
        x, y = pos(b["nous"]["x"], b["nous"]["y"])
        for r in {b.get("defense", {}).get("engage", 0), *(m["portee"] for m in b.get("montures", []))}:
            d = r*k
            if 5 < d < 900:
                self.scene().addEllipse(x-d, y-d, 2*d, 2*d, QPen(QColor("#365e77")))


class Fenetre(QMainWindow):
    ONGLETS = ("Commandement", "Équipage", "Dossier", "Travail", "Cale",
               "Port / Mission", "Monde", "Rapports", "Carte", "Atelier")
    def __init__(self, fichier=None, graine="parole", *, jeu=None, parent=None):
        super().__init__(parent)
        # Un panneau ouvert depuis la 3D ne crée ni carrière ni horloge.
        self.jeu = jeu if jeu is not None else Jeu(fichier, graine, accueil=not fichier)
        self.e = self.jeu.etat()
        self.vitesse = 0
        self.dernier = 1
        self.occupe = False
        self.choisi = ""
        self.cellule = None
        self.pile = None
        self.piece = None
        self.cible_scene = None
        self.fil_alertes = []
        self._cache = None
        self.carte_filtre = ""
        self.carte_jours = 0
        self.dernier_onglet_bord = 0
        self.vue_spatiale = "interieur"
        self.setWindowTitle("Le Vaisseau — carrière · client Qt 2D")
        self.resize(1450, 900)
        self.setMinimumSize(820, 560)
        self.setStyleSheet(STYLE)
        self.pile_ecrans = QStackedWidget()
        self.setCentralWidget(self.pile_ecrans)
        self.accueil = QWidget()
        self.pile_ecrans.addWidget(self.accueil)
        self._accueil()
        self.bord = QWidget()
        self.pile_ecrans.addWidget(self.bord)
        self._bord()
        self.horloge = QTimer(self)
        self.horloge.setInterval(750)
        self.horloge.timeout.connect(self.tick)
        self.horloge.start()
        self.raccourcis = []
        for i, n in enumerate(VITESSES, 1):
            raccourci = QShortcut(QKeySequence(str(i)), self)
            raccourci.activated.connect(lambda n=n: self.regler(n) if not self.saisie.hasFocus() and not self.e.get("accueil") else None)
            self.raccourcis.append(raccourci)
        pause = QShortcut(QKeySequence("Space"), self)
        pause.activated.connect(lambda: self.regler(0 if self.vitesse else self.dernier) if not self.saisie.hasFocus() and not self.e.get("accueil") else None)
        self.raccourcis.append(pause)
        QApplication.instance().focusChanged.connect(self._activer_raccourcis)
        self.afficher()

    def _activer_raccourcis(self, ancien, nouveau):
        actif = not isinstance(nouveau, (QLineEdit, QPlainTextEdit, QComboBox))
        for r in self.raccourcis:
            r.setEnabled(actif)

    def _label(self, layout, t, titre=False):
        l = QLabel(str(t))
        l.setWordWrap(True)
        l.setTextFormat(Qt.TextFormat.PlainText)
        if titre:
            l.setObjectName("titre")
        layout.addWidget(l)
        return l

    def _bouton(self, layout, t, f, actif=True):
        b = QPushButton(str(t))
        b.setEnabled(bool(actif))
        b.clicked.connect(lambda _=False: f())
        layout.addWidget(b)
        return b

    def _rang(self, layout, actions):
        r = QHBoxLayout()
        layout.addLayout(r)
        for t, f in actions:
            self._bouton(r, t, f)
        return r

    def _accueil(self):
        l = QVBoxLayout(self.accueil)
        self._label(l, "LE VAISSEAU", True)
        self._label(l, f"{H.annee(H.MOIS_DE_DEPART)} · Prenez le commandement de La Parole. La responsabilité demeure même lorsque le voyage est calme.")
        self.graine = QLineEdit(self.e.get("graine", "parole"))
        self.graine.setPlaceholderText("Graine de la partie")
        l.addWidget(self.graine)
        self._rang(l, [("Prendre le commandement", lambda: self.nouvelle()), ("Reprendre une sauvegarde…", self.reprendre)])
        self.erreur_accueil = self._label(l, "")
        self.erreur_accueil.setObjectName("alerte")
        self._label(l, "Scénarios d'essai", True)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        contenu = QWidget()
        v = QVBoxLayout(contenu)
        for s in liste_scenarios():
            self._bouton(v, s["nom"], lambda s=s: self.nouvelle(s["id"]))
            self._label(v, s["texte"])
        v.addStretch()
        scroll.setWidget(contenu)
        l.addWidget(scroll, 1)

    def _bord(self):
        l = QVBoxLayout(self.bord)
        self.titre = self._label(l, "", True)
        self.resume = self._label(l, "")
        r = QHBoxLayout()
        l.addLayout(r)
        self.b_pause = self._bouton(r, "Pause", lambda: self.regler(0))
        self.b_vitesses = [self._bouton(r, str(n), lambda n=n: self.regler(n)) for n in VITESSES]
        self._bouton(r, "Pas +1", lambda: self.pas(1))
        self._bouton(r, "Sauvegarder…", self.sauver)
        self._bouton(r, "Accueil", self.retour)
        self.b_interieur = self._bouton(r, "Intérieur", self.voir_interieur)
        self.b_3d = self._bouton(r, "Atelier 3D", self.ouvrir_3d)
        self.dernier_projet_3d = None
        self.b_carte = self._bouton(r, "Carte du système", self.voir_carte)
        self.b_tactique = self._bouton(r, "Tactique", self.voir_tactique)
        self.temps = QLabel("")
        r.addWidget(self.temps)
        self.alerte = self._label(l, "")
        self.alerte.setObjectName("alerte")
        split = QSplitter(Qt.Orientation.Horizontal)
        self.toile = Toile()
        self.toile.case_cliquee.connect(self.clic_case)
        self.toile.carte_cliquee.connect(self.selection_carte)
        gauche = QWidget()
        gauche.setMinimumWidth(280)
        gl = QVBoxLayout(gauche)
        gl.setContentsMargins(0,0,0,0)
        controles=QHBoxLayout()
        gl.addLayout(controles)
        self._bouton(controles,"−",lambda:self.toile.zoomer(.8))
        self._bouton(controles,"+",lambda:self.toile.zoomer(1.25))
        self._bouton(controles,"Tout voir",lambda:self.toile.cadrer())
        self.b_descendre=self._bouton(controles,"▼",lambda:self.changer_etage(-1))
        self.t_etage=QLabel("")
        controles.addWidget(self.t_etage)
        self.b_monter=self._bouton(controles,"▲",lambda:self.changer_etage(1))
        self.b_style=self._bouton(controles,"Style tuiles",self.basculer_style)
        self.b_centrer=self._bouton(controles,"Centrer l'équipier",self.centrer_equipier)
        controles.addStretch()
        self.options_bord=QWidget()
        ob=QGridLayout(self.options_bord)
        ob.setContentsMargins(0,0,0,0)
        self.boutons_bord={}
        for i,(k,t) in enumerate(COUCHES_BORD.items()):
            ch=QCheckBox(t)
            ch.setChecked(self.toile.couches_bord[k])
            ch.toggled.connect(lambda v,k=k:self.couche("bord",k,v))
            ob.addWidget(ch,i//3,i%3)
            self.boutons_bord[k]=ch
        gl.addWidget(self.options_bord)
        self.options_carte=QWidget()
        mc=QVBoxLayout(self.options_carte)
        mc.setContentsMargins(0,0,0,0)
        couches=QGridLayout()
        mc.addLayout(couches)
        self.boutons_carte={}
        for i,(k,t) in enumerate(COUCHES_CARTE.items()):
            ch=QCheckBox(t)
            ch.setChecked(self.toile.couches_carte[k])
            ch.toggled.connect(lambda v,k=k:self.couche("carte",k,v))
            couches.addWidget(ch,i//4,i%4)
            self.boutons_carte[k]=ch
        cadres=QHBoxLayout()
        mc.addLayout(cadres)
        for k,t in (("route","Notre route"),("proche","Jusqu'à Mars"),("systeme","Tout le système")):
            self._bouton(cadres,t,lambda k=k:self.toile.cadrer_carte(k))
        projection=QHBoxLayout()
        mc.addLayout(projection)
        projection.addWidget(QLabel("Prévoir :"))
        self.projection=QSpinBox()
        self.projection.setRange(0,4000)
        self.projection.setSuffix(" j")
        self.projection.setSingleStep(5)
        projection.addWidget(self.projection)
        self._bouton(projection,"Appliquer",lambda:self.projeter(self.projection.value()))
        self._bouton(projection,"Maintenant",lambda:self.projeter(0))
        projection.addStretch()
        gl.addWidget(self.options_carte)
        gl.addWidget(self.toile,1)
        split.addWidget(gauche)
        panneau = QWidget()
        panneau.setMinimumWidth(270)
        p = QVBoxLayout(panneau)
        self.onglets = QTabBar()
        self.onglets.setExpanding(False)
        self.onglets.setUsesScrollButtons(True)
        for t in self.ONGLETS:
            self.onglets.addTab(t)
        self.onglets.currentChanged.connect(self.changer_onglet)
        p.addWidget(self.onglets)
        self.personnes = QComboBox()
        self.personnes.currentTextChanged.connect(self.selectionner)
        p.addWidget(self.personnes)
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        p.addWidget(self.scroll, 1)
        split.addWidget(panneau)
        split.setStretchFactor(0,3)
        split.setStretchFactor(1,2)
        split.setSizes([920, 460])
        vertical = QSplitter(Qt.Orientation.Vertical)
        vertical.addWidget(split)
        self.log = QPlainTextEdit()
        self.log.setReadOnly(True)
        vertical.addWidget(self.log)
        vertical.setSizes([620, 160])
        l.addWidget(vertical, 1)
        bas = QHBoxLayout()
        self.saisie = QLineEdit()
        self.saisie.setPlaceholderText("Commande du bord : aide, etat, postes, repas, poser, depeches…")
        self.saisie.returnPressed.connect(self.envoyer)
        bas.addWidget(self.saisie, 1)
        self._bouton(bas, "Envoyer", self.envoyer)
        self._bouton(bas, "Action avancée…", self.avancee)
        l.addLayout(bas)

    def nouvelle(self, scenario=None):
        self.dernier_projet_3d = None
        d = {"type": "partie", "faire": "scenario" if scenario else "nouvelle",
             "graine": self.graine.text().strip() or "parole"}
        if scenario:
            d["scenario"] = scenario
        self.choisi, self.cellule, self.pile, self.piece, self.cible_scene = "", None, None, None, None
        self.toile.etage = None
        self.fil_alertes.clear()
        self.carte_jours=0
        self.projection.setValue(0)
        self.toile.carte_selection=None
        self._onglet_initial()
        self.agir(d)

    def _onglet_initial(self):
        self.dernier_onglet_bord=0
        self.onglets.blockSignals(True)
        self.onglets.setCurrentIndex(0)
        self.onglets.blockSignals(False)

    def reprendre(self):
        self.regler(0)
        f, _ = QFileDialog.getOpenFileName(self, "Reprendre une partie", "", "Parties JSON (*.json);;Tous les fichiers (*)")
        if f:
            self.dernier_projet_3d = None
            self.choisi = ""
            self.cellule = self.pile = self.piece = self.cible_scene = None
            self.toile.etage = None
            self._onglet_initial()
            self.carte_jours=0
            self.projection.setValue(0)
            self.toile.carte_selection=None
            self.fil_alertes.clear()
            self.agir({"type": "partie", "faire": "reprendre", "fichier": f})

    def sauver(self):
        self.regler(0)
        f, _ = QFileDialog.getSaveFileName(self, "Sauvegarder", str(self.jeu.fichier or "partie.json"), "Parties JSON (*.json)")
        if f:
            self.agir({"type": "sauver", "fichier": f})

    def retour(self):
        self.regler(0)
        if self.confirmer("Revenir à l'accueil ? Les modifications non sauvegardées ne seront pas reprises automatiquement."):
            self.agir({"type": "partie", "faire": "accueil"})

    def confirmer(self, t):
        self.regler(0)
        return QMessageBox.question(self, "Décision du capitaine", t) == QMessageBox.StandardButton.Yes

    def regler(self, n):
        self.vitesse = n
        if n:
            self.dernier = n
        self.temps.setText("PAUSE" if not n else f"{n} s / pas")
        self.b_pause.setEnabled(bool(n))
        for b, v in zip(self.b_vitesses, VITESSES):
            b.setEnabled(v != n)

    def tick(self):
        modal = QApplication.activeModalWidget()
        disponible = modal is None or modal.isAncestorOf(self)
        if self.vitesse and not self.occupe and disponible and not isinstance(QApplication.focusWidget(),(QLineEdit,QSpinBox)):
            self.pas(self.vitesse)

    def pas(self, n):
        mode = self.e.get("mode")
        if mode in ("bord", "bataille") or self.e.get("commandement_disponible") is False:
            self.agir({"type": "temps", "secondes": n})
        elif mode == "scene":
            self.regler(0)
            if self.e["scene"].get("auto"):
                self.ligne(self.e["scene"]["auto"])

    def agir(self, d):
        if self.occupe:
            return
        self.occupe = True
        avant = self.e.get("mode")
        capitaine = self.e.get("capitaine")
        try:
            self.e = self.jeu.agir(d)
            if self.e.get("accueil") or (capitaine and self.e.get("capitaine") and capitaine != self.e["capitaine"]):
                self.fil_alertes.clear()
            for ev in self.e.get("evenements", []):
                self.fil_alertes.append(str(ev.get("texte", "")))
            self.fil_alertes = self.fil_alertes[-100:]
            if (self.e.get("refus") or self.e.get("decision") and self.e.get("commandement_disponible", True)
                    or (avant != self.e.get("mode") and {avant, self.e.get("mode")} != {"bord", "bataille"})
                    or any(ev.get("pause") for ev in self.e.get("evenements", []))):
                self.regler(0)
            if avant != self.e.get("mode"):
                self.cellule = self.cible_scene = None
            self.afficher()
        except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
            self.regler(0)
            QMessageBox.warning(self, "Commande interrompue", str(exc))
            self.e = self.jeu.etat()
            self.afficher()
        finally:
            self.occupe = False

    def ligne(self, t):
        self.agir({"type": "ligne", "ligne": str(t)})

    def envoyer(self):
        t = self.saisie.text().strip()
        if t:
            self.saisie.clear()
            self.ligne(t)

    def homme(self, action, nom=None, **kw):
        self.agir({"type": "homme", "action": action, "nom": nom or self.choisi, **kw})

    def ordre(self, quoi, **kw):
        suite = kw.pop("ensuite", False)
        self.homme("ordonner", ordre={"quoi": quoi, **kw}, ensuite=suite)

    def combat(self, action, **kw):
        self.agir({"type": "bataille", "action": action, **kw})

    def forcer(self, pupitre, **ordre):
        self.combat("forcer", pupitre=pupitre, ordre=ordre)

    def atelier(self, faire, **kw):
        self.agir({"type": "atelier", "faire": faire, **kw})

    def avancee(self):
        self.regler(0)
        t, ok = QInputDialog.getMultiLineText(self, "Action avancée du moteur",
            "Objet JSON transmis directement à Jeu.agir (aucun code exécuté).", '{"type":"ligne","ligne":"aide"}')
        if ok:
            try:
                d = json.loads(t)
                if not isinstance(d, dict):
                    raise ValueError("Un objet JSON est attendu.")
            except ValueError as exc:
                QMessageBox.warning(self, "JSON invalide", str(exc))
                return
            self.agir(d)

    def choix(self, titre, options, f):
        if not options:
            return
        self.regler(0)
        # Numéro préfixé : deux libellés identiques restent distinguables.
        noms = [f"{i+1}. {v}" for i, (_, v) in enumerate(options)]
        t, ok = QInputDialog.getItem(self, titre, titre, noms, 0, False)
        if ok:
            f(options[noms.index(t)][0])

    def entier(self, titre, f, v=0, maximum=100, minimum=0):
        self.regler(0)
        n, ok = QInputDialog.getInt(self, titre, titre, int(v), minimum, max(minimum, int(maximum)))
        if ok:
            f(n)

    def changer_onglet(self, i):
        if not hasattr(self, "scroll") or self.e.get("mode") != "bord":
            return
        self.vue_spatiale="carte" if i==8 else "interieur"
        if i < 8:
            self.dernier_onglet_bord=i
        if i != 8 and "carte" in self.e:
            self.agir({"type": "carte", "ouvrir": False})
        if i != 9 and "atelier" in self.e:
            self.atelier("fermer")
        if i == 8 and "carte" not in self.e:
            self.agir({"type": "carte", "ouvrir": True, "dans": self.carte_jours})
        elif i == 9 and "atelier" not in self.e:
            self.atelier("montrer")
        else:
            self.afficher(force=True)

    def ouvrir_3d(self):
        if self.e.get("accueil"):
            QMessageBox.warning(self, "Atelier 3D", "Prenez d'abord le commandement.")
            return
        if getattr(self.jeu.c, "bord3d", None) is None:
            B3.ouvrir(self.jeu.c)
        if self.dernier_projet_3d is None or self.dernier_projet_3d.c is not self.jeu.c:
            self.dernier_projet_3d = PartieHybride(
                self.jeu.c, str(self.jeu.fichier) if self.jeu.fichier else None, jeu=self.jeu)
        partie = self.dernier_projet_3d
        atelier = Atelier3D(partie.sim.plan, partie.sim.vol, parent=self, partie=partie)
        active = self.horloge.isActive()
        atelier.horloge.setInterval(self.horloge.interval())
        self.horloge.stop()
        atelier.regler_horloge(self.vitesse)
        try:
            atelier.exec()
        finally:
            vitesse = atelier.vitesse_fermeture
            if vitesse is None:
                vitesse = atelier.vitesse_sim.currentData() if atelier.horloge.isActive() else 0
            atelier.horloge.stop()
            if active:
                self.horloge.start()
            self.regler(vitesse)
        self.e = self.jeu.etat()
        self.afficher(force=True)

    def voir_interieur(self):
        self.vue_spatiale="interieur"
        if self.e.get("mode")=="bord" and self.onglets.currentIndex()!=self.dernier_onglet_bord:
            self.onglets.setCurrentIndex(self.dernier_onglet_bord)
        if "carte" in self.e:self.agir({"type":"carte","ouvrir":False})
        elif "alentours" in self.e:self.agir({"type":"alentours","ouvrir":False})
        else:self.afficher(force=True)

    def voir_carte(self):
        self.vue_spatiale="carte"
        if self.e.get("mode")=="bord" and self.onglets.currentIndex()!=8:
            self.onglets.setCurrentIndex(8)
        else:self.agir({"type":"carte","ouvrir":True,"dans":self.carte_jours})

    def voir_tactique(self):
        self.vue_spatiale="tactique"
        self.agir({"type":"alentours","ouvrir":True})

    def changer_etage(self, pas):
        self.toile.etage=max(0,min(self.toile.etages-1,(self.toile.etage or 0)+pas))
        self.afficher(force=True)

    def _case(self, x, y):
        """La case du jeu sous ce point : l'étage n'est écrit qu'au-dessus du premier."""
        return [x,y,self.toile.etage] if self.toile.etage else [x,y]

    def basculer_style(self):
        self.toile.style_bord="tuiles" if self.toile.style_bord=="detail" else "detail"
        self.b_style.setText("Vue détaillée" if self.toile.style_bord=="tuiles" else "Style tuiles")
        self.afficher(force=True)

    def couche(self, genre, cle, visible):
        couches=self.toile.couches_bord if genre=="bord" else self.toile.couches_carte
        couches[cle]=visible
        if self.toile.genre==genre or (genre=="bord" and self.toile.genre=="scene"):
            self.afficher(force=True)

    def centrer_equipier(self):
        g=next((g for g in self.e.get("gens",[]) if g["nom"]==self.choisi),None)
        if g and g.get("case"):
            self.toile._auto_cadre=False
            x,y,*z=g["case"]
            if (z[0] if z else 0)!=self.toile.etage:
                self.toile.etage=z[0] if z else 0
                self.afficher(force=True)
            if self.toile.transform().m11()<1.3:
                self.toile.resetTransform()
                self.toile.scale(1.3,1.3)
            self.toile.centerOn((x+.5)*TAILLE,(y+.5)*TAILLE)

    def projeter(self,n):
        self.regler(0)
        self.carte_jours=n
        self.projection.setValue(n)
        self.agir({"type":"carte","ouvrir":True,"dans":n})

    def selection_carte(self,cle,centrer=False):
        self.toile.carte_selection=cle or None
        if centrer:
            self.toile.centrer_carte(cle)
        self.afficher(force=True)

    def selectionner(self, nom):
        if nom:
            self.choisi = nom
            self.afficher(force=True)

    def _arbre(self, l, data, titre="Détails"):
        self._label(l, titre, True)
        arbre = QTreeWidget()
        arbre.setHeaderLabels(["Élément", "Valeur"])
        arbre.setMinimumHeight(155)
        def ajouter(parent, k, v):
            if isinstance(v, (dict, list, tuple)):
                n = QTreeWidgetItem(parent, [str(k), str(len(v)) + " éléments"])
                items = v.items() if isinstance(v, dict) else enumerate(v, 1)
                for a, b in items:
                    ajouter(n, a, b)
            else:
                QTreeWidgetItem(parent, [str(k), texte(v)])
        for k, v in (data.items() if isinstance(data, dict) else enumerate(data or [], 1)):
            ajouter(arbre, k, v)
        arbre.setColumnWidth(0, 175)
        l.addWidget(arbre)

    def afficher(self, force=False):
        e = self.e
        accueil = e.get("accueil", False)
        self.pile_ecrans.setCurrentIndex(0 if accueil else 1)
        if accueil:
            self.erreur_accueil.setText(e.get("refus") or "")
            return
        mode = e["mode"]
        bord = mode == "bord"
        self.onglets.setVisible(bord)
        self.personnes.setVisible(bord)
        self.saisie.setEnabled(mode != "bataille")
        if bord:
            noms = [g["nom"] for g in e.get("gens", [])]
            if self.choisi not in noms:
                self.choisi = e.get("capitaine", "")
            self.personnes.blockSignals(True)
            if [self.personnes.itemText(i) for i in range(self.personnes.count())] != noms:
                self.personnes.clear()
                self.personnes.addItems(noms)
            self.personnes.setCurrentText(self.choisi)
            self.personnes.blockSignals(False)
            m = e.get("mission")
            self.titre.setText(f"{e['vaisseau']} · {e['grade']} {e['capitaine']}")
            self.resume.setText(f"Jour {e['jour']} · {e['minute']//60:02d}:{e['minute']%60:02d} · "
                + (f"{m['titre']} — {m['de']} → {m['vers']} ({m['jours']}/{m['duree']} j)" if m else f"À quai : {e['lieu']} · {e['credits']} crédits"))
        elif mode == "bataille":
            b = e["bataille"]
            self.titre.setText(f"Combat · {b['adversaire']}")
            vitesse = "vitesse inconnue" if b["vitesse"] is None else f"{b['vitesse']} km/s"
            self.resume.setText(f"T+{b['t']} s · {b['distance']} km · {vitesse}")
        else:
            self.titre.setText(e["scene"]["titre"])
            self.resume.setText(texte(e["scene"].get("materiel", "")))
        self.alerte.setText(e.get("refus") or "\n".join(self.fil_alertes[-2:]))
        self.regler(self.vitesse)
        onglet = self.onglets.currentIndex()
        genre = ("carte" if self.vue_spatiale=="carte" and "carte" in e else
                 "bataille" if self.vue_spatiale=="tactique" and mode=="bataille" else
                 "alentours" if self.vue_spatiale=="tactique" and "alentours" in e else
                 "atelier" if bord and onglet==9 and "atelier" in e else "scene" if mode=="scene" else "bord")
        self.b_interieur.setVisible(True)
        self.b_3d.setVisible(mode!="scene")
        self.b_carte.setVisible(True)
        self.b_tactique.setVisible(True)
        self.b_interieur.setEnabled(genre not in ("bord","scene"))
        self.b_carte.setEnabled(genre!="carte")
        self.b_tactique.setEnabled(genre not in ("bataille","alentours"))
        self.options_bord.setVisible(genre in ("bord","scene"))
        self.options_carte.setVisible(genre=="carte")
        self.b_style.setVisible(genre in ("bord","scene"))
        self.b_centrer.setVisible(genre=="bord")
        self.toile.personne_selection=self.choisi
        self.toile.afficher(e, genre)
        for b in (self.b_descendre,self.t_etage,self.b_monter):
            b.setVisible(genre in ("bord","scene") and self.toile.etages>1)
        self.t_etage.setText(f"Étage {self.toile.etage or 0} sur {self.toile.etages-1}")
        journal = commandes(e) + "\n\n" + "\n".join(self.fil_alertes)
        if self.log.toPlainText() != journal:
            self.log.setPlainText(journal)
            self.log.verticalScrollBar().setValue(self.log.verticalScrollBar().maximum())
        cle = json.dumps([mode, onglet, self.choisi, self.cellule, self.piece, self.cible_scene, e], ensure_ascii=False)
        if not force and cle == self._cache:
            return
        self._cache = cle
        position = self.scroll.verticalScrollBar().value()
        ancien = self.scroll.takeWidget()
        if ancien:
            ancien.deleteLater()
        w = QWidget()
        l = QVBoxLayout(w)
        if genre == "carte":
            self._carte(l)
        if mode == "bataille":
            self._bataille(l)
        elif mode == "scene":
            self._scene(l)
        else:
            if e.get("decision"):
                d = e["decision"]
                self._label(l, "Décision du capitaine", True)
                self._label(l, d["texte"])
                for c in d["choix"]:
                    self._bouton(l, c["texte"] + (f" — {c['obstacle']}" if c.get("obstacle") else ""),
                                  lambda c=c: self.ligne(c["n"]), not c.get("obstacle"))
            fonctions = (self._commandement, self._equipage, self._dossier, self._travail, self._cale,
                         self._port, self._monde, self._rapports, self._carte, self._atelier)
            if genre=="alentours":self._panneau_alentours(l)
            elif genre!="carte":fonctions[onglet](l)
        l.addStretch()
        self.scroll.setWidget(w)
        self.scroll.verticalScrollBar().setValue(position)

    def _panneau_alentours(self,l):
        self._label(l,"Alentours · observations du bord",True)
        self._cmds(l,[("Aux postes de combat","branlebas sonner"),("Rompre les postes","branlebas rompre")])
        for x in self.e.get("alentours",{}).get("contacts",[]):
            self._label(l,f"{x['nom']} · {x['avis']} · {x['distance']:,} km")
            self._bouton(l,"Ouvrir le feu",lambda x=x:self.ligne("attaquer "+x["id"]) if self.confirmer("Confirmer cet ordre de tir ?") else None,
                         bool(x["a_vue"] and self.e.get("en_route") and not self.e.get("decision")))

    def _cmds(self, l, cmds):
        for i in range(0, len(cmds), 2):
            self._rang(l, [(nom, lambda cmd=cmd: self.ligne(cmd)) for nom, cmd in cmds[i:i+2]])

    def _commandement(self, l):
        e = self.e
        self._label(l, f"{e['grade']} · {e['capitaine']}", True)
        m = e.get("mission") or e.get("port", {}).get("attend", {})
        self._label(l, f"{m.get('titre', '')} — {m.get('ordre', '')}")
        self._label(l, "Pesanteur : " + texte(e.get("gravite")))
        self._reperes_commandement(l)
        if e.get("bilan"):
            self._arbre(l, e["bilan"], "Bilan de commandement")
        if e.get("repas"):
            r = e["repas"]
            self._label(l, f"Repas : {r['mode']} · {r['servis']} servis · {r['manques']} manquants")
            self._cmds(l, [("Collectif", "repas collectif"), ("Personnel", "repas personnel"),
                           ("Fermer déjeuner", "repas midi non"), ("Rouvrir déjeuner", "repas midi oui")])
        self._cmds(l, [(x.capitalize(), x) for x in ("etat","postes","capitaine","promotion","camp",
                    "besoins","repas","gravite","vie","equipage","technos","port","contrats","journal")])
        self._acceleration(l, e.get("elan", {}), lambda g: self.agir({"type":"depasser","g":g}))

    def _equipage(self, l):
        e = self.e
        inf = e.get("infirmerie", {})
        medical = e.get("medical") or {}
        if medical.get("source"):
            self._label(l, f"Infirmerie · rapport de {medical['source']} · jour {medical['jour']} · {medical['statut']}", True)
        else:
            self._label(l, "Aucun rapport médical reçu", True)
        self._bouton(l, "Demander un rapport au médecin", lambda: self.agir({"type": "medical", "action": "rapport"}))
        alites = [p for p in inf.get("patients", []) if p.get("lit")]
        for p in inf.get("patients", []):
            self._label(l, f"{p['nom']} · {p['jours']} j · {p['ou']} · visite jour {p['jour']}")
            if p.get("lit"):
                self._bouton(l, "Libérer le lit", lambda p=p: self.homme("aliter", p["nom"], lit=False))
            else:
                self._bouton(l, "Donner un lit", lambda p=p: self.homme("aliter", p["nom"]))
                self._bouton(l, "Réattribuer un lit", lambda p=p: self.choix("Lit de", [(x["nom"],x["nom"]) for x in alites],
                    lambda n: self.homme("aliter", p["nom"], a_la_place=n)), bool(alites))
        self._arbre(l, e.get("besoins", {}), "Besoins connus")
        for g in e["gens"]:
            self._bouton(l, f"{g['nom']} · {g['specialite']} · {g['fait']}", lambda g=g: self.ouvrir_dossier(g["nom"]))

    def ouvrir_dossier(self, nom):
        self.choisi = nom
        self.onglets.setCurrentIndex(2)
        self.afficher(force=True)

    def _dossier(self, l):
        e = self.e
        g = next((g for g in e["gens"] if g["nom"] == self.choisi), None)
        if not g:
            return
        self._label(l, f"{g['nom']} · {g['grade']}", True)
        self._label(l, g["fait"])
        self._rang(l, [("Appeler", lambda: self.homme("appeler")), ("Réunir ici", lambda: self.homme("reunir"))])
        if g["nom"] != e["capitaine"] and g["specialite"] in ("machines", "securite"):
            self._bouton(l, "Demander un compte rendu", lambda: self.homme("rapport", service=g["specialite"]))
        self._label(l, f"Ordre : {texte(g.get('ordre'))} · Messages : {texte(g.get('en_chemin'))}")
        for i, o in enumerate(g.get("file", [])):
            self._label(l, f"{i+1}. {o}")
            self._rang(l, [("Annuler", lambda i=i: self.homme("annuler", i=i)),
                           ("Remonter", lambda i=i: self.homme("deplacer", i=i, j=i-1) if i else None)])
        self._rang(l, [("Repos", lambda: self.ordre("repos")), ("Étudier", lambda: self.ordre("etudier")),
                       ("Annuler tout", lambda: self.homme("annuler"))])
        taches = list(e.get("taches", {}).items())
        self._bouton(l, "Donner une tâche", lambda: self.choix("Tâche", taches, lambda k: self.ordre("tache", tache=k)))
        autres = [(x["nom"], x["nom"]) for x in e["gens"] if x["nom"] != g["nom"]]
        for quoi in ("parler", "soigner"):
            self._bouton(l, quoi.capitalize(), lambda quoi=quoi: self.choix("Personne", autres, lambda n: self.ordre(quoi, cible=n)))
        self._label(l, "Tâches confiées : " + texte(g.get("taches")))
        self._bouton(l, "Ajouter une tâche quotidienne", lambda: self.choix("Tâche", [(k,v) for k,v in taches if k not in g["taches"]],
            lambda k: self.homme("affecter", taches=[*g["taches"], k])))
        self._bouton(l, "Retirer une tâche", lambda: self.choix("Tâche", [(k,e["taches"].get(k,k)) for k in g["taches"]],
            lambda k: self.homme("affecter", taches=[x for x in g["taches"] if x != k])))
        self._bouton(l, "Changer le quart", lambda: self.choix("Quart", list(e["quarts"].items()), lambda k: self.homme("horaire", quart=k)))
        self._arbre(l, g["dossier"], "Dossier individuel")

    def _travail(self, l):
        self._label(l, f"Rythme : {self.e['rythme']}", True)
        self._bouton(l, "Accepter la répartition du second", lambda: self.homme("accepter"))
        self._arbre(l, self.e["travail"], "Travail du jour")

    def _cale(self, l):
        o = self.e["objets"]
        self._label(l, f"Vivres : {o.get('jours')} jours · {o.get('tonnes')} t", True)
        self._cmds(l, [("Repas", "repas"), ("Besoins", "besoins")])
        if self.e.get("mission"):
            self._bouton(l, "Larguer les déchets", lambda: self.ligne("larguer") if self.confirmer("Larguer les déchets dans l'espace ?") else None)
        piles = o.get("piles", [])
        def choisir_pile(f):
            self.choix("Pile", [(p["id"], f"{p['nom']} × {p['nombre']} · {texte(p['case'])}") for p in piles], f)
        self._bouton(l, "Ranger une pile", lambda: choisir_pile(lambda k: self.ordre("ranger", pile=k)))
        self._bouton(l, "Déplacer une pile sur le plan", lambda: choisir_pile(self.preparer_pile))
        self._arbre(l, o, "Inventaire et dangers")

    def preparer_pile(self, k):
        self.pile = k
        self.alerte.setText("Cliquez la destination de la pile sur le plan.")

    def _acceleration(self, l, a, f):
        if not a:
            return
        self._label(l, f"Accélération : {a.get('g')} g · limite IA {a.get('limite')} g")
        if a.get("prochain"):
            self._arbre(l, a["prochain"], "Conséquences du g suivant")
            self._bouton(l, "Autoriser 1 g de plus", lambda: f(a.get("plus", 0)+1) if self.confirmer("Dépasser la limite de l'IA ?") else None)
        if a.get("plus"):
            self._bouton(l, "Revenir à la limite IA", lambda: f(0))

    def _port(self, l):
        e = self.e
        m = e.get("mission")
        if m:
            self._label(l, m["titre"], True)
            self._label(l, f"{m['ordre']}\n{m['vol']}\n{m['phase']}")
            for v in m.get("suites", []):
                self._bouton(l, f"{v['nom']} — {v.get('refus') or str(v['jours'])+' j'}",
                    lambda v=v: self.ligne("vol "+v["cle"]), not v.get("refus") and not v.get("actuel"))
        else:
            p = e["port"]
            self._label(l, f"{p['attend']['titre']} → {p['attend']['vers']}", True)
            self._label(l, p["attend"]["ordre"])
            self._label(l, texte(p.get("obstacles")) or "Départ possible.")
            self._bouton(l, "Partir", lambda: self.ligne("partir"), not p.get("obstacles"))
            self._cmds(l, [("Réparer", "reparer"), ("Finir travaux", "finir"), ("Renoncer", "renoncer")])
            self._label(l, "Chantier : le dessin n'est pas nécessaire. Une tuile se pose aussi par coordonnées.")
            self._bouton(l, "Poser une tuile", self.poser_tuile)
            self._bouton(l, "Démonter une case", self.demonter_case)
            self._bouton(l, "Aménagements", lambda: self.ligne("amenagements"))
            self._label(l, p.get("recommandation") or "")
            self._label(l, p.get("fragile") or "")
            vols = [("auto","Laisser faire le pilote")] + [(v["cle"],v["texte"]) for v in p["vols"] if not v.get("refus")]
            self._bouton(l, "Choisir le plan de vol", lambda: self.choix("Plan de vol", vols, lambda k: self.ligne("vol "+k)))
            self._arbre(l, p["vols"], "Plans de vol, restrictions et choix actuel")
            for m in p["missions"]:
                self._bouton(l, f"Accepter {m['titre']} · {m['paie']} crédits", lambda m=m: self.ligne(f"accepter {m['n']}"), not p["attend"]["choisie"] and not m["manque"])
                self._label(l, "\n".join(m["savoir"]))
            self._bouton(l, "Renseignement", lambda: self.ligne("renseignement"))
            a = p["amenagements"]
            self._bouton(l, "Installer un aménagement", lambda: self.choix("Aménagement", [(x["id"],f"{x['nom']} · {x['prix']} crédits") for x in a["choix"] if not x["refus"] and x["prix"] <= e["credits"]], lambda k:self.ligne("amenager "+k)))
            self._bouton(l, "Débarquer un aménagement", lambda: self.choix("Aménagement", [(x["id"],x["nom"]) for x in a["bord"]], lambda k:self.ligne("debarrasser "+k)))
            self._arbre(l, a, "Aménagements")
            mun = p["munitions"]
            for x in mun["genres"]:
                self._bouton(l, f"{x['nom'].capitalize()}s : {x['reste']} sur {x['places']} · remplir, {(x['places']-x['reste'])*x['prix']} crédits", lambda k=x["cle"]: self.ligne("munitions "+k), 0 < (x["places"]-x["reste"])*x["prix"] <= e["credits"])
            k = p["conduite"]
            self._label(l, "Si la liaison est coupée : " + k["texte"])
            self._bouton(l, "Conduite des drones", lambda: self.choix("Conduite", [(x["cle"], f"{x['nom']} : {x['texte']}") for x in k["choix"]], lambda v: self.ligne("liaison "+v)))
            self._bouton(l, "Tirer partout" if k["epargner"] else "Éviter les parties vitales", lambda: self.ligne("liaison epargner "+("non" if k["epargner"] else "oui")))
            self._bouton(l, "Autodestruction des missiles perdus", lambda: self.entier("Secondes après l'impact prévu", lambda n: self.ligne(f"liaison delai {n}"), k["delai"], k["bornes"][1], k["bornes"][0]))
            arm = p["armement"]
            self._bouton(l, "Laisser faire l'armurier", lambda: self.agir({"type":"armement","soute":{},"tourelles":[]}))
            self._bouton(l, "Modifier la soute à missiles", lambda: self.choix("Missile", [(x["cle"],x["nom"]) for x in arm["missiles"]], lambda k: self._soute(arm,k)))
            self._bouton(l, "Modifier une tourelle", lambda: self.choix("Tourelle", [(i,f"{i+1} · {k}") for i,k in enumerate(arm["montees"])], lambda i: self.choix("Canon", [(x["cle"],x["nom"]) for x in arm["canons"]], lambda k: self._tourelle(arm,i,k))))
            self._missile(l, arm["table"])
            self._arbre(l, arm, "Armement")
        self._acceleration(l, e.get("elan", {}), lambda g: self.agir({"type":"depasser","g":g}))

    def poser_tuile(self):
        texte, ok = QInputDialog.getText(self, "Poser une tuile", "Tuile, case et matériau. Exemple : cloison 5,5")
        if ok and texte.strip():
            self.ligne("poser " + texte.strip())

    def demonter_case(self):
        texte, ok = QInputDialog.getText(self, "Démonter une case", "Case. Exemple : 5,5")
        if ok and texte.strip():
            self.ligne("retirer " + texte.strip())

    def _missile(self, l, t):
        """La table à dessin des missiles : mêmes demandes que la page."""
        def dessin(faire, **kw):
            self.agir({"type": "missile", "faire": faire, **kw})
        if not t["rayons"]:
            self._label(l, "Dessiner un missile demande la technologie « Missiles à tronçons ».")
            return
        self._bouton(l, "Dessiner un missile", lambda: self.choix("Partir de", [("", "Rien")] + [(m["id"], m["nom"]) for m in t["modeles"]], lambda k: dessin("modele", id=k) if k else dessin("nouveau")))
        if t["dessins"]:
            self._bouton(l, "Reprendre un dessin de missile", lambda: self.choix("Dessin", [(n, n) for n in t["dessins"]], lambda n: dessin("ouvrir", nom=n)))
            self._bouton(l, "Effacer un dessin de missile", lambda: self.choix("Dessin", [(n, n) for n in t["dessins"]], lambda n: dessin("effacer", nom=n)))
        p = t["plan"]
        if not p:
            return
        self._label(l, f"Missile {p['nom']} : " + (", ".join(x["nom"] for x in p["pieces"]) or "aucune pièce"), True)
        b = p["bilan"]
        self._label(l, p["probleme"] or f"{b['prises']} places sur {b['places']}, {b['masse']} kg, {b['acceleration']} g, réserve de {b['reserve']} km/s en {len(b['etages'])} étage{'s' if len(b['etages']) > 1 else ''}, dégâts {b['degats']} × {b['tetes']}, {b['supplement']} crédits de plus que le missile de série.")
        self._bouton(l, "Poser une pièce", lambda: self.choix("Pièce", [(x["id"], f"{n} · {x['nom']} : {x['utile']}") for n, v in t["rayons"].items() for x in v], lambda k: dessin("poser", id=k)))
        if p["pieces"]:
            self._bouton(l, "Retirer une pièce", lambda: self.choix("Pièce", [(x["id"], x["nom"]) for x in p["pieces"]], lambda k: dessin("retirer", id=k)))
        self._rang(l, [("Nommer", self._nommer_missile), ("Garder ce dessin", lambda: dessin("garder")), ("Fermer", lambda: dessin("fermer"))])

    def _nommer_missile(self):
        nom, ok = QInputDialog.getText(self, "Nom du missile", "Nom")
        if ok and nom.strip():
            self.agir({"type": "missile", "faire": "nommer", "nom": nom.strip()[:24]})

    def _soute(self, a, k):
        soute = {x["cle"]: x["nombre"] for x in a["missiles"]}
        self.entier("Nombre à charger", lambda n: self.agir({"type":"armement","soute":{**soute,k:n}}), soute[k], a["total"])

    def _tourelle(self, a, i, k):
        t = list(a["montees"])
        t[i] = k
        self.agir({"type":"armement","tourelles":t})

    def _monde(self, l):
        self._cmds(l, [(x.capitalize(),x) for x in ("monde","nouvelles","flux","carte","habitats","organisations","factions","trafic","personnalites","populations","politiques","depeches","ondes","evenements","recherche")])

    def _ouvrir_repere(self, p, comparer=False):
        self.onglets.setCurrentIndex(self.ONGLETS.index("Rapports"))
        self._demande_piece(service=p["service"], a=p["a"], b=p["b"] if comparer else None)

    def _reperes_commandement(self, l):
        points = self.e.get("reperes_commandement", [])
        self._label(l, "Informations à votre disposition", True)
        if not points:
            self._label(l, "Aucun compte rendu ou constat signalé ici. Cela ne certifie pas l'état du bord.")
        for p in points:
            self._label(l, p["titre"], True)
            self._label(l, p["source"] + " · " + p["date"])
            self._label(l, p["texte"])
            if p.get("divergence"):
                suite = f" ({p['nombre_divergences']} écarts au total)" if p["nombre_divergences"] > 1 else ""
                self._label(l, "Rapprochement de vos pièces : " + p["divergence"] + suite
                            + " — autre pièce : " + p["autre_source"] + ", " + p["autre_date"]
                            + ". La cause n'est pas établie.")
            self._bouton(l, "Lire la pièce — " + p["titre"], lambda p=p: self._ouvrir_repere(p))
            if p["b"] is not None:
                self._bouton(l, "Comparer les pièces — " + p["titre"],
                             lambda p=p: self._ouvrir_repere(p, True))
        self._bouton(l, "Rapports et demandes",
                     lambda: self.onglets.setCurrentIndex(self.ONGLETS.index("Rapports")))

    def _demande_piece(self, **d):
        self.agir({"type": "archives", "capitaine": self.e.get("capitaine"), **d})

    def _rapports(self, l):
        from .lecture_bord import rapport_texte
        cats = self.e.get("archives_categories", {})
        for service, r in self.e.get("rapports_bord", {}).items():
            self._label(l, cats.get(service, service.capitalize()), True)
            self._label(l, rapport_texte(r))
            self._bouton(l, "Convoquer le service", lambda service=service: self.agir({"type":"homme", "action":"rapport", "service":service}))
            self._bouton(l, "Historique — " + cats.get(service, service), lambda service=service: self._demande_piece(service=service))
        v = self.e.get("archives")
        if not v:
            self._bouton(l, "Consulter les pièces reçues", self._demande_piece)
            return
        self._label(l, "Dossier de commandement", True)
        def choisir(**plus):
            self._demande_piece(**({"service": v["service"], "page": v["page"], "a": v["a"], "b": v["b"]} | plus))
        liste = QComboBox()
        liste.setAccessibleName("Dossier à consulter")
        for service, titre in cats.items():
            liste.addItem(titre, service)
        liste.setCurrentIndex(liste.findData(v["service"]))
        liste.activated.connect(lambda i: self._demande_piece(service=liste.itemData(i)))
        l.addWidget(liste)
        self._rang(l, [("Actualiser", choisir), ("Fermer", lambda: self._demande_piece(action="fermer"))])
        statut = "Dossier institutionnel du renseignement." if v["institutionnel"] else "Pièces reçues par ce capitaine."
        self._label(l, f"{statut} {v['total']} pièce(s) · page {v['page']}/{v['pages']}. État du dernier affichage.")
        self._bouton(l, "Plus récentes", lambda: choisir(page=v["page"] - 1), v["page"] > 1)
        self._bouton(l, "Plus anciennes", lambda: choisir(page=v["page"] + 1), v["page"] < v["pages"])
        for p in v["pieces"]:
            self._label(l, f"Pièce {p['id']} · {p['source']} · {p['date']}")
            self._label(l, p["resume"])
            self._bouton(l, f"Lire la pièce {p['id']}", lambda p=p: choisir(a=p["id"], b=None))
            if v["comparer"] and v["a"] is not None and v["a"] != p["id"]:
                self._bouton(l, f"Comparer {v['a']} et {p['id']}", lambda p=p: choisir(b=p["id"]))
        if not v["pieces"]:
            self._label(l, "Aucune pièce reçue dans ce dossier.")
        if v["a"] is not None:
            self._label(l, f"Pièce {v['a']} · {v['selection']['source']} · {v['selection']['date']}" if v["b"] is None
                        else f"Confrontation des pièces {v['a']} et {v['b']}", True)
            self._label(l, "Ces documents ne sont pas un accès à la vérité du monde.")
            for texte in v["contenu"]:
                self._label(l, texte)
            if v["joindre"]:
                self._bouton(l, "Demander un nouveau compte rendu à " + v["selection"]["source"], lambda: choisir(action="joindre"))
            if v.get("message"):
                self._label(l, v["message"])

    def _carte(self, l):
        c=self.e.get("carte",{})
        self._label(l,"Carte du système · "+c.get("date",""),True)
        self._label(l,"Cliquez un astre, un port ou un vaisseau. Molette : zoom ; glisser : déplacement.")
        objets=objets_carte(self.e)
        choix=next((x for x in objets if x[0]==self.toile.carte_selection),None)
        b=c.get("bord",{})
        if choix:
            cle,genre,nom,o=choix
            self._label(l,nom,True)
            self._bouton(l,"Centrer sur "+nom,lambda:self.toile.centrer_carte(cle))
            if genre!="bord" and b:
                self._label(l,"Distance : "+distance_ua(math.hypot(o["x"]-b["x"],o["y"]-b["y"])))
            fiches={"astre":("genre","region","orbite","gisements","sonde"),
                    "port":("corps","ferme"),"habitat":("nature","population","nom_proprio","corps"),
                    "navire":("nom_genre","nom_proprio","de","vers","charge","vitesse","arrivee","vu","fiabilite","delai","douteux"),
                    "bord":("port","de","vers","vitesse","arrivee","portee")}
            if genre=="navire" and o.get("douteux"):
                self._label(l,"Nos capteurs ne confirment pas ce qu'il annonce.")
            self._arbre(l,{k:o[k] for k in fiches[genre] if k in o and o[k] is not None},"Informations connues")
        else:
            self._label(l,"Aucun contact sélectionné.")
        champ=QLineEdit(self.carte_filtre)
        champ.setPlaceholderText("Chercher un astre, un port, un vaisseau…")
        l.addWidget(champ)
        liste=QTreeWidget()
        liste.setHeaderLabels(["Nom","Genre","Distance"])
        liste.setColumnWidth(0,165)
        liste.setMinimumHeight(210)
        l.addWidget(liste)
        def remplir(f):
            self.carte_filtre=f
            liste.clear()
            filtre=normaliser(f.strip())
            resultats=[]
            for cle,genre,nom,o in objets:
                if (filtre and filtre not in normaliser(nom)) or (not filtre and genre!="navire"):
                    continue
                d=math.hypot(o["x"]-b.get("x",0),o["y"]-b.get("y",0))
                resultats.append((d,cle,nom,o.get("nom_genre") or o.get("genre") or o.get("nature") or genre))
            for d,cle,nom,genre in sorted(resultats)[:60]:
                item=QTreeWidgetItem(liste,[nom,genre,distance_ua(d)])
                item.setData(0,Qt.ItemDataRole.UserRole,cle)
                if cle==self.toile.carte_selection:
                    liste.setCurrentItem(item)
        champ.textChanged.connect(remplir)
        liste.itemClicked.connect(lambda item,col:self.selection_carte(item.data(0,Qt.ItemDataRole.UserRole),True))
        remplir(self.carte_filtre)
        self._bouton(l,"Notre vaisseau",lambda:self.selection_carte("bord",True))

    def _atelier(self, l):
        a = self.e.get("atelier", {})
        self._label(l, f"Atelier des drones · {a.get('places', 0)} places", True)
        for c in a.get("chassis", []):
            self._bouton(l, c["nom"], lambda c=c: self.atelier("nouveau", chassis=c["id"], nom="Drone"))
        for m in a.get("modeles", []):
            self._bouton(l, m["nom"], lambda m=m: self.atelier("modele", id=m["id"]))
        self._bouton(l, "Ouvrir un plan", lambda: self.choix("Plan", [(k,k) for k in a.get("plans", [])], lambda k:self.atelier("ouvrir",nom=k)))
        self._bouton(l, "Effacer un plan", lambda: self.choix("Plan", [(k,k) for k in a.get("plans", [])], lambda k:self.atelier("effacer",nom=k) if self.confirmer("Effacer ce plan ?") else None))
        p = a.get("plan")
        if p:
            self._label(l, p["nom"], True)
            self._rang(l, [("Enregistrer", lambda: self.atelier("enregistrer")), ("Renommer", self.renommer)])
            pieces = [(c["id"], c["nom"]) for cs in a.get("pieces", {}).values() for c in cs]
            self._bouton(l, "Choisir une pièce à poser", lambda: self.choix("Pièce", pieces, self.preparer_piece))
            self._label(l, "Pièce en main : " + texte(self.piece))
            self._bouton(l, "Construire", lambda: self.atelier("construire"), p.get("constructible") and a.get("a_quai"))
            self._arbre(l, {k:v for k,v in p.items() if k != "tuiles"}, "Plan et bilan")
        for d in a.get("drones", []):
            self._label(l, d["nom"])
            self._rang(l, [("Réparer", lambda d=d: self.atelier("reparer", n=d["n"])),
                           ("Démonter", lambda d=d: self.atelier("demonter", n=d["n"]) if self.confirmer("Démonter ce drone ?") else None)])

    def renommer(self):
        self.regler(0)
        t, ok = QInputDialog.getText(self, "Renommer le drone", "Nom")
        if ok and t.strip():
            self.atelier("nommer", nom=t.strip()[:24])

    def preparer_piece(self, k):
        self.piece = k
        self.afficher(force=True)

    def clic_case(self, x, y):
        self.regler(0)
        self.cellule = (x, y)
        genre = self.toile.genre
        if genre == "atelier":
            p = self.e.get("atelier", {}).get("plan") or {}
            t = next((t for t in p.get("tuiles", []) if t["x"]==x and t["y"]==y and t["couche"]=="equipement"), None)
            if t:
                options = [("retirer","Retirer")]
                a = self.e["atelier"]
                piece = next((q for q in p.get("pieces", []) if [x,y] in q.get("cases", []) or (x,y) in q.get("cases", [])), None)
                if piece:
                    if p.get("types", {}).get(piece["id"]) == "arme" or piece.get("emports"):
                        options.append(("regler","Conduite de tir"))
                    if a.get("munitions"):
                        options.append(("accrocher","Accrocher une munition"))
                    if piece.get("emports"):
                        options.append(("decrocher","Décrocher la dernière munition"))
                def action(k):
                    if k == "regler":
                        self.choix("Conduite de tir", [(c["n"],c["nom"]) for c in p.get("conduites", [])], lambda n:self.atelier(k,x=x,y=y,conduite=n))
                    elif k == "accrocher":
                        self.choix("Munition", [(m["id"],m["nom"]) for m in a["munitions"]], lambda n:self.atelier(k,x=x,y=y,id=n))
                    else:
                        self.atelier(k,x=x,y=y)
                self.choix(t["nom"], options, action)
            elif self.piece:
                self.choix("Orientation", [(False,"Longitudinale"),(True,"Transversale")], lambda k:self.atelier("poser",id=self.piece,x=x,y=y,couche=k))
            return
        tiles = [t for t in self.e.get("plan", {}).get("tuiles", []) if (t["x"],t["y"],t.get("z") or 0)==(x,y,self.toile.etage or 0)]
        case = self._case(x,y)
        if genre == "scene":
            self.cible_scene = next((t.get("compartiment") for t in tiles if t.get("compartiment") is not None), None)
            self.afficher(force=True)
            return
        if self.pile is not None:
            k, self.pile = self.pile, None
            self.ordre("ranger", pile=k, case=case)
            return
        if not tiles:
            return
        options = []
        for g in self.e["gens"]:
            if g.get("case") and list(g["case"])==case:
                options.append((("voir",g["nom"]),f"Voir {g['nom']}"))
        if any(t.get("franchissable") for t in tiles):
            options.extend([(("aller",False),f"{self.choisi} : aller ici"),(("aller",True),"Y aller ensuite")])
        if any(t.get("etat",1000)<600 for t in tiles):
            options.extend([(("reparer",False),"Réparer"),(("reparer",True),"Réparer ensuite")])
        if self.e["objets"].get("feux"):
            options.extend([(("eteindre",False),"Combattre le feu"),(("purger",False),"Vider la pièce de son air")])
        def envoyer(a):
            k, v = a
            if k=="voir":
                self.ouvrir_dossier(v)
            elif k=="purger":
                if self.confirmer("Vider ce compartiment de son air ?"):
                    self.homme("purger", case=case)
            elif k=="eteindre":
                self.ordre(k)
            else:
                self.ordre(k, case=case, ensuite=v)
        self.choix(texte(tiles[-1].get("nom")),options,envoyer)

    def _scene(self, l):
        s = self.e["scene"]
        genre = s["genre"]
        self._label(l, s["titre"], True)
        if genre == "pourparlers":
            self._cmds(l, [(x.capitalize(),x) for x in ("promettre","prouver","menacer","rompre")])
            self._bouton(l,"Choisir le porte-parole",lambda:self.choix("Voix",[(v,v) for v in s["voix"]],lambda v:self.ligne("voix "+v)))
        elif genre == "approche":
            self._cmds(l, [(x.capitalize(),x) for x in ("avancer","tirer","amarrer","tourner nord","tourner est","tourner sud","tourner ouest","renoncer")])
            if s.get("hacker"):
                self._cmds(l,[("Brouiller","brouiller"),("Pirater","pirater")])
            if s.get("drones"):
                self._cmds(l,[(x,"drones "+x) for x in ("eclairer","frapper","escorter")])
        else:
            if s.get("question"):
                q=s["question"]
                self._label(l,q["texte"])
                for i,t in enumerate(q["reponses"],1):
                    self._bouton(l,t,lambda i=i:self.ligne(f"repondre {i}"))
            lieu=next((x for x in s["lieux"] if x["cle"]==self.cible_scene),None)
            self._label(l,"Lieu visé : "+(lieu["nom"] if lieu else "aucun"))
            self._bouton(l,"Viser un lieu",lambda:self.choix("Lieu",[(x["cle"],x["nom"]) for x in s["lieux"]],self.viser))
            if lieu:
                self._cmds(l,[(x,f"{x} {lieu['numero']}") for x in s["central"]])
            for g in s["groupes"]:
                self._label(l,f"Groupe {g['id']} · {g['chef']} · {g['ordre']}")
                for k,t in s["ordres"].items():
                    self._bouton(l,t,lambda k=k,g=g:self.ligne(f"{g['id']} {k}"+(f" {lieu['numero']}" if k in ("tenir","porter") and lieu else "")),k not in ("tenir","porter") or lieu is not None)
                self._cmds(l,[(k,f"{g['id']} {k}") for k in s["consignes"]]+[("Diviser",f"diviser {g['id']}"),("Réunir",f"reunir {g['id']}")])
            self._cmds(l,[("Fin de minute","fin"),("Cesser le combat","rendre")])
        self._arbre(l,s,"Rapports de la scène")

    def viser(self, cle):
        self.cible_scene=cle
        self.afficher(force=True)

    def _bataille(self, l):
        b, c = self.e["bataille"], self.e["choix"]
        if b.get("fin"):
            self._label(l,b["fin"],True)
            self._label(l,texte(b.get("retour")))
            self._label(l,"Le temps peut continuer sans clôture ; les drones restent à récupérer.")
            if b["fin"] == "perdu" and b["drones"]["nombre"]:
                self._bouton(l,"Abandonner les appareils non récupérés",lambda:self.combat("quitter") if QMessageBox.question(self,"Abandon","Confirmer l’abandon des appareils ?")==QMessageBox.StandardButton.Yes else None)
            return
        self._label(l,"Propositions des officiers",True)
        for p in b["propositions"]:
            self._label(l,f"{p['qui']} : {p['texte']}\n{p['raison']}")
            self._rang(l,[("Valider",lambda p=p:self.combat("valider",id=p["id"])),("Refuser",lambda p=p:self.combat("refuser",id=p["id"]))])
        def select(pup, champ, opts, convert=lambda x:x):
            return lambda:self.choix(champ,[(k,texte(v.get("nom",k) if isinstance(v,dict) else v)) for k,v in opts.items()],lambda k:self.forcer(pup,**{champ:convert(k)}))
        vifs=[a for a in b["adverses"] if not a["fin"]]
        def cible(suite,bord=True):
            return lambda:self.choix("Cible",([(None,"cible du bord")] if bord else [])+[(a["id"],a["nom"]) for a in vifs],suite)
        if len(b["adverses"])>1:
            self._label(l,"Contacts",True)
            for a in b["adverses"]:
                self._label(l,f"{a['nom']} · {a['distance']} km · {'hors du combat' if a['fin'] else a['etat']}"+(" · cible du bord" if a["vise"] and not a["fin"] else ""))
        if len(vifs)>1:
            self._bouton(l,"Désigner la cible du bord",cible(lambda k:self.forcer("tir",viser=k),False))
            self._bouton(l,"Manœuvrer par rapport à",cible(lambda k:self.forcer("manoeuvre",**({"de":k} if k else {"mode":b["nous"]["cap"]["mode"]}))))
            self._bouton(l,"Cible d'une monture",lambda:self.choix("Monture",[(m["id"],m["nom"]) for m in b["montures"]],lambda i:cible(lambda k:self.forcer("tir",monture=i,contre=k))()))
            for s in b["salves"]:
                if s["camp"]=="nous" and s["guidee"]:
                    self._bouton(l,f"Salve {s['id']} vers {s['contre']}, réorienter",cible(lambda k,s=s:self.forcer("tir",salve=s["id"],contre=k),False))
        self._label(l,"Pupitres",True)
        for p in b["pupitres"]:
            self._label(l,f"{p['nom']} · {p['qui']} · {p['mode']}")
            self._rang(l,[("Consigne",lambda p=p:self.choix("Consigne",[(k,texte(v.get("nom",k) if isinstance(v,dict) else v)) for k,v in c["modes"].items() if k!="ia" or p["ia"]],lambda k:self.combat("confier",pupitre=p["cle"],mode=k))),
                          ("Affecter",lambda p=p:self.choix("Officier",[(g["uid"],g["nom"]) for g in b["gens"] if g["valide"]],lambda k:self.combat("affecter",pupitre=p["cle"],uid=k)))])
        self._label(l,"Manœuvre et tir",True)
        self._bouton(l,"Route",lambda:self.choix("Route",[(k,v["nom"]) for k,v in c["caps"].items()],lambda k:self.forcer("manoeuvre",mode=k,poussee=0 if k=="balistique" else b["nous"]["cap"]["poussee"] or 100)))
        self._bouton(l,"Cap en degrés",lambda:self.entier("Cap",lambda n:self.forcer("manoeuvre",mode="cap",angle=n,poussee=b["nous"]["cap"]["poussee"] or 100),maximum=359))
        self._bouton(l,"Poussée",lambda:self.entier("Poussée %",lambda n:self.forcer("manoeuvre",poussee=n),b["nous"]["cap"]["poussee"],120))
        self._bouton(l,"Posture",select("manoeuvre","posture",c["postures"]))
        self._bouton(l,"Flanc",select("manoeuvre","flanc",c["modules"]))
        self._bouton(l,"Tirer une salve",lambda:self.choix("Missile",[(m["cle"],m["nom"]) for m in b["soute"] if m["nombre"]],lambda k:self.tirer(b,c,k)))
        self._bouton(l,"Allumer les salves à froid",lambda:self.forcer("tir",allumer=True))
        for s in b["salves"]:
            if s["camp"]=="nous" and s["froid"]:
                self._rang(l,[(f"Allumer {s['id']}",lambda s=s:self.forcer("tir",salve=s["id"]))]+[(f"L'écarter à {x}",lambda s=s,x=x:self.forcer("tir",salve=s["id"],ecarter=x)) for x in ("gauche","droite") if s["gaz"]])
        self._bouton(l,"Emploi d'une monture",lambda:self.choix("Monture",[(m["id"],m["nom"]) for m in b["montures"]],lambda k:self.choix("Emploi",[(i,texte(v.get("nom",i) if isinstance(v,dict) else v)) for i,v in c["emplois"].items()],lambda i:self.forcer("tir",monture=k,emploi=i))))
        self._label(l,"Défense et machines",True)
        self._bouton(l,"Contre-missiles par écho",lambda:self.entier("Nombre",lambda n:self.forcer("defense",par_missile=n),1,3,1))
        self._bouton(l,"Distance d'engagement",select("defense","engage",{8000:"8 000 km",5000:"5 000 km",2500:"2 500 km"}))
        self._bouton(l,"Larguer des leurres",select("defense","leurres",c["leurres"]))
        self._bouton(l,"Radiateurs",select("machines","radiateurs",b["regards"]["radiateurs"]))
        self._bouton(l,"Réparer",select("machines","reparer",{"rien":"rien",**c["modules"]},lambda k:None if k=="rien" else k))
        self._bouton(l,"Faire silence",lambda:self.forcer("machines",silence=True))
        self._bouton(l,"Bouclier",lambda:self.forcer("machines",bouclier=not b["machines"].get("bouclier")),b["machines"].get("a_bouclier"))
        self._bouton(l,"Capteurs actifs / passifs",lambda:self.forcer("electronique",actif=not b["electronique"]["actif"]))
        v=b["capteurs"]
        self._label(l,f"Solution de tir {v['solution']//10} % · {v['kw']} kW"+(f" · batterie {v['batterie']} %" if v["secours"] else ""))
        for x in v["appareils"]:
            self._label(l,f"{x['nom']} · {'allumé' if x['marche'] else 'éteint'} · {x['portee']} km · lu par {x['lecteur'] or 'personne'}")
            self._rang(l,[("Éteindre" if x["marche"] else "Allumer",lambda x=x:self.forcer("electronique",capteur=x["id"],marche=not x["marche"])),
                          ("Qui le lit",lambda x=x:self.choix("Lecteur",[(None,"personne")]+([("ia","l'IA")] if b["ia"]["competence"] and not b["ia"]["muette"] else [])+[(g["uid"],g["nom"]) for g in b["gens"] if g["valide"]],lambda k:self.forcer("electronique",capteur=x["id"],servant=k)))])
        self._bouton(l,"Suivi des armes",select("tir","suivi",v["suivis"]))
        self._bouton(l,"Brouillage",lambda:self.choix("Brouillage",[("non","coupé")]+[(k,x["nom"]) for k,x in v["brouillages"].items()],lambda k:self.forcer("electronique",brouiller=False) if k=="non" else self.forcer("electronique",brouiller=True,brouillage=k)))
        self._bouton(l,"Piratage",select("electronique","piratage",c["piratages"]),b["electronique"]["possible"])
        self._liaisons(l,b,cible)
        flotte=b.get("drones",{});groupes,liste=flotte.get("groupes",[]),flotte.get("liste",[])
        for g in groupes:
            self._label(l,f"Drones, groupe {g['nom']} : {g['nombre']} · {c['drones'][g['mission']]} · "+(f"à {g['loin']} km" if g["dehors"] else "au hangar")+(f" · réserve {g['reserve']} km/s" if "reserve" in g else ""))
            self._bouton(l,f"Mission du groupe {g['nom']}",select("drones","drones",c["drones"],lambda k,g=g:{g["nom"]:k}))
            if len(vifs)>1:
                self._bouton(l,f"Cible du groupe {g['nom']}",cible(lambda k,g=g:self.forcer("drones",viser={g["nom"]:k})))
            if not liste and len(groupes)>1:
                self._bouton(l,f"Nombre de drones du groupe {g['nom']}",lambda g=g:self.entier("Nombre",lambda n:self.forcer("drones",repartir={g["nom"]:n}),g["nombre"],flotte["nombre"]))
        libre=next((n for n in c["groupes"] if n not in [g["nom"] for g in groupes]),None)
        if libre and not liste and flotte.get("nombre",0)>1:
            self._bouton(l,"Séparer un groupe de drones",lambda:self.entier("Nombre",lambda n:self.forcer("drones",repartir={libre:n}),flotte["nombre"]//2,flotte["nombre"]-1,1))
        for d in liste:
            if len(liste)>1:
                self._bouton(l,f"{d['nom']} : groupe {d['groupe']}, changer",lambda d=d:self.choix("Groupe",[(n,n) for n in [g["nom"] for g in groupes]+([libre] if libre else [])],lambda n:self.forcer("drones",repartir={n:[d["n"]]})))
            if d.get("lance") or d.get("bride"):
                self._bouton(l, f"{d['nom']} : {'rétablir la limite' if d.get('lance') else 'forcer au-delà'}",
                    lambda d=d:self.combat("lancer",n=d["n"],oui=not d.get("lance")) if self.confirmer("Modifier la limite du drone ?") else None)
        self._acceleration(l,b.get("pesee",{}),lambda g:self.combat("autoriser",g=g))
        self._rang(l,[("Négocier",lambda:self.combat("appeler")),("Se rendre",lambda:self.combat("rendre") if self.confirmer("Confirmer la reddition ?") else None)])
        self._arbre(l,{k:v for k,v in b.items() if k!="journal"},"Situation tactique connue")

    def _liaisons(self,l,b,cible):
        """Se parler, demander qui est qui, donner ses consignes à l'escorte."""
        w=b["ondes"]
        def dire(**o):
            return lambda:self.forcer("electronique",**o)
        if w["entendu"]:
            self._label(l,f"Nous émettons : on nous entend jusqu'à {w['entendu']} km environ.")
        if w["feint"]:
            self._bouton(l,"Couper le faux répondeur" if w["masque"] else "Se faire passer pour un marchand",dire(masque=not w["masque"]))
        self._label(l,"Liaisons, et qui est qui",True)
        a=w["appareils"][w["onde"]]
        self._label(l,f"{a['nom']} : porte à {a['portee']} km, s'entend à {a['entendu']} km · {w['chiffres'][w['chiffre']]['nom']}")
        self._rang(l,[("Appareil",lambda:self.choix("Appareil",[(k,x["nom"]) for k,x in w["appareils"].items()],lambda k:self.forcer("electronique",onde=k))),
                      ("Chiffre",lambda:self.choix("Chiffre",[(k,x["nom"]) for k,x in w["chiffres"].items()],lambda k:self.forcer("electronique",chiffre=k))),
                      ("Fermer la liaison" if w["liee"] else "Ouvrir la liaison",dire(liee=not w["liee"]))])
        if any(x["avis"] in ("ami","presume_ami") for x in b["adverses"]):
            self._rang(l,[("Consigne à l'escorte",lambda:self.choix("Consigne",[(k,x["nom"]) for k,x in w["consignes"].items()],lambda k:self.forcer("electronique",consigne=k))),
                          ("But de l'escorte",cible(lambda k:self.forcer("electronique",appui=k)))])
        for x in b["adverses"]:
            self._label(l,f"{x['nom']} : {x['avis_nom']}, {x['source']}")
            if not x["fin"] and not x["relie"] and x["id"] not in w["attend"]:
                self._bouton(l,f"Demander à {x['id']} qui il est",dire(interroger=x["id"]))

    def tirer(self,b,c,k):
        maxi=min(next(m["nombre"] for m in b["soute"] if m["cle"]==k),sum(not x for x in b["tubes"]))
        if maxi:
            self.entier("Nombre de missiles",lambda n:self.choix("Régime",[(k,v["nom"]) for k,v in c["regimes"].items()],lambda r:self.forcer("tir",charge={k:n},regime=r)),1,maxi,1)


def main(argv=None):
    """Client Qt 2D de la même carrière que `--jouer`. `--desktop` ouvre la vue 3D."""
    p = argparse.ArgumentParser(description="Le Vaisseau — client graphique natif")
    p.add_argument("fichier", nargs="?", help="partie JSON à reprendre")
    p.add_argument("--graine", default="parole", help="la partie que l'on commence ; sans elle : parole")
    o = p.parse_args(argv)
    app = QApplication.instance() or QApplication([sys.argv[0]])
    app.setApplicationName("Le Vaisseau")
    app.setStyle("Fusion")
    f = Fenetre(o.fichier, o.graine)
    f.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
