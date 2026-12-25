"""Navigation héliocentrique : mêmes éphémérides que le monde stratégique.

Les coordonnées de Vol3D sont des mètres, les vitesses des m/s et les
dates des secondes inertielles. Les ports sont des points de rendez-vous
idéalisés, pas des surfaces de planète. Les anciens vols locaux restent
lisibles jusqu'à leur arrivée ; aucune position historique n'est inventée.
"""
from math import sqrt
from chantier.spatial3d import ZERO,add,sub,mul,norme,unit,dot,ChampCentral
from chantier import histoire as H
from societe import orbites as R

UA=149597870700.
MU_SOLEIL=1.3271244e20
R_SOLEIL=695700000.
CAPTURE_DISTANCE=1000.
CAPTURE_VITESSE=2.


class Navigation3D:
    def initialiser_navigation(self):
        self.repere="local"
        self.amarre=False

    def _ephemerides(self):
        # Les astres et les ports publics ne nécessitent pas la génération
        # de toute la société. Les habitats connus viennent du monde réel.
        return self.societe if self.societe is not None else {"graine":self.graine,"habitats":{}}

    def position_port(self,port,secondes=None):
        t=self.sim.vol.temps if secondes is None else secondes
        mois=R.mois_du_jour(1+t/86400)
        return mul(R.position(self._ephemerides(),port,mois),UA)

    def vitesse_port(self,port,secondes=None):
        t=self.sim.vol.temps if secondes is None else secondes
        mois=R.mois_du_jour(1+t/86400)
        return mul(R.vitesse(self._ephemerides(),port,mois),UA/(H.MOIS*86400))

    def placer_a_quai(self):
        """Contrainte d'amarrage explicite : suit l'astre sans brûler d'ergols."""
        v=self.sim.vol
        self.repere="solaire";self.amarre=True
        v.position=self.position_port(self.lieu)
        v._vitesse(self.vitesse_port(self.lieu))
        v.champ=None
        v.omega=v.alpha=v.acceleration=ZERO
        self.sim.arreter()

    def liberer(self):
        if self.mission:raise ValueError("Mission en cours : utilisez ses commandes de navigation")
        if not self.amarre:raise ValueError("Le vaisseau n'est pas amarré")
        self.amarre=False
        self.sim.vol.champ=ChampCentral(MU_SOLEIL,R_SOLEIL)
        self.sim.noter("Amarres larguées : vol libre.")

    def accoster(self):
        if self.mission:raise ValueError("Rejoignez le point de rendez-vous de la mission")
        if self.repere!="solaire":raise ValueError("Vol local : aucun quai dans ce référentiel")
        v=self.sim.vol
        if norme(sub(v.position,self.position_port(self.lieu)))>CAPTURE_DISTANCE or norme(sub(v.vitesse,self.vitesse_port(self.lieu)))>CAPTURE_VITESSE:
            raise ValueError("Hors enveloppe d'accostage : 1 km et 2 m/s relatifs")
        self.placer_a_quai()
        self.sim.noter("Accostage confirmé.")

    def cible_mobile(self):
        m=self.mission
        return bool(m and m.get("port_cible"))

    def actualiser_cible(self):
        if self.cible_mobile():
            self.mission["cible"]=self.position_port(self.mission["port_cible"])

    def vitesse_cible(self,secondes=None):
        if self.cible_mobile():return self.vitesse_port(self.mission["port_cible"],secondes)
        return ZERO

    def vitesse_relative(self):
        return sub(self.sim.vol.vitesse,self.vitesse_cible())

    def rendez_vous(self):
        self.actualiser_cible()
        return self.distance()<CAPTURE_DISTANCE and norme(self.vitesse_relative())<CAPTURE_VITESSE

    def point_guidage(self,acc):
        """Interception bornée, recalculée à chaque pas ; pas d'avance imposée."""
        v=self.sim.vol;m=self.mission
        self.actualiser_cible()
        cible=m["cible"]
        d=norme(sub(cible,v.position))
        # Au loin, viser l'astre à l'heure probable d'arrivée ; près du quai,
        # réduire l'avance et rejoindre sa vitesse, non le zéro héliocentrique.
        if self.cible_mobile():
            duree=min(120*86400,2*sqrt(d/max(acc,.0001)),d/500 if d else 0)
            cible=self.position_port(m["port_cible"],v.temps+duree)
        if self.repere=="solaire":
            a=mul(v.position,1/UA);b=mul(cible,1/UA)
            # Le détour est géométrique : ne jamais sélectionner le point
            # médian de la courbe lorsqu'il n'y a pas de Soleil à contourner.
            direct=sub(b,a);longueur=dot(direct,direct)
            if longueur:
                t=-dot(a,direct)/longueur
                if 0<t<1 and norme(add(a,mul(direct,t)))<R.SOLEIL:
                    _,courbe=R.tracer(a,b)
                    # Le point de contrôle est plus extérieur que la courbe.
                    cible=mul(courbe[1],UA)
        return cible

    def exporter_navigation(self):
        return {"repere":self.repere,"amarre":self.amarre}

    def importer_navigation(self,d):
        self.repere=d.get("repere","local")
        self.amarre=bool(d.get("amarre",False))
