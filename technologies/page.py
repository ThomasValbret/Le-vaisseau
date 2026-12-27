"""Écrit la page pour parcourir l'arbre : index.html (copie de page.html) et donnees.js, à côté."""

from json import dumps
from pathlib import Path

from objets.catalogue import OBJETS, TYPES, de_techno

from .catalogue import DOMAINES, INSTALLATIONS, MONDE, TECHNOS, favorable, libelle_effet
from .conditions import libelle
from .monde import Monde
from .partie import REVELATIONS, Arbre

GRAINES = (1, 2, 3, 4, 5, 6)
CONNUE, DECOUVERTE, IGNOREE, IMPASSE, FERMEE = range(5)
EVENEMENTS = {
    "sortie": "une première sortie dans le vide", "message_douteux": "un message dont on doute", "chantier": "un passage au chantier", "ia_rencontree": "la rencontre d'une IA",
    "escale_mars": "une escale sur Mars", "escale_ceinture": "une escale dans la Ceinture", "personnalite": "une personnalité à transporter", "crise_politique": "une crise politique",
    "epave": "une épave à visiter", "attaque": "une attaque subie", "laboratoire": "la visite d'un laboratoire", "epidemie": "une épidémie", "amputation": "une blessure grave",
    "colons": "des colons à bord", "drone_croise": "un drone croisé en route", "piratage_subi": "un piratage subi", "contact_inconnu": "un vaisseau dont on ne sait pas le camp", "escorte_nef": "l'escorte de la première nef",
}


def _js(x):
    return dumps(x, ensure_ascii=False, separators=(",", ":"))


def _techno(t, domaines):
    effets = [[libelle_effet(k, v), int(favorable(k, v))] for k, v in t.vaisseau.items()]
    monde = [f"nefs à {v} % de la lumière" if k == "croisiere" else f"{MONDE[k]} {v:+d}" for k, v in t.monde.items()]
    objets = [[OBJETS[k].nom, TYPES[OBJETS[k].type][0], n] for n, ids in enumerate(de_techno(t.id)) for k in ids]
    camps = sorted(t.camps().items(), key=lambda x: -x[1])
    return [t.id, t.nom, domaines.index(t.domaine), t.palier, int(t.generique), t.texte_vaisseau, effets, t.texte_monde, monde,
            INSTALLATIONS[t.installation][0], t.heures_installation(), camps, list(t.exclut), objets, libelle(t.id)]


def _partie(graine, rang):
    a = Arbre(graine)
    m = Monde(a)
    reconnues = {}
    for _ in range(1200):
        for genre, id_ in m.avancer():
            if genre == "impasse":
                reconnues[id_] = int(m.annee)
    lignes = []
    for id_ in TECHNOS:
        annee, lieu = None, None
        if id_ in a.fermees:
            etat = FERMEE
        elif id_ in a.impasses:
            etat, annee = IMPASSE, reconnues.get(id_)
        elif id_ in a.connues_2155:
            etat, lieu = CONNUE, m.connues[id_][1]
        elif m.connue(id_):
            mois, lieu = m.connues[id_]
            etat, annee = DECOUVERTE, int(m.debut + mois / 12)
        else:
            etat = IGNOREE
        ampleur = next((v / TECHNOS[id_].vaisseau[k] for k, v in a.technos[id_].vaisseau.items()), 1)
        lignes.append(_js([[rang[x] for x in a.requis[id_]], a.heures[id_], etat, annee, lieu, ampleur]))
    revelations = {d: [rang[x] for x in cles] for d, cles in a.revelations.items()}
    tete = _js({"graine": a.graine, "filiere": TECHNOS[a.filiere].nom, "nefs": m.nefs, "revelations": revelations})
    return tete[:-1] + ',"t":[\n' + ",\n".join(lignes) + "\n]}"


def ecrire(dossier, graines=GRAINES):
    dossier = Path(dossier)
    dossier.mkdir(parents=True, exist_ok=True)
    domaines, rang = list(DOMAINES), {t: i for i, t in enumerate(TECHNOS)}
    faits = {b: EVENEMENTS[fait] for b, (_, fait) in REVELATIONS.items()}
    (dossier / "donnees.js").write_text(
        "// Écrit par python3 -m technologies page. Ne pas modifier à la main.\n"
        f"const DOMAINES = {_js([[d, n, faits.get(d)] for d, n in DOMAINES.items()])};\n"
        "const TECHNOS = [\n" + ",\n".join(_js(_techno(t, domaines)) for t in TECHNOS.values()) + "\n];\n"
        "const PARTIES = [\n" + ",\n".join(_partie(g, rang) for g in graines) + "\n];\n", encoding="utf-8")
    (dossier / "index.html").write_text((Path(__file__).parent / "page.html").read_text(encoding="utf-8"), encoding="utf-8")
    return dossier / "index.html"
