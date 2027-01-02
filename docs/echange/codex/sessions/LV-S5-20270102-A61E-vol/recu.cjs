/* Découpage 10 puis 600 s. Après récupération, actualiser pendant un envoi métier. */
"use strict";
const {chromium}=require("playwright"), fs=require("node:fs"), assert=require("node:assert/strict");
const [port,cdp="0"]=process.argv.slice(2);
assert(/^\d+$/.test(port)&&/^\d+$/.test(cdp));
const url="http://127.0.0.1:"+port+"/", bureau=cdp!=="0";
(async()=>{
 const b=bureau ? await chromium.connectOverCDP("http://127.0.0.1:"+cdp,{noDefaults:true})
                : await chromium.launch({executablePath:process.env.CHROMIUM||"/usr/bin/chromium"});
 try {
  const p=bureau ? b.contexts()[0].pages().find(t=>t.url()===url)
                 : await b.newPage({viewport:{width:1480,height:940}});
  p.setDefaultTimeout(180000);
  const erreurs=[], posts=[];
  p.on("pageerror",e=>erreurs.push(e.message));
  const commande=r=>r.method()==="POST"&&r.url().endsWith("/commande");
  p.on("request",r=>{if(commande(r))posts.push(r.postDataJSON().type)});
  if(!bureau)await p.goto(url);
  const caler=async()=>{
    await p.waitForFunction(()=>typeof etat!=="undefined"&&etat?.mission&&!occupe&&!document.hidden);
    return p.evaluate(()=>({instant:etat.instant,revision:etat.revision,vitesse,sansTicket:ticketTemps==null,
      solde:derniereAvance,incertaine:avanceIncertaine,avis:document.getElementById("incertitude").hidden ?
       null:document.getElementById("ordres-perdus").innerText}));
  };
  const saisir=async ligne=>{
    const f=p.locator("#panneau-commandement .saisie input");
    await f.fill(ligne);
    await f.press("Enter");
    await p.evaluate(()=>requete);
  };
  assert.equal((await caler()).instant,21600);
  await p.evaluate(()=>demander(controleTemps("prendre")));
  await p.evaluate(()=>demander({type:"temps",secondes:10}));
  assert.equal((await caler()).instant,21610);
  await p.locator('[data-service="rapports"]').click();
  await p.getByRole("button",{name:"Convoquer pour un compte rendu",exact:true}).first().click();
  await p.evaluate(()=>requete);
  await saisir("etat");
  await saisir("jours 1");
  assert(await p.evaluate(()=>!!etat.refus));
  assert(!await p.locator("#avance-reste").isVisible());
  const debut=await caler();
  const longue=p.waitForRequest(r=>commande(r)&&r.postDataJSON().type==="temps");
  await p.evaluate(()=>{demander({type:"temps",secondes:600})});
  await longue;
  await p.waitForFunction(()=>!document.getElementById("traitement").hidden);
  assert(await p.evaluate(()=>occupe));
  const n=posts.length;
  await p.reload();
  const retour=await caler();
  console.log("solde",JSON.stringify(retour));
  assert.equal(posts.length,n);
  assert.equal(retour.revision,debut.revision+1);
  assert.equal(retour.instant,21660);
  assert.deepEqual(retour.solde,{demandees:600,jouees:50,restantes:550});
  assert(retour.sansTicket && !retour.vitesse && !retour.incertaine);
  assert(await p.locator("#avance-reste").isVisible());
  await p.screenshot({path:"recu.png"});
  const isole=await p.evaluate(async()=>{
    const r=await (await fetch("/etat")).json();
    return !r.avance && !r.ticket_temps && r.instant===etat.instant;
  });
  assert(isole);
  if(process.argv.includes("--reprendre")){
    await p.locator("#avance-reste").click();
    await p.evaluate(()=>requete);
    const fin=await caler();
    const serveur=fs.readFileSync("traitements.jsonl","utf8").trim().split("\n").map(x=>JSON.parse(x));
    const traitements=serveur.filter(t=>t.type==="temps");
    console.log("reprise explicite",JSON.stringify(fin));
    fs.writeFileSync("reste.json",JSON.stringify({debut,retour,isole,fin,posts,serveur,erreurs},null,2));
    await p.screenshot({path:"reste.png"});
    assert.deepEqual(traitements.map(t=>t.avance.demandees),[10,600,550]);
    assert(traitements[2].avance.jouees>0);
    assert.equal(fin.instant-retour.instant,traitements[2].avance.jouees);
    assert.equal(fin.solde.jouees,fin.instant-21610);
    assert.equal(fin.solde.demandees,600);
    assert.equal(fin.solde.jouees+fin.solde.restantes,600);
    assert.equal(fin.vitesse,0);
    assert.deepEqual(erreurs,[]);
    return;
  }
  // Un ordre émis, suivi d'une actualisation pendant le traitement. Ne pas réessayer.
  const envoi=p.waitForRequest(r=>commande(r)&&r.postDataJSON().type==="sauver");
  await p.locator("#sauver").click();
  await envoi;
  const statut=await p.locator("#file-ordres").innerText();
  assert.match(statut,/confirmation attendue/);
  await p.waitForFunction(()=>!document.getElementById("traitement").hidden);
  assert(await p.evaluate(()=>occupe));
  await p.reload();
  const suite=await caler();
  await p.waitForTimeout(1200);
  await p.screenshot({path:"incertitude.png"});
  const serveur=fs.readFileSync("traitements.jsonl","utf8").trim().split("\n").map(x=>JSON.parse(x));
  fs.writeFileSync("recu.json",JSON.stringify({debut,retour,isole,statut,suite,posts,serveur,erreurs},null,2));
  console.log("après émission",JSON.stringify(suite),posts);
  assert.equal(suite.instant,retour.instant);
  assert.equal(suite.revision,retour.revision+1);
  assert.equal(suite.solde,null);
  assert(suite.incertaine && !suite.vitesse && suite.sansTicket);
  assert.match(suite.avis||"",/Envoi sans confirmation/);
  assert(!await p.locator("#avance-reste").isVisible());
  assert.equal(posts.length,n+1);
  assert.equal(serveur.filter(t=>t.type==="sauver").length,1);
  assert.deepEqual(erreurs,[]);
 }finally{await b.close()}
})().catch(err=>{console.error(err);process.exitCode=1});
