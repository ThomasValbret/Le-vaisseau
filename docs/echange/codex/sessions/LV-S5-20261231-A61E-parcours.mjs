import assert from "node:assert/strict";
import {spawn} from "node:child_process";
import {mkdir, mkdtemp, rm, writeFile} from "node:fs/promises";
import {tmpdir} from "node:os";
import {join, resolve} from "node:path";
import {setTimeout as delay} from "node:timers/promises";

const sortie = resolve(process.argv[2]);
const url = process.argv[3];
assert.match(url, /^http:\/\/127\.0\.0\.1:\d+\/$/, "Utiliser un serveur local de recette dédié");
await mkdir(join(sortie, "captures"), {recursive:true});
await mkdir(join(sortie, "sauvegardes"), {recursive:true});
const sauvegarde = join(sortie, "sauvegardes", "parole-recette.json");
const profil = await mkdtemp(join(tmpdir(), "vaisseau-playtest-"));
const navigateur = spawn(process.env.CHROMIUM || "chromium", [
    "--headless", ...(process.env.ESSAI_CONTENEUR === "1" ? ["--no-sandbox"] : []), "--disable-dev-shm-usage", "--window-size=1520,1040",
    "--remote-debugging-port=0", "--user-data-dir=" + profil, url,
]);
let messages = "";
navigateur.stderr.on("data", data => messages += data);
const sockets = [];
async function attendre(f, description) {
    for (let i = 0; i < 500; i++) {
        const valeur = await f();
        if (valeur) return valeur;
        await delay(120);
    }
    throw new Error(description);
}
async function connecter(page) {
    const socket = new WebSocket(page.webSocketDebuggerUrl);
    sockets.push(socket);
    await new Promise(resolve => socket.addEventListener("open", resolve, {once: true}));
    let compteur = 0;
    const rappels = new Map(), exceptions = [];
    socket.addEventListener("message", ({data}) => {
        const message = JSON.parse(data);
        if (message.method === "Runtime.exceptionThrown") exceptions.push(message.params.exceptionDetails.text);
        rappels.get(message.id)?.(message);
        rappels.delete(message.id);
    });
    const cdp = (method, params = {}) => new Promise(resolve => {
        const id = ++compteur;
        rappels.set(id, resolve);
        socket.send(JSON.stringify({id, method, params}));
    });
    await cdp("Runtime.enable");
    return {cdp, exceptions, async lire(expression) {
        const m = await cdp("Runtime.evaluate", {expression, awaitPromise: true, returnByValue: true});
        if (m.error || m.result.exceptionDetails) throw new Error(JSON.stringify(m.error || m.result.exceptionDetails));
        return m.result.result.value;
    }};
}
const etatServeur = () => fetch(url + "etat").then(r => r.json());
const trace = {};
const debut = Date.now();
try {
    const port = await attendre(() => /DevTools listening on ws:\/\/127\.0\.0\.1:(\d+)/.exec(messages)?.[1], "Chromium indisponible");
    const api = "http://127.0.0.1:" + port;
    const page = await connecter(await attendre(async () =>
        (await (await fetch(api + "/json/list")).json()).find(p => p.url === url), "Page absente"));
    const lire = page.lire.bind(page);
    const j = JSON.stringify;
    const clic = async (parent, texte) => {
        const action = `[...document.querySelectorAll(${j(parent + " button")})].find(b => b.textContent.trim() === ${j(texte)} && !b.disabled)`;
        assert.equal(await lire(`(async () => {const b = ${action}; if (!b) return false; b.click(); await requete; return true})()`), true, texte);
    };
    const id = id => lire(`(async () => {document.getElementById(${j(id)}).click(); await requete})()`);
    const visible = id => lire(`!document.getElementById(${j(id)}).hidden`);
    const commande = async demande => {
        const r = await lire(`demander(${j(demande)}).then(() => ({
            refus:etat.refus, instant:etat.instant, avance:etat.avance,
            lieu:etat.lieu, mission:etat.mission, decision:etat.decision, console:etat.console.at(-1),
            mode:etat.mode, capitaine:etat.capitaine,
        }))`);
        assert.equal(r.refus, null, JSON.stringify(r));
        return r;
    };
    const capture = async nom => {
        await delay(400);
        const m = await page.cdp("Page.captureScreenshot", {format: "png"});
        assert.ok(m.result?.data, nom);
        await writeFile(join(sortie, "captures", nom + ".png"), Buffer.from(m.result.data, "base64"));
    };
    let autre;
    if (process.argv.includes("--fin")) {
        await attendre(() => lire('typeof etat !== "undefined" && !!etat && etat.lieu === "Lune" && etat.mission == null'), "Carrière après décision absente");
        trace.relais = "Même serveur et même carrière après la décision.";
    } else {
        await attendre(() => lire('typeof etat !== "undefined" && !!etat?.accueil'), "Accueil absent");
        await capture("01-web-accueil");
        trace.scenarios = await lire("etat.scenarios.map(s => s.id)");
        assert.equal(trace.scenarios.length, 13);
        await lire(`document.getElementById("fichier").value = ${j(sauvegarde)}`);
        await clic("#accueil", "Prendre le commandement");
        assert.equal(await lire("etat.refus"), null);
        trace.commandement = await lire('({capitaine:etat.capitaine, vaisseau:etat.vaisseau, lieu:etat.lieu, instant:etat.instant, officiers:etat.officiers.map?.(x=>x.nom) || Object.keys(etat.officiers)})');
        await capture("02-web-commandement-interieur");
        await clic("#onglets", "Équipage");
        let selection = await lire('(()=>{const l=document.querySelector("#panneau tr.clic");l?.click();return Boolean(l)})()');
        assert.equal(selection, true);
        trace.dossier = await lire('document.querySelector("#panneau h2")?.textContent');
        await clic("#onglets", "Rapports");
        trace.rapports = await lire('document.querySelector("#panneau").innerText.slice(0,350)');
        await clic("#onglets", "Commandement");
        await clic("#panneau", "Appareiller");
        if (await lire("!!etat.decision && !etat.mission")) {
            trace.choixDepart = await lire("etat.decision.choix[0].texte");
            await commande({type:"ligne", ligne:"1"});
            if (await lire("!etat.mission")) await clic("#panneau", "Appareiller");
        }
        assert.equal(await lire("etat.en_route"), true);
        trace.depart = await lire('({mission:etat.mission.titre, instant:etat.instant, duree:etat.mission.duree})');
        await capture("03-web-voyage-calme");
        const avantVues = (await etatServeur()).instant;
        await id("vue3d");
        await id("parois-volume");
        await capture("04-web-3d-sans-parois-en-route");
        await id("vue2d");
        for (let i = 0; i < 2; i++) {
            await id("versAlentours");
            assert.ok(await visible("alentours"));
            if (!i) await capture("04-web-tactique-calme");
            await id("versAlentours");
            await id("versCarte");
            assert.ok(await visible("systeme"));
            if (!i) await capture("05-web-carte-stellaire");
            await id("versCarte");
        }
        assert.equal((await etatServeur()).instant, avantVues);
        trace.instantVues = avantVues;
        const nouvelle = await (await fetch(api + "/json/new?" + url, {method: "PUT"})).json();
        autre = await connecter(nouvelle);
        await attendre(() => autre.lire('typeof etat !== "undefined" && !!etat?.instant'), "Deuxième fenêtre non connectée");
        assert.equal((await etatServeur()).instant, avantVues);
        const avances = await Promise.all([page, autre].map(p =>
            p.lire('demander({type:"temps",secondes:30}).then(() => etat.avance)')));
        const apres = (await etatServeur()).instant;
        assert.equal(apres - avantVues, avances.reduce((s, a) => s + a.jouees, 0));
        trace.fenetres = {avances, avant:avantVues, apres};
        await page.cdp("Page.bringToFront");
        await lire('demander(controleTemps("prendre"))');
        trace.avancesVoyage = [];
        for (let i = 0; i < 44; i++) {
            const r = await commande({type:"temps", n:1440});
            trace.avancesVoyage.push(r.avance);
            assert.equal(r.avance.demandees, r.avance.jouees + r.avance.restantes);
            if (r.decision) break;
        }
        assert.ok(await lire("!!etat.decision"), "Décision d'arrivée non atteinte");
        trace.arrivee = await lire('({lieu:etat.lieu, instant:etat.instant, texte:etat.decision.texte, choix:etat.decision.choix})');
        await capture("06-web-decision-mission");
        for (let i = 0; i < 5 && await lire("!!etat.decision"); i++) {
            const option = await lire('document.querySelector("#decision .choix button:not(:disabled)")?.textContent');
            await clic("#decision .choix", option);
            assert.equal(await lire("etat.refus"), null);
        }
        assert.ok(await lire("etat.mission == null"));
    }
    await id("sauver");
    trace.sauvee = await lire('({lieu:etat.lieu, instant:etat.instant, capitaine:etat.capitaine, vaisseau:etat.vaisseau, credit:etat.credits})');
    assert.equal(trace.sauvee.lieu, "Lune");
    await id("accueilBouton");
    assert.ok(await lire("etat.accueil"));
    await lire(`document.getElementById("fichier").value = ${j(sauvegarde)}`);
    await clic("#accueil", "Prendre le commandement");
    assert.ok(await lire('etat.accueil && etat.refus.includes("déjà utilisé")'));
    trace.creationRefusee = true;
    await lire(`document.getElementById("fichier").value = ${j(sauvegarde)}`);
    await clic("#accueil", "Reprendre");
    trace.reprise = await lire('({lieu:etat.lieu, instant:etat.instant, capitaine:etat.capitaine, vaisseau:etat.vaisseau, credit:etat.credits})');
    assert.deepEqual(trace.reprise, trace.sauvee);
    await capture("07-web-reprise");
    assert.deepEqual([...page.exceptions, ...(autre?.exceptions || [])], []);
    trace.secondesMurales = (Date.now() - debut) / 1000;
    console.log(JSON.stringify(trace, null, 2));
} catch (error) {
    console.error(JSON.stringify(trace, null, 2));
    throw error;
} finally {
    for (const socket of sockets) socket.close();
    navigateur.kill();
    await new Promise(resolve => navigateur.once("exit", resolve));
    await rm(profil, {recursive:true, force:true, maxRetries:8, retryDelay:200});
}
