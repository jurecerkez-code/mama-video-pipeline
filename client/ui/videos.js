// "Moji videi" (Block 7.2, decision D23): her finished videos and changes, inside the same window.
// Texts: docs/UX_COPY_HR.md (E7, E8). Python side: mama_uploader/ui.py (videos_list, video_open, video_send,
// video_restore). The map of what is where comes from the server (pipeline/timeline.py), so the panel offers
// only what is on screen at the second she paused: a graphic while it shows, the title everywhere but on the card at the end.
(function () {
  const $ = (s, el = document) => el.querySelector(s);
  const X = '<svg width="14" height="14" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" aria-hidden="true"><path d="M4 4l8 8M12 4l-8 8"/></svg>';
  const ZONE = { title: 'Naslov', graphic: 'Grafika', image: 'Slika proizvoda', card: 'Kraj videa' };
  const ORDER = ['title', 'graphic', 'image', 'card', 'name', 'sentence'];
  const st = { list: [], d: null, items: [], kept: {}, draft: null, t: 0, busy: false, camera: true, fresh: [], saved: null, timer: 0 };
  const api = () => (window.app && window.app.api && window.app.api()) || null;
  const player = () => $('#player');
  const play = () => { const r = player().play(); if (r && r.catch) r.catch(() => {}); };  // a pause right after play is fine

  function mmss(s) { s = Math.max(0, Math.round(s || 0)); return Math.floor(s / 60) + ':' + String(s % 60).padStart(2, '0'); }
  function esc(s) { const d = document.createElement('div'); d.textContent = s == null ? '' : String(s); return d.innerHTML; }
  function day(iso) {
    if (!iso) return '';
    const d = new Date(iso); if (isNaN(d)) return '';
    return d.getDate() + '. ' + (d.getMonth() + 1) + '. ' + d.getFullYear() + '.';
  }
  const STATUS = { gotov: 'Gotov', radim: 'Radim na videu', zadrzan: 'Jure ga gleda' };

  // ---------------------------------------------------------------- E9 a video is ready
  const current = () => window.app._state.current;
  const SEES = ['video', 'confirm', 'older-s'];

  // Python calls this for the desktop shortcut (no fresh) and for finished videos (fresh)
  function open(p) {
    const fresh = (p && p.fresh) || [];
    if (!fresh.length) return list();
    if (p.was_open && SEES.includes(current())) {      // she is in the middle of another video: tell her, move nothing
      if (current() === 'video' && st.d && fresh.some(v => v.id === st.d.id) && !st.items.length && !(st.draft && st.draft())) return ready(fresh);
      toast(fresh.length > 1 ? 'Gotovi su novi videi. Čekaju te u Mojim videima.' : 'Gotov je video: ' + fresh[0].title + '. Čeka te u Mojim videima.');
      return;
    }
    if (p.was_open && current() === 'ready') {      // she was away while the parts of a series came one by one: all of them count
      return ready([...st.fresh.filter(v => !fresh.some(x => x.id === v.id)), ...fresh]);
    }
    ready(fresh);
  }

  async function ready(fresh) {
    st.fresh = fresh;
    const one = fresh.length === 1 ? fresh[0] : null, host = $('#ready-covers');
    $('#ready-h').textContent = !one ? 'Videi su gotovi!' : one.version > 1 ? 'Nova verzija je gotova!' : 'Video je gotov!';
    $('#ready-lead').textContent = one ? one.title : 'Broj gotovih videa: ' + fresh.length;
    host.innerHTML = '';
    player().pause();
    window.app.show('ready');
    $('#ready-open').focus({ preventScroll: true });
    const r = await api().videos_list();                // a cover is a copy on disk, made by the list
    if (st.fresh !== fresh) return;                     // one more part came while it was asked
    fresh.map(f => ((r.ok && r.videos) || []).find(v => v.id === f.id)).filter(v => v && v.cover).slice(0, 5).forEach(v => {
      const c = document.createElement('i');
      c.style.backgroundImage = 'url("' + v.cover.replace(/"/g, '%22') + '")';
      host.append(c);
    });
  }

  const toast = text => window.app.note(text);

  function hidden() { player().pause(); if (st.d) { take(); idle(); } clearTimeout(st.timer); }   // she closed the window

  // ---------------------------------------------------------------- E7 list
  async function list(quiet) {
    clearTimeout(st.timer);
    if (!quiet) window.app.show('videos');
    const note = $('#videos-note'), host = $('#vlist'), retry = $('#videos-retry');
    if (!quiet) { note.textContent = 'Učitavam tvoje videe…'; host.innerHTML = ''; }
    retry.hidden = true;
    const a = api();
    st.camera = !!(a && (await a.get_start()).camera);      // her clips wait on the first screen, or there are none
    $('#videos-back').textContent = st.camera ? 'Natrag' : 'Zatvori';
    if (!a || !a.videos_list) { note.textContent = 'Ovaj laptop nije spojen na server. Javi Juri.'; return; }
    const r = await a.videos_list();
    if (!r.ok) { note.textContent = r.error; retry.hidden = false; return; }
    if (quiet && current() !== 'videos') return;
    const had = document.activeElement && document.activeElement.dataset ? document.activeElement.dataset.id : '';
    host.innerHTML = '';
    st.list = r.videos || [];
    const working = st.list.some(v => v.status === 'radim');
    note.textContent = !st.list.length ? 'Još nema videa. Spoji kameru ili pritisni Novi video i odaberi snimke.'
      : working ? 'Radim na videu. Čut ćeš zvuk kad bude gotov.'
      : st.camera ? '' : 'Za novi video spoji kameru ili pritisni Novi video i odaberi snimke.';
    if (working) st.timer = setTimeout(() => { if (current() === 'videos') list(true); }, 30000);
    st.list.forEach(v => {
      const li = document.createElement('li');
      const b = document.createElement('button');
      b.className = 'vitem'; b.type = 'button';
      b.innerHTML = '<span class="cv" aria-hidden="true"></span><span class="tx"><b></b><small></small><span class="pill"></span></span>';
      if (v.cover) $('.cv', b).style.backgroundImage = 'url("' + v.cover.replace(/"/g, '%22') + '")';
      b.dataset.id = v.id;
      const which = v.part ? (v.name || 'Serijal') + ' ' + v.part[0] + ' od ' + v.part[1] : '';
      const title = (which && v.title ? which + ': ' : which) + (v.title || (which ? '' : v.version ? 'Video bez naslova' : 'Novi video'));
      $('b', b).textContent = title;
      $('small', b).textContent = [day(v.created), v.duration ? mmss(v.duration) : ''].filter(Boolean).join(' · ');
      const pill = $('.pill', b); pill.classList.add(v.status);
      pill.textContent = v.status !== 'radim' || !v.step_text ? STATUS[v.status] || v.status : v.step ? v.step_text + ' · ' + v.step + ' od 4' : v.step_text;
      if (v.status === 'radim' && v.step) {
        const bar = document.createElement('span'); bar.className = 'steps'; bar.setAttribute('aria-hidden', 'true');
        bar.innerHTML = [1, 2, 3, 4].map(k => '<i class="' + (k < v.step ? 'ok' : k === v.step ? 'now' : '') + '"></i>').join('');
        $('.tx', b).append(bar);
      }
      b.setAttribute('aria-label', title + ', ' + pill.textContent);
      if (v.version) b.addEventListener('click', () => openVideo(v.id));
      else { b.setAttribute('aria-disabled', 'true'); b.classList.add('wait'); }
      li.append(b); host.append(li);
    });
    const first = (had && [...host.querySelectorAll('.vitem')].find(x => x.dataset.id === had)) || (!quiet && $('.vitem', host));
    if (first) first.focus({ preventScroll: true });
  }

  // ---------------------------------------------------------------- E8 one video
  async function openVideo(id, n) {
    const note = current() === 'ready' ? $('#ready-lead') : $('#videos-note');
    note.textContent = 'Otvaram video…';
    const r = await api().video_open(id, n || 0);
    if (!r.ok) { note.textContent = r.error; $('#videos-retry').hidden = false; return; }
    note.textContent = ''; clearTimeout(st.timer);
    // What she has not sent yet stays with its video, as long as that is still the version she said it about
    const latest = r.versions[r.versions.length - 1].n;
    if (st.d) { take(); st.kept[st.d.id] = { n: latestN(), items: st.items }; }
    st.items = (st.kept[r.id] || {}).n === latest ? st.kept[r.id].items : [];
    st.d = r; st.saved = null; st.draft = null;
    $('#video-h').textContent = r.title || 'Video';
    $('#video-ver').textContent = r.shown === latest ? 'Verzija ' + r.shown : 'Starija verzija ' + r.shown + ' od ' + latest;
    $('#older').hidden = r.versions.length < 2;
    const v = player();
    v.src = r.src; v.currentTime = 0;
    $('#scrub').max = String(r.map.duration || 100); $('#scrub').value = '0';  // the map's length until the file says it
    v.onerror = () => { if (r.src) toast('Video se ne može pokazati. Zatvori aplikaciju i otvori je ponovno.'); };
    v.onloadedmetadata = () => { $('#scrub').max = String(v.duration || r.map.duration || 100); drawZones(); };
    drawZones(); drawMarks(); idle();
    window.app.show('video');
    $('#play').focus({ preventScroll: true });
  }

  const duration = () => (player().duration && isFinite(player().duration)) ? player().duration : (st.d.map.duration || 1);
  const latestN = () => st.d.versions[st.d.versions.length - 1].n;
  const editable = () => st.d.can_change && st.d.shown === latestN() && st.d.rounds_left > 0;

  function drawZones() {
    const host = $('#tl-zones'), legend = $('#tl-legend'), D = duration(); host.innerHTML = '';
    const seen = new Set();
    st.d.map.zones.filter(z => ZONE[z.kind]).forEach(z => {
      const el = document.createElement('div');
      el.className = 'z-' + z.kind;
      el.style.left = (100 * z.from / D) + '%'; el.style.width = Math.max(0.6, 100 * (z.to - z.from) / D) + '%';
      host.append(el); seen.add(z.kind);
    });
    legend.innerHTML = '';
    Object.keys(ZONE).filter(k => seen.has(k)).forEach(k => {
      legend.insertAdjacentHTML('beforeend', '<span><i class="z-' + k + '"></i>' + ZONE[k] + '</span>');
    });
    if (st.items.some(i => i.t != null)) legend.insertAdjacentHTML('beforeend', '<span><i class="z-mark"></i>Tvoje promjene</span>');
  }

  function drawMarks() {
    const host = $('#tl-marks'), D = duration(); host.innerHTML = '';
    st.items.filter(i => i.t != null).forEach(i => {
      const el = document.createElement('i'); el.style.left = (100 * i.t / D) + '%'; host.append(el);
    });
    mainButton(); drawZones();
  }

  // One main button at a time: with nothing changed she downloads, with changes she sends them. What she has only typed counts already.
  function mainButton() {
    const change = editable() && !!(st.items.length || (st.draft && st.draft()));
    $('#send-changes').hidden = !change; $('#download').hidden = change;
  }

  // Every way out of the panel takes along what stands in it. A change she did not mean she sees in her list and removes with one
  // click; a sentence that vanished because she did not press Dodaj she would not even notice (25 Dec 2026).
  function add(i) { st.draft = null; if (i.kind === 'title') st.items = st.items.filter(x => x.kind !== 'title'); st.items.push(i); drawMarks(); }
  function take() { const i = st.draft && st.draft(); st.draft = null; if (i) add(i); }

  function here(t) {
    const at = st.d.map.zones.filter(z => z.from <= t && t <= z.to), title = st.d.map.zones.find(z => z.kind === 'title');
    if (title && !at.some(z => z.kind === 'title' || z.kind === 'card')) at.push(title);      // after the cover it stands in the green box at the top
    if (!at.some(z => z.kind === 'sentence')) {   // a pause between two sentences: the nearest one, if close
      const near = st.d.map.zones.filter(z => z.kind === 'sentence')
        .map(z => [Math.min(Math.abs(z.from - t), Math.abs(z.to - t)), z]).sort((a, b) => a[0] - b[0])[0];
      if (near && near[0] < 1.5) at.push(near[1]);
    }
    return at.sort((a, b) => ORDER.indexOf(a.kind) - ORDER.indexOf(b.kind));
  }

  function describe(i) {
    switch (i.kind) {
      case 'title': return 'Naslov: "' + i.text + '"';
      case 'captions': return 'Titl: "' + i.text + '"';
      case 'cut': return 'Izreži: "' + i.said + '"';
      case 'sound': return 'Zvuk: ' + { music_loud: 'glazba tiše', music_quiet: 'glazba glasnije', noise: 'makni šum' }[i.choice];
      case 'graphic': return 'Grafika: ' + (i.choice === 'remove' ? 'makni je' : '"' + i.text + '"');
      case 'image': return 'Slika proizvoda: ' + (i.choice === 'remove' ? 'makni je' : i.text);
      case 'card': return 'Kraj videa: ' + i.text;
      default: return i.text;
    }
  }

  function minePanel() {
    if (!st.items.length) return '';
    return '<h2>Tvoje promjene</h2><ul class="mine">' + st.items.map((i, k) =>
      '<li><span>' + (i.t != null ? '<b>' + mmss(i.t) + '</b> · ' : '') + esc(describe(i)) + '</span>' +
      '<button type="button" data-rm="' + k + '" aria-label="Ukloni promjenu" title="Ukloni">' + X + '</button></li>').join('') + '</ul>';
  }

  function bindMine(panel) {
    panel.querySelectorAll('[data-rm]').forEach(b => b.addEventListener('click', () => {
      st.items.splice(+b.dataset.rm, 1); take(); drawMarks(); idle();
    }));
  }

  function idle() {
    const panel = $('#panel'); st.draft = null;
    if (!editable()) {
      const why = st.d.shown !== latestN() ? 'Ovo je starija verzija. Promjene se šalju na zadnju verziju.'
        : st.d.status === 'radim' ? 'Upravo radim novu verziju. Promjene možeš poslati kad bude gotova.'
        : st.d.rounds_left <= 0 ? 'Danas su poslane već tri runde promjena. Sutra možeš poslati nove.'
        : 'Stariji je od mjesec dana, pa ga više ne mogu mijenjati. Ako ti treba promjena, javi Juri.';
      panel.innerHTML = '<h2>Pogledaj video</h2><p>' + esc(why) + '</p>' + minePanel() + '<div id="saved"></div>';
      savedPanel();
      bindMine(panel); return;
    }
    panel.innerHTML = '<div id="saved"></div><h2>' + (st.saved ? 'Želiš još nešto promijeniti?' : 'Sviđa ti se? Preuzmi ga.') + '</h2>' +
      '<p>' + (st.saved ? 'Zaustavi video na tom mjestu.' : 'Ako želiš nešto promijeniti, zaustavi video na tom mjestu.'
        + (st.d.versions.length > 1 ? ' Kad ga preuzmeš, starije verzije se brišu.' : '')) + '</p>' +
      '<label class="l" for="general">Općenito o videu</label>' +
      '<textarea id="general" rows="3" placeholder="npr. Sve je super, samo malo brže"></textarea>' +
      '<div class="row-btns"><button class="btn ghost" type="button" id="general-add">Dodaj</button></div>' + minePanel();
    savedPanel();
    const general = $('#general');
    st.draft = () => general.value.trim() && { kind: 'general', text: general.value.trim() };
    $('#general-add').addEventListener('click', () => { if (!st.draft()) { general.focus(); return; } take(); idle(); });
    bindMine(panel);
  }

  function paused(t) {
    take();
    if (!editable()) { idle(); return; }
    st.t = t;
    const panel = $('#panel'), zs = here(t), opts = [];
    const sent = zs.find(z => z.kind === 'sentence');
    zs.forEach(z => {
      if (z.kind === 'title') opts.push(['title', 'Naslov', z.text, z]);
      if (z.kind === 'graphic') opts.push(['graphic', 'Grafika', z.text, z]);
      if (z.kind === 'image') opts.push(['image', 'Slika proizvoda', '', z]);
      if (z.kind === 'card') opts.push(['card', 'Kraj videa', 'kartica NARUČI SE', z]);
    });
    if (sent) { opts.push(['captions', 'Titlovi', sent.text, sent]); opts.push(['cut', 'Izreži ovu rečenicu', '', sent]); }
    opts.push(['sound', 'Zvuk', '', null]);
    panel.innerHTML = '<label for="here-text"><h2>Što želiš promijeniti na ' + mmss(t) + '?</h2></label>' +
      '<div class="say"><textarea id="here-text" rows="2" placeholder="npr. Ovdje prikaži sliku povrća"></textarea>' +
      '<button class="btn" type="button" id="here-add">Dodaj</button></div>' +
      '<div class="kinds" role="group" aria-label="Ili odaberi">' +
      opts.map(([k, label, sub], i) => '<button class="kind" type="button" data-o="' + i + '"><span class="sw z-' + k + '" aria-hidden="true"></span><span>' +
        esc(label) + (sub ? '<small>' + esc(sub) + '</small>' : '') + '</span></button>').join('') +
      '</div>' + minePanel();
    panel.querySelectorAll('[data-o]').forEach(b => b.addEventListener('click', () => form(...opts[+b.dataset.o])));
    const said = $('#here-text');
    st.draft = () => said.value.trim() && { kind: 'comment', t, text: said.value.trim() };
    $('#here-add').addEventListener('click', () => { st.draft() ? paused(t) : said.focus(); });
    bindMine(panel);
    said.focus({ preventScroll: true });
  }

  function choicesHtml(list) {
    return '<div class="choices" role="group">' + list.map(([v, l]) =>
      '<button class="choice" type="button" aria-pressed="false" data-c="' + v + '">' + esc(l) + '</button>').join('') + '</div>';
  }

  function form(kind, label, sub, z) {
    take();
    const panel = $('#panel'), t = st.t;
    let body = '';
    if (kind === 'title') body = '<label class="l" for="f-text">Novi naslov</label><input class="input" id="f-text" maxlength="40" aria-describedby="f-count"><p id="f-count" aria-live="polite"></p>';
    if (kind === 'captions') body = '<p>Napiši rečenicu točno kako treba pisati.</p><textarea id="f-text" rows="4"></textarea>';
    if (kind === 'cut') body = '<div class="quote">' + esc(z.text) + '</div><p>Ova rečenica izlazi iz videa.</p><textarea id="f-note" rows="2" placeholder="Zašto, ako želiš"></textarea>';
    if (kind === 'sound') body = choicesHtml([['music_loud', 'Glazba je preglasna'], ['music_quiet', 'Glazba je pretiha'], ['noise', 'Čuje se šum']]) +
      '<textarea id="f-note" rows="2" placeholder="Još nešto o zvuku, ako želiš"></textarea>';
    if (kind === 'graphic') body = '<div class="quote">' + esc(sub) + '</div>' + choicesHtml([['remove', 'Makni grafiku'], ['text', 'Promijeni tekst']]) +
      '<textarea id="f-text" rows="2" placeholder="Što treba pisati" hidden></textarea>';
    if (kind === 'image') body = choicesHtml([['remove', 'Makni sliku'], ['text', 'Nešto drugo']]) + '<textarea id="f-text" rows="2" placeholder="Što želiš" hidden></textarea>';
    if (kind === 'card') body = '<textarea id="f-text" rows="3" placeholder="Što treba promijeniti na kraju"></textarea>';
    panel.innerHTML = '<h2>' + esc(label) + ' · ' + mmss(t) + '</h2>' + body +
      '<p class="err" id="f-err" role="alert" hidden></p>' +
      '<div class="row-btns"><button class="quiet" type="button" id="f-cancel">Odustani</button><button class="btn" type="button" id="f-save">Spremi</button></div>';
    const txt = $('#f-text', panel);
    if (txt && kind === 'title') {
      txt.value = z.text || '';
      const count = () => { $('#f-count', panel).textContent = 'Još ' + (40 - txt.value.length) + ' slova'; };
      txt.addEventListener('input', count); count();
    }
    if (txt && kind === 'captions') txt.value = z.text || '';
    let choice = '';
    panel.querySelectorAll('.choice').forEach(b => b.addEventListener('click', () => {
      choice = b.dataset.c;
      panel.querySelectorAll('.choice').forEach(x => x.setAttribute('aria-pressed', String(x === b)));
      if (txt && (kind === 'graphic' || kind === 'image')) { txt.hidden = choice !== 'text'; if (!txt.hidden) txt.focus(); }
    }));
    const err = m => { const e = $('#f-err', panel); e.textContent = m; e.hidden = false; };
    $('#f-cancel').addEventListener('click', () => { st.draft = null; paused(t); mainButton(); });
    const made = () => {           // the change this form stands for, or the sentence that says what is missing
      const text = txt ? txt.value.trim() : '', note = $('#f-note', panel) ? $('#f-note', panel).value.trim() : '';
      if (kind === 'title') return !text ? 'Upiši novi naslov.' : text === z.text ? 'Naslov je isti kao prije.' : { kind, text, t };
      if (kind === 'captions') return !text ? 'Upiši kako rečenica treba pisati.' : text === z.text ? 'Rečenica je ista kao prije.' : { kind, t, words: z.words, text, said: z.text };
      if (kind === 'cut') return { kind, t, words: z.words, said: z.text, text: note };
      if (kind === 'sound') return choice ? { kind, t, choice, text: note } : note ? { kind: 'comment', t, text: 'Zvuk: ' + note } : 'Odaberi što ne valja.';
      if (kind === 'card') return !text ? 'Napiši što želiš promijeniti.' : { kind, t, text };
      return !choice ? 'Odaberi jednu mogućnost.' : choice === 'text' && !text ? 'Napiši što želiš.' : { kind, t, n: z.n, choice, text };
    };
    st.draft = () => { const m = made(); return typeof m === 'string' ? null : m; };
    $('#f-save').addEventListener('click', () => { const m = made(); if (typeof m === 'string') return err(m); take(); idle(); });
    mainButton();
    const f = panel.querySelector('input, textarea:not([hidden]), .choice'); if (f) f.focus();
  }

  // ---------------------------------------------------------------- download
  function savedPanel() {
    const host = $('#saved'); if (!host) return;
    host.className = st.saved ? 'savedbox' : ''; host.innerHTML = '';
    if (!st.saved) return;
    host.innerHTML = '<p role="status"><b>Video je spremljen.</b><br></p><button class="btn ghost" type="button">Pokaži u mapi</button>';
    host.firstChild.append('Mapa: ' + st.saved.folder + ((st.saved.deleted || []).length ? ' · Starije verzije su obrisane.' : ''));
    host.querySelector('button').addEventListener('click', async () => {
      const r = await api().show_saved(); if (r && !r.ok) toast(r.error);
    });
  }

  function downloading(p) { if (st.busy) $('#download').textContent = 'Preuzimam… ' + p + '\u202f%'; }

  async function download() {
    if (st.busy) return; st.busy = true;
    const b = $('#download'), id = st.d.id; b.setAttribute('aria-busy', 'true'); b.textContent = 'Preuzimam…';
    const r = await api().video_download(id, st.d.shown);
    st.busy = false; b.removeAttribute('aria-busy'); b.textContent = 'Preuzmi video';
    if (!r.ok) { toast(r.error); return; }
    if (st.d.id !== id) return;
    const v = player();         // the word that it stopped comes a moment later, and would put its question over "Video je spremljen"
    if (!v.paused) await new Promise(done => { v.addEventListener('pause', done, { once: true }); v.pause(); });
    take(); st.saved = r;
    st.d.versions = st.d.versions.filter(v => !(r.deleted || []).includes(v.n));
    $('#older').hidden = st.d.versions.length < 2; idle();
    const show = $('#saved button'); if (show) show.focus({ preventScroll: true });
  }

  // ---------------------------------------------------------------- send, restore
  function confirmScreen() {
    take(); idle();
    const list = $('#confirm-list'); list.innerHTML = '';
    st.items.forEach(i => { const li = document.createElement('li'); li.innerHTML = '<span></span>'; li.firstChild.textContent = (i.t != null ? mmss(i.t) + ' · ' : '') + describe(i); list.append(li); });
    $('#confirm-err').hidden = true;
    player().pause();
    window.app.show('confirm');
  }

  async function send() {
    if (st.busy) return; st.busy = true;
    const b = $('#confirm-send'); b.disabled = true; b.textContent = 'Šaljem…';
    const r = await api().video_send(st.d.id, latestN(), st.items.map(i => { const c = { ...i }; delete c.said; return c; }));
    st.busy = false; b.disabled = false; b.textContent = 'Pošalji';
    if (!r.ok) { const e = $('#confirm-err'); e.textContent = r.error; e.hidden = false; return; }
    st.items = [];
    $('#sent-h').textContent = 'Poslano';
    $('#sent-lead').textContent = r.how === 'code'
      ? 'Nova verzija stiže ovdje za nekoliko minuta. Čut ćeš zvuk kad bude gotova.'
      : 'Nova verzija stiže ovdje. Obično traje oko sat vremena, čut ćeš zvuk kad bude gotova.';
    window.app.show('sent');
  }

  function olderScreen() {
    take(); idle();
    const list = $('#older-list'); list.innerHTML = '';
    const latest = latestN();
    [...st.d.versions].reverse().forEach(v => {
      const li = document.createElement('li');
      li.innerHTML = '<span><b></b><br><small></small></span><button class="quiet" type="button">Pogledaj</button>' + (v.n !== latest ? '<button class="btn ghost" type="button">Vrati ovu</button>' : '');
      li.querySelector('b').textContent = 'Verzija ' + v.n + (v.n === latest ? ' (zadnja)' : '');
      li.querySelector('small').textContent = [day(v.created), v.note].filter(Boolean).join(' · ');
      const [look, back] = li.querySelectorAll('button');
      look.addEventListener('click', () => openVideo(st.d.id, v.n));
      if (back) back.addEventListener('click', async () => {
        if (back.dataset.sure !== '1') { back.dataset.sure = '1'; back.textContent = 'Sigurno vrati?'; return; }
        back.disabled = true;
        const r = await api().video_restore(st.d.id, v.n);
        if (!r.ok) { back.textContent = r.error; return; }
        $('#sent-h').textContent = 'Vraćeno';
        $('#sent-lead').textContent = 'Verzija ' + v.n + ' je opet zadnja. Možeš je pogledati i preuzeti.';
        window.app.show('sent');
      });
      list.append(li);
    });
    window.app.show('older-s');
  }

  // "Novi video": clips that already wait go straight to the first screen, else the Windows Open dialog comes first
  async function newVideo() {
    const a = api(), now = await a.get_start();
    if (now.camera) { clearTimeout(st.timer); return window.app.reset(now); }
    const r = await a.add_clips();
    if (r.start && r.start.camera) { clearTimeout(st.timer); return window.app.reset(r.start); }
    if (r.error) $('#videos-note').textContent = r.error;      // she closed the dialog: she stays where she was
  }

  function wire() {
    const v = player(), playV = play, btn = $('#play'), scrub = $('#scrub');
    btn.addEventListener('click', () => v.paused ? playV() : v.pause());
    v.addEventListener('play', () => { btn.classList.add('on'); btn.setAttribute('aria-label', 'Zaustavi video'); take(); idle(); });
    v.addEventListener('pause', () => { btn.classList.remove('on'); btn.setAttribute('aria-label', 'Pokreni video'); if (!v.ended) paused(v.currentTime); });
    v.addEventListener('ended', () => { btn.classList.remove('on'); take(); idle(); });
    ['input', 'click'].forEach(e => $('#panel').addEventListener(e, () => { if (st.d) mainButton(); }));
    v.addEventListener('timeupdate', () => { scrub.value = String(v.currentTime); scrub.setAttribute('aria-valuetext', mmss(v.currentTime)); });
    scrub.addEventListener('input', () => { v.pause(); v.currentTime = +scrub.value; paused(+scrub.value); });
    document.addEventListener('keydown', e => {
      if (!$('#video').classList.contains('on') || e.target.closest('input:not([type=range]), textarea, button')) return;
      if (e.key === ' ') { e.preventDefault(); v.paused ? playV() : v.pause(); }
      if (e.key === 'ArrowLeft' || e.key === 'ArrowRight') {
        e.preventDefault(); v.pause(); v.currentTime = Math.max(0, Math.min(duration(), v.currentTime + (e.key === 'ArrowLeft' ? -5 : 5))); paused(v.currentTime);
      }
    });
    $('#video-back').addEventListener('click', () => { v.pause(); take(); idle(); open({}); });
    $('#send-changes').addEventListener('click', confirmScreen);
    $('#download').addEventListener('click', download);
    $('#videos-back').addEventListener('click', () => { clearTimeout(st.timer); st.camera ? window.app.show('start') : api().close(); });
    $('#ready-later').addEventListener('click', () => api().close());
    $('#ready-open').addEventListener('click', () => st.fresh.length === 1 ? openVideo(st.fresh[0].id) : list());
    $('#confirm-back').addEventListener('click', () => window.app.show('video'));
    $('#confirm-send').addEventListener('click', send);
    $('#sent-ok').addEventListener('click', () => open({}));
    $('#older').addEventListener('click', olderScreen);
    $('#older-back').addEventListener('click', () => window.app.show('video'));
    $('#videos-retry').addEventListener('click', () => open({}));
    $('#videos-new').addEventListener('click', newVideo);
  }

  window.videos = { open, openVideo, downloading, hidden, _st: st, _here: here };
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', wire); else wire();

  // Preview without pywebview: a stand in with one video, so the screens can be looked at and tested.
  window.videosMock = {
    async videos_list() {
      return { ok: true, videos: [
        { id: 'J1', title: 'ZAMISLITE BEBU KOJA SPAVA CIJELU NOĆ', version: 1, status: 'gotov', created: '2026-12-21T16:00:00Z', duration: 117, cover: '' },
        { id: 'J2', title: 'MOŽDA NIJE MAMURLUK', version: 2, status: 'radim', step: 4, step_text: 'Slažem video', created: '2026-12-16T21:00:00Z', duration: 94, cover: '' },
        { id: 'J3', title: '', version: 0, status: 'radim', step: 2, step_text: 'Slušam što govoriš', created: '2026-12-22T09:30:00Z', cover: '' },
        { id: 'J4', title: '', version: 0, status: 'zadrzan', created: '2026-12-20T09:30:00Z', cover: '' }] };
    },
    async video_open(id, n) {
      return { ok: true, id, title: 'ZAMISLITE BEBU KOJA SPAVA CIJELU NOĆ', status: 'gotov', can_change: true, rounds_left: 3, shown: n || 1, src: '',
        versions: [{ n: 1, note: 'prva montaža', created: '2026-12-21T16:00:00Z' }],
        map: { duration: 117, zones: [
          { kind: 'title', from: 0, to: 4, text: 'ZAMISLITE BEBU KOJA SPAVA CIJELU NOĆ' },
          { kind: 'sentence', from: 0.6, to: 4.1, text: 'Zamislite bebu koja spava cijelu noć.', words: [0, 5] },
          { kind: 'graphic', from: 71.3, to: 75.1, n: 1, text: '90 % novorođenčadi nema B. infantis' },
          { kind: 'sentence', from: 70.8, to: 76, text: 'Čak 90 % novorođenčadi danas nema B. infantis.', words: [150, 157] },
          { kind: 'image', from: 99.6, to: 106, n: 1 },
          { kind: 'card', from: 113, to: 117 }] } };
    },
    async video_send(id, n, items) { return { ok: true, next: n + 1, how: items.every(i => ['title', 'captions', 'sound'].includes(i.kind)) ? 'code' : 'hermes' }; },
    async video_download(id, n) { for (const p of [20, 60, 99]) { downloading(p); await new Promise(r => setTimeout(r, 60)); }
      return { ok: true, file: 'Zamislite bebu koja spava cijelu noć.mp4', folder: '2026-12-22 Zamislite bebu koja spava cijelu noć' }; },
    async show_saved() { return { ok: true }; },
    async video_restore(id, n) { return { ok: true, version: 3 }; }
  };
})();
