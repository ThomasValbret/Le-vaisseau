"""Deux adresses de bord différentes pour le même nom civil, y compris à terre."""
from copy import deepcopy
from chantier import passes, personnel
from chantier.carriere import Carriere
import json

c = Carriere("parole")
a = "Maud"
fiche = deepcopy(c.equipage[a])
original = fiche["personne_id"]
cle = passes.histoires(c, a)[0]
assert passes.connaitre(c, a, cle, prive=True)
connues = passes.connues(c, a)
assert connues
origine = deepcopy(c.vie["passes"]["gens"][a])
personnel.former(c, "secourisme", "place", a)
assert a not in c.equipage and a in c.perso["absents"]
b = c.embaucher(a, fiche)
autre = c.equipage[b]["personne_id"]
assert c.equipage[b]["nom_civil"] == a and b != a and autre != original
assert not passes.connues(c,b)
assert c.vie["passes"]["gens"][a] == origine
passé_b = passes.histoires(c,b)
assert passé_b
def reprise(c):
    return Carriere.importer(json.loads(json.dumps(c.exporter())))
r = reprise(c)
assert a not in r.equipage and not passes.connues(r,b)
personnel.rappeler(r,a)
assert r.equipage[a]["personne_id"] == original and r.equipage[b]["personne_id"] == autre
assert passes.connues(r,a) == connues and not passes.connues(r,b)
assert passes.histoires(r,b) == passé_b and r.vie["passes"]["gens"][a] == origine
assert passes.connaitre(r,b,passé_b[0],prive=True)
assert passes.connues(r,a) == connues
recue = passes.connues(r,b)
assert recue
avant = {f["personne_id"]: (passes.histoires(r,n),passes.connues(r,n)) for n,f in r.equipage.items() if n in (a,b)}
u = reprise(r)
assert avant == {f["personne_id"]: (passes.histoires(u,n),passes.connues(u,n)) for n,f in u.equipage.items() if n in (a,b)}
print("Adresses",a,b,"identités",original,autre,"deux reprises, connaissances distinctes, aucun transfert.")
