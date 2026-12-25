"""Nutrition native 3D : une seule faim et les réserves du catalogue historique.

Les rations réellement consommées au point de service alimentent les
réserves. Aucun appel à repas.avancer, aucune distribution à distance.
Les valeurs sont des conventions de jeu, non un modèle médical.
"""
from .repas import NUTRIMENTS,HORAIRES


def reserves_initiales():return {k:f["reserve"] for k,f in NUTRIMENTS.items()}
def carences_initiales():return dict.fromkeys(NUTRIMENTS,0.)


def bilan(v,dt,apport=0.):
    effort=1.3 if v.tache in ("réparer","éteindre","reparation","incendie") else 1.
    for k,f in NUTRIMENTS.items():
        besoin=dt/86400*(effort if k in ("energie","proteines","sodium") else 1.)
        delta=apport-besoin
        if delta>=0:
            v.reserves[k]=min(f["reserve"],v.reserves[k]+delta)
            v.carences[k]=max(0.,v.carences[k]-12*delta)
        else:
            puise=min(v.reserves[k],-delta);v.reserves[k]-=puise
            v.carences[k]=min(100.,v.carences[k]+12*(-delta-puise))


def dose(v,k,n):
    v.reserves[k]=min(NUTRIMENTS[k]["reserve"],v.reserves[k]+n)
    v.carences[k]=max(0.,v.carences[k]-12*n)


def creneau(temps):
    minute=(temps/60)%1440
    return next((k for k,h in HORAIRES.items() if h<=minute<h+120),None)
