"""Parcourir une partie au terminal : python3 -m technologies [graine] [commande]

python3 -m technologies 7                 résumé de la partie
python3 -m technologies 7 fiche titane    une technologie : chemin, effets, installation, camps
python3 -m technologies 7 file crypto_quantique   ce qu'il faut étudier avant
python3 -m technologies 7 depart          ce qui existe en 2155, où c'est né, et ce qui reste à découvrir
python3 -m technologies 7 siecle          la chronique du monde de 2155 à 2255
python3 -m technologies page dossier      écrit la page pour parcourir l'arbre (index.html et donnees.js)
"""

import sys

from .bord import Bord
from .catalogue import DOMAINES, INSTALLATIONS, TECHNOS, libelle_effet
from .conditions import CONDITIONS, libelle
from .monde import LIEUX, Monde
from .partie import Arbre


def nom(t):
    return TECHNOS[t].nom


def depuis(origine):
    return "du Soleil" if origine == "le Soleil" else f"d'{origine}"


def resume(m, b):
    a, n = m.arbre, m.nefs[0]
    print(f"Partie {a.graine} : {len(TECHNOS)} technologies, {len(a.impasses)} impasses, {len(a.fermees)} fermées, {len(m.connues)} connues du monde en 2155.")
    print(f"Première nef : {nom(n['techno'])}, {n['vitesse']:.0%} de la lumière, partie en {n['depart']:.0f}, arrivée en {n['arrivee']:.0f}.")
    print("Branches ouvertes : " + ", ".join(DOMAINES[d] for d in DOMAINES if d in b.branches))
    print("À étudier :")
    for t in b.propositions():
        print(f"  {nom(t)} ({DOMAINES[TECHNOS[t].domaine]}, {b.heures(t)} h) [{t}]")


def fiche(m, b, id_):
    t, a = m.arbre.technos[id_], m.arbre
    print(f"{t.nom} — {DOMAINES[t.domaine]}, palier {t.palier}")
    print("  avant : " + (", ".join(map(nom, a.requis[id_])) or "rien"))
    if id_ in CONDITIONS:
        print("  pour la découvrir : " + libelle(id_))
    print("  ouvre : " + (", ".join(map(nom, a.suites[id_])) or "rien"))
    print(f"  à bord : {t.texte_vaisseau or 'rien'} " + ", ".join(libelle_effet(k, v) for k, v in t.vaisseau.items()))
    print(f"  dans le monde : {t.texte_monde or 'rien'}")
    print(f"  installation : {INSTALLATIONS[t.installation][0]}, {t.heures_installation()} h")
    for camp, avis in sorted(t.camps().items(), key=lambda x: -x[1]):
        print(f"  {camp} : {avis:+d}")


def file(m, b, id_):
    b.apercues.add(id_)
    for x in b.ajouter(id_):
        print(f"  {nom(x)} ({b.heures(x)} h)")


def depart(m, b):
    connues, a = m.arbre.connues_2155, m.arbre
    print(f"# Ce qui existe en 2155 (partie {a.graine})\n")
    print(f"{len(connues)} technologies sur {len(TECHNOS)} existent. Elles sont nées sur "
          + ", ".join(f"{p} ({sum(m.connues[t][1] == p for t in connues)})" for p in LIEUX) + ".\n")
    reste = [t for t in TECHNOS if t not in connues and t not in a.fermees and t not in a.impasses]
    print(f"{len(reste)} restent à découvrir, {len(a.impasses)} pistes sont des impasses et {len(a.fermees)} sont fermées dans cette partie.")
    for d, titre in DOMAINES.items():
        ici = sorted((t for t in TECHNOS if TECHNOS[t].domaine == d and not TECHNOS[t].generique), key=lambda t: TECHNOS[t].palier)
        print(f"\n## {titre}\n")
        print("Au départ : " + (", ".join(f"{nom(t)} ({m.connues[t][1]})" for t in ici if t in connues) or "rien") + ".\n")
        print("À découvrir, du plus proche au plus lointain : " + (", ".join(nom(t) for t in ici if t in reste) or "rien") + ".")


def siecle(m, b):
    for _ in range(1200):
        for genre, id_ in m.avancer():
            if TECHNOS[id_].palier >= 4 and not TECHNOS[id_].generique:
                print(f"{m.annee:.0f} {genre} : {nom(id_)}")
    for n in m.nefs:
        print(f"Nef à {n['vitesse']:.0%} : {depuis(n['origine'])} vers {n['but']}, {n['depart']:.0f}-{n['arrivee']:.0f}, {n['a_bord']} ans vécus à bord")


def principal(args):
    if args[:1] == ["page"]:
        from .page import ecrire
        return print(ecrire(args[1] if len(args) > 1 else "page_technologies"))
    graine, commande, *reste = (args + ["1", "resume"][len(args):])[:3] if args else ["1", "resume"]
    m = Monde(Arbre(graine))
    commandes = {"resume": resume, "fiche": fiche, "file": file, "depart": depart, "siecle": siecle}
    if commande not in commandes or commande in ("fiche", "file") and (not reste or reste[0] not in TECHNOS):
        sys.exit(__doc__)
    commandes[commande](m, Bord(m), *(reste if commande in ("fiche", "file") else ()))


if __name__ == "__main__":
    try:
        principal(sys.argv[1:])
    except ValueError as e:
        sys.exit(str(e))
