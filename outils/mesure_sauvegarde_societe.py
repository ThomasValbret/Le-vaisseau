"""Coût et reprise de la société. Lancer depuis le dépôt avec python -m outils.mesure_sauvegarde_societe."""

import argparse
import gzip
import json
import os
import platform
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from time import process_time

from chantier import carriere
from tests.test_societe import mois


PAS = 120
REPRISE = 240
FIN = 480


def json_utf8(etat):
    return json.dumps(etat, ensure_ascii=False).encode("utf-8")


def avancer(c):
    debut = process_time()
    mois(c.monde, c.bord.monde, c.societe, PAS, c.lieu)
    return process_time() - debut


def mesurer(c, duree, cpu_mois):
    debut = process_time()
    sauvegarde = c.exporter()
    donnees = json_utf8(sauvegarde)
    cpu_export = process_time() - debut
    s = c.societe
    enjeux = s["enjeux"]
    return donnees, {
        "mois_ecoules": duree,
        "mois_mondial": c.monde["mois"],
        "sauvegarde_octets": len(donnees),
        "sauvegarde_gzip6_octets": len(gzip.compress(donnees, compresslevel=6, mtime=0)),
        "societe_ancienne_mesure_caracteres": len(json.dumps(s)),
        "societe_brute_octets": len(json_utf8(s)),
        "societe_enregistree_octets": len(json_utf8(sauvegarde["societe"])),
        "cpu_s_120_mois": round(cpu_mois, 6),
        "cpu_s_export_et_json": round(cpu_export, 6),
        "organismes": len(s["orgs"]),
        "faits": len(c.monde["faits"]),
        "receptions_sociales": sum(len(n["recues"]) for n in s["nouvelles"]),
        "echeances": len(enjeux["attendues"]),
        "occurrences_courantes": len(enjeux.get("occurrences", {})),
        "occurrences_historisees": len(enjeux.get("historique_occurrences", {})),
    }


def reprendre(dossier):
    donnees = (dossier / "sauvegarde.json").read_bytes()
    debut = process_time()
    c = carriere.Carriere.importer(json.loads(donnees))
    cpu_import = process_time() - debut
    dates = []
    for duree in range(REPRISE, FIN + 1, PAS):
        if duree != REPRISE:
            avancer(c)
        # Le scénario ne comporte ni calcul spatial actif ni pourparlers.
        # L'export technique permet donc de comparer l'état logique complet,
        # y compris le registre social décompacté, sans exclure de champ du scénario.
        actuel = c.exporter(avec_activite=False)
        attendu = json.loads((dossier / f"etat-{duree}.json").read_bytes())
        differences = sorted(k for k in actuel.keys() | attendu.keys()
                             if k not in actuel or k not in attendu or actuel[k] != attendu[k])
        if differences:
            raise RuntimeError(f"Reprise {c.graine}, mois {duree}, champs divergents {differences}")
        dates.append(duree)
    return {"cpu_s_json_et_import": round(cpu_import, 6), "etats_identiques_aux_mois": dates}


def campagne(graine, racine):
    c = carriere.Carriere(graine)
    mesures = []
    with TemporaryDirectory() as temporaire:
        dossier = Path(temporaire)
        for duree in range(PAS, FIN + 1, PAS):
            donnees, releve = mesurer(c, duree, avancer(c))
            mesures.append(releve)
            if duree == REPRISE:
                (dossier / "sauvegarde.json").write_bytes(donnees)
            if duree >= REPRISE:
                (dossier / f"etat-{duree}.json").write_bytes(json_utf8(c.exporter(avec_activite=False)))
        # Le second processus reçoit uniquement la sauvegarde et les points de
        # comparaison. Les fichiers d'état ne servent jamais à initialiser le moteur.
        sortie = subprocess.check_output(
            [sys.executable, str(Path(__file__).resolve()), "--reprendre", str(dossier)],
            env={**os.environ, "PYTHONPATH": str(racine)},
            text=True,
        )
    return {"graine": graine, "mesures": mesures, "reprise": json.loads(sortie)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reprendre", type=Path, help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.reprendre:
        print(json.dumps(reprendre(args.reprendre), ensure_ascii=False))
        return
    racine = Path(carriere.__file__).resolve().parents[1]
    reference = subprocess.check_output(
        ["git", "-C", str(racine), "show", "-s", "--format=%H %T", "HEAD"], text=True
    ).split()
    rapport = {
        "sha": reference[0],
        "arbre": reference[1],
        "python": platform.python_version(),
        "plateforme": platform.platform(),
        "campagnes": [campagne(graine, racine) for graine in ("x", "y")],
    }
    print(json.dumps(rapport, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
