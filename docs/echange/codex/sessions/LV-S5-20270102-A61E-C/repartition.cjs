/* Copie isolée en vol, démarrée depuis la sauvegarde du parcours Web. */
const {chromium}=require("playwright");
const assert=require("node:assert/strict");
const path=require("node:path");
const [port,sortie]=process.argv.slice(2);
assert(/^\d+$/.test(port)&&sortie);
(async()=>{
  const b=await chromium.launch({executablePath:process.env.CHROMIUM || "/usr/bin/chromium"});
  try {
    const p=await b.newPage({viewport:{width:1600,height:1000},locale:"fr-FR"});
    p.setDefaultTimeout(300000);
    const url="http://127.0.0.1:"+port+"/";
    const clic=async loc=>{
      await loc.click();
      await p.waitForTimeout(500);
      await p.waitForFunction(()=>!occupe && !enfonce);
    };
    const lire=()=>p.evaluate(()=>({instant:etat.instant,nom:etat.capitaine,travail:etat.travail,planning:etat.organisation.planning,veille:etat.organisation.veille}));
    await p.goto(url);
    await clic(p.locator('[data-service="travail"]'));
    const avant=await lire();
    await clic(p.getByRole("button",{name:"Heures et besoins",exact:true}));
    const recu=p.waitForResponse(r=>r.url()===url+"commande" && r.request().postDataJSON().action==="accepter");
    await clic(p.getByRole("button",{name:"Accepter la répartition du second",exact:true}));
    const reponse=await (await recu).json();
    console.log("Réponse",reponse.refus,reponse.console.at(-1));
    const apres=await lire();
    assert.equal(apres.instant,avant.instant);
    assert.equal(apres.nom,avant.nom);
    assert.deepEqual(apres.planning,avant.planning);
    assert.deepEqual(apres.veille,avant.veille);
    console.log("Tâches affichées",apres.travail.length,"Tableau changé",JSON.stringify(avant.travail)!==JSON.stringify(apres.travail));
    await p.mouse.move(2,3);
    await p.waitForTimeout(500);
    await p.screenshot({path:path.join(sortie,"delegation.png")});
    assert.equal(reponse.refus,null);
    await clic(p.locator("#sauver"));
    assert.equal(await p.evaluate(()=>etat.refus),null);
    console.log("Sauvegarde confirmée",await p.evaluate(()=>etat.console.at(-1)));
  } finally {await b.close()}
})().catch(e=>{console.error(e);process.exitCode=1;});
