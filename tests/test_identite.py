"""Qui nous attaque, et pourquoi : le bord ne sait que ce qu'il a vu et reconnu."""
import unittest
from unittest.mock import patch

from chantier import approches as AP
from chantier import carte as CA
from chantier import identite as ID
from chantier import tirs as TI
from chantier import tirs_recus as TR
from chantier.carriere import Carriere
from chantier.interface import executer
from objets.catalogue import OBJETS
from objets.munitions import SERIE
from societe import coques as Q
from societe import navires as N
from societe import orbites as R
from societe import trafic


class Identite(unittest.TestCase):
    def setUp(self):
        self.c = c = Carriere("a")
        c.mission = {"jours": 0, "duree": 90, "contenu": {"de": c.lieu, "vers": "Mars"}}
        c.vie["quarts"] = {"voyage": None}
        c.contacts.clear()
        self.n = next(n for n in N.en_route(c.societe, R.mois_du_jour(c.societe, c.jour)) if n["genre"] == "patrouille")
        self.q = Q.coque(c.societe, self.n)

    def salve(self, signe, sorte="guerre"):
        c, (p, v) = self.c, TI.nous(self.c)
        t = TI.salve("r1", "Missile de série", SERIE, 3, "sobre", {"jours": 5.5, "reste": 3.0, "approche": 15.0, "depart": v}, c.jour, p, TR.Tireur(c, self.q).erreur, tireur=self.q["id"], navire=self.n["id"],
                     nom=self.n["nom"], proprio=self.q["proprio"], sorte=sorte, raison="Mars nous tient pour ennemis", esquive=0.0, reperee=c.jour)
        t["signe"] = signe
        c.vie["recus"] = [t]
        return t

    def test_par_defaut_ni_nom_ni_raison(self):
        self.salve(False)
        ID.apprendre(self.c, self.n)                      # connaître ce vaisseau ne dit pas que c'est lui qui a tiré
        self.assertEqual((TR.vue(self.c)[0]["tireur"], TR.vue(self.c)[0]["raison"]), (None, None))
        self.assertIn("tireur inconnu", executer(self.c, "tirs")[1])

    def test_le_depart_vu_ne_donne_qu_un_echo(self):
        t = self.salve(True)
        self.assertEqual(ID.tireur(self.c, t), (ID.echo(self.n["id"]), None))
        TR._alarme(self.c, t, "un moteur s'est allumé au loin", qui=True)
        self.assertNotIn(self.n["nom"], self.c.vie["alarme_salve"])
        self.assertIn(ID.IGNORE, self.c.vie["alarme_salve"])

    def test_vu_et_reconnu_le_mobile_reste_prive(self):
        t = self.salve(True)
        ID.apprendre(self.c, self.n)
        self.assertEqual(ID.tireur(self.c, t), (self.n["nom"], None))
        t["sorte"] = "proie"
        self.assertEqual(ID.tireur(self.c, t), (self.n["nom"], None))

    def test_un_ami_doit_transmettre_l_identite_de_chaque_coque(self):
        self.assertFalse(ID.connu(self.c, self.n))
        self.c.contacts[self.q["proprio"]] = ID.AMI
        self.assertFalse(ID.connu(self.c, self.n))
        ID.apprendre(self.c, self.n, canal="radio", fondement="identification déclarée", source="autorité du port")
        self.assertTrue(ID.connu(self.c, self.n))
        t = self.salve(True)
        ancien = ID.tireur(self.c, t)
        self.n["nom"] = t["nom"] = "Nouveau nom jamais annoncé"
        self.assertEqual(ID.tireur(self.c, t), ancien)
        self.assertEqual(ID.nom(self.c, self.n), ancien[0])

    def test_la_carte_ne_nomme_pas_un_echo(self):
        with patch.object(CA, "portee", lambda c: 50.0):
            x = next(n for n in CA.carte(self.c)["navires"] if n["id"] == self.n["id"])
            self.assertEqual((x["nom"], x["proprio"], x["vers"], x["genre"]), (ID.echo(self.n["id"]), None, None, "inconnu"))
            self.assertNotIn(self.n["nom"], executer(self.c, "carte")[1])
            self.assertIn("Personne à bord ne sait", CA.dossier(self.c, self.n["id"]))
            ID.apprendre(self.c, self.n)
            self.assertEqual(next(n for n in CA.carte(self.c)["navires"] if n["id"] == self.n["id"])["nom"], self.n["nom"])

    def test_une_ronde_de_ligne_courte_est_un_echo_comme_un_autre(self):
        s, ici = self.c.societe, R.mois_du_jour(self.c.societe, self.c.jour)
        n = {**next(n for n in trafic.courts(s, self.c.monde, ici)), "genre": "patrouille", "id": "c0-patrouille-terre-lune-0.12a"}
        nom = ID.nom(self.c, n)
        self.assertRegex(nom, r"^Écho C\d{4}$", "sa ligne ne se lit pas dans son écho")

    def test_etudier_sa_coque_donne_son_nom_et_eclaire_l_attaque(self):
        self.salve(True)
        with patch.object(ID.G, "reconnaitre", lambda part, savoir: 1.0), patch.object(AP, "nos_zones", lambda c: {"passive": 50.0, "active": 0.0}):
            AP._etudier(self.c)
        texte = next(t for _, t in self.c.journal if "qui nous a tiré dessus" in t)
        for mot in (ID.echo(self.n["id"]), self.n["nom"], "Nous ne savons pas pourquoi"):
            self.assertIn(mot, texte)

    def test_un_fichier_de_signatures_fait_reconnaitre_plus_vite(self):
        sans = ID.savoir(self.c)
        with patch.object(ID, "connues_a_bord", lambda bord: {"fichier_signatures"}):
            self.assertGreater(ID.savoir(self.c), sans)


if __name__ == "__main__":
    unittest.main()
