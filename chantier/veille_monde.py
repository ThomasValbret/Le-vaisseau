"""Veille de proximité de la carrière, sans sélection tactique.

Premier raccord : salves détaillées et salves de route déjà signalées par la
veille historique. Le registre fournit le signal ; le pupitre lit une mesure.
Un contact ne donne pas sa cible réelle au décideur. Seule une délégation
explicite au responsable en poste peut engager les contre-missiles.
"""
from copy import deepcopy
from . import horloge as H, registre_spatial as RS, pistes_spatiales as PS
from . import branle_bas as BR, operateurs as OP, decisions_pupitres as DP
from . import capacites3d as CAP, defense_route as DR, interceptions as IN
from . import cameras as CAM, quarts as Q
from .histoire import tirage
from .spatial3d import sub, norme
from .vaisseau import Interdit
from objets import detection as D
from objets.catalogue import OBJETS, sues


# Fréquence du relevé de route : le calendrier tranche aux minutes. Les
# projectiles détaillés vivent déjà à la seconde, sans second chronomètre.
def candidats(c):
    return [f for f in RS.projectiles(c).values()
            if (f['mode'] == 'detail' and not f.get('terminal') and f['etat']['camp'] == 'ennemi'
                and (f['etat']['vivants'] or f['etat']['faux']))
            or (f['mode'] == 'route' and f.get('sens') == 'recu' and f.get('reperee') and f['nombre'] > 0)]


def _moyens(c):
    sim = getattr(c, 'bord3d', None)
    if sim is None or 'quarts' not in c.vie:
        return None
    capteurs = [m for m in sim.machines.values() if m.capable and CAP.porte(m.fiche, 'detection', m.objet.type, ('capteur',))]
    if not capteurs:
        return None
    presents = BR.occupants(c)
    nom = presents.get('electronique')
    if not nom or OP.capacite(c, nom) <= 0:
        return None
    # Le montage générique historique donne les yeux du catalogue acquis.
    # Pas d'allumage actif inventé ni de capteur absent ; même choix de
    # modèle que regards.equipement, plafonné au matériel opérationnel.
    from vaisseau.regards import equipement
    savoirs = sues(c.bord)
    yeux = [k for k in equipement(savoirs, len(capteurs))['yeux'] if OBJETS[k].details['mode'] == 'passif'][:len(capteurs)]
    if not yeux:
        return None
    qualite = OP.efficacite(c, nom, 'signal')
    if not qualite:
        return None
    etat = sum(m.objet.etat for m in capteurs) / len(capteurs) / 1000
    return nom, presents, yeux, savoirs, qualite, etat


def _signal(f):
    # Signature agrégée du modèle de jeu. Aucun écho individuel fabriqué.
    e = f.get('etat', {})
    allume = e.get('bruler', 0) > .01 or e.get('retour', False)
    sig = D.signature({'taille': 3, 'chaleur': 300 if allume else 30,
                       'poussee': 100 if allume else 0, 'reacteur': False})
    discret = max(0, min(1000, e.get('furtif', f.get('furtif', 0))))
    return {k: round(v * (1000 - discret) / 1000) for k, v in sig.items()}


def _mesurer(c, f, bord, moyen, t):
    nom, _, yeux, savoirs, qualite, etat = moyen
    position = RS.etat_projectile(c, f, t)
    if position is None:
        return None
    distance = norme(sub(position[0], bord[0]))
    if distance <= 0:
        return None
    chance = D.chance_detection(yeux, _signal(f), distance / 1000, savoirs)
    chance = round(chance * etat * (.75 + .25 * qualite / 1000))
    if tirage(c.graine, 'veille monde', f['id'], nom, t) % 1000 >= chance:
        return None
    # La distance reste une estimation du lecteur historique des salves,
    # y compris avec des yeux passifs ; pas une triangulation individuelle.
    precision = max(1, round(chance * qualite / 1000))
    PS.relever(c, 'bord', f['id'], position[0], distance, precision, 'veille : ' + nom)
    return PS.estimer(c, 'bord', f['id'])


def _politique(c, nom, t):
    note = c.vie.get(DP.CLE)
    if not note or note['capitaine'] != c.capitaine['nom'] or not nom:
        return None
    if note['modes'].get('defense') != 'officier' or c.postes.get('securite') != nom:
        return None
    if not OP.capacite(c, nom) or t < max(note['force'].get('defense', 0), note['reflexion'].get('defense', 0)):
        return None
    return note


def _menace(c, piste, bord):
    if piste is None or piste['v'] is None:
        return False
    from . import impacts as I
    return BR.trajectoire_menacante(sub(piste['p'], bord[0]), sub(piste['v'], bord[1]),
                                    I.rayon(c.vaisseau) + piste['marge'])


def _liaison(c, origine, destinataire):
    canal, delai = Q.canal(c, destinataire, emetteur=origine)
    if delai != 0:
        return None
    if canal == 'intercom' and not any(m.capable and m.objet.type == 'transmissions'
                                       for m in c.bord3d.machines.values()):
        return None
    return canal


def _rapport(c, nom, ident):
    # Une transmission effective, pas une lecture de la vérité physique.
    recues = c.vie.get('veille_monde_recues', {})
    if recues.get(ident) == c.capitaine['nom'] or not OP.capacite(c, c.capitaine['nom']):
        return
    canal = _liaison(c, nom, c.capitaine['nom'])
    if canal:
        CAM.recevoir_notice(c, f'Veille : la piste {ident} converge vers notre bord.', nom, canal, 'alerte')
        c.vie.setdefault('veille_monde_recues', {})[ident] = c.capitaine['nom']


def avancer(c):
    """Après engagement de la date, sans appel de lecture ni solveur actif."""
    if not c.mission:
        return
    t = H.instant(c)
    candidats_du_pas = [f for f in candidats(c) if f['mode'] == 'detail' or t % H.MINUTE == 0]
    if not candidats_du_pas or not (moyen := _moyens(c)):
        return
    bord = RS.etat_cible(c, 'bord', t)
    if bord is None:
        return
    nom, presents, _, savoirs, _, _ = moyen
    menaces = []
    for f in candidats_du_pas:
        precedente = PS.lire(c, 'bord', f['id'])
        if precedente and precedente['instant'] >= t:
            continue
        piste = _mesurer(c, f, bord, moyen, t)
        if _menace(c, piste, bord):
            _rapport(c, nom, f['id'])
            menaces.append((norme(sub(piste['p'], bord[0])), f['id'], piste))
    operateur = presents.get('defense')
    note = _politique(c, operateur, t)
    if not note or not menaces or not _liaison(c, nom, operateur):
        return
    # Les règles de portée et la batterie sont les fournisseurs existants.
    from vaisseau.espace import CONTRE
    for distance, ident, piste in sorted(menaces):
        if distance >= CONTRE['portee'] * 1000:
            continue
        if any(f['mode'] == 'contre' and f['proprietaire'] == 'bord' and f['cible'] == ident and f['etat'] == 'actif'
               for f in RS.projectiles(c).values()):
            continue
        n, _ = DR.moyens(c, 'bord', 1, True)
        if not n:
            break
        qualite = OP.efficacite(c, operateur, 'signal')
        if not qualite:
            break
        try:
            objets = IN.lancer(c, 'bord', ident, piste, n, qualite, piste['qualite'], sues=savoirs)
        except (ValueError, Interdit):
            break
        note['reflexion']['defense'] = t + 4 + (1000 - qualite) // 60
        c.vie.setdefault('decisions_spatiales', []).append({'instant': t, 'auteur': operateur,
                'capitaine': c.capitaine['nom'], 'pupitre': 'defense', 'cible': ident,
                'piste': deepcopy(piste), 'objets': [f['id'] for f in objets]})
        return


AIDE = "VEILLE    veille | veille defense valider|officier|capitaine"


def commande(c, cmd, args):
    if cmd != 'veille':
        return None
    if not args:
        note = c.vie.get(DP.CLE) or {}
        mode = note.get('modes', {}).get('defense', 'valider') if note.get('capitaine') == c.capitaine['nom'] else 'valider'
        return 'Veille de proximité : mode de défense ' + mode + '. Les alertes reçues figurent au journal.'
    if len(args) != 2 or args[0] != 'defense' or args[1] not in ('valider', 'officier', 'capitaine'):
        raise Interdit(AIDE)
    if not OP.capacite(c, c.capitaine['nom']):
        raise Interdit('Le commandant ne peut pas donner cette consigne.')
    mode = args[1]
    nom = c.postes.get('securite')
    if mode == 'officier' and (not nom or not OP.capacite(c, nom)):
        raise Interdit('Aucun officier de sécurité disponible pour recevoir cette délégation.')
    if nom and not _liaison(c, c.capitaine['nom'], nom):
        raise Interdit('La consigne doit être transmise à l’officier de sécurité.')
    from vaisseau.espace import PUPITRES
    note, _ = DP.rattacher(c, dict.fromkeys(PUPITRES, 'valider'), {}, dict.fromkeys(PUPITRES, H.instant(c)))
    note['modes']['defense'] = mode
    return 'Politique de défense : ' + mode + '. Aucun tir ordonné par cette seule consigne.'
