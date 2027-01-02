/* S5 · Contre-épreuve sur une vraie carrière de recette. Ne pas utiliser une partie personnelle. */
"use strict";
const {chromium} = require("playwright");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const [port, inspection="0"] = process.argv.slice(2);
assert(/^\d+$/.test(port) && /^\d+$/.test(inspection));
const url = "http://127.0.0.1:"+port+"/", bureau = inspection !== "0";
const journal = [], erreurs = [];
const lireTraitements = () => fs.readFileSync("traitements.jsonl","utf8").trim().split("\n").map(x=>JSON.parse(x));
const commande = r => r.method()==="POST" && r.url().endsWith("/commande");
const temps = r => commande(r) && r.postDataJSON().type==="temps";
const etatLu = p=>p.evaluate(()=>({
  instant:etat.instant, seconde:etat.seconde, jour:etat.jour, minute:etat.minute,
  mission:etat.mission?.titre, vitesse, occupe, onglet, revision:etat.revision,
  avance:derniereAvance, perime:!!etat.perimee, refus:etat.refus,
  rapport:etat.console.some(t=>t.includes("Compte rendu demandé") || t.includes("Rapport transmis")),
  sauvegardes:etat.console.filter(t=>t.startsWith("Partie sauvegardée")).length,
}));
async function caler(p) {
  await p.waitForFunction(()=>typeof etat!=="undefined" && etat?.mission && !document.hidden);
  await p.evaluate(()=>requete);
  await p.waitForFunction(()=>!occupe && !enfonce && !attente);
  const x = await etatLu(p);
  assert.equal((x.jour-1)*86400+60*x.minute+x.seconde,x.instant);
  return x;
}
function observer(p) {
  p.setDefaultTimeout(240000);
  p.on("pageerror", e=>erreurs.push(e.message));
  p.on("request",r=>{
    if(!commande(r)) return;
    const d=r.postDataJSON();
    journal.push({dateObservationUnixMs:Date.now(),type:d.type,action:d.action || d.faire,secondes:d.secondes,revision:d.revision});
  });
}
async function entrer(p, texte) {
  const champ = p.locator("#panneau-commandement .saisie input");
  await champ.fill(texte);
  await champ.press("Enter");
}
(async()=>{
  const b = await chromium.launch({executablePath:process.env.CHROMIUM || "/usr/bin/chromium"});
  let qt;
  try {
    if(bureau) qt=await chromium.connectOverCDP("http://127.0.0.1:"+inspection,{noDefaults:true});
    const pageWeb=async()=>{
      const p=await b.newPage({viewport:{width:1480,height:940},locale:"fr-FR"});
      observer(p);
      await p.goto(url);
      return p;
    };
    const p=bureau ? qt.contexts()[0].pages().find(t=>t.url()===url) : await pageWeb();
    if(bureau) observer(p);
    const debut=await caler(p);
    assert.equal(debut.mission,"Première parole");
    assert.equal(debut.vitesse,0);
    console.log("départ",debut.instant, await p.evaluate(()=>navigator.userAgent));
    await p.locator('[data-service="rapports"]').click();
    const bouton=p.getByRole("button",{name:"Convoquer pour un compte rendu",exact:true}).first();
    await bouton.scrollIntoViewIfNeeded();
    // Lancer l'écoulement par le vrai raccourci. Les deux gestes précèdent la pause.
    const avance=p.waitForRequest(temps);
    await p.keyboard.press("4");
    const premier=await avance;
    const demandeRapport=p.waitForResponse(r=>commande(r.request()) && r.request().postDataJSON().action==="rapport");
    const pendant=await etatLu(p);
    assert(pendant.occupe && pendant.vitesse>0);
    await bouton.click();
    const auClic=await etatLu(p);
    await entrer(p,"etat");
    const auClavier=await etatLu(p);
    await p.locator('#temps button[aria-label="Pause"]').click();
    const apres=await caler(p);
    console.log("commandes",JSON.stringify({pendant,auClic,auClavier,apres,journal}));
    assert.equal(apres.vitesse,0);
    assert.equal(journal.filter(x=>x.type==="homme"&&x.action==="rapport").length,1);
    assert.equal(journal.filter(x=>x.type==="ligne").length,1);
    const recu=await (await demandeRapport).json();
    console.log("convocation",recu.instant,recu.refus,recu.console.some(x=>x.includes("Compte rendu demandé")));
    assert.equal(recu.refus,null);
    assert(recu.console.some(x=>x.includes("Compte rendu demandé")));
    const reponse=await (await premier.response()).json();
    assert.equal(recu.instant,reponse.instant);
    assert(auClic.occupe && auClic.vitesse && auClavier.occupe && auClavier.vitesse);
    assert.equal(reponse.instant-debut.instant,reponse.avance.jouees);
    assert.equal(reponse.avance.jouees+reponse.avance.restantes,reponse.avance.demandees);
    const dernierPost=journal.length;
    await p.waitForTimeout(1100);
    assert.equal(journal.length,dernierPost);
    const mesures=await p.evaluate(()=>window.mesuresVol||[]);
    if(mesures.length){
      const ordre=mesures.find(t=>t.type==="homme");
      assert.equal(ordre.vue,debut.instant);
      assert.equal(ordre.avant,recu.instant);
      assert(ordre.file_ms>0&&ordre.saisie_ms<=ordre.reception_ms);
      fs.writeFileSync("mesures.json",JSON.stringify(mesures,null,2));
    }
    await p.screenshot({path:"ordres.png"});
    // Une demande réservée au quai en plein vol doit être refusée explicitement.
    await entrer(p,"jours 1");
    const refus=await caler(p);
    console.log("refus",JSON.stringify(refus));
    assert(refus.refus && refus.avance.jouees===0 && refus.avance.restantes===refus.avance.demandees);
    assert.equal(refus.instant,apres.instant);
    await p.screenshot({path:"refus.png"});
    // Une deuxième vue reste sur l'ancienne révision. F5 pendant l'avance
    // du premier client. Aucune répétition de POST depuis la page rechargée.
    const autre=await pageWeb(), initial=await caler(autre);
    assert.equal(initial.instant,refus.instant);
    await p.evaluate(()=>demander(controleTemps("prendre")));
    const longue=p.waitForRequest(temps);
    await p.evaluate(()=>{demander({type:"temps",secondes:600})});
    await longue;
    await p.waitForFunction(()=>!document.getElementById("traitement").hidden);
    assert((await etatLu(p)).occupe);
    const marque=journal.length;
    await p.reload();
    const retour=await caler(p);
    console.log("actualisation",JSON.stringify({initial,retour}));
    assert.equal(retour.vitesse,0);
    assert(await p.evaluate(()=>ticketTemps==null),"Le reçu ne donne pas le contrôle");
    if(retour.avance?.restantes)assert(await p.locator("#avance-reste").isVisible());
    const avanceServeur=lireTraitements().at(-1);
    console.log("contrôleur",JSON.stringify(avanceServeur));
    assert.equal(avanceServeur.type,"temps");
    assert.equal(avanceServeur.avant,initial.instant);
    assert.equal(avanceServeur.apres,retour.instant);
    assert.equal(avanceServeur.avance.demandees,600);
    assert.equal(avanceServeur.avance.jouees+avanceServeur.avance.restantes,600);
    assert.equal(retour.instant-initial.instant,avanceServeur.avance.jouees);
    const perte=avanceServeur.avance.restantes>0 && retour.avance?.restantes!==avanceServeur.avance.restantes;
    await p.screenshot({path:"actualisation.png"});
    assert.equal(journal.length,marque);
    await autre.locator("#sauver").click();
    const perime=await caler(autre);
    assert(perime.perime && perime.refus);
    assert.equal(perime.instant,retour.instant);
    assert.equal(perime.sauvegardes,initial.sauvegardes);
    await p.locator("#sauver").click();
    const sauve=await caler(p);
    assert.equal(sauve.refus,null);
    assert.equal(lireTraitements().filter(t=>t.type==="sauver"&&!t.refus).length,1);
    assert(sauve.sauvegardes>0);
    assert.equal(sauve.instant,retour.instant);
    await p.locator('[data-service="passerelle"]').click();
    await p.screenshot({path:"reprise.png"});
    console.log("reprise",sauve.instant,perime.refus,JSON.stringify(journal));
    fs.writeFileSync("resultats.json",JSON.stringify({debut,pendant,auClic,auClavier,apres,refus,retour,perime,sauve,journal,erreurs,perte,avanceServeur},null,2));
    assert.deepEqual(erreurs,[]);
    assert(!perte,"Reliquat absent à la reconnexion après une avance partielle");
  } finally {if(qt)await qt.close();await b.close()}
})().catch(err=>{console.error(err);process.exitCode=1});
