"""Identité, caractéristiques et fonctions d'un item lancé dans le monde."""
from copy import deepcopy
from types import SimpleNamespace
import json
import unittest
from unittest.mock import patch

from chantier import horloge as H, registre_spatial as RS, leurres as L
from chantier.projectiles import SalveRegistre
from chantier.mobile import Mobile
from chantier.salves import Salve, LARGAGE
from chantier.spatial3d import norme, sub
from chantier.transferts import UA
from vaisseau.projectiles_registre import SalvesRegistre
from vaisseau.arsenal import MISSILES


def monde():
    vol = SimpleNamespace(position=(UA, 0., 10.), vitesse=(5., 30_000., 6.))
    c = SimpleNamespace(jour=1, mission={}, societe={}, bord3d=SimpleNamespace(vol=vol),
                        vie={"quarts": {"minute": 0}, "solaire": {"vol_solaire": True}})
    return c


def temps(c, secondes, physique=None):
    def minute(n):
        q = c.vie["quarts"]
        jours, q["minute"] = divmod(q["minute"] + n, 1440)
        c.jour += jours
        return []
    def vol(dt):
        c.bord3d.vol.position, c.bord3d.vol.vitesse = RS.pas(c.bord3d.vol.position, c.bord3d.vol.vitesse, (0,0,0), dt)
    return H.avancer(c, secondes, physique or vol, minute, lambda: 60)


def selection(c):
    b = SimpleNamespace(carriere=SimpleNamespace(c=c), bord=object(), batiments=[], ancrage=SimpleNamespace(acteurs={}))
    return SalvesRegistre(b, RS.Repere(c.bord3d.vol.position, (1,0,0), (0,1,0)))


class ProgrammesMonde(unittest.TestCase):
    def test_date_allumage_fixe_et_ergols_consommes_une_seule_fois(self):
        c = monde(); sel = selection(c)
        brut = Salve("essai", "nous", Mobile(0,0,0,0), {"penetrant":1}, "croisiere", 500, 1, 0)
        s = sel.inscrire(brut, Mobile(0,0,0,0))
        debut = deepcopy(s.fiche)
        cible = Mobile(1000,0,0,0)
        # Un appel alors que le temps n'a pas avancé ne brûle ni ne tourne.
        s.voler(cible)
        self.assertEqual(s.fiche, debut)
        for _ in range(LARGAGE):
            temps(c, 1, lambda _: (s.voler(cible), s.voler(cible)))
            self.assertEqual(s.fiche["allumage"], debut["allumage"])
            self.assertEqual(s.reserve, debut["etat"]["reserve"])
        def pas(_):
            s.voler(cible)
            apres = deepcopy(s.fiche)
            s.voler(cible)
            self.assertEqual(apres, s.fiche)
        temps(c, 1, pas)
        self.assertLess(s.reserve, debut["etat"]["reserve"])
        self.assertEqual(s.fiche["instant"], H.instant(c))

    def test_caracteristiques_d_exemplaire_sans_catalogue_en_memoire(self):
        from objets.munitions import Munition, MODELES
        from vaisseau import arsenal
        cle = "bord:essai-persistant"
        ancien = arsenal.MISSILES.get(cle)
        self.addCleanup(lambda: arsenal.MISSILES.__setitem__(cle, ancien) if ancien else arsenal.MISSILES.pop(cle, None))
        arsenal.inscrire(cle, Munition(list(MODELES["aiguille"][1]), (), "Aiguille conservée"))
        c = monde(); sel = selection(c)
        brut = Salve("essai", "nous", Mobile(0,0,0,0), {cle:1}, "croisiere", 500, 1)
        s = sel.inscrire(brut, Mobile(0,0,0,0))
        specs = deepcopy(s.munition(cle))
        # Ni l'objet temporaire de lancement, ni le modèle ne possèdent sa charge.
        brut.vivants.clear(); brut.modeles[cle]["degats"] = 0
        arsenal.MISSILES.pop(cle)
        fiche = json.loads(json.dumps(s.fiche))
        repris = SalveRegistre(c, sel.repere, fiche, {})
        self.assertEqual(json.dumps(repris.munition(cle), sort_keys=True), json.dumps(specs, sort_keys=True))
        from chantier.charges_vol import capteur
        self.assertIn("chercheur", capteur(repris.munition(cle)).details)
        temps(c, 1, lambda _: repris.voler(Mobile(1000,0,0,0)))
        self.assertLess(repris.reserve, specs["dv"])
        self.assertEqual(len(repris.vivants), 1)


class LeurresMonde(unittest.TestCase):
    def test_lancement_et_lecture_n_avancent_pas_le_monde(self):
        c = monde(); t = H.instant(c)
        lot = {"niveau":"simple", "nombre":1}
        f = L.lancer(c, (0,1,0), lot)
        self.assertEqual(tuple(f["p"]), c.bord3d.vol.position)
        self.assertEqual(tuple(f["v"]), c.bord3d.vol.vitesse)
        self.assertEqual(f["naissance"], t)
        avant = deepcopy(c.societe)
        L.position(c, f); L.position(c, f)
        with self.assertRaises(ValueError):
            L.avancer(c, f, t+10)
        L.position(c, f, t+10)  # une projection ne modifie pas l'horloge ni l'objet
        lot["nombre"] = 999
        self.assertEqual(c.societe, avant)
        self.assertEqual(H.instant(c), t)
        with self.assertRaises(ValueError):
            L.lancer(c, (0,0,0), lot)
        self.assertEqual(c.societe, avant)

    def test_un_pas_ou_plusieurs_avec_les_memes_echeances(self):
        c = monde(); f = L.lancer(c, (0,1,0), {"niveau":"simple","nombre":1})
        d = deepcopy(c); g = RS.projectiles(d)[f["id"]]
        temps(c, 35)
        for _ in range(35): temps(d, 1)
        self.assertEqual(f, g)
        reserve = f["delta_v_restant"]
        L.avancer(c, f, H.instant(c))
        self.assertEqual(f["delta_v_restant"], reserve)
        self.assertEqual(H.instant(c), H.instant(d))

    def test_extinction_n_efface_pas_la_matiere(self):
        c = monde(); f = L.lancer(c, (0,1,0), {"niveau":"simple","nombre":1})
        fin = f["fin_emission"]
        initial = f["delta_v_restant"]
        temps(c, fin)
        self.assertFalse(L.emet(f, H.instant(c)))
        self.assertIs(RS.projectiles(c)[f["id"]], f)
        self.assertAlmostEqual(f["delta_v_restant"], initial - f["acceleration"] * L.SOSIE["pousse"])
        self.assertFalse(RS.pas_detail(c))
        avant = deepcopy(f); p, v = L.position(c, f)
        temps(c, 65)
        self.assertEqual(f, avant, "la phase balistique se propage depuis son dernier échantillon")
        q, w = L.position(c, f)
        self.assertGreater(norme(sub(q, p)), 0)
        self.assertEqual(f, avant)
        self.assertEqual(f["etat"], "intact")

    def test_destruction_enregistree_une_fois_et_pas_de_resurrection(self):
        c = monde(); f = L.lancer(c, (0,1,0), {"niveau":"simple","nombre":1})
        temps(c, 2)
        self.assertTrue(L.detruire(c, f, "impact observé"))
        avant = deepcopy(f)
        self.assertFalse(L.detruire(c, f, "second appel"))
        temps(c, 10)
        self.assertEqual(f, avant)
        self.assertFalse(L.emet(f, H.instant(c)))
        self.assertEqual(len(RS.projectiles(c)), 1)
        self.assertEqual(f["destruction"]["instant"], 2)
        self.assertGreater(norme(sub(L.position(c, f)[0], avant["p"])), 0)


class IntegrationMonde(unittest.TestCase):
    def partie(self, preparer=None):
        from .test_impacts_monde import ImpactsMonde
        return ImpactsMonde().partie(preparer)

    def test_sosie_survit_au_calcul_et_a_la_sauvegarde(self):
        from chantier.carriere import Carriere
        from vaisseau.leurres_registre import SosiesRegistre
        from chantier import munitions as MU
        def preparer(c):
            # Un exemplaire acquis et un stock réellement embarqué avant le calcul.
            c.bord.etats["leurres_actifs"] = 1
            r = MU.etat(c)
            self.assertGreaterEqual(r["missiles"], 1)
            r["soute"] = {"sosie": 1, "penetrant": r["missiles"] - 1}
            c.vie["munitions"] = r
        j,b,n = self.partie(preparer); c = j.c
        avant = MU.etat(c)["missiles"]
        self.assertEqual(MU.etat(c)["soute"]["sosie"], 1)
        prets = sum(t <= b.instant for t in b.tubes)
        self.assertGreater(prets, 0)
        b._tirer({"charge":{"sosie":1}})
        self.assertEqual(MU.etat(c)["soute"].get("sosie", 0), 0)
        self.assertEqual(MU.etat(c)["missiles"], avant - 1)
        self.assertEqual(b.soute.get("sosie", 0), 0)
        s = b.sosies[0]; f = s.fiche
        self.assertIs(RS.projectiles(c)[s.id], f)
        self.assertEqual(tuple(f["p"]), c.bord3d.vol.position)
        p = deepcopy(f)
        b.vue_regards(); b.vue_regards()
        self.assertEqual(f,p)
        b.dupe = s
        if not b.fin: b.rendre()
        self.assertIsNone(j.agir({"type":"bataille","action":"quitter"})["refus"])
        self.assertIs(RS.projectiles(c)[s.id], f)
        self.assertIsNone(j.avancer_secondes(1)["refus"])
        self.assertEqual(f["instant"], H.instant(c))
        d = Carriere.importer(c.exporter())
        g = RS.projectiles(d)[s.id]
        self.assertEqual(json.dumps(f, sort_keys=True), json.dumps(g, sort_keys=True))
        from chantier import quarts as Q
        Q.avancer_secondes(d,1)
        self.assertEqual(g["instant"], H.instant(d))
        # Ouvrir une nouvelle sélection ne crée ni ne recharge le leurre.
        b.carriere.c = d
        nouveau = SosiesRegistre(b)
        self.assertEqual(len(nouveau), 1)
        self.assertIs(nouveau[0].fiche, g)

    def test_munition_assemblee_touche_dans_un_nouveau_processus(self):
        import subprocess
        import sys
        from objets.munitions import Munition, MODELES
        from vaisseau import arsenal
        from .test_impacts_monde import ImpactsMonde
        cle = "bord:essai-processus-persistant"
        arsenal.inscrire(cle, Munition(list(MODELES["aiguille"][1]), (), "Munition sauvegardée"))
        self.addCleanup(arsenal.MISSILES.pop, cle, None)
        helper = ImpactsMonde()
        j,b,n = self.partie()
        f = helper.salve(b, n["id"])
        from chantier import charges_vol as CV
        f["etat"].update(charge={cle:1}, vivants=[cle], modeles={cle:CV.figer(cle)})
        helper.quitter(j,b)
        enfant = r"""
import json, sys
from copy import deepcopy
from chantier.carriere import Carriere
from chantier import quarts as Q, registre_spatial as RS
from vaisseau.arsenal import MISSILES
sauve, cle, projectile, coque = json.load(sys.stdin)
assert cle not in MISSILES
c = Carriere.importer(sauve)
q = c.societe['coques'][coque]
avant = deepcopy(q.get('traces', {}))
Q.avancer_secondes(c, 1)
assert projectile not in RS.projectiles(c)
assert q.get('traces', {}) != avant
assert cle not in MISSILES, 'aucune réparation globale du catalogue à la lecture'
"""
        subprocess.run([sys.executable, "-c", enfant], input=json.dumps([j.c.exporter(), cle, f["id"], n["coque"]]),
                       text=True, capture_output=True, check=True)

    def test_extinction_et_destruction_coupent_le_trompeur_pas_la_trajectoire(self):
        j,b,n = self.partie(); c = j.c
        b._lancer_sosie()  # scénario de leurre déjà servi par un lanceur
        s = b.sosies[0]
        b.dupe = s
        f = s.fiche
        # Une autonomie épuisée n'est pas un ordre de destruction.
        f["fin_emission"] = H.instant(c)
        b.sosies.actualiser()
        self.assertIsNone(b.dupe)
        self.assertEqual(len(b.sosies), 0)
        self.assertEqual(f["etat"], "intact")
        self.assertIs(RS.projectiles(c)[s.id], f)
        b._perdre_sosie(s, "impact constaté")
        self.assertEqual(f["etat"], "detruit")
        self.assertIs(RS.projectiles(c)[s.id], f)

    def test_coordonner_des_salves_ne_fusionne_pas_leurs_etats(self):
        j,b,n = self.partie(); c=j.c
        a=b.adversaires[0]
        originals=[]
        for i in range(2):
            s=Salve(str(i),'nous',b.nous,{'penetrant':1},'froid',500,1)
            s.adv=a
            s=b._inscrire_salve(s,b.nous)
            originals.append(s)
        f0,f1=[s.fiche for s in originals]
        p0,p1=deepcopy(f0['p']),deepcopy(f1['p'])
        b._allumer(None)
        self.assertIs(RS.projectiles(c)[f0['id']],f0)
        self.assertIs(RS.projectiles(c)[f1['id']],f1)
        self.assertEqual((f0['p'],f1['p']),(p0,p1))
        self.assertEqual((len(originals[0].vivants),len(originals[1].vivants)),(1,1))
        self.assertTrue(all(s.regime!='froid' for s in originals))


if __name__ == '__main__': unittest.main()
