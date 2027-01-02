/* S5 · Lancer une partie de recette neuve avec tracer.py. */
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
  p.on("request",r=>{
    if(commande(r)){
      const d=r.postDataJSON();
      posts.push({type:d.type,action:d.action,secondes:d.secondes,revision:d.revision,dateUnixMs:Date.now()});
    }
  });
  if(!bureau)await p.goto(url);
  const lire=()=>p.evaluate(()=>({occupe,instant:etat.instant,revision:etat.revision,vitesse,
       refus:etat.refus,solde:derniereAvance,resteVisible:!!document.getElementById("avance-reste")?.getClientRects().length}));
  await p.waitForFunction(()=>typeof etat!=="undefined"&&etat?.mission&&!occupe&&!document.hidden);
  assert.equal((await lire()).instant,21600);
  await p.locator('[data-service="rapports"]').click();
  const bouton=p.getByRole("button",{name:"Convoquer pour un compte rendu",exact:true}).first();
  await bouton.scrollIntoViewIfNeeded();
  const avance=p.waitForRequest(r=>commande(r)&&r.postDataJSON().type==="temps");
  await p.keyboard.press("4");
  await avance;
  const enCours=await lire();
  assert(enCours.occupe && enCours.vitesse>0);
  await bouton.click();
  const reponse=p.waitForResponse(r=>commande(r.request())&&r.request().postDataJSON().ligne==="jours 1");
  const input=p.locator("#panneau-commandement .saisie input");
  await input.fill("jours 1");
  await input.press("Enter");
  const clavier=await lire();
  const recu=await (await reponse).json();
  await p.evaluate(()=>requete);
  const apres=await lire();
  console.log("avant reprise",JSON.stringify({enCours,clavier,apres,posts}));
  await p.screenshot({path:"refus-marche.png"});
  assert(clavier.vitesse>0 && clavier.occupe);
  assert(recu.refus&&recu.avance.jouees===0&&recu.avance.restantes===recu.avance.demandees);
  assert.equal(recu.instant,apres.instant);
  let suite=null;
  // La convocation doit être en cours pour garder le parcours court sur la référence initiale.
  const journal=()=>fs.readFileSync("traitements.jsonl","utf8").trim().split("\n").map(x=>JSON.parse(x));
  assert(journal().some(t=>t.action==="rapport"&&t.convocation));
  if(apres.resteVisible && apres.instant<21660){
    await p.locator("#avance-reste").click();
    await p.evaluate(()=>requete);
    suite=await lire();
    await p.screenshot({path:"apres-refus.png"});
  }
  const serveur=journal();
  fs.writeFileSync("refus.json",JSON.stringify({enCours,clavier,apres,suite,posts,serveur,erreurs},null,2));
  console.log("suite",JSON.stringify(suite));
  assert.deepEqual(erreurs,[]);
  assert(!apres.resteVisible,"Une commande de quai refusée est présentée comme avance à reprendre");
 }finally{await b.close()}
})().catch(err=>{console.error(err);process.exitCode=1});
