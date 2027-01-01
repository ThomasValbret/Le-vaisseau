"""Préparer par commandes web la première escale et son offre, sur une carrière neuve."""
import json
import re
import signal
import subprocess
import sys
import tempfile
from pathlib import Path
from urllib.request import Request, urlopen

dossier = Path(tempfile.mkdtemp(prefix="s7-lune-"))
print("Dossier", dossier)
p = subprocess.Popen([sys.executable, "-u", "-m", "vaisseau", "--client", "web",
                      "--sans-navigateur", "--port", "0"], stdout=subprocess.PIPE, text=True)
try:
    adresse = re.search(r"http://127\.0\.0\.1:\d+/", p.stdout.readline()).group()
    def agir(type_, **options):
        if type_ == "temps":
            options["ticket_temps"] = agir("controle_temps", faire="prendre")["ticket_temps"]
        demande = {"type": type_, "fenetre":"recette-s7", **options}
        req = Request(adresse+"commande", json.dumps(demande).encode(), {"Content-Type":"application/json"})
        with urlopen(req, timeout=360) as reponse:
            e = json.load(reponse)
        assert not e["refus"], (demande, e["refus"])
        print({k:v for k,v in demande.items() if k != "ticket_temps"}, e["instant"], e["lieu"], e.get("mode"), bool(e.get("decision")))
        return e
    depart = dossier/"terre.json"
    e = agir("partie", faire="nouvelle", graine="parole", fichier=str(depart))
    assert e["port"]["attend"]["titre"] == "Première parole" and e["lieu"] == "Terre"
    assert not any((g.get("gestion") or {}).get("histoire") for g in e["gens"])
    agir("sauver")
    e = agir("ligne", ligne="partir")
    assert e["mission"]["titre"] == "Première parole"
    for pas in range(45):
        if e.get("decision"):
            choix = next(o for o in e["decision"]["choix"] if not o["obstacle"] and not o["combat"])
            print(choix["texte"])
            e = agir("ligne", ligne=str(choix["n"]))
        elif e.get("port") and not e.get("mission"):
            break
        else:
            e = agir("temps", n=1440)
            a = e["avance"]
            assert a["demandees"] == a["jouees"] + a["restantes"] and (a["jouees"] or e.get("decision"))
    assert e["lieu"] == "Lune" and e.get("mission") is None
    offres = e["port"]["missions"]
    print(len(offres), "offres", sum(not o["manque"] for o in offres), "sans obstacle", [o["titre"] for o in offres])
    lunar = dossier/"offre.json"
    agir("sauver", fichier=str(lunar))
    assert any(o["titre"] == "Actes d'état civil" and not o["manque"] for o in offres)
    (dossier/"vue-offre.json").write_text(json.dumps({k:e[k] for k in ("instant","lieu","capitaine","jour","credits","port","passerelle")}))
    print("Escales prêtes", depart, lunar)
finally:
    if p.poll() is None:
        p.send_signal(signal.SIGINT)
    p.wait(timeout=45)
