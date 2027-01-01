"""Mises à jour de piste émises à la date du monde."""

from functools import cache

from . import horloge as H, registre_spatial as RS, pistes_spatiales as PS
from . import liaisons as L, branle_bas as BR, operateurs as OP


def raccorder(c, fiche, lanceur):
    """Au lancement, rattacher un récepteur à sa coque émettrice."""
    if fiche['mode'] != 'contre' and fiche['etat'].get('guides', 0) <= 0:
        return
    if lanceur == 'bord':
        fiche['liaison_pistes'] = {'coque': c.vie.get('generation_coque', 0), 'ondes': []}
    elif lanceur and (coque := _coque_automatisee(c, lanceur)):
        fiche['liaison_pistes'] = {'navire': lanceur, 'coque': coque['id'], 'ondes': []}


def _coque_automatisee(c, lanceur):
    from societe import coques
    from . import tirs_directs as TD

    q = TD.coque(c, lanceur)
    if q is not None and coques.axe(q, 'automatisation') >= coques.SEUL:
        return q
    return None


def _portee_tiers(c, lanceur, coque):
    from objets.catalogue import OBJETS
    from . import chantier_naval as CN

    q = _coque_automatisee(c, lanceur)
    if q is None or q['id'] != coque:
        return 0
    v = CN.dessiner(c.societe, c.bord.monde, q)
    if not v.nombre('transmissions') or not v.nombre('automate'):
        return 0
    bilan = v.bilan()
    if bilan['energie_produite'] < bilan['energie_utilisee'] - bilan['energie_reglable']:
        return 0
    savoirs = CN.sues(c.societe, c.bord.monde, q)
    radio = OBJETS['radio_sautante']
    if not radio.ouvert(savoirs):
        radio = OBJETS['poste_radio']
    return radio.ameliorees(savoirs)['portee'] * 1000


def _en_vol(fiche):
    if fiche['mode'] == 'contre':
        return fiche['etat'] == 'actif'
    return not fiche.get('terminal') and bool(fiche['etat']['vivants'])


def _cible(fiche):
    return fiche['cible'] if fiche['mode'] == 'contre' else RS.cible_projectile(fiche)


def emettre(c):
    """Un pupitre ou l'automate d'une coque sans équipage transmet sa mesure."""
    t = H.instant(c)

    @cache
    def emission(lanceur, coque, pupitre):
        if lanceur == 'bord':
            if coque != c.vie.get('generation_coque', 0) or 'quarts' not in c.vie:
                return None
            emetteur = BR.occupants(c).get(pupitre)
            if not emetteur or OP.capacite(c, emetteur) <= 0:
                return None
            portee = L.portee_radio(c)
        else:
            emetteur = coque
            portee = _portee_tiers(c, lanceur, coque)
        if portee and (source := RS.etat_cible(c, lanceur, t)):
            return emetteur, portee, source[0]
        return None

    for f in RS.projectiles(c).values():
        radio = f.get('liaison_pistes')
        if not radio or not _en_vol(f):
            continue
        lanceur = radio.get('navire', 'bord')
        cible = _cible(f)
        piste = PS.lire(c, lanceur, cible)
        precedente = (f.get('piste') or {}).get('instant', -1)
        if not piste or piste['v'] is None or not (
                max(precedente, radio.get('derniere_emission', -1)) < piste['instant'] <= t):
            continue
        moyen = emission(lanceur, radio['coque'], 'defense' if f['mode'] == 'contre' else 'tir')
        if moyen is None:
            continue
        emetteur, portee, position = moyen
        radio['ondes'].append({'instant': t, 'p': list(position), 'portee': portee,
                               'piste': piste, 'cible': cible, 'emetteur': emetteur})
        radio['derniere_emission'] = piste['instant']


def recevoir(c, fin):
    """Après le déplacement, l'onde livre sa piste au récepteur enregistré."""
    for f in RS.projectiles(c).values():
        liaison = f.get('liaison_pistes')
        if not liaison or not liaison['ondes']:
            continue
        if not _en_vol(f):
            liaison['ondes'].clear()
            continue
        if f['instant'] != fin:
            continue
        cible = _cible(f)
        en_vol = []
        for onde in liaison['ondes']:
            if onde['cible'] != cible or onde['piste']['instant'] <= (f.get('piste') or {}).get('instant', -1):
                continue
            etat = L.etat_onde_radio(onde, f['p'], fin)
            if etat == 'en vol':
                en_vol.append(onde)
            elif etat == 'reçue':
                f['piste'] = onde['piste']
                f['reception_piste'] = {'instant': fin, 'emission': onde['instant'],
                                         'emetteur': onde['emetteur'], 'cible': cible}
        liaison['ondes'] = en_vol
