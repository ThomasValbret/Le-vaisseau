"""Contrat S4. Les cas de vie sont préparés, les faits viennent des actes du moteur."""
import json
import unittest
from copy import deepcopy
from unittest.mock import patch

from chantier import enfance as EN, familles as F, flotte, histoire, horloge
from chantier import identifiants as IDS, parcours_familiaux as PF, quarts as Q
from chantier import sante as SA, temoignages as TEM
from chantier.carriere import Carriere


def reprendre(c):
    return Carriere.importer(json.loads(json.dumps(c.exporter())))


class ParcoursFamiliaux(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        c = Carriere("famille-test")
        Q.activer(c)
        if not F.debut_grossesse(c, "Maud", "Tomas"):
            raise AssertionError("Le témoin doit avoir une gestation en cours")
        g = F.etat(c)["grossesses"]["Maud"]
        c.jour = g["terme"]
        cls.avant = c.exporter()

    def setUp(self):
        self.c = Carriere.importer(deepcopy(self.avant))
        self.g = F.etat(self.c)["grossesses"]["Maud"]
        self.pere = IDS.personne(self.c, "Tomas")

    def naissance(self):
        self.nom = F.naissance(self.c, self.g)
        self.e = F.enfants(self.c)[self.nom]
        self.enfant = self.e["personne_id"]

    def visite(self, nom, duree=1, medical=False):
        plan = Q.Plan(self.c)
        plan.dt = duree
        poste = self.c.vie["quarts"]["gens"][nom]
        poste["case"] = self.e["case"][:]
        self.assertTrue(EN.occuper_aidant(
            self.c, plan, nom, poste, "travailler" if medical else "libre"))

    def test_parent_parti_et_homonyme_sans_biographie_empruntee(self):
        c = self.c
        c._quitter("Tomas")
        self.naissance()
        fait, = PF.parcours(c, self.pere)
        self.assertEqual(fait["role"], "autre_parent")
        self.assertEqual(fait["participants"]["enfant"], self.enfant)
        self.assertEqual(fait["date"], self.e["minute_naissance"] * 60)
        self.assertEqual(fait["coque"], flotte.coque_bord(c))
        self.assertNotIn("observation", fait)
        # Même adresse historique sur une autre fiche, identité différente.
        c.equipage["Tomas"] = c.equipage.pop("Jun")
        self.assertNotIn("Tomas", PF.parents(c, self.e))
        self.assertEqual(PF.parcours(c, IDS.personne(c, "Tomas")), [])
        self.assertEqual(PF.parcours(c, None), [])

    def test_ancienne_grossesse_ne_certifie_pas_les_identites(self):
        self.g.pop("parents_ids")
        self.naissance()
        self.assertEqual(PF.parcours(self.c, self.pere), [])
        fait, = PF.parcours(self.c, self.enfant)
        self.assertEqual(fait["participants"], {"enfant": self.enfant})
        self.assertEqual(PF.parcours(reprendre(self.c), self.enfant), [fait])

    def test_naissances_multiples_distinctes_et_lecture_pure(self):
        c = self.c
        jumeau = deepcopy(self.g["foetus"][0])
        jumeau["id"] += "-bis"
        self.g["foetus"].append(jumeau)
        self.naissance()
        avant = deepcopy(c.vie)
        faits = PF.parcours(c, self.pere)
        self.assertEqual(len({x["reference"] for x in faits}), 2)
        self.assertEqual(len({x["participants"]["enfant"] for x in faits}), 2)
        faits[0]["participants"].clear()
        self.assertEqual(c.vie, avant)
        c.jour -= 1
        self.assertEqual(PF.parcours(c, self.pere), [])

    def test_contact_et_reprise_sans_double_acquisition(self):
        c = self.c
        self.naissance()
        q = c.vie["quarts"]["gens"]["Tomas"]
        q["case"] = [-8, -8, -8]
        with patch.object(Q, "_aller", return_value=False):
            EN.occuper_aidant(c, Q.Plan(c), "Tomas", q, "libre")
        self.assertEqual(len(PF.parcours(c, self.enfant)), 1)
        self.visite("Tomas")
        a = PF.parcours(c, self.pere)[-1]
        self.assertEqual(a["role"], "aidant")
        self.assertEqual(a["date"], horloge.instant(c))
        self.assertEqual(a["type"], "accompagnement")
        self.c = c = reprendre(c)
        self.e = F.enfants(c)[self.nom]
        c.vie["quarts"]["minute"] += 1
        self.visite("Tomas")
        _, b = PF.parcours(c, self.pere)
        self.assertEqual((a["reference"], a["observation"]), (b["reference"], b["observation"]))
        self.assertEqual(b["derniere_presence"], a["date"] + 60)
        c.vie["quarts"]["minute"] += 2
        self.visite("Tomas")
        self.assertEqual(len(PF.parcours(c, self.pere)), 3)

    def test_une_remise_attribuee_seulement_apres_reception(self):
        c = self.c
        self.naissance()
        self.visite("Tomas")
        fait = PF.parcours(c, self.pere)[-1]
        ref = fait["reference"]
        self.assertNotIn(ref, str(c.dossier("Tomas")))
        self.assertFalse(TEM.vue_connaissances(c))
        with self.assertRaises(ValueError):
            TEM.decider_transmission(c, fait["observation"], IDS.personne(c, "Jun"),
                                     IDS.personne(c), source="Jun", canal="entretien")
        t = TEM.decider_transmission(c, fait["observation"], self.pere, IDS.personne(c),
                                     source="Tomas", canal="entretien")
        TEM.emettre(c, t, 60)
        self.assertFalse(TEM.vue_connaissances(c))
        c.vie["quarts"]["minute"] += 1
        self.assertTrue(TEM.clore_transmission(c, t, recue=True))
        vue, = TEM.vue_connaissances(c)
        self.assertEqual((vue["statut"], vue["source"], vue["fondement"]),
                         ("rapporté", "Tomas", ref))
        c.succeder("Solène", "relève")
        c = reprendre(c)
        self.assertFalse(TEM.vue_connaissances(c))
        self.assertEqual(PF.parcours(c, self.pere)[-1], fait)
        c.succeder("Tomas", "relève")
        propre, = TEM.vue_connaissances(c)
        self.assertEqual((propre["statut"], propre["aspect"]), ("vu", "geste_familial"))

    def test_examen_acheve_sans_transmettre_un_diagnostic(self):
        c = self.c
        self.naissance()
        med = IDS.personne(c, "Awa")
        self.visite("Awa", 9, medical=True)
        self.assertEqual(PF.parcours(c, med), [])
        c.vie["quarts"]["minute"] += 9
        self.visite("Awa", medical=True)
        acte, = PF.parcours(c, med)
        self.assertEqual((acte["type"], acte["role"]), ("examen", "soignant"))
        self.assertNotIn("diagnostic", str(acte))
        self.assertEqual(TEM.vue_connaissances(c), [])
        self.assertEqual(TEM.rapports_recus(c, "medical"), [])

    def test_neuf_minutes_ne_changent_pas_de_soignant_a_la_reprise(self):
        self.naissance()
        self.visite("Awa", 9, medical=True)
        self.c = c = reprendre(self.c)
        self.e = F.enfants(c)[self.nom]
        med = IDS.personne(c, "Awa")
        # Même adresse de service, deux personnes distinctes.
        c.equipage["Awa"], c.equipage["Lin"] = c.equipage["Lin"], c.equipage["Awa"]
        c.equipage["Awa"]["specialite"] = "medecine"
        c.vie["quarts"]["minute"] += 9
        self.visite("Awa", medical=True)
        self.assertFalse(PF.parcours(c, IDS.personne(c, "Awa")))
        c.vie["quarts"]["minute"] += 1
        self.visite("Lin", medical=True)
        acte, = PF.parcours(c, med)
        self.assertEqual(acte["participants"]["soignant"], med)

    def test_continuite_du_relais_seulement_entre_volontaires_aptes(self):
        c = self.c
        self.naissance()
        self.e["aidants"] = ["Lin"]
        self.visite("Lin")
        c = reprendre(c)
        e = F.enfants(c)[self.nom]
        c._quitter("Tomas")
        c._quitter("Maud")
        with patch.object(F, "_u", return_value=0):
            self.assertEqual(EN._parents(c, e), ["Lin"])
            SA.corps(c, "Lin")["hors_bord"] = True
            self.assertNotIn("Lin", EN._parents(c, e))
        with patch.object(F, "_u", return_value=1):
            self.assertEqual(EN._parents(c, e), [])

    def test_etude_puis_engagement_preservent_corps_et_parcours(self):
        c = self.c
        self.naissance()
        c.jour += 8 * 366
        corps = SA.corps(c, self.nom)
        corps.update(age_biologique=8, maturation=EN.maturation(8))
        self.e["activite"] = "etude"
        self.visite("Tomas", 15)
        self.assertEqual(self.e["etude_reelle"], 15)
        self.assertEqual(PF.parcours(c, self.pere)[-1]["type"], "etude")
        c.jour += 11 * 366
        corps.update(age_biologique=19, maturation={})
        self.e["candidature"] = "machines"
        F.engager(c, self.nom)
        self.assertIs(SA.corps(c, self.nom), corps)
        self.assertEqual(IDS.personne(c, self.nom), self.enfant)
        apres = PF.parcours(reprendre(c), self.enfant)
        self.assertEqual([x["type"] for x in apres], ["naissance", "etude", "engagement"])
        self.assertEqual(apres[-1]["specialite"], c.equipage[self.nom]["specialite"])

    def test_contexte_commun_sans_souvenir_offert(self):
        c = self.c
        a, b = [c.equipage[n]["personnalite"] for n in ("Maud", "Tomas")]
        communs = [x for x in a["contextes"] if x in b["contextes"]]
        self.assertTrue(communs)
        for x in communs:
            fait = histoire.fait(c.monde, x["id"])
            self.assertFalse(fait.get("secret"))
            self.assertEqual(fait["mois"], x["mois"])
        self.assertNotEqual(a["valeurs"], b["valeurs"])
        self.assertFalse(TEM.vue_connaissances(c))
        self.assertFalse(PF.parcours(c, self.pere))
