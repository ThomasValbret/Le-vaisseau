"""Comment pousse chaque moteur : d'un procédé physique et d'une masse installée sortent la puissance, le jet, le débit et la chaleur.

Rien ici ne connaît le vaisseau. Un moteur est décrit par ce qui le limite vraiment :
  chimique    l'énergie est dans le carburant : le jet part à sqrt(2 x rendement x énergie par kilo), et la paroi limite la poussée ;
  thermique   un cœur chauffe de l'hydrogène : le jet ne dépend que de la température, la poussée de la puissance que le cœur évacue ;
  électrique  le courant est limité : pousser plus fort veut dire jeter plus lentement, et chaque ion coûte son ionisation, même jeté lentement ;
  fusion      une puissance par tonne, dont une part sert à tenir le plasma : elle pèse lourd dans un petit moteur ;
  fragments   le cœur doit d'abord atteindre sa masse critique ; en dessous, il ne marche pas ;
  explosions  une suite de charges, une par seconde environ : l'énergie de la charge, la part que l'on en récupère, et ce que le plateau supporte ;
  lumière     poussée = puissance / vitesse de la lumière, doublée par un miroir.
Un « régime » est une façon de se servir du même moteur. Unités : tonnes, kN, km/s, MW, heures. MW = kN x km/s / 2.
Les études publiées servent à vérifier (tests/test_modeles_moteurs.py), et docs/moteurs.md dit ce qui n'est qu'une hypothèse.
"""
from dataclasses import dataclass, replace
from functools import lru_cache
from math import exp, inf, pi, sqrt

R = 8.314462          # J/mol/K
K = 1.380649e-23
EV = 1.602177e-19
UMA = 1.660539e-27
LUMIERE = 299792.458  # km/s
SANS_FIN = 100000     # heures


@dataclass(frozen=True)
class Regime:
    nom: str
    poussee: float               # kN
    ejection: float              # km/s ; 0 : rien n'est jeté
    duree: float = SANS_FIN      # heures à pleine poussée
    allumage: float = 5.0        # minutes
    carburant: str | None = None # None : celui de la pièce
    source: str = "moteur"       # « moteur » : il fait sa puissance ; « bord » : il la prend au réseau ; « dehors » : Soleil ou émetteur
    allumages: int | None = None # None : sans limite
    impulsions: dict | None = None  # {"kg", "secondes", "kt"} par explosion
    puissance: float = 0.0       # MW fournis par la source
    chaleur: float = 0.0         # MW qu'il faut rayonner ; un jet froid en emporte l'essentiel

    @property
    def jet(self):
        """MW dans le jet."""
        return self.poussee * self.ejection / 2 if self.ejection else 0.0

    @property
    def debit(self):
        """kg par seconde."""
        return self.poussee / self.ejection if self.ejection else 0.0


# --- L'hydrogène chaud ----------------------------------------------------------------------
def enthalpie(T, p=5e6, deuterium=False):
    """MJ par kilo d'hydrogène à T kelvins et p pascals : il vibre, se casse en atomes, puis perd ses électrons."""
    vibration = 5987.0 / T
    molecule = R * T * (3.5 + vibration / (exp(min(700, vibration)) - 1))
    kp = 10 ** (6.446 - 24165 / T) * 101325       # équilibre H2 = 2 H, calé à 3 000 et 5 000 K
    casse = sqrt(kp / (kp + 4 * p))
    x = 0.0
    saha = (2 * pi * 9.109e-31 * K * T / 6.626e-34 ** 2) ** 1.5 * exp(-min(700, 157900 / T))
    for _ in range(40):                            # équilibre H = proton + électron
        n = p / (K * T * (1 + x))
        rapport = saha / n
        x = (x + (-rapport + sqrt(rapport * rapport + 4 * rapport)) / 2) / 2
    mole = (1 - casse) * molecule + casse * (2 * 2.5 * R * T * (1 + x) + 432e3 + 2 * x * 1.312e6)
    return mole / (4.028e-3 if deuterium else 2.016e-3) / 1e6


def jet_thermique(T, rendement=0.88, **k):
    """km/s : la tuyère change en vitesse l'essentiel de l'enthalpie."""
    return sqrt(2 * rendement * enthalpie(T, **k))


def jet_chimique(energie, rendement):
    """km/s, pour une énergie en MJ par kilo de mélange."""
    return sqrt(2 * rendement * energie)


# --- La taille ------------------------------------------------------------------------------
def puissance_coeur(m, critique, par_tonne, blindage=0.0):
    """MW d'un cœur : il faut d'abord sa masse critique, puis le blindage croît avec sa surface, et le reste donne la puissance."""
    if m <= critique:
        return 0.0
    bas, haut = 0.0, (m - critique) * par_tonne
    for _ in range(60):
        p = (bas + haut) / 2
        bas, haut = (p, haut) if critique + p / par_tonne + blindage * p ** (2 / 3) < m else (bas, p)
    return bas


def part_utile(m, entretien):
    """Part de la puissance de fusion qui reste, une fois le plasma tenu. « entretien » : la masse où la moitié y passe."""
    return m / (m + entretien)


def _dire(v):
    return f"{v:g}".replace(".", ",")


# --- Les familles ---------------------------------------------------------------------------
def _chimique(m, energie, rendement, par_tonne, duree, allumage, dilution=0.0, **k):
    v = jet_chimique(energie / (1 + dilution), rendement)
    f = par_tonne * m
    return [Regime("plein feu", f, v, duree, allumage, puissance=f * v / 2 / rendement, **k)]


def _thermique(m, T, critique, par_tonne, blindage=0.2, rendement=0.88, duree=1.0, allumage=20.0, oxygene=False, electrique=0.0, **k):
    p, v = puissance_coeur(m, critique, par_tonne, blindage), jet_thermique(T, rendement, **k)
    base = Regime("cœur à plein feu", 2 * p / v, v, duree, allumage, puissance=p / rendement, chaleur=0.0)
    r = [base]
    if oxygene:
        # L'hydrogène chaud brûle dans la tuyère. Le cœur ne change pas de puissance : l'oxygène ajoute la sienne et de la masse.
        for o in (1, 3):
            brule = min(o / 8, 1.0) * 120          # MJ par kilo d'hydrogène : il en faut huit fois son poids en oxygène
            vo = sqrt(2 * rendement * 0.88 * (enthalpie(T, **k) + brule) / (1 + o))
            r.append(replace(base, nom=f"oxygène dans la tuyère, {o} pour 1", poussee=base.debit * (1 + o) * vo, ejection=vo, puissance=base.puissance + base.debit * brule))
    if electrique:
        # Le même cœur au ralenti fait du courant, et des arcs chauffent le même hydrogène bien au-delà de ce que le métal supporte.
        va = 15.0   # km/s, ce que donnent les arcs à hydrogène essayés au sol
        r.append(Regime("arcs électriques", 2 * electrique * m * 0.35 / va, va, SANS_FIN, 5, puissance=electrique * m / 0.25, chaleur=electrique * m * 3))
    return r


def rendement_ions(v, masse, cout, chaine):
    """Part du courant qui finit en vitesse. « cout » : eV dépensés pour faire un ion de « masse » uma, qu'on le jette vite ou lentement."""
    energie = 0.5 * masse * UMA * (v * 1000) ** 2 / EV
    return chaine * energie / (energie + cout)


def _electrique(m, courant, masse, cout, chaine, vitesses, ligne=0.87, seuil=0.0, duree=SANS_FIN, allumage=5.0, froid=0.0):
    """courant : MW par tonne. seuil : MW sous lesquels la moitié se perd à faire son propre champ. froid : tonnes d'aimants avant le premier kilo de poussée."""
    p = courant * m
    if m <= froid:
        return []
    chaine *= ligne * p / (p + seuil) * (1 - froid / m)
    r = []
    for v in vitesses:
        n = rendement_ions(v, masse, cout, chaine)
        r.append(Regime(f"jet à {_dire(v)} km/s", 2 * n * p / v, float(v), duree, allumage, source="bord", puissance=p, chaleur=p * (1 - n) * 0.4))
    return r


def _fusion(m, par_tonne, entretien, vitesses, duree=SANS_FIN, allumage=30.0, chaude=0.1, cadence=None):
    """Le plasma de fusion est trop rapide et trop maigre pour pousser : on y mêle de l'ergol. Plus on en met, plus on pousse, à puissance égale."""
    p = par_tonne * m * part_utile(m, entretien)
    r = []
    for v in vitesses:
        f = 2 * p / v
        r.append(Regime(f"jet à {_dire(v)} km/s", f, float(v), duree, allumage, puissance=p / (1 - chaude), chaleur=p * chaude, impulsions=cadence and {"kg": f / v / cadence, "secondes": 1 / cadence, "kt": p / cadence / 4.184e6}))
    return r


def _fragments(m, critique, par_tonne, rendement, ejection, hydrogene=None, duree=SANS_FIN):
    """Les éclats de fission sortent avant d'avoir chauffé quoi que ce soit. L'hydrogène, lui, récupère aussi ceux qui se perdent."""
    p = max(0.0, m - critique) * par_tonne
    if not p:
        return []
    r = [Regime("éclats seuls", 2 * p * rendement / ejection, float(ejection), duree, 60, puissance=p, chaleur=p * (1 - rendement) * 0.6)]
    if hydrogene:
        part, v = hydrogene
        r.append(Regime("hydrogène dans les éclats", 2 * p * part / v, float(v), duree, 60, carburant="hydrogene", puissance=p, chaleur=p * (1 - part)))
    return r


def jet_explosion(part, dense):
    """km/s, ramenés à toute la masse jetée. part : ce que l'on récupère de l'énergie ; dense : cette énergie, en part de m c2. Juste aussi près de la lumière."""
    x = part * dense
    return LUMIERE * sqrt(x * x + 2 * x * (1 - dense))


def _explosions(m, reference, recup, energie, charge, intervalle, chaleur, structure, exposant=0.32, plaque=1e9, kt_mini=0.0, mini=0.0, duree=240.0, allumage=5.0, plafond=0.9):
    """recup : part de l'énergie que renvoie un plateau de « reference » tonnes ; un plus large en attrape davantage. energie : J par kilo de charge, enveloppe comprise.
    charge : kilos par coup. chaleur : MW d'explosion que supporte une tonne de plateau. structure : kN par tonne. plaque : km/s au-delà desquels le plasma ronge la surface.
    Une charge trop vive se leste : la même énergie jette plus de masse, moins vite, et pousse plus fort. Trop forte pour le plateau, elle se fait plus petite, puis plus rare."""
    if m < mini:
        return []
    taille = m / reference
    part = min(plafond, recup * taille ** (2 * exposant))
    coup, pause = charge * taille * energie, intervalle                       # J, secondes
    coup = min(coup, chaleur * m * 1e6 * pause)
    if coup < kt_mini * 4.184e12:
        coup = kt_mini * 4.184e12
        pause = max(pause, coup / (chaleur * m * 1e6))
    dense, r = energie / (LUMIERE * 1000) ** 2, []
    nu = max(1.0, (jet_explosion(part, dense) / plaque) ** 2)
    for lest in (1, 10, 100, 1000):
        v = jet_explosion(part, dense / nu / lest)
        kg, ecart = coup / energie * nu * lest, pause
        f = kg * v / ecart
        if f > structure * m:
            f, ecart = structure * m, kg * v / (structure * m)                # les amortisseurs n'en supportent pas plus : on espace les coups
        if r and f < 1.05 * r[-1].poussee:
            break
        nom = "une charge après l'autre" if lest == 1 else f"charges lestées {lest} fois"
        r.append(Regime(nom, f, v, duree, allumage, puissance=coup / ecart / 1e6, impulsions={"kg": kg, "secondes": ecart, "kt": coup / 4.184e12}))
    return r


def _sel(m, par_tonne, ejection, tenue, duree):
    f = par_tonne * m
    return [Regime("eau salée", f, float(ejection), duree, 10, puissance=f * ejection / 2 / tenue)]


def _voile(m, grammes, pression, allumage=600.0, **k):
    """grammes par mètre carré, mât et câbles compris ; pression en micronewtons par mètre carré à la distance de la Terre."""
    return [Regime("face au Soleil", m * 1e6 / grammes * pression * 1e-9, 0.0, SANS_FIN, allumage, source="dehors", **k)]


EMETTEUR = 100e3   # MW : ce que chaque émetteur d'un port met sur une voile. Une hypothèse du jeu, la même pour tous les faisceaux.


def _faisceau(m, vitesse, passages=1.0, par_tonne=inf, allumage=120.0, emetteurs=1.0):
    """Un émetteur pousse : la poussée est sa puissance divisée par la vitesse du faisceau, doublée puisqu'il rebondit."""
    return [Regime("dans le faisceau", min(2 * EMETTEUR * emetteurs / vitesse * passages, par_tonne * m), 0.0, SANS_FIN, allumage, source="dehors", puissance=EMETTEUR * emetteurs)]


def _voile_fragments(m, par_tonne=0.02, ejection=73.0, part=0.1, allumage=30.0):
    """Des antiprotons cassent des noyaux dans la toile. « part » : ce que les éclats partis du bon côté gardent de l'énergie de la fission."""
    f = par_tonne * m * part / 0.1 * 73.0 / ejection
    return [Regime("voile chaude", f, ejection, SANS_FIN, allumage, puissance=f * ejection / 2 / part)]


def _photons(m, par_tonne=1000.0, allumage=60.0):
    """par_tonne : MW de lumière que chaque tonne de miroir renvoie."""
    return [Regime("lumière", par_tonne * m / LUMIERE, LUMIERE, SANS_FIN, allumage, puissance=par_tonne * m)]


def _antimatiere(m, par_tonne, vitesses, allumage=60.0):
    p = par_tonne * m
    return [Regime(f"jet à {_dire(v)} km/s", 2 * p / v, float(v), SANS_FIN, allumage, puissance=p / 0.6, chaleur=p * 0.05) for v in vitesses]


# --- Les procédés ---------------------------------------------------------------------------
@dataclass(frozen=True)
class Procede:
    id: str
    tuile: str
    nom: str
    techno: str | None     # ce qu'il faut savoir ; None : ce que la pièce est au départ
    texte: str             # comment il pousse, et ce qu'on y perd
    calcul: object
    valeurs: dict
    appui: str             # « mesuré », « étude » ou « hypothèse » : ce qui fixe ses nombres
    autres: dict           # effets, en %, sur le reste de la fiche

    def regimes(self, tonnes):
        """Les façons de s'en servir, pour un moteur de cette masse. Vide : trop petit pour marcher. Le premier est celui de la fiche."""
        return [r for r in self.calcul(tonnes, **self.valeurs) if r.poussee > 0]

    def mini(self):
        """Tonnes sous lesquelles il ne marche pas, ou 0."""
        if self.regimes(0.01):
            return 0.0
        bas, haut = 0.01, 5000.0
        for _ in range(50):
            m = (bas + haut) / 2
            bas, haut = (bas, m) if self.regimes(m) else (m, haut)
        return haut


# Tuiles prises pour écrire la fiche. Un moteur à masse critique, ou un plateau, n'existe pas en une seule pièce.
REFERENCE = {"moteur_fragments": 8, "plateau_impulsion": 4}
PROCEDES = {}


def _p(tuile, id_, nom, techno, calcul, appui, texte, autres=None, **valeurs):
    PROCEDES.setdefault(tuile, {})[id_] = Procede(id_, tuile, nom, techno, texte, calcul, valeurs, appui, autres or {})


_p("moteur_chimique", "methane", "Méthane et oxygène", None, _chimique, "mesuré", "La chaleur de la flamme fait tout : 10 MJ par kilo, donc pas plus de 3,7 km/s.", energie=10.0, rendement=0.685, par_tonne=446, duree=0.5, allumage=0.1)
_p("moteur_chimique", "detonation", "Détonation tournante", "detonation_rotative", _chimique, "étude", "Une onde de choc tourne dans la chambre et comprime le mélange elle-même : un peu plus de vitesse pour le même carburant. Elle use vite.",
   {"usure": 40}, energie=10.0, rendement=0.74, par_tonne=446, duree=0.4, allumage=0.1)
_p("moteur_chimique", "trois_ergols", "Trois ergols", "trois_ergols", _chimique, "mesuré", "Lithium, fluor et hydrogène : le mélange le plus énergique essayé au sol, et l'un des plus corrosifs.",
   {"usure": 150}, energie=20.5, rendement=0.685, par_tonne=350, duree=0.3, allumage=0.2)
_p("moteur_chimique", "hydrogene_metallique", "Hydrogène métallique", "hydrogene_metallique", _chimique, "hypothèse", "Des atomes tenus serrés qui se recombinent : 216 MJ par kilo. Trop chaud pour toute paroi, on le noie dans deux fois son poids d'hydrogène ordinaire.",
   {"usure": 80}, energie=216, rendement=0.646, dilution=2.0, par_tonne=446, duree=0.5, allumage=0.1)

_p("propulseur_solide", "poudre", "Poudre", None, _chimique, "mesuré", "Le bloc brûle jusqu'au bout. On ne l'éteint pas.", energie=6.0, rendement=0.7, par_tonne=270, duree=0.05, allumage=0.02, allumages=1)
_p("propulseur_solide", "hybride", "Bloc et oxygène liquide", "propulsion_hybride", _chimique, "mesuré", "Un bloc de caoutchouc et un oxydant liquide : on ferme la vanne et il s'éteint. Il brûle plus lentement.", energie=7.6, rendement=0.7, par_tonne=120, duree=0.1, allumage=0.05)
_p("propulseur_solide", "aluminium_glace", "Aluminium et glace", "aluminium_glace", _chimique, "hypothèse", "De la poudre d'aluminium dans de la glace : cela se fabrique sur toute lune gelée, et cela pousse moins vite.", {"heures": -25}, energie=4.6, rendement=0.55, par_tonne=200, duree=0.05, allumage=0.05, allumages=1)

_p("moteur_nucleaire", "solide", "Cœur de graphite", None, _thermique, "mesuré", "Des barreaux d'uranium et de graphite chauffent l'hydrogène à 2 600 kelvins, pas plus : ils fondraient.", T=2590, rendement=0.88, critique=1.08, par_tonne=250, blindage=0.0385)
_p("moteur_nucleaire", "cermet", "Cœur de tungstène et céramique", "coeur_cermet", _thermique, "étude", "Des neutrons rapides, un cœur plus petit : il démarre dès une demi-tonne et garde mieux ses produits de fission.", {"rayonnement": -20, "usure": -40}, T=2682, rendement=0.88, critique=0.60, par_tonne=188, blindage=0.03, duree=3)
_p("moteur_nucleaire", "carbure", "Cœur de carbures mêlés", "coeur_carbure", _thermique, "hypothèse", "Des carbures qui tiennent 3 100 kelvins. Ils se fendent quand on les chauffe trop vite.", {"allumage": 50}, T=3100, rendement=0.88, critique=1.2, par_tonne=250, blindage=0.0385)
_p("moteur_nucleaire", "particules", "Lit de particules", "coeur_particules", _thermique, "étude", "L'hydrogène traverse des millions de billes : bien plus de surface, donc bien plus de poussée par tonne. Le lit se bouche en dix minutes.", {"usure": 200}, T=3200, rendement=0.88, critique=0.03, par_tonne=1450, blindage=0.0385, duree=0.14, allumage=5)
_p("moteur_nucleaire", "postcombustion", "Oxygène dans la tuyère", "postcombustion_nucleaire", _thermique, "étude", "On brûle l'hydrogène chaud dans la tuyère. La poussée triple au départ, puis on coupe l'oxygène et l'on retrouve le jet rapide. L'oxygène est compté dans les réservoirs d'hydrogène.", T=2590, rendement=0.88, critique=1.08, par_tonne=250, blindage=0.0385, oxygene=True)
_p("moteur_nucleaire", "deux_usages", "Cœur à deux usages", "reacteur_deux_usages", _thermique, "étude", "Un coup fort au départ, puis le même cœur au ralenti fait du courant, et des arcs jettent le même hydrogène deux fois plus vite.", {"usure": 20}, T=2590, rendement=0.88, critique=1.6, par_tonne=235, blindage=0.0385, electrique=0.03)
_p("moteur_nucleaire", "liquide", "Cœur liquide", "coeur_liquide", _thermique, "hypothèse", "L'uranium fondu tourne dans un tambour, et l'hydrogène le traverse en bulles. Il en emporte un peu.", {"rayonnement": 50, "usure": 60}, T=4900, critique=5.0, par_tonne=300, blindage=0.0385, rendement=0.8, duree=2, allumage=40)
_p("moteur_nucleaire", "ampoule", "Ampoule nucléaire", "ampoule_nucleaire", _thermique, "hypothèse", "L'uranium brûle en gaz derrière du quartz ; seule sa lumière chauffe l'hydrogène. Rien ne s'échappe, tant que l'ampoule tient.", {"resistance": -50}, T=9000, critique=14, par_tonne=260, blindage=0.03, rendement=0.75, duree=4, allumage=45)
_p("moteur_nucleaire", "gazeux", "Cœur gazeux ouvert", "coeur_gazeux", _thermique, "étude", "Un nuage d'uranium à 25 000 degrés rayonne vers l'hydrogène qui l'entoure, et le porte à 17 000. Il faut une grande cavité, et une part de l'uranium part dans le jet.", {"rayonnement": 150, "usure": 60}, T=17000, critique=30, par_tonne=100, blindage=0.03, rendement=0.7, duree=10, allumage=60)

_p("moteur_ionique", "grilles", "Grilles au xénon", None, _electrique, "mesuré", "Deux grilles sous tension tirent les ions un par un. Très sobre, très faible, et seulement efficace si le jet va vite.", courant=0.1724, masse=131.3, cout=200, chaine=0.77, vitesses=(50, 35, 25))
_p("moteur_ionique", "deux_etages", "Grandes grilles à deux étages", "grilles_larges", _electrique, "étude", "On extrait les ions d'un côté, on les accélère de l'autre : le jet va trois fois plus vite, et pousse trois fois moins.", courant=0.1724, masse=131.3, cout=200, chaine=0.77, vitesses=(150, 100, 50))
_p("moteur_ionique", "metal_liquide", "Pointes de métal liquide", "emission_champ", _electrique, "mesuré", "Un champ arrache les ions d'une pointe mouillée d'indium. Rien à ioniser d'avance, mais chaque pointe donne si peu qu'il en faut des millions. Les réservoirs reçoivent de l'indium.", {"usure": 50}, courant=0.12, masse=114.8, cout=100, chaine=0.80, vitesses=(100,))

_p("moteur_hall", "xenon", "Xénon", None, _electrique, "mesuré", "Des électrons piégés en rond tirent les ions. Pas de grille à user, un jet moins rapide, plus de poussée par watt.", courant=0.2093, masse=131.3, cout=110, chaine=0.83, vitesses=(28, 20), allumage=2)
_p("moteur_hall", "krypton", "Krypton et argon", "gaz_communs", _electrique, "mesuré", "Des atomes plus légers coûtent autant à ioniser et portent moins : le jet accélère, le rendement baisse. On en trouve partout.", {"heures": -15}, courant=0.2093, masse=83.8, cout=125, chaine=0.76, vitesses=(35, 25), allumage=2)
_p("moteur_hall", "helicon", "Ondes hélicon", "helicon", _electrique, "étude", "Des ondes radio font le plasma, sans aucune électrode : rien ne s'use, mais la moitié du courant se perd.", {"usure": -60}, courant=0.2093, masse=39.9, cout=250, chaine=0.5, vitesses=(30,), allumage=2)

_p("moteur_magnetoplasma", "arc", "Arc et champ magnétique", None, _electrique, "étude", "Un arc énorme fait son propre champ, et ce champ chasse le plasma. Sous le mégawatt, il ne fait que chauffer.", courant=0.4639, masse=39.9, cout=100, chaine=0.783, seuil=0.5, vitesses=(100, 60, 30))
_p("moteur_magnetoplasma", "ondes", "Plasma chauffé par ondes", "plasma_ondes", _electrique, "mesuré", "Des ondes chauffent les ions entre des aimants très froids. On règle la boîte de vitesses : beaucoup de poussée, ou un jet très rapide.", {"usure": 20}, courant=0.4639, masse=39.9, cout=46, chaine=0.789, froid=1.0, vitesses=(120, 300, 50, 20))
_p("moteur_magnetoplasma", "induction", "Induction pulsée", "induction_pulsee", _electrique, "mesuré", "Une bobine plate repousse d'un coup une bouffée de gaz, deux cents fois par seconde et par mégawatt. Aucune électrode, tous les gaz.", {"usure": -50}, courant=0.4639, masse=17, cout=150, chaine=0.62, vitesses=(60, 100))
_p("moteur_magnetoplasma", "arc_chaud", "Arc dans l'hélium", "electrothermique", _electrique, "mesuré", "Un arc chauffe le gaz, une tuyère fait le reste. Simple, robuste, et le plus fort des moteurs électriques. Le jet reste lent.", {"usure": -30}, courant=0.4639, masse=4, cout=2, chaine=0.42, vitesses=(12,), allumage=1)

_p("moteur", "tore", "Anneau de plasma", None, _fusion, "étude", "Un anneau de plasma en fusion chauffe de l'hydrogène lourd que l'on y mêle : l'étude de la NASA pour Jupiter.", par_tonne=13.42, entretien=0.86, vitesses=(350, 180, 90))
_p("moteur", "plasma_inverse", "Plasma qui se tient lui-même", "plasma_inverse", _fusion, "étude", "Le plasma fait lui-même le champ qui le tient. Très petit, presque sans neutrons, il marche dès quelques tonnes. Dix fois moins de puissance par tonne.", {"chaleur": -60, "rayonnement": -80, "allumage": -70}, par_tonne=1.0, entretien=0.3, vitesses=(100, 50))
_p("moteur", "striction", "Colonne étranglée", "striction_magnetique", _fusion, "hypothèse", "Un courant de millions d'ampères serre une colonne de plasma qui s'écoule. Aucun aimant à porter, mais les électrodes se mangent.", {"usure": 300}, par_tonne=18, entretien=3.0, vitesses=(500, 200, 80), duree=2000)
_p("moteur", "bore", "Proton et bore", "moteur_p_bore", _fusion, "hypothèse", "Une réaction sans neutrons : tout sort chargé, donc dans le jet. Elle est si difficile à tenir qu'un petit moteur mange ce qu'il produit.", {"chaleur": -40, "rayonnement": -90}, par_tonne=20, entretien=25, vitesses=(980, 350, 150))

_p("moteur_plasma", "dense", "Plasma dense", None, _fusion, "hypothèse", "Le même anneau, plus serré.", par_tonne=13.36, entretien=0.95, allumage=20, vitesses=(280, 140))
_p("moteur_plasma", "injection", "Injection de masse", "postcombustion_plasma", _fusion, "hypothèse", "On verse de l'ergol froid en aval du plasma : le jet ralentit, la poussée monte d'autant, avec un peu de pertes au mélange.", par_tonne=12.4, entretien=0.95, allumage=20, vitesses=(280, 100, 40, 15))

_p("moteur_pulse", "laser", "Billes et lasers", None, _fusion, "hypothèse", "Des lasers écrasent une bille de combustible, dix fois par seconde. Un champ renvoie l'éclair vers l'arrière.", par_tonne=20.6, entretien=1.0, vitesses=(175, 90, 45), allumage=45, cadence=10.0)
_p("moteur_pulse", "manchon", "Manchon de métal", "fusion_manchon", _fusion, "étude", "Un manchon de lithium s'écrase sur le plasma, le serre et devient le jet. Une impulsion par minute, un jet lent, beaucoup de poussée.", {"chaleur": -40}, par_tonne=2.5, entretien=0.5, vitesses=(50, 30, 16), allumage=10, cadence=1 / 60)
_p("moteur_pulse", "antiprotons", "Amorçage par antiprotons", "microfission_antiprotons", _fusion, "hypothèse", "Quelques milliards d'antiprotons fendent l'uranium d'une bille et l'allument : plus de grand laser à porter.", {"rayonnement": 100}, par_tonne=40, entretien=2.0, vitesses=(350, 135), allumage=30, cadence=1.0)

_p("moteur_fragments", "poussiere", "Poussière d'uranium", None, _fragments, "étude", "Des grains si fins que les éclats de fission en sortent sans rien chauffer. Un jet à 5 170 km/s, mais 43 newtons pour un moteur de 113 tonnes : on pousse des années.", critique=45, par_tonne=14.62, rendement=0.111, ejection=5170)
_p("moteur_fragments", "hydrogene", "Hydrogène dans les éclats", "postcombustion_fragments", _fragments, "étude", "On souffle de l'hydrogène dans les éclats : cent fois plus de poussée, seize fois moins de vitesse. On coupe l'hydrogène pour revenir aux éclats seuls.", {"usure": 20}, critique=45, par_tonne=14.62, rendement=0.111, ejection=5170, hydrogene=(0.73, 314))

_p("moteur_sel", "vingt", "Sel à 20 %", None, _sel, "étude", "De l'eau et du sel d'uranium explosent sans arrêt derrière la tuyère. Rien ne limite la puissance, sinon ce que la structure encaisse.", par_tonne=392, ejection=66, tenue=0.2, duree=1)

_p("plateau_impulsion", "plaque", "Plaque et amortisseurs", None, _explosions, "étude", "Une charge d'un kilotonne toutes les 0,86 seconde derrière une plaque. Des milliers de charges, pas une : la plaque recule, les amortisseurs lissent.", reference=91, recup=0.0065, energie=2.52e10, charge=166, intervalle=0.86, chaleur=53463, structure=40, plaque=75, mini=35)
_p("plateau_impulsion", "champ", "Explosions serrées par le champ", "mini_impulsions", _explosions, "hypothèse", "Un champ magnétique comprime des charges minuscules et reçoit le plasma à la place de la plaque : petites secousses, petit moteur.", {"usure": -40}, reference=199.6, recup=0.0891, energie=4.85e10, charge=6.9, intervalle=1.0, chaleur=1677, structure=8, mini=40)
_p("plateau_impulsion", "meduse", "Voile à explosions", "meduse", _explosions, "hypothèse", "La charge explose devant, dans une voile immense qui tire le vaisseau par des câbles. Longue course, peu de secousses, un jet très rapide.", {"resistance": -40}, reference=92, recup=0.398, energie=3.138e11, charge=20, intervalle=5.0, exposant=0.2, chaleur=13643, structure=22, mini=20)

_p("voile_fragments", "voile", "Voile et uranium", None, _voile_fragments, "étude", "Des antiprotons tombent sur une toile doublée d'uranium ; les éclats qui partent d'un côté poussent l'autre.")

_p("voile_solaire", "miroir", "Miroir mince", None, _voile, "mesuré", "La lumière rebondit : huit newtons par kilomètre carré, moins loin du Soleil. Elle pousse une sonde, pas un vaisseau de deux mille tonnes.", grammes=5.0, pression=8.17)
_p("voile_solaire", "electrique", "Câbles chargés", "voile_electrique", _voile, "étude", "Cent câbles sous tension repoussent le vent solaire : un newton pour deux cents kilos, bien mieux qu'un miroir.", grammes=200.0, pression=1000.0)
_p("voile_solaire", "bulle", "Bulle de plasma", "bulle_plasma", _voile, "hypothèse", "Un petit aimant gonflé de plasma fait une bulle de vingt kilomètres. Les essais au sol n'ont jamais retrouvé toute la poussée calculée.", grammes=200.0, pression=2500.0)

_p("voile_laser", "laser", "Laser d'un port", None, _faisceau, "étude", "Un émetteur au port éclaire la voile. Même cent gigawatts de lumière ne font que sept cents newtons.", vitesse=LUMIERE)
_p("miroir_photons", "recycle", "Photons renvoyés", None, _faisceau, "étude", "La même lumière fait soixante allers-retours entre le port et le miroir, et pousse à chacun.", vitesse=LUMIERE, passages=60)
_p("magnetovoile", "particules", "Faisceau de particules", None, _faisceau, "hypothèse", "Des particules plus lentes que la lumière poussent plus fort à puissance égale.", vitesse=6700, allumage=240)
_p("anneau_projectiles", "projectiles", "Chapelet de projectiles", None, _faisceau, "hypothèse", "Des projectiles lancés du port se vaporisent dans un anneau magnétique.", vitesse=5000, allumage=240)
_p("ramasseur", "piste", "Piste d'ergols", None, _faisceau, "hypothèse", "L'ergol attend en route : on le ramasse, on le brûle, on ne porte rien.", vitesse=10000, allumage=30)

_p("moteur_antimatiere", "plasma", "Plasma chauffé", None, _antimatiere, "hypothèse", "Quelques milligrammes d'antimatière chauffent de l'hydrogène lourd dans une bouteille magnétique. Cent fois la puissance d'un moteur à fission : l'aimant et l'écran ne supportent pas plus.", par_tonne=100, vitesses=(1000, 500, 250))
_p("moteur_antimatiere", "gaz", "Gaz chauffé", "antimatiere_gaz", _antimatiere, "étude", "L'antimatière brûle dans un gaz dense : un jet lent, une énorme poussée.", par_tonne=100, vitesses=(49, 20), allumage=20)
_p("moteur_antimatiere", "pions", "Jet de pions", "jet_pions", _antimatiere, "étude", "Les débris de l'annihilation filent à un tiers de la lumière, guidés par le champ. Presque rien à brûler, presque aucune poussée.", {"rayonnement": 100}, par_tonne=100, vitesses=(100000, 20000))

_p("miroir_annihilation", "photons", "Lumière d'annihilation", None, _photons, "hypothèse", "Tout devient lumière. Aucun jet ne va plus vite, aucun ne pousse moins par watt.")


def defaut(tuile):
    """Le procédé de la pièce telle qu'on l'achète."""
    return next(iter(PROCEDES[tuile].values()))


@lru_cache(maxsize=4096)
def regimes(tuile, id_, tonnes):
    return tuple(PROCEDES[tuile][id_].regimes(tonnes))


def fiche(tuile, tonnes):
    """Ce que la pièce vaut dans contenu.py : par tuile, au sein d'un moteur de taille de référence."""
    n = REFERENCE.get(tuile, 1)
    r = defaut(tuile).regimes(n * tonnes)[0]
    return r, r.poussee / n
