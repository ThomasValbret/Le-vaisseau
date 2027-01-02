/* Serveur Web de test sur copie du rendez-vous S7, avant le premier choix. */
const {chromium} = require("playwright");
const assert = require("node:assert/strict"), path = require("node:path");
const [port, dossier] = process.argv.slice(2);
assert(/^\d+$/.test(port) && dossier);
(async () => {
  const b = await chromium.launch({executablePath:process.env.CHROMIUM || "/usr/bin/chromium"});
  try {
    const p = await b.newPage({viewport:{width:1600,height:1000},locale:"fr-FR"});
    p.setDefaultTimeout(240000);
    const post = [], erreurs = [];
    p.on("pageerror", e => erreurs.push(e.message));
    p.on("request", r => {if (r.method()==="POST") post.push(r.postDataJSON().type)});
    const bouton = name => p.getByRole("button",{name,exact:true});
    const clic = async x => {
      await x.click();
      await p.waitForFunction(() => !occupe && !attente && !enfonce);
    };
    const lire = () => p.evaluate(() => [etat.instant,etat.mission.lecture_restante,
      document.getElementById("resume").textContent, vitesse, etat.refus]);
    const vue = nom => p.screenshot({path:path.join(dossier,nom+".png")});
    await p.goto("http://127.0.0.1:"+port+"/");
    const choix = p.locator("#decision button").filter({hasText:/1 312 noms/});
    await choix.waitFor();
    const t = await p.evaluate(() => etat.instant);
    await clic(choix);
    await p.waitForFunction(() => etat.mission?.lecture_restante === 7200);
    const debut = [t,7200,"Lecture des noms · reste 02:00:00",0,null];
    assert.deepEqual(await lire(),debut);
    assert((await p.locator(".briefing").innerText()).includes(debut[2]));
    const reponse = await p.locator("#decision").innerText();
    assert(reponse.includes("Lecture des noms en cours.") && !reponse.includes("En route."));
    await vue("lecture-commandement");
    await clic(bouton("Suivre la lecture"));
    assert((await p.locator("#panneau").innerText()).includes(debut[2]));
    await clic(p.locator('[data-service="passerelle"]').first());
    await clic(p.locator("#vue3d"));
    const panneau = await p.locator("#panneau").innerText();
    assert(panneau.includes(debut[2]));
    assert(!/Arrivée prévue|Échéance du plan/.test(panneau));
    await vue("lecture-passerelle");
    assert.deepEqual(await lire(),debut);
    assert.deepEqual(post,["ligne"]);
    await clic(bouton("Temps réel"));
    await p.waitForFunction(t => etat.instant > t, t);
    await clic(bouton("Pause"));
    await p.waitForFunction(() => !vitesse && !occupe);
    const pause = await lire();
    assert(pause[0]>t && pause[1]>0 && pause[0]-t+pause[1]===7200);
    assert.equal(pause[2].split(" ").at(-1), new Date(pause[1]*1000).toISOString().slice(11,19));
    await clic(p.locator("#sauver"));
    await p.reload();
    await p.waitForFunction(() => typeof etat !== "undefined" && etat?.mission && !occupe);
    assert.deepEqual(await lire(),pause);
    assert.deepEqual(erreurs,[]);
    console.log(b.version(),debut,pause,post);
  } finally {await b.close()}
})().catch(e => {console.error(e);process.exitCode=1;});
