"""Comparer deux arbres avec la même sauvegarde témoin. Voir la note S6 associée."""
from dataclasses import asdict
from hashlib import sha256
import json
from pathlib import Path
import sys

from chantier import amenagement, contenu, objets_bord, quarts
from objets.catalogue import OBJETS
from technologies.bord import COMPRISE
from technologies.catalogue import TECHNOS
from technologies.partie import Arbre
from vaisseau.jeu import Jeu


def empreinte(d):
    return sha256(json.dumps(d, default=sorted, sort_keys=True).encode()).hexdigest()


def releve():
    donnees = {k: {i: empreinte(asdict(o)) for i, o in v.items()}
               for k, v in (("technologies", TECHNOS), ("objets", OBJETS))}
    for graine in ("parole", "fusion", "sel", "2123"):
        a = Arbre(graine)
        donnees[graine] = {
            k: empreinte([asdict(t), a.requis[k], a.aides[k], a.heures[k], a.detours.get(k),
                          k in a.fermees, k in a.impasses])
            for k, t in a.technos.items()
        }
    return donnees


def historique(jeu):
    c = jeu.c
    valeurs = [jeu.etat()["instant"], c.bord.etats, c.stock, c.credits, c.vaisseau.amenagements,
               c.vaisseau.fiches_amenagements, objets_bord.etat(c)]
    return json.loads(json.dumps(valeurs))


def temoin(d):
    d.mkdir()
    jeu = Jeu(graine="parole")
    c = jeu.c
    c.credits, c.relations["ONU"], c.echelon = 100000, 100, contenu.CHANTIER
    for ident in ("tri_alliages", "matricage_froid"):
        c.bord._savoir(ident, COMPRISE, ["Maud"])
    amenagement.installer(c, "presse_reprise")
    fichier = d / "playtest.json"
    r = jeu.agir({"type": "sauver", "fichier": str(fichier)})
    assert r["refus"] is None, r["refus"]
    (d / "releve.json").write_text(json.dumps((releve(), historique(Jeu(fichier)))), encoding="utf-8")


def verifier(d):
    anciens, attendu = json.loads((d / "releve.json").read_text(encoding="utf-8"))
    nouveaux = releve()
    for groupe, valeurs in anciens.items():
        ecarts = [i for i in valeurs if nouveaux[groupe].get(i) != valeurs[i]]
        assert not ecarts, (groupe, ecarts)
        ajouts = set(nouveaux[groupe]) - set(valeurs)
        attendus = {"benne_chutes", "ratelier_reprise"} if groupe == "objets" else {"conditionnement_reprise"}
        assert ajouts == attendus, (groupe, ajouts)
        print(groupe, len(valeurs), "entrées conservées, ajouts", sorted(ajouts))
    jeu = Jeu(d / "playtest.json")
    c = jeu.c
    assert historique(jeu) == attendu
    assert "conditionnement_reprise" not in c.bord.etats
    c.bord._savoir("conditionnement_reprise", COMPRISE, ["Maud"])
    plan = quarts.Plan(c)
    occupees = {tuple(p["case"]) for p in objets_bord.etat(c)["piles"]}
    cases = [k for k in plan.libres if k in plan.air and k not in occupees][:2]
    for type_, k in zip(("ratelier_reprise", "benne_chutes"), cases):
        ligne = "poser " + type_ + " " + ",".join(map(str, k)) + " acier"
        r = jeu.agir({"type": "ligne", "ligne": ligne})
        assert r["refus"] is None, r["refus"]
        print(ligne)
    assert len(c.travaux) == 2
    c.passer(2)
    cible = d / "arrimage.json"
    r = jeu.agir({"type": "sauver", "fichier": str(cible)})
    assert r["refus"] is None, r["refus"]
    suite = Jeu(cible).c
    assert [objets_bord.libre(suite, k, "chutes_triees") for k in cases] == [32, 400]
    assert suite.vaisseau.fiches_amenagements == c.vaisseau.fiches_amenagements
    print("Reprise, pose et seconde sauvegarde vérifiées.")


if __name__ == "__main__":
    if not __debug__ or len(sys.argv) != 3 or sys.argv[1] not in ("temoin", "verifier"):
        raise SystemExit("python -B - temoin|verifier dossier < pilote.py (sans -O)")
    {"temoin": temoin, "verifier": verifier}[sys.argv[1]](Path(sys.argv[2]).resolve())
