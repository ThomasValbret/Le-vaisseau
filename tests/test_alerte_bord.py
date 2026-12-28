"""La mobilisation et les soins sont des tâches réelles de la carrière."""
import unittest
from unittest.mock import patch

from chantier import branle_bas as BR, quarts as Q, infirmerie as INF, horloge as H
from vaisseau.jeu import Jeu
from vaisseau import campagne
from vaisseau.moteur import OrdreInvalide


class AlerteBord(unittest.TestCase):
    def setUp(self):
        self.j = Jeu(graine="parole")
        self.c = self.j.c

    def test_preuves_et_mobilisation_sans_teleportation(self):
        c = self.c
        gens = c.vie["quarts"]["gens"]
        avant = {n: tuple(g["case"]) for n,g in gens.items()}
        for ciblage, arme, ennemi in ((False,False,False),(False,True,False),(False,False,True),(True,False,False)):
            self.assertFalse(BR.alerter(c,ciblage_observe=ciblage,arme_identifiee=arme,ennemi_identifie=ennemi))
        self.assertIsNone(BR.etat(c))
        self.assertEqual(BR.vue(c)["eclairage"],"normal")
        self.assertTrue(BR.alerter(c,ciblage_observe=True,arme_identifiee=True,motif="piste mesurée"))
        v = BR.vue(c)
        self.assertEqual((v["eclairage"],v["source"]),("alerte","ordinateur"))
        self.assertEqual(v["occupants"],{})
        self.assertEqual(avant,{n:tuple(g["case"]) for n,g in gens.items()})
        messages = sum(len(g["messages"]) for g in gens.values())
        self.assertFalse(BR.alerter(c,ciblage_observe=True,ennemi_identifie=True))
        self.assertEqual(messages,sum(len(g["messages"]) for g in gens.values()))
        self.assertTrue(BR.trajectoire_menacante((30.,0.),(-3.,0.),.1))
        self.assertFalse(BR.trajectoire_menacante((30.,0.),(3.,0.),.1))
        self.assertFalse(BR.trajectoire_menacante((30.,10.),(-3.,0.),.1))
        # Les équipiers avancent par les mêmes quarts ; l'alerte n'est pas une nouvelle scène.
        t=H.instant(c)
        for _ in range(12): Q.avancer(c,1)
        self.assertEqual(H.instant(c),t+720)
        occupes = BR.occupants(c)
        self.assertTrue(occupes)
        for k,n in occupes.items():
            self.assertIn(tuple(gens[n]["case"]),BR.cases_pupitre(Q.Plan(c),k))
            self.assertTrue(gens[n]["ordre"]["arrive"])
        self.assertNotEqual(avant,{n:tuple(g["case"]) for n,g in gens.items()})
        self.assertIsNone(self.j.agir({"type":"homme","action":"postes","tenir":False})["refus"])
        self.assertEqual(BR.vue(c)["eclairage"],"normal")

    def test_engagement_ne_mobilise_pas_et_poste_vide_refuse(self):
        c=self.c
        self.j._lancer(lambda lire,ecrire: campagne.rencontrer(c,"chasseur",lire,ecrire))
        b=self.j.b
        self.assertIsNotNone(b)
        self.assertIsNone(BR.etat(c))
        self.assertFalse(any(t.startswith("Branle-bas") for _,t in b.journal))
        self.assertIsNone(self.j.agir({"type":"homme","action":"postes","tenir":True})["refus"])
        self.assertEqual(BR.vue(c)["source"],"commandant")
        b.confier("tir","capitaine")
        self.assertTrue(b.vide("tir"))
        with self.assertRaises(OrdreInvalide): b.forcer("tir",{"regime":"direct","charge":{"penetrant":1}})
        self.assertFalse(b.prise)
        b.rendre()
        self.assertIsNone(self.j.agir({"type":"bataille","action":"quitter"})["refus"])
        self.assertTrue(BR.etat(c),"la fin du calcul détaillé ne rompt pas l'alerte")

    def test_deces_entre_minutes_retire_le_poste_sans_avancer_le_temps(self):
        c=self.c
        self.j._lancer(lambda lire,ecrire: campagne.rencontrer(c,"chasseur",lire,ecrire))
        b=self.j.b
        self.assertIsNotNone(b)
        nom=next(iter(c.equipage))
        t=H.instant(c)
        b._blesser(nom,1000,True)
        self.assertFalse(Q.accorder_effectif(c))  # le décès a déjà synchronisé les quarts
        b.suivre_postes()
        self.assertNotIn(nom,c.equipage)
        self.assertNotIn(nom,c.vie["quarts"]["gens"])
        self.assertNotIn(nom,BR.occupants(c).values())
        self.assertEqual(H.instant(c),t)
        self.assertTrue(self.j.etat()["gens"])
        b.rendre()
        self.j.agir({"type":"bataille","action":"quitter"})

    def test_medecin_reste_en_service_et_utilise_ordre_de_soin(self):
        c=self.c
        medic=next((n for n,p in c.equipage.items() if p["specialite"]=="medecine"),None)
        if medic is None:
            # Le vaisseau réel peut partir sans médecin ; on en affecte un pour le test de service.
            medic=next(iter(c.equipage))
            c.equipage[medic]["specialite"]="medecine"
        patient=next(n for n in c.equipage if n!=medic)
        INF.marquer(c,patient,2)
        BR.sonner(c)
        self.assertEqual(BR.affectations(c)[medic][1],"infirmerie")
        g=c.vie["quarts"]["gens"][medic]
        # Exercer la vraie minute de travail, et non une guérison instantanée.
        for _ in range(20):
            Q.avancer(c,1)
            if (g["ordre"] or {}).get("quoi")=="soigner":break
        self.assertEqual(g["ordre"]["quoi"],"soigner")
        self.assertEqual(g["ordre"]["cible"],patient)
        self.assertEqual(g["file"][0]["poste"],"infirmerie")
        self.assertTrue(INF.malade(c,patient))
        BR.rompre(c)
        self.assertFalse(any(o["quoi"]=="poste" for o in g["file"]))


if __name__=="__main__":unittest.main()
