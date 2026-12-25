// Mama Uploader page. Texts: docs/UX_COPY_HR.md only. Python side: mama_uploader/ui.py (Api).
(function () {
  const $ = (s, el = document) => el.querySelector(s);
  const $$ = (s, el = document) => [...el.querySelectorAll(s)];
  const DOC_ICON = '<span class="doc" aria-hidden="true"><svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8z"/><path d="M14 3v5h5M9 13h6M9 17h4"/></svg></span>';
  const CAM = '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="3" y="6.5" width="12.5" height="11" rx="2.5"/><path d="M15.5 10.5l5-3v9l-5-3"/></svg>';
  const TICK = '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M5 12.5l4.5 4.5L19 7.5"/></svg>';

  const state = { start: null, fields: {}, dropField: null, current: 'start', parts: 4 };
  let api = null;

  // ---------- screens
  function show(id) {
    state.current = id;
    $$('.screen').forEach(s => s.classList.toggle('on', s.id === id));
    const first = $('#' + id + ' textarea, #' + id + ' input, #' + id + ' .card');
    if (first && id !== 'start') first.focus({ preventScroll: true });
    else if (id !== 'start') { const b = $('#' + id + ' .btn:not([hidden]):not(:disabled)'); if (b) b.focus({ preventScroll: true }); }
  }

  // ---------- text fields with files (UX_COPY_HR "Polje za tekst")
  function makeField(host, key, placeholder) {
    host.append($('#field-tpl').content.cloneNode(true));
    const ta = $('textarea', host);
    ta.id = 't-' + key;
    if (placeholder) ta.placeholder = placeholder;
    const err = document.createElement('p');
    err.className = 'err'; err.setAttribute('role', 'alert'); err.hidden = true;
    host.after(err);
    state.fields[key] = { host, ta, files: [], err };
    $('.pick', host).addEventListener('click', async () => {
      state.dropField = key;
      if (api) addFiles(await api.pick_files());
    });
    ['dragenter', 'dragover'].forEach(t => host.addEventListener(t, e => {
      e.preventDefault(); state.dropField = key; host.classList.add('over');
    }));
    ['dragleave', 'drop'].forEach(t => host.addEventListener(t, () => host.classList.remove('over')));
    host.addEventListener('drop', e => { e.preventDefault(); state.dropField = key; });
  }

  function renderFiles(key) {
    const f = state.fields[key];
    const box = $('.files', f.host);
    box.innerHTML = '';
    if (!f.placeholder) f.placeholder = f.ta.placeholder;
    f.ta.placeholder = f.files.length && key.startsWith('link-') ? '' : f.placeholder;
    f.files.forEach((file, i) => {
      const el = document.createElement('span');
      el.className = 'file';
      el.innerHTML = DOC_ICON + '<span></span><button type="button">' +
        '<svg width="14" height="14" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" aria-hidden="true"><path d="M4 4l8 8M12 4l-8 8"/></svg></button>';
      el.children[1].textContent = file.name;
      const rm = el.querySelector('button');
      rm.setAttribute('aria-label', 'Ukloni ' + file.name);
      rm.title = 'Ukloni';
      rm.addEventListener('click', () => { f.files.splice(i, 1); renderFiles(key); });
      box.append(el);
    });
  }

  function addFiles(found) {
    if (!found || !found.length) return;
    const key = state.dropField && state.fields[state.dropField] ? state.dropField : defaultField();
    const f = state.fields[key];
    if (!f) return;
    const bad = found.filter(x => x.error);
    found.filter(x => !x.error).forEach(x => {
      if (!f.files.some(y => y.path === x.path)) f.files.push(x);
    });
    f.err.hidden = !bad.length;
    if (bad.length) f.err.textContent = bad[0].error;
    renderFiles(key);
  }

  function defaultField() {
    return { single: 'single', series: 'series', recipe: 'recipe', link: 'link-1' }[state.current];
  }

  // ---------- series
  function setParts(n) {
    state.parts = Math.max(2, Math.min(8, n));
    $('#parts').value = state.parts;
    $('#parts').textContent = state.parts;
  }

  function buildLinkScreen() {
    const list = $('#parts-list');
    const clips = state.start.clips || [];
    list.innerHTML = '';
    for (let i = 1; i <= state.parts; i++) {
      const c = clips[i - 1];
      const row = document.createElement('div');
      row.className = 'part';
      const meta = c ? 'snimljeno ' + c.time + ' · ' + mmss(c.duration_s) : '';
      row.innerHTML = '<div><b></b><small></small></div><div class="field"></div>';
      row.querySelector('b').textContent = 'Dio ' + i;
      row.querySelector('small').textContent = meta;
      list.append(row);
      const key = 'link-' + i;
      const keep = state.fields[key];
      makeField(row.querySelector('.field'), key, 'Zalijepi tekst ili povuci datoteku');
      const f = state.fields[key];
      f.ta.setAttribute('aria-label', 'Tekst za dio ' + i);
      $('.foot', f.host).remove();
      const pick = document.createElement('button');
      pick.type = 'button'; pick.className = 'pick'; pick.textContent = 'Odaberi datoteku';
      pick.setAttribute('aria-label', 'Odaberi datoteku za dio ' + i);
      pick.addEventListener('click', async () => { state.dropField = key; if (api) addFiles(await api.pick_files()); });
      f.host.append(pick);
      if (keep) { f.ta.value = keep.ta.value; f.files = keep.files; renderFiles(key); }
    }
  }

  function mmss(s) { s = Math.round(s || 0); return Math.floor(s / 60) + ':' + String(s % 60).padStart(2, '0'); }

  // ---------- sending
  function choice(kind) {
    const f = k => state.fields[k];
    const att = (k, part) => f(k).files.map(x => part ? { path: x.path, part } : { path: x.path });
    if (kind === 'single') return { kind: 'single', scripts: [f('single').ta.value], attachments: att('single') };
    if (kind === 'recipe') return { kind: 'recipe', name: $('#recipe-name').value, scripts: [f('recipe').ta.value], attachments: att('recipe') };
    if (kind === 'series') return { kind: 'series', name: $('#series-name').value, parts: state.parts, scripts: [f('series').ta.value], scripts_combined: true, attachments: att('series') };
    const scripts = [], attachments = [];
    for (let i = 1; i <= state.parts; i++) { scripts.push(f('link-' + i).ta.value); attachments.push(...att('link-' + i, i)); }
    return { kind: 'series', name: $('#series-name').value, parts: state.parts, scripts, scripts_combined: false, attachments };
  }

  async function send(kind) {
    const from = state.current;
    show('send');
    progress({ percent: 0, status: 'Kopiram snimke na laptop', eta_min: 0 });
    const r = api ? await api.send(choice(kind)) : null;
    if (r && !r.ok) { show(from); note(r.error); }
  }

  // one sentence at the bottom of whatever screen she is on
  let noteTimer = 0;
  function note(text) {
    const t = $('#toast'); t.textContent = text; t.hidden = false;
    clearTimeout(noteTimer); noteTimer = setTimeout(() => { t.hidden = true; }, 12000);
  }

  function progress(p) {
    $('#fill').style.width = p.percent + '%';
    $('#track').setAttribute('aria-valuenow', p.percent);
    $('#pct').textContent = p.percent + '\u202f%';
    $('#status').textContent = p.status + (p.eta_min ? ' · još oko ' + p.eta_min + ' min' : '');
  }

  // p.there: these same clips were sent before, and this is how far their video is ("sent": the camera only still had them)
  function done(p) {
    const there = (p && p.there) || '';
    $('#done-lead').textContent = 'Možeš izvaditi kameru. ' + (!there ? 'Video stiže ovdje, čut ćeš zvuk kad bude gotov.'
      : there === 'sent' ? 'Ove snimke su već poslane, novih nema.'
      : there === 'done' || there === 'checked' ? 'Od ovih snimaka je video već napravljen, čeka te u Mojim videima.'
      : 'Ove snimke su već stigle prije, na tom videu se već radi.');
    $('#done-sub').hidden = !!there;
    show('done');
    chime([[659.25, 0], [987.77, 0.14]]);
  }

  // three rising notes: the video is ready. Windows plays ui/ready.wav instead (sound.py); this is the fallback.
  function readySound() { chime([[523.25, 0], [659.25, 0.22], [783.99, 0.44]]); }

  function chime(notes) {
    const A = window.AudioContext || window.webkitAudioContext; if (!A) return;
    const c = new A(), t = c.currentTime, out = c.createGain();
    out.gain.value = 0.16; out.connect(c.destination);
    notes.forEach(([f, d]) => [1, 2].forEach((h, i) => {
      const o = c.createOscillator(), g = c.createGain();
      o.type = 'sine'; o.frequency.value = f * h;
      g.gain.setValueAtTime(0, t + d);
      g.gain.linearRampToValueAtTime(i ? 0.18 : 1, t + d + 0.012);
      g.gain.exponentialRampToValueAtTime(0.0001, t + d + (i ? 0.5 : 1.6));
      o.connect(g).connect(out); o.start(t + d); o.stop(t + d + 1.7);
    }));
  }

  // ---------- start
  function fill(start) {
    state.start = start;
    $('#greet').textContent = start.greeting;
    $('#question').textContent = start.question;
    const label = start.clips_label + (start.total_min ? ' · ' + start.total_min + ' min' : '');
    $$('[data-chip]').forEach(ch => {
      const tick = ch.classList.contains('done');
      ch.innerHTML = '<span class="dot">' + (tick ? TICK : CAM) + '</span><b></b>';
      ch.querySelector('b').textContent = label;
    });
    setParts(start.parts_default || 4);
    // Without clips the three "send" cards have nothing to send: they wait for the camera or for files from the laptop.
    const none = !!start && start.camera === false;
    $$('.cards .card').forEach(c => { if (c.dataset.go !== 'videos') c.disabled = none; });
    $('#add-clips').className = none ? 'btn' : 'btn ghost';
    $('#add-note').textContent = none ? 'ili spoji kameru' : '';
    const vc = $('#videos-card');
    if (vc) { vc.hidden = !start.videos; $('.cards').classList.toggle('four', !!start.videos); }
    theme(start.theme || 'auto');
  }

  // ---------- light or dark (Block 7.2): "auto" follows Windows until she presses the button once
  let themeMode = 'auto';
  const darkQuery = window.matchMedia ? window.matchMedia('(prefers-color-scheme: dark)') : null;
  function theme(mode) {
    themeMode = mode;
    const dark = mode === 'dark' || (mode === 'auto' && darkQuery && darkQuery.matches);
    document.documentElement.dataset.theme = dark ? 'dark' : 'light';
    $$('[data-theme-toggle]').forEach(b => {
      b.setAttribute('aria-pressed', String(dark));
      b.setAttribute('aria-label', dark ? 'Svijetli način' : 'Tamni način');
      b.title = dark ? 'Svijetli način' : 'Tamni način';
    });
  }
  if (darkQuery && darkQuery.addEventListener) darkQuery.addEventListener('change', () => { if (themeMode === 'auto') theme('auto'); });

  function wire() {
    makeField($('[data-field="single"]'), 'single');
    makeField($('[data-field="series"]'), 'series', $('[data-field="series"]').dataset.placeholder);
    makeField($('[data-field="recipe"]'), 'recipe');
    $$('[data-go]').forEach(b => b.addEventListener('click', () => b.dataset.go === 'videos' ? openVideos({}) : show(b.dataset.go)));
    $$('[data-send]').forEach(b => b.addEventListener('click', () => send(b.dataset.send)));
    $('#minus').addEventListener('click', () => setParts(state.parts - 1));
    $('#plus').addEventListener('click', () => setParts(state.parts + 1));
    $('#to-link').addEventListener('click', () => { buildLinkScreen(); show('link'); });
    $$('[data-theme-toggle]').forEach(b => b.addEventListener('click', async () => {
      const next = document.documentElement.dataset.theme === 'dark' ? 'light' : 'dark';
      theme(next);
      if (api && api.set_theme) await api.set_theme(next);
    }));
    $('#add-clips').addEventListener('click', async () => {
      const r = api && api.add_clips ? await api.add_clips() : null;
      if (!r) return;
      if (r.start) fill(r.start);
      $('#add-note').textContent = r.error || '';
    });
    let told = 0;                          // Python may start a new version only while nobody is at the window
    ['pointerdown', 'keydown'].forEach(t => document.addEventListener(t, () => {
      if (Date.now() - told > 60000 && api && api.touched) { told = Date.now(); api.touched(); }
    }, true));
    $('#ok').addEventListener('click', () => api && api.close());
    $$('[data-close]').forEach(b => b.addEventListener('click', () => api && api.close()));
    // a file dropped outside every field goes to the screen's main field
    document.addEventListener('dragover', e => e.preventDefault());
    document.addEventListener('drop', e => { e.preventDefault(); if (!e.target.closest('.field')) state.dropField = defaultField(); });
  }

  // a new camera: start again from the greeting, nothing left over from last time
  function reset(start) {
    Object.keys(state.fields).forEach(k => {
      const f = state.fields[k];
      if (k.startsWith('link-')) { delete state.fields[k]; return; }
      f.ta.value = ''; f.files = []; f.err.hidden = true; renderFiles(k);
    });
    $('#parts-list').innerHTML = '';
    $('#series-name').value = ''; $('#recipe-name').value = '';
    progress({ percent: 0, status: '', eta_min: 0 });
    fill(start);
    show('start');
  }

  // Python calls these through evaluate_js
  function offline(p) {
    $('#offline-lead').textContent = p && p.access === false
      ? 'Možeš izvaditi kameru. Ovaj laptop nije spojen na server, zato javi Juri.'
      : 'Slanje trenutno ne ide. Možeš izvaditi kameru. Čim se veza vrati, šaljem ih, ne moraš ništa raditi.';
    show('offline');
  }
  function lowDisk() { show('lowdisk'); }
  function notCopied() { show('notcopied'); }
  // E1 over whatever she has open, except a video she is changing; it goes when the camera does or its clips come
  let before = '';
  function charging(p) {
    if (!p.on) { if (state.current === 'charging') { if (!before) api.close(); else if (before === 'videos') openVideos({}); else show(before); } return; }
    if (p.was_open && ['video', 'confirm', 'older-s'].includes(state.current)) return note('Na kameri dodirni Transfer. Snimke onda dođu ovdje.');
    before = p.was_open ? state.current : ''; show('charging');
  }

  function openVideos(p) { if (window.videos) window.videos.open(p || {}); }

  window.app = { progress, done, offline, lowDisk, notCopied, charging, note, addFiles, show, reset, openVideos, readySound,
    downloading: p => window.videos && window.videos.downloading(p), hidden: () => window.videos && window.videos.hidden(),
    theme, _state: state, api: () => api };

  // Without pywebview (a browser preview or a test) a stand in answers.
  const mockApi = {
    async get_start() {
      return { videos: true, theme: new URLSearchParams(location.search).get('theme') || 'auto', camera: true, greeting: 'Bok', question: 'Što si danas snimila?', clips_label: '8 snimaka', total_min: 11, parts_default: 4,
        clips: [['14:32', 130], ['14:41', 108], ['14:50', 151], ['15:02', 115]].map(([time, duration_s]) => ({ time, duration_s })), demo: true };
    },
    async pick_files() { return [{ name: 'Histamin.docx', path: 'C:\\Users\\mama\\Documents\\Histamin.docx', size: 18000 }]; },
    async send() { let p = 0; const t = setInterval(() => { p += 2; progress({ percent: p, status: 'Šaljem ' + (1 + Math.floor(p / 13)) + '. od 8 snimaka', eta_min: Math.max(1, Math.round((100 - p) / 15)) }); if (p >= 100) { clearInterval(t); setTimeout(done, 300); } }, 80); return { ok: true }; },
    close() { show('start'); },
    async add_clips() { return { ok: true, start: await this.get_start() }; },
    async set_theme(t) { return { ok: true, theme: t }; }
  };

  async function boot(real) {
    api = real || (window.bridgeApi ? window.bridgeApi() : Object.assign(mockApi, window.videosMock || {}));
    wire();
    fill(await api.get_start());
    const s = new URLSearchParams(location.search).get('screen');
    if (s) { if (s === 'link') buildLinkScreen(); if (s === 'videos') openVideos({}); else show(s); }
  }

  let booted = false;
  window.addEventListener('pywebviewready', () => { if (!booted) { booted = true; boot(window.pywebview.api); } });
  // Preview only when opened as a file or with ?preview, never inside the app (it waits for pywebviewready).
  const preview = location.protocol === 'file:' || new URLSearchParams(location.search).has('preview');
  if (preview) setTimeout(() => { if (!booted) { booted = true; boot(null); } }, 300);
})();
