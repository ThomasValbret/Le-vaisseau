/* Ordres d'équipement. Copie jetable en vol de la recette de navigation. */
const {chromium} = require("playwright");
const assert = require("node:assert/strict"), path = require("node:path");
const [port, sortie] = process.argv.slice(2);
assert(/^\d+$/.test(port) && sortie);
(async () => {
  const b = await chromium.launch({executablePath:process.env.CHROMIUM || "/usr/bin/chromium"});
  try {
    const p = await b.newPage({viewport:{width:1600,height:1000},locale:"fr-FR"});
    const ordres = [], erreurs = [];
    p.setDefaultTimeout(240000);
    p.on("pageerror",e=>erreurs.push(e.message));
    p.on("request",r=>{if(r.method()==="POST") ordres.push(r.postDataJSON())});
    await p.goto("http://127.0.0.1:"+port+"/");
    const bouton = name => p.getByRole("button",{name,exact:true});
    const stable = () => p.waitForFunction(()=>!enfonce&&!occupe&&!attente);
    await bouton("Dossier de Maud").click();
    await bouton("Parler ou donner un ordre").click();
    await p.locator("#ordre-personnel:focus").waitFor();
    const debut = await p.evaluate(()=>etat.instant);
    const zone = p.locator("details").filter({has:p.locator('select[aria-label="Geste d’équipement"]')});
    const liste = zone.locator("select"), donner = bouton("Donner cet ordre");
    for (let i=1;i<=11;i++) {
      if (i===6) await p.locator("#vue3d").click();
      if (i>1) await p.locator("#suite").check();
      if (!await zone.evaluate(d=>d.open)) await zone.locator("summary").click();
      assert.equal(await liste.locator("option").count(),12);
      if(i===1) assert(await donner.isDisabled());
      await liste.selectOption({index:i});
      assert.equal(ordres.length,i-1);
      if (i===1 || i===7) {
        await donner.scrollIntoViewIfNeeded();
        await p.screenshot({path:path.join(sortie,"appuis-"+i+".png")});
      }
      const confirmation = p.waitForResponse(r=>r.request().method()==="POST" && r.url().endsWith("/commande"));
      await donner.click();
      const e = await (await confirmation).json();
      await stable();
      assert.equal(e.refus,null);
      assert.equal(e.instant,debut);
      const {type,action,nom,ordre,ensuite} = ordres.at(-1);
      assert.deepEqual([type,action,nom,ordre.quoi,ensuite],["homme","ordonner","Maud","equipement",i>1]);
      console.log(i,ordre);
    }
    const attendus = [
      "mettre les bottes magnétiques", "retirer les bottes magnétiques",
      "s’attacher au fauteuil", "entrer dans le caisson", "se détacher",
      ...["+X · vers poupe","−X · vers proue","+Y","−Y","+Z","−Z"]
         .map(face=>"orienter les pieds · "+face),
    ];
    const file = () => p.evaluate(() => {
      const g = etat.gens.find(x => x.nom==="Maud");
      return [g.ordre,...g.file];
    });
    assert.deepEqual(await file(), attendus);
    for (let i=1;i<attendus.length;i++)
      assert(await p.getByText(i+". "+attendus[i],{exact:true}).isVisible());
    await p.locator("#sauver").click();
    await stable();
    assert.equal(ordres.length,12);
    assert.equal(ordres.at(-1).type,"sauver");
    assert.match(await p.evaluate(()=>etat.console.at(-1)),/Partie sauvegardée/);
    await p.reload();
    await bouton("Dossier de Maud").waitFor();
    assert.deepEqual(await file(), attendus);
    assert.equal(ordres.length,12);
    assert.deepEqual(erreurs,[]);
    console.log(b.version(), "sauvegarde",debut);
  } finally {await b.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
