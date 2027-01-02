/* Recette S5 du jeu extrait. Utiliser uniquement sur un serveur de test neuf.
   Aucune interception réseau. Les actions passent par les boutons du jeu. */
const {chromium} = require("playwright");
const fs = require("node:fs"), path = require("node:path"), assert = require("node:assert/strict");
const [mode, port, sortie, profil] = process.argv.slice(2);
assert(["web","bureau"].includes(mode) && /^\d+$/.test(port) && sortie);
const url = "http://127.0.0.1:" + port + "/";
const fichier = nom => path.join(sortie, nom);
async function essai(b) {
  const erreurs = [], actions = [];
  const page = mode === "web" ? await b.newPage({locale:"fr-FR"}) :
    b.contexts()[0].pages().find(p => p.url() === url);
  assert(page, "Fenêtre bureau introuvable");
  page.setDefaultTimeout(300000);
  page.on("pageerror", e => erreurs.push(e.message));
  page.on("request", r => {
    if (r.method() !== "POST" || r.url() !== url + "commande") return;
    const {type,faire,action} = r.postDataJSON();
    actions.push([type,faire,action].filter(Boolean).join(" "));
  });
  await page.setViewportSize({width:1600,height:1000});
  const attendre = async () => {
    await page.waitForTimeout(200);
    await page.waitForFunction(() => typeof etat !== "undefined" && etat && !occupe && !enfonce);
  };
  const cible = s => typeof s !== "string" ? s : s.startsWith("#") || s.startsWith(".") || s.startsWith("[")
    ? page.locator(s).first() : page.getByRole("button",{name:s,exact:true}).first();
  const clic = async s => { await cible(s).click(); await attendre(); };
  const photo = async nom => {
    await page.mouse.move(2,3);
    await page.waitForTimeout(500);
    await page.screenshot({path:fichier(mode+"-"+nom+".png")});
    console.log("Vue", nom);
  };
  const lire = () => page.evaluate(() => JSON.parse(JSON.stringify({
    nom:etat.vaisseau, instant:etat.instant, capitaine:etat.capitaine, mission:etat.mission?.titre,
    equipage:etat.gens.map(g => g.nom), credits:etat.credits, alerte:etat.postes?.tenus,
    planning:etat.organisation.planning, veille:etat.organisation.veille
  })));
  const panneau = async k => {
    await clic('[data-service="'+k+'"]');
    assert.equal(await page.locator("#panneau").getAttribute("data-rubrique"), k);
  };
  if (mode === "web") {
    await page.goto(url);
    await cible("Générer un monde").waitFor();
    await page.locator("#graine").fill("parole");
    await photo("01-accueil");
    await clic("Générer un monde");
    await cible("Nouvelle partie").waitFor();
    await photo("02-histoire");
    await clic("Nouvelle partie");
    await page.locator("#fichier").fill("vol-s5.json");
    await clic("Prendre le commandement");
    await page.locator(".briefing").waitFor();
    await photo("03-ordres");
    const debut = await lire(), initial = actions.length;
    await panneau("port");
    const installer = page.locator("#panneau summary").filter({hasText:/^Installer \(/}).first();
    await clic(installer);
    const fiches = page.locator("#panneau details[open] summary").filter({hasText:/Fiche technique/});
    const presse = fiches.filter({hasText:/Presse de reprise/i});
    if (await fiches.count()) {
      const afficher = await presse.count() ? presse.first() : fiches.first();
      await clic(afficher);
      const texte = await afficher.locator("..").innerText();
      assert.match(texte,/kg/);
      console.log("Fiche consultée",texte);
      await afficher.evaluate(s => s.scrollIntoView({block:"center"}));
      await photo("04-materiel");
    } else console.log("Aucune fiche parmi les choix accessibles");
    await panneau("commandement");
    await clic(".portraits button:nth-child(2)");
    assert.equal(await page.locator("#panneau").getAttribute("data-rubrique"), "dossier");
    await page.locator("#panneau").evaluate(p=>p.scrollTop=0);
    await photo("05-dossier");
    await page.locator("#panneau h3").filter({hasText:"Formations validées"}).first().evaluate(h=>h.scrollIntoView({block:"start"}));
    await photo("06-parcours");
    await panneau("commandement");
    await clic("#vue3d");
    await photo("07-volume");
    await clic("#parois-volume");
    await photo("08-parois");
    await clic("#vue2d");
    await panneau("travail");
    assert.equal(actions.length,initial);
    assert.deepEqual(await lire(),debut);
    const quarts = page.locator(".service-bord[open] .quart-bord");
    for (const [i,nom] of [[0,"Maud"],[1,"Maud"],[2,"Idriss"]]) {
      const ligne = quarts.nth(i);
      await ligne.locator("select").first().selectOption(nom);
      await ligne.locator("select").nth(1).selectOption("reacteur");
      await ligne.locator("input").fill("60");
      await clic(ligne.locator("button").first());
      const affectations = (await lire()).planning;
      assert(affectations.some(x=>x.nom===nom && x.tache==="reacteur" && x.minute===360+480*i && x.duree===60));
    }
    await photo("09-quarts");
    await panneau("medical");
    for(const nom of ["Lin","Pavel"]) await page.locator('.participants [value="'+nom+'"]').check();
    await page.locator(".planifier-bord input[type=time]").fill("11:00");
    await clic("Programmer");
    const seance = (await lire()).planning.filter(x => x.minute===660 && x.tache==="exercice");
    assert.deepEqual(seance.map(x=>x.nom).sort(),["Lin","Pavel"]);
    await photo("10-sante");
    await panneau("commandement");
    await clic("Postes de combat");
    assert.equal((await lire()).alerte,false);
    const poste = page.locator(".service-bord").first();
    await clic(poste.locator("summary"));
    await poste.locator("select").first().selectOption("Idriss");
    await clic(poste.locator("button").first());
    const plan = await lire();
    assert.equal(plan.alerte,false);
    assert(Object.values(plan.veille).some(x=>x.permanent==="Idriss"));
    await photo("11-permanence");
    await panneau("commandement");
    await clic("Appareiller");
    assert((await lire()).mission);
    await panneau("passerelle");
    await photo("12-vol");
    const avant = await lire();
    for(const [id,n] of [["versCarte","13-systeme"],["versAlentours","14-tactique"],["vue2d","15-bord"]]){
      await clic("#"+id);
      assert.equal(await cible("#"+id).getAttribute("aria-pressed"),"true");
      await photo(n);
    }
    assert.deepEqual(await lire(),avant);
    const journal = await page.evaluate(()=>etat.journal);
    await clic("#sauver");
    assert.equal(await page.evaluate(()=>etat.refus),null);
    assert.deepEqual(await page.evaluate(()=>etat.journal),journal);
    assert.deepEqual(await lire(),avant);
    fs.writeFileSync(fichier("attendu.json"),JSON.stringify(avant),{flag:"wx",mode:0o600});
  } else {
    await attendre();
    await page.locator(".briefing").waitFor();
    const avant = JSON.parse(fs.readFileSync(fichier("attendu.json"),"utf8"));
    assert.deepEqual(await lire(),avant);
    await photo("16-reprise");
    await panneau("travail");
    await photo("17-creneaux");
    const journal = await page.evaluate(()=>etat.journal);
    for(let i=0;i<2;i++){
      await clic("#sauver");
      assert.match(await page.evaluate(()=>etat.console.at(-1)),/Partie sauvegardée/);
      assert.deepEqual(await page.evaluate(()=>etat.journal),journal);
      assert.deepEqual(await lire(),avant);
    }
    await panneau("commandement");
    const t = page.waitForRequest(r=>r.method()==="POST" && r.url()===url+"commande" && r.postDataJSON().type==="temps");
    await cible("1 min/s").click();
    await t;
    await clic("Pause");
    await attendre();
    const temps = await page.evaluate(()=>({instant:etat.instant,vitesse,derniereAvance}));
    assert(temps.instant>avant.instant && !temps.vitesse);
    const a=temps.derniereAvance;
    assert.equal(a.demandees,a.jouees+a.restantes);
    console.log("Horloge",temps);
    await photo("18-pause");
  }
  assert.deepEqual(erreurs,[]);
  console.log(mode, b.version(), actions);
}
(async()=>{
  fs.mkdirSync(sortie,{recursive:true});
  const b = mode==="web" ? await chromium.launch({executablePath:process.env.CHROMIUM || "/usr/bin/chromium"}) :
    await chromium.connectOverCDP("http://127.0.0.1:"+fs.readFileSync(path.join(profil,"DevToolsActivePort"),"utf8").split("\n")[0]);
  try { await essai(b); } finally { await b.close(); }
})().catch(e=>{console.error(e);process.exitCode=1;});
