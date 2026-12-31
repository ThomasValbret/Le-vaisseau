"""Les politiques appartiennent au commandant et aux pupitres réels."""
from copy import deepcopy
import unittest
from unittest.mock import PropertyMock, patch

from chantier import decisions_pupitres as DP, horloge as H
from chantier.carriere import Carriere
from vaisseau.combat3d import Combat3D
from vaisseau.jeu import Jeu
from vaisseau.moteur import OrdreInvalide
from vaisseau.partie_hybride import PartieHybride
from tests import test_impacts_monde as IM


class DecisionsPupitres(unittest.TestCase):
    def partie(self):
        return IM.ImpactsMonde().partie()[:2]

    def test_politique_et_dates_sur_la_meme_autorite(self):
        j,b=self.partie();c=j.c
        b.confier('tir','capitaine')
        note=c.vie[DP.CLE]
        self.assertIs(b.modes,note['modes'])
        self.assertIs(b.force,note['force'])
        self.assertIs(b.reflexion,note['reflexion'])
        fin=H.instant(c)+40
        b.force['tir']=fin
        d=Carriere.importer(c.exporter(avec_activite=False))
        autre=Combat3D(PartieHybride(d),'chasseur')
        self.assertEqual(autre.modes['tir'],'capitaine')
        self.assertEqual(autre.force['tir'],fin)
        self.assertIs(autre.modes,d.vie[DP.CLE]['modes'])
        r=Jeu(carriere=Carriere.importer(c.exporter()))
        self.assertIs(r.b.modes,r.c.vie[DP.CLE]['modes'])
        self.assertEqual(r.b.force['tir'],fin)

    def test_succession_ne_transmet_pas_autorisations_non_executees(self):
        j,b=self.partie();c=j.c
        b.confier('tir','capitaine');b.force['tir']=H.instant(c)+40
        b.montures[0].update(emploi='attaque',choisie=True)
        ancien=deepcopy(c.vie[DP.CLE]);nom=next(iter(c.equipage))
        c.succeder(nom,'essai de succession')
        b._reprendre_decisions_pupitres()
        self.assertEqual(c.vie[DP.CLE]['capitaine'],c.capitaine['nom'])
        self.assertEqual(c.vie['archives_decisions_pupitres'][-1],ancien)
        self.assertTrue(all(m=='valider' for m in b.modes.values()))
        self.assertEqual(b.force,{})
        self.assertEqual(b.montures[0]['emploi'],'cesse')
        self.assertFalse(b.montures[0]['choisie'])

    def test_proposition_ne_vaut_pas_liaison_ou_presence(self):
        j,b=self.partie();c=j.c
        auteur, releve = list(c.equipage)[:2]
        ordre = {'monture': 0, 'emploi': 'attaque'}
        p = {'id': 999, 'pupitre': 'tir', 'qui': auteur, 'ordre': ordre, 't': H.instant(c)}
        with patch.object(type(b), 'postes', new_callable=PropertyMock, return_value={'tir': auteur}) as postes:
            p['references'] = b._references_proposition('tir', ordre)
            self.assertIsNotNone(p['references'])
            b.propositions.append(p)
            with patch.object(b, 'vide', return_value=True):
                with self.assertRaises(OrdreInvalide):
                    b.valider(999)
            with patch.object(b, 'vide', return_value=False), patch.object(b, '_qui', return_value=auteur):
                postes.return_value = {'tir': releve}
                with self.assertRaises(OrdreInvalide):
                    b.valider(999)
                postes.return_value = {'tir': auteur}
                with patch.object(b, '_liaison_commandement', side_effect=OrdreInvalide('isolé')):
                    with self.assertRaises(OrdreInvalide):
                        b.valider(999)
                    with self.assertRaises(OrdreInvalide):
                        b.refuser(999)
                self.assertIn(p, b.propositions)
                self.assertEqual(b.montures[0]['emploi'], 'cesse')
                with patch.object(b, '_liaison_commandement'):
                    b.valider(999)
        self.assertNotIn(p,b.propositions)
        self.assertEqual(b.montures[0]['emploi'], 'attaque')

    def test_migration_active_sans_fournisseur_conserve_les_dates(self):
        j,b=self.partie();c=j.c
        b.confier('tir','capitaine');b.force['tir']=H.instant(c)+40
        del c.vie[DP.CLE]
        r=Jeu(carriere=Carriere.importer(c.exporter()))
        self.assertEqual(r.b.modes['tir'],'capitaine')
        self.assertEqual(r.b.force['tir'],H.instant(r.c)+40)
        self.assertIs(r.b.force,r.c.vie[DP.CLE]['force'])

    def test_un_echo_reutilise_ne_redirige_pas_la_proposition(self):
        j, b = self.partie()
        auteur = next(iter(j.c.equipage))
        cible = b.vise
        ordre = {"viser": cible.id}
        with patch.object(type(b), "postes", new_callable=PropertyMock, return_value={"tir": auteur}):
            references = b._references_proposition("tir", ordre)
            self.assertIsNotNone(references)
            b.propositions.append({"id": 999, "pupitre": "tir", "qui": auteur, "ordre": ordre,
                                  "t": H.instant(j.c), "references": references})
            b.ancrage.acteurs[cible] = "autre-coque"
            with patch.object(b, "vide", return_value=False), patch.object(b, "_appliquer") as appliquer:
                with self.assertRaisesRegex(OrdreInvalide, "ne correspondent plus"):
                    b.valider(999)
                appliquer.assert_not_called()

    def test_une_releve_n_herite_pas_de_la_delegation(self):
        j, b = self.partie()
        a, releve = list(j.c.equipage)[:2]
        j.c.postes.update(armes=a, defense=releve)
        with patch.object(type(b), "postes", new_callable=PropertyMock, return_value={"tir": a}) as postes:
            with patch.object(b, "_liaison_commandement"):
                b.confier("tir", "officier")
            self.assertEqual(b.modes["tir"], "officier")
            postes.return_value = {"tir": releve}
            b._reprendre_decisions_pupitres()
            self.assertEqual(b.modes["tir"], "valider")
            self.assertNotIn("tir", j.c.vie[DP.CLE]["delegues"])
