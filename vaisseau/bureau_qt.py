"""La passerelle de carrière dans une fenêtre Qt WebEngine, sans navigateur externe."""
from PySide6.QtCore import QEvent, QThread, Qt, QUrl
from PySide6.QtGui import QColor, QShortcut
from PySide6.QtWebEngineCore import (QWebEnginePage, QWebEngineProfile,
                                     QWebEngineUrlRequestInterceptor)
from PySide6.QtWebEngineWidgets import QWebEngineView
from PySide6.QtWidgets import QApplication, QMessageBox

from .jeu import VERSION_PLAYTEST
from .serveur import creer_serveur


class AccesLocal(QWebEngineUrlRequestInterceptor):
    """Le profil privé de cette fenêtre ne dessert que sa propre session."""

    def __init__(self, origine, parent):
        super().__init__(parent)
        self.origine = origine

    def interceptRequest(self, demande):
        url = demande.requestUrl()
        local = url.scheme() == "http" and url.authority() == self.origine
        if not local and url.scheme() != "data":
            demande.block(True)


class Page(QWebEnginePage):
    def acceptNavigationRequest(self, url, type_, principale):
        return principale and url == self.accueil


class Service(QThread):
    """Le même serveur et le même verrou que dans le navigateur."""

    def __init__(self, serveur):
        super().__init__()
        self.serveur = serveur

    def run(self):
        self.serveur.serve_forever(poll_interval=0.1)


class Passerelle(QWebEngineView):
    def __init__(self, service, profil):
        super().__init__()
        self.service = service
        adresse = QUrl(f"http://127.0.0.1:{service.serveur.server_port}/")
        self.acces = AccesLocal(adresse.authority(), profil)
        profil.setUrlRequestInterceptor(self.acces)
        page = Page(profil, self)
        page.accueil = adresse
        page.setBackgroundColor(QColor("#10191e"))
        self.setPage(page)
        self.setAcceptDrops(False)
        self.setContextMenuPolicy(Qt.ContextMenuPolicy.NoContextMenu)
        self.setWindowTitle(f"Le Vaisseau · {VERSION_PLAYTEST} · Qt")
        self.resize(1366, 800)
        QShortcut("F11", self, self.plein_ecran)
        self.loadFinished.connect(self.verifier_page)
        self.load(adresse)

    def plein_ecran(self):
        if self.isFullScreen():
            self.showMaximized()
        else:
            self.showFullScreen()

    def verifier_page(self, succes):
        self.loadFinished.disconnect(self.verifier_page)
        if not succes and self.service.isRunning():
            QMessageBox.critical(self, "Le Vaisseau", "Impossible de charger la passerelle locale.")
            QApplication.exit(1)

    def closeEvent(self, evenement):
        # Accueil → Quitter a déjà demandé confirmation avant d'arrêter le serveur.
        if self.service.isRunning():
            choix = QMessageBox.StandardButton
            reponse = QMessageBox.question(
                self, "Quitter Le Vaisseau ?",
                "Toute progression non sauvegardée sera perdue. Fermer la fenêtre ?",
                choix.Yes | choix.No, choix.No)
            if reponse != choix.Yes:
                evenement.ignore()
                return
        super().closeEvent(evenement)


def lancer(jeu, port=0):
    app = QApplication.instance() or QApplication(["Le Vaisseau"])
    app.setApplicationName("Le Vaisseau")
    with creer_serveur(port, jeu=jeu) as serveur:
        service = Service(serveur)
        service.finished.connect(app.quit)
        profil = QWebEngineProfile(app)  # sans nom, donc sans cache ni cookies persistants
        fenetre = None
        service.start()
        try:
            fenetre = Passerelle(service, profil)
            fenetre.showMaximized()
            return app.exec()
        finally:
            # Qt exige que la page disparaisse avant son profil.
            if fenetre is not None:
                fenetre.deleteLater()
            profil.deleteLater()
            app.sendPostedEvents(None, QEvent.Type.DeferredDelete)
            serveur.shutdown()
            service.wait()
            # Laisser finir une éventuelle sauvegarde engagée avant la fermeture.
            with jeu.verrou:
                pass
