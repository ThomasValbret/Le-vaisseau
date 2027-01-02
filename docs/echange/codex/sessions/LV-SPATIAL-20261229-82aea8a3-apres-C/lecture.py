"""S2 • Raccord à la lecture S7. Exécuter à la racine du montage après C."""
from tests.test_lecture_pallas import rendez_vous, reprendre, bilan
from chantier import horloge as H, quarts as Q, detours as D, bord3d as B3

for reprise in (False, True):
    c = rendez_vous()
    debut, avant = H.instant(c), bilan(c)
    c.choisir(1)
    assert D.port_amarrage(c) is None and B3.au_port(c)
    Q.avancer_secondes(c, 7199, pas=10)
    if reprise:
        c = reprendre(c)
    assert H.instant(c) == debut + 7199 and bilan(c) == avant and D.port_amarrage(c) is None
    Q.avancer_secondes(c, 1)
    assert c.mission is None and D.port_amarrage(c) == "Lune"
    assert H.instant(c) == debut + 7200 and (c.credits, c.service) == (avant[0]+600, avant[1]+12)
    fin = bilan(c)
    if reprise:
        c = reprendre(c)
    assert D.port_amarrage(c) == "Lune" and H.instant(c) == debut + 7200
    print("reprise", reprise, "amarrage", H.instant(c)-debut, D.port_amarrage(c), c.service, c.credits)
    Q.avancer_secondes(c, 1)
    assert bilan(c) == fin and H.instant(c)==debut+7201 and D.port_amarrage(c)=="Lune"
