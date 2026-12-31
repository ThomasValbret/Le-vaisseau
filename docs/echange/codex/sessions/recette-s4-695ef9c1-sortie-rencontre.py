import sys
import tempfile
from pathlib import Path

from chantier import horloge, leurres, quarts, registre_spatial, sante
from vaisseau import campagne
from vaisseau.jeu import Jeu


def rencontre():
    jeu = Jeu()
    assert jeu.agir({"type": "ligne", "ligne": "partir"})["refus"] is None
    jeu._lancer(lambda lire, ecrire: campagne.rencontrer(jeu.c, "chasseur", lire, ecrire))
    assert jeu.b is not None
    return jeu


def continuite_apres_defaite(jeu):
    assert jeu.b.fin == "perdu", jeu.b.fin
    assert not jeu.commandement_disponible
    assert not any(jeu.c._encore_la(nom) for nom in jeu.c.equipage)
    trace = f"Combat contre un {jeu.b.lui['nom']}"
    assert "indisponible" in jeu.agir({"type": "bataille", "action": "quitter"})["refus"]
    leurre = leurres.lancer(jeu.c, (0, 1, 0), {"niveau": "simple", "nombre": 1})
    debut = horloge.instant(jeu.c)
    position = tuple(leurre["p"])
    etat = jeu.avancer_secondes(1)
    assert etat["refus"] is None, etat["refus"]
    assert etat["mode"] == "bord"
    assert jeu.b is None and jeu.fil is None and jeu.a is None
    assert not any("s'amarre" in ligne for ligne in etat["console"])
    assert horloge.instant(jeu.c) == leurre["instant"] == debut + 1
    assert tuple(leurre["p"]) != position
    assert sum(trace in texte for _, texte in jeu.c.journal) == 1
    print(f"Restitution sans équipage {debut} → {debut + 1}, leurre {leurre['id']} toujours en vol, bilan unique.")

    with tempfile.TemporaryDirectory() as dossier:
        fichier = Path(dossier) / "vacance.json"
        assert jeu.agir({"type": "sauver", "fichier": str(fichier)})["refus"] is None
        reprises = [Jeu(fichier) for _ in range(4)]
        for reprise in reprises:
            assert reprise.b is None and not reprise.commandement_disponible
            assert horloge.instant(reprise.c) == debut + 1
        assert reprises[0].avancer_secondes(12)["refus"] is None
        for _ in range(12):
            assert reprises[1].avancer_secondes(1)["refus"] is None
        quarts.avancer_secondes(reprises[2].c, 12, pas=1)
        quarts.avancer_secondes(reprises[3].c, 12, pas=10)
        positions = []
        for reprise in reprises:
            fiche = registre_spatial.projectiles(reprise.c)[leurre["id"]]
            assert horloge.instant(reprise.c) == fiche["instant"] == debut + 13
            assert sum(trace in texte for _, texte in reprise.c.journal) == 1
            positions.append((fiche["p"], fiche["v"], fiche["delta_v_restant"]))
        assert positions.count(positions[0]) == len(positions), positions
        print("Après reprise, 1 × 12 s et 12 × 1 s par le contrôleur, puis pas demandés de 1 et 10 s aux quarts : date, position, vitesse et réserve du leurre identiques. Un seul bilan.")


def issue_naturelle():
    jeu = rencontre()
    etat = jeu.avancer_secondes(1)
    assert etat["refus"] is None
    for _ in range(150):
        if jeu.b.fin:
            break
        propositions = etat["bataille"]["propositions"]
        if jeu.commandement_disponible and propositions:
            etat = jeu.agir({"type": "bataille", "action": "valider", "id": propositions[0]["id"]})
        else:
            etat = jeu.avancer_secondes(120)
        assert etat["refus"] is None, etat["refus"]
    print(f"Issue naturelle : {jeu.b.fin}, date {horloge.instant(jeu.c)}, équipage {len(jeu.c.equipage)}, commandement disponible {jeu.commandement_disponible}.")
    continuite_apres_defaite(jeu)


def issue_preparee():
    jeu = rencontre()
    assert jeu.avancer_secondes(1)["refus"] is None
    for nom in (jeu.c.capitaine["nom"], *jeu.c.equipage):
        sante.declarer_deces(jeu.c, nom, "Défaite de la recette")
    jeu.b.fin = "perdu"
    jeu.etat()
    continuite_apres_defaite(jeu)


def scene_historique():
    jeu = rencontre()
    coque = campagne.face_a(jeu.c, "chasseur").get("coque")
    voyages = [n["id"] for n in jeu.c.societe["navires"] if n["coque"] == coque]
    print(f"Avant défaite : coque {coque}, voyages au registre {voyages}, ancrage tactique {getattr(jeu.b, 'ancrage', None)}.")
    jeu.b.fin = "perdu"
    avant = horloge.instant(jeu.c)
    premiere = jeu.avancer_secondes(1)
    seconde = jeu.avancer_secondes(3)
    amarrage_annonce = any("s'amarre" in ligne for ligne in premiere["console"])
    print(f"Après défaite avec équipage : mode {premiere['mode']}, amarrage annoncé {amarrage_annonce}, secondes écoulées {horloge.instant(jeu.c) - avant}, seconde demande {seconde['refus']!r}.")
    if amarrage_annonce and not voyages:
        print("Écart de causalité : amarrage annoncé sans voyage attesté pour la coque.")
    assert (not amarrage_annonce or voyages) and horloge.instant(jeu.c) == avant + 4, "La défaite ne suffit pas à attester un amarrage et une scène ne doit pas bloquer le temps."


if __name__ == "__main__":
    {"naturelle": issue_naturelle, "preparee": issue_preparee, "scene": scene_historique}[sys.argv[1]]()
