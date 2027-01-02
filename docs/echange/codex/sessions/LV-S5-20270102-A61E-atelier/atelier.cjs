/* Contrôle de la table réelle à partir des deux sauvegardes de placer.py. */
const {chromium}=require("playwright");
const assert=require("node:assert/strict");
const [port,mode]=process.argv.slice(2);
assert(["port","vol"].includes(mode) && /^\d+$/.test(port));
(async()=>{
  const b=await chromium.launch({executablePath:process.env.CHROMIUM || "/usr/bin/chromium"});
  try {
    const p=await b.newPage({viewport:{width:1600,height:1000},locale:"fr-FR"});
    const erreurs=[];
    p.on("pageerror",e=>erreurs.push(e.message));
    p.setDefaultTimeout(240000);
    const bouton=nom=>p.getByRole("button",{name:nom,exact:typeof nom==="string"});
    const vue=()=>p.evaluate(()=>({instant:etat.instant,credits:etat.credits,refus:etat.refus,
      mission:etat.mission?.titre,atelier:etat.atelier}));
    async function clic(cible,faire) {
      const rep=p.waitForResponse(r=>r.request().method()==="POST" && r.url().endsWith("/commande"));
      await cible.click();
      const r=await rep;
      assert.equal(r.status(),200);
      const demande=r.request().postDataJSON();
      assert.equal(demande.type,"atelier");
      assert.equal(demande.faire,faire);
      await p.evaluate(()=>requete);
      await p.waitForFunction(()=>!occupe && !enfonce && !attente);
      const e=await vue();
      assert.equal(e.refus,null);
      assert.equal(e.instant,depart.instant);
      assert.equal(e.mission,depart.mission);
      return [e,demande];
    }
    await p.goto("http://127.0.0.1:"+port+"/");
    const onglet=p.locator('[data-service="port"]');
    await onglet.waitFor();
    const depart=await vue();
    assert.equal(!!depart.mission,mode==="vol");
    await onglet.click();
    const [e]=await clic(bouton("Ouvrir l'atelier des drones"),"montrer");
    const a=e.atelier;
    assert.equal(a.a_quai,mode==="port");
    assert.equal(a.drones.length,1);
    const d=a.drones[0];
    assert(d.etat<1000 && d.reparer>0 && d.nom==="Dogue");
    const pieces=bouton(/^Réparer les pièces/), demonter=bouton("Démonter");
    assert.equal(await pieces.isEnabled(),a.a_quai);
    assert.equal(await demonter.isEnabled(),a.a_quai);
    assert.equal(await bouton(/^Réparer et ravitailler/).count(),Number(d.entretien>0 && d.id!=null));
    if(d.id!=null && mode==="vol"){
      assert.equal(d.entretien,null);
      assert.equal(await p.getByText("Devis d’entretien indisponible",{exact:true}).count(),1);
    }
    await p.screenshot({path:mode+".png"});
    console.log("Atelier",b.version(),mode,depart.instant,d.n,d.id,d.etat,d.reparer,d.entretien);
    function verifierCible(demande) {
      assert.equal(demande.n,d.n);
      if(d.id!=null) assert.equal(demande.id,d.id);
    }
    if(mode==="port"){
      const [repare,ordre]=await clic(pieces,"reparer");
      verifierCible(ordre);
      assert.equal(repare.credits,e.credits-d.reparer);
      assert.equal(repare.atelier.drones[0].etat,1000);
      assert.equal(await pieces.count(),0);
      const [fin,retrait]=await clic(demonter,"demonter");
      verifierCible(retrait);
      assert.equal(fin.atelier.drones.length,0);
      assert(fin.credits>repare.credits);
      assert.deepEqual(fin.atelier.plans,a.plans);
      console.log("Crédits",e.credits,repare.credits,fin.credits);
    } else {
      const [plan]=await clic(p.locator("#at-grille").getByRole("button",{name:"Ouvrir",exact:true}),"ouvrir");
      assert.equal(plan.atelier.plan.nom,"Dogue");
      assert(await bouton("Construire").isDisabled());
      assert.equal(plan.credits,e.credits);
      assert.deepEqual(plan.atelier.drones,a.drones);
      await p.screenshot({path:"plan-vol.png"});
    }
    await clic(bouton("Revenir à bord"),"fermer");
    assert(await p.locator("#atelier").isHidden());
    assert.deepEqual(erreurs,[]);
    console.log("Retour à bord",mode,depart.instant);
  } finally {await b.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
