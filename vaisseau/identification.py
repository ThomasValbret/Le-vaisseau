"""Ami, ennemi, neutre ? Ce que le bord croit de chaque contact, d'où il le tient, et ce que cela vaut.

Sans escorte ni passant, la question ne se pose pas : celui d'en face est celui d'en face. Dès qu'un autre vaisseau peut se
trouver là, chaque contact n'est qu'une lettre. On l'apprend de quatre façons : ce qu'il fait, ce qu'il répond (liaisons.py), une
liaison ouverte avec lui, ou sa coque étudiée longtemps sans rien lui dire. Toutes n'ont pas le même poids, et deux peuvent mentir.
"""

from .batiments import EUX, NEUTRE, NOUS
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
        """Sait-on quel genre de vaisseau c'est ?"""
        return not self.mele or a.avis in ("ami", "hostile", "neutre") or a.dossier >= ECHELLE

    def cibles(self):
        """Ceux sur qui un officier tire de lui-même : les hostiles, et ceux qu'il croit tels. Le capitaine, lui, vise qui il veut."""
        return self.vifs if not self.mele else [a for a in self.presents if a.apercu and a.avis in HOSTILES]

    def inquietants(self):
        """Ceux dont il faut se garder : tout ce qui n'est pas un ami ou un neutre."""
        if not self.mele:
            return self.vifs
        ici = [a for a in self.presents if a.apercu]
        return [a for a in ici if a.avis not in (*AMIS, "neutre")] or ici or self.vifs

    def _tirable(self, a, choisi=False):
        """Un officier peut-il tirer dessus ? choisi : le capitaine a désigné lui-même ce but."""
        return not self.mele or not a.fin and a.avis != "ami" and (a.avis in HOSTILES or choisi or self.vise_a_la_main and a is self.vise)

    def _juger_avis(self, a, avis, confiance, source):
        """Un avis de plus. Il remplace le précédent s'il est mieux fondé."""
        if not self.mele or a.avis == avis and a.confiance >= confiance or a.avis != "inconnu" and confiance < a.confiance:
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
        if not self.mele or a.dossier >= ECHELLE:
            return
        a.dossier += ETUDE + a.solution // 20 + self.ondes["analyse"]
        if a.dossier < ECHELLE:
            return
        with self._sur(a):
            erreur = self._reussit(max(20, DOUTE - self.ondes["analyse"]), "se tromper de coque")
        camp = a.camp if not erreur else {NOUS: EUX, EUX: NOUS, NEUTRE: EUX}[a.camp]
        self._juger_avis(a, {NOUS: "presume_ami", EUX: "presume_hostile", NEUTRE: "neutre"}[camp], ETUDIE, "d'après sa coque et sa chaleur")

    def _voir_tirer(self, a, s):
        """Une salve part de ce vaisseau : la flamme se voit de partout, et dit déjà beaucoup."""
        a.ouvert_le_feu = True
        if not self.mele:
            return
        self.feu_ouvert, a.apercu = True, True
        for m in self.presents:
            if a in m.pistes:
                m.pistes[a].revoir(a, self.t)
        if a.camp == EUX:
            but = s.but if hasattr(s.but, "avis") else None
            if not but or but.avis in AMIS:
                self._juger_avis(a, "hostile", ECHELLE, f"il a tiré sur {'nous' if not s.but else but.id if but else 'le convoi'}")
        elif s.adv.avis in HOSTILES:
            self._juger_avis(a, "presume_ami", 600, f"il tire sur {s.adv.id}, qui nous veut du mal")

    def _vue_avis(self, a):
        return {"avis": a.avis, "avis_nom": AVIS[a.avis], "confiance": a.confiance, "source": a.source, "relie": self.mele and a in self.relies, "etude": min(100, a.dossier // 10)}
