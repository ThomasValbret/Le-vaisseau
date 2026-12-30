"""La défense est du matériel dans le même registre et la même date que sa cible."""
from copy import deepcopy
import json
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from chantier import horloge as H, registre_spatial as RS, interceptions as IN
from chantier.mobile import Mobile
from chantier.salves import Salve
from chantier.spatial3d import add, sub, norme, mul
from vaisseau.projectiles_registre import SalvesRegistre


def monde():
    vol = SimpleNamespace(position=(1_000., 0., 0.), vitesse=(0., 0., 0.))
    v = SimpleNamespace(tuiles=lambda: [], effets={}, echeances_armes={})
    return SimpleNamespace(graine="contres-monde", jour=1, mission={}, societe={}, vaisseau=v,
                           bord3d=SimpleNamespace(vol=vol),
                           vie={"quarts": {"minute": 0}, "solaire": {"vol_solaire": True},
                                "munitions": {"antimissiles": 12}})


def temps(c, secondes, physique=None):
    def minute(n):
        q = c.vie["quarts"]
        jours, q["minute"] = divmod(q["minute"] + n, 1440)
        c.jour += jours
        return []
    def vol(dt):
        c.bord3d.vol.position, c.bord3d.vol.vitesse = RS.pas(c.bord3d.vol.position, c.bord3d.vol.vitesse, (0,0,0), dt)
    H.avancer(c, secondes, physique or vol, minute, lambda: 60)


def salve(c, position=(2_000.,0.,0.), vitesse=(-2_000.,0.,0.)):
    b = SimpleNamespace(carriere=SimpleNamespace(c=c), bord=object(), batiments=[], ancrage=SimpleNamespace(acteurs={}))
    r = RS.Repere((0,0,0), (1,0,0), (0,1,0))
    sel = SalvesRegistre(b, r)
    s = sel.inscrire(Salve("scenario", "nous", Mobile(0,0,0,0), {"penetrant": 1}, "froid", 500, 1), Mobile(0,0,0,0))
    s.fiche.update(p=list(position), v=list(vitesse))
    return s


def tirer(c, s, **kw):
    p = {k: deepcopy(s.fiche[k]) for k in ("p", "v", "instant")}
    return IN.lancer(c, "bord", s.id, p, kw.pop("nombre", 1), kw.pop("efficacite", 1000), kw.pop("discrimination", 1000), **kw)


class Intercepteurs(unittest.TestCase):
    def test_lancement_physique_fiche_realisee_et_consommation(self):
        c = monde(); c.bord3d.vol.vitesse = (15., 30., -4.)
        s = salve(c); t = H.instant(c)
        f, g = tirer(c, s, nombre=2)
        self.assertNotEqual(f["id"], g["id"])
        self.assertIs(RS.projectiles(c)[f["id"]], f)
        self.assertEqual(tuple(f["p"]), c.bord3d.vol.position)
        self.assertEqual(tuple(f["v"]), c.bord3d.vol.vitesse)
        self.assertEqual(f["instant"], t)
        self.assertEqual(f["naissance"], t)
        self.assertGreater(f["delta_v_restant"], 0)
        self.assertEqual(f["delta_v_restant"], sum(x[0] for x in f["caracteristiques"]["etages"]))
        self.assertEqual(f["fin_veille"] - t, f["caracteristiques"]["autonomie"])
        self.assertEqual(c.vie["munitions"]["antimissiles"], 10)
        avant = deepcopy(c.societe)
        IN.position(c, f); IN.position(c, f)
        self.assertEqual(c.societe, avant)
        self.assertEqual(H.instant(c), t)
        json.dumps(c.societe)
        f["caracteristiques"]["charge"]["degats"] = 0
        self.assertGreater(g["caracteristiques"]["charge"]["degats"], 0)

    def test_validation_avant_naissance_et_debit(self):
        c = monde(); s = salve(c)
        avant = deepcopy((c.societe, c.vie))
        p = {"p":s.fiche["p"],"v":s.fiche["v"],"instant":1}
        with self.assertRaises(ValueError): IN.lancer(c,"bord",s.id,p,1,500,500)
        p["instant"] = 0
        with self.assertRaises(ValueError): IN.lancer(c,"introuvable",s.id,p,1,500,500)
        with self.assertRaises(ValueError): IN.lancer(c,"bord",s.id,p,0,500,500)
        with self.assertRaises(ValueError): IN.lancer(c,"bord",s.id,p,13,500,500)
        with self.assertRaises(ValueError): IN.lancer(c,"bord",s.id,p,True,500,500)
        self.assertEqual((c.societe, c.vie), avant)

    def test_contact_et_effet_unique_sur_la_vraie_salve(self):
        c = monde(); s = salve(c); f = tirer(c,s)[0]
        temps(c,1)
        self.assertEqual(f["instant"],1)
        self.assertEqual(f["etat"],"detruit")
        self.assertEqual(s.vivants,[])
        self.assertEqual(f["evenement"]["resultat"],"munition neutralisée")
        self.assertIs(RS.projectiles(c)[f["id"]],f, "le matériel n'est pas effacé")
        avant=deepcopy(f)
        IN.avancer(c,f,H.instant(c),(s.fiche["p"],s.fiche["v"]))
        temps(c,5)
        self.assertEqual(f,avant)
        self.assertEqual(s.vivants,[])

    def test_piste_perimee_ne_donne_pas_un_contact_fictif(self):
        c = monde(); s=salve(c); f=tirer(c,s)[0]
        s.fiche["p"][1] = 100.  # la vraie cible n'est plus sur la piste transmise
        temps(c,1)
        self.assertEqual(len(s.vivants),1)
        self.assertEqual(f["etat"],"actif")
        self.assertNotIn("evenement",f)
        self.assertEqual(f["piste"]["p"][1],0)
        self.assertNotIn("arrivee",f)  # aucun compte à rebours de succès

    def test_une_seule_depense_meme_si_deux_solveurs_appellent(self):
        c=monde();s=salve(c,(200_000.,0,0),(0,0,0));f=tirer(c,s)[0]
        debut=f["delta_v_restant"]
        def physique(dt):
            s.avancer()
            IN.avancer(c,f,H.instant_du_pas(c),(s.fiche["p"],s.fiche["v"]))
            avant=deepcopy(f)
            IN.avancer(c,f,H.instant_du_pas(c),(s.fiche["p"],s.fiche["v"]))
            self.assertEqual(f,avant)
        temps(c,1,physique)
        self.assertLess(f["delta_v_restant"],debut)
        self.assertGreaterEqual(f["delta_v_restant"],0)
        with self.assertRaises(ValueError): IN.avancer(c,f,2)
        self.assertEqual(c.vie["munitions"]["antimissiles"],11)

    def test_un_intervalle_ou_plusieurs_avec_sauvegarde(self):
        c=monde();s=salve(c,(200_000.,0,0),(0,0,0));f=tirer(c,s)[0]
        d=deepcopy(c); d.societe=json.loads(json.dumps(d.societe))
        temps(c,15)
        for _ in range(15): temps(d,1)
        self.assertEqual(f,RS.projectiles(d)[f["id"]])
        self.assertEqual(H.instant(c),H.instant(d))

    def test_autonomie_epuisee_ne_recree_ni_ne_supprime_objet(self):
        c=monde();s=salve(c,(200_000.,0,0),(0,0,0));f=tirer(c,s)[0]
        f["fin_veille"]=2  # exemplaire d'essai à batterie presque épuisée
        temps(c,2)
        self.assertEqual(f["etat"],"inerte")
        avant=deepcopy(f);p=IN.position(c,f)[0]
        temps(c,20)
        self.assertEqual(f,avant)
        self.assertGreater(norme(sub(IN.position(c,f)[0],p)),0)
        self.assertIs(RS.projectiles(c)[f["id"]],f)

    def test_cible_disparue_ne_donne_pas_la_connaissance_au_contre(self):
        c=monde();s=salve(c,(200_000.,0,0),(0,0,0));f=tirer(c,s)[0]
        piste=deepcopy(f["piste"])
        RS.retirer(c,s.fiche)
        temps(c,2)
        self.assertEqual(f["instant"],2)
        self.assertEqual(f["etat"],"actif")
        self.assertEqual(f["piste"],piste)
        self.assertIs(RS.projectiles(c)[f["id"]],f)

    def test_mesure_transmise_ne_modifie_pas_le_vol(self):
        c=monde();s=salve(c,(200_000.,0,0),(0,0,0));f=tirer(c,s)[0]
        physique = (f["p"][:],f["v"][:],f["delta_v_restant"],f["fin_veille"])
        IN.renseigner(c,f,{"p":[90,10,0],"v":[5,0,0],"instant":0})
        self.assertEqual(physique,(f["p"],f["v"],f["delta_v_restant"],f["fin_veille"]))
        with self.assertRaises(ValueError): IN.renseigner(c,f,{"p":[90,10,0],"v":[5,0,0],"instant":10})

    def test_rotation_antiparallele_est_bornee(self):
        from math import pi
        d, aligne = IN._orientation((1.,0,0),(-1.,0,0),pi/24)
        self.assertFalse(aligne)
        self.assertAlmostEqual(norme(d),1)
        self.assertGreater(d[0],.99)
        self.assertGreater(norme(sub(d,(1,0,0))),0)


class Raccords(unittest.TestCase):
    def test_magasins_de_deux_coques_ne_sont_pas_le_meme_stock(self):
        from random import Random
        from .test_impacts_monde import ImpactsMonde
        from .test_coques import coque
        from societe import navires as N
        from vaisseau import rencontres as RE
        helper=ImpactsMonde();j,b,n=helper.partie();c=j.c
        q=coque(c, militarisation=80, technique=80)
        voyage=N._lancer(c.societe, Random("contre-tiers"), "patrouille", q["proprio"], "Terre", "Mars", RS.date_mois(c), coque=q["id"])
        q["lieu"]=None
        c.societe["navires"].append(voyage)
        s=Salve("menace", "ennemi", b.nous, {"penetrant":1}, "froid",500,1)
        s.adv,s.but=b.adversaires[0],b.bord
        s=b._inscrire_salve(s,b.nous)
        p={k:deepcopy(s.fiche[k]) for k in ("p","v","instant")}
        personnel=deepcopy(c.vie.get("munitions"))
        total=RE.montrer(c,q["id"])["fiche"]["contre"]
        self.assertGreater(total,0)
        tirs=IN.lancer(c,voyage["id"],s.id,p,1,1000,1000)
        self.assertEqual(q["munitions"]["antimissiles"],total-1)
        self.assertEqual(RE.montrer(c,q["id"])["fiche"]["contre"],total-1)
        self.assertEqual(c.vie.get("munitions"),personnel)
        self.assertEqual(tirs[0]["proprietaire"],voyage["id"])
        self.assertEqual(len(IN.en_vol(c,s.id,voyage["id"])),1)
        self.assertEqual(len(IN.en_vol(c,s.id,"bord")),0)
        q["munitions"]["antimissiles"]=0
        avant=deepcopy(c.societe["projectiles"])
        with self.assertRaises(ValueError):IN.lancer(c,voyage["id"],s.id,p,1,1000,1000)
        self.assertEqual(c.societe["projectiles"],avant)
        self.assertEqual(RE.montrer(c,q["id"])["fiche"]["contre"],0)

    def test_reprise_dans_un_autre_processus_sans_recette(self):
        import subprocess
        import sys
        from .test_impacts_monde import ImpactsMonde
        helper=ImpactsMonde();j,b,n=helper.partie();c=j.c
        s=Salve("menace", "ennemi", b.nous, {"penetrant":1}, "froid",500,1)
        s.adv,s.but=b.adversaires[0],b.bord
        s=b._inscrire_salve(s,b.nous)
        s.fiche["p"]=list(add(c.bord3d.vol.position,mul(b.ancrage.repere.ex,200_000.)))
        p={k:deepcopy(s.fiche[k]) for k in ("p","v","instant")}
        f=IN.lancer(c,"bord",s.id,p,1,1000,1000)[0]
        helper.quitter(j,b)
        programme=r"""
import json,sys
from unittest.mock import patch
from chantier.carriere import Carriere
from chantier import quarts as Q, horloge as H, registre_spatial as RS, interceptions as IN
sauve,ident=json.load(sys.stdin)
c=Carriere.importer(sauve)
f=RS.projectiles(c)[ident]
initial=f['delta_v_restant']
fin=f['fin_veille']
t=H.instant(c)
with patch.object(IN,'realiser',side_effect=AssertionError('aucune fabrication après reprise')):
    Q.avancer_secondes(c,1)
assert H.instant(c)==t+1 and f['instant']==t+1
assert f['fin_veille']==fin and 0 <= f['delta_v_restant'] <= initial
assert f['caracteristiques']['pieces']
"""
        subprocess.run([sys.executable,"-c",programme],input=json.dumps([c.exporter(),f["id"]]),
                       text=True,capture_output=True,check=True)

    def test_defense_relit_la_reserve_deja_videe_par_le_monde(self):
        from .test_impacts_monde import ImpactsMonde
        j,b,n=ImpactsMonde().partie();c=j.c
        s=Salve("menace", "ennemi", b.nous, {"penetrant":1}, "froid",500,1)
        s.adv,s.but=b.adversaires[0],b.bord
        s=b._inscrire_salve(s,b.nous)
        s.fiche["p"]=list(add(c.bord3d.vol.position,mul(b.ancrage.repere.ex,200_000.)))
        b.rapprochee=0
        for x in b.batiments:x.f["rapprochee"]=0
        self.assertGreater(b.stocks["antimissiles"],0)
        c.vie.setdefault("munitions",{})["antimissiles"]=0
        avant=deepcopy(RS.projectiles(c))
        with patch.object(b,"vue",return_value=True):b._defendre()
        self.assertEqual(RS.projectiles(c),avant)
        self.assertEqual(b.stocks["antimissiles"],0)
        self.assertEqual(c.vie["munitions"]["antimissiles"],0)

    def test_defense_et_reprise_sans_bataille(self):
        from .test_impacts_monde import ImpactsMonde
        from chantier.carriere import Carriere
        from chantier import quarts as Q
        from vaisseau.contres_registre import ContresRegistre
        helper=ImpactsMonde();j,b,n=helper.partie();c=j.c
        self.assertIsInstance(b.contres,ContresRegistre)
        a=b.adversaires[0]
        s=Salve("menace", "ennemi", b.nous, {"penetrant":1}, "froid",500,1)
        s.adv,s.but=a,b.bord
        s=b._inscrire_salve(s,b.nous)
        s.fiche["p"]=list(add(c.bord3d.vol.position,mul(b.ancrage.repere.ex,200_000.)))
        s.fiche["v"]=list(c.bord3d.vol.vitesse)
        b.rapprochee=0
        for x in b.batiments: x.f["contre"]=0; x.f["rapprochee"]=0
        stock=b.stocks["antimissiles"]
        self.assertGreater(stock,0)
        with patch.object(b,"vue",return_value=True): b._defendre()
        tirs=list(b.contres)
        self.assertTrue(tirs)
        self.assertEqual(b.stocks["antimissiles"],stock-len(tirs))
        self.assertEqual(c.vie["munitions"]["antimissiles"],stock-len(tirs))
        self.assertEqual(b._contres_visant(s,b.nous),len(tirs))
        avec=deepcopy(c.societe["projectiles"])
        with patch.object(b,"vue",return_value=True): b._defendre()
        self.assertEqual(c.societe["projectiles"],avec,"pas de second lancement au même instant")
        helper.quitter(j,b)
        d=Carriere.importer(json.loads(json.dumps(c.exporter())))
        t=H.instant(d)
        Q.avancer_secondes(d,1)
        for f in tirs:
            g=RS.projectiles(d)[f["id"]]
            self.assertEqual(g["instant"],t+1)
            self.assertEqual(g["proprietaire"],"bord")
            self.assertEqual(g["cible"],s.id)
        self.assertEqual(d.vie["munitions"]["antimissiles"],stock-len(tirs))


if __name__ == "__main__": unittest.main()
