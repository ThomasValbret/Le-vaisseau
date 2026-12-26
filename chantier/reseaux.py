"""Réseaux constructibles : graphe commun, lois réduites et déclarées.

Un câble de quelques centimètres n'occupe pas un cube plein de 50 cm.
Deux objets proches ne sont pas raccordés d'office.
Sans infrastructure enregistrée, le bilan historique de bus reste le modèle simple.

Ce module n'importe ni la carrière, ni *La Parole*, ni Qt.
"""

from math import isfinite

DOMAINES = ("electricite", "liquide", "gaz", "donnees", "thermique")
SORTES = ("cable", "conduite", "vanne", "interrupteur", "raccord", "traversee", "support")
MODELE = "bilan reduit : debit borne, puissance de bus, compartiment homogene pour l'air"


def _id(prefixe, n):
    return f"{prefixe}-{n}"


class Reseau:
    def __init__(self):
        self.suite = 1
        self.ports = {}
        self.segments = {}
        self.liaisons = {}
        self.rejets = []

    def _suivant(self, prefixe):
        uid = _id(prefixe, self.suite)
        self.suite += 1
        return uid

    def ajouter_port(self, proprietaire, domaine, sens="bidirectionnel", position=(0.0, 0.0, 0.0),
                    orientation=(0, 0, 1), debit_max=1.0, compatible=None):
        if domaine not in DOMAINES:
            raise ValueError("Domaine de port inconnu")
        uid = self._suivant("port")
        self.ports[uid] = {
            "id": uid,
            "proprietaire": proprietaire,
            "domaine": domaine,
            "sens": sens,
            "position": tuple(float(x) for x in position),
            "orientation": tuple(orientation),
            "debit_max": float(debit_max),
            "compatible": tuple(compatible or (domaine,)),
        }
        return uid

    def ajouter_segment(self, sorte, domaine, de, vers, longueur_m, diametre_m, masse_kg,
                       materiau="cuivre", debit_max=1.0, etat=1000):
        if sorte not in SORTES:
            raise ValueError("Sorte d'infrastructure inconnue")
        if domaine not in DOMAINES:
            raise ValueError("Domaine inconnu")
        if de not in self.ports or vers not in self.ports:
            raise ValueError("Port inconnu")
        if self.ports[de]["domaine"] != domaine or self.ports[vers]["domaine"] != domaine:
            raise ValueError("Raccord incompatible")
        if not all(isfinite(x) and x > 0 for x in (longueur_m, diametre_m, masse_kg, debit_max)):
            raise ValueError("Geometrie ou masse invalide")
        uid = self._suivant("seg")
        self.segments[uid] = {
            "id": uid,
            "sorte": sorte,
            "domaine": domaine,
            "de": de,
            "vers": vers,
            "longueur_m": float(longueur_m),
            "diametre_m": float(diametre_m),
            "masse_kg": float(masse_kg),
            "materiau": materiau,
            "debit_max": float(debit_max),
            "etat": int(etat),
            "ouvert": True,
            "contenu_kg": 0.0,
            "adresse": None,
            "region": None,
            "traversee": sorte == "traversee",
        }
        return uid

    def placer(self, uid, adresse, region=None):
        if uid not in self.segments:
            raise ValueError("Segment inconnu")
        self.segments[uid]["adresse"] = tuple(int(x) for x in adresse)
        if region is not None:
            self.segments[uid]["region"] = tuple(region)

    def traversee_presente(self, region):
        region = tuple(region)
        for seg in self.segments.values():
            if seg.get("traversee") and seg["etat"] >= 300 and tuple(seg.get("region") or ()) == region:
                return True
        return False

    def relier(self, a, b):
        """Liaison directe enregistrée. Pas de tuyau fictif de longueur nulle."""
        if a not in self.ports or b not in self.ports:
            raise ValueError("Port inconnu")
        if self.ports[a]["domaine"] != self.ports[b]["domaine"]:
            raise ValueError("Raccord incompatible")
        uid = self._suivant("lien")
        self.liaisons[uid] = {"id": uid, "a": a, "b": b, "domaine": self.ports[a]["domaine"], "ouvert": True}
        return uid

    def ouvrir(self, uid, ouvert):
        if uid in self.segments:
            self.segments[uid]["ouvert"] = bool(ouvert)
            return
        if uid in self.liaisons:
            self.liaisons[uid]["ouvert"] = bool(ouvert)
            return
        raise ValueError("Organe inconnu")

    def detruire_segment(self, uid):
        if uid not in self.segments:
            raise ValueError("Segment inconnu")
        self.segments[uid]["etat"] = 0
        self.segments[uid]["ouvert"] = False

    def _voisins(self, domaine):
        graphe = {p: set() for p, fiche in self.ports.items() if fiche["domaine"] == domaine}
        for seg in self.segments.values():
            if seg["domaine"] != domaine or not seg["ouvert"] or seg["etat"] < 300:
                continue
            graphe[seg["de"]].add(seg["vers"])
            graphe[seg["vers"]].add(seg["de"])
        for lien in self.liaisons.values():
            if lien["domaine"] != domaine or not lien["ouvert"]:
                continue
            graphe[lien["a"]].add(lien["b"])
            graphe[lien["b"]].add(lien["a"])
        return graphe

    def relies(self, a, b):
        if a not in self.ports or b not in self.ports:
            return False
        if self.ports[a]["domaine"] != self.ports[b]["domaine"]:
            return False
        graphe = self._voisins(self.ports[a]["domaine"])
        vus = {a}
        pile = [a]
        while pile:
            courant = pile.pop()
            if courant == b:
                return True
            for voisin in graphe.get(courant, ()):
                if voisin not in vus:
                    vus.add(voisin)
                    pile.append(voisin)
        return False

    def transferer(self, source, dest, demande_kg, stocks):
        """Transfert borné. Les stocks ont un seul propriétaire : le dictionnaire fourni."""
        if source not in stocks or dest not in stocks:
            raise ValueError("Stock sans proprietaire")
        if not self.relies(source, dest) and source != dest:
            # source et dest sont des identifiants de ports
            if source in self.ports and dest in self.ports and not self.relies(source, dest):
                return 0.0
        disponible = max(0.0, float(stocks[source]))
        capacite = max(0.0, float(stocks.get(dest + ":capacite", demande_kg)))
        recu = max(0.0, float(stocks[dest]))
        limite = demande_kg
        if source in self.ports and dest in self.ports:
            limite = min(limite, self.ports[source]["debit_max"], self.ports[dest]["debit_max"])
            for seg in self.segments.values():
                if {seg["de"], seg["vers"]} == {source, dest} and seg["ouvert"] and seg["etat"] >= 300:
                    limite = min(limite, seg["debit_max"])
        pris = min(max(0.0, float(demande_kg)), disponible, max(0.0, capacite - recu), limite)
        stocks[source] = disponible - pris
        stocks[dest] = recu + pris
        return pris

    def fuite(self, port, quantite_kg, stocks):
        """Retrait vers le vide, enregistré comme rejet."""
        if port not in stocks:
            raise ValueError("Stock sans proprietaire")
        pris = min(max(0.0, float(quantite_kg)), max(0.0, float(stocks[port])))
        stocks[port] = float(stocks[port]) - pris
        self.rejets.append({"port": port, "kg": pris, "destination": "vide"})
        return pris

    def masse_kg(self):
        return sum(s["masse_kg"] for s in self.segments.values() if s["etat"] >= 300)

    def present(self):
        return bool(self.segments or self.liaisons)

    def exporter(self):
        return {
            "suite": self.suite,
            "ports": dict(self.ports),
            "segments": dict(self.segments),
            "liaisons": dict(self.liaisons),
            "rejets": list(self.rejets),
            "modele": MODELE,
        }

    @classmethod
    def importer(cls, d):
        r = cls()
        if not d:
            return r
        r.suite = int(d.get("suite", 1))
        r.ports = dict(d.get("ports") or {})
        r.segments = dict(d.get("segments") or {})
        r.liaisons = dict(d.get("liaisons") or {})
        r.rejets = list(d.get("rejets") or [])
        return r


def puissance_disponible(reseau, producteur, consommateur, production_kw):
    """Si aucun câble n'est enregistré, le bus simple reste le modèle déclaré."""
    if reseau is None or not reseau.present():
        return float(production_kw)
    if reseau.relies(producteur, consommateur):
        return float(production_kw)
    return 0.0
