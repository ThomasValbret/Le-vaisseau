"""Amis, ennemis, inconnus : vaisseau/identification.py, liaisons.py, melee.py et batiments.py."""
import json
import unittest
from collections import Counter

from chantier import escortes as EC
from chantier import fautes
from chantier.carriere import Carriere
from objets.catalogue import OBJETS
from tests.aide import officiers
from tests.test_adversaires import bataille, passif
from objets.detection import ETAPES
from tests.test_veille import DEPART, equipement
from vaisseau import campagne as K
from vaisseau import espace as E
from vaisseau.batiments import EUX, GABARITS, NEUTRE, NOUS, Batiment, connus, gabarit, inconnu
from vaisseau.liaisons import portee_ecoute
from vaisseau.moteur import OrdreInvalide

TOUTES = {t for o in OBJETS.values() if o.type == "liaison" for t in {*(t for g in o.requis for t in g), *o.aides}}


def melee(*autres, allies=("escorteur",), neutres=(), **o):
    """Personne à bord n'a rien reconnu d'avance : chaque écho est à identifier, le premier compris."""
    premier = inconnu(o.pop("adversaire", "chasseur"))
    return passif(bataille(*map(inconnu, autres), adversaire=premier, allies=[inconnu(x) for x in allies], neutres=[inconnu(x) for x in neutres], **o))


def seul(b, camp):
    return next(a for a in b.batiments if a.camp == camp)


def pres(b, a, d=3000):
    """Il est là, immobile par rapport à nous, et sur nos écrans."""
    a.eux.x, a.eux.y, a.eux.vx, a.eux.vy = b.nous.x + d, b.nous.y, b.nous.vx, b.nous.vy
    a.piste_lui, a.apercu = None, True
    a.place = (d, 0)
    return a


def attendre(b, n):
    for _ in range(n):
        b._seconde()


class MemeNature(unittest.TestCase):
    def test_un_seul_objet_pour_tous_les_camps(self):
        b = melee("suiveur", neutres=("marchand",))
        self.assertEqual(Counter(a.camp for a in b.batiments), {EUX: 2, NOUS: 1, NEUTRE: 1})
        self.assertEqual({type(a) for a in b.batiments}, {Batiment})
        self.assertEqual({frozenset(a.gabarit) for a in b.batiments}, {frozenset(b.batiments[0].gabarit)})

    def test_le_meme_vaisseau_peut_servir_dans_n_importe_quel_camp(self):
        for nom in connus():
            b = melee(allies=(nom,), neutres=(nom,), adversaire="chasseur")
            attendre(b, 40)
            self.assertTrue(json.dumps(b.tableau()))

    def test_un_gabarit_fabrique_ailleurs_suffit(self):
        g = {"nom": "ermite", "coque": {"plan": 7}, "fiche": {"masse": 900}, "ondes": ("fil_laser",)}
        a = melee(allies=(g,)).batiments[-1]
        self.assertEqual((a.gabarit["coque"], a.gabarit["nom"], a.eux is not None), ({"plan": 7}, "ermite", True))
        b = bataille(adversaire=g)                   # et aussi en face
        E.derouler(b)
        self.assertTrue(b.fin)
        self.assertRaises(OrdreInvalide, gabarit, "dragon")

    def test_celui_qu_on_nous_a_annonce_est_connu(self):
        b = bataille("suiveur")
        self.assertEqual({a.avis for a in b.batiments}, {"hostile"})
        self.assertEqual(b.cibles(), b.vifs)

    def test_l_escorte_se_bat_avec_ses_propres_armes(self):
        """Personne à nos pupitres : tout ce qui part de notre côté vient d'elle."""
        touches = 0
        for g in range(6):
            b = melee("suiveur", allies=("escorteur",) * 2, graine=f"g{g}")
            for a in b.batiments:
                a.consigne = "libre"
            while b.t < 2400 and not b.fin:
                b._seconde()
            self.assertFalse(b.tirs)
            touches += any(a.ennemi < 1000 for a in b.adversaires)
        self.assertGreater(touches, 2)


class SurLaCarte(unittest.TestCase):
    def test_chaque_contact_n_est_d_abord_qu_une_lettre(self):
        b = melee("suiveur", neutres=("marchand",))
        t = b.tableau()
        self.assertTrue(all(a["nom"] == f"contact {a['id']}" and a["avis"] == "inconnu" and a["suit"] is None and a["portee"] is None for a in t["adverses"]))
        for mot in ("escorteur", "marchand", "suiveur", '"nous/', "bavure"):
            self.assertNotIn(mot, json.dumps([t["adverses"], t["lui"], t["ondes"]["relies"]]))

    def test_les_lettres_ne_trahissent_pas_les_camps(self):
        lettres = {seul(melee(graine=f"g{g}"), NOUS).id for g in range(12)}
        self.assertGreater(len(lettres), 1)

    def test_l_escorte_se_decouvre_par_les_capteurs(self):
        b = melee()
        a = seul(b, NOUS)
        self.assertNotIn(a.id, [x["id"] for x in b.tableau()["adverses"]])
        attendre(b, 200)
        self.assertIn(a.id, [x["id"] for x in b.tableau()["adverses"]])

    def test_l_escorte_se_perd_de_vue_comme_un_autre(self):
        """Loin, froide, et nos capteurs éteints : son écho se perd, et une liaison le rend."""
        b = melee(bord={"sues": sorted(DEPART), "vision": equipement({*DEPART, ETAPES[1]["technos"][0]})})
        a = pres(b, seul(b, NOUS), 240_000)
        b.vision = {**b.vision, "yeux": []}
        while not a.piste_lui and b.t < 900:
            b._seconde()
        self.assertTrue(a.piste_lui)
        b.forcer("electronique", {"liee": True})
        self.assertFalse(a.piste_lui)


class QuiEstLa(unittest.TestCase):
    def demander(self, b, a, onde="poste_radio"):
        b.forcer("electronique", {"interroger": a.id, "onde": onde})
        attendre(b, 12)
        return a.avis

    def test_un_ami_repond(self):
        b = melee()
        self.assertEqual(self.demander(b, pres(b, seul(b, NOUS))), "presume_ami")      # un livre de codes, cela se copie

    def test_un_bon_chiffre_donne_une_certitude(self):
        b = melee(bord={"sues": sorted(TOUTES)})
        b.forcer("electronique", {"chiffre": "chiffreur_tournant"})
        self.assertEqual(self.demander(b, pres(b, seul(b, NOUS))), "ami")

    def test_un_marchand_le_dit(self):
        b = melee(neutres=("marchand",))
        self.assertEqual(self.demander(b, pres(b, seul(b, NEUTRE))), "neutre")

    def test_un_ennemi_peut_mentir_ou_se_taire(self):
        avis = Counter()
        for g in range(30):
            b = melee(graine=f"g{g}")
            avis[self.demander(b, pres(b, b.adversaires[0], 30_000))] += 1
        self.assertGreater(avis["presume_hostile"], 12)
        self.assertGreater(avis["presume_ami"], 2)               # il a lu notre livre de codes
        self.assertFalse(avis["ami"] + avis["hostile"])

    def test_un_chiffre_solide_ne_se_contrefait_pas(self):
        for g in range(30):
            b = melee(graine=f"g{g}", bord={"sues": sorted(TOUTES)})
            b.forcer("electronique", {"chiffre": "chiffreur_tournant"})
            self.assertNotIn(self.demander(b, pres(b, b.adversaires[0], 30_000)), ("ami", "presume_ami"))

    def test_sans_le_meme_appareil_pas_de_reponse(self):
        b = melee(allies=("suiveur",), bord={"sues": sorted(TOUTES)})
        a = pres(b, seul(b, NOUS))
        self.assertEqual(self.demander(b, a, "fil_laser"), "inconnu")      # se taire sur un fil ne prouve rien

    def test_tirer_sur_nous_ne_laisse_aucun_doute(self):
        b = melee()
        lui = b.adversaires[0]
        b._juger_avis(lui, "presume_ami", 700, "il a donné la bonne réponse")
        while not lui.ouvert_le_feu and b.t < 2000:
            b._seconde()
        self.assertEqual((lui.avis, lui.confiance), ("hostile", 1000))

    def test_etudier_une_coque_suffit_presque_toujours(self):
        justes = 0
        for g in range(60):
            b = melee(graine=f"g{g}")
            a = pres(b, seul(b, NOUS))
            for _ in range(60):
                b._etudier(a)
            justes += a.avis == "presume_ami"
        self.assertTrue(45 <= justes < 60, justes)

    def test_un_officier_ne_tire_pas_sur_un_inconnu_le_capitaine_le_peut(self):
        b = melee(bord={"montures": ["laser_lourd"]})
        a = pres(b, seul(b, NOUS), 1500)
        self.assertFalse(b._tirable(a))
        b.forcer("tir", {"viser": a.id})
        self.assertTrue(b._tirable(a))
        b._juger_avis(a, "ami", 1000, "x")
        self.assertFalse(b._tirable(a))

    def test_une_salve_vers_un_ami_se_detruit(self):
        b = melee()
        a = pres(b, seul(b, NOUS), 20_000)
        b.forcer("tir", {"viser": a.id})
        b.forcer("tir", {"charge": {"penetrant": 2}, "regime": "croisiere"})
        self.assertEqual(len(b.salves), 1)
        b._juger_avis(a, "ami", 1000, "nous sommes en liaison")
        self.assertFalse(b.salves)


class SeParler(unittest.TestCase):
    def test_la_radio_s_entend_le_fil_laser_presque_pas(self):
        emet = {x: OBJETS[x].valeurs["emet"] for x in ("poste_radio", "faisceau_hertzien", "fil_laser")}
        self.assertGreater(portee_ecoute(emet["poste_radio"]), 5 * portee_ecoute(emet["fil_laser"]))
        vus = Counter()
        for onde in ("poste_radio", "fil_laser"):
            for g in range(12):
                b = melee(graine=f"g{g}", bord={"sues": sorted(TOUTES)})
                pres(b, seul(b, NOUS))
                lui = pres(b, b.adversaires[0], 60_000)
                b.forcer("electronique", {"liee": True, "onde": onde})
                with b._sur(lui):
                    avant = lui.piste_nous = E.Mobile(0, 0, 0, 0)
                b.t += -b.t % 10
                b._se_faire_entendre()
                vus[onde] += lui.piste_nous is not avant
        self.assertGreater(vus["poste_radio"], vus["fil_laser"] + 2)

    def test_parler_s_ajoute_a_nos_emissions(self):
        b = melee()
        pres(b, seul(b, NOUS))
        avant = b.emissions()
        b.forcer("electronique", {"liee": True, "onde": "poste_radio"})
        self.assertEqual(b.emissions(), avant + 500)
        self.assertGreater(b.tableau()["ondes"]["entendu"], 50_000)
        b.forcer("electronique", {"liee": False})
        attendre(b, 12)
        self.assertEqual(b.emet_ondes(), 0)

    def test_la_liaison_dit_qui_est_l_escorte_et_montre_ce_qu_elle_voit(self):
        b = melee()
        a = pres(b, seul(b, NOUS))
        b.forcer("electronique", {"liee": True})
        self.assertEqual((a.avis, a.confiance, b.relies), ("ami", 1000, [a]))
        lui = b.adversaires[0]
        a.pistes[lui].revoir(lui, b.t)
        with b._sur(lui):
            vues, places = b.vues_amies(b.signature_lui())
        self.assertTrue(vues and places)

    def test_l_escorte_n_obeit_que_si_elle_entend(self):
        b = melee()
        a = pres(b, seul(b, NOUS))
        with self.assertRaises(OrdreInvalide):
            b.forcer("electronique", {"consigne": "libre"})
        b.forcer("electronique", {"liee": True})
        b.forcer("electronique", {"consigne": "retenue"})
        self.assertEqual(a.consigne, "retenue")

    def test_l_enveloppe_scellee_parle_sans_emettre(self):
        b = melee(bord={"sues": sorted(TOUTES)})
        a = seul(b, NOUS)
        b.forcer("electronique", {"consigne": "retenue"})
        self.assertEqual((a.consigne, b.emet_ondes(), b.pages["plan_muet"]), ("retenue", 0, 1))

    def test_l_escorte_refuse_de_tirer_sur_un_marchand(self):
        b = melee(neutres=("marchand",))
        pres(b, seul(b, NOUS))
        m = pres(b, seul(b, NEUTRE), 9000)
        b.forcer("electronique", {"liee": True})
        b.forcer("electronique", {"appui": m.id})
        self.assertEqual((m.avis, b.appui), ("neutre", None))

    def test_transmissions_detruites_plus_de_liaison(self):
        b = melee()
        pres(b, seul(b, NOUS))
        b.forcer("electronique", {"liee": True})
        b.p.modules["com"] = 100
        attendre(b, 6)
        self.assertFalse(b.liee or b.relies)
        with self.assertRaises(OrdreInvalide):
            b.forcer("electronique", {"interroger": "tous"})

    def test_un_ordre_refuse_ne_change_rien(self):
        b = melee(bord={"sues": sorted(TOUTES)})
        for o in ({"onde": "telepathie"}, {"onde": "fil_laser", "interroger": "tous"}, {"onde": "fil_laser", "interroger": "Z"}, {"chiffre": "aucun"}, {"consigne": "dormir", "liee": True}, {"liee": True, "actif": True}):
            with self.assertRaises(OrdreInvalide):
                b.forcer("electronique", o)
            self.assertEqual((b.onde, b.liee, b.defis), ("poste_radio", False, []))

    def test_un_carnet_s_use(self):
        b = melee(bord={"sues": sorted(TOUTES)})
        a = pres(b, seul(b, NOUS))
        for _ in range(6):
            b.forcer("electronique", {"interroger": a.id, "onde": "poste_radio", "chiffre": "carnet_unique"})
        self.assertNotEqual(b.chiffre, "carnet_unique")
        with self.assertRaises(OrdreInvalide):
            b.forcer("electronique", {"chiffre": "carnet_unique"})


class UnSeulMoteur(unittest.TestCase):
    """Avec ou sans escorte, à deux ou à dix : ce que l'on sait et ce que l'on peut faire ne dépend que de chacun."""

    def test_un_passant_de_plus_ne_change_rien_a_ce_que_l_on_sait_des_autres(self):
        for allies, neutres in ((), ()), (("escorteur",), ()), ((), ("marchand",)), (("escorteur",) * 2, ("marchand",)):
            b = bataille("suiveur", allies=allies, neutres=neutres)
            self.assertEqual({a.avis for a in b.adversaires}, {"hostile"})
            self.assertIs(b.vise, b.adversaires[0])
            self.assertEqual([a.avis for a in b.batiments if a.camp == NOUS], ["ami"] * len(allies))
            self.assertEqual([a.avis for a in b.batiments if a.camp == NEUTRE], ["inconnu"] * len(neutres))

    def test_en_duel_aussi_la_radio_sert_et_un_echo_se_reconnait(self):
        b = passif(bataille(adversaire=inconnu("chasseur", "poursuivant")))
        lui = pres(b, b.vise, 30_000)
        self.assertEqual((b.tableau()["adversaire"], lui.avis), ("contact E", "presume_hostile"))
        self.assertTrue(b._tirable(lui))
        b.forcer("electronique", {"interroger": "E"})
        self.assertEqual(len(b.defis), 1)
        for _ in range(60):
            b._etudier(lui)
        self.assertEqual(b.tableau()["adversaire"], lui.lui["nom"])

    def test_le_voir_tirer_ne_dit_pas_son_nom(self):
        b = passif(bataille(adversaire=inconnu("chasseur", "poursuivant")))
        lui = b.vise
        b._etudier = lambda a: None
        while not lui.ouvert_le_feu and b.t < 2000:
            b._seconde()
        self.assertEqual((lui.avis, b._nommer(lui)), ("hostile", "contact E"))


class TirerSurLesSiens(unittest.TestCase):
    def test_les_missiles_du_capitaine_partent_et_l_escorte_se_retourne(self):
        b = passif(bataille("suiveur", allies=("escorteur",) * 2, neutres=("marchand",)))
        a, autre = [x for x in b.batiments if x.camp == NOUS]
        pres(b, a, 4000)
        b.forcer("electronique", {"liee": True})
        self.assertIn(a, b.relies)
        b.forcer("tir", {"viser": a.id})
        self.assertFalse(b._tirable(a))              # pas de leur propre chef
        b.forcer("tir", {"charge": {"penetrant": 1}})
        attendre(b, 60)
        self.assertEqual((a.camp, autre.camp, a.avis, a.origine), ("offenses", "offenses", "hostile", NOUS))
        self.assertFalse(b.relies)
        self.assertIn(a, b.vifs)
        self.assertIn(b.bord, a.pistes)
        self.assertIn(b.adversaires[0], a.pistes)    # contre nous, mais pas avec eux
        self.assertNotIn(autre, a.pistes)
        E.derouler(b)
        self.assertTrue(b.fin and json.dumps(b.tableau()))

    def test_offenses_ils_tirent_sur_nous(self):
        for g in range(4):
            b = passif(bataille(allies=("escorteur",), graine=f"g{g}"))
            a = pres(b, seul(b, NOUS), 20_000)
            b._offenser(a)
            while b.t < 1500 and not b.fin and not a.ouvert_le_feu:
                b._seconde()
            if a.ouvert_le_feu:
                break
        self.assertTrue(a.ouvert_le_feu)
        self.assertTrue(any(s.adv is a and s.camp == "ennemi" for s in b.salves))

    def test_un_marchand_ne_peut_que_crier(self):
        b = passif(bataille(neutres=(inconnu("marchand", "neutre"),)))
        m = seul(b, NEUTRE)
        with b._sur(m):
            b._notre_coup()
        self.assertEqual((m.camp, b.offenses, len(b.vifs)), (NEUTRE, [m], 1))

    def test_une_erreur_n_est_pas_une_trahison(self):
        b = melee()
        a = pres(b, seul(b, NOUS))
        with b._sur(a):
            b._notre_coup()
        self.assertEqual((a.camp, a.avis, b.offenses), (NOUS, "presume_ami", []))

    def test_l_avoir_voulu_coute_plus_cher(self):
        graves = []
        for su in ("inconnu", "ami"):
            c = officiers(Carriere("7"))
            b = bataille(allies=(inconnu("escorteur", su),))
            with b._sur(seul(b, NOUS)):
                b._notre_coup()
            K._tirs_fratricides(c, b)
            graves.append(fautes.etat(c)["fautes"][-1]["gravite"])
        self.assertGreater(graves[1], graves[0] + 20)


class Suites(unittest.TestCase):
    def test_un_combat_entier_se_joue_et_se_rejoue(self):
        t = [E.derouler(bataille("suiveur", allies=("escorteur",), neutres=("marchand",))) for _ in range(2)]
        self.assertEqual(t[0].journal, t[1].journal)
        self.assertTrue(t[0].fin and t[0].vise.camp == EUX)

    def test_avoir_tire_sur_les_siens_se_paie(self):
        c = officiers(Carriere("7"))
        b = bataille(allies=("escorteur",), neutres=("marchand",))
        ami, passant = seul(b, NOUS), seul(b, NEUTRE)
        with b._sur(ami):
            b._notre_coup()
        with b._sur(passant):
            b._notre_coup()
        passant.fin = "detruit"
        lignes = K._tirs_fratricides(c, b)
        self.assertEqual(len(lignes), 2)
        self.assertEqual([f["sorte"] for f in fautes.etat(c)["fautes"][-2:]], ["tir_ami", "tir_neutre"])
        self.assertGreater(fautes.etat(c)["fautes"][-1]["gravite"], fautes.etat(c)["fautes"][-2]["gravite"])

    def test_la_mission_met_l_escorte_dans_la_bataille(self):
        from unittest.mock import patch
        c, vus = officiers(Carriere("7")), []
        c.mission = {"contenu": {"niveau": 1, "type": "otages", "escorte": 2, "de": c.lieu, "vers": "Mars"}, "duree": 60, "jours": 0}

        class Fin(Exception):
            pass

        class Lire:
            bataille = None

        def engager(c, adversaire, lire, **o):
            vus.append((o["renfort"] + len(o["autres"]), o["allies"]))
            raise Fin
        with patch.object(K, "objectif", lambda *_: {"combat": "percer", "texte": "x"}), patch.object(K, "engager", engager), patch.object(Carriere, "etape", lambda _: {"force": 2}):
            self.assertRaises(Fin, K.tour, c, "1", Lire(), lambda _: None)
        (renfort, allies), = vus
        self.assertEqual(renfort, 1)
        self.assertEqual([a["coque"] for a in allies], [q["id"] for q in EC.compagnons(c)])     # de vrais vaisseaux, pas des figurants
        self.assertEqual(len(allies), 2)

    def test_en_temps_reel_la_suite_ne_porte_que_la_moitie_de_la_force(self):
        from unittest.mock import patch
        from vaisseau.objectifs import renfort
        for lire, part in ((type("Lire", (), {"bataille": None})(), 2), (None, 1)):
            c, vus = officiers(Carriere("7")), []
            m = {"niveau": 3, "type": "otages", "grade": 0}
            c.mission = {"contenu": {**m, "de": c.lieu, "vers": "Mars"}, "duree": 60, "jours": 0}

            def engager(c, adversaire, lire, **o):
                vus.append(o["renfort"] + len(o["autres"]))
                raise InterruptedError
            with patch.object(K, "objectif", lambda *_: {"combat": "percer", "texte": "x"}), patch.object(K, "engager", engager), patch.object(Carriere, "etape", lambda _: {}):
                self.assertRaises(InterruptedError, K.tour, c, "1", lire, lambda _: None)
            self.assertGreater(renfort(m), 0)
            self.assertEqual(vus, [renfort(m) // part])

    def test_par_tableaux_l_escorte_compte_en_forces(self):
        c = officiers(Carriere("7"))
        self.assertEqual(K.engager(c, "chasseur", None, renfort=2, allies=("escorteur",), neutres=("marchand",)).renfort, 1)

    def test_chaque_gabarit_a_ses_appareils(self):
        for g in map(gabarit, connus()):
            self.assertTrue(g["ondes"] and all(OBJETS[x].details["genre"] == "onde" for x in g["ondes"]))
            self.assertIn(g["chiffre"], OBJETS)
        self.assertTrue(set(GABARITS) <= set(connus()))


if __name__ == "__main__":
    unittest.main()
