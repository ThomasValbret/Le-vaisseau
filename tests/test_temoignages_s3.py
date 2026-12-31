"""Identités et acquisitions dans la carrière et ses archives réelles."""
import unittest
from copy import deepcopy

from chantier import horloge as H, identifiants as IDS, temoignages as TEM
from chantier.carriere import Carriere
from chantier.vaisseau import Interdit, reperes
from vaisseau.jeu import Jeu


class Identites(unittest.TestCase):
    def test_coque_attribuee_sans_decaler_les_salves_et_sans_recyclage(self):
        from chantier import flotte as F, registre_spatial as RS
        c = Carriere("parole")
        temoin = Carriere("parole")
        coque = F.assurer_coque(c)
        self.assertEqual(RS.identifiant(c, "salve-"), RS.identifiant(temoin, "salve-"))
        sauvegarde = c.exporter()
        del sauvegarde["societe"]["numero_coque_bord"]
        sauvegarde["societe"]["numero_spatial"] = 42  # borne de l'ancienne série partagée
        r = Carriere.importer(sauvegarde)
        self.assertEqual(F.assurer_coque(r), coque)
        F.ranger(r, r.modele, r.vaisseau.copie(), "bord")
        self.assertEqual(r.quais[-1]["coque_bord"], "coque-bord-43")
        presents = {t["composant_id"] for _, t in r.vaisseau.tuiles()}
        nouveau = {t["composant_id"] for t in r.quais[-1]["vaisseau"]["tuiles"]}
        self.assertTrue(presents.isdisjoint(nouveau))
        self.assertEqual(RS.identifiant(r, "salve-"), "salve-43")

    def test_homonymes_et_succession_sans_transfert(self):
        c = Carriere("parole")
        temoin = next(iter(c.equipage))
        fiche = {k: c.equipage[temoin][k] for k in ("specialite", "competence", "technique", "grade", "confiance")}
        fiche.update(c._etat_civil("Camille Marin", 30, 12))
        a = c.embaucher("Camille Marin", fiche)
        b = c.embaucher("Camille Marin", fiche)
        self.assertEqual(c.equipage[a]["nom_civil"], c.equipage[b]["nom_civil"])
        self.assertNotEqual(IDS.personne(c, a), IDS.personne(c, b))
        u = IDS.personne(c, a)
        TEM.recevoir_rapport(c, "machines", {"capitaine": c.capitaine["nom"], "auteur": b,
                                             "date": H.instant(c), "canal": "de vive voix", "observations": []})
        c.postes["second"] = a
        self.assertEqual(IDS.personne(c, a), u)
        c.succeder(a, "retraite")
        self.assertEqual(IDS.personne(c), u)
        self.assertEqual(TEM.rapports_recus(c, "machines"), [])
        self.assertNotEqual(IDS.personne(c), IDS.personne(c, b))

    def test_un_auteur_parti_ne_peut_pas_etre_joint_par_son_nom(self):
        c = Carriere("parole")
        nom = next(iter(c.equipage))
        fiche = deepcopy(c.equipage[nom])
        TEM.recevoir_rapport(c, "machines", {"capitaine": c.capitaine["nom"], "auteur": nom,
                                             "date": H.instant(c), "canal": "de vive voix", "observations": []})
        c._quitter(nom)
        successeur = c.embaucher(nom, fiche)
        self.assertNotEqual(IDS.personne(c, successeur), fiche["personne_id"])
        with self.assertRaises(Interdit):
            TEM.joindre_auteur(c, "machines", 1)

    def test_composant_repare_puis_remplace_et_archive(self):
        c = Carriere("parole")
        case, piece = next((p, t) for p, t in c.vaisseau.tuiles() if t["type"] == "capteur")
        identifiant = piece["composant_id"]
        capitaine = c.capitaine["nom"]
        TEM.constater_inspection(c, capitaine, case, piece["type"], "Constat d'origine")
        c._finir({"action": "reparer", **reperes(case), "couche": "equipement"})
        self.assertEqual(c.vaisseau.dessus(case)["composant_id"], identifiant)
        c._finir({"action": "retirer", **reperes(case)})
        c._finir({"action": "poser", "type": piece["type"], "materiau": piece["materiau"], **reperes(case)})
        r = Carriere.importer(c.exporter())
        self.assertNotEqual(r.vaisseau.dessus(case)["composant_id"], identifiant)
        ancienne = TEM.inspections_connues(r, capitaine)[0]["donnees"]
        self.assertEqual(ancienne["composant_id"], identifiant)
        self.assertEqual(ancienne["texte"], "Constat d'origine")


class Acquisition(unittest.TestCase):
    def test_deux_temoin_contradictoires_delai_perte_et_reprise(self):
        c = Carriere("parole")
        a, b = [IDS.personne(c, n) for n in list(c.equipage)[:2]]
        cap = IDS.personne(c)
        date = H.instant(c)
        a_vue = TEM.observer(c, a, "composant-1", "fuite", libelle="Conduite",
                             signal="sifflement", perception="sifflement net", interpretation="fuite",
                             certitude=0.8, fondement="audition", perime_a=date + 11)
        b_vue = TEM.observer(c, b, "composant-1", "fuite", libelle="Conduite",
                             signal="cadran", perception="pression stable", interpretation="pas de fuite",
                             certitude=0.6, fondement="manomètre", perime_a=date + 11)
        with self.assertRaises(ValueError):
            TEM.decider_transmission(c, a_vue, b, cap, source="B", canal="radio")
        t = TEM.decider_transmission(c, a_vue, a, cap, source="A", canal="radio")
        self.assertEqual(TEM.vue_connaissances(c), [])
        with self.assertRaises(ValueError):
            TEM.clore_transmission(c, t, recue=True)
        TEM.emettre(c, t, 10)
        with self.assertRaises(ValueError):
            TEM.clore_transmission(c, t, recue=True)
        c = Carriere.importer(c.exporter())
        c.vie["horloge"] = {"seconde": 10}
        self.assertTrue(TEM.clore_transmission(c, t, recue=True))
        self.assertFalse(TEM.clore_transmission(c, t, recue=True))
        v = TEM.vue_connaissances(c)
        self.assertEqual([(x["statut"], x["source"], x["emission"], x["reception"]) for x in v],
                         [("rapporté", "A", date, date + 10)])
        self.assertNotIn("pas de fuite", str(v))
        perdu = TEM.decider_transmission(c, b_vue, b, cap, source="B", canal="radio")
        TEM.emettre(c, perdu, 10)
        TEM.clore_transmission(c, perdu, recue=False)
        self.assertEqual(TEM.vue_connaissances(c), v)
        autre = TEM.decider_transmission(c, b_vue, b, cap, source="B", canal="entretien")
        TEM.emettre(c, autre, 0)
        TEM.clore_transmission(c, autre, recue=True)
        c.vie["horloge"]["seconde"] = 11
        vue = TEM.vue_connaissances(c)
        self.assertEqual(len(vue), 2)
        self.assertTrue(all(x["périmé"] and x["contredit"] for x in vue))
        TEM.fait(c, "machines", "composant-1", "constat privé", {"fuite": False})
        self.assertEqual(TEM.vue_connaissances(c), vue)
        self.assertEqual(TEM.vue_connaissances(Carriere.importer(c.exporter())), vue)

    def test_projection_terminale_ne_declenche_pas_de_reception(self):
        j = Jeu(graine="parole")
        c = j.c
        a = IDS.personne(c)
        TEM.observer(c, a, "intervention-1", "inspection", libelle="Console",
                     signal="voyant", perception="vert", interpretation="au repos",
                     certitude=1, fondement="vue")
        avant = deepcopy(c.vie)
        j._ligne({"ligne": "connaissances"})
        self.assertIn("vu · Console : au repos", "\n".join(j.console))
        self.assertEqual(c.vie, avant)

    def test_radio_archive_uniquement_a_la_reception_et_historique_conserve(self):
        from tests.test_ondes import ouvert
        j, _ = ouvert()
        e = j.agir({"type": "radio", "faire": "dire", "qui": "port:Mars", "sujet": "donnees", "choix": "journal"})
        dans = e["radio"]["echanges"][0]["dans"]
        self.assertEqual(TEM.documents_prives(j.c, "radio"), [])
        j.agir({"type": "temps", "n": dans - 1})
        self.assertEqual(TEM.documents_prives(j.c, "radio"), [])
        j.agir({"type": "temps", "n": 1})
        docs = TEM.documents_prives(j.c, "radio")
        self.assertEqual(len(docs), 1)
        self.assertLess(docs[0]["donnees"]["emission_demande"], docs[0]["date"])
        j._ligne({"ligne": "archives radio 1"})
        self.assertIn(docs[0]["donnees"]["texte"], str(j.console))
        self.assertEqual(TEM.documents_prives(Carriere.importer(j.c.exporter()), "radio"), docs)
