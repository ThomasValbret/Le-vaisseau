/* Le dossier ne doit pas recevoir le focus par rang sur une autre commande. */
const {chromium} = require("playwright");
const assert = require("node:assert/strict");
const path = require("node:path");
const [port, dossier] = process.argv.slice(2);
assert(/^\d+$/.test(port) && dossier);
(async()=>{
  const b = await chromium.launch({executablePath:process.env.CHROMIUM || "/usr/bin/chromium"});
  try {
    const p = await b.newPage({viewport:{width:1600,height:1000},locale:"fr-FR"});
    const requetes = [];
    p.on("request",r=>{if(r.method()==="POST") requetes.push(r.url())});
    p.setDefaultTimeout(240000);
    await p.goto("http://127.0.0.1:"+port+"/");
    const onglet = s => p.locator('[data-service="'+s+'"]').first();
    await onglet("commandement").waitFor();
    const debut = await p.evaluate(()=>etat.instant);
    for(const nom of ["Maud","Lin"]){
      await onglet("commandement").click();
      const portrait = p.getByRole("button",{name:"Dossier de "+nom,exact:true});
      if(nom==="Lin") {await portrait.focus();await p.keyboard.press("Enter");}
      else await portrait.click();
      await p.locator('#panneau[data-rubrique=dossier]').waitFor();
      await p.mouse.move(2,3);
      await p.waitForTimeout(500);
      const sortie = await p.evaluate(()=>{
        const panneau = document.getElementById("panneau"), actif = document.activeElement;
        return {haut:panneau.scrollTop,nom:choisi,instant:etat.instant,
          bouton:actif.matches("button")?actif.textContent.trim():null};
      });
      console.log(nom,sortie);
      await p.screenshot({path:path.join(dossier,"dossier-"+nom+".png")});
      assert.equal(sortie.nom,nom);
      assert.equal(sortie.instant,debut);
      assert.deepEqual(requetes,[]);
      assert.equal(sortie.bouton,null);
      assert.equal(sortie.haut,0);
    }
  } finally {await b.close()}
})().catch(e=>{console.error(e);process.exitCode=1;});
