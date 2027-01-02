"""S4 · Lecture des sauvegardes synthétiques des avisos. Aucune commande au monde."""
import json
import sys
from pathlib import Path
from chantier import aptitudes as AP, bord3d as B, climat, horloge as H, sante as SA
from vaisseau.jeu import Jeu

f = Path(sys.argv[1])
avant = f.read_bytes()
j = Jeu(f)
c = j.c
t = H.instant(c)
nom = c.capitaine["nom"]
p = SA.corps(c, nom)
sim = c.bord3d
case = sim.plan.gens[nom].case
case_quart = tuple(c.vie["quarts"]["gens"][nom]["case"])
lieu = climat._lieux(c).ou[case_quart]
met = SA._effets_contexte(p)
cap = SA.capacites(c,nom)
press, o2, co2 = sim.p(case), sim.o2(case), sim.co2(case)
ox = (o2-8000.)/8000.
carb = (B.CO2_MORTEL-co2)/(B.CO2_MORTEL-4000.)
assert nom not in sim.en_tenue and press >= B.P_MIN
assert B.case_volume(c, case_quart)==case
souffle = B._souffle(sim,case)
assert souffle == round(1000 * min(1.,max(0.,min(ox,carb)))) == p["apport_o2"]
cible = souffle * cap["respiration"] * cap["circulation"] * met["transport_o2"] * met["utilisation_o2"] / 1e6
froid = min(.8, max(0., 35.-p["temperature_centrale"])/8)
assert abs(met["conscience"] - (1.-froid)) < 1e-8
eveil = 1000*max(0,min(1,(p["o2_cellulaire"]-180)/620))
assert round(eveil * (1.-froid)) == cap["conscience"]
assert not j.commandement_disponible and not j.vue_medicale()
actifs = {k:sum(AP.facteur(c,n,k)>0 for n in c.vie["quarts"]["gens"] if n!=nom)
          for k in ("porter","soigner")}
assert not any(actifs.values())
print(json.dumps(dict(scenario=f.name,instant=t,pression=press,po2=o2,pco2=co2,limite_co2=B.CO2_MORTEL,
      facteur_ox=ox,facteur_co2=carb,apport=souffle,respiration=cap["respiration"],circulation=cap["circulation"],
      temperature_locale=climat.temperatures(c)[lieu],temperature_corps=p["temperature_centrale"],
      cible_cellulaire=cible,cellulaire=p["o2_cellulaire"],eveil=eveil,facteur_conscience=met["conscience"],
      conscience=cap["conscience"],aptitudes_restantes=actifs),ensure_ascii=False))
assert t==H.instant(c) and f.read_bytes()==avant
