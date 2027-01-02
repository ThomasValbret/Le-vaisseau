import json
import unittest
from copy import deepcopy
from collections import deque
from http.client import HTTPConnection
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread

from chantier.carriere import Carriere
from tests.strategies import jouer_auto
from vaisseau.moteur import Partie
from vaisseau.plan import GRILLE, SALLES, places
from vaisseau.sauvegarde import SauvegardeIllisible, armer, lire_plan
from vaisseau.serveur import DEPART, creer_serveur
from vaisseau.jeu import Jeu
from vaisseau.combat import Combat, executer_combat
from vaisseau.interface import executer, simplifier
from vaisseau.moteur import OrdreInvalide
from vaisseau.vue import vue_combat
import secrets
from vaisseau.vue import plan, vue_vaisseau


class Session:
    """Une partie et, au besoin, un exercice de combat sur une copie du vaisseau."""

    def __init__(self, graine=None, bord=None):
        self.partie = Partie(graine or secrets.token_hex(3))
        self.combat, self.bord = None, bord   # bord : sauvegarde du chantier à emmener à l'exercice

    def etat(self, texte="", erreur=False):
        return {"texte": texte, "erreur": erreur, "vaisseau": vue_vaisseau(self.partie),
                "combat": vue_combat(self.combat) if self.combat else None}

    def decrire_bord(self):
        try:
            return armer(self.bord)[2] if self.bord else None
        except SauvegardeIllisible as erreur:
            return {"nom": Path(self.bord).stem, "resume": str(erreur)}

    def commander(self, ligne):
        mots = simplifier(ligne).split()
        try:
            if mots and mots[0] == "nouvelle":
                self.partie, self.combat = Partie(mots[1] if len(mots) > 1 else secrets.token_hex(3)), None
                return self.etat("Nouvelle partie.")
            if mots and mots[0] == "combat":
                if not self.partie.vivants():
                    raise OrdreInvalide("Il n'y a plus personne pour combattre.")
                if self.bord:
                    partie, options, vaisseau = armer(self.bord)
                    self.combat = Combat(partie, *mots[1:4], **options)
                    return self.etat(f"Exercice avec {vaisseau['nom']} : {vaisseau['resume']}.")
                self.combat = Combat(deepcopy(self.partie), *mots[1:5])
                return self.etat("Exercice de combat : il se joue sur une copie de votre vaisseau.")
            if mots and mots[0] == "retour":
                self.combat = None
                return self.etat("Retour au vaisseau. L'exercice n'a rien changé.")
            if self.combat:
                return self.etat(executer_combat(self.combat, mots))
            return self.etat(executer(self.partie, ligne)[0].strip())
        except (OrdreInvalide, SauvegardeIllisible) as erreur:
            return self.etat(f"Impossible : {erreur} Rien n'a changé.", True)


class Plan(unittest.TestCase):
    def test_toutes_les_places_sont_reliees(self):
        self.assertEqual(len({len(l) for l in GRILLE}), 1)
        vus, file = {(23, 7)}, deque([(23, 7)])
        while file:
            x, y = file.popleft()
            for n in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if n not in vus and GRILLE[n[1]][n[0]] in ".+s":
                    vus.add(n)
                    file.append(n)
        for cle in SALLES:
            self.assertEqual(len(set(places(cle))), 6)
            self.assertLessEqual(set(places(cle)), vus, cle)

    def test_le_pont_a_le_format_d_un_vaisseau_construit(self):
        with TemporaryDirectory() as dossier:
            fichier = Path(dossier) / "pont.json"
            fichier.write_text(json.dumps(plan()), encoding="utf-8")
            pont = lire_plan(fichier)["plan"]
        self.assertEqual({t["compartiment"] for t in pont["tuiles"]} - {None}, set(range(len(pont["compartiments"]))))
        champs = set(lire_plan(None)["plan"]["tuiles"][0]) - {"symbole"}
        self.assertEqual(set(pont["tuiles"][0]), champs)

    def test_un_fichier_abime_est_refuse_en_clair(self):
        bon = Carriere("parole").exporter()
        def tuile(cle, valeur):
            return lambda d: d["vaisseau"]["tuiles"][0].update({cle: valeur})
        cas = [tuile("x", 9999), tuile("couche", "cave"), tuile("compartiment", 99), tuile("etat", "neuf"), tuile("nom", None),
               lambda d: d["vaisseau"].update(version=2), lambda d: d["vaisseau"].pop("tuiles"), lambda d: d.update(vaisseau=[])]
        with TemporaryDirectory() as dossier:
            fichier = Path(dossier) / "v.json"
            for i, casser in enumerate(cas):
                d = deepcopy(bon)
                casser(d)
                fichier.write_text(json.dumps(d), encoding="utf-8")
                with self.assertRaises(SauvegardeIllisible, msg=i):
                    lire_plan(fichier)
            fichier.write_text("{", encoding="utf-8")
            self.assertRaises(SauvegardeIllisible, lire_plan, fichier)
            self.assertRaises(SauvegardeIllisible, lire_plan, Path(dossier) / "absent.json")


class Vue(unittest.TestCase):
    def test_la_page_ne_recoit_pas_la_verite_cachee(self):
        vues = []
        for vrai in (True, False):
            p = Partie("x", "vie", "detresse", vrai)
            p.jouer_quart()
            vues.append(json.dumps(vue_vaisseau(p), ensure_ascii=False))
        self.assertEqual(*vues)

    def test_chaque_choix_propose_est_accepte(self):
        s = Session("choix")
        s.commander("fin")
        for q in s.etat()["vaisseau"]["equipage"]:
            for choix in q["choix"]:
                r = s.commander(choix["commande"])
                self.assertFalse(r["erreur"], choix)
                self.assertEqual(r["vaisseau"]["equipage"][q["uid"] - 1]["ordre"], choix["texte"])
            s.commander(f"{q['uid']} repos")

    def test_vue_en_fin_de_partie(self):
        for politique in ("suivre", "passif"):
            v = vue_vaisseau(jouer_auto(Partie("fin", "reacteur"), politique))
            self.assertTrue(v["epilogue"])

    def test_l_exercice_ne_change_pas_la_partie(self):
        s = Session("ex")
        avant = s.etat()["vaisseau"]
        s.commander("combat reseau aucune")
        for _ in range(12):
            s.commander("fin")
        self.assertTrue(s.etat()["combat"]["fin"])
        self.assertEqual(s.commander("retour")["vaisseau"], avant)
        self.assertTrue(s.commander("combat magie aucune")["erreur"])


class Serveur(unittest.TestCase):
    def setUp(self):
        self.jeu = Jeu(graine="web")
        self.serveur = creer_serveur(jeu=self.jeu)
        self.port = self.serveur.server_address[1]
        Thread(target=self.serveur.serve_forever, daemon=True).start()
        self.addCleanup(self.serveur.server_close)
        self.addCleanup(self.serveur.shutdown)

    def demander(self, methode, chemin, corps=None, **entetes):
        c = HTTPConnection("127.0.0.1", self.port, timeout=60)
        self.addCleanup(c.close)
        c.request(methode, chemin, corps, entetes)
        r = c.getresponse()
        return r.status, r.read().decode()

    def test_page_etat_et_commande(self):
        self.assertIn("<canvas", self.demander("GET", "/")[1])
        self.assertIn("class Rendu", self.demander("GET", "/rendu.js")[1])
        self.assertEqual(self.demander("GET", "/plan")[0], 404)
        self.assertEqual(json.loads(self.demander("GET", "/etat")[1])["instant"], self.jeu.etat()["instant"])
        self.assertIn("jeu.js", self.demander("GET", "/")[1])
        self.assertEqual(self.demander("GET", "/page.html")[0], 404)
        etat = json.loads(self.demander("GET", "/etat")[1])
        commande = dict(type="ligne", ligne="etat", revision=etat["revision"], session_temps=etat["session_temps"])
        code, corps = self.demander("POST", "/commande", json.dumps(commande))
        self.assertEqual((code, json.loads(corps)["refus"]), (200, None))

    def test_refuse_les_autres_sites_et_les_requetes_illisibles(self):
        depart = self.jeu.etat()["instant"]
        fin = json.dumps({"type": "ligne", "ligne": "partir"})
        self.assertEqual(self.demander("POST", "/commande", fin, Origin="https://exemple.fr")[0], 403)
        self.assertEqual(self.demander("GET", "/etat", Host="exemple.fr")[0], 403)
        for corps in ("", "{", "[]", '3', "x" * 20000):
            self.assertEqual(self.demander("POST", "/commande", corps)[0], 400, corps[:20])
        self.assertEqual(json.loads(self.demander("GET", "/etat")[1])["instant"], depart)
        self.assertIsNone(self.jeu.c.mission)


class VaisseauAuCombat(unittest.TestCase):
    def setUp(self):
        dossier = TemporaryDirectory()
        self.addCleanup(dossier.cleanup)
        self.fichier = Path(dossier.name) / "partie.json"

    def sauver(self, tuiles=(), effets=None, postes=None):
        """Une vraie sauvegarde du chantier, à laquelle on ajoute de l'équipement."""
        c = Carriere("combat")
        d = c.exporter()
        d["vaisseau"]["tuiles"] += [{"x": 0, "y": i, "couche": "equipement", "type": t, "nom": t, "symbole": "?", "materiau": "acier",
                                     "etat": 1000, "compartiment": None, "franchissable": False} for i, t in enumerate(tuiles)]
        d["vaisseau"]["effets"] = effets or {}
        d["postes"].update(postes or {})
        self.fichier.write_text(json.dumps(d), encoding="utf-8")
        return c

    def test_le_vaisseau_de_depart_arrive_tel_quel(self):
        c = self.sauver()
        p, options, _ = armer(self.fichier)
        self.assertEqual([q["nom"] for q in p.equipage.values()], list(c.equipage))
        self.assertEqual(set(p.modules.values()), {1000})
        self.assertEqual((options["drones"], options["cyber"], options["bouclier"], options["tourelles"]), (2, "aucun", False, 1))

    def test_l_equipement_et_les_postes_comptent(self):
        self.sauver(["hangar", "hangar", "arme", "bouclier", "antimissile"], postes={"equipe_rouge": "Tomas"})
        o = armer(self.fichier)[1]
        self.assertEqual((o["drones"], o["tourelles"], o["bouclier"], o["antimissiles"], o["cyber"]), (6, 2, True, 20, "hacker"))
        self.assertEqual(o["missiles"], 24)
        self.sauver(["lance_missiles"], effets={"missiles": 50})
        self.assertEqual(armer(self.fichier)[1]["missiles"], 54)
        self.sauver(["baie_intrusion"], postes={"equipe_rouge": "Tomas"})
        self.assertEqual(armer(self.fichier)[1]["cyber"], "equipe_rouge")

    def test_l_exercice_va_au_bout_et_ne_touche_pas_la_sauvegarde(self):
        self.sauver(effets={"tir": 40, "manoeuvre": -60})
        avant = self.fichier.read_bytes()
        s = Session("ex", self.fichier)
        etat = s.commander("combat fusion militaire chasseur")
        while not etat["combat"]["fin"]:
            self.assertFalse(s.commander("ia")["erreur"])
            etat = s.commander("fin")
        self.assertEqual(self.fichier.read_bytes(), avant)
        self.assertTrue(s.commander("combat fusion militaire lune")["erreur"])
        self.fichier.write_text("{", encoding="utf-8")
        self.assertTrue(s.commander("combat")["erreur"])

    def test_un_plan_sans_equipage_est_refuse(self):
        self.fichier.write_text(json.dumps(plan()), encoding="utf-8")
        self.assertRaises(SauvegardeIllisible, armer, self.fichier)


class ServeurDePlan(Serveur):
    """Mêmes gardes, sans partie : la page suit le fichier."""
    test_page_etat_et_commande = test_refuse_les_autres_sites_et_les_requetes_illisibles = None

    def setUp(self):
        dossier = TemporaryDirectory()
        self.addCleanup(dossier.cleanup)
        self.fichier = Path(dossier.name) / "essai.json"
        self.fichier.write_text(json.dumps({**Carriere("parole").exporter(), "nom": "La Parole"}), encoding="utf-8")
        self.serveur = creer_serveur(0, fichier=self.fichier)
        self.port = self.serveur.server_address[1]
        Thread(target=self.serveur.serve_forever, daemon=True).start()
        self.addCleanup(self.serveur.server_close)
        self.addCleanup(self.serveur.shutdown)

    def test_sans_fichier_on_sert_le_vaisseau_de_depart(self):
        serveur = creer_serveur(0, fichier=DEPART)
        self.port = serveur.server_address[1]
        Thread(target=serveur.serve_forever, daemon=True).start()
        self.addCleanup(serveur.server_close)
        self.addCleanup(serveur.shutdown)
        d = json.loads(self.demander("GET", "/plan")[1])
        self.assertEqual(d["nom"], "La Parole")
        self.assertEqual(d["plan"], json.loads(json.dumps(Carriere("parole").vaisseau.exporter())))

    def test_le_plan_est_relu_et_aucune_commande_ne_passe(self):
        d = json.loads(self.demander("GET", "/plan")[1])
        self.assertEqual((d["nom"], bool(d["equipage"])), ("La Parole", True))
        self.assertEqual(self.demander("GET", "/etat")[0], 404)
        self.assertEqual(self.demander("POST", "/commande", '{"ligne": "fin"}')[0], 403)
        self.assertEqual(self.demander("GET", "/plan", Host="exemple.fr")[0], 403)
        self.fichier.write_text("{", encoding="utf-8")
        code, corps = self.demander("GET", "/plan")
        self.assertEqual(code, 422)
        self.assertIn("n'est pas un vaisseau", json.loads(corps)["erreur"])


if __name__ == "__main__":
    unittest.main()
