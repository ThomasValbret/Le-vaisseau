/* Contrôle de lecture à partir de la campagne Web en vol, après temps.py. */
const {chromium} = require("playwright");
const assert = require("node:assert/strict");
const path = require("node:path");
const [port, sortie] = process.argv.slice(2);
assert(/^\d+$/.test(port) && sortie);
(async () => {
  const b = await chromium.launch({executablePath:process.env.CHROMIUM || "/usr/bin/chromium"});
  try {
    const p = await b.newPage({viewport:{width:1600,height:1000},locale:"fr-FR"});
    const erreurs = [];
    p.on("pageerror", e => erreurs.push(e.message));
    p.setDefaultTimeout(180000);
    const url = "http://127.0.0.1:"+port+"/";
    await p.goto(url);
    const bouton = name => p.getByRole("button",{name,exact:true}).first();
    await p.locator('[popovertarget="services"]').click();
    await bouton("Monde connu").click();
    const lire = () => p.evaluate(()=>({instant:etat.instant,mission:etat.mission?.titre,
      credits:etat.credits,journal:etat.journal,capitaine:etat.capitaine}));
    const avant = await lire();
    for(const [cmd, lib] of [["evenements","Événements"],["organisations","Organisations"],["personnalites","Personnalités"],["depeches","Dépêches"]]){
      const retour = p.waitForResponse(r => r.url()===url+"commande" && r.request().postDataJSON().ligne===cmd);
      await bouton(lib).click();
      const etatLu = await (await retour).json();
      await p.waitForFunction(()=>!occupe && !enfonce);
      const texte = etatLu.console.at(-1);
      console.log(cmd, etatLu.refus, texte?.slice(0,125), "journal",avant.journal.length, etatLu.journal.length);
      assert.equal(etatLu.refus,null);
      assert(texte && (await p.locator("#panneau").textContent()).includes(texte.trim().slice(0,35)));
      await p.mouse.move(2,3);
      await p.waitForTimeout(300);
      await p.screenshot({path:path.join(sortie,cmd+".png")});
      assert.deepEqual(await lire(),avant);
    }
    assert.deepEqual(erreurs,[]);
  } finally { await b.close(); }
})().catch(e=>{console.error(e);process.exitCode=1;});
