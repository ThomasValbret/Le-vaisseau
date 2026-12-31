"""Mises à jour de piste des salves du bord à l'horloge mondiale."""

from . import horloge as H, registre_spatial as RS, pistes_spatiales as PS
from . import liaisons as L, branle_bas as BR, operateurs as OP


def raccorder(c, fiche, lanceur):
    """Au lancement, rattacher un récepteur à sa coque émettrice."""
    if lanceur == 'bord' and (fiche['mode'] == 'contre' or fiche['etat'].get('guides', 0) > 0):
        fiche['liaison_pistes'] = {'coque': c.vie.get('generation_coque', 0), 'ondes': []}


def _en_vol(fiche):
    if fiche['mode'] == 'contre':
        return fiche['etat'] == 'actif'
    return not fiche.get('terminal') and bool(fiche['etat']['vivants'])


def _cible(fiche):
    return fiche['cible'] if fiche['mode'] == 'contre' else RS.cible_projectile(fiche)


def emettre(c):
    """Au début du pas, le pupitre transmet uniquement une mesure déjà acquise."""
    generation = c.vie.get('generation_coque', 0)
    destinataires = [f for f in RS.projectiles(c).values()
                     if (liaison := f.get('liaison_pistes')) is not None
                     and liaison['coque'] == generation and _en_vol(f)]
    if not destinataires or 'quarts' not in c.vie or not (portee := L.portee_radio(c)):
        return
    operateurs = BR.occupants(c)
    t = H.instant(c)
    source = RS.etat_cible(c, 'bord', t)
    if source is None:
        return
    for f in destinataires:
        operateur = operateurs.get('defense' if f['mode'] == 'contre' else 'tir')
        if not operateur or OP.capacite(c, operateur) <= 0:
            continue
        cible = _cible(f)
        piste = PS.lire(c, 'bord', cible)
        radio = f['liaison_pistes']
        precedente = (f.get('piste') or {}).get('instant', -1)
        if not piste or piste['v'] is None or not (
                max(precedente, radio.get('derniere_emission', -1)) < piste['instant'] <= t):
            continue
        radio['ondes'].append({'instant': t, 'p': list(source[0]), 'portee': portee,
                               'piste': piste, 'cible': cible, 'emetteur': operateur})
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
