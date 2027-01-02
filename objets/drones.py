"""Un drone : un châssis, et ce que l'on y attache.

Les masses, les poussées, les puissances et les couples s'additionnent. L'accélération, la réserve de vitesse,
le temps de demi-tour, la chaleur et la signature s'en déduisent. Les adversaires sont faits des mêmes
composants : tout ce qui vaut pour eux vaut pour nous.
"""

from math import exp, log, pi, sqrt

from .catalogue import GENRES_ARME, OBJETS, defense, parade

G = 9.81
CHALEUR_PERDUE = 40        # kW que la structure nue rayonne
CHALEUR_GARDEE = 0.15      # kW encaissés pendant un pas, par kg, avant la surchauffe
IA_SEULE = 250             # sous ce niveau, un drone a besoin d'une liaison
PROFIL = ("attaque", "interception", "esquive", "blindage", "detection", "discretion", "brouillage", "protection", "autonomie")
SOMMES = ("poussee", "couple", "ergols", "energie", "kw", "chaleur", "evacue", "blindage", "capteurs", "brouillage", "protection", "autonomie", "signature", "liaison",
          "fret", "leurres", "repare", "mene", "passagers", "outils", "secours", "capture", "remorque", "donne", "vitesse", "porte", "emports", "reseau", "conduite", "recharge")

# Escadrilles courantes, les nôtres comme les leurs.
MODELES = {
    "eclaireur": ("Éclaireur", ("chassis_leger", "tuyere_chimique", "reservoir_drone", "pile_drone", "yeux_optiques", "liaison_radio", "cerveau_simple")),
    "garde": ("Garde rapproché", ("chassis_leger", "tuyere_chimique", "reservoir_drone", "pile_drone", "yeux_optiques", "cerveau_simple", "canon_court")),
    "chasseur": ("Chasseur à missiles", ("chassis_moyen", "tuyere_chimique", "reservoir_drone", "reservoir_drone", "gyroscopes", "pile_drone", "yeux_lidar", "liaison_radio", "cerveau_simple", "missile_leger", "missile_leger")),
    "tireur": ("Tireur laser", ("chassis_moyen", "tuyere_chimique", "reservoir_drone", "reservoir_drone", "gyroscopes", "pile_drone", "condensateurs_drone", "ailettes_drone", "yeux_lidar", "cerveau_simple", "laser_leger")),
    "brouilleur": ("Brouilleur", ("chassis_leger", "tuyere_chimique", "reservoir_drone", "pile_drone", "yeux_optiques", "cerveau_simple", "brouilleur_actif")),
    "leurre": ("Porte-leurres", ("chassis_leger", "tuyere_chimique", "reservoir_drone", "pile_drone", "liaison_radio", "cerveau_simple", "leurres")),
    "ravitailleur": ("Ravitailleur", ("chassis_moyen", "tuyere_chimique", "grand_reservoir", "pile_drone", "yeux_optiques", "liaison_radio", "perche_ravitaillement")),
    "secours": ("Drone de secours", ("chassis_moyen", "tuyere_chimique", "reservoir_drone", "gyroscopes", "pile_drone", "yeux_lidar", "liaison_radio", "trousse_secours_drone", "capsule_medicale")),
    "mineur_arme": ("Drone de mine armé", ("chassis_moyen", "tuyere_chimique", "reservoir_drone", "pile_drone", "yeux_optiques", "cerveau_simple", "outils_mineurs", "harpon")),
    "veilleur": ("Veilleur froid", ("chassis_leger", "tuyere_chimique", "reservoir_drone", "coeur_isotope", "yeux_optiques", "cerveau_isole", "bombe_impulsion", "silence")),
    "intrus": ("Intrus", ("chassis_leger", "tuyere_chimique", "reservoir_drone", "pile_drone", "yeux_optiques", "cerveau_simple", "charge_intrusion")),
    "ruche": ("Ruche", ("chassis_lourd", *["tuyere_nucleaire"] * 3, "reservoir_drone", "reservoir_drone", "reservoir_drone", "gyroscopes", "reacteur_drone", "gouttes_drone", "yeux_lidar", "liaison_lumiere", "cerveau_tactique",
                         "meneur", "essaim_munitions", "essaim_munitions")),
    "brute": ("Brute blindée", ("chassis_lourd", *["tuyere_nucleaire"] * 3, "tuyeres_attitude", "reservoir_drone", "reservoir_drone", "reservoir_drone", "reacteur_drone", "gouttes_drone", "yeux_lidar", "cerveau_tactique",
                                "plaque_tungstene", "blindage_explosif", "canon_rail", "canon_ponctuel")),
    "pilote": ("Chasseur à pilote", ("chassis_lourd", "tuyere_chimique", "tuyere_chimique", "tuyeres_attitude", "reservoir_drone", "reservoir_drone", "reservoir_drone", "pile_drone", "yeux_lidar", "liaison_lumiere", "cabine_pilote",
                                       "missile_leger", "laser_ponctuel", "condensateurs_drone")),
    "porteur": ("Porteur", ("chassis_porteur", *["tuyere_nucleaire"] * 6, "tuyeres_attitude", *["reservoir_drone"] * 5, "reacteur_drone", "gouttes_drone", "gouttes_drone", "yeux_lidar", "liaison_lumiere", "cerveau_tactique",
                            "berceau_drones", "canon_ponctuel")),
    "ligne": ("Drone de ligne", ("chassis_ligne", *["tuyere_chimique"] * 5, "tuyeres_attitude", "tuyeres_attitude", *["grand_reservoir"] * 3, "reacteur_drone", "reacteur_drone", "gouttes_drone", "gouttes_drone", "gouttes_drone", "yeux_lidar",
                               "liaison_lumiere", "conduite_surveillee", "cerveau_tactique", "canon_rail", "affut_axial", "canon_gauss", "affut_tourelle", "defense_autonome", "plaque_tungstene", "plaque_tungstene", "soute_emport")),
    "foudre": ("Foudre pulsée", ("chassis_lourd", "tuyere_chimique", "tuyere_chimique", "tuyere_pulsee", "gyroscopes_supra", "reservoir_drone", "reservoir_drone", "reservoir_drone", "reacteur_drone", "gouttes_drone", "gouttes_drone", "yeux_quantiques", "liaison_quantique",
                                 "cerveau_borne", "missile_lourd", "garde_numerique", "laser_ponctuel")),
}


# Ce que ces modèles emportent : un drone, ou une munition assemblée (« munition: » devant).
EMPORTS = {"porteur": ("garde", "garde", "eclaireur"), "ligne": ("munition:aiguille",) * 4}


class Refus(ValueError):
    """Ce drone ne peut pas voler ; le message dit pourquoi."""


def _sature(x, echelle):
    """De 0 à 1000 : chaque ajout compte, de moins en moins."""
    return round(1000 * (1 - exp(-max(0, x) / echelle)))


class Drone:
    def __init__(self, composants, sues=(), nom="Drone", emports=(), *, valeurs=None):
        """composants : identifiants, répétés s'il y en a plusieurs. sues : technologies connues, pour les versions.
        emports : drones et munitions assemblées qu'il porte ; ils ont leurs propres pièces."""
        self.emports = tuple(emports)
        self.nom, self.composants, self.sues = nom, tuple(composants), frozenset(sues)
        for x in self.composants:
            if x not in OBJETS or OBJETS[x].type not in ("composant", "arme", "defense", "detecteur", "furtivite"):
                raise Refus(f"« {x} » ne se monte pas sur un drone.")
            if OBJETS[x].type != "composant" and not OBJETS[x].sur("drone"):
                raise Refus(f"{OBJETS[x].nom} : trop lourd pour un drone.")
        if valeurs is None:
            valeurs = (OBJETS[x].ameliorees(self.sues) for x in self.composants)
        v = self.valeurs = [(OBJETS[x], dict(proprietes)) for x, proprietes in zip(self.composants, valeurs, strict=True)]
        chassis = [x for _, x in v if "charge" in x]
        if len(chassis) != 1:
            raise Refus("Il faut un châssis, et un seul.")
        self.chassis = chassis[0]
        self.total = {k: sum(x.get(k, 0) for _, x in v) for k in SOMMES}
        self.armes = [(o, x) for o, x in v if o.type == "arme"]
        self.defenses = [defense(o.id, valeurs=x) for o, x in v if o.type == "defense"]
        self.ia = max(x.get("ia", 0) for _, x in v)      # deux cerveaux ne font pas un génie
        self.armes += [(x.objet, x.objet.valeurs) for x in self.emports if hasattr(x, "objet")]
        self.masse_emports = sum(x.masse for x in self.emports)
        self.masse_seche = sum(x["masse"] for _, x in v) + self.masse_emports
        self.masse = self.masse_seche + self.total["ergols"]
        self._verifier()

    def etat(self, poussee=0, actif=False):
        """Ce que detection.signature lit : en ligne droite et silencieux, sauf indication contraire."""
        return {"taille": self.chassis["longueur"], "poussee": poussee, "chaleur": min(1000, self.total["chaleur"]), "actif": actif, "brouille": self.total["brouillage"] > 0 and actif,
                "reacteur": "reacteur_drone" in self.composants, "modules": [o.id for o, _ in self.valeurs if o.type == "furtivite"]}

    def detecteurs(self):
        """Ses yeux, pour detection.chance_detection."""
        return [o.id for o, _ in self.valeurs if "canal" in o.details]

    def _verifier(self):
        t, c = self.total, self.chassis
        prises = sum(x.get("prises", 1) for _, x in self.valeurs) - 1
        if prises > c["attaches"]:
            raise Refus(f"Il faut {prises} attaches, ce châssis en a {c['attaches']}.")
        if self.masse - c["masse"] > c["charge"]:
            raise Refus(f"Charge de {self.masse - c['masse']} kg pour un châssis qui en porte {c['charge']}.")
        if len(self.emports) > t["emports"] or self.masse_emports > t["porte"]:
            raise Refus(f"{len(self.emports)} emport(s) de {self.masse_emports} kg pour {t['emports']} place(s) et {t['porte']} kg.")
        if self.etages > (3 if "essaim_gigogne" in self.sues else 2):
            raise Refus("Un porteur qui porte des porteurs : il faut les systèmes gigognes.")
        if not t["poussee"]:
            raise Refus("Aucun moteur.")
        if not t["ergols"] and "voile_drone" not in self.composants:
            raise Refus("Aucun réservoir : il ne partira pas.")
        if t["energie"] < t["kw"]:
            raise Refus(f"Il manque {t['kw'] - t['energie']} kW.")
        if self.ia < IA_SEULE and not t["liaison"]:
            raise Refus("Ni IA suffisante, ni liaison : personne ne le conduit.")
        if (self.pas_avant_surchauffe or 99) < 1:
            raise Refus("Il fond avant d'avoir servi : ajoutez de quoi évacuer la chaleur.")

    @property
    def etages(self):
        """1 pour un drone, 2 s'il en porte, 3 si ceux-là en portent aussi. Une munition ne compte pas."""
        return 1 + max((x.etages for x in self.emports if isinstance(x, Drone)), default=0)

    @property
    def embarques(self):
        """Les drones qu'il peut lâcher."""
        return [x for x in self.emports if isinstance(x, Drone)]

    @property
    def regimes(self):
        """Les régimes politiques engagés, par lui ou par ce qu'il porte : voir armes.REGIMES."""
        return {r for o in [o for o, _ in self.valeurs] + [o for o, _ in self.armes] if (r := o.details.get("politique"))}.union(*(x.regimes for x in self.embarques))

    # --- Vol --------------------------------------------------------------------------
    @property
    def acceleration(self):
        """En g, réservoirs pleins ; un pilote impose sa limite."""
        limite = min((x["g_max"] for _, x in self.valeurs if "g_max" in x), default=10**6) + sum(x.get("g_plus", 0) for _, x in self.valeurs)
        g = min(limite, self.total["poussee"] / self.masse / G)
        return round(g, 1 if g >= 1 else 4)          # un moteur électrique ne donne que des millièmes de g

    @property
    def reserve(self):
        """Réserve de vitesse, en km/s (équation de Tsiolkovski)."""
        moteurs = [x for _, x in self.valeurs if x.get("poussee")]
        ejection = sum(x["poussee"] for x in moteurs) / sum(x["poussee"] / x["ejection"] for x in moteurs)
        return round(ejection * log(self.masse / self.masse_seche) / 1000, 1)

    @property
    def demi_tour(self):
        """Secondes pour se retourner et s'arrêter : l'inertie contre le couple."""
        inertie = self.masse * self.chassis["longueur"] ** 2 / 12
        couple = self.total["couple"] + 200 * self.chassis["longueur"]   # petites tuyères d'origine
        return round(2 * sqrt(pi * inertie / couple), 1)

    @property
    def pas_avant_surchauffe(self):
        """Pas de combat à pleine puissance avant de devoir cesser le feu ; None si la chaleur s'évacue."""
        surplus = self.total["chaleur"] - self.total["evacue"] - CHALEUR_PERDUE
        return None if surplus <= 0 else int(self.masse_seche * CHALEUR_GARDEE / surplus)

    @property
    def signature(self):
        """Plus elle est haute, plus on le voit de loin."""
        return max(0, round(60 + self.total["chaleur"] / 2 + 12 * self.chassis["longueur"] + self.total["signature"]))

    @property
    def places(self):
        """Places de hangar : un hangar en a deux."""
        return 0.1 if self.chassis["longueur"] <= 1 else 1 if self.chassis["longueur"] <= 8 else 2

    @property
    def prix(self):
        return sum(OBJETS[x].prix for x in self.composants) + sum(x.prix for x in self.emports)

    @property
    def heures(self):
        return sum(OBJETS[x].heures for x in self.composants)

    # --- Combat -----------------------------------------------------------------------
    def _puissances(self):
        """{genre: force de tir}, par pas ; une arme à peu de munitions compte pour ce qu'elle peut tirer en quatre pas."""
        f = dict.fromkeys(GENRES_ARME, 0.0)
        for o, x in self.armes:
            coups = min(x["cadence"], x["munitions"] / 4) if x.get("munitions") else x["cadence"]
            f[o.details["genre"]] += x["degats"] * sqrt(coups * (1 + self.total["recharge"] / 100))
        return f

    def profil(self):
        """Ce que lit le combat, de 0 à 1000. genres : part de l'attaque par genre d'arme ; defenses : part arrêtée par genre."""
        t, f = self.total, self._puissances()
        force = sum(f.values())
        arrets = {g: parade(g, self.defenses) for g in GENRES_ARME}
        vif = _sature(self.acceleration, 6) * 0.6 + 400 * exp(-self.demi_tour / 12)
        return {
            "nom": self.nom, "attaque": _sature(force, 900), "genres": {g: round(1000 * x / force) for g, x in f.items() if x} if force else {},
            "interception": max(arrets["missile"], arrets["essaim"]), "esquive": round(vif), "blindage": min(1000, t["blindage"]),
            "detection": min(1000, t["capteurs"]), "discretion": round(1000 * exp(-self.signature / 400)), "brouillage": min(1000, t["brouillage"]),
            "protection": min(1000, t["protection"]), "autonomie": round(self.ia * min(1, t["autonomie"] / 6)), "defenses": arrets,
        }


def assembler(composants, sues=(), nom="Drone"):
    return Drone(composants, sues, nom)


def modele(id_, sues=()):
    from . import munitions
    nom, composants = MODELES[id_]
    emports = [munitions.modele(x[9:], sues) if x.startswith("munition:") else modele(x, sues) for x in EMPORTS.get(id_, ())]
    return Drone(composants, sues, nom, emports)


def montables(sues):
    """Les modèles que ces technologies permettent, avec ce qu'ils emportent."""
    from . import munitions
    faisables = {f"munition:{x}" for x in munitions.assemblables(sues)}
    for k, (_, c) in MODELES.items():
        if all(OBJETS[x].ouvert(sues) for x in c):
            faisables.add(k)
    return [k for k in MODELES if k in faisables and faisables.issuperset(EMPORTS.get(k, ()))]


def groupe(drones):
    """Le profil d'une escadrille. Attaques et parades se cumulent, on la voit comme le plus visible, on la prend par le plus faible."""
    p = [d.profil() for d in drones]
    if not p:
        return {"nom": "Aucun drone", "nombre": 0, "genres": {}, "defenses": dict.fromkeys(GENRES_ARME, 0), **dict.fromkeys(PROFIL, 0)}

    def cumul(valeurs):
        reste = 1.0
        for v in valeurs:
            reste *= 1 - v / 1000
        return round(1000 * (1 - reste))

    g = {"nom": f"Groupe de {len(p)}", "nombre": len(p)}
    for k in ("attaque", "interception", "brouillage"):
        g[k] = cumul(x[k] for x in p)
    for k in ("esquive", "blindage", "autonomie"):
        g[k] = sum(x[k] for x in p) // len(p)
    g["detection"] = max(x["detection"] for x in p)
    for k in ("discretion", "protection"):
        g[k] = min(x[k] for x in p)
    force = sum(x["attaque"] for x in p)
    g["genres"] = {a: n for a in GENRES_ARME if force and (n := round(sum(x["attaque"] * x["genres"].get(a, 0) for x in p) / force))}
    g["defenses"] = {a: cumul(x["defenses"][a] for x in p) for a in GENRES_ARME}
    return g


def gene(attaquant, cible):
    """Part des moyens de la cible que la guerre électronique lui retire, sur 1000. Marche dans les deux sens, avec deux profils.

    Se protéger, ou n'avoir plus besoin de personne : ce sont les deux façons d'y résister."""
    return round(max(0, attaquant["brouillage"] * (1 - cible["protection"] / 1000)) * (1 - cible["autonomie"] / 1000))
