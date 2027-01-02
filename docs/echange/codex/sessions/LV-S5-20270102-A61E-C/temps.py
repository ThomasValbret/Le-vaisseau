"""Après le parcours Web uniquement, sur son serveur dédié, sans sauvegarde."""
from concurrent.futures import ThreadPoolExecutor
import json
import sys
from urllib.request import Request, urlopen


def verifier(port):
    base = f"http://127.0.0.1:{port}"

    def demander(**action):
        req = Request(base + ("/commande" if action else "/etat"),
                      json.dumps(action).encode() if action else None,
                      {"Content-Type": "application/json", "Origin": base})
        with urlopen(req, timeout=300) as r:
            return json.load(r)

    origine = demander()["instant"]
    a, b = [demander(type="controle_temps", faire="prendre", fenetre=k)
            for k in ("pont", "cabine")]
    assert a["instant"] == b["instant"] == origine
    assert a["ticket_temps"] and b["ticket_temps"] and a["ticket_temps"] != b["ticket_temps"]

    def avancer(nom, droits):
        return demander(type="temps", secondes=1, fenetre=nom,
                        ticket_temps=droits["ticket_temps"])

    refuse = avancer("pont", a)
    assert refuse["instant"] == origine
    assert refuse["avance"] == dict(demandees=1, jouees=0, restantes=1)
    with ThreadPoolExecutor(max_workers=2) as pool:
        copies = [pool.submit(avancer, "cabine", b) for _ in range(2)]
        resultats = [copie.result() for copie in copies]
    assert sorted((r["avance"]["demandees"], r["avance"]["jouees"], r["avance"]["restantes"])
                  for r in resultats) == [(1, 0, 1), (1, 1, 0)]
    fin = demander()["instant"]
    assert fin == origine + 1
    print(origine, refuse["avance"], [r["avance"] for r in resultats], fin)


if __name__ == "__main__":
    verifier(int(sys.argv[1]))
