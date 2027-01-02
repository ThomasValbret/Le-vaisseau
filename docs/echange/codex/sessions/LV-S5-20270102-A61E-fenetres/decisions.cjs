/* S5 · Deux pages sur un seul serveur local. Copies de carrière de recette uniquement. */
const { chromium } = require("playwright");
const assert = require("node:assert/strict");
const path = require("node:path");
const [port, sortie, inspection] = process.argv.slice(2);
assert(/^\d+$/.test(port) && sortie && (!inspection || /^\d+$/.test(inspection)));
const url = "http://127.0.0.1:" + port + "/";
const bouton = (page, nom) => page.getByRole("button", {name:nom, exact:true});
const lire = page => page.evaluate(() => ({
  instant:etat.instant, titre:etat.mission?.titre, question:etat.decision?.texte,
  refus:etat.refus, alerte:!document.querySelector("#avis-bord").hidden, accueil:!!etat.accueil,
  messages:etat.console.filter(m=>m.startsWith("Partie sauvegardée")).length,
}));
async function clic(page, cible) {
  const reponse = page.waitForResponse(r=>r.request().method()==="POST" && r.url().endsWith("/commande"));
  await cible.click();
  const r = await reponse;
  assert.equal(r.status(),200);
  await page.evaluate(()=>requete);
  await page.waitForFunction(()=>!occupe && !enfonce && !attente);
  return lire(page);
}
(async()=>{
  const b = await chromium.launch({executablePath:process.env.CHROMIUM || "/usr/bin/chromium"});
  let qt;
  try {
    const ouvrir = async()=>{
      const p=await b.newPage({viewport:{width:1600,height:1000},locale:"fr-FR"});
      await p.goto(url,{timeout:240000});
      return p;
    };
    if (inspection) qt=await chromium.connectOverCDP("http://127.0.0.1:"+inspection,{noDefaults:true});
    const a=await ouvrir(), d=qt?qt.contexts()[0].pages().find(p=>p.url()===url):await ouvrir();
    const erreurs=[], posts=[];
    for (const p of [a,d]) {
      p.setDefaultTimeout(240000);
      p.on("pageerror",e=>erreurs.push(e.message));
      p.on("request",r=>{if(r.method()==="POST" && r.url().endsWith("/commande")) posts.push(r.postDataJSON().type)});
      await p.locator("#decision .choix button:enabled").first().waitFor();
    }
    const avant=await lire(a);
    assert.deepEqual(avant,await lire(d));
    if(qt) assert.match(await d.evaluate(()=>navigator.userAgent), /QtWebEngine/);
    assert.equal(avant.titre,"Quarantaine");
    assert.equal(avant.instant,777600);
    console.log("Hôtes",b.version(),await d.evaluate(()=>navigator.userAgent),avant.titre,avant.instant);
    for(const p of [a,d]) {
      await p.locator("#vue3d").click();
      await p.locator("#vue2d").click();
      assert.deepEqual(avant,await lire(p));
    }
    assert.deepEqual(posts,[]);
    await clic(d,d.locator("#accueilBouton"));
    await bouton(d,"Charger").click();
    await d.locator("#fichier").fill("temoin.json");
    const apres=await clic(d,bouton(d,"Reprendre"));
    assert.equal(apres.titre,"Témoin à faire sortir");
    assert.equal(apres.instant,1123200);
    assert(apres.question && apres.question!==avant.question);
    assert.deepEqual(await lire(a),avant);
    const choix=a.locator("#decision .choix button:enabled").first();
    await choix.scrollIntoViewIfNeeded();
    await a.screenshot({path:path.join(sortie,"avant.png")});
    const retard=await clic(a,choix);
    console.log("Décision de l'ancienne fenêtre",retard.titre,retard.refus,
                "question inchangée",apres.question===retard.question, "temps",apres.instant,retard.instant);
    await a.screenshot({path:path.join(sortie,"retour.png")});
    assert(retard.refus && retard.alerte);
    assert.equal(retard.question,apres.question);
    assert.equal(retard.instant,apres.instant);
    assert.equal(retard.titre,apres.titre);
    const premiere=await clic(d,d.locator("#sauver"));
    assert.equal(premiere.refus,null);
    assert.equal(premiere.messages,1);
    const seconde=await clic(a,a.locator("#sauver"));
    assert(seconde.refus && seconde.alerte);
    assert.equal(seconde.messages,1);
    assert.equal(seconde.question,apres.question);
    assert.equal(seconde.instant,apres.instant);
    const decision=await clic(a,a.locator("#decision .choix button:enabled").first());
    assert.equal(decision.refus,null);
    assert.notEqual(decision.question,apres.question);
    const ancien=await clic(d,d.locator("#decision .choix button:enabled").first());
    assert(ancien.refus && ancien.alerte);
    assert.equal(ancien.question,decision.question);
    assert.equal(ancien.instant,decision.instant);
    await d.screenshot({path:path.join(sortie,"decision.png")});
    const sauvegarde=await clic(d,d.locator("#sauver"));
    assert.equal(sauvegarde.refus,null);
    assert.equal(sauvegarde.messages,2);
    assert.deepEqual(erreurs,[]);
    assert.deepEqual(posts,["partie","partie","ligne","sauver","sauver","ligne","ligne","sauver"]);
    console.log("Une seule décision, deux sauvegardes volontaires, même instant après refus",sauvegarde.instant,posts);
    if(qt){
      await clic(d,d.locator("#accueilBouton"));
      await bouton(d,"Quitter").click();
      await bouton(d,"Fermer le jeu").click();
    }
  } finally {await qt?.close();await b.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
