"""Ami, ennemi, neutre ? Ce que le bord croit de chaque contact, d'où il le tient, et ce que cela vaut.

Chaque contact commence avec ce que l'on savait de lui avant : celui qu'une mission nous a annoncé a un nom, l'escorte partie
avec nous aussi, un écho qui a coupé notre route n'est qu'une lettre. Le reste s'apprend de quatre façons : ce qu'il fait, ce qu'il répond (liaisons.py), une
liaison ouverte avec lui, ou sa coque étudiée longtemps sans rien lui dire. Toutes n'ont pas le même poids, et deux peuvent mentir.
"""

from .batiments import EUX, NEUTRE, NOUS, OFFENSES
from .moteur import ECHELLE

AVIS = {
    "inconnu": "camp inconnu", "presume_ami": "sans doute un ami", "ami": "ami", "neutre": "neutre", "presume_hostile": "sans doute hostile", "hostile": "hostile",
}
# Ce que montrent les cartes de bureau ; la page a les siennes, dans jeu.js.
CAMPS = {"inconnu": "#e3c1ff", "presume_ami": "#7fd68c", "ami": "#7fd68c", "neutre": "#c9b98a", "presume_hostile": "#ff8566", "hostile": "#ff8566"}
HOSTILES, AMIS = ("hostile", "presume_hostile"), ("ami", "presume_ami")
ETUDE = 25               # ce que chaque regard apprend d'une coque, sur 1000 ; une bonne solution et un fichier vont bien plus vite
DOUTE = 120              # chance, sur 1000, que l'étude d'une coque se trompe de camp ; un fichier la réduit
ETUDIE = 650             # ce que vaut cette étude


class Identification:
    """La part de Bataille qui se demande à qui elle a affaire."""

    def _reconnu(self, a):
        """Sait-on quel vaisseau c'est ? Le voir tirer dit de quel côté il est, pas comment il s'appelle."""
        return a.avis in ("ami", "neutre") or a.dossier >= ECHELLE

    def cibles(self):
        """Ceux sur qui un officier tire de lui-même : les hostiles, et ceux qu'il croit tels. Le capitaine, lui, vise qui il veut."""
        return [a for a in self.presents if a.apercu and a.avis in HOSTILES]

    def inquietants(self):
        """Ceux dont il faut se garder : tout ce qui n'est pas un ami ou un neutre."""
        ici = [a for a in self.presents if a.apercu]
        return [a for a in ici if a.avis not in (*AMIS, "neutre")] or ici or self.vifs

    def _tirable(self, a, choisi=False):
        """Un officier peut-il tirer dessus ? choisi : le capitaine a ordonné lui-même ce tir. Contre un ami, il faut au moins cela."""
        return not a.fin and (a.avis in HOSTILES or choisi or self.vise_a_la_main and a is self.vise and a.avis != "ami")

    def _juger_avis(self, a, avis, confiance, source):
        """Un avis de plus. Il remplace le précédent s'il est mieux fondé."""
        if a.avis == avis and a.confiance >= confiance or a.avis != "inconnu" and confiance < a.confiance:
            return
        change, avant = a.avis != avis, self._avec("Le", a)
        trahi = a.avis in (*AMIS, "neutre") and avis in HOSTILES
        a.avis, a.confiance, a.source = avis, confiance, source
        if not change:
            return
        self._noter(f"{avant} : {AVIS[avis]}, {source}." + (" Il nous avait menti." if trahi and avis == "hostile" else ""))
        if avis in AMIS or avis == "neutre":
            self._cesser_sur(a)
        if avis in HOSTILES and self.vise.avis not in HOSTILES and not self.vise_a_la_main:
            self._designer(a)

    def _cesser_sur(self, a):
        """On vient d'apprendre que ce n'est pas un ennemi : ce qui court vers lui se détruit, si quelqu'un le guide encore."""
        for x in self.montures:
            if x.get("contre") is a or a is self.vise and x.get("contre") is None and x["emploi"] == "attaque":
                x["contre"], x["emploi"] = None, "cesse"
        for g in getattr(self, "groupes", ()):
            if g.contre is a:
                g.contre = None
        for s in [s for s in self.salves if s.camp == "nous" and not s.tireur and s.adv is a]:
            with self._sur(a):
                guidee = self._tenue(s)
            if guidee:
                self.salves.remove(s)
                self._noter(f"Salve {s.id} : ordre de destruction, elle allait vers {a.id}.")
            else:
                self._noter(f"Salve {s.id} : elle va vers {a.id}, et ne nous entend plus.")
        if a is self.vise:
            self.vise_a_la_main = False
            autres = [x for x in self.inquietants() if x is not a]
            if autres:
                self._designer(min(autres, key=self._urgence))

    def _decouvrir(self, a):
        if a.apercu:
            return
        a.apercu = True
        loin = f"{self.nous.distance(a.eux):,.0f}".replace(",", " ")
        self._noter(f"Nouveau contact, {a.id}, à {loin} km : {AVIS[a.avis]}.")

    def _etudier(self, a):
        """Un regard de plus sur sa coque : sa chaleur, sa façon de pousser, l'accent de ses radars. Il n'en sait rien."""
        if a.dossier >= ECHELLE:
            return
        deja = self._reconnu(a)
        a.dossier += ETUDE + a.solution // 20 + self.ondes["analyse"]
        if a.dossier < ECHELLE:
            return
        if not deja:
            self._noter(f"Contact {a.id} : nos officiers ont reconnu sa coque. {self._avec('Le', a)}, {a.lui['texte']}.")
        with self._sur(a):
            erreur = self._reussit(max(20, DOUTE - self.ondes["analyse"]), "se tromper de coque")
        camp = a.camp if not erreur else {NOUS: EUX, NEUTRE: EUX}.get(a.camp, NOUS)
        self._juger_avis(a, {NOUS: "presume_ami", NEUTRE: "neutre"}.get(camp, "presume_hostile"), ETUDIE, "d'après sa coque et sa chaleur")

    def _voir_tirer(self, a, s):
        """Une salve part de ce vaisseau : la flamme se voit de partout, et dit déjà beaucoup."""
        a.ouvert_le_feu = self.feu_ouvert = a.apercu = True
        for m in self.presents:
            if a in m.pistes:
                m.pistes[a].revoir(a, self.instant)
        if a.contre_nous:
            if s.but.avis in AMIS:
                self._juger_avis(a, "hostile", ECHELLE, f"il a tiré sur {s.but.id}")
        elif s.adv.avis in HOSTILES:
            self._juger_avis(a, "presume_ami", 600, f"il tire sur {s.adv.id}, qui nous veut du mal")

    # --- Tirer sur un ami -------------------------------------------------------------------------------------
    @staticmethod
    def _sciemment(a):
        """Tirer maintenant sur lui, est-ce tirer sur quelqu'un que l'on sait ne pas être un ennemi ?"""
        return not a.contre_nous and a.avis in (*AMIS, "neutre")

    def _offenser(self, a):
        """Nous avons tiré sur lui en sachant qui il était. S'il a de quoi répondre, il répond ; les siens aussi, s'il était des nôtres."""
        if a.contre_nous or a in self.offenses:
            return
        self.offenses.append(a)
        siens = [x for x in self.presents if x.camp == a.camp and x not in self.convoi and x.arme] if a.camp == NOUS else [a] if a.arme and not a.fin else []
        self._noter(f"{self._avec('Le', a)} : « Vous nous tirez dessus ! »")
        for x in siens:
            x.camp, x.consigne, x.appui, x.cap_lui = OFFENSES, "riposte", None, "approche"
            x.bord = x.proie = self.bord
            x.pistes[self.bord] = self._nouvelle_piste(self.bord)
            self.relies = [r for r in self.relies if r is not x]
            self.adversaires.append(x)
            self.vifs.append(x)
        for x in siens:
            self._ouvrir_ses_pistes(x)
            self._juger_avis(x, "hostile", ECHELLE, "nous avons tiré sur lui" if x is a else f"nous avons tiré sur {a.id}")

    def _vue_avis(self, a):
        return {"avis": a.avis, "avis_nom": AVIS[a.avis], "confiance": a.confiance, "source": a.source, "relie": a in self.relies, "etude": min(100, a.dossier // 10)}
