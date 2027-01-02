"""Les collègues transmettent un cas, pas le dossier ni l'avis de la personne."""
from copy import deepcopy
import json
import unittest

from chantier import biographies as BIO, horloge, interface, passes, personnalites as PN
from chantier import personnel, personnes, quarts, temoignages as TEM, vie
from chantier.carriere import Carriere


def reprendre(c):
    return Carriere.importer(json.loads(json.dumps(c.exporter())))


def cas(fiche, reference):
    return [(i, s) for i, s in PN.souvenirs(fiche) if s["source"]["reference"] == reference]


def recus(c, nom):
    return [d for d in TEM.documents(c, "confidences", TEM.adresse_personnelle(c, nom))
            if d["nature"] == "exercice_rapporte"]


class TransmissionMetier(unittest.TestCase):
    def test_leleve_devient_formateur_au_voyage_suivant(self):
        c = Carriere("parole")
        c.partir()
        c.choisir(1)
        ref = "monde:8"
        (_, cours), = cas(c.equipage["Maud"], ref)
        (numero, premier), = cas(c.equipage["Idriss"], ref)
        self.assertFalse(cas(c.equipage["Jun"], ref))
        origine = next(d for d in recus(c, "Idriss") if d["donnees"]["texte"] == premier["texte"])
        c.succeder("Maud", "retraite")
        c = reprendre(c)
        c.accepter(1)
        c.partir()
        c.choisir(1)
        c = reprendre(c)
        (_, relais), = cas(c.equipage["Jun"], ref)
        self.assertEqual(relais["genre"], "rapporte")
        self.assertEqual(relais["source"]["formateur"], c.equipage["Idriss"]["personne_id"])
        self.assertEqual(relais["source"]["exercice"], numero)
        self.assertEqual(relais["source"]["extrait"], cours["source"]["extrait"])
        self.assertLess(premier["date"], relais["date"])
        doc = next(d for d in recus(c, "Jun") if d["donnees"]["texte"] == relais["texte"])
        self.assertEqual(doc["date"], relais["date"])
        self.assertEqual(doc["donnees"]["fondement"],
                         {"genre": "rapporte", "reference": origine["reference"], "date": origine["date"]})
        self.assertNotIn(premier["lecture"], relais["texte"])
        self.assertNotIn(cours["lecture"], relais["texte"])
        self.assertEqual(cas(c.equipage["Idriss"], ref), [(numero, premier)])
        self.assertNotIn(relais["texte"], interface.ecran_dossier(c, "Jun"))
        self.assertNotIn(doc, TEM.documents_prives(c, "confidences"))
        c.succeder("Jun", "retraite")
        c = reprendre(c)
        self.assertIn(doc, TEM.documents_prives(c, "confidences"))
        self.assertNotIn(origine, TEM.documents_prives(c, "confidences"))
        notices = deepcopy(TEM.notices_recues(c))
        for _ in range(2):
            self.assertIn(relais["texte"], " ".join(TEM.archives(c, "confidences")))
        self.assertEqual(TEM.notices_recues(c), notices)
        c.succeder("Tomas", "retraite")
        self.assertNotIn(doc, TEM.documents_prives(reprendre(c), "confidences"))

    def test_transmettre_de_memoire_apres_depart_sans_consulter_le_monde(self):
        c = Carriere("parole")
        vie._former(c)
        doc, = recus(c, "Jun")
        # Même structure qu'un reçu de la distribution C.
        for r in c.vie[TEM.CLE]["documents"]:
            if r == doc:
                r["donnees"].pop("fondement", None)
                r["donnees"].pop("cas", None)
        c.succeder("Maud", "retraite")
        c.succeder("Tomas", "retraite")
        c = reprendre(c)
        c.monde["faits"][0]["f"] = "ONU"
        c.passer(1)
        avant = passes._tient(c, "Jun")[0]
        BIO.transmettre_exercice(c, "Jun", "Lin")
        recu, = recus(c, "Lin")
        self.assertIn(cas(c.equipage["Jun"], "monde:0")[0][1]["source"]["extrait"],
                      recu["donnees"]["texte"])
        self.assertNotEqual(passes._tient(c, "Jun")[0], avant)
        self.assertFalse(cas(c.equipage["Lin"], "monde:2"))
        avant = deepcopy(c.equipage)
        BIO.transmettre_exercice(c, "Jun", "Lin")
        self.assertEqual(c.equipage, avant)
        self.assertEqual(recus(c, "Lin"), [recu])
        # Une troisième remise par le nouveau détenteur ne dépend pas du premier.
        recrue, = c.recruter("machines")
        BIO.transmettre_exercice(c, "Lin", recrue)
        dernier, = recus(c, recrue)
        self.assertEqual(dernier["donnees"]["fondement"]["reference"], recu["reference"])
        self.assertNotIn("Maud", dernier["donnees"]["texte"])

    def test_aucun_relais_sans_recu_concordant(self):
        c = Carriere("parole")
        vie._former(c)
        for champ in ("destinataire", "date", "reference", "auteur", "texte", "canal", "nature", "cas", "absent"):
            with self.subTest(champ=champ):
                r = reprendre(c)
                docs = r.vie[TEM.CLE]["documents"]
                doc = next(d for d in docs if d["nature"] == "exercice_rapporte")
                if champ == "absent":
                    docs.remove(doc)
                elif champ in doc:
                    doc[champ] = "autre" if champ != "date" else doc[champ] + 1
                else:
                    doc["donnees"][champ] = "autre"
                avant = deepcopy(r.equipage)
                BIO.transmettre_exercice(r, "Jun", "Lin")
                self.assertEqual(r.equipage, avant)
                self.assertFalse(recus(r, "Lin"))

    def test_confidence_du_formateur_ne_transfere_pas_la_piece(self):
        c = Carriere("parole")
        vie._former(c)
        BIO.transmettre_exercice(c, "Jun", "Lin")
        i, geste = list(PN.souvenirs(c.equipage["Jun"]))[-1]
        self.assertEqual(geste["genre"], "vecu")
        self.assertEqual(geste["source"]["eleve"], c.equipage["Lin"]["personne_id"])
        self.assertNotIn(geste["texte"], interface.ecran_dossier(c, "Jun"))
        dit = personnes.decouvrir(c, "Jun", "parcours")
        self.assertIn(geste["texte"], dit)
        self.assertNotIn(recus(c, "Lin")[0]["donnees"]["texte"], dit)
        self.assertFalse(recus(c, c.capitaine["nom"]))
        geste["lecture"] = "Avis ultérieur"
        r = reprendre(c)
        self.assertIn(dit, interface.ecran_dossier(r, "Jun"))
        self.assertNotIn("Avis ultérieur", interface.ecran_dossier(r, "Jun"))
        r.succeder("Tomas", "retraite")
        self.assertNotIn(dit, interface.ecran_dossier(reprendre(r), "Jun"))

    def test_une_remise_future_meme_concordante_ne_peut_pas_servir(self):
        c = Carriere("parole")
        c.passer(1)
        BIO.transmettre_exercice(c, "Maud", "Jun")
        doc, = recus(c, "Jun")
        # Contre-épreuve d'un import incohérent, le reçu et la mémoire sont à J2.
        c.jour = 1
        BIO.transmettre_exercice(c, "Jun", "Lin")
        self.assertFalse(recus(c, "Lin"))
        c.jour = 2
        BIO.transmettre_exercice(c, "Jun", "Lin")
        self.assertEqual(recus(c, "Lin")[0]["donnees"]["fondement"]["date"], doc["date"])

    def test_homonyme_et_profil_emprunte(self):
        c = Carriere("parole")
        vie._former(c)
        autre = c.embaucher("Jun", deepcopy(c.equipage["Jun"]))
        self.assertNotEqual(c.equipage[autre]["personne_id"], c.equipage["Jun"]["personne_id"])
        BIO.transmettre_exercice(c, autre, "Lin")
        self.assertFalse(recus(c, "Lin"))
        c.equipage[autre][PN.CLE] = deepcopy(c.equipage["Jun"][PN.CLE])
        BIO.transmettre_exercice(c, "Maud", autre)
        self.assertFalse(recus(c, autre))

    def test_quarts_exigent_presence_et_capacite_des_deux(self):
        c = Carriere("parole")
        vie._former(c)
        quarts.activer(c)
        q = c.vie["quarts"]["gens"]
        q["Lin"]["case"] = [-5, -5, -5]
        BIO.transmettre_exercice(c, "Jun", "Lin")
        self.assertFalse(recus(c, "Lin"))
        q["Lin"]["case"] = list(q["Jun"]["case"])
        for n in ("Jun", "Lin"):
            corps = c.vie["sante"]["gens"][n]
            corps["hors_bord"] = True
            BIO.transmettre_exercice(c, "Jun", "Lin")
            self.assertFalse(recus(c, "Lin"))
            corps["hors_bord"] = False
        BIO.transmettre_exercice(c, "Jun", "Lin")
        self.assertEqual(recus(c, "Lin")[0]["date"], horloge.instant(c))

    def _inscription_apres_recit(self):
        c = Carriere("famille-test")
        personnel.former(c, "brevet", "place", "Maud")
        c.jour = c.perso["absents"]["Maud"]["retour"]
        personnel.journee(c)
        personnel.rappeler(c, "Maud")
        ref = "monde:95"
        for _, s in PN.souvenirs(c.equipage["Maud"]):
            if s["genre"] == "etudie":
                BIO.transmettre_exercice(c, "Maud", "Jun")
        (i, recit), = cas(c.equipage["Jun"], ref)
        self.assertEqual(recit["genre"], "rapporte")
        personnel.former(c, "brevet", "place", "Jun")
        c = reprendre(c)
        inscription = c.perso["absents"]["Jun"]
        self.assertEqual(cas(inscription["fiche"], ref), [(i, recit)])
        return c, inscription, ref, i, recit

    def test_du_recit_a_letude_dun_cas_local(self):
        c, inscription, ref, i, recit = self._inscription_apres_recit()
        c.jour = inscription["retour"]
        personnel.journee(c)
        personnel.rappeler(c, "Jun")
        c = reprendre(c)
        ancien, (_, etude) = cas(c.equipage["Jun"], ref)
        self.assertEqual(ancien, (i, recit))
        self.assertEqual(etude["genre"], "etudie")
        self.assertEqual(etude["source"]["recit_anterieur"], i)
        self.assertLess(recit["date"], etude["date"])
        self.assertEqual("h281", etude["source"]["habitat"])
        self.assertNotIn(etude["lecture"], interface.ecran_dossier(c, "Jun"))
        BIO.transmettre_exercice(c, "Jun", "Lin")
        doc, = recus(c, "Lin")
        self.assertEqual(doc["donnees"]["fondement"], {"genre": "etudie", "date": etude["date"]})
        self.assertIn(etude["source"]["extrait"], doc["donnees"]["texte"])

    def test_deux_formulations_differentes_sans_verdict_ni_reecriture(self):
        c, inscription, ref, i, recit = self._inscription_apres_recit()
        original = deepcopy(recit)
        # Variation de rédaction dans le seul dossier du cours, aucun fait ajouté.
        dossier = next(x for x in inscription["programme"] if x["reference"] == ref)
        dossier["extrait"] = "Extrait abrégé du dossier de l'atelier."
        c.jour = inscription["retour"]
        personnel.journee(c)
        personnel.rappeler(c, "Jun")
        r = reprendre(c)
        premier, (_, etude) = cas(r.equipage["Jun"], ref)
        self.assertEqual(premier, (i, original))
        self.assertEqual(etude["source"]["recit_anterieur"], i)
        self.assertIn("vérifier", etude["lecture"])
        self.assertIn("verite", etude["effets"])
        self.assertEqual(recus(c, "Jun"), recus(r, "Jun"))
        self.assertNotIn(etude["texte"], interface.ecran_dossier(r, "Jun"))
        self.assertNotIn(original["texte"], interface.ecran_dossier(r, "Jun"))
