"""Contrats ciblés avant le départ. Aucun repositionnement et aucune avance au jour pendant le vol."""

import json
import os
import sys
import tempfile
import time
import traceback
from pathlib import Path

from vaisseau.jeu import Jeu

from issues import CV, cible, depot, etat

combat = "--reddition" in sys.argv
mode = "continu-arme" if combat else "continu"


def jouer(k):
    t0 = time.monotonic()
    a = int(k in CV.AUTRE and CV.CADRE[k] == "habitat")
    res = depot(mode) / (k + ".json")
    if res.exists():
        return
    r = {"pid": os.getpid(), "type": k, "alt": a, "cas": []}

    def publier():
        r["secondes"] = round(time.monotonic() - t0, 1)
        res.write_text(json.dumps(r, ensure_ascii=False, indent=1))

    with tempfile.TemporaryDirectory() as td:

        def sauvegarder(j):
            f = Path(td) / ("partie-" + str(len(list(Path(td).glob("*.json")))) + ".json")
            avant = etat(j.c, cl)
            assert not j.agir(dict(type="sauver", fichier=str(f)))["refus"]
            b = Jeu(f)
            assert etat(b.c, cl) == avant and b.c.journal == j.c.journal
            if b.c.mission != j.c.mission:
                initial = j.c.mission
                recu = b.c.mission
                assert recu == json.loads(json.dumps(initial)), [
                    k for k in initial if recu.get(k) != json.loads(json.dumps(initial[k]))
                ]
                r["conversion_JSON"] = sorted(k for k in initial if recu[k] != initial[k])
            return f

        def voler(j, e, notes):
            i = 0
            while j.c.mission and not e.get("decision"):
                assert not j.fil and not j.b and e["en_route"], "autre interaction"
                assert i < 18
                deb = e["instant"]
                e = j.agir(dict(type="temps", secondes=86400))
                assert not e["refus"], e["refus"]
                av = e["avance"]
                notes.append(av)
                print(k, deb, av, e["instant"], bool(e.get("decision")), flush=True)
                assert (
                    av["jouees"] > 0
                    and av["jouees"] + av["restantes"] == 86400
                    and av["jouees"] == e["instant"] - deb
                )
                i += 1
            return e

        def verifier(j, e, p):
            if j.c.mission:
                f = sauvegarder(j)
                assert e.get("decision")
                for i, (op, bloc) in enumerate(j.c.choix(), 1):
                    assert e["decision"]["choix"][i - 1]["texte"] == op["texte"]
                    x = dict(choix=p + [i], libelle=op["texte"], instant=e["instant"])
                    if combat and not op.get("combat"):
                        continue
                    if bloc or (op.get("combat") and not combat):
                        x.update(non_joue=bloc or op["combat"])
                    else:
                        try:
                            b = Jeu(f)
                            assert b.etat()["decision"] == e["decision"]
                            y = b.agir(dict(type="ligne", ligne=str(i)))
                            assert not y["refus"], y["refus"]
                            x.update(temps=[], apres=etat(b.c, cl))
                            if combat:
                                assert b.b and not b.b.fin
                                x.update(objectif=op["combat"], calcul=type(b.b).__name__)
                                print(k, i, x["calcul"], flush=True)
                                try:
                                    relecture = Jeu(sauvegarder(b))
                                    assert (
                                        relecture.b
                                        and not relecture.b.fin
                                        and relecture.etat()["instant"] == y["instant"]
                                    )
                                    b = relecture
                                    x.update(reprise_engagement=True)
                                except Exception:
                                    x.update(reprise_engagement=False, erreur_relecture=traceback.format_exc())
                                y = b.agir(dict(type="bataille", action="rendre"))
                                assert not y["refus"], y["refus"]
                                x.update(issue=b.b.fin if b.b else "calcul libéré")
                                if b.b:
                                    instant = y["instant"]
                                    y = b.agir(dict(type="temps", secondes=60))
                                    assert not y["refus"], y["refus"]
                                    x["temps"].append(y["avance"])
                                    assert (
                                        y["instant"] - instant
                                        == y["avance"]["jouees"]
                                        == 60 - y["avance"]["restantes"]
                                    )
                                print(k, i, x["issue"], bool(b.b), bool(b.fil), y["instant"], flush=True)
                            y = voler(b, y, x["temps"])
                            if b.c.mission:
                                verifier(b, y, p + [i])
                                x.update(suite=True)
                            else:
                                assert b.c.lieu == m["vers"] and b.c.courriers == 1 and not b.c.choisie
                                assert sum(t == "Choix : " + op["texte"] + "." for _, t in b.c.journal) == 1
                                arrivee = [s for _, s in b.c.journal if s.startswith("Arrivée :")]
                                assert len(arrivee) == 1
                                x.update(fin=etat(b.c, cl), instant_final=y["instant"], arrivee=arrivee)
                                sauvegarder(b)
                                x.update(relu=True)
                        except Exception:
                            x["erreur"] = traceback.format_exc()
                    print(k, x["choix"], x.get("relu"), x.get("non_joue"), x.get("erreur", "")[-180:], flush=True)
                    r["cas"].append(x)
                    publier()

        try:
            c = cible(k, a, r)
            m = c.choisie
            cl = m["client"]
            j = Jeu(carriere=c)
            r.update(
                graine=c.graine,
                modele=c.modele,
                titre=m["titre"],
                vers=m["vers"],
                debut=etat(c, cl),
                attendu=c.trajet(m),
                temps=[],
            )
            assert "quarts" in c.vie
            e = j.agir(dict(type="ligne", ligne="partir"))
            assert not e["refus"] and j.c.mission and j.c.mission["contenu"]["type"] == k, (
                e["refus"] or e["console"][-1]
            )
            print(k, r["attendu"], e["instant"], flush=True)
            j = Jeu(sauvegarder(j))
            e = voler(j, j.etat(), r["temps"])
            assert j.c.mission
            verifier(j, e, [])
        except Exception:
            r["erreur"] = traceback.format_exc()
            print(k, r["erreur"][-360:], flush=True)
        publier()


if __name__ == "__main__":
    depot(mode).mkdir(exist_ok=True)
    for k in sys.argv[1:]:
        if k != "--reddition":
            jouer(k)
