import unittest

from chantier.carriere import Carriere
from societe import catalogue as O
from societe import habitats as HAB
from vaisseau import campagne
from vaisseau.approche import ARGUMENTS, CARACTERES, COTES, Approche, Pourparlers, approcher, parlementer, parole, texte_approche
from vaisseau.assaut import mener
from vaisseau.combat import Combat
from vaisseau.materiel import ARMEMENTS, CAPACITES, DEFENSES, MODELES, groupe, resiste
from vaisseau.moteur import OrdreInvalide, Partie
from vaisseau.sauvegarde import equiper

D = Carriere("t").exporter()


def approche(force=0, graine="t", **options):
    return Approche(D, force, graine, **options)


class Parler(unittest.TestCase):
    def test_une_seule_regle_pour_toutes_les_voix(self):
        q = {"competence": 700, "specialite": "navigation", "grade": "officier"}
        self.assertEqual(parole(q), parole(dict(q)))
        self.assertLess(parole(q), parole({**q, "specialite": "transmissions"}))
        self.assertLess(parole({**q, "specialite": "transmissions"}), parole({**q, "specialite": "negociation"}))

    def test_on_choisit_sa_voix_avant_de_parler(self):
        p = Pourparlers(D)
        self.assertEqual(p.porte_parole, "Tomas")  # le meilleur, faute de négociateur
        p.designer("capitaine")
        self.assertEqual(p.porte_parole, D["capitaine"]["nom"])
        p.dire("promettre")
        with self.assertRaises(OrdreInvalide):
            p.designer("Tomas")
        self.assertEqual(Pourparlers({**D, "postes": {"negociateur": "Jun"}}).porte_parole, "Jun")

    def test_le_bon_argument_vaut_mieux(self):
        def bilan(cle):
            fins = []
            for i in range(60):
                p = Pourparlers(D, 0, str(i))
                while not p.fin:
                    p.dire(CARACTERES[p.caractere][cle] if not p.tours else next(a for a in ARGUMENTS if a not in p.dits))
                fins.append(p.fin)
            return fins.count("rendue"), fins.count("rompus")
        juste, faux = bilan("touche"), bilan("heurte")
        self.assertGreaterEqual(juste[0], faux[0])
        repete = Pourparlers(D, 3)
        for _ in range(3):
            repete.dire(CARACTERES[repete.caractere]["heurte"])
        self.assertEqual(repete.fin, "rompus")

    def test_se_taire_rompt(self):
        def muet(_):
            raise EOFError
        self.assertEqual(parlementer(Pourparlers(D), muet, lambda _: None).fin, "rompus")
        self.assertEqual(approcher(approche(), muet, lambda _: None).fin, "renonce")


class Approcher(unittest.TestCase):
    def avancer(self, a):
        while not a.fin:
            a.avancer() if a.palier > 1 else a.amarrer()
        return a

    def test_l_angle_mort_evite_tout(self):
        for i in range(20):
            a = approche(1, str(i))
            a.tourner(next(c for c in COTES if c not in a.defenses))
            self.assertEqual((self.avancer(a).fin, a.impacts), ("amarre", 0))

    def test_encaisser_coute_des_impacts(self):
        self.assertGreater(sum(self.avancer(approche(0, str(i))).impacts for i in range(20)), 20)
        self.assertLess(sum(self.avancer(approche(0, str(i), tourelles=4)).impacts for i in range(20)), sum(self.avancer(approche(0, str(i))).impacts for i in range(20)))

    def test_detruire_demande_des_missiles(self):
        a = approche(0, missiles=40)
        while a.cote in a.actives() and not a.fin:
            a.tirer()
        self.assertFalse(a.actives())
        self.assertLess(a.missiles, 40)
        with self.assertRaises(OrdreInvalide):
            a.tirer()
        with self.assertRaises(OrdreInvalide):
            approche(0, missiles=3).tirer()

    def test_aveugler_demande_un_hacker(self):
        with self.assertRaises(OrdreInvalide):
            approche().brouiller()
        muettes = 0
        for i in range(20):
            a = approche(0, str(i), cyber="equipe_rouge")
            a.brouiller()
            muettes += a.cote in a.muettes
            a.avancer()
        self.assertGreater(muettes, 8)

    def test_tourner_autour_renforce_la_garnison(self):
        a = approche(0)
        for _ in range(4):
            a.tourner(COTES[(COTES.index(a.cote) + 2) % 4])
        self.assertEqual(a.alerte, 2)

    def face(self, genre, i=0, ia=False, **options):
        a = approche(0, str(i), **options)
        a.defenses[a.cote].update(genre=genre, etat=DEFENSES[genre]["etat"], ia=ia)
        return a

    def test_chaque_defense_a_sa_parade(self):
        def impacts(genre, prepare=lambda a: None, **options):
            total = 0
            for i in range(60):
                a = self.face(genre, i, **options)
                prepare(a)
                total += self.avancer(a).impacts
            return total
        self.assertEqual(impacts("brouilleur"), 0)
        self.assertLess(impacts("missiles", antimissiles=40), impacts("missiles", antimissiles=0))
        self.assertEqual(impacts("canon", antimissiles=40), impacts("canon", antimissiles=0))
        escorte = lambda a: a.envoyer("escorter")
        self.assertLess(impacts("canon", escorte, drones=6), impacts("canon"))
        self.assertGreater(impacts("laser", escorte, drones=6), 0)
        a = self.face("mines")  # elles n'attaquent que ce qui bouge
        a.palier, a.missiles = 1, 4
        a.tirer()
        self.assertEqual(a.impacts, 0)

    def test_on_ne_pirate_que_les_machines(self):
        with self.assertRaises(OrdreInvalide):
            self.face("canon", cyber="equipe_rouge").pirater()
        prises = 0
        for i in range(40):
            a = self.face("canon", i, ia=True, cyber="equipe_rouge")
            a.pirater()
            prises += not a.actives()
        self.assertGreater(prises, 8)
        for ordre in ("pirater", "brouiller"):
            with self.assertRaises(OrdreInvalide):
                getattr(self.face("mines", cyber="equipe_rouge"), ordre)()

    def test_les_drones_valent_ce_qu_ils_portent(self):
        def bilan(modele):
            coups = restent = 0
            for i in range(60):
                a = self.face("canon", i, drones=4)
                a.armer(modele)
                a.envoyer("frapper")
                coups += not a.actives()
                restent += a.drones
            return coups, restent
        self.assertGreater(bilan("frappe")[0], bilan("chasse")[0])
        self.assertEqual(bilan("eclaireur")[0], 0)
        a = approche(2, drones=4)
        a.armer("eclaireur")
        a.envoyer("eclairer")
        with self.assertRaises(OrdreInvalide):  # ils sont dehors
            a.armer("frappe")
        self.assertGreater(len(a.vues), 1)
        with self.assertRaises(OrdreInvalide):
            approche().envoyer("eclairer")

    def test_la_station_ment_a_nos_capteurs(self):
        trompes = {"aucun": 0, "equipe_rouge": 0}
        for cyber in trompes:
            for i in range(60):
                a = approche(2, str(i), cyber=cyber)
                a.avancer(), a.avancer()
                trompes[cyber] += bool(a.images)
                self.assertTrue(a.images <= a.actives())
                if a.images:
                    self.assertIn("libre ?", texte_approche(a))
        self.assertGreater(trompes["aucun"], trompes["equipe_rouge"])

    def test_erreurs(self):
        a = approche()
        for essai in (a.amarrer, lambda: a.tourner("haut"), lambda: a.tourner(a.cote)):
            with self.assertRaises(OrdreInvalide):
                essai()

    def test_un_assaut_entier_au_clavier(self):
        for otages in (False, True):
            saisies = iter(["aide", "voix cap", "voix capitaine", "chanter", "menacer", "rompre", *["avancer"] * 3 * (not otages), *["amarrer"] * (not otages), *["fin 9"] * 20])
            ecrans = []
            fin, civils, impacts, a, _ = mener(D, equiper(D)[1], 0, "z", otages, None, lambda _: next(saisies), ecrans.append)
            self.assertIn(fin, ("prise", "rendue", "repoussee"))
            self.assertEqual("APPROCHE" in "\n".join(ecrans), not otages)
            self.assertIn("ASSAUT", "\n".join(ecrans))


class Materiel(unittest.TestCase):
    def test_les_valeurs_par_defaut_sont_completes(self):
        for m in MODELES.values():
            self.assertTrue(all(0 <= m[k] <= 1000 for k in CAPACITES))
            self.assertIn(sum(m["genres"].values()), (0, 1000))
        self.assertGreater(resiste("laser", {"missile": 1000}), resiste("laser", {"cinetique": 1000}))

    def test_des_drones_assembles_remplacent_le_modele(self):
        fort = {**dict.fromkeys(CAPACITES, 900), "genres": {"missile": 1000}}
        nul = {**dict.fromkeys(CAPACITES, 100), "genres": {"faisceau": 1000}}
        g = groupe({"drones": [fort, nul]}, 2)
        self.assertEqual((g["attaque"], g["genres"]["missile"], g["nombre"]), (500, 900, 2))
        with self.assertRaises(OrdreInvalide):
            Approche({**D, "drones": [fort]}, drones=1).armer("frappe")

    def test_l_armement_adverse_change_le_combat(self):
        combats = {a: Combat(Partie("t"), adversaire="drones", armes=a) for a in ARMEMENTS}
        salves = {a: c.vols[0]["nb"] for a, c in combats.items()}
        self.assertGreater(salves["essaim"], salves["missiles"])
        self.assertGreater(salves["missiles"], salves["faisceaux"])
        self.assertLess(combats["brouilleurs"].chances()["antimissile"], combats["missiles"].chances()["antimissile"])
        self.assertGreater(combats["brouilleurs"].lui["intrusion"], combats["missiles"].lui["intrusion"])
        with self.assertRaises(OrdreInvalide):
            Combat(Partie("t"), armes="cailloux")

    def test_nos_drones_brouillent_et_se_protegent(self):
        c = Combat(Partie("t"), profil=MODELES["brouilleur"])
        avant = c.chances()["impact"]
        c.ordonner("drones", "brouillage")
        self.assertLess(c.chances()["impact"], avant)
        self.assertIn("détournent", c.expliquer("drones"))
        nu = Combat(Partie("t"), profil={**MODELES["brouilleur"], "protection": 0})
        nu.ordonner("drones", "brouillage")
        self.assertLess(c.bilan_piratage()[1], nu.bilan_piratage()[1])
        frappe = Combat(Partie("t"), profil=MODELES["frappe"])
        for x in (c, frappe):
            x.ordonner("drones", "attaque")
        self.assertLess(frappe.defense(), c.defense())


class PlacesFortes(unittest.TestCase):
    """Chaque station se défend avec ce qu'elle possède vraiment."""

    def place(self, etat=80, **defenses):
        c = Carriere("t")
        k, y = next(iter(c.societe["habitats"].items()))
        y.update(defenses=defenses, garde=etat, drones=0, automates=10, garnison=20)
        return c, {**HAB.defense(c.societe, k), "id": k, "pertes": {}}

    def test_les_cotes_portent_ce_que_la_station_possede(self):
        _, p = self.place(canon=2, laser=1, garde_ia=1)
        a = approche(place=p)
        self.assertEqual(sorted(x["genre"] for x in a.defenses.values()), ["canon", "canon", "laser"])
        self.assertTrue(all(x["ia"] for x in a.defenses.values()))
        self.assertIn(p["nom"], a.journal[0][1])

    def test_ce_qui_deborde_renforce(self):
        a = approche(place=self.place(canon=6)[1])
        self.assertEqual(len(a.defenses), 4)
        self.assertEqual(sum(x["unites"] for x in a.defenses.values()), 6)

    def test_mal_entretenue_elle_cede_plus_tot(self):
        forte, faible = (approche(place=self.place(etat, canon=1)[1]) for etat in (80, 20))
        self.assertLess(sum(x["etat"] for x in faible.defenses.values()), sum(x["etat"] for x in forte.defenses.values()))

    def test_sans_arme_on_entre_tout_droit(self):
        self.assertFalse(approche(place=self.place(leurre=2)[1]).defenses)

    def test_antimissiles_et_leurres_arretent_nos_missiles(self):
        def coups(**plus):
            r = 0
            for i in range(60):
                a = approche(graine=str(i), place=self.place(canon=1, blindage=1, **plus)[1])
                avant = a.defenses[a.cote]["etat"]
                a.palier = 1
                a.tirer()
                r += avant - a.defenses[a.cote]["etat"]
            return r
        self.assertLess(coups(antimissile=2, leurre=2), coups())

    def test_le_monde_garde_les_degats(self):
        c, p = self.place(canon=1, laser=1)
        contrat = {"client": next(o for o in c.societe["orgs"] if O.org(c.societe, o).genre == "etat"), "etape": {"id": p["id"], "nom": p["nom"]}}
        c.mission = {"contenu": contrat}
        self.assertEqual(campagne._place_forte(c)["id"], p["id"])
        contrat["client"] = next(o for o in c.societe["orgs"] if O.org(c.societe, o).genre == "onu")
        self.assertIsNone(campagne._place_forte(c))
        HAB.endommager(c.societe, c.monde, p["id"], {"canon": 1}, 5)
        self.assertEqual(c.societe["habitats"][p["id"]]["defenses"], {"laser": 1})


if __name__ == "__main__":
    unittest.main()
