/* Naviguer par la même page au cours de l'escale et vérifier la commande émise. */
const {chromium}=require("playwright");
const assert=require("node:assert/strict");
const [port,mode]=process.argv.slice(2);
assert(["escale","penurie"].includes(mode) && /^\d+$/.test(port));
(async()=>{
  const b=await chromium.launch({executablePath:process.env.CHROMIUM || "/usr/bin/chromium"});
  try {
    const p=await b.newPage({viewport:{width:1600,height:1000},locale:"fr-FR"});
    const erreurs=[];
    p.on("pageerror",e=>erreurs.push(e.message));
    p.setDefaultTimeout(180000);
    const bouton=nom=>p.getByRole("button",{name:nom,exact:typeof nom==="string"});
    async function cliquer(cible) {
      const rep=p.waitForResponse(r=>r.request().method()==="POST" && r.url().endsWith("/commande"));
      await cible.click();
      const r=await rep;
      assert.equal(r.status(),200);
      await p.evaluate(()=>requete);
      await p.waitForFunction(()=>!occupe && !enfonce && !attente);
      return [await r.json(),r.request().postDataJSON()];
    }
    await p.goto("http://127.0.0.1:"+port+"/");
    await p.locator('[data-service="port"]').click();
    const [e]=await cliquer(bouton("Ouvrir l'atelier des drones"));
    assert(e.mission && e.atelier.a_quai);
    assert.deepEqual(e.atelier.drones.map(d=>[d.id,d.entretien]),[["dr-1",3],["dr-2",0]]);
    const service=bouton(/^Réparer et ravitailler · 3 composants$/);
    assert.equal(await service.count(),1);
    assert.equal(await p.getByText("Entretien à jour",{exact:true}).count(),1);
    await p.screenshot({path:mode+"-avant.png"});
    const [fin,ordre]=await cliquer(service);
    assert.equal(ordre.type,"atelier");
    assert.equal(ordre.faire,"entretenir");
    assert.equal(ordre.id,"dr-1");
    assert.equal(fin.instant,e.instant);
    assert.equal(fin.credits,e.credits);
    assert.equal(fin.mission.titre,e.mission.titre);
    console.log(b.version(),mode,ordre.id,fin.refus,fin.atelier.drones.map(d=>[d.id,d.etat,d.entretien]));
    if(mode==="penurie") {
      assert(fin.refus && fin.refus.includes("composant"));
      assert.deepEqual(e.atelier.drones,fin.atelier.drones);
      assert.equal(await p.locator("#avis-bord").innerText(),fin.refus);
    } else {
      assert.equal(fin.refus,null);
      assert.equal(fin.atelier.drones[0].entretien,0);
      assert.equal(fin.atelier.drones[0].etat,1000);
      assert.deepEqual(fin.atelier.drones[1],e.atelier.drones[1]);
      assert.equal(await service.count(),0);
      const [sauve]=await cliquer(p.locator("#sauver"));
      assert.equal(sauve.refus,null);
    }
    await p.screenshot({path:mode+"-apres.png"});
    assert.deepEqual(erreurs,[]);
  } finally {await b.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
