"""Observateur de recette local. Ne remplace ni la carrière ni le serveur."""
import json
import runpy
import time
from pathlib import Path

from chantier import horloge as H
from vaisseau.jeu import Jeu


agir = Jeu.agir
chemin = Path("traitements.jsonl")
if chemin.exists():
    raise FileExistsError("Prévoir un répertoire vierge pour cette recette.")


def observer(self, demande):
    avant = H.instant(self.c) if self.c else None
    debut = time.perf_counter_ns()
    etat = agir(self, demande)
    fin = time.perf_counter_ns()
    publication = time.time_ns() // 1_000_000  # retour du contrôleur, avant sérialisation HTTP
    alerte = [e.get("type") for e in etat.get("evenements", []) if e.get("pause")]
    ligne = dict(type=demande.get("type"), action=demande.get("action"),
                 revision_vue=demande.get("revision"), avant=avant, apres=etat.get("instant"),
                 avance=etat.get("avance"), ms=(fin-debut)/1e6, retour_unix_ms=publication,
                 alerte=alerte, refus=bool(etat.get("refus")),
                 arrivee=(etat.get("organisation") or {}).get("arrivee"),
                 jours_plan=(etat.get("mission") or {}).get("duree"),
                 convocation=any("Compte rendu demandé" in t for t in etat.get("console", [])))
    with chemin.open("a", encoding="utf-8") as journal:
        print(json.dumps(ligne, ensure_ascii=False), file=journal)
    return etat


if __name__ == "__main__":
    Jeu.agir = observer
    runpy.run_module("vaisseau", run_name="__main__")
