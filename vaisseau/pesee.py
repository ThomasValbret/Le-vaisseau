"""L'accélération pendant un combat : qui faiblit, ce qui s'arrache, et ce que le capitaine accepte de risquer.

Les règles sont dans chantier/acceleration.py. Ici, on tient leur compte pendant une manœuvre, puis on le rend à la carrière.
"""

from chantier import acceleration as AC
from chantier.contenu import TUILES
from chantier.propulsions import G

HEURES = 1          # la limite de l'IA de bord vaut pour une heure de manœuvres
INCONSCIENT = 4     # rang à partir duquel on ne tient plus son poste
PAS = 5             # secondes entre deux relevés


class Pesee:
    def __init__(self, c):
        self.c = c
        self.corps = {p["nom"]: p for p in AC.profils(c)}
        self.avant = dict(c.vie.get("corps_g", {}))
        self.etats = {n: self.avant.get(n, {"u": 0.0, "pire": 0}) for n in self.corps}
        self.limite = AC.limite_ia(c, HEURES)
        self.g, self.stades = 0.0, {}
        self._relever()

    @property
    def plus(self):
        return self.c.vie.get("g_valides", 0)

    @property
    def permise(self):
        """m/s²"""
        return (self.limite + self.plus) * G

    def _relever(self):
        self.stades = {n: AC.stade(p, self.etats[n], self.g) for n, p in self.corps.items()}

    def rang(self, nom):
        return self.stades[nom]["rang"] if nom in self.stades else 0

    def capacite(self, nom):
        """Ce qu'il reste de moyens à cette personne, sur 1000."""
        return self.stades[nom]["capacite"] if nom in self.stades else 1000

    def capitaine_absent(self):
        return self.rang(self.c.capitaine["nom"]) >= INCONSCIENT

    def subir(self, g, secondes):
        """Le bord subit g pendant ce temps. Renvoie [(nom, stade)] de qui vient d'empirer."""
        if g <= 1 and self.g <= 1 and not any(e["u"] for e in self.etats.values()):
            self.g = g
            return []
        anciens, self.g = self.stades, g
        self.etats = {n: AC.subir(p, self.etats[n], g, secondes) for n, p in self.corps.items()}
        self._relever()
        return [(n, s) for n, s in self.stades.items() if s["rang"] > anciens[n]["rang"]]

    def contraindre(self, g, secondes):
        return AC.contraindre(self.c, g, secondes)

    def risque(self, g):
        """Ce que coûterait cette accélération, tenue une heure pour les gens et une minute pour le vaisseau."""
        r = AC.contraindre(self.c, g, 60, essai=True)
        noms = lambda l: list(dict.fromkeys(TUILES[k]["nom"] for _, k in l))
        return {"g": round(g, 1), "gens": [{"nom": n, "tient": round(s, 1)} for n, s in AC.en_danger(self.c, g, HEURES)], "abime": noms(r["abimees"]), "arrache": noms(r["arrachees"]), "rupture": r["rupture"]}

    def valider(self, g):
        """Chaque g de plus demande un accord ; on revient à la limite d'un seul mot."""
        if isinstance(g, bool) or not isinstance(g, int) or not 0 <= g <= AC.MAXIMUM:
            raise ValueError(f"De 0 à {AC.MAXIMUM} g en plus.")
        if g > self.plus + 1:
            raise ValueError("Un g de plus à la fois : chacun demande votre accord.")
        if g != self.plus:
            AC.valider(self.c, g)

    def vue(self, moteur):
        """moteur : m/s² que les moteurs savent donner."""
        prochain = self.limite + self.plus + 1
        return {"g": round(self.g, 2), "limite": round(self.limite, 1), "plus": self.plus, "moteur": round(moteur / G, 2), "maximum": AC.MAXIMUM, "absent": self.capitaine_absent(),
                "prochain": self.risque(prochain) if moteur / G > self.limite + self.plus and self.plus < AC.MAXIMUM else None,
                "gens": [{"nom": n, "rang": s["rang"], "texte": s["texte"]} for n, s in sorted(self.stades.items(), key=lambda x: -x[1]["rang"]) if s["rang"]]}

    def solder(self):
        """Rend à la carrière ce que les corps en gardent. Renvoie les lignes du compte rendu."""
        n = len(self.c.journal)
        AC.consequences(self.c, self.avant, self.etats)
        self.c.vie["corps_g"] = {k: e for k, e in self.etats.items() if e["u"] > 0 and e["pire"] < 7}
        return [t for _, t in self.c.journal[n:]]
