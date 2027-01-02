/* Contre-épreuve sur une partie jetable. Aucun « rejeu » d'ordre à la reconnexion. */
"use strict";
const {chromium}=require("playwright");
const fs=require("node:fs"), assert=require("node:assert/strict");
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
  const caler=()=>p.waitForFunction(()=>typeof etat!=="undefined"&&etat?.mission&&!occupe&&!document.hidden);
  await caler();
  assert.equal(await p.evaluate(()=>etat.instant),21600);
  await p.locator('[data-service="rapports"]').click();
  const bouton=p.getByRole("button",{name:"Convoquer pour un compte rendu",exact:true}).first();
  await bouton.scrollIntoViewIfNeeded();
  await p.evaluate(()=>demander(controleTemps("prendre")));
  const longue=p.waitForRequest(r=>commande(r)&&r.postDataJSON().type==="temps");
  await p.evaluate(()=>{demander({type:"temps",secondes:600})});
  await longue;
  await p.waitForFunction(()=>!document.getElementById("traitement").hidden);
  await bouton.click();
  const input=p.locator("#panneau-commandement .saisie input");
  await input.fill("etat");
  await input.press("Enter");
  const avant=await p.evaluate(()=>({file:document.getElementById("file-ordres")?.innerText,occupe,instant:etat.instant,saisie:document.querySelector(".saisie input").value}));
  console.log(avant,posts);
  assert(avant.occupe&&avant.instant===21600&&avant.saisie==="");
  const depart=[...posts];
  await p.reload();
  await caler();
  await p.waitForTimeout(1200);
  await p.evaluate(()=>requete);
  const retour=await p.evaluate(()=>({instant:etat.instant,vitesse,revision:etat.revision,refus:etat.refus,
    avis:document.getElementById("avis-bord").innerText,
    recuSansTicket:ticketTemps==null,
    avertissement:document.getElementById("incertitude")?.getClientRects().length ?
      document.getElementById("ordres-perdus").innerText : null,
    reprise:derniereAvance,incertaine:avanceIncertaine}));
  await p.screenshot({path:"file.png"});
  const serveur=fs.readFileSync("traitements.jsonl","utf8").trim().split("\n").map(x=>JSON.parse(x));
  const bilan={avant,depart,retour,posts,serveur,erreurs};
  console.log(JSON.stringify(bilan));
  fs.writeFileSync("file.json",JSON.stringify(bilan,null,2));
  assert.deepEqual(erreurs,[]);
  assert.equal(serveur.filter(t=>t.type==="temps").length,1);
  assert.equal(retour.instant-21600,serveur[0].avance.jouees);
  assert.equal(retour.vitesse,0);
  assert.match(avant.file||"",/En attente · 2/);
  for(const type of ["homme","ligne"])assert(serveur.filter(t=>t.type===type).length<=1);
  // Un abandon sans explication est une anomalie. Un ordre non envoyé ne doit pas
  // être exécuté sur un contexte différent pour faire passer ce contrôle.
  if(!serveur.some(t=>t.action==="rapport")||!serveur.some(t=>t.type==="ligne")){
    assert(retour.avertissement?.includes("Aucun renvoi automatique."),"Vérifier la perte silencieuse des ordres en attente");
    assert(/attente non envoyés|sans confirmation/.test(retour.avertissement));
    assert(retour.recuSansTicket);
    assert.deepEqual(posts,depart,"Aucun renvoi depuis l’onglet rechargé");
    await p.locator("#lu-ordres").click();
    assert(!await p.locator("#incertitude").isVisible());
    assert.equal(await p.evaluate(()=>etat.instant),retour.instant);
  }
 }finally{await b.close()}
})().catch(err=>{console.error(err);process.exitCode=1});
