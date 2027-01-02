const {chromium} = require("playwright"), assert = require("node:assert/strict"), fs = require("node:fs");
const [port,cdp="0",cible="60"] = process.argv.slice(2);
assert(/^\d+$/.test(port)&&/^\d+$/.test(cdp));
const url = "http://127.0.0.1:"+port+"/", bureau = cdp!=="0";
(async()=>{
 const b = bureau ? await chromium.connectOverCDP("http://127.0.0.1:"+cdp,{noDefaults:true}) : await chromium.launch({executablePath:process.env.CHROMIUM || "/usr/bin/chromium"});
 try {
 const p = bureau ? b.contexts()[0].pages().find(p=>p.url()===url) : await b.newPage({viewport:{width:1480,height:940}});
 p.setDefaultTimeout(180000);
 const erreurs=[], messages=[], attentes=[];
 p.on("pageerror",err=>erreurs.push(err.message));
 p.on("response",r=>{
   if(!r.url().endsWith("/commande"))return;
   const reponseUnixMs=Date.now();
   const d=r.request().postDataJSON(), m={type:d.type,action:d.faire||d.action,secondes:d.secondes};
   messages.push(m);
   attentes.push((async()=>{
    const e=await r.json(), t=r.request().timing();
    Object.assign(m,{reponseUnixMs,debut:t.startTime,ms:t.responseEnd,instant:e.instant,jour:e.jour,minute:e.minute,seconde:e.seconde,
        avance:e.avance,refus:e.refus,alerte:e.evenements.filter(x=>x.pause).map(x=>x.type),
        estimation:e.organisation?.arrivee??null,joursPlan:e.mission?.duree,revision:e.revision});
    if(e.instant!=null)assert.equal(e.instant,(e.jour-1)*86400+60*e.minute+e.seconde);
    if(e.avance)assert.equal(e.avance.jouees+e.avance.restantes,e.avance.demandees);
   })());
 });
 if(!bureau)await p.goto(url);
 await p.waitForFunction(()=>window.document.getElementById("passerelle")&&!document.getElementById("passerelle").hidden && typeof etat!=="undefined"&&etat?.mission);
 const lire=()=>p.evaluate(()=>({instant:etat.instant,mode:etat.mode,onglet,vitesse,occupe,nom:etat.mission?.titre,heure:document.getElementById("heure").innerText,ua:navigator.userAgent}));
 const initial=await lire(); console.log("initial",initial);assert.equal(initial.instant,21600);
 // Observer les restitutions déjà faites à la page sans piloter le calendrier.
 await p.evaluate(()=>{
   const horloge=document.getElementById("heure");
   window.publicationsS5=[];
   const observer=new MutationObserver(()=>{
     const derniere=window.publicationsS5.at(-1);
     if(derniere?.instant===etat.instant && derniere.revision===etat.revision)return;
     window.publicationsS5.push({unixMs:Date.now(),instant:etat.instant,revision:etat.revision,
       vitesse,heure:horloge.innerText,estimation:etat.organisation?.arrivee??null});
   });
   observer.observe(document.getElementById("chronometre"),{subtree:true,childList:true,characterData:true});
 });
 const touche=await p.evaluate(v=>String(VITESSES.indexOf(v)+1),Number(cible));
 assert(/^[1-9]$/.test(touche),"Cible non offerte par cet arbre");
 await p.keyboard.press(touche);
 await p.waitForFunction(v=>vitesse===v,Number(cible));
 const debut=await p.evaluate(()=>performance.now());
 await p.waitForTimeout(6500);
 await p.keyboard.press("Space");
 const pause=await p.evaluate(()=>performance.now());
 await p.evaluate(()=>requete); await Promise.all(attentes);
 const fin=await lire();assert.equal(fin.vitesse,0);
 const total=messages.reduce((a,m)=>a+(m.avance?.jouees||0),0);
 assert.equal(fin.instant-initial.instant,total);
 const ms=await p.evaluate(()=>performance.now())-debut;
 console.log("cadence",JSON.stringify({cible,actif:pause-debut,ms,jouees:total,debit:1000*total/ms,requêtes:messages.length,fin}));
 const publications=await p.evaluate(()=>window.publicationsS5);
 fs.writeFileSync("debit.json",JSON.stringify({initial,fin,cible,ms,actif:pause-debut,messages,publications},null,2));
 await p.waitForTimeout(550);assert.equal((await lire()).instant,fin.instant);
 assert.deepEqual(erreurs,[]);
 if(+cible!==60)return;
 const btn=p.locator('[data-service="passerelle"]');
 await btn.scrollIntoViewIfNeeded();
 await p.evaluate(async()=>{await demander(controleTemps("prendre"))});
 const rep=p.waitForRequest(r=>r.url().endsWith("/commande")&&r.postDataJSON().type==="temps");
 await p.evaluate(()=>{demander({type:"temps",secondes:600})});
 await rep;
 await btn.click();
 const clic=await lire();
 console.log("clic",clic.onglet,clic.occupe);
 const input=p.locator("#panneau-commandement .saisie input");
 await input.fill("aide");await input.press("Enter");
 const clavier=await lire();
 await p.evaluate(()=>requete); await Promise.all(attentes);
 const apres=await lire();
 console.log("clavier",clavier.occupe,apres.onglet,messages.slice(-3));
 await p.screenshot({path:"passerelle.png"});
 fs.writeFileSync("actions.json",JSON.stringify({clic,clavier,apres,messages,erreurs},null,2));
 assert.deepEqual(erreurs,[]);
 assert(clic.occupe && clavier.occupe);
 assert.equal(messages.at(-1).type,"ligne");
 assert.equal(messages.at(-1).refus,null);
 assert.equal(apres.onglet,"passerelle","Clic perdu pendant le traitement");
 }finally{await b.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
