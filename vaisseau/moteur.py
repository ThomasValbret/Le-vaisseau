"""Moteur du prototype, sans affichage ni dépendance.

Logique adaptée de ThomasValbret/nimGen_pyGen, branche product/lost-humanity
(licence MIT) :
- worldfit/game_core.py : clamp, relax, tirages adressés par hachage, capacité
  effective tirée de la santé et de la fatigue, stress relâché vers une cible ;
- worldfit/social_life.py : séparation entre le fait, la déclaration et la
  croyance, avec source et fiabilité pour chaque observation.

Contrairement à worldfit, un ordre refusé reste distinct de l'action faite
(constat F02 de l'audit du 23 décembre 2026).
"""

from copy import deepcopy
from hashlib import sha256

from . import scenario as S

ECHELLE = 1000
SEUIL_PANNE = 600        # au-dessus, la panne est colmatée
SEUIL_CONFIRMATION = 400  # état minimal des communications pour le faisceau
FATIGUE_REFUS = 850
CONFIANCE_BACLE = 400    # en dessous, le travail est bâclé
CONFIANCE_REFUS = 200
PERTE_BACLE = 700        # rendement restant d'un travail bâclé
LIEN_RUPTURE = 300       # en dessous, travailler ensemble tourne à la dispute
LIEN_FORT = 650          # au-dessus, on s'entraide, et on veille l'autre s'il est blessé
SANTE_VEILLE = 600
VERBES = ("reparer", "tenir", "verifier", "confirmer", "soigner", "repos")


class OrdreInvalide(ValueError):
    """L'ordre n'a pas de sens ; rien n'a changé dans la partie."""


def clamp(valeur, bas=0, haut=ECHELLE):
    return max(bas, min(haut, int(valeur)))


def relax(valeur, cible, taux):
    return clamp(valeur + (cible - valeur) * taux // ECHELLE)


def pct(valeur):
    return f"{round(valeur / 10)} %"


class Partie:
    def __init__(self, graine="demo", panne=None, message=None, vrai=None):
        self.graine = str(graine)
        self.quart = 1
        self.panne = panne or self._choix("panne", sorted(S.PANNES))
        self.message = message or self._choix("message", sorted(S.MESSAGES))
        self._vrai = bool(self._hasard("verite") % 2) if vrai is None else vrai
        # Pas de mensonge sans raison : mobile, occasion et calcul précèdent l'envoi.
        self._mensonge = None if self._vrai else dict(S.MESSAGES[self.message]["mensonge"])
        self.modules = {"reacteur": 900, "vie": 850, "passerelle": 850, "com": 750, "infirmerie": 800}
        self.modules[self.panne] = 300
        self.fuite = True
        self.air = 560
        self.pieces = S.PIECES
        self.freinage = 0
        self.requis = S.FREINAGE_REQUIS
        self.equipage = {
            uid: {"nom": d["nom"], "role": d["role"], "competences": dict(d["competences"]),
                  "sante": 1000, "fatigue": d["fatigue"], "stress": 200, "confiance": 550,
                  "attente": d["attente"], "attente_etat": "en cours"}
            for uid, d in S.EQUIPAGE.items()}
        self.ordres = {uid: ("repos", None, False) for uid in self.equipage}
        self.rapports = []        # ce que le bord sait du message
        self.reponse_prevue = None
        self.intention = None     # décision en préparation, modifiable
        self.decision = None      # {"choix", "quart", "retard", "vrai"} une fois appliquée
        self.rescapes = self.morts_dehors = 0
        self.liens = {(a, b): S.LIENS.get((a, b), (500, ""))[0]
                      for a in self.equipage for b in self.equipage if a != b}
        self.veilles = set()      # (veilleur, blessé) : une seule fois par paire
        self.faits = []           # (quart, uid, action faite, cible)
        self.historique = []      # ordres et intention de chaque quart, pour rejouer
        self.fin = None

    # --- Hasard adressé : même graine et mêmes ordres, même partie -------------
    def _hasard(self, *adresse):
        texte = "|".join(map(str, (self.graine, *adresse)))
        return int.from_bytes(sha256(texte.encode()).digest()[:8], "big")

    def _choix(self, nom, options):
        return options[self._hasard(nom) % len(options)]

    # --- Lecture ---------------------------------------------------------------
    def vivants(self):
        return [u for u, p in self.equipage.items() if p["sante"] > 0]

    def nom(self, uid):
        return self.equipage[uid]["nom"]

    def message_recu(self):
        return self.quart >= S.QUART_MESSAGE

    def message_ouvert(self):
        return self.message_recu() and self.decision is None and self.fin is None

    def capacite(self, uid):
        p = self.equipage[uid]
        return min(p["sante"], ECHELLE - p["fatigue"] * 3 // 4) * (ECHELLE - p["stress"] // 4) // ECHELLE

    def efficacite(self, uid, competence):
        base = self.equipage[uid]["competences"][competence] * self.capacite(uid) // ECHELLE
        return base * PERTE_BACLE // ECHELLE if self.bacle(uid) else base

    def bacle(self, uid):
        return self.equipage[uid]["confiance"] < CONFIANCE_BACLE

    def controles_restants(self):
        faits = {r["controle"] for r in self.rapports}
        return [c for c in S.CONTROLES if c not in faits]

    def avis_du_bord(self):
        """Croyance issue des seuls rapports reçus, jamais de la vérité cachée."""
        if not self.rapports:
            return 500
        pour = contre = 1000
        for r in self.rapports:
            f = r["fiabilite"]
            pour = pour * (f if r["authentique"] else ECHELLE - f)
            contre = contre * (ECHELLE - f if r["authentique"] else f)
        return clamp(pour * ECHELLE // max(1, pour + contre))

    def fiabilite(self, uid):
        return 550 + self.efficacite(uid, "signal") * self.modules["com"] // ECHELLE * 400 // ECHELLE

    def refus(self, uid):
        """Raison pour laquelle cette personne n'exécutera pas un ordre de travail."""
        p = self.equipage[uid]
        if p["fatigue"] >= FATIGUE_REFUS:
            return "ne tient plus debout"
        if p["confiance"] < CONFIANCE_REFUS:
            return "n'a plus confiance en vous"
        blesse = self.a_veiller(uid)
        return f"ne quittera pas {self.nom(blesse)}" if blesse else None

    # --- Liens : chaque évènement a une cause visible -----------------------------
    def a_veiller(self, uid):
        """Proche gravement blessé que cette personne ira veiller, quoi qu'on ordonne."""
        for autre in self.vivants():
            if (autre != uid and self.liens[uid, autre] >= LIEN_FORT and (uid, autre) not in self.veilles
                    and self.equipage[autre]["sante"] < SANTE_VEILLE):
                return autre
        return None

    def equipiers(self, uid):
        """Ceux qui réparent le même module au même quart."""
        verbe, cible, _ = self.ordres[uid]
        if verbe != "reparer" or self.refus(uid):
            return []
        return [u for u in self.vivants() if u != uid and self.ordres[u][:2] == (verbe, cible) and not self.refus(u)]

    def lien(self, a, b):
        return min(self.liens[a, b], self.liens[b, a])

    def ambiance(self, uid):
        """(facteur sur 1000, texte) dû au pire puis au meilleur lien de l'équipe."""
        equipe = self.equipiers(uid)
        if not equipe:
            return ECHELLE, None
        pire = min(equipe, key=lambda u: self.lien(uid, u))
        if self.lien(uid, pire) < LIEN_RUPTURE:
            return 600, f"dispute avec {self.nom(pire)}"
        proche = max(equipe, key=lambda u: self.lien(uid, u))
        if self.lien(uid, proche) >= LIEN_FORT:
            return 1200, f"s'entend bien avec {self.nom(proche)}"
        return ECHELLE, None

    def _rapprocher(self, a, b, points):
        """Fait évoluer le lien de a vers b ; renvoie les évènements déclenchés."""
        avant = self.lien(a, b)
        self.liens[a, b] = clamp(self.liens[a, b] + points)
        apres = self.lien(a, b)
        if avant < LIEN_RUPTURE <= apres:
            return [f"{self.nom(a)} et {self.nom(b)} ont vidé leur querelle : plus de dispute entre eux."]
        if avant < LIEN_FORT <= apres:
            return [f"{self.nom(a)} et {self.nom(b)} sont devenus proches : ils travailleront mieux ensemble."]
        return []

    def _vie_a_bord(self, effets):
        """Évènements nés des liens pendant le quart."""
        evenements = []
        for uid, e in effets.items():
            if e["fait"] == "veiller":
                autre = e["cible"]
                self.veilles.add((uid, autre))
                evenements.append(f"{self.nom(uid)} a passé le quart au chevet de {self.nom(autre)}.")
                evenements += self._rapprocher(autre, uid, 100)
            elif e["fait"] == "soigner":
                evenements += self._rapprocher(e["cible"], uid, 80)
            elif e["fait"] == "reparer":
                for autre in e["equipe"]:
                    if uid < autre and self.lien(uid, autre) < LIEN_RUPTURE:
                        raison = S.LIENS.get((uid, autre), (0, ""))[1] or S.LIENS.get((autre, uid), (0, ""))[1]
                        evenements.append(f"{self.nom(uid)} et {self.nom(autre)} se disputent devant la panne"
                                          + (f" : {raison}." if raison else "."))
                    evenements += self._rapprocher(uid, autre, 60)
        return evenements

    # --- Ordres ----------------------------------------------------------------
    def ordonner(self, uid, verbe, cible=None, piece=False):
        if self.fin:
            raise OrdreInvalide("La partie est terminée.")
        if uid not in self.equipage or self.equipage[uid]["sante"] <= 0:
            raise OrdreInvalide("Cette personne ne peut pas recevoir d'ordre.")
        if verbe not in VERBES:
            raise OrdreInvalide(f"Ordre inconnu : {verbe}.")
        if verbe in ("reparer", "tenir"):
            if cible not in S.MODULES:
                raise OrdreInvalide("Module inconnu. Choix : " + ", ".join(S.MODULES) + ".")
            if verbe == "tenir" and cible != "passerelle":
                raise OrdreInvalide("Seule la passerelle se tient ; les autres modules se réparent.")
        elif verbe == "soigner":
            if cible not in self.vivants():
                raise OrdreInvalide("Il faut le numéro d'une personne vivante à soigner.")
            if cible == uid:
                raise OrdreInvalide("On ne se soigne pas soi-même.")
        elif verbe in ("verifier", "confirmer"):
            if not self.message_ouvert():
                raise OrdreInvalide("Aucun message en attente de décision.")
            autres = [o[0] for u, o in self.ordres.items() if u != uid]
            if verbe == "verifier" and autres.count("verifier") >= len(self.controles_restants()):
                raise OrdreInvalide("Il ne reste aucun contrôle à attribuer.")
            if verbe == "confirmer":
                if self.reponse_prevue is not None or "confirmer" in autres:
                    raise OrdreInvalide("La demande de confirmation est déjà lancée.")
                if self.modules["com"] < SEUIL_CONFIRMATION:
                    raise OrdreInvalide("Transmissions trop abîmées : il faut 40 % au moins.")
        if piece:
            if verbe != "reparer":
                raise OrdreInvalide("Une pièce ne sert qu'à réparer.")
            if self._pieces_engagees(sauf=uid) >= self.pieces:
                raise OrdreInvalide("Plus de pièce disponible.")
        self.ordres[uid] = (verbe, cible if verbe in ("reparer", "tenir", "soigner") else None, bool(piece))

    def _pieces_engagees(self, sauf=None):
        return sum(o[2] for u, o in self.ordres.items() if u != sauf)

    def decider(self, choix):
        if not self.message_ouvert():
            raise OrdreInvalide("Aucun message en attente de décision.")
        if choix not in ("suivre", "ignorer", None):
            raise OrdreInvalide("Choix inconnu.")
        self.intention = choix

    # --- Prévisions : le même calcul sert à annoncer et à appliquer -------------
    def effet(self, uid):
        """Effet de l'ordre actuel, tel que le joueur peut le connaître avant d'agir."""
        verbe, cible, piece = self.ordres[uid]
        raison = self.refus(uid) if verbe != "repos" else None
        fait = "repos" if raison else verbe
        proche = self.a_veiller(uid)
        if proche and (raison is None or raison.startswith("ne quittera")):
            fait = "veiller"
        facteur, ambiance = self.ambiance(uid)
        e = {"demande": verbe, "fait": fait, "cible": proche if fait == "veiller" else cible if not raison else None,
             "ambiance": ambiance, "equipe": self.equipiers(uid),
             "piece": piece and not raison, "refus": raison, "gain": 0, "fatigue": S.EFFORT.get(fait, -350)}
        if fait == "veiller":
            e["gain"], e["fatigue"] = 60, -150
        if fait == "reparer":
            gain = self.efficacite(uid, "technique") * 300 // ECHELLE * facteur // ECHELLE
            e["gain"] = gain * 8 // 5 + 40 if piece else gain
        elif fait == "tenir":
            e["gain"] = self.efficacite(uid, "pilotage")
        elif fait == "verifier":
            e["gain"] = self.fiabilite(uid)
        elif fait == "soigner":
            e["gain"] = self.efficacite(uid, "soin") * (500 + self.modules["infirmerie"] // 2) // ECHELLE * 350 // ECHELLE
        return e

    def bilan_choix(self, choix, vrai):
        """Effets annoncés d'un choix dans une hypothèse. Ne révèle pas la vérité."""
        m = S.MESSAGES[self.message]
        effets = deepcopy(m[f"{choix}_{'vrai' if vrai else 'faux'}"])
        if choix == "suivre":
            for cle, v in m["suivre"].items():
                if cle == "modules":
                    for mod, d in v.items():
                        effets.setdefault("modules", {})[mod] = effets.get("modules", {}).get(mod, 0) + d
                else:
                    effets[cle] = effets.get(cle, 0) + v
            retard = max(0, self.quart - S.QUART_MESSAGE) * m["retard"]
            if retard:
                effets["freinage"] = effets.get("freinage", 0) + retard
        return effets

    def prevoir(self):
        """État du vaisseau en fin de quart si les ordres restent tels quels.

        Les effets du message en sont exclus : on ne peut pas les prévoir.
        """
        copie = deepcopy(self)
        copie._executer_ordres()
        copie._vaisseau()
        copie._corps()
        return copie

    def arrivee_estimee(self):
        """Quart d'arrivée au rythme prévu, décision préparée comprise."""
        futur = self.prevoir()
        rythme = futur.freinage - self.freinage
        requis = self.requis
        if self.intention == "suivre":
            m = S.MESSAGES[self.message]
            requis += m["suivre"].get("freinage", 0) + max(0, self.quart - S.QUART_MESSAGE) * m["retard"]
        if rythme <= 0:
            return None
        return self.quart - 1 + max(1, -(-(requis - self.freinage) // rythme))

    # --- Déroulement d'un quart -------------------------------------------------
    def jouer_quart(self):
        if self.fin:
            raise OrdreInvalide("La partie est terminée.")
        self.historique.append((dict(self.ordres), self.intention))
        r = {"quart": self.quart, "equipage": [], "vaisseau": [], "message": [], "attentes": [], "alertes": [], "liens": []}
        r["equipage"] = self._executer_ordres()
        r["liens"] = self._vie_a_bord({e["uid"]: e for e in r["equipage"]})
        r["vaisseau"] = self._vaisseau()
        r["alertes"] += self._corps()
        r["message"], alertes = self._appliquer_decision()
        r["alertes"] += alertes
        r["attentes"] = self._attentes()
        self._terminer_si_besoin()
        self.quart += 1
        if self.fin is None and self.reponse_prevue == self.quart and self.decision is None:
            self.rapports.append({"controle": "confirmation", "source": S.MESSAGES[self.message]["de"],
                                  "nature": "observé", "authentique": self._vrai, "fiabilite": 999,
                                  "quart": self.quart})
        self._nettoyer_ordres()
        return r

    def _executer_ordres(self):
        effets = {u: self.effet(u) for u in self.vivants()}
        lignes, self._pilotage = [], 0
        for uid, e in effets.items():
            p, cible = self.equipage[uid], e["cible"]
            avant = apres = None
            if e["fait"] == "reparer":
                avant = self.modules[cible]
                self.modules[cible] = apres = clamp(avant + e["gain"])
                if e["piece"]:
                    self.pieces -= 1
            elif e["fait"] == "tenir":
                self._pilotage = max(self._pilotage, e["gain"])
            elif e["fait"] in ("soigner", "veiller"):
                soigne = self.equipage[cible]
                avant = soigne["sante"]
                soigne["sante"] = apres = clamp(avant + e["gain"])
                soigne["stress"] = clamp(soigne["stress"] - 100)
            elif e["fait"] == "verifier":
                e["rapport"] = self._controler(uid, e["gain"])
            elif e["fait"] == "confirmer":
                self.reponse_prevue = self.quart + S.DELAI_REPONSE
            else:
                p["sante"] = clamp(p["sante"] + 30)
            fatigue = p["fatigue"]
            p["fatigue"] = clamp(fatigue + e["fatigue"])
            self.faits.append((self.quart, uid, e["fait"], cible))
            lignes.append({**e, "uid": uid, "avant": avant, "apres": apres,
                           "fatigue_avant": fatigue, "fatigue_apres": p["fatigue"]})
        return lignes

    def _controler(self, uid, fiabilite):
        controle = self.controles_restants()[0]
        juste = self._hasard("controle", controle, uid, self.quart) % ECHELLE < fiabilite
        rapport = {"controle": controle, "source": self.nom(uid), "nature": "déclaré",
                   "authentique": self._vrai if juste else not self._vrai,
                   "fiabilite": fiabilite, "quart": self.quart}
        self.rapports.append(rapport)
        return rapport

    def _vaisseau(self):
        lignes = []
        reacteur, vie = self.modules["reacteur"], self.modules["vie"]
        # La survie a besoin de courant : sous 50 % de réacteur, il s'essouffle.
        production = 145 * vie // ECHELLE * min(ECHELLE, reacteur * 2) // ECHELLE
        consommation = 20 * len(self.vivants()) + 10 * self.rescapes
        avant = self.air
        self.air = clamp(avant + production - consommation)
        lignes.append({"quoi": "air", "avant": avant, "apres": self.air,
                       "cause": f"{pct(production)} produits, {pct(consommation)} respirés"})
        avant = self.freinage
        conduite = 550 + self._pilotage * 450 * self.modules["passerelle"] // (ECHELLE * ECHELLE)
        self.freinage += 185 * reacteur // ECHELLE * conduite // ECHELLE
        lignes.append({"quoi": "freinage", "avant": avant, "apres": self.freinage,
                       "cause": f"réacteur à {pct(reacteur)}, passerelle "
                                + ("tenue" if self._pilotage else "sans pilote")})
        if self.fuite and self.modules[self.panne] >= SEUIL_PANNE:
            self.fuite = False
            lignes.append({"quoi": "panne", "avant": 1, "apres": 0, "cause": "colmatée"})
        for cle in self.modules:
            perte = 90 if self.fuite and cle == self.panne else 25
            self.modules[cle] = clamp(self.modules[cle] - perte)
        return lignes

    def _corps(self):
        alertes = []
        danger = max(300 if self.fuite else 0, ECHELLE - self.air * 2)
        for uid in self.vivants():
            p = self.equipage[uid]
            if self.air < 250:
                perte = 60 + (250 - self.air) * 4
                p["sante"] = clamp(p["sante"] - perte)
                alertes.append(f"{p['nom']} manque d'air : santé -{pct(perte)}.")
            p["stress"] = relax(p["stress"], max(p["fatigue"], danger, ECHELLE - p["sante"]), 300)
            if p["sante"] == 0:
                alertes.append(f"{p['nom']} meurt.")
        return alertes

    def _appliquer_decision(self):
        if not self.message_ouvert():
            return [], []
        choix, subi = self.intention, False
        if choix is None:
            if self.quart < S.QUART_LIMITE:
                return [], []
            choix, subi = "ignorer", True
        effets = self.bilan_choix(choix, self._vrai)
        self.decision = {"choix": choix, "quart": self.quart, "vrai": self._vrai, "subi": subi,
                         "avis": self.avis_du_bord(), "effets": effets,
                         "mensonge": self._mensonge,
                         "verifie": any(r["quart"] < self.quart or r["nature"] == "observé" for r in self.rapports)}
        self.intention = None
        lignes, alertes = [S.MESSAGES[self.message]["recits"][f"{choix}_{'vrai' if self._vrai else 'faux'}"]], []
        self.requis += effets.get("freinage", 0)
        self.air = clamp(self.air + effets.get("air", 0))
        self.pieces = max(0, self.pieces + effets.get("pieces", 0))
        self.rescapes += effets.get("rescapes", 0)
        self.morts_dehors += effets.get("morts_dehors", 0)
        for cle, d in effets.get("modules", {}).items():
            self.modules[cle] = clamp(self.modules[cle] + d)
        for uid in self.vivants():
            p = self.equipage[uid]
            p["confiance"] = clamp(p["confiance"] + effets.get("confiance", 0))
        if effets.get("blessure") and self.vivants():
            uid = self._choix("blessure", self.vivants())
            p = self.equipage[uid]
            p["sante"] = clamp(p["sante"] - effets["blessure"])
            self.decision["blesse"] = uid
            alertes.append(f"{p['nom']} est touché·e : santé -{pct(effets['blessure'])}."
                           + (" Blessure mortelle." if p["sante"] == 0 else ""))
        return lignes, alertes

    # --- Attentes de l'équipage -------------------------------------------------
    def _attente_tenue(self, uid):
        cle = self.equipage[uid]["attente"][0]
        miens = [f for f in self.faits if f[1] == uid]
        if cle == "repos":
            return any(f[2] in ("repos", "veiller") for f in miens)
        if cle == "reacteur":
            return any(f[2:] == ("reparer", "reacteur") for f in miens)
        if cle == "pilotage":
            return sum(f[2] == "tenir" for f in miens) >= 2
        if cle == "binome":
            return any(f[2] not in ("repos", "veiller") and any(g[0] == f[0] and g[1] != uid and g[2:] == f[2:] for g in self.faits)
                       for f in miens)
        if cle == "verification":
            return bool(self.decision and self.decision["verifie"])
        return False  # « sante » ne se juge qu'à l'échéance

    def _attentes(self):
        resultats = []
        for uid in self.vivants():
            p = self.equipage[uid]
            cle, limite, texte = p["attente"]
            if p["attente_etat"] != "en cours":
                continue
            tenue = self._attente_tenue(uid)
            if cle == "sante" and self.quart >= limite:
                tenue = all(q["sante"] >= 600 for q in self.equipage.values())
            rate = self.quart >= limite or (cle == "verification" and self.decision is not None)
            if not tenue and not rate:
                continue
            p["attente_etat"] = "tenue" if tenue else "déçue"
            avant = p["confiance"]
            p["confiance"] = clamp(avant + (150 if tenue else -200))
            p["stress"] = clamp(p["stress"] + (-100 if tenue else 150))
            resultats.append({"uid": uid, "tenue": tenue, "texte": texte,
                              "avant": avant, "apres": p["confiance"]})
        return resultats

    # --- Fin de partie ------------------------------------------------------------
    def _terminer_si_besoin(self):
        if not self.vivants():
            self.fin = "perdus"
        elif self.freinage >= self.requis and not self.message_ouvert():
            self.fin = "arrivee"
        elif self.quart >= S.QUARTS_MAX:
            self.fin = "derive"

    def _nettoyer_ordres(self):
        """Les ordres durent d'un quart à l'autre, sauf ceux devenus sans objet."""
        for uid, (verbe, cible, _) in list(self.ordres.items()):
            perime = (self.equipage[uid]["sante"] <= 0 or verbe == "confirmer"
                      or (verbe == "verifier" and (not self.message_ouvert() or not self.controles_restants()))
                      or (verbe == "soigner" and self.equipage[cible]["sante"] in (0, ECHELLE))
                      or (verbe == "reparer" and self.modules[cible] >= 980))
            self.ordres[uid] = ("repos", None, False) if perime else (verbe, cible, False)

    def autre_choix(self):
        """Rejoue la partie avec les mêmes ordres et la décision inverse.

        Si la partie rejouée dure plus longtemps, les derniers ordres continuent.
        """
        if not self.fin or not self.decision:
            return None
        inverse = "ignorer" if self.decision["choix"] == "suivre" else "suivre"
        p = Partie(self.graine, self.panne, self.message, self._vrai)
        while not p.fin:
            i = min(p.quart, len(self.historique)) - 1
            for uid, (verbe, cible, piece) in self.historique[i][0].items():
                for ordre in ((verbe, cible, piece), (verbe, cible, False), ("repos", None, False)):
                    try:
                        p.ordonner(uid, *ordre)
                        break
                    except OrdreInvalide:
                        continue
            if p.quart == self.decision["quart"]:
                p.decider(inverse)
            p.jouer_quart()
        return p
