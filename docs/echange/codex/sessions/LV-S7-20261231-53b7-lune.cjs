// Reprise de la même carrière dans trois processus web et pages Chromium distincts.
const { chromium } = require("playwright");
const { spawn } = require("node:child_process");
const { once } = require("node:events");
const { createInterface } = require("node:readline");
const { join } = require("node:path");
const fs = require("node:fs");
const check = require("node:assert/strict");
const dossier = process.argv[2];
const lire = nom => JSON.parse(fs.readFileSync(join(dossier,nom+".json")));
check(["sauvetage","depeche"].includes(process.argv[3]),"Préciser depeche ou sauvetage");
const sauvetage = process.argv[3]==="sauvetage";
const titre = sauvetage ? "Habitat à la dérive" : "Actes d'état civil";
function histoires(d) {
  const tableau = Object.entries(d.equipage).map(([nom,p])=>[p.personne_id,{nom,fragments:d.vie.passes.gens[nom].histoires}]);
  check(tableau.every(([identite,h])=>identite && h.fragments.length));
  const result=Object.fromEntries(tableau);
  check.equal(Object.keys(result).length,tableau.length);
  return result;
}
const donnees = e => [e.capitaine, e.lieu, e.instant, e.jour, e.credits, e.passerelle.passes];
const debut=lire("terre"), lune=lire("offre"), temoin=lire("vue-offre");
check.equal(lune.capitaine.personne_id,debut.capitaine.personne_id);
check.deepEqual(histoires(lune),histoires(debut));
check.equal(lune.choisie,null);
check.equal(lune.mission,null);
check.equal(lune.lieu,"Lune");
check.equal(lune.acte,1);
const connu = (d)=>Object.values(d.vie.passes.gens).filter(p=>p.connues.length || Object.keys(p.connues_par||{}).length).length;
console.log("Terre → Lune",debut.capitaine.nom,Object.keys(histoires(lune)).length,"personnes",Object.values(histoires(lune)).reduce((n,f)=>n+f.fragments.length,0),"fragments. Fiches connues",connu(debut),connu(lune));
const noms = ["offre","choix","route","relecture"];
const avant = new Map();
async function reprendre(browser,i,precedent) {
  const nom = noms[i], fichier=join(dossier,nom+".json"), sortie=join(dossier,noms[i+1]+".json");
  avant.set(fichier,fs.readFileSync(fichier));
  check(!fs.existsSync(sortie));
  const serveur = spawn("python",["-u","-m","vaisseau","--client","web","--sans-navigateur","--port","0"]);
  serveur.stderr.pipe(process.stderr);
  const quitte = once(serveur,"exit");
  const page=await browser.newPage({viewport:{width:1500,height:940}});
  page.setDefaultTimeout(105000);
  const erreurs=[];
  page.on("pageerror", err=>erreurs.push(err.message));
  try {
    const flux=createInterface({input:serveur.stdout})[Symbol.asyncIterator]();
    const adresse=(await flux.next()).value.match(/http:\/\/127\.0\.0\.1:\d+\//)[0];
    const bouton=(name)=>page.getByRole("button",{name,exact:true});
    async function commander(acte) {
      const rep=page.waitForResponse(r=>r.url()===adresse+"commande" && r.request().postDataJSON().type!=="controle_temps");
      await acte();
      const e=await (await rep).json();
      check(!e.refus,e.refus);
      return e;
    }
    await page.goto(adresse);
    await page.locator("#accueil button").first().waitFor();
    const menu=await bouton("Charger").isVisible();
    if (menu) await bouton("Charger").click();
    await page.locator("#fichier").fill(fichier);
    let e=await commander(()=>bouton("Reprendre").click());
    check.deepEqual(donnees(e),donnees(precedent));
    check(e.passerelle.passes.demandes.some(r=>r.nom==="Maud" && r.cle==="dette"));
    if(i===0) {
      check.deepEqual(e.port.missions,temoin.port.missions);
      check(!e.port.attend.choisie);
      const offres=e.port.missions;
      const offre=offres.find(o=>o.titre===titre && !o.manque.length);
      check(offre && offre.vers==="Terre");
      console.log("1. Reprise au port",e.instant,offres.length,"offres",offres.filter(o=>!o.manque.length).length,"sans obstacle",offre.titre,offre.vers,offre.paie,offre.delai);
      if (menu) {
        const acces=bouton("Missions du port ("+offres.length+")");
        await acces.click();
        await page.locator("#offres-port").waitFor();
        await acces.click();
        const cartes=page.locator("#panneau article.offre");
        check.equal(await cartes.count(),offres.length);
        for (const [j,m] of offres.entries()) {
          const article=cartes.nth(j);
          check.equal(await article.locator("h3").textContent(),m.titre);
          check.equal(await article.getByRole("button",{name:"Accepter",exact:true}).isEnabled(),!m.manque.length);
        }
        const carte=await cartes.filter({hasText:titre}).innerText();
        check(carte.includes("Vol estimé "+offre.vol_estime+" j"));
        check(carte.includes("Délai à quai de base "+offre.delai+" j"));
      } else {
        await bouton("Port").click();
      }
      const ligne=page.locator(menu?"#panneau article.offre":"#panneau .ligne").filter({hasText:titre}).getByRole("button",{name:"Accepter",exact:true});
      e=await commander(()=>ligne.click());
      check(e.port.attend.choisie && e.port.attend.titre===titre);
      await bouton("Commandement").click();
    } else if (i===1) {
      check.deepEqual(e.port.attend,precedent.port.attend);
      check(e.port.attend.choisie && e.port.attend.titre===titre);
      console.log("2. Reprise du contrat",e.instant,e.port.attend.titre);
      e=await commander(()=>bouton("Appareiller").click());
      check(e.mission && e.mission.titre===titre);
      check(e.en_route);
      const requete = async donnees => {
        const res=await fetch(adresse+"commande",{method:"POST", headers:{"Content-Type":"application/json"},
          body:JSON.stringify({...donnees,fenetre:"s7-temps"})});
        check(res.ok);
        const etat=await res.json();
        check(!etat.refus,etat.refus);
        return etat;
      };
      const ticket = await requete({type:"controle_temps",faire:"prendre"});
      const instant=e.instant;
      e=await requete({type:"temps",secondes:60,ticket_temps:ticket.ticket_temps});
      check.equal(e.instant,instant+60);
      check.equal(e.avance.jouees,60);
    } else {
      check(e.en_route);
      check.deepEqual(e.mission,precedent.mission);
      console.log("3. Reprise en vol",e.instant,e.mission.titre,e.mission.de,e.mission.vers,e.mission.duree);
    }
    const input=page.locator("#panneau-commandement .saisie input");
    await input.fill("sauver "+sortie);
    const sauve=await commander(()=>input.press("Enter"));
    check.deepEqual(donnees(sauve),donnees(e));
    const d=lire(noms[i+1]);
    check.equal(d.capitaine.personne_id,debut.capitaine.personne_id);
    check.deepEqual(histoires(d),histoires(debut));
    // Le départ peut ajouter une rencontre à venir. Exiger sa cause et sa stabilité après reprise.
    const attendu=structuredClone(lune.vie.passes);
    const rencontres=(d.mission?.contenu.etapes || []).filter(et=>et.passe).map(et=>et.passe);
    if(rencontres.length) attendu.vues=[...(attendu.vues||[]), ...rencontres];
    check.deepEqual(d.vie.passes,attendu);
    if (i===2) check.deepEqual(d.vie.passes,lire("route").vie.passes);
    check(d.vie.passes.demandes.some(r=>r.nom==="Maud" && r.cle==="dette"));
    check.deepEqual(d.societe.enjeux,lune.societe.enjeux);
    check.equal(d.graine,debut.graine);
    check.deepEqual(erreurs,[]);
    for (const [f,b] of avant) check(fs.readFileSync(f).equals(b));
    return e;
  } finally {
    await page.close();
    serveur.kill("SIGINT");
    await quitte;
  }
}
async function verifier() {
  const browser=await chromium.launch({executablePath:"/usr/bin/chromium",headless:true});
  console.log("Chromium",browser.version());
  try {
    let e=temoin;
    for(let i=0;i<3;i++) e=await reprendre(browser,i,e);
    const choix=lire("choix"), vol=lire("route"), relu=lire("relecture");
    const id=choix.choisie.pli;
    check.equal(choix.choisie.titre,titre);
    check.equal(vol.mission.contenu.client,choix.choisie.client);
    check.equal(vol.mission.contenu.type,choix.choisie.type);
    if (sauvetage) {
      check.equal(choix.choisie.type,"sauvetage");
      check.equal(vol.mission.contenu.titre,titre);
    } else {
      check.equal(choix.choisie.type,"depeche");
      check.equal(lune.societe.depeches[id].etat,"attend");
      check.equal(choix.societe.depeches[id].etat,"attend");
      check.equal(vol.mission.contenu.pli,id);
      check.equal(vol.societe.depeches[id].etat,"en_route");
      check.deepEqual(relu.societe.depeches[id],vol.societe.depeches[id]);
    }
    check.deepEqual(relu.mission,vol.mission);
    check.deepEqual(relu.vie.quarts.voyage,vol.vie.quarts.voyage);
    check(vol.vie.solaire && vol.vie.quarts.voyage);
    check.deepEqual(relu.vie.solaire,vol.vie.solaire);
    console.log(choix.choisie.type,id || "", "client",choix.choisie.client,"trajet, registre, passés et sauvegardes sources intacts");
  } finally {await browser.close()}
}
verifier().catch(e=>{console.error(e.message.slice(0,600),e.stack.split("\n").filter(l=>l.includes(" at ")).slice(-6));process.exitCode=1;});
