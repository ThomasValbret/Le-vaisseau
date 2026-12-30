"""Sélection de contre-missiles réels, sans registre ni calendrier tactique.

Les opérateurs choisissent quand tirer ; le monde gère le matériel et le contact.
Le raccord exige des lanceurs tous ancrés, jamais une identité inventée.
"""
from chantier import registre_spatial as RS, interceptions as I


class ContresRegistre:
    def __init__(self, bataille):
        self.b = bataille
        self.c = bataille.carriere.c

    def origine(self, mobile):
        if mobile is self.b.nous:
            return "bord"
        return next((ident for a, ident in self.b.ancrage.acteurs.items() if mobile is a.eux), None)

    def __iter__(self):
        connus = {"bord", *self.b.ancrage.acteurs.values()}
        return (f for f in I.en_vol(self.c) if f["proprietaire"] in connus)

    def __len__(self):
        return sum(1 for _ in self)

    def nombre(self, s, source):
        # Pas d'omniscience sur les tirs d'un autre lanceur.
        ident = self.origine(source)
        return len(I.en_vol(self.c, s.id, ident)) if ident is not None else 0

    def disponible(self, source):
        ident = self.origine(source)
        return I.disponible(self.c, ident) if ident is not None else 0

    def lancer(self, s, camp, nombre, chance, source):
        ident = self.origine(source)
        if ident is None or not hasattr(s, "fiche"):
            raise ValueError("La défense persistante demande un lanceur et une cible du registre.")
        # Le solveur a déjà confirmé une observation de la salve. Il n'expose
        # pas encore de piste instrumentale distincte pour les missiles : cette
        # précision parfaite au lancement reste une limite du modèle existant.
        piste = {"p": list(s.fiche["p"]), "v": list(s.fiche["v"]), "instant": s.fiche["instant"]}
        tri = {1: 0, 2: 400, 3: 1000}[self.b.mesures()["niveau"]] if s.camp == "ennemi" else 400
        sues = self.b.sues if ident == "bord" else ()
        return I.lancer(self.c, ident, s.id, piste, nombre, max(0., min(1000., chance)), tri, sues=sues)

    def intercepter(self, s, avant):
        if avant is not None:
            I.intercepter(self.c, s.fiche, avant)
            from chantier import tirs_directs as TD
            TD.intercepter(self.c, s.fiche, avant)
