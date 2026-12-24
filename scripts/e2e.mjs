// Essai de bout en bout : ouvre le fichier HTML livré et y joue comme un humain.
import { createRequire } from 'node:module';
import { mkdirSync } from 'node:fs';
import { resolve } from 'node:path';

const require = createRequire('/opt/node22/lib/node_modules/');
const { chromium } = require('playwright');
const fichier = resolve(process.argv[2] ?? 'dist/index.html');
mkdirSync('.captures', { recursive: true });

const etapes = [];
const erreurs = [];
const navigateur = await chromium.launch();
const page = await navigateur.newPage({ viewport: { width: 1440, height: 900 } });
page.setDefaultTimeout(6000);
page.on('pageerror', (e) => erreurs.push(e.message));
page.on('console', (m) => m.type() === 'error' && erreurs.push(m.text()));
const etape = async (nom, f) => { await f(); etapes.push(nom); await page.screenshot({ path: `.captures/e2e-${String(etapes.length).padStart(2, '0')}.png` }); };
const passer = async (sel, ms = 20000) => {
  const fin = Date.now() + ms;
  while (Date.now() < fin) { if (await page.locator(sel).count()) return; await page.keyboard.press('3'); await page.waitForTimeout(120); }
  throw new Error(`Rien ne vient : ${sel}`);
};
const lieu = async (pont, cote) => {
  const b = await page.locator('canvas').boundingBox();
  await page.mouse.click(b.x + b.width * (cote === 'g' ? 0.4 : 0.62), b.y + 46 + (pont - 0.5) * ((b.height - 96) / 12));
};

try {
  await etape("l'ouverture montre deux versions contraires", async () => {
    await page.goto(`file://${fichier}?graine=12`);
    if (await page.locator('.versus > div').count() !== 2) throw new Error('deux versions attendues');
    await page.click('[data-test=commencer]');
  });
  await etape("l'eau est affichée comme contredite", async () => { await page.waitForSelector('[data-test=stock-eau].contredit'); });
  await etape('parler à un officier', async () => {
    await page.click('.onglets >> text=Équipage'); await page.locator('.personne').nth(1).click();
    await page.click('[data-test=parler]'); await page.click('.sujets >> text=Que dit-on à bord');
    if (await page.locator('.lignes .autre').count() < 2) throw new Error('pas de réponse');
    await page.click('[data-test=raccrocher]');
  });
  await etape('marcher jusqu\'au réservoir et sonder', async () => {
    await lieu(8, 'g'); await page.click('[data-test=aller]');
    await passer('[data-test=inspecter]:not([disabled])'); await page.click('[data-test=inspecter]');
    await passer('.trouvailles'); await page.waitForSelector('[data-test=stock-eau].vu');
  });
  await etape('signer une conclusion juste et fixer un sort', async () => {
    await page.click('.onglets >> text=Affaires'); await page.click('[data-test=hyp-ing]');
    await page.click('[data-test=signer]'); await page.click('[data-test=sort-relever]');
  });
  await etape('atteindre le bilan', async () => { await passer('[data-test=bilan]'); });
} catch (e) { erreurs.push(String(e.message).split('\n')[0]); await page.screenshot({ path: '.captures/e2e-echec.png' }); }
await navigateur.close();
console.log(JSON.stringify({ fichier: process.argv[2] ?? 'dist/index.html', etapes, erreurs }, null, 1));
process.exit(erreurs.length ? 1 : 0);
