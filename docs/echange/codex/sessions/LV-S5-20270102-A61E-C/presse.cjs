/* Jeu extrait lancé avec la sauvegarde de presse.py. Consultation seulement. */
const {chromium} = require("playwright");
const assert = require("node:assert/strict");
const path = require("node:path");
const [port, sortie] = process.argv.slice(2);
assert(/^\d+$/.test(port) && sortie);
(async () => {
  const b = await chromium.launch({executablePath:process.env.CHROMIUM || "/usr/bin/chromium"});
  try {
    const p = await b.newPage({viewport:{width:1600,height:1000},locale:"fr-FR"});
    const requetes = [], erreurs = [];
    p.on("pageerror", e => erreurs.push(e.message));
    p.on("request", r => { if(r.method()==="POST") requetes.push(r.url()); });
    p.setDefaultTimeout(180000);
    await p.goto("http://127.0.0.1:"+port+"/");
    const onglet = p.locator('[data-service="port"]').first();
    await onglet.waitFor();
    const lire = () => p.evaluate(()=>({instant:etat.instant,credits:etat.credits,
      journal:etat.journal,port:etat.port.amenagements}));
    const avant = await lire();
    const presse = avant.port.choix.find(e=>e.id==="presse_reprise");
    await onglet.click();
    await p.locator("#panneau summary").filter({hasText:/^Installer \(/}).first().click();
    const fiche = p.locator("#panneau details[open] summary").filter({hasText:presse.nom}).first();
    await fiche.click();
    const texte = await fiche.locator("..").innerText();
    assert(texte.includes(presse.technique.dimensions_cm.join(" × ")));
    assert(texte.includes(presse.technique.cycle.composants+" composants en "+presse.technique.cycle.heures+" h"));
    assert(texte.includes("production non vérifiées"));
    const installer = fiche.locator("../..").getByRole("button").first();
    assert.equal(await installer.isDisabled(),Boolean(presse.refus || presse.prix>avant.credits));
    await fiche.evaluate(s=>s.scrollIntoView({block:"center"}));
    await p.mouse.move(2,3);
    await p.waitForTimeout(600);
    await p.screenshot({path:path.join(sortie,"presse.png")});
    assert.deepEqual(await lire(),avant);
    assert.deepEqual(requetes,[]);
    assert.deepEqual(erreurs,[]);
    console.log(texte, "Installation grisée",await installer.isDisabled());
  } finally { await b.close(); }
})().catch(e=>{console.error(e);process.exitCode=1;});
