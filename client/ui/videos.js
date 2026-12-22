// "Moji videi" (Block 7.2, decision D23): her finished videos and changes, inside the same window.
// Texts: docs/UX_COPY_HR.md (E7, E8). Python side: mama_uploader/ui.py (videos_list, video_open, video_send,
// video_restore). The map of what is where comes from the server (pipeline/timeline.py), so the panel offers
// only what is on screen at the second she paused: the title while the title shows, a graphic while it shows.
(function () {
  const $ = (s, el = document) => el.querySelector(s);
  const X = '<svg width="14" height="14" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" aria-hidden="true"><path d="M4 4l8 8M12 4l-8 8"/></svg>';
  const ZONE = { title: 'Naslov', graphic: 'Grafika', image: 'Slika proizvoda', card: 'Kraj videa' };
  const ORDER = ['title', 'graphic', 'image', 'card', 'name', 'sentence'];
  const st = { list: [], d: null, items: [], t: 0, busy: false };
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
  const STATUS = { gotov: 'Gotov', radim: 'Radim novu verziju', zadrzan: 'Jure ga gleda' };

  // ---------------------------------------------------------------- E7 list
  async function open(p) {
    window.app.show('videos');
    const note = $('#videos-note'), list = $('#vlist'), retry = $('#videos-retry');
    note.textContent = 'Učitavam tvoje videe…'; list.innerHTML = ''; retry.hidden = true;
    const a = api(); if (!a || !a.videos_list) { note.textContent = 'Ovaj laptop nije spojen na server. Javi Juri.'; return; }
    const r = await a.videos_list();
    if (!r.ok) { note.textContent = r.error; retry.hidden = false; return; }
    st.list = r.videos || [];
    const fresh = (p && p.fresh || []).map(v => v.title).filter(Boolean);
    note.textContent = !st.list.length ? 'Još nema gotovih videa. Kad pošalješ snimke, video će se pojaviti ovdje.'
      : fresh.length ? 'Gotov je novi video: ' + fresh.join(', ') : '';
    st.list.forEach(v => {
      const li = document.createElement('li');
      const b = document.createElement('button');
      b.className = 'vitem'; b.type = 'button';
      b.innerHTML = '<span class="cv" aria-hidden="true"></span><span class="tx"><b></b><small></small><span class="pill"></span></span>';
      if (v.cover) $('.cv', b).style.backgroundImage = 'url("' + v.cover.replace(/"/g, '%22') + '")';
      $('b', b).textContent = v.title || 'Video bez naslova';
      $('small', b).textContent = [day(v.created), v.duration ? mmss(v.duration) : ''].filter(Boolean).join(' · ');
      const pill = $('.pill', b); pill.textContent = STATUS[v.status] || v.status; pill.classList.add(v.status);
      b.setAttribute('aria-label', (v.title || 'Video') + ', ' + (STATUS[v.status] || ''));
      b.addEventListener('click', () => openVideo(v.id));
      li.append(b); list.append(li);
    });
    const first = $('.vitem', list); if (first) first.focus({ preventScroll: true });
  }

  // ---------------------------------------------------------------- E8 one video
  async function openVideo(id, n) {
    const note = $('#videos-note');
    note.textContent = 'Preuzimam video…';
    const r = await api().video_open(id, n || 0);
    if (!r.ok) { note.textContent = r.error; $('#videos-retry').hidden = false; return; }
    note.textContent = '';
    st.d = r; if (!n) st.items = [];
    const latest = r.versions[r.versions.length - 1].n;
    $('#video-h').textContent = r.title || 'Video';
    $('#video-ver').textContent = r.shown === latest ? 'Verzija ' + r.shown : 'Starija verzija ' + r.shown + ' od ' + latest;
    $('#older').hidden = r.versions.length < 2;
    const v = player();
    v.src = r.src; v.currentTime = 0;
    $('#scrub').max = String(r.map.duration || 100); $('#scrub').value = '0';  // the map's length until the file says it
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
    $('#send-changes').disabled = !st.items.length || !editable();
    drawZones();
  }

  function here(t) {
    const at = st.d.map.zones.filter(z => z.from <= t && t <= z.to);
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
      st.items.splice(+b.dataset.rm, 1); drawMarks(); idle();
    }));
  }

  function idle() {
    const panel = $('#panel');
    if (!editable()) {
      const why = st.d.shown !== latestN() ? 'Ovo je starija verzija. Promjene se šalju na zadnju verziju.'
        : st.d.status === 'radim' ? 'Upravo radim novu verziju. Promjene možeš poslati kad bude gotova.'
        : st.d.rounds_left <= 0 ? 'Danas su poslane već tri runde promjena. Sutra možeš poslati nove.'
        : 'Ovaj video se više ne može mijenjati. Javi Juri.';
      panel.innerHTML = '<h2>Pogledaj video</h2><p>' + esc(why) + '</p>' + minePanel();
      bindMine(panel); return;
    }
    panel.innerHTML = '<h2>Zaustavi video gdje želiš nešto promijeniti</h2>' +
      '<p>Ponudit ću ti samo ono što je u tom trenutku na videu.</p>' +
      '<label class="l" for="general">Općenito o videu</label>' +
      '<textarea id="general" rows="3" placeholder="npr. Sve je super, samo malo brže"></textarea>' +
      '<div class="row-btns"><button class="btn ghost" type="button" id="general-add">Dodaj</button></div>' + minePanel();
    $('#general-add').addEventListener('click', () => {
      const t = $('#general').value.trim(); if (!t) { $('#general').focus(); return; }
      st.items.push({ kind: 'general', text: t }); drawMarks(); idle();
    });
    bindMine(panel);
  }

  function paused(t) {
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
    panel.innerHTML = '<h2>Na ' + mmss(t) + '</h2><p>Što želiš promijeniti?</p><div class="kinds">' +
      opts.map(([k, label, sub], i) => '<button class="kind" type="button" data-o="' + i + '"><span class="sw z-' + k + '" aria-hidden="true"></span><span>' +
        esc(label) + (sub ? '<small>' + esc(sub.length > 46 ? sub.slice(0, 44) + '…' : sub) + '</small>' : '') + '</span></button>').join('') +
      '</div><div class="row-btns"><button class="quiet" type="button" id="resume">Nastavi gledati</button></div>' + minePanel();
    panel.querySelectorAll('[data-o]').forEach(b => b.addEventListener('click', () => form(...opts[+b.dataset.o])));
    $('#resume').addEventListener('click', play);
    bindMine(panel);
    const first = $('.kind', panel); if (first) first.focus({ preventScroll: true });
  }

  function choicesHtml(list) {
    return '<div class="choices" role="group">' + list.map(([v, l]) =>
      '<button class="choice" type="button" aria-pressed="false" data-c="' + v + '">' + esc(l) + '</button>').join('') + '</div>';
  }

  function form(kind, label, sub, z) {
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
    $('#f-cancel').addEventListener('click', () => paused(t));
    $('#f-save').addEventListener('click', () => {
      const text = txt ? txt.value.trim() : '', note = $('#f-note', panel) ? $('#f-note', panel).value.trim() : '';
      let item = null;
      if (kind === 'title') { if (!text) return err('Upiši novi naslov.'); item = { kind, text, t }; st.items = st.items.filter(i => i.kind !== 'title'); }
      if (kind === 'captions') { if (!text) return err('Upiši kako rečenica treba pisati.'); if (text === z.text) return err('Rečenica je ista kao prije.'); item = { kind, t, words: z.words, text, said: z.text }; }
      if (kind === 'cut') item = { kind, t, words: z.words, said: z.text, text: note };
      if (kind === 'sound') { if (!choice) return err('Odaberi što ne valja.'); item = { kind, t, choice, text: note }; }
      if (kind === 'graphic' || kind === 'image') {
        if (!choice) return err('Odaberi jednu mogućnost.');
        if (choice === 'text' && !text) return err('Napiši što želiš.');
        item = { kind, t, n: z.n, choice, text };
      }
      if (kind === 'card') { if (!text) return err('Napiši što želiš promijeniti.'); item = { kind, t, text }; }
      st.items.push(item); drawMarks(); idle();
    });
    const f = panel.querySelector('input, textarea:not([hidden]), .choice'); if (f) f.focus();
  }

  // ---------------------------------------------------------------- send, restore
  function confirmScreen() {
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
      ? 'Nova verzija stiže za nekoliko minuta. Dobit ćeš i mail.'
      : 'Nova verzija stiže za otprilike pola sata. Dobit ćeš i mail.';
    window.app.show('sent');
  }

  function olderScreen() {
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
        $('#sent-lead').textContent = 'Verzija ' + v.n + ' je opet zadnja. Dobit ćeš je i na mail.';
        window.app.show('sent');
      });
      list.append(li);
    });
    window.app.show('older-s');
  }

  function wire() {
    const v = player(), playV = play, btn = $('#play'), scrub = $('#scrub');
    btn.addEventListener('click', () => v.paused ? playV() : v.pause());
    v.addEventListener('play', () => { btn.classList.add('on'); btn.setAttribute('aria-label', 'Zaustavi video'); idle(); });
    v.addEventListener('pause', () => { btn.classList.remove('on'); btn.setAttribute('aria-label', 'Pokreni video'); if (!v.ended) paused(v.currentTime); });
    v.addEventListener('ended', () => { btn.classList.remove('on'); idle(); });
    v.addEventListener('timeupdate', () => { scrub.value = String(v.currentTime); scrub.setAttribute('aria-valuetext', mmss(v.currentTime)); });
    scrub.addEventListener('input', () => { v.pause(); v.currentTime = +scrub.value; paused(+scrub.value); });
    document.addEventListener('keydown', e => {
      if (!$('#video').classList.contains('on') || e.target.closest('input:not([type=range]), textarea, button')) return;
      if (e.key === ' ') { e.preventDefault(); v.paused ? playV() : v.pause(); }
      if (e.key === 'ArrowLeft' || e.key === 'ArrowRight') {
        e.preventDefault(); v.pause(); v.currentTime = Math.max(0, Math.min(duration(), v.currentTime + (e.key === 'ArrowLeft' ? -5 : 5))); paused(v.currentTime);
      }
    });
    $('#video-back').addEventListener('click', () => { v.pause(); open({}); });
    $('#send-changes').addEventListener('click', confirmScreen);
    $('#confirm-back').addEventListener('click', () => window.app.show('video'));
    $('#confirm-send').addEventListener('click', send);
    $('#sent-ok').addEventListener('click', () => open({}));
    $('#older').addEventListener('click', olderScreen);
    $('#older-back').addEventListener('click', () => window.app.show('video'));
    $('#videos-retry').addEventListener('click', () => open({}));
  }

  window.videos = { open, openVideo, _st: st, _here: here };
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', wire); else wire();

  // Preview without pywebview: a stand in with one video, so the screens can be looked at and tested.
  window.videosMock = {
    async videos_list() {
      return { ok: true, videos: [
        { id: 'J1', title: 'ZAMISLITE BEBU KOJA SPAVA CIJELU NOĆ', version: 1, status: 'gotov', created: '2026-12-21T16:00:00Z', duration: 117, cover: '' },
        { id: 'J2', title: 'MOŽDA NIJE MAMURLUK', version: 2, status: 'radim', created: '2026-12-16T21:00:00Z', duration: 94, cover: '' }] };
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
    async video_restore(id, n) { return { ok: true, version: 3 }; }
  };
})();
