"""Un vaisseau en bataille : ami, ennemi ou neutre, c'est le même objet, sous les mêmes lois.

Deux vaisseaux ne portent pas forcément les mêmes armes, les mêmes capteurs, ni les mêmes liaisons : c'est leur gabarit qui le
dit. Leur camp, lui, ne change rien à la physique ; il décide seulement sur qui ils tirent, et il peut changer en route : on
peut tirer sur un ami, et s'en faire un ennemi de plus.

gabarit(x) rend la description complète d'un vaisseau. x : un nom connu, ou un dictionnaire partiel, par exemple celui d'un
vaisseau fabriqué ailleurs. Les champs, et ce qu'ils valent quand on n'en dit rien, sont dans ORDINAIRE.
"""

from math import hypot, sqrt

from .moteur import ECHELLE, OrdreInvalide

NOUS, EUX, NEUTRE = "nous", "eux", "neutre"
OFFENSES = "offenses"                    # ceux sur qui nous avons tiré sciemment : ils sont contre nous, sans être pour autant avec eux
CONTRE_NOUS = (EUX, OFFENSES)
EN_FACE = 8                              # adversaires au plus dans une bataille
LETTRES = "EFGHIJKLMNPQRTUW"             # E tire les salves E1, E2… ; V, D, S et C désignent déjà nos salves, nos drones, nos sosies, nos cargos

ORDINAIRE = {
    "cle": "inconnu", "nom": "vaisseau", "texte": "un vaisseau comme un autre",
    "table": {"defense": 2, "esquive": 1000, "degats": 100, "avance": 0, "rupture": 400, "piratable": 500, "intrusion": 100},
    "fiche": {"masse": 2000, "acc": 2, "missiles": 0, "tubes": 0, "recharge": 320, "contre": 6, "canaux": 1, "rapprochee": 0, "montures": (), "cap": "balistique"},
    "blindage": 650,                     # part des dégâts qui passe, sur 1000
    "yeux": None, "ombres": None,        # objets de détection et de furtivité ; None : ceux que l'étape de la partie donne à un adversaire, voir regards.py
    "ondes": ("poste_radio",),           # appareils de liaison, voir objets/donnees/15_liaisons.txt
    "chiffre": "livre_codes", "perce": 200,   # ce qui protège ses messages ; ce qu'il sait lire de ceux des autres, sur 1000
    "ia": 200,                           # ce que vaut sa machine pour trier les leurres
    "ruse": 0,                           # chance, sur 1000, qu'il réponde par un mensonge quand on lui demande qui il est
    "su": None,                          # ce que le bord savait de lui avant la bataille, une clé de SU ; None : ce que dit D_ORDINAIRE pour son camp
}

# Ce que les adversaires de combat.py ont pour se parler, et pour écouter. blindage et fiche sont dans espace.py.
LIAISONS = {
    "chasseur": {"ondes": ("radio_sautante", "faisceau_hertzien"), "chiffre": "chiffreur_bord", "perce": 350, "ia": 500, "ruse": 250},
    "corsaire": {"ondes": ("poste_radio", "faisceau_hertzien"), "chiffre": "livre_codes", "perce": 450, "ia": 350, "ruse": 600},
    "drones": {"ondes": ("radio_sautante",), "chiffre": "chiffreur_bord", "perce": 300, "ia": 750, "ruse": 150},
    "pirate": {"ondes": ("poste_radio",), "chiffre": "livre_codes", "perce": 200, "ia": 100, "ruse": 500},
    "barrage": {"ondes": ("faisceau_hertzien",), "chiffre": "chiffreur_bord", "perce": 400, "ia": 400, "ruse": 0},
}

GABARITS = {
    # Un petit engin sans équipage, qui suit un meneur : ce que vaut, en vrai, une force de plus dans une mission.
    "suiveur": {"nom": "suiveur", "texte": "un petit engin sans équipage, qui suit son meneur et lui obéit",
                "table": {"defense": 1, "esquive": 850, "degats": 300, "avance": 1, "rupture": 0, "piratable": ECHELLE, "intrusion": 90},
                "fiche": {"masse": 60, "acc": 14, "missiles": 4, "tubes": 1, "recharge": 300, "contre": 4, "canaux": 1, "rapprochee": 0, "montures": ("canon_court",), "cap": "approche"},
                "blindage": 4500, "ondes": ("radio_sautante",), "perce": 50, "ia": 600},      # un coup qui ébrèche un chasseur éventre 60 tonnes
    "escorteur": {"nom": "escorteur", "texte": "habité, bâti pour rester à côté d'un autre et prendre les coups avec lui",
                  "table": {"defense": 3, "esquive": 1000, "degats": 100, "avance": 0, "rupture": 350, "piratable": 300, "intrusion": 100},
                  "fiche": {"masse": 2200, "acc": 4, "missiles": 12, "tubes": 3, "recharge": 320, "contre": 14, "canaux": 2, "rapprochee": 1, "montures": ("canon_rail",), "cap": "place"},
                  "blindage": 650, "yeux": ("veille_froide", "gonio", "radar_veille"), "ombres": (), "ondes": ("poste_radio", "faisceau_hertzien", "fil_laser"),
                  "chiffre": "chiffreur_bord", "perce": 300, "ia": 400},
    "marchand": {"nom": "marchand", "texte": "habité, sans arme : il était là avant vous, et voudrait être ailleurs",
                 "table": {"defense": 0, "esquive": 1000, "degats": 0, "avance": 0, "rupture": 700, "piratable": 500, "intrusion": 0, "cede": "coupe ses moteurs et appelle à l'aide"},
                 "fiche": {"masse": 8000, "acc": 1, "missiles": 0, "tubes": 0, "recharge": 320, "contre": 0, "canaux": 0, "rapprochee": 0, "montures": (), "cap": "balistique"},
                 "blindage": 900, "yeux": ("veille_froide", "radar_veille"), "ombres": (), "ondes": ("poste_radio",), "perce": 0, "ia": 0},
    "cargo": {"nom": "cargo", "texte": "chargé à plein, sans arme : il suit celui qui l'escorte, comme il peut",
              "table": {"defense": 0, "esquive": 1000, "degats": 0, "avance": 0, "rupture": 350, "piratable": 500, "intrusion": 0, "cede": "coupe ses moteurs et reste en arrière"},
              "fiche": {"masse": 8000, "acc": .5, "missiles": 0, "tubes": 0, "recharge": 320, "contre": 0, "canaux": 0, "rapprochee": 0, "montures": (), "cap": "place"},
              "blindage": 4000, "yeux": ("veille_froide", "radar_veille"), "ombres": (), "ondes": ("poste_radio",), "perce": 0, "ia": 0},      # sa charge pend hors de la coque, sans cloison ni doublure : un missile qui touche l'arrête
}


# Ce que l'on peut savoir de quelqu'un avant que le feu s'ouvre : (avis, ce qu'il vaut, d'où on le tient). Il ne dépend jamais de qui d'autre est là.
SU = {
    "hostile": ("hostile", ECHELLE, "annoncé avant le branle-bas"),
    "poursuivant": ("presume_hostile", 640, "il a coupé notre route"),        # un peu moins que l'étude d'une coque, voir identification.ETUDIE
    "reconnu": ("hostile", ECHELLE, "nous le connaissions, et vous avez ordonné le feu"),
    "designe": ("hostile", 990, "vous avez ordonné le feu"),
    "inconnu": ("inconnu", 0, "rien encore"),
    "neutre": ("neutre", ECHELLE, "nous le connaissions"),
    "ami": ("ami", ECHELLE, "parti avec nous"),
}
D_ORDINAIRE = {EUX: "hostile", NOUS: "ami", NEUTRE: "inconnu"}


def s_opposent(a, b):
    """Ces deux vaisseaux se tireraient-ils dessus ?"""
    return a.camp != b.camp and NEUTRE not in (a.camp, b.camp)


def inconnu(x, su="inconnu"):
    """Le même vaisseau, dont le bord ne sait rien d'avance, ou seulement cela."""
    return {**gabarit(x), "su": su}


def connus():
    from .combat import ADVERSAIRES
    return (*ADVERSAIRES, *GABARITS)


def gabarit(x):
    """La description complète d'un vaisseau, d'après son nom ou ce que l'on en sait déjà."""
    if isinstance(x, dict):
        g = x
    elif x in GABARITS:
        g = {"cle": x, **GABARITS[x]}
    else:
        from .combat import ADVERSAIRES
        from .espace import BLINDAGE, FICHES
        if x not in ADVERSAIRES:
            raise OrdreInvalide("Vaisseau inconnu. Choix : " + ", ".join(connus()) + ".")
        table = ADVERSAIRES[x]
        g = {"cle": x, "nom": table["nom"], "texte": table["texte"], "table": table, "fiche": FICHES[x], "blindage": BLINDAGE[x], **LIAISONS[x]}
    r = {**ORDINAIRE, **g}
    r["fiche"] = {**ORDINAIRE["fiche"], **g.get("fiche", {})}
    r["table"] = {**ORDINAIRE["table"], **g.get("table", {}), "nom": r["nom"], "texte": r["texte"]}
    return r


def _de_nous(nom):
    def lire(self):
        return getattr(self.pistes[self.bord], nom)

    def ecrire(self, v):
        setattr(self.pistes[self.bord], nom, v)
    return property(lire, ecrire)


class Batiment:
    """L'état d'un vaisseau en bataille : les CHAMPS d'adversaires.py, son camp, ce que l'on croit de lui, ce qu'il sait des autres."""

    def __init__(self, n=0, suit=None, camp=EUX):
        self.n, self.id, self.suit, self.camp = n, LETTRES[n], suit, camp      # suit : son meneur, s'il en a un
        self.origine = camp                      # avant que nous ayons tiré dessus
        self.fin = None                          # comment il est sorti du combat
        self.gabarit = None
        # Ce que nous croyons de lui, voir identification.py. Au départ : ce que l'on savait déjà, voir savoir_d_avance.
        self.apercu = True
        self.avis, self.confiance, self.source = SU["inconnu"]
        self.dossier, self.demandes = 0, {}      # ce que l'on a appris de sa coque, sur 1000 ; {voie: seconde où on l'a interrogé}
        self.ouvert_le_feu = False
        # Ce qu'il sait des autres camps, et ce qu'il compte faire, voir melee.py.
        self.pistes, self.proie, self.place = {}, None, None
        self.consigne, self.appui = "riposte", None
        self.voix, self.voix_jusqu = 0, -1       # ce qu'il émet en parlant, et jusqu'à quand
        self.trompe = False                      # il nous prend pour un autre
        self.bord = None                         # nous, pour qui nous cherche : une piste parmi les siennes

    # Il se vise et se suit comme tout ce qui vole.
    x = property(lambda self: self.eux.x)
    y = property(lambda self: self.eux.y)
    vx = property(lambda self: self.eux.vx)
    vy = property(lambda self: self.eux.vy)

    @property
    def contre_nous(self):
        return self.camp in CONTRE_NOUS

    @property
    def arme(self):
        """A-t-il de quoi se battre ?"""
        return bool(self.montures_lui or self.tubes_lui and self.f["missiles"])

    def savoir_d_avance(self):
        """Ce que le bord sait de lui avant la bataille. Son nom, s'il l'avait reconnu ; sinon il reste à étudier."""
        self.avis, self.confiance, self.source = SU[self.gabarit["su"] or D_ORDINAIRE[self.camp]]
        self.dossier = ECHELLE if self.confiance == ECHELLE else 0

    tranche = ECHELLE                            # part des coups à vue qu'il prend, sur 1000, selon ce qu'il montre de lui

    def signature(self, b):
        """Ce qu'il montre au ciel, dans cette bataille."""
        with b._sur(self):
            return b.signature_lui()

    # Ce qu'il sait de nous n'est qu'une de ses pistes.
    piste_nous = _de_nous("perdue")
    _trace_nous = _de_nous("trace")
    _doute_nous = _de_nous("doute")
    vu_nous = _de_nous("vu")
    solution_lui = _de_nous("solution")

    @property
    def perdu(self):
        return self.fin == "detruit"

    def __repr__(self):
        return f"<{self.id} {self.gabarit and self.gabarit['cle']} {self.camp}>"


def tenir_place(m, nous, ox, oy, acc):
    """Rester à côté de nous, à la mesure de ses moteurs. m : un Mobile ; ox, oy : sa place, en km ; acc : km/s²."""
    dx, dy, vx, vy = m.vers(nous)
    dx, dy = dx + ox, dy + oy
    d = hypot(dx, dy)
    if d < 1 and hypot(vx, vy) < acc:
        return m.avancer()
    v = sqrt(acc * d)
    wx, wy = vx + (dx / d * v if d else 0), vy + (dy / d * v if d else 0)
    w = hypot(wx, wy) or 1
    m.avancer(wx / w * min(acc, w), wy / w * min(acc, w))
