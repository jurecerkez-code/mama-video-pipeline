// Jure's review page in a real browser. Run by tests/unit/test_review_ui.py, which serves two jobs with a good version and a video the
// gate stopped after it. Prints one JSON line with what each button said; exits 1 on a page error.
const path = require('path');
const puppeteer = require(process.env.PUPPETEER || path.join(__dirname, '../../server/graphics/node_modules/puppeteer-core'));
const [base, code] = process.argv.slice(2);
const wait = ms => new Promise(r => setTimeout(r, ms));
(async () => {
  const b = await puppeteer.launch({ executablePath: process.env.CHROME, args: ['--no-sandbox'] });
  const p = await b.newPage(), res = { errors: [] };
  p.on('pageerror', e => res.errors.push(e.message));
  const open = async job => { await p.goto(`${base}/review/login?code=${code}&job=${job}`); await p.waitForFunction(() => location.pathname !== '/review/login' && document.querySelector('#tabs button')); await wait(100); };
  const says = () => p.evaluate(() => { const t = id => { const e = document.getElementById(id); return e.hidden ? '' : e.textContent + (e.disabled ? ' (ne)' : ''); };
    return [[...document.querySelectorAll('#tabs button')].map(x => (x.className === 'on' ? '*' : '') + x.textContent).join(' '), t('release'), t('revise'), t('state')]; });
  const tab = async name => { await p.evaluate(n => [...document.querySelectorAll('#tabs button')].find(x => x.textContent === n).click(), name); await wait(100); };
  const press = async (id, text) => { await p.click('#' + id); await p.waitForFunction(t => document.querySelector('#msg').textContent.includes(t), {}, text); await wait(150); return p.$eval('#msg', e => e.textContent); };

  await open('STAY'); res.stopped = await says(); res.src = await p.$eval('#video', v => v.src);
  await tab('v1'); res.good = await says();
  await p.type('#text', 'kraće'); res.typed = await says(); await p.$eval('#text', e => { e.value = ''; e.dispatchEvent(new Event('input')); });
  res.stayed = [await press('release', 'Gotovo'), ...(await says())];

  await open('SEND'); res.sent = [await press('release', 'Gotovo'), ...(await says())];
  await tab('v1'); res.older = await says();                               // an older one: nothing to press by mistake
  await tab('v2'); await p.type('#text', 'naslov kraći'); res.asked = [await press('revise', 'Hermes radi'), ...(await says())];

  await b.close();
  console.log(JSON.stringify(res));
  process.exit(res.errors.length ? 1 : 0);
})().catch(e => { console.error(e); process.exit(2); });
