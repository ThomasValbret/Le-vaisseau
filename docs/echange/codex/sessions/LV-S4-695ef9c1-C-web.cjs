"use strict";
// Depuis la copie détachée du jeu, fournir PYTHON et, si nécessaire, CHROMIUM.
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const {tmpdir} = require("node:os");
const {spawn} = require("node:child_process");
const {once} = require("node:events");
const {chromium} = require("playwright");

async function parcours(fichier, avant) {
  const cmd = [
    "import sys", "from vaisseau.jeu import Jeu",
    "from vaisseau.serveur import lancer",
    "lancer(None, 0, False, jeu=Jeu(fichier=sys.argv[1]))"
  ].join("; ");
  const serveur = spawn(process.env.PYTHON || "python3", ["-u", "-c", cmd, fichier], {
    env:{...process.env, PYTHONPATH:process.cwd()}, stdio:["ignore","pipe","inherit"]
  });
  const fin = once(serveur, "exit");
  let navigateur;
  try {
    const sortie = await Promise.race([once(serveur.stdout,"data"), fin.then(() => null)]);
    assert(sortie, "Serveur arrêté avant l'ouverture");
    const url = sortie[0].toString().match(/http:\/\/127\.0\.0\.1:\d+\//)[0];
    navigateur = await chromium.launch({executablePath:process.env.CHROMIUM || undefined});
    const p = await navigateur.newPage({viewport:{width:1440,height:960}});
    p.setDefaultTimeout(60000);
    const erreurs = [];
    p.on("pageerror", e => erreurs.push(e.message));
    p.on("response", r => { if (r.status() >= 400) erreurs.push(r.status()+" "+r.url()); });
    const [rep] = await Promise.all([p.waitForResponse(r => r.url().endsWith("/etat")), p.goto(url)]);
    const ouverture = await rep.json();
    const tab = async t => {
      // Sur le pupitre de C, les rubriques secondaires passent par Services.
      const rail = p.locator("#onglets");
      if (await rail.locator("#services").count()) {
        await rail.locator("button[popovertarget=services]").click();
        await rail.locator("#services").getByRole("button",{name:t,exact:true}).click();
      } else {
        await rail.getByRole("button",{name:t,exact:true}).click();
      }
      await p.waitForFunction(texte => document.getElementById("bandeau").innerText === texte, t);
      assert.equal(await p.locator("#bandeau").innerText(), t);
    };
    const shot = async n => {
      if (process.env.CAPTURES) await p.locator("#panneau-commandement").screenshot({
        path:path.join(process.env.CAPTURES,n+".png")
      });
    };
    const clic = t => p.getByRole("button",{name:t,exact:true}).first().click();
    const envoi = async fn => {
      const [resp] = await Promise.all([p.waitForResponse(r => r.url().endsWith("/commande")), fn()]);
      assert.equal(resp.status(),200);
      const e = await resp.json();
      assert(!e.refus, e.refus);
      await p.evaluate(() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve))));
      return e;
    };
    const projection = e => ({
      jour:e.jour, minute:e.minute, planning:e.organisation.planning, veille:e.organisation.veille,
      alerte:e.postes.tenus, repas:e.repas.ouverts
    });
    const service = p.locator(".service-bord").first();
    let dernier;
    if (!avant) {
      await tab("Travail et corvées");
      await shot("s4-vide");
      assert.equal(await p.locator('.service-bord').first().locator('.vacant').count(),3);
      for (const [q,n] of [["Matin","Maud"],["Soir","Maud"],["Nuit","Idriss"]]) {
       const lbl=q+" · machines";
       await p.getByLabel("Personnel · "+lbl,{exact:true}).selectOption(n);
       const e=await envoi(()=>clic("Affecter · "+lbl));assert(!e.refus);
      }

      await service.scrollIntoViewIfNeeded();
      assert.equal(await service.locator('.pourvu').count(),3);
      await shot("s4-quarts");
      assert(await service.evaluate(e=>e.classList.contains("complet")));
      const voirPlanning = async () => {await p.locator('#panneau').evaluate(e=>e.scrollTop=0);};
      await clic("Corvées");const form=p.locator('.planifier-bord');
      await form.getByLabel("Activité à programmer").selectOption("rondes");
      await form.getByLabel("Nour").check();
      let e=await envoi(()=>clic("Programmer"));assert.equal(e.organisation.planning.filter(x=>x.tache==="rondes").length,1);
      await tab("Santé et formation");await voirPlanning();
      await form.getByLabel("Activité à programmer").selectOption("exercice");
      for (const n of ["Lin","Jun"]) await form.getByLabel(n).check();
      e=await envoi(()=>clic("Programmer"));assert.equal(e.organisation.planning.filter(x=>x.tache==="exercice").length,2);
      await form.getByLabel("Activité à programmer").selectOption("formation");
      for (const n of ["Solène","Pavel"]) await form.getByLabel(n).check();
      e=await envoi(()=>clic("Programmer"));assert.equal(e.organisation.planning.filter(x=>x.tache==="formation").length,2);
      await form.getByLabel("Activité à programmer").selectOption("examen");
      await form.getByLabel("Tomas").check();e=await envoi(()=>clic("Programmer"));assert.equal(e.organisation.planning.filter(x=>x.medecin).length,2);
      await voirPlanning();await shot("s4-sante");
      await tab("Vie à bord et discipline");
      e=await envoi(()=>p.locator('.quart-bord').first().getByRole('button',{name:"Fermer",exact:true}).click());
      console.log("repas", e.repas?.ouverts);assert(!e.repas.ouverts.includes("matin"));
      await tab("Postes de combat"); await p.locator('.service-bord').first().locator("summary").click();
      const ligne=p.locator('.choix-veille').first();
      await ligne.locator("select").selectOption("Maud");e=await envoi(()=>ligne.getByRole("button").click());assert.equal(e.organisation.veille.manoeuvre.permanent,"Maud");assert(!e.postes.tenus);
      await tab("Commandement");await p.getByLabel("Membre de l’équipage",{exact:true}).selectOption("Maud");
      await p.getByRole('button',{name:"Faire maintenant",exact:true}).waitFor();await tab("Dossier");await voirPlanning();
      const dossier = await p.locator("#panneau").innerText();
      assert(dossier.includes("16 h 00") && dossier.includes("14 h 00 – 22 h 00")); await shot("s4-fiche");
      await tab("Passerelle");await voirPlanning();await shot("s4-passerelle");await tab("Magasin");
      await tab("Travail et corvées");
      e = await envoi(()=>service.getByRole('button',{name:/Retirer Maud.*06 h 00/}).click());
      assert.equal(e.organisation.planning.filter(x=>x.nom==="Maud"&&x.tache==="reacteur").length,1);
      assert(!(await service.evaluate(e=>e.classList.contains("complet"))));
      assert.equal(e.organisation.planning.length,9);
      assert.equal(e.jour,ouverture.jour);
      assert.equal(e.minute,ouverture.minute);
      dernier=projection(e);
      console.log("Quarts, activités, mess, dossiers et retrait validés", navigateur.version());
    } else {
      assert.deepEqual(projection(ouverture),avant);
      await tab("Travail et corvées");
      assert.equal(await service.locator(".pourvu").count(),2);
      await tab("Santé et formation");
      assert((await p.locator("#panneau").innerText()).includes("Examen médical"));
      await tab("Magasin");
      assert((await p.locator("#panneau").innerText()).includes("Vivres"));
      await tab("Commandement");
      const e = await envoi(() => clic("Appareiller"));
      assert(e.mission);
      await tab("Passerelle");
      const vol = await p.locator("#panneau").innerText();
      assert(vol.includes("Plan de vol") && vol.includes(e.mission.vers));
      assert(vol.includes(e.organisation.arrivee != null ? "Arrivée prévue" : "Échéance du plan"));
      await shot("s4-vol");
      await tab("Travail et corvées");
      assert.equal(await service.locator(".pourvu").count(),2);
      assert.deepEqual(e.organisation.planning,avant.planning);
      dernier=projection(e);
      console.log("Reprise dans un second processus, Magasin et départ validés");
    }
    for (let i=0; i<2; ++i) {
      const e = await envoi(() => p.locator("#sauver").click());
      assert(fs.statSync(fichier).size > 0);
      assert.deepEqual(projection(e), dernier);
    }
    assert.deepEqual(erreurs,[]);
    console.log("Double sauvegarde validée, aucune erreur HTTP ou JavaScript");
    return dernier;
  } finally {
    if (navigateur) await navigateur.close();
    if (serveur.exitCode === null) serveur.kill("SIGINT");
    await fin;
  }
}

async function verifier() {
  const dossier = fs.mkdtempSync(path.join(tmpdir(), "lv-s4-organisation-"));
  const fichier = path.join(dossier,"essai.json");
  try {
    const memoire = await parcours(fichier, null);
    await parcours(fichier, memoire);
  } finally {
    if (fs.existsSync(fichier)) fs.unlinkSync(fichier);
    fs.rmdirSync(dossier);
  }
}

verifier().catch(e => { console.error(e); process.exitCode = 1; });
