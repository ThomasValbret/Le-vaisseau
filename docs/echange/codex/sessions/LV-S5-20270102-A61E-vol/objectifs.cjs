/* Étude S5 séparée. Serveur neuf à 21 600 s. Aucun ajout au menu du jeu. */
"use strict";
const {chromium}=require("playwright"), fs=require("node:fs"), assert=require("node:assert/strict");
const [port,cdp,heures]=process.argv.slice(2);
assert(/^\d+$/.test(port)&&/^\d+$/.test(cdp)&&["12","24","48"].includes(heures));
const url="http://127.0.0.1:"+port+"/", bureau=cdp!=="0", cible=Number(heures)*3600;
(async()=>{
 const b=bureau ? await chromium.connectOverCDP("http://127.0.0.1:"+cdp,{noDefaults:true})
                : await chromium.launch({executablePath:process.env.CHROMIUM||"/usr/bin/chromium"});
 try{
  const p=bureau ? b.contexts()[0].pages().find(t=>t.url()===url)
                 : await b.newPage({viewport:{width:1480,height:940}});
  p.setDefaultTimeout(120000);
  const erreurs=[], posts=[];
  p.on("pageerror",e=>erreurs.push(e.message));
  p.on("request",r=>{
    if(r.method()==="POST"&&r.url().endsWith("/commande")&&r.postDataJSON().type==="temps")
      posts.push(r.postDataJSON().secondes);
  });
  if(!bureau)await p.goto(url);
  await p.waitForFunction(()=>typeof etat!=="undefined"&&etat?.mission&&!occupe&&!document.hidden);
  const initial=await p.evaluate(()=>etat.instant);
  assert.equal(initial,21600);
  // Appel du réglage partagé sans modifier les commandes, les pas ou les seuils.
  await p.evaluate(v=>regler(v),cible);
  await p.waitForFunction(v=>vitesse===v,cible);
  const debut=await p.evaluate(()=>cadence.debut);
  await p.waitForTimeout(5000);
  const affichage=await p.locator("#debit").innerText();
  await p.screenshot({path:"debit.png"});
  const marche=await p.evaluate(()=>vitesse);
  if(marche)await p.locator('#temps button[aria-label="Pause"]').click();
  await p.evaluate(()=>requete);
  const fin=await p.evaluate(debut=>({instant:etat.instant,ms:performance.now()-debut,vitesse,mesures:window.mesuresVol}),debut);
  const controle=fin.mesures.filter(t=>t.type==="temps");
  const arret=fin.mesures.find(t=>t.type==="arrêt");
  const jouees=controle.reduce((n,t)=>n+t.jouees,0);
  const restantes=controle.reduce((n,t)=>n+t.restantes,0);
  const bilan={hote:bureau?"Qt":"Web",heures,cible,affichage,posts,jouees,restantes,ms:fin.ms,
          debit:1000*jouees/fin.ms,instant:fin.instant,arret,controle,erreurs};
  fs.writeFileSync("debit.json",JSON.stringify(bilan,null,2));
  console.log(affichage,posts,jouees,restantes,fin.ms,bilan.debit);
  assert.equal(fin.vitesse,0);
  assert(affichage.includes("débit limité"));
  assert(posts.length>0);
  assert.equal(fin.instant-initial,jouees);
  assert.deepEqual(posts,controle.map(t=>t.demandees));
  for(const t of controle){
    assert.equal(t.apres-t.avant,t.jouees);
    assert.equal(t.demandees,t.jouees+t.restantes);
  }
  assert.equal(posts.reduce((n,t)=>n+t,0),jouees+restantes);
  await p.waitForTimeout(1300);
  assert.equal(await p.evaluate(()=>etat.instant),fin.instant);
  assert.equal(posts.length,controle.length);
  assert.deepEqual(erreurs,[]);
 }finally{await b.close()}
})().catch(err=>{console.error(err);process.exitCode=1});
