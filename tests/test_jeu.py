import json
import tempfile
import unittest
from pathlib import Path
from threading import Thread
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from objets.catalogue import OBJETS
from objets.drones import MODELES
from vaisseau import campagne, scenarios
from vaisseau.jeu import Jeu
from vaisseau.serveur import creer_serveur


class Bord(unittest.TestCase):
    def test_partir_marcher_arriver(self):
        j = Jeu()
        j.agir({"type": "homme", "action": "accepter"})
        e = j.agir({"type": "ligne", "ligne": "partir"})
        self.assertTrue(e["en_route"])
        for _ in range(e["mission"]["duree"] + 10):
            e = j.agir({"type": "temps", "n": 1440})
            if e.get("decision"):
                break
        self.assertTrue(e["decision"]["choix"])
        e = j.agir({"type": "ligne", "ligne": "1"})
        self.assertIsNone(e["refus"])

    def test_choisir_sa_facon_de_voler(self):
        j = Jeu()
        p = j.etat()["port"]
        self.assertTrue(p["auto"])
        autre = next(v for v in p["vols"] if not v["refus"] and not v["choisi"])
        e = j.agir({"type": "ligne", "ligne": "vol " + autre["cle"]})
        self.assertEqual(next(v for v in e["port"]["vols"] if v["choisi"])["cle"], autre["cle"])
        e = j.agir({"type": "ligne", "ligne": "partir"})
        self.assertEqual(e["mission"]["vol"], autre["texte"])
        self.assertIn("accélération", e["mission"]["phase"])   # le vaisseau part d'une station haute

    def test_choisir_ses_missiles_a_quai(self):
        j = Jeu()
        a = j.etat()["port"]["armement"]
        self.assertEqual(sum(m["nombre"] for m in a["missiles"]), a["total"])
        e = j.agir({"type": "armement", "soute": {"leurre": 5}})
        self.assertIsNone(e["refus"])
        self.assertEqual({m["cle"]: m["nombre"] for m in e["port"]["armement"]["missiles"]}, {"penetrant": a["total"] - 5, "leurre": 5})
        for faux in ({"soute": {"leurre": 99}}, {"soute": {"torpille_fission": 1}}, {"tourelles": ["canon_court"] * 2}, {"tourelles": "x"}, {"soute": {"leurre": True}}, {"soute": {"x": 1}}):
            self.assertIsNotNone(j.agir({"type": "armement", **faux})["refus"], faux)
        j.agir({"type": "ligne", "ligne": "partir"})
        self.assertIsNotNone(j.agir({"type": "armement", "soute": {}})["refus"])
        j._lancer(lambda lire, ecrire: campagne.rencontrer(j.c, "chasseur", lire, ecrire))
        self.assertEqual({m["cle"]: m["nombre"] for m in j.etat()["bataille"]["soute"]}["leurre"], 5)

    def test_dessiner_construire_et_engager_un_drone(self):
        j = Jeu()
        a = lambda faire, **k: j.agir({"type": "atelier", "faire": faire, **k})  # noqa: E731
        self.assertEqual(a("montrer")["atelier"]["chassis"], [])
        self.assertIsNotNone(a("nouveau", chassis="chassis_leger")["refus"])
        for x in OBJETS.values():
            if x.id in MODELES["garde"][1]:
                j.c.bord.etats.update(dict.fromkeys((g[0] for g in x.requis), 2))
        j.c.credits = 99999
        self.assertIsNone(a("nouveau", chassis="chassis_leger", nom="Essai")["refus"])
        self.assertIsNotNone(a("poser", id="tuyere_chimique", x=1, y=0)["refus"])      # le jet doit sortir par l'arrière
        self.assertIsNone(a("poser", id="tuyere_chimique", x=1, y=2)["refus"])
        self.assertTrue(a("montrer")["atelier"]["plan"]["problemes"])
        self.assertIsNotNone(a("construire")["refus"])
        self.assertIsNone(a("modele", id="garde")["refus"])
        self.assertIsNone(a("nommer", nom="Dogue")["refus"])
        self.assertIsNone(a("enregistrer")["refus"])
        t = next(t for _, t in j.c.vaisseau.tuiles() if t["type"] == "hangar")
        t["type"] = "soute"
        self.assertIsNotNone(a("construire")["refus"])                                  # pas de hangar
        t["type"] = "hangar"
        e = a("construire")
        self.assertIsNone(e["refus"])
        self.assertEqual(j.c.credits, 99999 - e["atelier"]["plan"]["prix"])
        self.assertEqual([x["nom"] for x in e["atelier"]["drones"]], ["Dogue"])
        for d in ({"faire": "poser"}, {"faire": "ouvrir", "nom": "x"}, {"faire": "reparer", "n": 9}, {"faire": "demonter", "n": True}, {"faire": "z", "x": 0, "y": 0}, {}):
            avant = json.dumps(j.c.exporter())
            self.assertIsNotNone(j.agir({"type": "atelier", **d})["refus"], d)
            self.assertEqual(json.dumps(j.c.exporter()), avant)
        j.agir({"type": "ligne", "ligne": "partir"})
        j._lancer(lambda lire, ecrire: campagne.rencontrer(j.c, "chasseur", lire, ecrire))
        b = j.b
        self.assertEqual([p.nom for p in b.flotte], ["Dogue"])
        b.flotte[0].pieces[0]["etat"] = 350
        b.rendre()
        j.agir({"type": "bataille", "action": "quitter"})
        self.assertEqual(j.c.vie["quarts"]["atelier"]["drones"][0]["pieces"][0]["etat"], 350)

    def test_le_plan_ne_revient_que_s_il_change(self):
        j = Jeu()
        e = j.etat()
        self.assertIn("plan", e)
        # Une nouvelle connaissance peut changer le plan public sans chantier.
        self.assertNotIn("plan", j.etat(e["empreinte"]))
        suivant = j.agir({"type": "temps", "n": 1, "plan": e["empreinte"]})
        self.assertEqual("plan" in suivant, suivant["empreinte"] != e["empreinte"])
        self.assertNotIn("plan", j.etat(suivant["empreinte"]))

    def test_les_vrais_caracteres_restent_caches(self):
        j = Jeu()
        j.agir({"type": "ligne", "ligne": "partir"})
        texte = json.dumps(j.etat()["gens"], ensure_ascii=False)
        for secret in ("confiance", "traits", "liens", "epargne", "rancune"):
            self.assertNotIn(f'"{secret}"', texte)

    def test_une_demande_absurde_est_refusee_sans_degat(self):
        j = Jeu()
        for d in ({}, [], {"type": "x"}, {"type": "temps", "n": -1}, {"type": "temps", "n": True}, {"type": "temps"}, {"type": "homme", "action": "ordonner", "nom": "Personne", "ordre": {}},
                  {"type": "homme", "action": "ordonner", "nom": "Lin", "ordre": 3}, {"type": "bataille", "action": "avancer", "n": 1}, {"type": "ligne", "ligne": "quitter"}):
            avant = json.dumps(j.c.exporter())
            self.assertIsNotNone(j.agir(d)["refus"], d)
            self.assertEqual(json.dumps(j.c.exporter()), avant, d)

    def test_sauver_et_reprendre(self):
        with tempfile.TemporaryDirectory() as dossier:
            f = Path(dossier) / "partie.json"
            j = Jeu(f)
            j.agir({"type": "ligne", "ligne": "partir"})
            j.agir({"type": "temps", "n": 90})
            j.agir({"type": "sauver"})
            self.assertEqual(Jeu(f).etat()["minute"], j.etat()["minute"])

    def test_creation_et_exercice_ne_reprennent_pas_une_sauvegarde(self):
        with tempfile.TemporaryDirectory() as dossier:
            f = Path(dossier) / "existante.json"
            j = Jeu(f)
            j.agir({"type": "sauver"})
            avant = f.read_bytes()
            j.agir({"type": "partie", "faire": "accueil"})
            for faire in ("nouvelle", "scenario"):
                with self.subTest(faire=faire):
                    e = j.agir({"type": "partie", "faire": faire, "fichier": str(f), "graine": "nouvelle"})
                    self.assertTrue(e["accueil"])
                    self.assertIn("déjà utilisé", e["refus"])
                    self.assertEqual(f.read_bytes(), avant)
            e = j.agir({"type": "partie", "faire": "reprendre", "fichier": str(f)})
            self.assertIsNone(e["refus"])
            self.assertFalse(j.accueil)
            self.assertEqual(j.c.graine, "parole")


class Amenager(unittest.TestCase):
    def test_des_sieges_poses_a_quai_font_tenir_plus_longtemps(self):
        j = Jeu()
        e = j.etat()
        sieges = next(x for x in e["port"]["amenagements"]["choix"] if x["id"] == "sieges_poussee")
        self.assertIsNone(sieges["refus"])
        self.assertIn("endurance au-delà d'un g +15", sieges["effet"])
        j.agir({"type": "ligne", "ligne": "amenager sieges_poussee"})
        apres = j.etat()
        self.assertIn("sieges_poussee", [x["id"] for x in apres["port"]["amenagements"]["bord"]])
        self.assertGreater(apres["elan"]["limite"], e["elan"]["limite"])


class Combats(unittest.TestCase):
    def test_le_temps_reprend_sans_ordre_de_cloture(self):
        from chantier import horloge as H, branle_bas as BR
        j = Jeu()
        j.agir({"type": "ligne", "ligne": "partir"})
        j._lancer(lambda lire, ecrire: campagne.rencontrer(j.c, "chasseur", lire, ecrire))
        b = j.b
        self.assertIsNotNone(b)
        self.assertFalse(b.flotte)
        BR.sonner(j.c)
        b.rendre()
        t = H.instant(j.c)
        e = j.avancer_secondes(1)
        self.assertIsNone(e["refus"])
        self.assertIsNone(j.b)
        self.assertEqual(e["mode"], "bord")
        self.assertEqual(H.instant(j.c), t + 1)
        self.assertTrue(BR.etat(j.c))
        self.assertIn("CE QUI RESTE", "\n".join(e["console"]))
        self.assertTrue(any("CE QUI RESTE" in t for t in e["journal"]))
        nombre = sum("Combat contre un " in texte for _, texte in j.c.journal)
        self.assertGreater(nombre, 0)
        self.assertIsNone(j.avancer_secondes(1)["refus"])
        self.assertEqual(H.instant(j.c), t + 2)
        self.assertEqual(nombre, sum("Combat contre un " in texte for _, texte in j.c.journal))

    def test_le_pas_partiel_de_combat_annonce_sa_duree_reelle(self):
        from chantier.horloge import instant

        j = Jeu()
        self.assertIsNone(j.agir({"type": "ligne", "ligne": "partir"})["refus"])
        j._lancer(lambda lire, ecrire: campagne.rencontrer(j.c, "chasseur", lire, ecrire))
        avant = instant(j.c)
        e = j.avancer_secondes(121)
        self.assertIsNone(e["refus"])
        self.assertEqual(e["avance"], {"demandees": 121, "jouees": 120, "restantes": 1})
        self.assertEqual(instant(j.c), avant + 120)
        e = j.agir({"type": "bataille", "action": "avancer", "n": 1})
        self.assertIsNone(e["refus"])
        self.assertEqual(e["avance"], {"demandees": 1, "jouees": 1, "restantes": 0})
        self.assertEqual(instant(j.c), avant + 121)

    def test_un_calcul_avec_drones_dehors_n_est_pas_restituable(self):
        from types import SimpleNamespace
        j = object.__new__(Jeu)
        j.b = SimpleNamespace(fin="croisement", flotte=[object()], _drones_amarres=False)
        self.assertFalse(j._calcul_restituable())
        j.b._drones_amarres = True
        self.assertTrue(j._calcul_restituable())
        j.b.fin = None
        self.assertFalse(j._calcul_restituable())

    def test_une_rencontre_se_joue_puis_laisse_ses_traces(self):
        from chantier import leurres, sante
        j = Jeu()
        j.agir({"type": "ligne", "ligne": "partir"})
        j._lancer(lambda lire, ecrire: campagne.rencontrer(j.c, "chasseur", lire, ecrire))
        lui = j.b.lui["nom"]
        e = j.etat()
        self.assertEqual(e["mode"], "bataille")
        self.assertTrue(e.get("gens"))
        self.assertTrue(e.get("bataille"))
        from chantier.horloge import instant
        avant = instant(j.c)
        e = j.agir({"type": "temps", "secondes": 1})
        self.assertIsNone(e["refus"])
        self.assertEqual(instant(j.c), avant + 1)
        self.assertIsNotNone(j.agir({"type": "bataille", "action": "quitter"})["refus"])
        # Préparer l'issue de la rencontre reproduite en CI. Le test porte sur
        # la restitution d'une défaite, quelle que soit sa durée de combat.
        for nom in (j.c.capitaine["nom"], *j.c.equipage):
            sante.declarer_deces(j.c, nom, "Défaite de la recette")
        j.b.fin = "perdu"
        e = j.etat()
        self.assertFalse(e["commandement_disponible"])
        self.assertEqual(e["gens"], [])
        self.assertIn("indisponible", j.agir({"type": "bataille", "action": "quitter"})["refus"])

        leurre = leurres.lancer(j.c, (0, 1, 0), {"niveau": "simple", "nombre": 1})
        avant, position = instant(j.c), list(leurre["p"])
        e = j.avancer_secondes(1)
        self.assertIsNone(e["refus"])
        self.assertEqual(e["mode"], "bord")
        self.assertEqual(e["gens"], [])
        self.assertFalse(j.c.equipage)
        self.assertFalse(j.c._encore_la(j.c.capitaine["nom"]))
        self.assertEqual((instant(j.c), leurre["instant"]), (avant + 1, avant + 1))
        self.assertNotEqual(leurre["p"], position)
        self.assertFalse(any(f"Combat contre un {lui}" in t for t in e["journal"]))
        trace = f"Combat contre un {lui}"
        self.assertEqual(sum(trace in t for _, t in j.c.journal), 1)
        self.assertFalse(any("s'amarre" in t for t in e["console"]))
        with tempfile.TemporaryDirectory() as dossier:
            fichier = Path(dossier) / "après la défaite.json"
            self.assertIsNone(j.agir({"type": "sauver", "fichier": str(fichier)})["refus"])
            reprise = Jeu(fichier)
        self.assertIsNone(reprise.b)
        self.assertIsNone(reprise.avancer_secondes(1)["refus"])
        self.assertEqual(instant(reprise.c), avant + 2)
        self.assertEqual(sum(trace in t for _, t in reprise.c.journal), 1)

    def test_la_defaite_avec_equipage_ne_cree_pas_un_abordage(self):
        from chantier.horloge import instant
        from vaisseau.rencontres import pilleur

        j = Jeu()
        self.assertIsNone(j.agir({"type": "ligne", "ligne": "partir"})["refus"])
        j._lancer(lambda lire, ecrire: campagne.rencontrer(j.c, "chasseur", lire, ecrire))
        self.assertTrue(pilleur(j.c, j.b._a.gabarit))
        effectif = set(j.c.equipage)
        self.assertTrue(effectif)
        avant = instant(j.c)
        j.b.fin = "perdu"
        e = j.avancer_secondes(1)
        self.assertIsNone(e["refus"])
        self.assertEqual(e["mode"], "bord")
        self.assertIsNone(j.a)
        self.assertEqual(instant(j.c), avant + 1)
        self.assertEqual(set(j.c.equipage), effectif)
        self.assertTrue(any("Combat contre un " in t for _, t in j.c.journal))
        self.assertFalse(any("s'amarre" in t for t in e["console"]))

    def test_changer_de_vol_en_route(self):
        j = Jeu()
        j.agir({"type": "homme", "action": "accepter"})
        j.agir({"type": "ligne", "ligne": "partir"})
        m = j.agir({"type": "temps", "n": 1440})["mission"]
        self.assertTrue(any(v["actuel"] for v in m["suites"]))
        autre = next(v for v in m["suites"] if not v["refus"] and not v["actuel"])
        e = j.agir({"type": "ligne", "ligne": "vol " + autre["cle"]})
        self.assertIsNone(e["refus"])
        self.assertEqual([v["cle"] for v in e["mission"]["suites"] if v["actuel"]], [autre["cle"]])
        self.assertEqual(j.c.vie["quarts"]["voyage"]["jours"], e["mission"]["duree"] - e["mission"]["jours"])

    def test_la_carte_suit_l_heure_et_ne_change_rien(self):
        j = Jeu()
        self.assertNotIn("carte", j.etat())
        avant = json.dumps(j.c.exporter(), sort_keys=True, default=str)
        a = j.agir({"type": "carte", "ouvrir": True})["carte"]
        b = j.agir({"type": "carte", "ouvrir": True, "dans": 100})["carte"]
        self.assertEqual(avant, json.dumps(j.c.exporter(), sort_keys=True, default=str))
        mars = [next((x["x"], x["y"]) for x in c["astres"] if x["id"] == "mars") for c in (a, b)]
        self.assertNotEqual(*mars)
        for faux in (-1, 5000, "demain", True):
            self.assertTrue(j.agir({"type": "carte", "ouvrir": True, "dans": faux})["refus"])
        j.agir({"type": "ligne", "ligne": "partir"})
        c = j.agir({"type": "carte", "ouvrir": True})["carte"]
        self.assertTrue(c["bord"]["trace"])
        self.assertIsNone(c["bord"]["port"])
        self.assertNotIn("carte", j.agir({"type": "carte", "ouvrir": False}))

    def test_les_deux_vues_s_ouvrent_en_voyage_comme_au_combat(self):
        j = Jeu(graine="parole")
        scenarios.appliquer(j, "voyage")
        self.assertNotIn("alentours", j.etat())
        pres = j.agir({"type": "alentours"})["alentours"]
        proche = next(n for n in pres["contacts"] if n["a_vue"])
        j.agir({"type": "carte", "ouvrir": True})
        r = j.agir({"type": "ligne", "ligne": f"attaquer {proche['id']}"})
        self.assertEqual(r["mode"], "bataille")
        self.assertIn("carte", r, "la carte du système reste ouverte pendant le combat")
        self.assertNotIn("alentours", r, "la vue tactique est alors celle du combat")
        self.assertTrue(j.agir({"type": "ligne", "ligne": "approches taire"})["refus"])
        self.assertNotIn("carte", j.agir({"type": "carte", "ouvrir": False}))

    def test_un_abordage_se_joue_sur_le_plan(self):
        j = Jeu()
        j._lancer(lambda lire, ecrire: campagne._livrer_abordage(j.c, "prendre", 0, lire, ecrire))
        e = j.etat()
        self.assertEqual((e["mode"], e["scene"]["genre"]), ("scene", "abordage"))
        e = j.agir({"type": "ligne", "ligne": "A tenir 1"})
        for _ in range(40):
            if e["mode"] == "bord":
                break
            e = j.agir({"type": "ligne", "ligne": "fin"})
        self.assertEqual(e["mode"], "bord")

    def test_l_assaut_cache_ce_que_l_on_n_a_pas_vu(self):
        from vaisseau.assaut import Assaut
        from vaisseau.jeu import vue_scene
        a = Assaut(Jeu().c.exporter(), 1)
        v = vue_scene(a)
        connus = {*a.explores, a.commandement, a.quartiers}
        self.assertTrue(all(t["compartiment"] in connus for t in v["plan"]["tuiles"] if t["couche"] == "equipement" and t["compartiment"] is not None))
        self.assertTrue(all(l["automates"] is None or l["cle"] in a.connu for l in v["lieux"]))
        json.dumps(v)


class Page(unittest.TestCase):
    def test_la_page_sert_le_jeu(self):
        s = creer_serveur(jeu=Jeu())
        Thread(target=s.serve_forever, daemon=True).start()
        try:
            base = f"http://127.0.0.1:{s.server_address[1]}"
            for chemin in ("/", "/jeu.js", "/atelier.js", "/carte.js", "/alentours.js", "/personnages.js", "/rendu.js", "/volume.js",
                           "/illustrations.js", "/carene.js"):
                self.assertEqual(urlopen(base + chemin).status, 200)
            for nom in ("carene", "equipage", "materiel", "ponts", "rubriques", "services",
                        "passerelle", "exercices"):
                with urlopen(f"{base}/illustrations/{nom}.webp") as r:
                    self.assertEqual(r.headers.get_content_type(), "image/webp")
                    debut = r.read(12)
                    self.assertEqual(debut[:4] + debut[8:], b"RIFFWEBP")
            with self.assertRaises(HTTPError) as e:
                urlopen(base + "/illustrations/absente.webp")
            self.assertEqual(e.exception.code, 404)
            with self.assertRaises(HTTPError) as e:
                urlopen(Request(base + "/illustrations/carene.webp", headers={"Origin": "https://example.org"}))
            self.assertEqual(e.exception.code, 403)

            def agir(**demande):
                with urlopen(base + "/etat") as r:
                    e = json.load(r)
                demande.update(revision=e["revision"], session_temps=e["session_temps"])
                with urlopen(Request(base + "/commande", json.dumps(demande).encode(),
                                     {"Content-Type": "application/json"})) as r:
                    return json.load(r)
            a = agir(type="controle_temps", faire="prendre", fenetre="a")
            demande = {"type": "temps", "n": 5, "fenetre": "a", "ticket_temps": a["ticket_temps"]}
            joue = agir(**demande)
            self.assertEqual(joue["minute"], 365)
            self.assertEqual(joue["avance"], {"demandees": 300, "jouees": 300, "restantes": 0})
            repete = agir(**demande)
            self.assertEqual(repete["instant"], joue["instant"])
            self.assertEqual(repete["avance"], {"demandees": 300, "jouees": 0, "restantes": 300})
            b = agir(type="controle_temps", faire="prendre", fenetre="b")
            obsolete = agir(type="temps", secondes=1, fenetre="a", ticket_temps=joue["ticket_temps"])
            self.assertEqual(obsolete["instant"], joue["instant"])
            self.assertEqual(obsolete["avance"]["restantes"], 1)
            reprise = agir(type="temps", secondes=1, fenetre="b", ticket_temps=b["ticket_temps"])
            self.assertEqual(reprise["instant"], joue["instant"] + 1)
        finally:
            s.shutdown()
            s.server_close()


if __name__ == "__main__":
    unittest.main()
