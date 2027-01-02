"use strict";
// LV-S4-695ef9c1. Témoin du rendu, sans ordre au jeu ni voyage simulé.
// Lancer depuis la racine du jeu. PYTHON et CHROMIUM désignent les exécutables.
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const {tmpdir} = require("node:os");
const {spawn} = require("node:child_process");
const {once} = require("node:events");
const {chromium} = require("playwright");

async function verifier() {
  const dossier = fs.mkdtempSync(path.join(tmpdir(), "lv-s4-passerelle-"));
  const fichier = path.join(dossier,"essai.json");
  const serveur = spawn(process.env.PYTHON || "python3", ["-u", "-c", [
    "import sys", "from vaisseau.jeu import Jeu",
    "from vaisseau.serveur import lancer",
    "lancer(None, 0, False, jeu=Jeu(fichier=sys.argv[1]))"
  ].join("; "), fichier], {
    env:{...process.env,PYTHONPATH:process.cwd()}, stdio:["ignore","pipe","inherit"]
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
    const erreurs = [], commandes = [];
    p.on("pageerror", e => erreurs.push(e.message));
    p.on("request", r => { if (r.url().endsWith("/commande")) commandes.push(r.method()); });
    p.on("response", r => { if (r.status() >= 400) erreurs.push(r.status()+" "+r.url()); });
    await p.goto(url);
    const ouvrir = async t => {
      // Sur le pupitre de C, les rubriques secondaires passent par Services.
      const rail = p.locator("#onglets");
      if (await rail.locator("#services").count()) {
        await rail.locator("button[popovertarget=services]").click();
        await rail.locator("#services").getByRole("button",{name:t,exact:true}).click();
      } else {
        await rail.getByRole("button",{name:t,exact:true}).click();
      }
      await p.waitForFunction(t => document.getElementById("bandeau").innerText === t, t);
    };
    await ouvrir("Passerelle");
    const vues = await p.evaluate(() => {
      if (etat.mission || !etat.port?.attend) throw Error("Témoin attendu à quai avant le départ");
      const lire = () => ({
        instant:etat.instant, lieu:etat.lieu, pesanteur:etat.gravite, vers:etat.port.attend.vers,
        trajet:document.querySelector("#panneau .briefing p").textContent,
        resume:document.querySelector("#resume").textContent.includes(etat.lieu),
        mesure:document.querySelector("#panneau").textContent.includes(etat.gravite)
      });
      const obs = [lire()];
      recevoir({...etat,lieu:"Lieu témoin"});
      obs.push(lire());
      recevoir({...etat,gravite:"Pesanteur témoin"});
      obs.push(lire());
      return obs;
    });
    console.log("Chromium", navigateur.version(), JSON.stringify(vues));
    await ouvrir("Monde connu");
    assert((await p.locator("#panneau").innerText()).includes("Lieu témoin"));
    await ouvrir("Passerelle");
    assert((await p.locator("#panneau .briefing p").first().innerText()).includes("Lieu témoin"));
    assert((await p.locator("#panneau").innerText()).includes("Pesanteur témoin"));
    assert.deepEqual(erreurs,[]);
    assert.deepEqual(commandes,[]);
    for (const v of vues) {
      assert.equal(v.instant, vues[0].instant);
      assert.equal(v.vers, vues[0].vers);
      assert(v.resume);
    }
    assert.deepEqual(vues.map(v => [v.trajet, v.mesure]),
      vues.map(v => [v.lieu + " → " + v.vers, true]), "La Passerelle ouverte doit suivre les deux projections.");
    console.log("Affichage immédiat vérifié à temps constant, aucune commande envoyée.");
  } finally {
    if (navigateur) await navigateur.close();
    if (serveur.exitCode === null) serveur.kill("SIGINT");
    await fin;
    if (fs.existsSync(fichier)) fs.unlinkSync(fichier);
    fs.rmdirSync(dossier);
  }
}

verifier().catch(e => { console.error(e); process.exitCode = 1; });
