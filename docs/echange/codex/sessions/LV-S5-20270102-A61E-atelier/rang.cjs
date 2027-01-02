const {chromium}=require("playwright");
const assert=require("node:assert/strict");
const port=process.argv[2];
assert(/^\d+$/.test(port));
(async()=>{
  const b=await chromium.launch({executablePath:process.env.CHROMIUM || "/usr/bin/chromium"});
  try {
    const p=await b.newPage({viewport:{width:1600,height:1000},locale:"fr-FR"});
    p.setDefaultTimeout(180000);
    const erreurs=[];
    p.on("pageerror",e=>erreurs.push(e.message));
    async function clic(nom,faire) {
      const rep=p.waitForResponse(r=>r.request().method()==="POST" && r.url().endsWith("/commande"));
      await p.getByRole("button",{name:nom}).click();
      const r=await rep;
      assert.equal(r.status(),200);
      const demande=r.request().postDataJSON();
      assert.equal(demande.faire,faire);
      if(faire!=="montrer") assert.deepEqual([demande.id,demande.n],["dr-2",1]);
      await p.evaluate(()=>requete);
      await p.waitForFunction(()=>!occupe && !enfonce && !attente);
      const e=await r.json();
      assert.equal(e.refus,null);
      console.log(faire,demande.id,demande.n,e.instant,e.credits);
      return e;
    }
    await p.goto("http://127.0.0.1:"+port+"/");
    await p.locator('[data-service="port"]').click();
    const e=await clic("Ouvrir l'atelier des drones","montrer");
    assert.deepEqual(e.atelier.drones.map(d=>[d.id,d.n,d.reparer]),[["dr-2",1,181]]);
    await p.screenshot({path:"rang.png"});
    const repare=await clic(/^Réparer les pièces/,"reparer");
    assert.equal(repare.credits,e.credits-181);
    assert.equal(repare.atelier.drones[0].etat,1000);
    assert(repare.atelier.drones[0].entretien>0);
    const fin=await clic("Démonter","demonter");
    assert.equal(fin.atelier.drones.length,0);
    assert(fin.credits>repare.credits);
    assert.equal(fin.instant,e.instant);
    assert.deepEqual(erreurs,[]);
  } finally {await b.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
