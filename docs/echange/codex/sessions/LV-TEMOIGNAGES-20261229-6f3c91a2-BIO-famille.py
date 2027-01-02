"""Contrôle à jouer sur la composition S3 + S4 depuis sa racine."""
from copy import deepcopy
from chantier import parcours_familiaux as PF, personnalites as PN, temoignages as TEM
from chantier import dossiers, enfance, familles, horloge, interface, passes, personnes as PE, quarts, sante
from tests.test_parcours_familiaux import ParcoursFamiliaux, reprendre

ParcoursFamiliaux.setUpClass()
essai = ParcoursFamiliaux()
essai.setUp()
c = essai.c
f = c.equipage["Tomas"]
avant = deepcopy(f[PN.CLE])
essai.naissance()
assert avant == f[PN.CLE]
essai.visite("Tomas")
acte = PF.parcours(c, essai.pere)[-1]
apres = deepcopy(f[PN.CLE])
assert avant["valeurs"] != apres["valeurs"]
s = apres["influences"][-1]
assert s["source"]["reference"] == acte["reference"]
assert s["date"] == acte["date"] and s["source"]["role"] == "aidant"
assert s["source"]["observation"] == acte["observation"]
assert s["source"]["enfant"] == essai.enfant
assert not TEM.vue_connaissances(c) and not TEM.documents_prives(c, "confidences")
assert not s["lecture"] and s["texte"] not in str(c.dossier("Tomas"))
essai.c = c = reprendre(c)
essai.e = familles.enfants(c)[essai.nom]
for minutes in [1, 2]:
    c.vie["quarts"]["minute"] += minutes
    essai.visite("Tomas")
    assert c.equipage["Tomas"][PN.CLE] == apres
print(s["source"]["reference"], s["date"], s["effets"], "stable après 2 contacts")
c.jour += 8 * 366
sante.corps(c, essai.nom).update(age_biologique=8, maturation=enfance.maturation(8))
essai.e["activite"] = "etude"
essai.visite("Tomas", 15)
assert essai.e["etude_reelle"] == 15
assert PF.parcours(c, essai.pere)[-1]["type"] == "etude"
c.jour += 11 * 366
sante.corps(c, essai.nom).update(age_biologique=19, maturation={})
essai.e["candidature"] = "machines"
familles.engager(c, essai.nom)
assert not passes.histoires(c, essai.nom)
assert not dossiers.promotion(c, essai.nom, c.equipage[essai.nom])
assert "Naissance à bord." in interface.ecran_dossier(c, essai.nom)
c.succeder("Tomas", "relève")
r = reprendre(c)
assert r.capitaine[PN.CLE] == apres
assert TEM.vue_connaissances(r)[0]["statut"] == "vu"
assert not passes.histoires(r, essai.nom)
assert "Naissance à bord." in interface.ecran_dossier(r, essai.nom)
print("Engagement, dossier, relève, deuxième reprise OK")

# Dates et maturation avancées par la fixture S4, sans simuler 24 années.
for annees in (0, 5):
    r.jour += annees * 366
    sante.corps(r, essai.nom)["age_biologique"] = 19 + annees
    r = reprendre(r)
    fiche = r.equipage[essai.nom]
    assert fiche["personne_id"] == essai.enfant
    dossier = interface.ecran_dossier(r, essai.nom)
    assert "Naissance à bord." in dossier
    assert not dossiers.promotion(r, essai.nom, fiche)
    assert not any(titre in dossier for titre, _ in PE.FORMATION_G.values())
    print(essai.nom, 19 + annees, "ans, aucun titre de vol indu")
PE.entrainer(r, [essai.nom], "spatial")
if essai.nom not in r.vie["quarts"]["gens"]:
    PE.journee(r)
    assert fiche["entraine"]["reste"] == PE.JOURS_ENTRAINEMENT["spatial"]
avant = horloge.instant(r)
quarts.avancer_secondes(r, 1)
assert horloge.instant(r) == avant + 1 and essai.nom in r.vie["quarts"]["gens"]
print("Présence en quarts vérifiée avant le cours")
for _ in range(PE.JOURS_ENTRAINEMENT["spatial"]):
    r.jour += 1
    PE.journee(r)
r = reprendre(r)
assert "Vol spatial" in interface.ecran_dossier(r, essai.nom)
assert r.equipage[essai.nom]["service"]["formation_vol"]["personne_id"] == essai.enfant
print("Cours achevé et titre personnel conservé à la reprise")
