// "Moji videi" clicked through as mom would, on the preview stand in (no server, no pywebview).
// Run by tests/unit/test_client_ui.py when Node, puppeteer-core and a Chrome are on the machine.
// Prints one JSON line with what each pause offered; exits 1 on a page error.
const path = require('path');
const puppeteer = require(process.env.PUPPETEER || path.join(__dirname, '../../server/graphics/node_modules/puppeteer-core'));
const page = 'file://' + path.join(__dirname, '../../client/ui/index.html');
const wait = ms => new Promise(r => setTimeout(r, ms));
(async () => {
  const b = await puppeteer.launch({ executablePath: process.env.CHROME, args: ['--no-sandbox'] });
  const res = { errors: [] };
  for (const theme of ['light', 'dark']) {
    const p = await b.newPage();
    p.on('pageerror', e => res.errors.push(theme + ': ' + e.message));
    await p.setViewport({ width: 960, height: 640 });
    await p.emulateMediaFeatures([{ name: 'prefers-color-scheme', value: theme }]);
    await p.goto(page, { waitUntil: 'load' });
    await p.waitForFunction(() => document.querySelector('.screen.on') && !document.querySelector('#videos-card').hidden, { timeout: 10000 });
    await wait(400);  // the cards rise in (app.css), a click lands once they stand
    const r = res[theme] = {};
    r.theme = await p.evaluate(() => document.documentElement.dataset.theme);
    r.card = await p.$eval('#videos-card', e => !e.hidden);
    r.add = await p.$eval('#add-clips', b => b.textContent);
    await p.click('#videos-card'); await p.waitForSelector('.vitem'); await wait(100);
    r.list = await p.$$eval('.vitem b', bs => bs.map(b => b.textContent));
    await p.click('.vitem');
    await p.waitForFunction(() => document.querySelector('#video').classList.contains('on'));
    const at = async t => {
      await p.evaluate(t => { const v = document.querySelector('#player'); v.dispatchEvent(new Event('pause')); window.videos._st.t = t; }, t);
      await p.evaluate(t => { document.querySelector('#scrub').value = String(t); document.querySelector('#scrub').dispatchEvent(new Event('input')); }, t);
      await wait(100);
      return p.$$eval('.kind', bs => bs.map(b => b.querySelector('span + span').firstChild.textContent));
    };
    r.at2 = await at(2); r.at73 = await at(73); r.at115 = await at(115); r.at40 = await at(40);
    r.main = await p.$$eval('#video .bar .btn', b => b.filter(x => !x.hidden).map(x => x.textContent));
    // Nothing to scroll at the smallest window (976 x 640 inside), on a second with the most buttons and one change
    await at(73); r.scroll = await p.evaluate(() => { const e = document.querySelector('#panel'); return e.scrollHeight - e.clientHeight; });
    await at(115);
    r.legend = await p.$$eval('#tl-legend span', s => s.map(x => x.textContent));
    await at(40); await p.type('#here-text', 'ovdje slika'); await p.click('#here-add');
    r.comment = await p.$$eval('.mine li', l => l.map(x => x.textContent)); await p.click('.mine [data-rm]');
    // she types and never presses Dodaj or Spremi: moves on, goes back to the list, opens the video again, sends
    const buttons = () => p.$$eval('#video .bar .btn', b => b.filter(x => !x.hidden).map(x => x.textContent)), mine = sel => p.$$eval(sel, l => l.map(x => x.textContent));
    await at(40); await p.type('#here-text', 'samo upisano'); r.typed = await buttons();
    await at(72); r.moved = await mine('.mine li');
    await p.evaluate(() => [...document.querySelectorAll('.kind')].find(b => b.textContent.startsWith('Titlovi')).click());
    await p.click('#f-cancel'); r.cancel = await buttons();
    await p.evaluate(() => { window.videos._st.t = 50; [...document.querySelectorAll('.kind')].find(b => b.textContent.startsWith('Titlovi')).click(); });
    await p.$eval('#f-text', e => { e.value = 'Drugačije.'; }); await p.click('#video-back'); await p.waitForFunction(() => document.querySelector('#videos.on') && document.querySelector('.vitem'));
    await p.click('.vitem'); await p.waitForSelector('#video.on'); r.kept = (await mine('.mine li')).length;
    await p.type('#general', 'još i ovo'); await p.click('#send-changes'); r.shown = await mine('#confirm-list li'); await p.click('#confirm-back');
    const clear = async () => { while (await p.$('.mine [data-rm]')) await p.click('.mine [data-rm]'); };
    await clear(); r.none = await buttons();
    // and in every other way she can leave a sentence standing in the box
    const again = async () => { await p.evaluate(() => window.app.openVideos({})); await p.waitForFunction(() => document.querySelector('#videos.on') && document.querySelector('.vitem')); };
    const enter = async id => { await p.click(`.vitem[data-id=${id}]`); await p.waitForSelector('#video.on'); await wait(50); };
    const left = r.left = {};
    await at(40); await p.type('#here-text', 'prvo'); await p.click('#here-add'); await p.type('#here-text', 'drugo'); await p.click('.mine [data-rm]'); left.cross = await mine('.mine li'); await clear();
    await at(40); await p.type('#here-text', 'zatvorila'); await p.evaluate(() => window.app.hidden()); await again(); await enter('J1'); left.closed = await mine('.mine li'); await clear();
    await at(40); await p.type('#here-text', 'starije'); await p.evaluate(() => { document.querySelector('#older').hidden = false; }); await p.click('#older'); await p.waitForSelector('#older-s.on'); await p.click('#older-list button'); await p.waitForSelector('#video.on'); await wait(50);
    left.older = await mine('.mine li'); await clear();
    await at(40); await p.evaluate(() => [...document.querySelectorAll('.kind')].find(b => b.textContent.startsWith('Zvuk')).click()); await p.type('#f-note', 'šušti'); left.soundButton = await buttons(); await at(50); left.sound = await mine('.mine li');
    await again(); await enter('J2'); left.other = await mine('.mine li'); await again(); await enter('J1'); left.back = await mine('.mine li'); await clear();
    await at(40); await p.click('#download'); await p.type('#here-text', 'dok se skida'); await p.waitForSelector('#saved button'); left.loading = await mine('.mine li'); left.loadingButton = await buttons(); await clear();
    await p.evaluate(() => { const v = document.querySelector('#player'); let on = true; Object.defineProperty(v, 'paused', { configurable: true, get: () => !on }); v._pause = v.pause; v.pause = () => { on = false; setTimeout(() => v.dispatchEvent(new Event('pause')), 30); }; });
    await p.click('#download'); await p.waitForSelector('#saved button'); await wait(120); left.playing = await p.$eval('#panel', e => e.textContent.includes('Video je spremljen'));
    await p.evaluate(() => { const v = document.querySelector('#player'); delete v.paused; v.pause = v._pause; });
    await again(); await enter('J1');
    await at(2); await p.click('.kind'); await p.$eval('#f-text', e => { e.value = ''; });
    await p.type('#f-text', 'Novi naslov'); await p.click('#f-save');
    r.mainChanged = await p.$$eval('#video .bar .btn', b => b.filter(x => !x.hidden).map(x => x.textContent));
    r.marks = await p.$$eval('#tl-marks i', m => m.length);
    await p.type('#general', 'malo brže'); await p.click('#general-add');
    r.chips = await p.$$eval('.mine li', l => l.length);
    await p.click('#send-changes'); await p.click('#confirm-send');
    await p.waitForFunction(() => document.querySelector('#sent').classList.contains('on')); 
    r.sent = await p.$eval('#sent-lead', e => e.textContent);
    await p.click('#sent-ok'); await p.waitForSelector('#videos.on .steps');
    r.waiting = await p.$$eval('.vitem .pill', x => x.map(e => e.textContent));
    await p.evaluate(() => window.app.openVideos({ fresh: [{ id: 'J1', title: 'NASLOV', version: 1 }], camera: false, was_open: false }));
    await p.waitForSelector('#ready.on'); r.ready = await p.$eval('#ready-h', e => e.textContent);
    r.focus = await p.evaluate(() => document.activeElement.id);
    const more = (id, title, was_open) => p.evaluate(f => window.app.openVideos(f), { fresh: [{ id, title, version: 1 }], camera: false, was_open });
    await p.evaluate(() => { const a = window.app.api(); window._list = a.videos_list; a.videos_list = async () => ({ ok: true, videos: ['J1', 'J2'].map(id => ({ id, cover: 'logo.png' })) }); });
    await more('J2', 'DRUGI', true); r.two = await p.$$eval('#ready-h, #ready-lead', x => x.map(e => e.textContent));
    await wait(50); r.covers = await p.$$eval('#ready-covers i', x => x.length); await p.evaluate(() => { window.app.api().videos_list = window._list; });
    await more('J1', 'NASLOV', false); r.again = await p.$eval('#ready-lead', e => e.textContent);      // she closed it in between
    await p.click('#ready-open'); await p.waitForSelector('#video.on');
    await p.click('#download'); await p.waitForSelector('#saved button');
    r.saved = await p.$eval('#saved p', e => e.textContent);
    await p.evaluate(() => window.app.openVideos({ fresh: [{ id: 'J2', title: 'DRUGI', version: 1 }], camera: false, was_open: true }));
    r.stays = await p.evaluate(() => document.querySelector('#video').classList.contains('on') && !document.querySelector('#toast').hidden);
    // no clips waiting: the list is home, "Novi video" asks for files first and only then shows the first screen
    await p.evaluate(() => { const a = window.app.api(), was = a.get_start; window._was = was; a.get_start = async () => ({ ...(await was.call(a)), camera: false });
      a.add_clips = async () => ({ ok: true, start: { ...(await was.call(a)), camera: false } }); });
    await p.click('#video-back'); await p.waitForFunction(() => document.querySelector('#videos.on') && document.querySelector('.vitem')); await wait(50);
    r.back = await p.$eval('#videos-back', e => e.textContent);
    await p.click('#videos-new'); await wait(80); r.cancelled = await p.evaluate(() => window.app._state.current);
    await p.evaluate(() => { const a = window.app.api(); a.add_clips = async () => ({ ok: true, start: await window._was.call(a) }); });
    await p.click('#videos-new'); await wait(80); r.picked = await p.evaluate(() => window.app._state.current);
    await p.evaluate(() => window.app.openVideos({})); await p.waitForSelector('#videos.on');
    const cable = c => p.evaluate(c => { window.app.charging(c); return window.app._state.current; }, c);
    r.charging = [await cable({ on: true, was_open: true })]; await cable({ on: false }); await wait(50); r.charging.push(await p.evaluate(() => window.app._state.current));
    await p.click('.vitem'); await p.waitForSelector('#video.on'); r.charging.push(await cable({ on: true, was_open: true })); r.told = await p.$eval('#toast', e => e.textContent);
    await p.evaluate(() => window.app.openVideos({})); await p.waitForSelector('#videos.on'); await p.click('#videos [data-theme-toggle]');
    r.toggled = await p.evaluate(() => document.documentElement.dataset.theme);
    await p.close();
  }
  // the whole screen: the usual laptop and monitor sizes, nothing outside the window and nothing to scroll
  res.big = {};
  for (const [w, h] of [[1366, 700], [1536, 800], [1920, 1010]]) {
    const p = await b.newPage(); await p.setViewport({ width: w, height: h });
    await p.goto(page, { waitUntil: 'load' }); await p.waitForFunction(() => !document.querySelector('#videos-card').hidden); await wait(300);
    const over = () => p.evaluate(() => Math.max(0, ...[...document.querySelectorAll('.screen.on .bar, .screen.on .cards')].map(e => e.getBoundingClientRect().bottom - innerHeight)));
    const out = [await over()];
    await p.evaluate(() => window.app.openVideos({})); await p.waitForSelector('.vitem'); out.push(await over());
    await p.click('.vitem'); await p.waitForSelector('#video.on');
    await p.evaluate(() => { document.querySelector('#scrub').value = '73'; document.querySelector('#scrub').dispatchEvent(new Event('input')); }); await wait(100);
    out.push(await over()); out.push(await p.evaluate(() => { const e = document.querySelector('#panel'); return e.scrollHeight - e.clientHeight; }));
    if (process.env.SHOTS) await p.screenshot({ path: `${process.env.SHOTS}/video_${w}.png` });
    if (process.env.SHOTS) { await p.evaluate(() => window.app.openVideos({})); await wait(200); await p.screenshot({ path: `${process.env.SHOTS}/list_${w}.png` });
      await p.evaluate(() => window.app.show('start')); await wait(200); await p.screenshot({ path: `${process.env.SHOTS}/start_${w}.png` }); }
    res.big[w] = out.map(Math.round); await p.close();
  }
  await b.close();
  console.log(JSON.stringify(res));
  process.exit(res.errors.length ? 1 : 0);
})().catch(e => { console.error(e); process.exit(2); });
