"""Se parler dans le vide : par quoi, jusqu'où, qui l'entend, et qui le comprend.

Une liaison se choisit entre trois choses qui ne vont jamais ensemble : porter loin et partout, se taire, et rester secret.
La radio atteint tout le monde, et tout le monde l'entend. Un faisceau ou un fil laser ne dit presque rien au ciel, mais il
faut savoir où est l'autre, et qu'il ait le même appareil. Un chiffre protège ce que l'on dit, jamais le fait qu'on l'a dit.

Les mêmes lois valent pour tous. Ce que nous émettons s'ajoute à nos émissions, celles que lisent leurs goniomètres et leurs
missiles ; ce qu'ils émettent s'ajoute aux leurs. Les appareils sont des objets : objets/donnees/15_liaisons.txt.
"""

from math import ceil, sqrt

from objets.catalogue import OBJETS

from .batiments import EUX, NEUTRE, NOUS
from .melee import CONSIGNES
from .moteur import ECHELLE, OrdreInvalide
from .regards import REGARD

DE_SERIE = ("poste_radio", "livre_codes", "repondeur_bord")      # ce que tout vaisseau emporte
OREILLE = 60_000         # km : là où une radio ouverte a une chance sur deux d'être entendue, sans goniomètre
PLEINE_VOIX = 500        # ce qu'émet cette radio
DISCRET = 150            # en deçà, un officier parle sans demander
CELERITE = 299_792       # km/s
DELAI = 8                # secondes : le temps de lire la question et d'y répondre
BRUIT = 15_000           # km : là où notre brouillage couvre leurs radios
DRONES = 60              # ce qu'émet la liaison radio de nos drones sortis
LIRE = 400               # chance, sur 1000 et par regard, qu'un message mal protégé soit lu à temps
MUET_APRES = 30          # secondes sans réponse avant de refermer une liaison
FAUX_NEZ = 8_000         # km : en deçà, on voit bien que nous ne sommes pas un marchand
ORDRES = {"onde", "liee", "chiffre", "interroger", "consigne", "appui", "masque"}


def equipement_ondes(sues):
    """Ce que ces technologies mettent à bord : {appareils, chiffres, repondeur, feint, analyse}."""
    ouverts = [o for o in OBJETS.values() if o.type == "liaison" and (o.id in DE_SERIE or o.ouvert(sues))]
    valeurs = {o.id: o.ameliorees(sues) for o in ouverts}
    de = lambda genre: [o.id for o in ouverts if o.details["genre"] == genre]
    repondeurs = [x for x in de("repondeur") if not valeurs[x].get("feint")]
    return {"appareils": sorted(de("onde"), key=lambda x: valeurs[x]["emet"]), "chiffres": sorted(de("chiffre"), key=lambda x: valeurs[x]["solidite"]),
            "repondeur": max(repondeurs, key=lambda x: valeurs[x]["solidite"]), "feint": next((x for x in de("repondeur") if valeurs[x].get("feint")), None),
            "analyse": sum(valeurs[x]["analyse"] for x in de("fichier")), "valeurs": valeurs}


def portee_ecoute(emet):
    """km où une oreille ordinaire a une chance sur deux d'entendre cette voix."""
    return round(OREILLE * sqrt(emet / PLEINE_VOIX))


class Liaisons:
    """La part de Bataille qui parle, écoute et se tait."""

    def _ouvrir_les_ondes(self, bord):
        self.ondes = bord.get("ondes") or equipement_ondes(set(bord.get("sues", ())))
        v = self.ondes["valeurs"]
        self.pages = {x: v[x]["nombre"] for x in self.ondes["chiffres"] if v[x].get("nombre")}
        self.onde, self.chiffre = "poste_radio", [x for x in self.ondes["chiffres"] if x not in self.pages][-1]
        self.liee, self.relies, self.liee_depuis = False, [], -10 ** 6
        self.defis, self.masque, self.lus = [], False, 0            # lus : fois où ils ont lu nos ordres ; le bord ne le sait pas
        self.consigne, self.appui = "riposte", None
        self._voix, self._voix_jusqu = 0, -1

    # --- Ce que l'on dit au ciel -----------------------------------------------------------------------------
    def emet_ondes(self):
        """Ce que nos liaisons ajoutent à nos émissions, en ce moment."""
        ouverte = self.ondes["valeurs"][self.onde]["emet"] if self.liee else 0
        return max(ouverte, self._voix if self.t <= self._voix_jusqu else 0) + (DISCRET if self.masque else 0) + self._emet_drones()

    def _emet_drones(self):
        """Une radio commande nos drones ; un fil de lumière ou une tête qui pense seule ne disent rien."""
        if not getattr(self, "groupes", None) or not self.groupes_dehors() or self.coupee:
            return 0
        if not self._construite:
            return DRONES
        return DRONES * any(x["id"] == "liaison_radio" for g in self.groupes_dehors() for p in g.plans for x in p.actives)

    def _dire(self, onde):
        self._voix, self._voix_jusqu = max(self.ondes["valeurs"][onde]["emet"], self._voix if self.t <= self._voix_jusqu else 0), self.t + REGARD

    def _parler(self, a, onde=None):
        """Un autre vaisseau parle, avec l'appareil qu'il a."""
        a.voix, a.voix_jusqu = OBJETS[onde or a.gabarit["ondes"][0]].valeurs["emet"], self.t + REGARD

    def voix_lui(self):
        return self._a.voix if self.t <= self._a.voix_jusqu else 0

    def kw_ondes(self):
        return self.ondes["valeurs"][self.onde].get("kw", 0) if self.liee else 0

    def _muet_a_bord(self):
        return "Les transmissions sont hors service." if self.p.modules["com"] < 200 else "Batterie vide : rien ne peut émettre." if self.a_plat else None

    # --- Se joindre -------------------------------------------------------------------------------------------
    def _couvert(self, a):
        """Notre bruit couvre-t-il toutes ses radios ?"""
        return self.brouiller and self.brouillage_mode == "bruit" and self.nous.distance(a.eux) < BRUIT and all(OBJETS[x].valeurs.get("gene") for x in a.gabarit["ondes"])

    def _a_portee_de_voix(self, onde, a):
        """Notre voix l'atteint-elle ? Ce que le bord peut savoir : la distance, le brouillage, et s'il sait où viser."""
        v = self.ondes["valeurs"][onde]
        portee = v["portee"]
        if v.get("gene"):
            portee = portee * (ECHELLE - self.gene()) // ECHELLE // (2 if self.brouiller and self.brouillage_mode == "bruit" else 1)
        return self.nous.distance(a.eux) < portee and not (v.get("pointe") and (a.piste_lui or not a.apercu))

    def _repond_sur(self, onde, a):
        """Peut-il nous entendre, et parler comme nous ?"""
        from .adversaires import SOURD
        voie = OBJETS[onde].details["voie"]
        return not a.fin and a.sourd < SOURD and any(OBJETS[x].details["voie"] == voie for x in a.gabarit["ondes"]) and self._a_portee_de_voix(onde, a)

    def _solidite(self, demande=False):
        """Ce que vaut notre secret devant qui veut le lire ; demande : le répondeur s'y ajoute."""
        v = self.ondes["valeurs"]
        return min(ECHELLE, v[self.chiffre]["solidite"] + (v[self.ondes["repondeur"]]["solidite"] if demande else 0))

    def _tourner_la_page(self):
        """Un message de plus dans un carnet : à court de pages, on reprend le chiffre ordinaire."""
        if self.chiffre not in self.pages:
            return
        self.pages[self.chiffre] -= 1
        if self.pages[self.chiffre] <= 0:
            nom = OBJETS[self.chiffre].nom
            self.chiffre = [x for x in self.ondes["chiffres"] if x not in self.pages][-1]
            self._noter(f"{nom} : dernière page. Nous reprenons : {OBJETS[self.chiffre].nom.lower()}.")

    def _sait_lire(self, a):
        return a.gabarit["perce"] + 60 * a.vision_lui["etape"] > self._solidite()

    # --- Ordres ---------------------------------------------------------------------------------------------------
    def _commander_ondes(self, o):
        """Vérifie tout, puis agit. L'officier, l'IA et le capitaine passent par ici."""
        if set(o) - ORDRES:
            raise OrdreInvalide("Un ordre de liaison se donne seul.")
        onde, chiffre = o.get("onde", self.onde), o.get("chiffre", self.chiffre)
        if onde not in self.ondes["appareils"]:
            raise OrdreInvalide("Cet appareil n'est pas à bord. Nous avons : " + ", ".join(self.ondes["appareils"]) + ".")
        if chiffre not in self.ondes["chiffres"] or self.pages.get(chiffre, 1) <= 0:
            raise OrdreInvalide("Ce chiffre n'est pas à bord, ou il n'en reste plus une page.")
        if (o.get("liee") or o.get("interroger") or o.get("masque")) and (muet := self._muet_a_bord()):
            raise OrdreInvalide(muet)
        if (o.get("liee") or o.get("interroger")) and not self.mele:
            raise OrdreInvalide("Il n'y a personne ici à qui parler, sinon celui d'en face : négociez.")
        if o.get("masque") and not self.ondes["feint"]:
            raise OrdreInvalide("Il faut un faux répondeur pour se faire passer pour un autre.")
        qui = None
        if o.get("interroger") not in (None, "tous"):
            qui = next((a for a in self.presents if a.apercu and a.id == o["interroger"]), None)
            if not qui:
                raise OrdreInvalide("Ce contact n'est pas sur nos écrans.")
            if not self._a_portee_de_voix(onde, qui):
                raise OrdreInvalide("Cette liaison ne porte pas jusqu'à lui, ou nous ne savons plus où la pointer.")
        elif o.get("interroger") and self.ondes["valeurs"][onde].get("pointe"):
            raise OrdreInvalide("Cet appareil ne parle qu'à un seul : désignez lequel.")
        if "consigne" in o and o["consigne"] not in CONSIGNES:
            raise OrdreInvalide("Consigne inconnue. Choix : " + ", ".join(CONSIGNES) + ".")
        but = None
        if o.get("appui") is not None:
            but = next((a for a in self.presents if a.apercu and a.id == o["appui"]), None)
            if not but:
                raise OrdreInvalide("Ce contact n'est pas sur nos écrans.")
        sans_mot = {"consigne", "appui"} & set(o) and not self.relies and not o.get("liee")
        if sans_mot and not (self.pages.get("plan_muet", 0) > 0 and self.mele):
            raise OrdreInvalide("L'escorte ne nous entend pas : ouvrez d'abord une liaison.")
        # Tout est permis : on agit.
        self.onde, self.chiffre = onde, chiffre
        if "masque" in o:
            self.masque = bool(o["masque"])
            self._noter("Notre répondeur dit que nous sommes un marchand." if self.masque else "Notre répondeur se tait.")
        if "liee" in o:
            self._ouvrir_liaison() if o["liee"] else self._fermer_liaison("Liaison fermée : plus un mot à l'escorte.")
        if o.get("interroger"):
            self._interroger([qui] if qui else [a for a in self.presents if a.apercu and a.avis not in ("ami", "hostile") or self._repond_sur(onde, a)])
        if {"consigne", "appui"} & set(o):
            self._ordonner_escorte(o.get("consigne", self.consigne), but if "appui" in o else self.appui, sans_mot)

    def _ouvrir_liaison(self):
        self.liee, self.liee_depuis = True, self.t
        self._tourner_la_page()
        self._noter(f"Liaison ouverte : {OBJETS[self.onde].nom.lower()}, {OBJETS[self.chiffre].nom.lower()}.")
        self._tenir_liaison()

    def _fermer_liaison(self, texte):
        if self.liee:
            self._noter(texte)
        self.liee, self.relies = False, []

    def _ordonner_escorte(self, consigne, but, sans_mot):
        ecoutent = [a for a in self.presents if a.camp == NOUS] if sans_mot else self.relies
        if sans_mot:
            self.pages["plan_muet"] -= 1
        if but and but.camp != EUX and ecoutent:     # eux savent qui ils ont devant eux, mieux que nous
            self._juger_avis(but, "ami" if but.camp == NOUS else "neutre", ECHELLE, "l'escorte refuse de tirer dessus") if not sans_mot else None
            self._noter(f"L'escorte refuse : {but.id} est " + ("des nôtres." if but.camp == NOUS else "un marchand.") if not sans_mot else "L'escorte n'a pas bougé.")
            but = None
        self.consigne, self.appui = consigne, but
        for a in ecoutent:
            a.consigne, a.appui = consigne, but
        self._noter("Consigne à l'escorte" + (", par enveloppe scellée" if sans_mot else "") + f" : {CONSIGNES[consigne]['nom']}" + (f", sur {self._avec('le', but)}." if but else "."))

    # --- Demander qui il est ----------------------------------------------------------------------------------------
    def _interroger(self, qui):
        solidite = self._solidite(True)
        self._dire(self.onde)
        self._tourner_la_page()
        for a in qui:
            a.demandes[self.onde] = self.t
            self.defis.append({"a": a, "onde": self.onde, "solidite": solidite, "t": self.t + DELAI + ceil(2 * self.nous.distance(a.eux) / CELERITE)})
            if a.camp == EUX and self._repond_sur(self.onde, a):         # on ne demande pas son nom à quelqu'un sans lui donner le sien
                with self._sur(a):
                    self._etre_vus()
        self._noter(f"Qui êtes-vous ? Question posée {self._avec('au', qui[0]) if len(qui) == 1 else 'à tous'}, {OBJETS[self.onde].nom.lower()}.")

    def _recevoir_reponse(self, x):
        a, onde, solidite = x["a"], x["onde"], x["solidite"]
        if a.fin:
            return
        voie, muet = OBJETS[onde].details["voie"], self.ondes["valeurs"][self.ondes["repondeur"]].get("muet") and OBJETS[onde].details["voie"] in ("laser", "feux")
        bonne = ("ami" if solidite >= 700 else "presume_ami", solidite, "il a donné la bonne réponse")
        marchand = ("neutre", 500, "il se dit marchand")
        r = None
        if self._repond_sur(onde, a):
            with self._sur(a):
                if a.camp == NOUS:
                    r = bonne
                elif a.camp == NEUTRE:
                    r = marchand
                elif self._reussit(a.gabarit["ruse"], "ruse", onde, self.t):        # il connaît le mot de passe, ou il improvise
                    r = bonne if a.gabarit["perce"] + 60 * a.vision_lui["etape"] > solidite else marchand if a.lui["rupture"] else None
            if r and not (muet and a.camp == NOUS):
                self._parler(a, onde if onde in a.gabarit["ondes"] else None)
        if r:
            a.apercu = True
            self._juger_avis(a, *r)
            return
        if not a.apercu:
            return
        self._noter(f"{self._avec('Le', a)} ne répond pas" + (" : il n'a peut-être pas cet appareil." if voie != "radio" else "."))
        if voie == "radio" and a.avis == "inconnu":      # tout le monde a une radio : se taire est déjà une réponse
            self._juger_avis(a, "presume_hostile", 450, "il se tait quand on l'appelle")

    # --- Le temps ------------------------------------------------------------------------------------------------------
    def _suivre_ondes(self):
        if self.mele:
            for x in [x for x in self.defis if x["t"] <= self.t]:
                self.defis.remove(x)
                self._recevoir_reponse(x)
            if self.liee and self.t % 5 == 0:
                self._tenir_liaison()
        if self.masque and self._muet_a_bord():
            self.masque = False
        if self.t % REGARD == 0:
            self._se_faire_entendre()
            if self.mele:
                self._tendre_l_oreille()

    def _tenir_liaison(self):
        if muet := self._muet_a_bord():
            return self._fermer_liaison(f"Liaison perdue avec l'escorte. {muet}")
        avant, places = self.relies, self.ondes["valeurs"][self.onde]["liens"]
        joints = sorted((a for a in self.presents if a.camp == NOUS and self._repond_sur(self.onde, a)), key=lambda a: (a in self.convoi, self.nous.distance(a.eux)))[:places]      # d'abord ceux qui se battent
        self.relies = joints
        for a in joints:
            self._parler(a, self.onde if self.onde in a.gabarit["ondes"] else None)
            a.consigne, a.appui = self.consigne, self.appui
            if a not in avant:
                a.apercu = True
                with self._sur(a):
                    self._le_revoir()
                self._juger_avis(a, "ami", ECHELLE, "nous sommes en liaison")
                self._noter(f"{self._avec('Le', a)} est en liaison avec nous.")
        for a in avant:
            if a not in joints and not a.fin:
                self._noter(f"{self._avec('Le', a)} ne répond plus.")
        if not joints and self.t - self.liee_depuis >= MUET_APRES:
            return self._fermer_liaison("Personne ne répond : liaison fermée.")
        if joints and self.chiffre in self.pages and self.t % 60 == 0:
            self._tourner_la_page()
        for a in self.presents:                      # ce que l'escorte suit, nous le suivons
            if a.camp == EUX and any(not m.pistes[a].perdue for m in joints):
                if a.piste_lui or not a.apercu:
                    a.apercu = True
                    with self._sur(a):
                        self._le_revoir()
                if a.ouvert_le_feu:
                    self._juger_avis(a, "hostile", ECHELLE, "l'escorte l'a vu tirer")

    def _se_faire_entendre(self):
        """Eux aussi ont des oreilles : une voix se repère, et parfois se comprend."""
        emet = self.emet_ondes()
        for a in self.vifs:
            with self._sur(a):
                part = (ECHELLE - a.sourd) / ECHELLE
                if emet and self._reussit(self._entendu(emet, self.distance(), part), "oreille", self.t):
                    self._etre_vus()
                    if self.masque and not a.trompe and not self.tirs and self._reussit(max(0, self.ondes["valeurs"][self.ondes["feint"]]["feint"] - a.gabarit["perce"] // 2), "dupe d'un nom", self.t):
                        a.trompe = True
                    if self.relies and self._sait_lire(a) and self._reussit(LIRE, "lire", self.t):
                        self.lus += 1
                        for m in self.relies:
                            a.pistes[m].revoir(m, self.t)
                if a.trompe and (not self.masque or self.tirs or self.distance() < FAUX_NEZ):
                    a.trompe = False
                for m, p in a.pistes.items():
                    if not m.fin and self.t <= m.voix_jusqu and self._reussit(self._entendu(m.voix, a.eux.distance(m.eux), part), "oreille", m.n, self.t):
                        p.revoir(m, self.t)

    def _tendre_l_oreille(self):
        """La même loi pour nous : qui parle se montre."""
        for a in self.presents:
            if self.t <= a.voix_jusqu and a.voix:
                with self._sur(a):
                    if self._reussit(self._entendu(a.voix, self.distance(), self._part("capteurs") / ECHELLE), "entendre", self.t):
                        self._decouvrir(a)
                        self._le_revoir()
                        a.dossier += self.ondes["analyse"] // 2

    @staticmethod
    def _entendu(emet, d, part=1.0):
        portee = portee_ecoute(emet) * part
        return round(ECHELLE / (1 + (d / portee) ** 4)) if portee else 0

    def appeler(self):
        """On ne négocie qu'à voix haute."""
        if self.p.modules["com"] < 200:
            raise OrdreInvalide("Les transmissions sont hors service.")
        super().appeler()
        self._dire("poste_radio")

    # --- L'avis de l'officier ------------------------------------------------------------------------------------------
    def _conseiller_ondes(self, menaces):
        """(ordre, texte, raison) ou None. Il préfère toujours l'appareil qui en dit le moins au ciel."""
        from .espace import OUVERTURE
        if self._muet_a_bord():
            return None
        v, montre = self.ondes["valeurs"], self.actif or bool(menaces)
        attendus = [x["a"] for x in self.defis]
        ici = sorted((a for a in self.presents if a.apercu), key=lambda a: self.nous.distance(a.piste_lui or a.eux))
        for a in ici:
            if a.avis != "inconnu" or a in attendus:
                continue
            pres = self.nous.distance(a.piste_lui or a.eux) < OUVERTURE
            for onde in self.ondes["appareils"]:
                if self.t - a.demandes.get(onde, -10 ** 6) < 240 or not self._a_portee_de_voix(onde, a) or v[onde]["emet"] > DISCRET and not (montre or pres):
                    continue
                return {"interroger": a.id, "onde": onde}, f"demander son nom {self._avec('au', a)}, {OBJETS[onde].nom.lower()}", \
                    "Cela ne s'entend presque pas." if v[onde]["emet"] <= DISCRET else "On nous entendra, mais il nous voit déjà sans doute." if montre else "Il arrive à portée de tir, et nous ne savons pas qui il est."
        amis = [a for a in ici if a.avis in ("ami", "presume_ami")]
        if amis and not self.liee and self.t - self.liee_depuis > 180:
            for onde in self.ondes["appareils"]:
                if any(self._a_portee_de_voix(onde, a) and onde in a.demandes for a in amis) and (v[onde]["emet"] <= DISCRET or montre):
                    return {"liee": True, "onde": onde}, f"ouvrir la liaison avec l'escorte, {OBJETS[onde].nom.lower()}", "Ce qu'elle voit, nous le verrons."
        return None

    # --- Ce que le capitaine en voit ---------------------------------------------------------------------------------------
    def vue_ondes(self):
        v = self.ondes["valeurs"]
        return {"mele": self.mele, "onde": self.onde, "liee": self.liee, "chiffre": self.chiffre, "relies": [a.id for a in self.relies], "consigne": self.consigne, "appui": self.appui and self.appui.id,
                "attend": [x["a"].id for x in self.defis if x["a"].apercu], "masque": self.masque, "feint": bool(self.ondes["feint"]), "emet": self.emet_ondes(), "entendu": portee_ecoute(self.emet_ondes()), "sans_mot": self.pages.get("plan_muet", 0),
                "appareils": {x: {"nom": OBJETS[x].nom, "texte": OBJETS[x].usage, "portee": v[x]["portee"], "entendu": portee_ecoute(v[x]["emet"]), "kw": v[x].get("kw", 0), "pointe": bool(v[x].get("pointe")), "liens": v[x]["liens"]} for x in self.ondes["appareils"]},
                "chiffres": {x: {"nom": OBJETS[x].nom + (f" ({self.pages[x]})" if x in self.pages else ""), "texte": OBJETS[x].usage, "solidite": min(ECHELLE, v[x]["solidite"]), "reste": self.pages.get(x)} for x in self.ondes["chiffres"] if x != "plan_muet" and self.pages.get(x, 1) > 0},
                "consignes": {k: dict(c) for k, c in CONSIGNES.items()}}
