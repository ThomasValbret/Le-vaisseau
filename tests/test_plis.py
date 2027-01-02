import json
import unittest

from chantier import contenu as C
from chantier import personnel as P
from chantier import plis as PL
from chantier import travaux as T
from chantier.carriere import Carriere
from chantier.interface import ecran_etape, executer
from chantier.vaisseau import Interdit
from societe import depeches as D


def opposant(c, veut="changer", moyens=("interception",), force=80, qui=None):
    return {"qui": qui or next(o for o in c.societe["orgs"] if o != "garantie"), "nom": "la Partie adverse", "genre": "corporation", "veut": veut, "raison": "le marché lui échappe", "force": force, "moyens": list(moyens)}


def porteur(garant=""):
    """Une partie où une dépêche attend. Toutes n'en ont pas : peu de ports sont à portée au début."""
    for graine in range(12):
        c = Carriere(graine)
        c.garant = garant
        if PL.depeches(c):
            return c
    raise AssertionError("aucune dépêche à porter dans douze parties")


def depart(genes=(), garant="", vrai=None, *, partie=None):
    """Une dépêche en route, avec les opposants que l'on veut."""
    c = porteur(garant) if partie is None else partie
    c.choisie = json.loads(json.dumps(PL.depeches(c)[0]))
    c.choisie["niveau"] = 2
    if vrai is not None:
        c.societe["depeches"][c.choisie["pli"]]["vrai"] = vrai
    vrais, D.opposants = D.opposants, lambda s, m, id_, combien=5: list(genes)
    try:
        c.partir()
    finally:
        D.opposants = vrais
    return c


def choisir(c, debut):
    options = [x["texte"] for x, _ in c.choix()]
    return c.choisir(1 + next(i for i, x in enumerate(options) if x.startswith(debut)))


def former(c, nom):
    P.vie(c.equipage[nom])["diplomes"].append("temoin")


class Depeches(unittest.TestCase):
    def test_l_onu_ne_confie_que_le_faisable(self):
        for graine in range(12):
            c = Carriere(graine)
            for lieu in C.LIEUX:
                c.lieu = lieu
                for m in PL.depeches(c):
                    self.assertEqual(T.obstacles(c, m), [])
                    self.assertLessEqual(m["niveau"], c.rang)
                if T._a_portee(c):   # sinon les planètes sont mal placées, et il faut attendre
                    self.assertEqual(T.obstacles(c, c.mission_suivante()), [], (graine, lieu))
                else:
                    self.assertTrue(any("Les planètes seront au mieux" in x for x in c.empechements()), (graine, lieu))

    def test_une_depeche_se_porte_et_se_lit(self):
        c = depart()
        pli, emetteur = c.mission["contenu"]["pli"], c.mission["contenu"]["client"]
        self.assertEqual(c.societe["depeches"][pli]["etat"], "en_route")
        choisir(c, "Entrer")
        self.assertEqual(Carriere.importer(c.exporter()).exporter(), c.exporter())
        choisir(c, "Lire l'acte tel")
        self.assertIsNone(c.mission)
        self.assertNotIn(pli, c.societe["depeches"])
        self.assertGreater(T.contact(c, emetteur), 0)

    def test_chaque_moyen_fait_une_etape_et_garde_une_issue(self):
        for veut in ("arreter", "changer", "retarder"):
            for k in PL.ORDRE:
                with self.subTest(veut=veut, moyen=k):
                    c = porteur()
                    e = PL.ETAPES[k](c, {**PL.depeches(c)[0], "garant": c.capitaine["nom"]}, opposant(c, veut))
                    self.assertTrue(any(not {"exige", "poste"} & set(x) and x["effets"].get("credits", 0) >= 0 for x in e["choix"]))
                    for x in e["choix"]:
                        self.assertIn(x.get("exige", "coque"), C.TUILES)
                        self.assertIn(x.get("poste", "second"), C.POSTES)

    def test_les_etapes_suivent_l_ordre_du_voyage(self):
        c = Carriere()
        genes = [opposant(c, moyens=[k]) for k in ("interception", "pression", "faux_ordre")]
        e = depart(genes).mission["contenu"]["etapes"]
        self.assertEqual([x["moment"] for x in e], ["depart", "route", "route", "arrivee", "arrivee"])
        self.assertEqual((e[2]["but"], e[2]["force"], e[2]["choix"][0]["combat"]), ("changer", 0, "interception"))  # dix personnes à bord : rien de plus fort

    def substitution(self, garant=""):
        c = depart([opposant(Carriere(), moyens=["pression"])], garant)
        c.mission["depeche"] = "changee"
        choisir(c, "Monter")
        return c

    def test_un_texte_change_ne_se_voit_que_si_on_le_relit(self):
        c = self.substitution()
        self.assertNotIn("changé", ecran_etape(c))
        client = c.mission["contenu"]["client"]
        choisir(c, "Entrer")
        self.assertNotIn("changé", ecran_etape(c))
        choisir(c, "Lire l'acte tel")
        self.assertLess(T.contact(c, client), 0)
        c = self.substitution()
        choisir(c, "Relire")
        self.assertIn("on a changé l'acte", ecran_etape(c))
        self.assertTrue(any(x["texte"] == "Lire le texte changé" for x, _ in c.choix()))

    def test_un_cogitateur_connait_l_acte_par_coeur(self):
        c = self.substitution(PL.COGITATEUR)
        self.assertEqual(c.mission["contenu"]["passagers"], 1)
        self.assertIn("on a changé l'acte", ecran_etape(c))  # sans avoir eu à relire
        self.assertFalse(any("version voulue" in x["texte"] for x, _ in c.choix()))

    def test_un_pli_perdu_se_recite_si_la_memoire_est_formee(self):
        c = Carriere()
        for garant, attendu in (("", "Dire ce que"), (PL.COGITATEUR, "Réciter")):
            d = depart([opposant(c, "arreter")], garant)
            choisir(d, "Livrer le pli")
            self.assertEqual(d.mission["depeche"], "detruite")
            choisir(d, attendu)
            self.assertEqual(d.dossier()["service"]["eclats"], int(garant == PL.COGITATEUR))

    def test_l_archive_demasque_un_acte_qui_ment(self):
        for vrai, eclat in ((False, 1), (True, 0)):
            c = depart(vrai=vrai)
            choisir(c, "Le confronter")
            self.assertEqual("l'acte lui-même ment" in ecran_etape(c), not vrai)
            choisir(c, "Le lire, puis dire")
            self.assertEqual(c.dossier()["service"]["eclats"], eclat)

    def test_une_promesse_se_tient_ou_se_paie(self):
        for lecture, signe in (("Lire la version", 1), ("Lire l'acte tel", -1)):
            c = Carriere()
            o = opposant(c, moyens=["corruption"])
            c = depart([o])
            caisse = c.credits
            choisir(c, "Garder l'argent")
            self.assertGreater(c.credits, caisse)
            choisir(c, "Entrer")
            choisir(c, lecture)
            self.assertGreater(signe * T.contact(c, o["qui"]), 0)

    def test_un_garant_du_bord_doit_etre_forme_et_fidele(self):
        c = porteur()
        nom = sorted(c.equipage)[0]
        with self.assertRaisesRegex(Interdit, "école du témoin"):
            PL.nommer(c, nom)
        former(c, nom)
        self.assertEqual(PL.nommer(c, nom), nom)
        m = {**PL.depeches(c)[0], "garant": nom}
        for confiance, change in ((900, False), (200, True)):
            c.equipage[nom]["confiance"] = confiance
            self.assertEqual("pli" in PL._corruption(c, m, opposant(c))["choix"][0]["effets"], change)
        del c.equipage[nom]
        self.assertEqual(PL.garant(c), c.capitaine["nom"])

    def test_une_depeche_n_attend_pas_toujours(self):
        c = porteur()
        c.accepter(1 + next(i for i, m in enumerate(c.offres()) if m["type"] == "depeche"))
        del c.societe["depeches"][c.choisie["pli"]]
        c.passer(40)  # on s'en aperçoit au changement de mois
        self.assertIsNone(c.choisie)


class Personnes(unittest.TestCase):
    def conduire(self, faux=False):
        c = next(c for c in map(Carriere, range(60)) if PL.personnalite(c) and not T.obstacles(c, PL.personnalite(c)[0]))
        c.choisie = json.loads(json.dumps(PL.personnalite(c)[0]))
        c.choisie["personne"]["faux"] = faux
        c.partir()
        return c

    def arriver(self, c):
        while c.etape().get("scene") != "examen":
            libres = [(i, x["texte"]) for i, (x, o) in enumerate(c.choix(), 1) if not o]
            c.choisir(next((i for i, t in libres if t.startswith(("Se fier", "Poster", "Continuer"))), libres[-1][0]))   # en route, peu importe

    def test_un_imposteur_se_demasque_au_quai(self):
        c = self.conduire(True)
        self.assertTrue(any("imposteur" in x for x in choisir(c, "Relever")))
        self.assertFalse(c.mission["contenu"]["personne"]["faux"])

    def test_garantir_un_imposteur_coute_cher(self):
        c = self.conduire(True)
        client = c.mission["contenu"]["client"]
        self.arriver(c)
        choisir(c, "Répondre")
        self.assertNotIn("Ce n'est pas", ecran_etape(c))
        choisir(c, "Garantir")
        self.assertLess(T.contact(c, client), 0)
        c = self.conduire(True)
        self.arriver(c)
        choisir(c, "Demander un examen")
        choisir(c, "Le dire")
        self.assertGreater(T.contact(c, client), 0)

    def test_quelqu_un_d_enleve_ne_se_garantit_pas(self):
        c = self.conduire()
        c.mission["depeche"] = "volee"
        while c.mission and c.etape().get("scene") != "garantie":
            c.choisir(next(i for i, (_, o) in enumerate(c.choix(), 1) if not o))
        self.assertIn("la cabine est vide", ecran_etape(c))


class Difficulte(unittest.TestCase):
    def test_le_travail_libre_va_du_trop_simple_au_trop_dur(self):
        vues = set()
        for graine in range(40):
            c = Carriere(graine)
            c.rang = 2
            vues |= {T.difficulte(c, m) for m in T.offres(c)}
        self.assertEqual(vues, {"très simple", "à votre mesure", "hors de portée"})

    def test_on_n_accepte_pas_l_infaisable(self):
        for graine in range(40):
            c = Carriere(graine)
            i = next((i for i, m in enumerate(c.offres(), 1) if T.obstacles(c, m)), None)
            if i:
                break
        self.assertIn("Hors de portée", executer(c, f"accepter {i}")[1])
        self.assertIn("hors de portée", executer(c, "missions")[1])

    def test_un_assaut_repousse_ne_paie_presque_rien(self):
        c = Carriere()
        c.rang = 3
        c.choisie = json.loads(json.dumps(T._offre(c, "assaut", "garantie")))
        self.assertEqual(c.choisie["etapes"][0]["choix"][1]["combat"], "assaut")
        for k in ("requis", "personnes"):
            c.choisie.pop(k, None)
        c.partir()
        c.mission.update(assaut="repoussee", civils=12)
        c.choisir(1)
        self.assertIsNone(c.mission)  # pas de reddition à recevoir
        self.assertLess(T.contact(c, "garantie"), 0)
