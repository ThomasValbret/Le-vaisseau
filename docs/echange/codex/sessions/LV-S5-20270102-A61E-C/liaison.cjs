/* Recette S5 sur serveur local isolé. Web et bureau reprennent chacun une
   copie jetable de vol-s5.json. Le mode quai démarre sur un accueil neuf. */
const {chromium} = require("playwright");
const fs = require("node:fs"), path = require("node:path"), assert = require("node:assert/strict");
const [mode, port, sortie, profil] = process.argv.slice(2);
assert(["web","bureau","quai"].includes(mode) && /^\d+$/.test(port) && sortie);
const url = "http://127.0.0.1:" + port + "/";
async function essai(b) {
  const bureau = mode === "bureau";
  const p = bureau ? b.contexts()[0].pages().find(p => p.url() === url) : await b.newPage({locale:"fr-FR"});
  assert(p, "Fenêtre de l'application absente");
  p.setDefaultTimeout(300000);
  const erreurs = [], post = [];
  p.on("pageerror", e => erreurs.push(e.message));
  p.on("request", r => {
    if (r.method() !== "POST") return;
    assert.equal(r.url(), url + "commande");
    const {type, action, nom, service} = r.postDataJSON();
    post.push([type, action, nom, service].filter(Boolean));
  });
  await p.setViewportSize({width:1600, height:1000});
  if (!bureau) await p.goto(url);
  const bouton = name => p.getByRole("button", {name, exact:true});
  async function activer(cible, clavier = false) {
    if (clavier) { await cible.focus(); await p.keyboard.press("Enter"); }
    else await cible.click();
    await p.mouse.move(2, 3);
    await p.waitForFunction(() => !enfonce && !occupe && !attente);
  }
  const photo = nom => p.screenshot({path:path.join(sortie, mode+"-"+nom+".png")});
  const etatBord = () => p.evaluate(() => JSON.stringify([etat.instant,etat.capitaine,etat.mission,
    etat.organisation,etat.journal,etat.rapports_bord,etat.gens]));
  const titre = async id => {
    await p.locator("#"+id+":focus").waitFor();
    assert(await p.locator("#"+id).evaluate(h => {
      const r = h.getBoundingClientRect(), d = h.closest("#panneau").getBoundingClientRect();
      return r.top >= d.top && r.bottom <= d.bottom && h.tagName === "H3";
    }), "Titre hors panneau");
  };
  if (mode === "quai") {
    await p.locator("#graine").fill("parole");
    await activer(bouton("Générer un monde"));
    await activer(bouton("Nouvelle partie"));
    await p.locator("#fichier").fill("offres-labo.json");
    await activer(bouton("Prendre le commandement"));
  }
  await p.locator(".briefing").waitFor();
  const debut = await etatBord(), avant = post.length;
  console.log(mode, b.version(), "départ", await p.evaluate(() => etat.instant));
  if (mode === "quai") {
    await activer(p.getByRole("button", {name:/^Missions du port \(/}));
    await titre("offres-port");
    await activer(p.getByRole("button", {name:/^Missions du port \(/}), true);
    await titre("offres-port");
    await photo("offres");
  } else {
    for (const [nom, clavier] of [["Maud",false],["Lin",true]]) {
      if (clavier) await activer(p.locator("#vue3d"));
      await activer(bouton("Dossier de "+nom), clavier);
      await p.locator("#panneau[data-rubrique=dossier]").waitFor();
      assert.deepEqual(await p.evaluate(() => [choisi,document.activeElement.id,
        document.getElementById("panneau").scrollTop]), [nom,"panneau",0]);
      await p.keyboard.press("Enter");
      await photo("fiche-"+nom);
      await activer(bouton("Parler ou donner un ordre"), clavier);
      await titre("ordre-personnel");
      assert.equal(await p.getByLabel("Membre de l’équipage",{exact:true}).inputValue(),nom);
      await p.keyboard.press("Enter");
      await photo("ordres-"+nom);
      console.log(nom, "fiche puis titre et destinataire vérifiés");
    }
    await activer(p.locator("#vue2d"));
    await activer(bouton("Parler et ordonner"));
    await titre("ordre-personnel");
  }
  assert.deepEqual(post.slice(avant), []);
  assert((await etatBord()) === debut, "État du bord modifié par la navigation");
  if (mode !== "quai") {
    await activer(bouton("Demander un compte rendu"));
    assert.deepEqual(post, [["homme","rapport","Lin","machines"]]);
    const [refus, message] = await p.evaluate(() => [etat.refus, etat.console.at(-1)]);
    console.log(refus, message);
    assert.equal(refus,null);
    assert.match(message,/Compte rendu demandé à Lin/);
    await activer(p.locator("#sauver"));
    assert.deepEqual(post.at(-1),["sauver"]);
    assert.equal(post.length,2);
    assert.match(await p.evaluate(() => etat.console.at(-1)),/Partie sauvegardée/);
  }
  assert.deepEqual(erreurs,[]);
  console.log("OK", mode, post, await p.evaluate(() => etat.instant));
}
(async () => {
  const b = mode === "bureau" ? await chromium.connectOverCDP("http://127.0.0.1:"+
    fs.readFileSync(path.join(profil,"DevToolsActivePort"),"utf8").split("\n")[0]) :
    await chromium.launch({executablePath:process.env.CHROMIUM || "/usr/bin/chromium"});
  try { await essai(b); } finally { await b.close(); }
})().catch(e => {console.error(e);process.exitCode=1;});
