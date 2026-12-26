"""Les rapports entre les gens du bord, et ce que les décisions du capitaine leur font.

Un lien va de -100 à 100. Le caractère, la foi et les idées disent où il tend ; les quarts partagés, les amours, les
promotions et les punitions le font bouger. Chaque décision a ses témoins : l'ami de celui que l'on punit, le rival de
celui que l'on promeut, celui dont vous venez de trahir le pays. Personne ne réagit comme le voisin.
"""
from . import contenu as C
from . import histoire as H
from . import personnes as PE
from . import vie as V

PROCHE, HOSTILE = 25, -20
MAITRE = 200        # écart de compétence qui fait un maître et un élève

NATURES = {"couple": "couple", "amis": "amis", "maitre": "maître et élève", "chef": "chef et équipier", "rivaux": "rivaux", "ennemis": "ennemis", "collegues": "collègues"}
# Ce que chacun pense d'un acte, avant de regarder qui il touche. (confiance pour tous, puis par trait)
ACTES = {
    "punir": (0, {"discipline": 15, "indiscipline": -20, "protecteur": -10, "craintif": -10}),
    "punir_a_tort": (-25, {"discipline": -10, "rancunier": -25, "protecteur": -20}),
    "laisser_faire": (-4, {"discipline": -20, "travailleur": -10, "indiscipline": 10, "paresseux": 5}),
    "promouvoir": (0, {"ambitieux": -15}),
    "renvoyer": (-15, {"loyal": -15, "protecteur": -20, "craintif": -20}),
    "renvoyer_motive": (0, {"discipline": 10, "indiscipline": -10, "protecteur": -10}),
    "poursuivre": (0, {"discipline": 10, "indiscipline": -15, "protecteur": -10}),
    "condamner": (5, {"discipline": 15, "loyal": 5, "indiscipline": -15, "protecteur": -10}),
    "voter": (5, {"discipline": 5, "protecteur": -10, "craintif": -10}),
    "executer": (-20, {"discipline": 10, "craintif": -40, "loyal": -10, "protecteur": -30}),
    "tyrannie": (-80, {"craintif": -40, "loyal": -30, "protecteur": -40, "rancunier": -30}),
    "abandonner": (-30, {"courageux": -25, "loyal": -25, "protecteur": -30}),
    "exploit": (15, {"courageux": 20, "craintif": -15, "ambitieux": 10}),
    "partager": (15, {"avare": 25, "genereux": 10}),
}
# Sens du geste pour celui qu'il touche : ses proches réagissent comme lui, ses ennemis à l'inverse.
CIBLE = {"punir": -60, "punir_a_tort": -140, "laisser_faire": 10, "promouvoir": 80, "renvoyer": -80, "abandonner": -100,
         "renvoyer_motive": -40, "poursuivre": -80, "condamner": -60, "voter": -40, "executer": -140, "tyrannie": -160}


def lien(c, a, b):
    return c.vie["liens"].get(V._cle(a, b), 0)


def nature(c, a, b):
    """Le nom de ce qui unit deux personnes du bord."""
    if any({a, b} == set(p) for p in (c.vie.get("besoins") or {}).get("couples", ())):
        return "couple"
    n, x, y = lien(c, a, b), c.equipage[a], c.equipage[b]
    if n <= HOSTILE * 2:
        return "ennemis"
    if n >= V.AMIS:
        return "maitre" if x["specialite"] == y["specialite"] and abs(x["competence"] - y["competence"]) >= MAITRE else "amis"
    if x["specialite"] == y["specialite"]:
        if n <= HOSTILE or "ambitieux" in PE.de(c, a)["traits"] and "ambitieux" in PE.de(c, b)["traits"]:
            return "rivaux"
        if {a, b} & {c.postes.get(V.CHEFS.get(x["specialite"], ""))}:
            return "chef"
    return "ennemis" if n <= HOSTILE else "collegues"


def equipe(c, chef, specialite):
    """De -1 à 1 : ce que l'équipe pense de celui qui la mène."""
    liens = [lien(c, chef, n) for n, f in c.equipage.items() if n != chef and f["specialite"] == specialite]
    return sum(liens) / len(liens) / 100 if liens else 0.0


def loyaute(c, nom):
    """Ce qui retient quelqu'un quand on lui propose de vous lâcher : la confiance, puis le caractère. De 0 à 1000."""
    f = PE.de(c, nom)
    return min(1000, max(0, f["confiance"] + PE.somme(f, "loyaute")))


def _bouger(c, nom, points):
    f = PE.de(c, nom)
    f["confiance"] = min(1000, max(0, f["confiance"] + PE.reproche(f, points)))


def reagir(c, acte, cible=None):
    """Tout le bord juge une décision. Rend {nom: confiance gagnée ou perdue}."""
    tous, par_trait = ACTES[acte]
    avant = {n: f["confiance"] for n, f in c.equipage.items()}
    if cible in c.equipage:
        _bouger(c, cible, CIBLE.get(acte, 0))
    for n in c.equipage:
        if n == cible:
            continue
        f = PE.de(c, n)
        points = tous + sum(x for t, x in par_trait.items() if t in f["traits"])
        if cible:
            points += round(CIBLE.get(acte, 0) * lien(c, n, cible) / 100)
        _bouger(c, n, points)
    if acte == "promouvoir" and cible in c.equipage:  # ceux qui attendaient la même place
        f = c.equipage[cible]
        for n, x in c.equipage.items():
            if n != cible and x["specialite"] == f["specialite"] and x["competence"] > f["competence"]:
                _bouger(c, n, -25)
                pousser(c, n, cible, -15)
    return {n: f["confiance"] - avant[n] for n, f in c.equipage.items() if f["confiance"] != avant[n]}


def pousser(c, a, b, points):
    """Fait bouger un lien sans en faire une affaire du bord."""
    k = V._cle(a, b)
    c.vie["liens"][k] = max(-100, min(100, c.vie["liens"].get(k, 0) + points))


def juger_choix(c, e):
    """Une décision en mission, vue par chacun : son pays, ses idées, son caractère. e : les effets du choix."""
    rel, dur = e.get("rel", {}), bool(e.get("choc") or e.get("combat") or e.get("assaut"))
    for n in c.equipage:
        f = PE.de(c, n)
        points = 2 * rel.get(H.origine(c.monde, n), 0)
        points += {"onusien": 2 * rel.get("ONU", 0), "autonomiste": 2 * rel.get("Ceinture", 0) + rel.get("Mars", 0), "pacifiste": -12 * dur, "militariste": 6 * dur,
                   "marchand": 5 * (e.get("butin", 0) > 0 or e.get("credits", 0) > 0), "libertaire": -rel.get("ONU", 0)}.get(f["idee"], 0)
        points += 6 * ("avare" in f["traits"]) * (e.get("butin", 0) > 0) - 8 * ("craintif" in f["traits"]) * dur + 5 * ("courageux" in f["traits"]) * dur
        points = max(-20, min(25, points // 2 if points < 0 else points))  # une seule décision ne retourne personne
        if points:
            _bouger(c, n, points)


def mois(c):
    """Les caractères finissent par se voir : deux personnes qui se croisent tendent vers ce qu'elles sont l'une pour l'autre."""
    for k, n in list(c.vie["liens"].items()):
        a, b = k.split("|")
        if a in c.equipage and b in c.equipage:
            but = max(-60, min(60, 2 * PE.entente(c, a, b)))
            c.vie["liens"][k] = max(-100, min(100, n + (but > n) * 2 - (but < n) * 2))
    for s, poste in V.CHEFS.items():  # un chef craint ou aimé
        chef = c.postes.get(poste)
        if not chef:
            continue
        f = PE.de(c, chef)
        delta = (f["charisme"] - 55) // 12 + PE.somme(f, "entente") // 8
        for n, x in c.equipage.items():
            if n != chef and x["specialite"] == s and delta:
                pousser(c, chef, n, max(-4, min(4, delta)))
