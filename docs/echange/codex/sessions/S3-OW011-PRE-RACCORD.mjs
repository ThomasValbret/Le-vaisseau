import assert from "node:assert/strict";
import {spawn} from "node:child_process";
import {mkdtemp, readFile, rm} from "node:fs/promises";
import {tmpdir} from "node:os";
import {join} from "node:path";
import {fileURLToPath} from "node:url";
import {createInterface} from "node:readline";
import {setTimeout as delay} from "node:timers/promises";
const dossier = await mkdtemp(join(tmpdir(), "S3-OW011-"));
const python = process.env.PYTHON || "python3";
const chromium = process.env.CHROMIUM || "chromium";
const fixture = fileURLToPath(new URL("./S3-OW011-PRE-RACCORD-fixture.py", import.meta.url));
const fichier = dossier + "/partie.json";
const mode = "neuf";
const raccordPublie = process.argv.includes("--raccord");
const processes = [];
async function demarrer(mode) {
    const proc = spawn(python,
        [fixture, mode, fichier],
        {env:{...process.env,PYTHONPATH:process.cwd()},stdio:["pipe","pipe","inherit"]});
    processes.push(proc);
    const lignes = createInterface({input:proc.stdout})[Symbol.asyncIterator]();
    const {value:url} = await lignes.next();
    assert.match(url,/^http:\/\/127\.0\.0\.1:/);
    return {proc,lignes,url};
}
let service;
let chrome, ws;
async function attendre(f, message) {
    for (let i=0; i<150; i++) {
        const valeur = await f();
        if (valeur) return valeur;
        await delay(200);
    }
    throw new Error(message);
}
try {
    service = await demarrer(mode);
    const {url} = service;
    chrome = spawn(chromium, ["--headless", "--no-sandbox", "--disable-dev-shm-usage",
        "--no-first-run", "--remote-debugging-port=0", "--user-data-dir=" + dossier, url],
        {stdio: ["ignore", "ignore", "pipe"]});
    let sortie = "";
    chrome.stderr.on("data", b => { sortie += b; });
    const port = await attendre(() => /DevTools listening on ws:\/\/127\.0\.0\.1:(\d+)/.exec(sortie)?.[1], sortie || "Chromium indisponible");
    const page = await attendre(async () => (await (await fetch("http://127.0.0.1:"+port+"/json/list")).json()).find(p => p.type === "page" && p.url === url), "Page absente");
    ws = new WebSocket(page.webSocketDebuggerUrl);
    await new Promise(resolve => ws.addEventListener("open", resolve, {once:true}));
    let id = 0;
    const enCours = new Map();
    ws.addEventListener("message", ({data}) => {
        const msg = JSON.parse(data);
        if (enCours.has(msg.id)) { enCours.get(msg.id)(msg); enCours.delete(msg.id); }
    });
    function cdp(method, params) {
        const n = ++id;
        return new Promise(resolve => { enCours.set(n, resolve); ws.send(JSON.stringify({id:n,method,params})); });
    }
    async function lire(expression) {
        const {result,error} = await cdp("Runtime.evaluate", {expression, awaitPromise:true,returnByValue:true});
        if (error || result.exceptionDetails) throw new Error(JSON.stringify(error || result.exceptionDetails));
        return result.result.value;
    }
    const verifier = async (condition, message) => attendre(() => lire(condition).catch(() => false), message);
    async function faits(cmd="faits") {
        service.proc.stdin.write(cmd+"\n");
        return JSON.parse((await service.lignes.next()).value);
    }
    const agir = demande => lire(`demander(${JSON.stringify(demande)})`);
    const avance = async secondes => {
        await agir({type:"temps",secondes});
        assert.equal(await lire("etat.refus"),null);
        assert.equal(await lire("etat.avance.jouees"),secondes);
    };
    const charger = async (suite, attente) => {
        service = suite;
        await cdp("Page.navigate",{url:suite.url});
        await verifier(`location.origin === ${JSON.stringify(new URL(suite.url).origin)} && ${attente}`, "Nouvelle carrière non affichée");
    };
    const marque = "Pièce privée OW-002 durable";
    const notice = "Notice d’échange OW-002 durable";
    const present = "etat?.mode === 'scene' && etat.scene?.genre === 'pourparlers' && !document.querySelector('#scene').hidden";
    await verifier("etat?.mode === 'bord' && Boolean(etat.decision)", "Décision de départ absente");
    const initial = await faits();
    const index = initial.recu.findIndex(x => x.donnees.texte.includes(marque));
    assert.ok(index >= 0);
    const piece = {type:"archives", service:"confidences", capitaine:initial.capitaine, a:index+1};
    async function ouvrir() {
        await agir(piece);
        assert.match(await lire("etat.archives.contenu.join(' ')"), /Pièce privée OW-002 durable/);
    }
    const verifierNotice = async accessible => {
        await agir({type:"ligne", ligne:"journal"});
        assert.equal(await lire(`etat.console.some(t => t.includes(${JSON.stringify(notice)}))`), accessible);
    };
    async function sauver() {
        assert.equal(await lire("document.querySelector('#sauver').disabled"), false);
        await lire("document.querySelector('#sauver').click(); requete");
        await verifier("etat.console.some(t => t.startsWith('Partie sauvegardée'))", "Sauvegarde non confirmée");
        assert.equal(await lire("etat.refus"),null);
        const contenu = JSON.parse(await readFile(fichier, "utf8"));
        assert.equal(contenu.version, 12);
        assert.deepEqual(contenu.mission.pourparlers, debut.point);
    }
    function stable(etat) {
        assert.deepEqual(etat.point,debut.point);
        assert.equal(etat.depart,1);
        assert.deepEqual(etat.notice,debut.notice);
        assert.deepEqual(etat.echanges,debut.echanges);
        assert.equal(etat.leurres.length,1);
        assert.equal(etat.leurres[0].id,debut.leurres[0].id);
    }
    async function suite() {
        const ancien = service.proc;
        ancien.kill();
        await new Promise(resolve => ancien.once("exit",resolve));
        const nouveau = await demarrer("reprise");
        assert.notEqual(nouveau.proc.pid,ancien.pid);
        return nouveau;
    }
    await ouvrir();
    await agir({type:"ligne",ligne:"1"});
    await verifier(present, "Scène de pourparlers absente");
    await lire(`(() => {
        const input = document.querySelector('#commandesScene input');
        input.value = 'promettre';
        input.form.requestSubmit();
        return requete;
    })()`);
    assert.equal(await lire("etat.refus"),null);
    const debut = await faits();
    const scene = await lire("etat.scene");
    assert.deepEqual(debut.point.dits, ["promettre"]);
    assert.equal(debut.depart,1);
    assert.equal(debut.leurres.length,1);
    assert.equal(debut.fil,false);
    assert.equal(debut.notice.length,1);
    assert.equal(debut.notice[0].capitaine_id,debut.id);
    console.log("OK archive privée effectivement ouverte avant la négociation, une promesse envoyée depuis le formulaire");
    await verifierNotice(true);
    await sauver();
    await charger(await suite(),present);
    const reprise = await faits();
    assert.equal(reprise.id,debut.id);
    assert.equal(reprise.instant,debut.instant);
    assert.deepEqual(reprise.leurres,debut.leurres);
    assert.deepEqual(reprise.recu,debut.recu);
    assert.deepEqual(await lire("etat.scene"),scene);
    stable(reprise);
    const remplace = await faits("remplacer");
    assert.equal(remplace.id,reprise.id);
    assert.equal(remplace.occurrence.id,reprise.occurrence.id);
    assert.equal(remplace.mois,reprise.mois+2);
    assert.ok(remplace.occurrence.depuis > reprise.occurrence.depuis);
    assert.deepEqual(remplace.etape,reprise.etape);
    assert.deepEqual(remplace.point,reprise.point);
    await lire("fetch('/etat').then(r=>r.json()).then(recevoir)");
    if (raccordPublie) {
        assert.equal(await lire("Boolean(etat.scene)"),false);
    } else {
        assert.deepEqual(await lire("etat.scene"),scene);
    }
    await agir({type:"ligne",ligne:"prouver"});
    if (raccordPublie) {
        assert.ok(await lire("etat.refus"), "L’ancienne réponse est encore acceptée");
    } else {
        assert.equal(await lire("etat.refus"),null);
    }
    const repondu = await faits();
    const reponses = raccordPublie ? ["promettre"] : ["promettre","prouver"];
    assert.deepEqual(repondu.point.dits,reponses);
    if (raccordPublie) assert.deepEqual(repondu.point,remplace.point);
    assert.equal(repondu.effet,null);
    assert.deepEqual(repondu.occurrence,remplace.occurrence);
    console.log(JSON.stringify({groupe:reprise.occurrence.id, ancienne:reprise.occurrence.depuis,
        remplacement:remplace.occurrence.depuis, dits:repondu.point.dits, effetResolution:repondu.effet}));
    console.log(raccordPublie
        ? "OK même titulaire : ancienne réponse refusée après remplacement."
        : "Écart avant raccord : le titulaire initial voit la scène et peut lui ajouter une réponse malgré la disparition puis le retour du même groupe.");
    await verifierNotice(true);
    const nouveau = await faits("releve");
    assert.notEqual(nouveau.id,debut.id);
    async function verifierSuccesseur() {
        assert.equal(await lire("etat.capitaine"),"Maud");
        assert.equal(await lire("Boolean(etat.scene)"),false);
        assert.equal(await lire("document.querySelector('#scene').hidden"),true);
        assert.equal(await lire("etat.archives"),null);
        assert.equal(await lire(`fetch('/etat').then(r=>r.text()).then(t=>t.includes(${JSON.stringify(marque)}))`),false);
        await agir(piece);
        assert.match(await lire("etat.refus"),/destinataire a changé/);
        await agir({...piece, capitaine:nouveau.capitaine});
        assert.match(await lire("etat.refus"),/pièce n'est pas disponible/);
        await verifierNotice(false);
        await agir({type:"ligne",ligne:"prouver"});
        assert.match(await lire("etat.refus"),/contexte actuel/);
    }
    await lire("fetch('/etat').then(r=>r.json()).then(recevoir)");
    await verifierSuccesseur();
    await avance(7);
    const apres = await faits();
    assert.equal(apres.instant,remplace.instant+7);
    assert.deepEqual(apres.recu,[]);
    assert.deepEqual(apres.point.dits,reponses);
    assert.deepEqual(apres.occurrence,remplace.occurrence);
    await agir({type:"sauver",fichier});
    assert.equal(await lire("etat.refus"),null);
    await charger(await suite(),"etat?.capitaine === 'Maud'");
    await verifierSuccesseur();
    const restaure = await faits();
    assert.equal(restaure.instant,apres.instant);
    assert.deepEqual(restaure.recu,[]);
    assert.deepEqual(restaure.point,apres.point);
    assert.deepEqual(restaure.occurrence,apres.occurrence);
    console.log("OK garde des reçus après relève : la relève refuse l’ancienne réponse et les reçus restent privés après reprise.");

} finally {
    ws?.close();
    chrome?.kill();
    for (const p of processes) p.kill();
    await delay(300);
    await rm(dossier,{recursive:true,force:true,maxRetries:3});
}
