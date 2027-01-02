/* S5 · Nouvelle carrière de recette jetable. Le serveur doit être en pause. */
const {chromium} = require("playwright");
const assert = require("node:assert/strict");
const path = require("node:path");
const fs = require("node:fs");
const fichier=()=>fs.statSync("navigation.json",{bigint:true});
const [port, sortie, inspection] = process.argv.slice(2);
assert(/^\d+$/.test(port) && sortie && (!inspection || /^\d+$/.test(inspection)));
const url = "http://127.0.0.1:" + port + "/";

async function etatPage(page) {
  await page.evaluate(()=>requete);
  await page.waitForFunction(()=>!occupe && !enfonce && !attente);
  return page.evaluate(()=>({
    instant:etat.instant, refus:etat.refus, avance:derniereAvance,
    revision:etat.revision, perimee:!!etat.perimee,
    sauvegardes:etat.console.filter(m=>m.startsWith("Partie sauvegardée")).length,
  }));
}
async function commande(page, demande) {
  await page.evaluate(d=>demander(d), demande);
  return etatPage(page);
}
async function clic(page, id) {
  const reponse=page.waitForResponse(r=>r.request().method()==="POST" && r.url().endsWith("/commande"));
  await page.locator(id).click();
  assert.equal((await reponse).status(),200);
  return etatPage(page);
}
(async()=>{
  const b=await chromium.launch({executablePath:process.env.CHROMIUM || "/usr/bin/chromium"});
  let qt;
  try {
    async function ouvrir() {
      const p=await b.newPage({viewport:{width:1600,height:1000},locale:"fr-FR"});
      await p.goto(url,{timeout:240000});
      return p;
    }
    if(inspection) qt=await chromium.connectOverCDP("http://127.0.0.1:"+inspection,{noDefaults:true});
    const a=await ouvrir(), d=qt?qt.contexts()[0].pages().find(p=>p.url()===url):await ouvrir();
    const erreurs=[], posts=[];
    for(const p of [a,d]) {
      p.on("pageerror",e=>erreurs.push(e.message));
      p.on("request",r=>{
        if(r.method()==="POST" && r.url().endsWith("/commande")) {
          const d=r.postDataJSON();
          posts.push(d.type);
          if(!d.session_temps || !Number.isInteger(d.revision)) erreurs.push("Révision ou session absente");
          if(d.type==="temps" && !d.ticket_temps) erreurs.push("Ticket absent");
        }
      });
      p.setDefaultTimeout(240000);
      await p.locator("#sauver:enabled").waitFor();
    }
    const depart=await etatPage(a);
    assert.deepEqual(await etatPage(d),depart);
    assert.equal(depart.sauvegardes,0);
    const ua=await d.evaluate(()=>navigator.userAgent);
    if(qt) assert.match(ua,/QtWebEngine/);
    console.log("Hôtes",b.version(),ua,"départ",depart.instant);
    const retours=await Promise.all([a,d].map(p=>clic(p,"#sauver")));
    console.log("Sauvegardes",retours.map(r=>[r.sauvegardes,r.refus]));
    assert.equal(retours.filter(r=>!r.refus).length,1);
    assert(retours.every(r=>r.sauvegardes===1 && r.instant===depart.instant));
    assert.equal(retours.filter(r=>r.perimee).length,1);
    assert(retours.every(r=>r.revision===depart.revision+1));
    const premiere=fichier();
    const prendre={type:"controle_temps",faire:"prendre"};
    assert.equal((await commande(a,prendre)).refus,null);
    assert.equal((await commande(d,prendre)).refus,null);
    // Fenêtre sans le ticket actif, puis reprise volontaire du solde après une autre avance.
    const refuse=await commande(a,{type:"temps",secondes:13});
    assert(refuse.refus);
    assert.equal(refuse.instant,depart.instant);
    assert.deepEqual(refuse.avance,{demandees:13,jouees:0,restantes:13});
    await a.screenshot({path:path.join(sortie,"solde.png")});
    const joue=await commande(d,{type:"temps",secondes:7});
    assert.equal(joue.refus,null);
    assert.deepEqual(joue.avance,{demandees:7,jouees:7,restantes:0});
    assert.equal(joue.instant,depart.instant+7);
    // B a joué entre-temps. La première tentative sur A doit actualiser la vue
    // et laisser tout le solde disponible, sans saisir le temps à la volée.
    const ancien=await clic(a,"#avance-reste");
    assert(ancien.refus && ancien.perimee);
    assert.equal(ancien.instant,joue.instant);
    assert.deepEqual(ancien.avance,refuse.avance);
    await a.screenshot({path:path.join(sortie,"revision.png")});
    const reprise=await clic(a,"#avance-reste");
    assert.equal(reprise.refus,null);
    assert.deepEqual(reprise.avance,{demandees:13,jouees:13,restantes:0});
    assert.equal(reprise.instant,depart.instant+20);
    const avant=posts.length;
    const clics=await d.evaluate(()=>Promise.all([demander({type:"sauver"}),demander({type:"sauver"})]));
    assert.deepEqual(clics,[false,false]);
    assert.deepEqual(posts.slice(avant),["sauver"]);
    const o=await etatPage(d);
    assert(o.refus && o.perimee);
    assert.equal(o.revision,reprise.revision);
    assert.equal(fichier().ino,premiere.ino);
    assert.equal(fichier().mtimeNs,premiere.mtimeNs);
    assert.equal(o.sauvegardes,1);
    assert.equal(o.instant,reprise.instant);
    const fin=await clic(d,"#sauver");
    assert.equal(fin.refus,null);
    assert.equal(fin.sauvegardes,2);
    assert.equal(fin.instant,reprise.instant);
    assert.equal(fin.revision,depart.revision+4);
    assert.deepEqual(erreurs,[]);
    console.log("Demandes reçues par le navigateur",posts);
    console.log("Secondes",refuse.avance,joue.avance,reprise.avance,"fin",fin.instant);
  } finally {await qt?.close();await b.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
