/* Qt WebEngine de laboratoire. La fenêtre et la carrière existent déjà. */
const {chromium}=require("playwright");
const assert=require("node:assert/strict"),path=require("node:path");
const [port,inspection,dossier,mode]=process.argv.slice(2);
assert(/^\d+$/.test(port) && /^\d+$/.test(inspection) && ["reference","focus"].includes(mode));
(async()=>{
  const b=await chromium.connectOverCDP("http://127.0.0.1:"+inspection,{noDefaults:true});
  try {
    const p=b.contexts()[0].pages().find(p=>p.url()==="http://127.0.0.1:"+port+"/");
    assert(p,"Fenêtre Qt locale attendue");
    const post=[],erreurs=[];
    p.on("request",r=>{if(r.method()==="POST") post.push(r.url())});
    p.on("pageerror",e=>erreurs.push(e.message));
    p.setDefaultTimeout(150000);
    const bouton=name=>p.getByRole("button",{name,exact:true});
    await p.locator(".briefing").waitFor();
    const lire=()=>p.evaluate(()=>[etat.instant,choisi,document.activeElement.tagName,document.activeElement.id,
      document.activeElement.matches("button")?document.activeElement.innerText:"",etage,document.getElementById("panneau").scrollTop]);
    const stable=()=>p.waitForFunction(()=>!occupe&&!enfonce&&!attente);
    console.log(mode,b.version(),await lire());
    await bouton("Dossier de Lin").focus();
    await p.keyboard.press("Enter");
    await p.locator("#panneau[data-rubrique=dossier]").waitFor();
    await stable();
    const fiche=await lire();
    console.log("fiche",fiche);
    if(mode==="focus") {
      assert.equal(fiche[3],"panneau");assert.equal(fiche[6],0);
      await p.keyboard.press("Enter");
    }
    await bouton("Parler ou donner un ordre").focus();
    await p.keyboard.press("Enter");
    await p.locator("#panneau[data-rubrique=commandement]").waitFor();
    await stable();
    const retour=await lire();
    console.log("retour",retour);
    if(mode==="focus") assert.equal(retour[3],"ordre-personnel");
    else {
      await bouton("Parler et ordonner").focus();
      await p.keyboard.press("Enter");
    }
    await p.locator("#ordre-personnel:focus").waitFor();
    assert.equal(await p.getByLabel("Membre de l’équipage",{exact:true}).inputValue(),"Lin");
    await p.keyboard.press("PageUp");
    const apres=await lire();
    console.log("PageUp",apres,post,erreurs);
    assert.equal(apres[5],fiche[5]+1);
    assert.equal(apres[0],21600);
    assert.deepEqual(post,[]);
    assert.deepEqual(erreurs,[]);
    await p.screenshot({path:path.join(dossier,"qt-"+mode+".png")});
    await p.locator("#accueilBouton").click();
    await bouton("Quitter").click();
    await bouton("Fermer le jeu").click();
  } finally {await b.close();}
})().catch(e=>{console.error(e);process.exitCode=1});
