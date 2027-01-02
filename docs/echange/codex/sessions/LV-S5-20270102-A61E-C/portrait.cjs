/* Contrôle par les actions de lecture de la page, sur les deux parties de portrait.py. */
const {chromium} = require("playwright");
const assert = require("node:assert/strict");
const path = require("node:path");
const [mode, port, sortie] = process.argv.slice(2);
assert(["titulaire","releve"].includes(mode) && /^\d+$/.test(port));
async function controle(b) {
  const page = await b.newPage({viewport:{width:1600,height:1000},locale:"fr-FR"});
  const erreurs = [];
  page.on("pageerror", e => erreurs.push(e.message));
  page.setDefaultTimeout(300000);
  const clic = async touche => {
    await touche.click();
    await page.waitForTimeout(300);
    await page.waitForFunction(()=>!enfonce && !occupe);
  };
  const capturer = async nom=>{
    await page.mouse.move(2,3);
    await page.waitForTimeout(400);
    await page.screenshot({path:path.join(sortie,mode+"-"+nom+".png")});
  };
  await page.goto("http://127.0.0.1:"+port+"/");
  const lin=page.locator('.portraits [aria-label="Dossier de Lin"]');
  await lin.waitFor();
  const etatLu=()=>page.evaluate(()=>({instant:etat.instant,documents:etat.journal,
    dossier:etat.gens.find(g=>g.nom==="Lin").dossier,capitaine:etat.capitaine}));
  const avant=await etatLu();
  const attendu=mode==="titulaire";
  const citation=avant.dossier.decouvert.find(x=>x.sujet==="parcours");
  assert.equal(!!citation,attendu);
  await clic(lin);
  const h3=page.locator("#panneau h3").filter({hasText:"Formations validées"}).first();
  await h3.evaluate(h=>h.scrollIntoView({block:"start"}));
  if(attendu)assert((await page.locator("#panneau").innerText()).includes(citation.texte));
  await capturer("dossier");
  await clic(page.locator('[data-service="rapports"]'));
  await clic(page.getByRole("button",{name:"Consulter les pièces reçues"}));
  await page.getByLabel("Dossier à consulter").selectOption("confidences");
  await page.waitForFunction(()=>!occupe && etat.archives?.service==="confidences");
  const total=await page.evaluate(()=>etat.archives.total);
  assert.equal(total,Number(attendu));
  if(attendu) {
    await clic(page.getByRole("button",{name:"Lire",exact:true}).first());
    assert((await page.locator("#panneau").innerText()).includes(citation.texte));
  }
  await page.getByLabel("Dossier à consulter").evaluate(s=>s.scrollIntoView({block:"start"}));
  await capturer("archives");
  assert.deepEqual(await etatLu(),avant);
  assert.deepEqual(erreurs,[]);
  console.log(mode,avant.capitaine,avant.instant,total);
}
(async()=>{
  const b=await chromium.launch({executablePath:process.env.CHROMIUM || "/usr/bin/chromium"});
  try {await controle(b);} finally {await b.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
