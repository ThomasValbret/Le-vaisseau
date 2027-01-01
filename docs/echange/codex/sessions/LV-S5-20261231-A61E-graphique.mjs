import assert from "node:assert/strict";
import {spawn} from "node:child_process";
import {createHash} from "node:crypto";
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
let bureau;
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
    async function stable(page) {
        await attendre(() => page.lire("!sale"), "Vue non rafraîchie");
        await page.lire('document.fonts.ready.then(() => true)');
    }
    async function capturer(page, nom) {
        await stable(page);
        const c = await page.cdp("Page.captureScreenshot", {format:"png"});
        await writeFile(join(sortie, nom+".png"), Buffer.from(c.result.data, "base64"));
    }
    const imageVolume = async page => {
        await stable(page);
        const donnees = await page.lire(`new Promise(resolve => requestAnimationFrame(() =>
            requestAnimationFrame(() => resolve(document.getElementById("volume").toDataURL()))))`);
        return createHash("sha256").update(donnees).digest("hex");
    };
    async function verifierProjection(page, suffixe) {
        await cliquer(page, "vue3d");
        assert.ok(await visible(page, "volume"));
        assert.match(await page.lire('document.querySelector(".briefing").innerText'), /Première parole/);
        assert.match(await page.lire('document.querySelector(".briefing").innerText'), /Terre → Lune/);
        const cadre = await imageVolume(page);
        await page.lire('document.querySelector("[data-volume=\\"15\\"]").click()');
        assert.notEqual(await imageVolume(page), cadre);
        await page.lire('for (let i=0; i<23; i++) document.querySelector("[data-volume=\\"15\\"]").click()');
        assert.equal(await imageVolume(page), cadre);
        const toile = await page.lire(`(() => {
            const r = document.getElementById("volume").getBoundingClientRect();
            return {x:r.x+r.width*.5, y:r.y+r.height*.46};
        })()`);
        await page.cdp("Input.dispatchMouseEvent", {type:"mousePressed", ...toile, button:"left", buttons:1, clickCount:1});
        await page.cdp("Input.dispatchMouseEvent", {type:"mouseMoved", x:toile.x+70, y:toile.y+120, buttons:1});
        await page.cdp("Input.dispatchMouseEvent", {type:"mouseReleased", x:toile.x+70, y:toile.y+120, button:"left", clickCount:1});
        assert.notEqual(await imageVolume(page), cadre);
        await page.lire('document.getElementById("volume").dispatchEvent(new KeyboardEvent("keydown",{key:"ArrowRight",shiftKey:true}))');
        const rouleau = await imageVolume(page);
        await page.lire('document.getElementById("volume").dispatchEvent(new KeyboardEvent("keydown",{key:"ArrowLeft",shiftKey:true}))');
        assert.notEqual(await imageVolume(page), rouleau);
        await cliquer(page, "recadrer-volume");
        assert.equal(await imageVolume(page), cadre);
        await cliquer(page, "parois-volume");
        assert.equal(await page.lire('document.getElementById("parois-volume").getAttribute("aria-pressed")'), "true");
        assert.notEqual(await imageVolume(page), cadre);
        const capture = await page.cdp("Page.captureScreenshot", {format: "png"});
        await writeFile(join(sortie, `parois-masquees-${suffixe}.png`), Buffer.from(capture.result.data, "base64"));
        await cliquer(page, "parois-volume");
        assert.equal(await imageVolume(page), cadre);
        const pont = await page.lire("etage");
        await cliquer(page, "exterieur-volume");
        const exterieur = await imageVolume(page);
        assert.notEqual(exterieur, cadre);
        await capturer(page, "exterieur-" + suffixe);
        await page.lire("volume.tourner(0,-95)");
        assert.notEqual(await imageVolume(page), exterieur);
        await capturer(page, "propulsion-" + suffixe);
        await page.lire("volume.tourner(360,95,360)");
        assert.equal(await imageVolume(page), exterieur);
        await cliquer(page, "dessus-volume");
        assert.notEqual(await imageVolume(page), exterieur);
        await capturer(page, "dessus-"+suffixe);
        const cible = await page.lire(`(() => {
            const r = $("volume").getBoundingClientRect();
            return {x:r.x+r.width*.5,y:r.y+r.height*.46,button:"left",clickCount:1};
        })()`);
        for (const type of ["mousePressed","mouseReleased"]) {
            await page.cdp("Input.dispatchMouseEvent", {...cible,type});
        }
        assert.ok(await visible(page, "menu"));
        assert.match(await page.lire('$("menu").textContent'), /Voir ce pont en coupe/);
        await page.lire('document.querySelector("#menu button").click()');
        assert.equal(await page.lire('isolerVolume && $("exterieur-volume").getAttribute("aria-pressed") === "false"'), true);
        await cliquer(page, "coupe-volume");
        await cliquer(page, "exterieur-volume");
        await cliquer(page, "recadrer-volume");
        await cliquer(page, "coupe-volume");
        const images = new Set();
        const nombre = await page.lire("etages");
        for (let i = 0; i < nombre; i++) {
            await page.lire('document.querySelectorAll("[data-pont]")['+i+'].click()');
            assert.equal(await page.lire("etage"), i);
            images.add(await imageVolume(page));
            if (i === 4) await capturer(page, "pont-haut-" + suffixe);
        }
        assert.equal(images.size, nombre);
        await page.lire("changerEtage("+pont+")");
        await cliquer(page, "coupe-volume");
        await cliquer(page, "exterieur-volume");
        assert.equal(await imageVolume(page), cadre);
    }
    // Variations d'atelier hors carrière. Comparer les pixels des mêmes
    // pièces en ne variant que le matériau ou la version, sans ordre au jeu.
    const variantes = await a.lire(`(() => {
        const c = document.createElement("canvas");
        c.width = c.height = 96;
        const g = c.getContext("2d");
        const rendu = (materiau, aimants) => {
            const t = {type:"reacteur",materiau};
            g.fillStyle = carene.finition(t).fond;
            g.fillRect(0,0,96,96);
            carene.marquer(g,{versions:{reacteur:{aimants}}}, t,0,0,96,96);
            return c.toDataURL();
        };
        return [new Set(Object.keys(MATERIAUX).map(m => rendu(m,"niobium"))).size,
            new Set(["niobium","haute_temperature","nues","ambiantes"].map(a => rendu("acier",a))).size,
            carene.technologie({}, {type:"reacteur"}).variantes.length,
            carene.finition({}).fond !== carene.finition({materiau:"acier"}).fond];
    })()`);
    assert.deepEqual(variantes, [6,4,0,true]);
    await attendre(() => a.lire('document.querySelectorAll(".portraits button canvas").length===etat.gens.length'), "Portraits");
    await attendre(() => a.lire('Array.from(document.querySelectorAll(".portraits canvas")).every(c=>c.width===120)'),"Images non chargées");
    await capturer(a,"commandement-2d");
    const habitation = await a.lire("etage");
    await a.lire("changerEtage(1)");
    await capturer(a, "machines");
    await a.lire(`(() => {
        const t = planRecu.tuiles.find(t => t.type === "reacteur" && t.z === etage);
        cliquer(t.x+.5,t.y+.5);
    })()`);
    const fiche = await a.lire('$("menu").textContent');
    assert.match(fiche, /haute température/);
    assert.match(fiche, /hélium 3/);
    assert.ok(await a.lire(`(() => {
        const c = document.querySelector("#menu .echantillon"), bouton = document.querySelector("#menu button");
        if (!c || !bouton || c.offsetWidth > 60 || c.offsetHeight > 30) return false;
        const r = bouton.getBoundingClientRect();
        return document.elementFromPoint(r.x+r.width/2,r.y+r.height/2) === bouton;
    })()`), "L'échantillon masque les commandes");
    await capturer(a,"montage");
    await a.lire("changerEtage(4)");
    await capturer(a,"passerelle");
    await a.lire("changerEtage("+habitation+")");
    await a.lire('ouvrirOnglet("chantier")');
    const palette = await a.lire(`(() => {
        const liste = () => document.querySelector('select[aria-label="Matériau"]');
        const boutons = () => [...document.querySelectorAll(".nuancier button")];
        const initial = liste().selectedIndex, n = boutons().length;
        if (!n || n !== liste().length) return false;
        const apercus = new Set();
        for (let i=0; i<n; i++) {
            boutons()[i].click();
            if (liste().selectedIndex !== i || boutons()[i].getAttribute("aria-pressed") !== "true") return false;
            apercus.add(boutons()[i].querySelector("canvas").toDataURL());
        }
        boutons()[initial].click();
        document.querySelector(".nuancier").scrollIntoView({block:"center"});
        return apercus.size === n && n > 1;
    })()`);
    assert.equal(palette, true);
    await capturer(a,"materiaux");
    await a.lire('ouvrirOnglet("commandement")');
    await a.lire('document.querySelector(".portraits button").click()');
    await attendre(() => a.lire('onglet==="dossier"'), "Dossier");
    for (const nom of ["equipage","medical","rapports","travail","renseignement","port","cale","commandement"]) {
        await a.lire('ouvrirOnglet("'+nom+'")');
        assert.equal(await a.lire("onglet"), nom);
        await a.lire('$("panneau").scrollTop=0');
        await capturer(a,nom);
        if (nom === "cale") {
            await a.lire('$("panneau").scrollTop=$("panneau").scrollHeight');
            await capturer(a,"inventaire");
        }
    }
    assert.equal(await sauvegarde(), initial);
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
    await verifierProjection(a, "web");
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

    let autrePage;
    if (process.env.DISPLAY && process.env.ESSAI_BUREAU === "1") {
        const navigateur = join(profil, "lanceur");
        await writeFile(navigateur, '#!/bin/sh\nexec "$CHROMIUM_S5" --no-sandbox --disable-dev-shm-usage --window-size=1440,1000 --remote-debugging-port=0 --user-data-dir="$PROFIL_BUREAU" "$@"\n', {mode:0o700});
        bureau = spawn(process.env.PYTHON || "python3", ["-m", "vaisseau", "--fenetre", url], {
            env:{...process.env, VAISSEAU_CHROMIUM:navigateur, CHROMIUM_S5:process.env.CHROMIUM || "chromium",
                PROFIL_BUREAU:join(profil,"bureau")}, detached:true
        });
        let messagesBureau = "";
        bureau.stderr.on("data", data => messagesBureau += data);
        const portBureau = await attendre(() => /DevTools listening on ws:\/\/127\.0\.0\.1:(\d+)/.exec(messagesBureau)?.[1], "Fenêtre bureau indisponible");
        const apiBureau = adresse + portBureau;
        const version = await (await fetch(apiBureau + "/json/version")).json();
        assert.doesNotMatch(version["User-Agent"], /HeadlessChrome/);
        autrePage = await attendre(async () => (await (await fetch(apiBureau + "/json/list")).json()).find(x => x.url === url), "Carrière absente du bureau");
    } else {
        autrePage = await (await fetch(api + "/json/new?" + url, {method: "PUT"})).json();
    }
    const b = await relier(autrePage);
    await attendre(() => b.lire("typeof etat !== 'undefined' && !!etat"), "Deuxième fenêtre absente");
    await verifierProjection(b, bureau ? "bureau" : "seconde-page");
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
    console.log(JSON.stringify({service:service.pid, chromium:chrome.pid, bureau:!!bureau, instantInitial:avant,
        instantApresDoublon:avant + 7, instantApresReprise:avant + 20,
        revendicationPerimee:refuse, doublon:resultats.map(r => r.avance)}));
} finally {
    sockets.forEach(s => s.close());
    chrome.kill();
    if (bureau && bureau.exitCode === null) process.kill(-bureau.pid);
    service.kill();
    await delay(400);
    await rm(profil, {recursive:true, force:true});
}
