"""Une salve détachée continue dans le monde, sans connaissance de sa vraie cible."""
import json
import unittest
from copy import deepcopy

from chantier import horloge as H, registre_spatial as RS, alentours as AL, impacts as I
from chantier.carriere import Carriere
from chantier.spatial3d import add, mul, sub
from societe import navires as N
from vaisseau.jeu import Jeu
from vaisseau.espace import Salve


class ImpactsMonde(unittest.TestCase):
    def partie(self, preparer=None):
        j = Jeu(accueil=True)
        self.assertIsNone(j.agir({"type": "partie", "faire": "scenario", "scenario": "voyage", "graine": "parole"})["refus"])
        j.agir({"type": "temps", "n": 1})
        c = j.c
        if preparer is not None:
            preparer(c)
        x = next(x for x in AL.contacts(c, AL.heure(c)) if x["a_vue"])
        self.assertIsNone(j.agir({"type": "ligne", "ligne": "attaquer " + x["id"]})["refus"])
        b = j.b
        self.assertIsNotNone(b.ancrage)
        n = N.au_registre(c.societe, x)
        return j, b, n

    def salve(self, b, cible, ennemi=False, manque=False, munition='penetrant'):
        c = b.carriere.c
        a = b.adversaires[0]
        s = Salve("essai", "ennemi" if ennemi else "nous", a.eux if ennemi else b.nous,
                  {munition: 1}, "froid", 500, 1)
        s.adv = a
        if ennemi:
            s.but = b.bord
        s = b._inscrire_salve(s, a.eux if ennemi else b.nous)
        fiche = s.fiche
        p, v = RS.etat_cible(c, cible, H.instant(c))
        r = b.ancrage.repere
        # Un passage complet dans un seul pas ; une piste périmée peut être
        # à côté de la coque. La distance d'essai ne définit pas la règle.
        piste = add(p, mul(r.ey, 5000)) if manque else p
        fiche["p"] = list(sub(piste, mul(r.ex, 1000)))
        fiche["v"] = list(add(v, mul(r.ex, 2000)))
        fiche["piste"] = {"p": list(piste), "v": list(v), "instant": H.instant(c)}
        s.bruler = s.reserve = 0
        s.limite = H.instant(c) + 10
        return fiche

    def quitter(self, j, b):
        if not b.fin:
            b.rendre()
        self.assertIsNone(j.agir({"type": "bataille", "action": "quitter"})["refus"])

    def test_distance_relative_continue(self):
        self.assertEqual(I.distance_segment((-2, 0, 0), (3, 0, 0)), 0)
        self.assertAlmostEqual(I.distance_segment((-2, 5, 0), (3, 5, 0)), 5)
        self.assertEqual(I.distance_segment((3, 0, 0), (3, 0, 0)), 3)

    def test_impact_sur_coque_du_monde_apres_cloture_et_reprise(self):
        j, b, n = self.partie()
        f = self.salve(b, n["id"])
        self.quitter(j, b)
        # La sauvegarde contient bien le projectile en vol, pas la bataille.
        c = Carriere.importer(j.c.exporter())
        q = c.societe["coques"][n["coque"]]
        traces = deepcopy(q.get("traces", {}))
        connue = q.get("connue")
        from chantier import quarts as Q
        t = H.instant(c)
        Q.avancer_secondes(c, 1)
        self.assertEqual(H.instant(c), t + 1)
        self.assertNotIn(f["id"], RS.projectiles(c))
        self.assertNotEqual(q.get("traces", {}), traces)
        self.assertEqual(q.get("connue"), connue)
        apres = deepcopy(q)
        RS.resoudre_contacts(c)
        self.assertEqual(apres, q, "aucun second impact")

    def test_passage_sur_piste_perimee_ne_touche_pas_la_coque(self):
        j, b, n = self.partie()
        f = self.salve(b, n["id"], manque=True)
        self.quitter(j, b)
        c = j.c
        q = c.societe["coques"][n["coque"]]
        avant = deepcopy(q.get("traces", {}))
        t = H.instant(c)
        self.assertIsNone(j.avancer_secondes(1)["refus"])
        self.assertIn(f["id"], RS.projectiles(c))
        self.assertNotIn("terminal", f)
        self.assertEqual(f["instant"], t + 1)
        self.assertEqual(q.get("traces", {}), avant)
        self.assertIsNone(j.avancer_secondes(1)["refus"])
        self.assertEqual(f["instant"], t + 2)

    def test_impact_sur_bord_sans_vue_tactique(self):
        j, b, n = self.partie()
        f = self.salve(b, "bord", ennemi=True)
        self.quitter(j, b)
        c = j.c
        avant = c.vaisseau.exporter()["tuiles"]
        t = H.instant(c)
        e = j.avancer_secondes(1)
        self.assertIsNone(e["refus"])
        self.assertEqual(H.instant(c), t + 1)
        self.assertNotIn(f["id"], RS.projectiles(c))
        self.assertNotEqual(c.vaisseau.exporter()["tuiles"], avant)
        self.assertTrue(any(x["type"] == "impact" and x["pause"] for x in e["evenements"]))

    def test_salve_enregistre_avec_ancienne_selection_continue_apres_reprise(self):
        j, b, n = self.partie()
        f = self.salve(b, n["id"], manque=True)
        selection = f["engagement"]
        self.assertIsNotNone(selection)
        # Import du seul registre, sans reconstruire le solveur historique.
        c = Carriere.importer(j.c.exporter())
        from chantier import quarts as Q
        reprise = RS.projectiles(c)[f["id"]]
        t = H.instant(c)
        Q.avancer_secondes(c, 2)
        self.assertEqual(H.instant(c), t + 2)
        self.assertEqual(reprise["instant"], t + 2)
        self.assertEqual(reprise["engagement"], selection)
        self.assertIs(RS.projectiles(c)[f["id"]], reprise)
        self.assertNotIn("terminal", reprise)

    def test_salve_avec_selection_peut_toucher_sans_solveur(self):
        j, b, n = self.partie()
        f = self.salve(b, n["id"])
        c = Carriere.importer(j.c.exporter())
        q = c.societe["coques"][n["coque"]]
        avant = deepcopy(q.get("traces", {}))
        from chantier import quarts as Q
        Q.avancer_secondes(c, 1)
        self.assertNotIn(f["id"], RS.projectiles(c))
        self.assertNotEqual(q.get("traces", {}), avant)

    def test_calendrier_ne_rejoue_pas_une_salve_deja_avancee(self):
        from chantier import quarts as Q, bord3d as B3, projectiles as P
        from unittest.mock import patch
        j, b, n = self.partie()
        c = j.c
        f = self.salve(b, n["id"], manque=True)
        s = b.salves.vue(f)
        t = H.instant(c)
        def physique(dt):
            B3.avancer(c, dt / 60)
            s.avancer()
        with patch.object(P, "avancer", wraps=P.avancer) as avance:
            Q.avancer_secondes(c, 1, physique=physique)
        avance.assert_not_called()
        self.assertEqual(H.instant(c), t + 1)
        self.assertEqual(f["instant"], t + 1)
        self.assertIs(RS.projectiles(c)[f["id"]], f)

    def test_meme_vol_avec_le_lecteur_et_apres_reprise_du_monde(self):
        from chantier import bord3d as B3, quarts as Q
        from unittest.mock import patch

        j, b, n = self.partie()
        c = j.c
        f = self.salve(b, n['id'], manque=True)
        s = b.salves.vue(f)
        s.regime = 'croisiere'
        s.reserve = s.bruler = .4
        s.nez = 0.
        f['v'] = list(f['piste']['v'])
        reprise = Carriere.importer(c.exporter(avec_activite=False))
        mesure = deepcopy(f['piste'])

        def physique(dt):
            B3.avancer(c, dt / 60)
            b._voler_salve(s)

        with patch.object(b, '_pour', side_effect=AssertionError('aucune visée du solveur')):
            Q.avancer_secondes(c, 1, physique=physique)
            Q.avancer_secondes(c, 1, physique=physique)
        Q.avancer_secondes(reprise, 2, pas=20)
        self.assertEqual(H.instant(c), H.instant(reprise))
        self.assertEqual(f['piste'], mesure)
        self.assertLess(s.reserve, .4)
        self.assertEqual(RS.projectiles(reprise)[f['id']], json.loads(json.dumps(f)))

    def test_salve_froide_relevee_par_le_defenseur_seulement(self):
        from chantier import bord3d as B3, quarts as Q, pistes_spatiales as PS
        from chantier import interceptions as IN, projectiles as P, tirs_directs as TD
        from societe import coques as CQ
        from unittest.mock import patch

        j, b, n = self.partie()
        c, ident = j.c, n["id"]
        defenseur = b.adversaires[0]
        coque = TD.coque(c, ident)
        coque["metier"] = "patrouille"
        coque["axes"][list(CQ.AXES).index("militarisation")] = 100
        coque.pop("forme_physique", None)
        TD.materialiser(c, ident)
        stock = IN.disponible(c, ident)
        self.assertGreater(stock, 0)
        debut = H.instant(c)
        p, v = RS.etat_cible(c, ident, debut)

        def placer(distance):
            f = self.salve(b, ident, manque=True)
            f.update(p=list(add(p, mul(b.ancrage.repere.ey, distance))), v=list(v))
            s = b.salves.vue(f)
            s.limite = debut + 120
            return s

        proche = placer(2_200_000)
        loin = placer(20_000_000)
        neutralisee = placer(2_200_000)
        neutralisee.vivants.clear()
        neutralisee.faux = 0
        # L'ancien drapeau mondial ne prouve ni qui a observé ni quand.
        loin.reperee = True
        sans_lecteur = Carriere.importer(c.exporter(avec_activite=False))

        def physique(dt):
            B3.avancer(c, dt / 60)
            b._voler_salve(proche)
            b._voler_salve(loin)
            b._voler_salve(neutralisee)

        with patch.object(P, "tirage", return_value=0) as acquisition:
            for _ in range(29):
                Q.avancer_secondes(c, 1, physique=physique)
            acquisition.assert_not_called()
            Q.avancer_secondes(c, 1, physique=physique)
            premiere = PS.lire(c, ident, proche.id)
            self.assertEqual(premiere["instant"], debut + 30)
            self.assertEqual(premiere["mesures"], 1)
            self.assertIsNone(premiere["v"])
            self.assertNotEqual(premiere["p"], proche.fiche["p"])
            self.assertIsNone(PS.lire(c, ident, loin.id))
            self.assertIsNone(PS.lire(c, ident, neutralisee.id))
            self.assertIsNone(PS.lire(c, "bord", proche.id))
            sorties = {x["id"]: x for x in b.tableau()["salves"]}
            self.assertFalse(sorties[proche.id]["reperee"])
            self.assertFalse(sorties[loin.id]["reperee"])
            with b._sur(defenseur):
                self.assertEqual(b._salves_a_arreter(), [proche])
                b._se_defendre()
            self.assertEqual(IN.disponible(c, ident), stock)
            self.assertFalse(IN.en_vol(c, proche.id, ident))

            Q.avancer_secondes(sans_lecteur, 30, pas=20)
            recharge = Carriere.importer(json.loads(json.dumps(sans_lecteur.exporter(avec_activite=False))))
            self.assertEqual(PS.lire(recharge, ident, proche.id), premiere)
            Q.avancer_secondes(recharge, 30, pas=20)
            Q.avancer_secondes(c, 30, pas=1, physique=physique)

        seconde = PS.lire(c, ident, proche.id)
        self.assertEqual(seconde["instant"], debut + 60)
        self.assertEqual(seconde["mesures"], 2)
        self.assertEqual(seconde, PS.lire(recharge, ident, proche.id))
        self.assertEqual(json.loads(json.dumps(proche.fiche)), RS.projectiles(recharge)[proche.id])
        self.assertNotEqual(seconde["v"], proche.fiche["v"])
        with b._sur(defenseur):
            b._se_defendre()
        contres = IN.en_vol(c, proche.id, ident)
        self.assertTrue(contres)
        self.assertEqual(IN.disponible(c, ident), stock - len(contres))
        for f in contres:
            self.assertEqual(f["piste"], {k: seconde[k] for k in ("instant", "p", "v")})

    def test_meme_contact_et_effet_avec_ou_sans_lecteur(self):
        from chantier import bord3d as B3, quarts as Q

        j, b, n = self.partie()
        c = j.c
        f = self.salve(b, n['id'])
        s = b.salves.vue(f)
        reprise = Carriere.importer(c.exporter(avec_activite=False))
        coque = c.societe['coques'][n['coque']]
        avant = deepcopy(coque.get('traces', {}))

        def physique(dt):
            B3.avancer(c, dt / 60)
            b._voler_salve(s)

        Q.avancer_secondes(c, 1, physique=physique)
        Q.avancer_secondes(reprise, 1, pas=20)
        self.assertNotEqual(coque.get('traces', {}), avant)
        self.assertEqual(coque, reprise.societe['coques'][n['coque']])
        self.assertNotIn(f['id'], RS.projectiles(c))
        self.assertNotIn(f['id'], RS.projectiles(reprise))
        apres = deepcopy(coque)
        RS.resoudre_contacts(c)
        self.assertEqual(coque, apres)

    def test_vue_tactique_de_voyage_ne_change_pas_le_vol(self):
        j, b, n = self.partie()
        f = self.salve(b, n['id'], manque=True)
        self.quitter(j, b)
        r = Jeu(carriere=Carriere.importer(j.c.exporter()))
        t = H.instant(j.c)
        self.assertIsNone(j.agir({'type': 'alentours', 'ouvrir': True})['refus'])
        self.assertIsNone(r.agir({'type': 'alentours', 'ouvrir': False})['refus'])
        self.assertTrue(j.pres)
        self.assertFalse(r.pres)
        self.assertEqual(H.instant(j.c), t)
        self.assertEqual(RS.projectiles(r.c)[f['id']], json.loads(json.dumps(f)))
        self.assertIsNone(j.avancer_secondes(2)['refus'])
        self.assertIsNone(r.avancer_secondes(2)['refus'])
        self.assertEqual(H.instant(j.c), H.instant(r.c))
        self.assertEqual(RS.projectiles(r.c)[f['id']], json.loads(json.dumps(f)))

    def test_chercheur_realise_acquiert_apres_reprise_sans_solveur(self):
        from chantier import chercheurs as CH, quarts as Q
        from unittest.mock import patch

        j, b, n = self.partie()
        f = self.salve(b, n['id'], manque=True, munition='missile_chaleur')
        f['etat'].update(regime='croisiere', reserve=1., bruler=.4)
        f['v'] = list(f['piste']['v'])
        piste_initiale = deepcopy(f['piste'])
        c = Carriere.importer(j.c.exporter(avec_activite=False))
        with patch.object(CH.D, 'chance_impact', return_value=0):
            Q.avancer_secondes(c, 1)
        f = RS.projectiles(c)[f['id']]
        self.assertNotIn('echo_chercheur', f)
        self.assertEqual(f['piste'], piste_initiale)
        with patch.object(CH.D, 'chance_impact', return_value=1000) as chance:
            Q.avancer_secondes(c, 1)
            self.assertEqual(chance.call_args.args[0].details['chercheur'], 'thermique')
            self.assertEqual(f['piste'], piste_initiale)
            self.assertIsNone(f['echo_chercheur']['v'])
            r = Carriere.importer(c.exporter(avec_activite=False))
            Q.avancer_secondes(c, 1)
            Q.avancer_secondes(r, 1)
        self.assertNotIn('echo_chercheur', f)
        self.assertEqual(f['piste']['source'], CH.SOURCE)
        self.assertEqual(f['piste']['mesures'], 2)
        self.assertNotEqual(f['piste']['p'], piste_initiale['p'])
        self.assertEqual(RS.projectiles(r)[f['id']], f)

    def test_retrait_selection_ne_reinitialise_pas_minuterie(self):
        from chantier.salves import ATTENTE
        j, b, n = self.partie()
        c = j.c
        f = self.salve(b, n["id"], manque=True)
        s = b.salves.vue(f)
        s.limite = None
        t = H.instant(c)
        b.salves.liberer()
        self.assertIsNone(s.limite)
        self.quitter(j, b)
        self.assertIsNone(s.limite)
        self.assertIsNone(j.avancer_secondes(1)["refus"])
        self.assertEqual(s.limite, t + 1 + ATTENTE)
        self.assertIsNone(j.avancer_secondes(1)["refus"])
        self.assertEqual(s.limite, t + 1 + ATTENTE)


if __name__ == "__main__":
    unittest.main()
