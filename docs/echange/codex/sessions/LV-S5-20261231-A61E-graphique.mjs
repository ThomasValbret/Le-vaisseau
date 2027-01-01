import assert from "node:assert/strict";
import {spawn} from "node:child_process";
import {mkdtemp, writeFile, rm} from "node:fs/promises";
import {tmpdir} from "node:os";
import {join, resolve} from "node:path";
import {createInterface} from "node:readline";
import {setTimeout as delay} from "node:timers/promises";

const sortie = resolve(process.argv[2] || ".");
const profil = await mkdtemp(join(tmpdir(), "vaisseau-s5-"));
const adresse = "http://127.0.0.1:";
const service = spawn(process.env.PYTHON || "python3", ["-u", "-c", `
import json
from threading import Thread
from vaisseau.jeu import Jeu
from vaisseau.serveur import creer_serveur
jeu = Jeu()
serveur = creer_serveur(jeu=jeu)
Thread(target=serveur.serve_forever, daemon=True).start()
print(f"http://127.0.0.1:{serveur.server_address[1]}/", flush=True)
for _ in __import__("sys").stdin:
    with jeu.verrou:
        print(json.dumps(jeu.c.exporter(), sort_keys=True), flush=True)
`]);
service.stderr.pipe(process.stderr);
const lignes = createInterface({input: service.stdout})[Symbol.asyncIterator]();
const {value: url} = await lignes.next();
assert.match(url, /^http:\/\/127\.0\.0\.1:/);
const chrome = spawn(process.env.CHROMIUM || "chromium", ["--headless", "--no-sandbox", "--disable-dev-shm-usage",
    "--window-size=1440,1000", "--remote-debugging-port=0", `--user-data-dir=${profil}`, url]);
let messagesChrome = "";
chrome.stderr.on("data", data => messagesChrome += data);
const sockets = [];
async function attendre(f, message) {
    for (let i = 0; i < 240; i++) {
        const valeur = await f();
        if (valeur) return valeur;
        await delay(150);
    }
    throw new Error(message);
}
async function sauvegarde() {
    service.stdin.write("état\n");
    return (await lignes.next()).value;
}
try {
    const port = await attendre(() => /DevTools listening on ws:\/\/127\.0\.0\.1:(\d+)/.exec(messagesChrome)?.[1], "Chromium indisponible");
    async function relier(page) {
        const socket = new WebSocket(page.webSocketDebuggerUrl);
        sockets.push(socket);
        await new Promise(resolve => socket.addEventListener("open", resolve, {once: true}));
        const appels = new Map(), erreurs = [];
        let id = 0;
        socket.addEventListener("message", ({data}) => {
            const m = JSON.parse(data);
            if (m.method === "Runtime.exceptionThrown") erreurs.push(m.params.exceptionDetails.text);
            if (!appels.has(m.id)) return;
            appels.get(m.id)(m);
            appels.delete(m.id);
        });
        function cdp(method, params = {}) {
            const no = ++id;
            return new Promise(resolve => {appels.set(no, resolve); socket.send(JSON.stringify({id: no, method, params}));});
        }
        await cdp("Runtime.enable");
        return {erreurs, cdp, async lire(expression) {
            const m = await cdp("Runtime.evaluate", {expression, awaitPromise: true, returnByValue: true});
            if (m.error || m.result.exceptionDetails) throw new Error(JSON.stringify(m.error || m.result.exceptionDetails));
            return m.result.result.value;
        }};
    }
    const api = adresse + port;
    const a = await relier(await attendre(async () => (await (await fetch(api + "/json/list")).json()).find(x => x.url === url), "Page absente"));
    await attendre(() => a.lire('Boolean(document.getElementById("vue3d") && !document.getElementById("vue3d").disabled && document.querySelector("#onglets button"))'), "Carrière non chargée");
    const initial = await sauvegarde();
    const cliquer = (page, id) => page.lire(`document.getElementById(${JSON.stringify(id)}).click()`);
    const visible = (page, id) => page.lire(`!document.getElementById(${JSON.stringify(id)}).hidden`);
    for (let i = 0; i < 2; i++) {
        await cliquer(a, "vue3d");
        await attendre(() => visible(a, "volume"), "Volume absent");
        assert.ok(await a.lire('planRecu.tuiles.some(t => volumesPlan[[t.x,t.y,t.z || 0].join()] && t.etat == null)'));
        assert.ok(await a.lire('planRecu.tuiles.every(t => !("volume" in t))'));
        await cliquer(a, "coupe-volume");
        await cliquer(a, "coupe-volume");
        await cliquer(a, "versCarte");
        await attendre(() => visible(a, "systeme"), "Carte stellaire absente");
        assert.equal(await a.lire('document.querySelector("#cote-systeme #panneau-commandement") !== null'), true);
        await cliquer(a, "versAlentours");
        await attendre(() => visible(a, "alentours"), "Carte tactique absente");
        assert.equal(await a.lire('document.querySelector("#cote-alentours #panneau-commandement") !== null'), true);
        await cliquer(a, "vue2d");
        await attendre(() => visible(a, "bord"), "Coupe 2D absente");
    }
    await cliquer(a, "vue3d");
    await attendre(() => a.lire(`(() => {
        const c = document.getElementById("volume"), g = c.getContext("2d");
        const p = g.getImageData(0, 0, c.width, c.height).data;
        for (let i=0; i<p.length; i+=4) if (p[i + 2] > 44 && p[i + 3] === 255) return true; return false;
    })()`), "Le plan 3D ne dessine aucun volume");
    assert.equal(await sauvegarde(), initial);
    const capture = await a.cdp("Page.captureScreenshot", {format: "png"});
    await writeFile(join(sortie, "interieur-3d.png"), Buffer.from(capture.result.data, "base64"));

    // Un clic physique sur une face doit ouvrir le menu attaché à la même case.
    const dims = await a.lire(`(() => {const r = document.getElementById("volume").getBoundingClientRect();
      return {x:r.x,y:r.y,w:r.width,h:r.height};})()`);
    let menu = false;
    for (let y = .4; !menu && y <= .7; y += .035) {
        for (let x = .35; !menu && x <= .65; x += .035) {
            const p = {x:dims.x + dims.w*x, y:dims.y + dims.h*y, button:"left", clickCount:1};
            await a.cdp("Input.dispatchMouseEvent", {...p, type:"mousePressed"});
            await a.cdp("Input.dispatchMouseEvent", {...p, type:"mouseReleased"});
            menu = await visible(a, "menu");
        }
    }
    assert.equal(menu, true);
    assert.equal(await sauvegarde(), initial);

    const autrePage = await (await fetch(api + "/json/new?" + url, {method: "PUT"})).json();
    const b = await relier(autrePage);
    await attendre(() => b.lire("typeof etat !== 'undefined' && !!etat"), "Deuxième fenêtre absente");
    assert.equal(await sauvegarde(), initial);
    const avant = await a.lire("etat.instant");
    await a.lire('demander(controleTemps("prendre"))');
    const ancienTicket = await a.lire("ticketTemps");
    await b.lire('demander(controleTemps("prendre"))');
    await a.lire('demander({type:"temps",secondes:13})');
    const refuse = await a.lire("derniereAvance");
    assert.deepEqual(refuse, {demandees:13,jouees:0,restantes:13});
    const demande = await b.lire(`JSON.stringify({type:"temps",secondes:7,fenetre:fenetreTemps,ticket_temps:ticketTemps})`);
    const resultats = await Promise.all([0,1].map(() => fetch(url + "commande", {method:"POST",
        headers:{"Content-Type":"application/json"}, body:demande}).then(r => r.json())));
    assert.deepEqual(resultats.map(r => r.avance.jouees).sort(), [0,7]);
    assert.ok(resultats.every(r => r.instant === avant + 7));
    await cliquer(a, "avance-reste");
    await attendre(() => a.lire("etat.instant"), "Reprise du solde indisponible");
    await a.lire("requete");
    assert.deepEqual(await a.lire("derniereAvance"), {demandees:13,jouees:13,restantes:0});
    assert.equal(await a.lire("etat.instant"), avant + 20);
    await a.cdp("Page.bringToFront");
    await attendre(() => a.lire("!document.hidden"), "Première fenêtre restée en arrière-plan");
    await a.lire("regler(1)");
    await attendre(() => a.lire("vitesse === 1"), "Temps réel indisponible");
    const instantChantier = await attendre(() => a.lire(`(async () => {
        if (occupe) return 0;
        await ouvrirOnglet("chantier");
        return etat.vitrine === "chantier" ? etat.instant : 0;
    })()`), "Chantier inaccessible pendant l’avance");
    assert.equal(await a.lire("vitesse"), 1);
    await attendre(() => a.lire("etat.instant > " + instantChantier), "Temps arrêté par l’ouverture du chantier");
    await a.lire("regler(0)");
    await a.lire("requete");
    assert.equal(await a.lire("vitesse"), 0);
    assert.ok(ancienTicket);
    assert.deepEqual(a.erreurs.concat(b.erreurs), []);
    console.log(JSON.stringify({service:service.pid, chromium:chrome.pid, instantInitial:avant,
        instantApresDoublon:avant + 7, instantApresReprise:avant + 20,
        revendicationPerimee:refuse, doublon:resultats.map(r => r.avance)}));
} finally {
    sockets.forEach(s => s.close());
    chrome.kill();
    service.kill();
    await delay(400);
    await rm(profil, {recursive:true, force:true});
}
