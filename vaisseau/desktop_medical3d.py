"""Pupitre médical de la carrière, à côté de la toile 3D existante."""
from PySide6.QtWidgets import QWidget,QVBoxLayout,QHBoxLayout,QLabel,QGroupBox

def remplir(w,items):
    ancien=w.currentData();w.blockSignals(True);w.clear()
    for nom,k in items:w.addItem(nom,k)
    i=w.findData(ancien)
    if i>=0:w.setCurrentIndex(i)
    w.blockSignals(False)

class PanneauMedical(QWidget):
    def __init__(self,a):
        super().__init__();self.a=a
        l=QVBoxLayout(self)
        self.resume=QLabel();self.resume.setWordWrap(True);l.addWidget(self.resume)
        a.bouton(l,"Demander un rapport au médecin",self.demander)
        self.patients=a.liste(l,[])
        rang=QHBoxLayout();l.addLayout(rang)
        a.bouton(rang,"Attribuer un lit",lambda:self.aliter(True))
        a.bouton(rang,"Libérer le lit",lambda:self.aliter(False))
        g=QGroupBox("Pharmacie · stocks physiques");l.addWidget(g);p=QVBoxLayout(g)
        self.stocks=QLabel();self.stocks.setWordWrap(True);p.addWidget(self.stocks)
        self.choix=a.liste(p,[])
        self.nombre=a.nombre(p,"Quantité",1,1,10000,0)
        self.achat=a.bouton(p,"Commander à quai",self.commander)
        g=QGroupBox("Appareils et mesures");l.addWidget(g);p=QVBoxLayout(g)
        self.appareils=QLabel();self.appareils.setWordWrap(True);p.addWidget(self.appareils)
        self.poste=a.liste(p,[])
        a.bouton(p,"Localiser dans le volume",self.localiser)
        l.addStretch()
    def actualiser(self, d=None):
        self.setEnabled(bool(d))
        if not d:
            self.resume.setText("Pupitre disponible dans une carrière active.")
            self.stocks.clear()
            self.appareils.clear()
            for liste in (self.patients, self.choix, self.poste):
                remplir(liste, [])
            return
        i=d["infirmerie"]
        resume = ["Aucun rapport médical reçu. Demandez-le au médecin."]
        if d["source"]:
            resume = [f"Rapport de {d['source']} · jour {d['jour']}, {d['minute']//60:02} h {d['minute']%60:02} · {d['statut']}"]
            resume += [f"{p['nom']} · {p['ou']}, {p['jours']} j · visite jour {p['jour']}" for p in i["patients"]]
            resume += [f"{n} · {' ; '.join(x)}" for n, x in d["diagnostics"].items()]
            resume += [f"{n} · {avis['texte']}" for n, avis in d.get("avis_psychologiques", {}).items()]
        self.resume.setText("\n".join(resume))
        remplir(self.patients,[(p["nom"],p["nom"]) for p in i["patients"]])
        self.stocks.setText("\n".join(f"{s['nom']} · {s['utilisable']}/{s['nombre']} unités utilisables dans le relevé local" for s in d["stocks"]))
        remplir(self.choix, [(f"{s['nom']} · {s['prix']} crédits", s["id"]) for s in d["offre"]])
        self.achat.setEnabled(bool(d["offre"]))
        self.appareils.setText("\n".join(m["nom"]+" — "+("actif" if m["actif"] else "indisponible")+(" · occupé" if m.get("occupe") else "")+(f" · {m['mesure']['valeur']} {m['mesure']['unite']}" if "mesure" in m else "") for m in d["appareils"]) or ("Aucun appareil signalé dans ce rapport." if d["source"] else "État des appareils inconnu."))
        remplir(self.poste,[(m["nom"]+" "+str(m["case3d"]),m["id"]) for m in d["appareils"]])
    def demander(self):
        self.a.partie.agir({"type": "medical", "action": "rapport"})
    def commander(self):
        etat = self.a.partie.agir({"type": "medical", "action": "acheter", "objet": self.choix.currentData(),
                                  "nombre": int(self.nombre.value())})
        self.a.message.setText(etat["console"][-1])
    def aliter(self,lit):
        nom=self.patients.currentData()
        if not nom:raise ValueError("Aucun patient sélectionné.")
        self.a.partie.agir({"type": "homme", "action": "aliter", "nom": nom, "lit": lit})
    def localiser(self):
        d = self.a.etat_public.get("medical") or {}
        m = next((m for m in d.get("appareils", ()) if m["id"] == self.poste.currentData()), None)
        if not m:raise ValueError("Aucun emplacement communiqué.")
        case=tuple(m["case3d"])
        self.a.toile.mode="coupe";self.a.toile.selectionnee=case
        self.a.toile.niveau=case[self.a.toile.axe]
        self.a.toile.update()
