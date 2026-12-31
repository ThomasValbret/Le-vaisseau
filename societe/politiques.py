"""Les politiques : ce que décident ceux qui gouvernent, et ceux qui emploient.

Deux arbres. Le premier est celui des lois : États, majorités, villes libres. Le second est celui des entreprises.
Une politique s'appuie parfois sur une autre, en exclut parfois une troisième, et change la vie des gens (populations.py).
On la choisit pour ce que l'on croit, et pour ce que les gens réclament.
"""

from dataclasses import dataclass

from chantier import histoire as H

from . import ames as A
from . import habitats as B
from .catalogue import FACTION, OU, org

STATS = {  # clé courte : (clé, nom, ce qu'on lit quand c'est haut, quand c'est bas)
    "s": ("sante", "santé", "on vit vieux", "on meurt de peu"), "e": ("espoir", "confiance en l'avenir", "on fait des projets", "on n'attend plus rien"), "b": ("bonheur", "bonheur", "on s'y plaît", "on s'y morfond"),
    "a": ("aisance", "niveau de vie", "personne ne compte", "on compte tout"), "t": ("technique", "accès aux techniques", "les outils sont là", "on répare avec rien"),
    "i": ("information", "accès à l'information", "on sait ce qui se passe", "on n'apprend que des bruits"), "r": ("repression", "répression", "on baisse la voix", "on dit ce qu'on veut"), "c": ("education", "éducation", "les enfants savent plus que leurs parents", "on apprend sur le tas"), "g": ("inegalites", "inégalités", "deux villes dans une", "peu d'écart entre les gens"),
}
SENS = {"s": 1, "e": 1, "b": 1, "a": 1, "t": 1, "i": 1, "c": 1, "r": -1, "g": -1}  # ce que les gens voudraient voir monter ou baisser


@dataclass(frozen=True)
class Politique:
    id: str
    nom: str
    branche: str
    requis: str      # la politique dont elle est la suite, ou rien
    exclut: tuple
    effets: dict
    gouts: dict      # valeurs qui y mènent
    texte: str
    privee: bool = False


# id | nom | requis | exclut | effets | goûts | ce que ça change
LOIS = """
# Santé et corps
soins | soins gratuits | | | s+10 g-4 | partage+1 vie+1 | on soigne avant de demander un nom
prevention | suivi médical à vie | soins | | s+8 r+2 | vie+1 temps+0.5 | chacun est examiné, qu'il le veuille ou non
quarantaine | quarantaine obligatoire | soins | | s+6 r+5 b-2 | vie+0.6 liberte-0.8 | on enferme les malades, et ceux qu'ils ont croisés
corps_libre | liberté de modifier son corps | soins | corps_intact | t+6 b+4 g+3 | corps+1.4 liberte+0.4 | les cliniques ouvrent sans autorisation
naissances | naissances sans grossesse | soins | corps_intact | s+4 e+3 r+2 | corps+1.2 essor+0.4 | des enfants naissent à date fixe, sous les yeux de leurs parents
corps_intact | interdiction des corps modifiés | | corps_libre | t-6 r+6 | corps-1.5 | les greffés doivent se déclarer
# Libertés et ordre
assemblees | assemblées de quartier | | | b+6 e+4 r-6 | liberte+1.2 partage+0.4 | les décisions se prennent debout, dans la rue
amnistie | amnistie | assemblees | | r-10 e+4 | liberte+0.8 vie+0.8 | les prisons s'ouvrent
autonomie | villes libres de leurs lois | assemblees | etat_urgence | r-6 b+5 e+5 | liberte+1.5 | chaque ville écrit ses propres règles
fichage | identité vérifiée partout | | | r+8 b-2 | liberte-1.2 | chaque porte retient qui l'a passée
prediction | police prédictive | fichage | | r+12 b-6 e-2 | liberte-1.3 vie-0.3 | on arrête des gens pour ce qu'ils feraient
notation | citoyens notés | fichage | | r+11 b-7 i-3 | liberte-1.4 verite-0.4 | une mauvaise note ferme les portes, au sens propre
prevision | gouverner par la prévision | prediction | | r+6 e+3 a+3 | liberte-0.9 temps+0.7 | on vote ce que la machine a déjà calculé
etat_urgence | état d'urgence | prediction | autonomie | r+16 b-9 e-7 i-10 | liberte-1.6 | l'assemblée ne se réunit plus
# Information
presse | presse protégée | | censure | i+10 r-3 | verite+1.2 liberte+0.4 | on ne poursuit plus ceux qui publient
registres | registres ouverts | presse | | i+7 g-3 | verite+1.4 partage+0.3 | chacun peut lire les comptes
garants | garants humains dans chaque port | presse | | i+6 e+5 | verite+1 corps-0.4 | une nouvelle officielle se dit en face
censure | autorisation de publier | | presse | i-14 r+8 | verite-1.2 liberte-0.6 | un texte attend un tampon avant de paraître
version | version officielle unique | censure | | i-11 r+6 e+4 | verite-1.7 | les écrans disent tous la même chose
# Richesse
impot | impôt sur les fortunes | | marche | g-10 a+2 | partage+1.4 | les plus riches menacent de partir
revenu | revenu pour tous | impot | | g-8 b+7 a+6 | partage+1.6 vie+0.4 | personne ne travaille plus pour manger
communs | air et eau en commun | impot | air_payant | s+5 g-6 b+4 | partage+1.3 ecologie+0.4 | nul ne possède ce que l'on respire
marche | marché sans entraves | | impot | a+8 g+9 t+4 | partage-1.2 | tout se vend, et vite
privatisation | services vendus | marche | | a+5 g+10 s-6 | partage-1.4 temps-0.3 | l'hôpital a un actionnaire
air_payant | air au compteur | privatisation | communs | g+12 b-10 s-6 a+4 | partage-1.8 vie-0.8 | qui ne paie plus dort en scaphandre
# Travail forcé
travail_force | travail des prisonniers | | amnistie | a+3 r+7 e-4 g+4 | vie-1.1 liberte-0.9 | chaque prison a un carnet de commandes
servitude | contrats de servitude | travail_force | affranchis assemblees | a+6 g+12 r+9 b-9 e-10 i-3 | vie-1.7 liberte-1.3 partage-0.9 | on signe pour sept ans, et personne n'a vu la fin d'un contrat
marche_humain | vente des personnes | servitude | affranchis presse | a+6 g+15 r+13 b-13 e-15 s-6 i-5 | vie-2.3 liberte-1.8 partage-1.2 | les prix sont affichés sur le quai, entre l'eau et les pièces
affranchis | nul n'appartient à personne | | servitude marche_humain | e+5 b+3 r-3 g-3 | vie+1.2 liberte+1.2 | qui pose le pied ici est libre, d'où qu'il vienne
# École
ecole | école gratuite partout | | | c+10 e+3 g-2 | partage+0.9 temps+0.7 | une classe dans chaque quartier, même au fond d'une mine
etudes | études payées | ecole | | c+9 t+4 e+2 | temps+0.8 essor+0.4 partage+0.5 | on est payé pour apprendre jusqu'à vingt-cinq ans
ecole_payante | écoles payantes | | ecole | c+2 t+3 g+8 | partage-1.3 essor+0.5 temps+0.5 | les meilleures classes de sciences du système, et un droit d'entrée d'un an de paie
manuel_unique | manuel unique | | | c-2 i-6 r+4 | liberte-1 verite-0.8 | l'histoire tient en un seul livre, et l'examen aussi
# Machines et savoir
recherche | recherche publique | | | t+8 e+4 | temps+0.8 essor+0.5 verite+0.4 | des laboratoires sans client
brevets_ouverts | techniques ouvertes à tous | recherche | | t+10 g-4 | partage+1 verite+0.7 | on ne peut plus cacher ce que l'on sait faire
ia_service | IA dans les services publics | | arret_ia | t+6 a+5 r+3 | corps+0.4 verite-0.3 essor+0.4 | une machine répond, à toute heure
ia_juge | juges artificiels | ia_service | | r+6 b-5 i-3 a+3 | corps+0.8 liberte-0.6 | on est jugé en une seconde
planification | économie planifiée par IA | ia_service | marche | a+5 g-6 r+4 | partage+0.9 liberte-0.6 corps+0.4 | une machine sait ce que chacun recevra demain
arret_ia | aucune machine ne décide | | ia_service | t-6 b+4 e+3 | corps-1.1 verite+0.5 | il faut une signature humaine partout
# Départs et armes
colonies | colonies aidées | | moratoire | e+8 a-3 | essor+1.3 | on paie ceux qui partent
droit_depart | droit de partir | colonies | service_colonial | e+6 r-5 | essor+0.6 liberte+1 | plus personne n'a besoin d'un visa de sortie
service_colonial | service colonial | colonies | droit_depart | r+9 b-5 e+2 | essor+0.9 liberte-1 | deux ans ailleurs, sans l'avoir choisi
moratoire | mondes intacts | | colonies | s+3 e+2 a-4 | ecologie+1.5 essor-0.5 | on n'ouvre plus rien de neuf
garde_civile | garde civile | | desarmement | r+3 e+2 | vie-0.2 liberte-0.3 | des voisins en uniforme
conscription | conscription | garde_civile | | r+10 b-7 | liberte-1 vie-0.8 | tout le monde apprend à tirer
desarmement | désarmement | | garde_civile | b+4 e+4 | vie+1.4 | on fond les canons sur la place
# Cultes et communautés
cultes_libres | liberté des cultes | | laicite | b+5 e+3 r-3 | liberte+0.7 vie+0.3 | on prie, ou non, sans se cacher
refuges | terres données aux communautés | cultes_libres | | b+4 e+4 r-2 | liberte+0.9 partage+0.5 | qui veut vivre à part reçoit un astre
laicite | cultes hors de la vue | | cultes_libres | r+6 b-3 | liberte-0.6 temps-0.4 | on range les signes sous la veste
foi_officielle | une foi officielle | | laicite | r+8 e+5 b+1 | temps+0.9 liberte-0.9 | le calendrier a changé de fêtes
"""
MESURES = """
# Travail
salaires | salaires hauts | | journees | a+7 g-5 b+4 | partage+1 vie+0.4 | on se bat pour y entrer
parts | parts aux salariés | salaires | | g-8 b+6 e+4 | partage+1.4 temps+0.4 | ceux qui travaillent votent
journees | journées de quatorze heures | | salaires | a+3 b-8 s-6 c-4 | vie-1 partage-0.6 | on dort au poste
dette | dette d'embauche | journees | | g+10 r+8 e-9 | partage-1.5 liberte-0.5 | on naît en devant déjà quelque chose
dette_vendue | dettes revendues, avec ceux qui les doivent | dette | parts salaires | a+4 g+13 r+10 b-9 e-11 | vie-1.7 liberte-1.2 partage-1 | on change d'employeur sans l'apprendre, et de planète aussi
ville_maison | ville de l'entreprise | | | a+4 r+5 g+2 | liberte-0.8 temps+0.3 | l'employeur est aussi le maire
# Machines
robots | machines à la place des gens | | main_humaine | a+6 g+6 b-4 | corps+0.4 vie-0.4 partage-0.5 | la relève n'arrive plus
sans_humain | chaîne sans humains | robots | | a+4 g+8 e-7 | corps+0.5 vie-0.8 | on éteint la lumière, plus personne n'en a besoin
main_humaine | fait main | | robots | b+5 e+3 a-2 | corps-1 vie+0.5 | un nom est gravé sur chaque pièce
# Sûreté
surete | sûreté des chantiers | | sous_traitance | s+7 b+2 | vie+1.3 temps+0.5 | on arrête tout au moindre doute
sous_traitance | sous-traitance en cascade | | surete | s-7 g+5 a+2 | vie-1.1 verite-0.5 | nul ne sait qui employait les morts
# Savoir
ecole_maison | école de l'entreprise | | | c+7 r+3 e+1 | temps+0.8 liberte-0.3 essor+0.3 | on y apprend un métier, et un seul
memoire | savoirs implantés | ecole_maison | | c+6 t+4 r+4 b-3 | corps+1.2 vie-0.3 | la formation dure une nuit, et l'on ne sait plus ce que l'on a appris soi-même
recherche_maison | laboratoire maison | | | t+7 e+2 | temps+0.7 verite+0.4 essor+0.4 | on paie des gens pour se tromper
licences | licences ouvertes | recherche_maison | secret | t+7 g-3 | partage+0.8 verite+0.7 | les plans sont en libre accès
secret | secret industriel absolu | | licences | t-6 i-4 | verite-1 partage-0.6 | on fouille à la sortie
# Image et ordre
comptes | comptes publics | | | i+6 | verite+1.3 | les pertes sont affichées à l'entrée
ciblage | publicité ciblée | | | i-5 b-2 a+2 | verite-0.8 partage-0.4 | l'affiche connaît votre prénom
voix_louees | foules artificielles | ciblage | comptes | i-10 | verite-1.6 | mille clients ravis qui n'existent pas
vigiles | vigiles | | | r+6 | liberte-0.7 | on ne filme plus dans les couloirs
milice | milice privée | vigiles | | r+11 b-5 | liberte-1.1 vie-0.8 | l'entreprise a ses propres prisonniers
# Terre et argent
depollution | remise en état des sols | | extraction | s+5 e+3 a-2 | ecologie+1.4 temps+0.5 | on rebouche derrière soi
extraction | extraction totale | | depollution | a+6 s-6 e-4 | ecologie-1.3 temps-0.7 | on ne laisse que les trous
credit | crédit à prix coûtant | | usure | a+5 e+5 g-3 | partage+1 temps+0.4 | on prête sur parole
usure | crédit à taux libre | | credit | g+9 e-5 a+2 | partage-1.2 | la dette passe aux enfants
"""


def _lire(texte, privee):
    branche = ""
    for ligne in texte.strip().splitlines():
        if ligne.startswith("#"):
            branche = ligne[2:]
            continue
        id_, nom, requis, exclut, effets, gouts, dit = (x.strip() for x in ligne.split("|"))
        gouts = {k: float(v) for k, v in ((g.replace("-", " -").replace("+", " ")).split() for g in gouts.split())}
        yield Politique(id_, nom, branche, requis, tuple(exclut.split()), {x[0]: int(x[1:]) for x in effets.split()}, gouts, dit, privee)


POLITIQUES = {p.id: p for texte, privee in ((LOIS, False), (MESURES, True)) for p in _lire(texte, privee)}
# Certaines politiques attendent une découverte.
TECHNIQUES = {"planification": "planification_ia", "notation": "credit_social", "prevision": "previsions_sociales", "naissances": "ectogenese", "memoire": "memoire_assistee"}
ENTREPRISES = ("corporation", "banque", "media", "laboratoire")


def palier(id_):
    p = POLITIQUES[id_]
    return 1 + palier(p.requis) if p.requis else 1


def gouverne(s, o):
    return o in s["pouvoir"].values() or org(s, o).genre in ("etat", "cite")


def peut(s, o, id_):
    """Rien d'incompatible n'est en place, et la marche précédente est montée."""
    p, siennes = POLITIQUES[id_], s["orgs"][o]["politiques"]
    if TECHNIQUES.get(id_, id_) not in (id_, *s["sues"]):
        return False
    if id_ in siennes or p.requis and p.requis not in siennes or p.privee and org(s, o).genre not in ENTREPRISES or not p.privee and not gouverne(s, o):
        return False
    return not any(q in p.exclut or id_ in POLITIQUES[q].exclut for q in siennes) and (id_ not in ("credit", "usure") or org(s, o).genre == "banque")


def note(s, o, id_, peuple=None):
    """L'envie d'une politique : ce que l'on croit, et ce que réclament ceux que l'on gouverne."""
    p, v = POLITIQUES[id_], s["orgs"][o]["culture"]
    n = sum(k * v[x] for x, k in p.gouts.items())
    if peuple:
        ecoute = 0.35 + max(0, v["vie"] + v["partage"]) / 250
        for k, effet in p.effets.items():
            x = peuple[STATS[k][0]]
            manque = 45 - x if SENS[k] > 0 else x - 55
            n += ecoute * SENS[k] * effet * max(0, manque) / 7
        if v["liberte"] < 10 and p.effets.get("r", 0) > 0 and peuple["colere"] > 55:  # certains ne connaissent qu'une réponse
            n += (peuple["colere"] - 55) * 1.2
    return n - 6 * palier(id_)


def bilan(s, o):
    """{stat courte: total} de ce que cet organisme fait à ceux qui dépendent de lui."""
    total = dict.fromkeys(STATS, 0)
    for id_ in s["orgs"][o]["politiques"]:
        for k, x in POLITIQUES[id_].effets.items():
            total[k] += x
    return total


def fixer(s, r, o, combien):
    """Ce qui est en place depuis longtemps, sans que personne n'en parle."""
    s["orgs"][o].setdefault("politiques", [])
    for _ in range(combien):
        choix = [(note(s, o, id_) + r.gauss(0, 14), id_) for id_ in POLITIQUES if peut(s, o, id_)]
        if choix and max(choix)[0] > 4:
            s["orgs"][o]["politiques"].append(max(choix)[1])


def nouveau(s, r):
    for o in s["orgs"]:
        fixer(s, r, o, r.randint(2, 5) if gouverne(s, o) or org(s, o).genre in ENTREPRISES else 0)


def _domaine(s, o):
    """Le peuple que l'on entend : celui de la région si on la gouverne, sinon ceux de ses propres villes."""
    l = org(s, o).lieu
    if s["pouvoir"].get(FACTION.get(l)) == o or org(s, o).genre == "etat":
        return s["peuples"][l]
    siens = [h["peuple"] for h in s["habitats"].values() if B.maison(s, h["proprio"]) == o and h.get("peuple")]
    return siens[0] if siens else s["peuples"][l]


def _opposant(s, o, p):
    """Celui que cette décision heurte le plus : ses valeurs disent le contraire, et il compte."""
    l, pire = org(s, o).lieu, (0, None)
    for a in s["presentes"][l]:
        if a != o:
            n = -sum(k * s["orgs"][a]["culture"][x] for x, k in p.gouts.items()) + 0.3 * s["orgs"][a]["influence"]
            pire = max(pire, (n, a))
    return pire


def decider(s, m, r):
    """Chaque mois, quelques-uns tranchent. On annonce ce qui divise."""
    for o in list(s["orgs"]):
        e, x = s["orgs"][o], org(s, o)
        if "politiques" not in e:
            fixer(s, r, o, 2)
        for id_ in [p for p in e["politiques"] if not POLITIQUES[p].privee and not gouverne(s, o)]:
            e["politiques"].remove(id_)  # hors du pouvoir, on ne décide plus de rien
        if not (gouverne(s, o) or x.genre in ENTREPRISES) or r.random() > (0.05 if o in s["pouvoir"].values() else 0.016):
            continue
        peuple = _domaine(s, o)
        requises = {POLITIQUES[p].requis for p in e["politiques"]}
        soutien, politique = min(
            ((note(s, o, p, peuple), p) for p in e["politiques"] if p not in requises),
            default=(0, None),
        )
        if soutien < -22:
            p = POLITIQUES[politique]
            e["politiques"].remove(p.id)
            if palier(p.id) > 1 and gouverne(s, o):
                _annoncer(s, m, o, p, f"{A.verbe(s, o, 'revient', 'reviennent')} {OU[org(s, o).lieu]} sur une décision : {p.nom}, c'est fini", "abrogation")
            continue
        choix = [(note(s, o, p, peuple) + r.gauss(0, 10), p) for p in POLITIQUES if peut(s, o, p)]
        if not choix or max(choix)[0] < 12:
            continue
        p = POLITIQUES[max(choix)[1]]
        e["politiques"].append(p.id)
        heurt, contre = _opposant(s, o, p)
        if contre and heurt > 60:
            c = H.paire(o, contre)
            s["ententes"][c] = max(-100, s["ententes"][c] - 12)
        if gouverne(s, o) and (palier(p.id) > 1 or heurt > 75) and (o in s["pouvoir"].values() or r.random() < 0.35) or palier(p.id) > 1 and e["influence"] > 40 and r.random() < 0.5:
            _annoncer(s, m, o, p, f"{A.verbe(s, o, 'choisit', 'choisissent')} {OU[org(s, o).lieu]} : {p.nom} ; {p.texte}", "mesure" if p.privee else "loi", contre if heurt > 45 else None)


def _annoncer(s, m, o, p, texte, type_, contre=None):
    l = org(s, o).lieu
    return B.fait(s, m, type_, l, f"{org(s, o).nom} {texte}", qui=o, politique=p.id, **({"contre": contre} if contre else {}))


assert all((not p.requis or POLITIQUES[p.requis].privee == p.privee) and set(p.exclut) <= set(POLITIQUES) and set(p.gouts) <= set(A.VALEURS) and set(p.effets) <= set(STATS) for p in POLITIQUES.values())
