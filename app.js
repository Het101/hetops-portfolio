// hetops.dev: opens the deck, turns the page's sections into sheets beside it, and fills in the live numbers.
// No tokens in this file, ever: anything shipped to the browser is readable by every visitor.
(() => {
  // ── Analytics (Umami, self-hosted, cookieless) ──
  const s = document.createElement('script');
  s.defer = true; s.src = 'https://analytics.hetops.dev/script.js'; s.dataset.websiteId = '3b6004b2-abef-471c-a807-fdacd7981321'; s.dataset.domains = 'hetops.dev';
  document.head.appendChild(s);
  const track = (name, data) => { try { window.umami?.track(name, data); } catch {} };

  const $ = (q, el = document) => el.querySelector(q), $$ = (q, el = document) => [...el.querySelectorAll(q)];
  const root = document.documentElement, main = $('#main'), canvas = $('#deck'), tag = $('#tag'), say = $('#say'), night = $('#night'), all = $('#all');
  const sections = $$('main > section'), store = { get: (k) => { try { return localStorage.getItem(k); } catch { return null; } }, set: (k, v) => { try { v ? localStorage.setItem(k, v) : localStorage.removeItem(k); } catch {} } };
  let deck = null, open = null, opener = null, calm = 0;

  // ── Sheets ── each section knows its thing on the desk (data-deck); a sheet with data-one shows one article at a time
  const button = (label, icon, act) => { const b = Object.assign(document.createElement('button'), { type: 'button', className: 'btn', innerHTML: `<i class="ph ${icon}" aria-hidden="true"></i>` }); b.setAttribute('aria-label', label); b.addEventListener('click', act); return b; };
  for (const sec of sections) {
    const top = document.createElement('div'), h = $('h2', sec), one = sec.dataset.one, list = one ? $$(':scope > article', sec) : []; top.className = 'sheet-top'; h.tabIndex = -1;
    const count = document.createElement('span'); top.append(count);
    if (one) {
      const step = (d) => { const i = list.findIndex((a) => a.classList.contains('on')); visit(list[(i + d + list.length) % list.length].id); };
      top.append(button(`Previous ${one}`, 'ph-arrow-left', () => step(-1)), button(`Next ${one}`, 'ph-arrow-right', () => step(1)));
      sec.show = (a) => { list.forEach((x) => x.classList.toggle('on', x === a)); count.textContent = `${list.indexOf(a) + 1} of ${list.length}`; }; sec.show(list[0]); sec.list = list;
    }
    top.append(button('Close', 'ph-x', () => close())); sec.prepend(top);
  }
  const products = $$('#work > article').filter((a) => a.dataset.figure);
  const free = (sec) => { const r = sec.getBoundingClientRect(), side = r.width < innerWidth * .9; return side ? { right: innerWidth - r.left, bottom: 60 } : { bottom: innerHeight - r.top }; };
  const bare = () => ({ bottom: $('.bar').offsetHeight });

  function show(target) {      // target: a section, or an article inside one
    const sec = target.closest('main > section'); if (!sec) return;
    if (sec.show) { if (target === sec) target = $(':scope > .on', sec); sec.show(target); }
    $$('.bar [aria-current]').forEach((a) => a.removeAttribute('aria-current')); $(`.bar [href="#${sec.id}"]`)?.setAttribute('aria-current', 'true');
    if (!root.classList.contains('deck')) { target.scrollIntoView(); return; }
    hint();
    const fresh = open !== sec; if (fresh) { open?.classList.remove('open'); if (!open) opener = document.activeElement; open = sec; sec.classList.add('open'); track('section-view', { section: sec.id }); }
    sec.scrollTop = 0; arrive(sec); if (fresh) $('h2', sec).focus({ preventScroll: true });
    if (!deck) return;
    const page = +(target.id.match(/^note-(\d+)$/)?.[1] || 0), at = products.indexOf(target);
    // transforms are still settling, so measure where the sheet will rest
    const still = sec.style.transform; sec.style.transition = 'none'; sec.style.transform = 'none'; const room = free(sec); sec.style.transform = still; void sec.offsetWidth; sec.style.transition = '';
    deck.go(target.closest('[data-deck]').dataset.deck, room); if (page) deck.turn(page - deck.page); if (at >= 0 && deck.shown !== at) deck.product(at);
  }
  function hide() { if (!open) return; open.classList.remove('open'); open = null; $$('.bar [aria-current]').forEach((a) => a.removeAttribute('aria-current')); deck?.go(null, bare()); opener?.focus?.({ preventScroll: true }); opener = null; }
  function close() { if (location.hash) history.pushState(null, '', location.pathname + location.search); hide(); }
  function route() { const t = location.hash.length > 1 && document.getElementById(decodeURIComponent(location.hash.slice(1)).replace(/^check$/, 'dns')); if (t && main.contains(t) && t !== main) show(t); else hide(); }
  // beside the desk, a plain # link would let the browser move the focus out of the sheet a frame later
  function visit(id) { if (!root.classList.contains('deck')) { location.hash = id; return; } if (location.hash !== `#${id}`) history.pushState(null, '', `#${id}`); route(); }
  addEventListener('hashchange', route); addEventListener('popstate', route);
  document.addEventListener('click', (e) => { const a = e.target.closest('a[href^="#"]'); if (!a) return; if (all.contains(a)) all.hidePopover?.(); if (!root.classList.contains('deck')) return; e.preventDefault(); if (a.hash === '#top') close(); else visit(a.hash.slice(1)); });
  addEventListener('keydown', (e) => {
    if (e.defaultPrevented || e.ctrlKey || e.metaKey || e.altKey || /INPUT|TEXTAREA/.test(e.target.tagName)) return;
    if (e.key === 'Escape' && open && !all.matches(':popover-open')) close();
    if (open?.show && root.classList.contains('deck') && (e.key === 'ArrowRight' || e.key === 'ArrowLeft')) $(`.sheet-top button:nth-of-type(${e.key === 'ArrowLeft' ? 1 : 2})`, open).click();
  });

  // ── The deck ──
  const NAMES = { screen_live: ['live', 'Production, live'], screen_lab: ['lab', 'My Kubernetes lab'], screen_ship: ['shipped', 'What I shipped'], id_rail: ['experience', 'Where I have worked'], medal_rail: ['awards', 'Medals'], hologram: ['work', 'My products'], servers: ['how-its-wired', 'How it all connects'], scratchpad: ['notes', 'How I think'], resume: ['resume', 'My résumé'], coffee: ['contact', 'Coffee? Talk to me'], switch: ['', 'Do not press'], het: ['us', 'Hi, I am Het'], her: ['us', 'My wife'], watchdog: ['watchdog', 'The watchdog'], keyboard: ['how-i-ship', 'How I ship'], note_1: ['writing', 'Longer writing'], note_2: ['writing', 'Longer writing'], note_3: ['writing', 'Longer writing'] };
  const what = (n) => (n?.startsWith('waste') ? [`failed-${n.slice(6)}`, 'An idea that failed'] : NAMES[n]);
  const tell = (text, bad, link) => { say.textContent = text; say.classList.toggle('bad', !!bad); if (link) say.append(' ', Object.assign(document.createElement('a'), { href: link[0], textContent: link[1] })); };
  const hint = () => { if (say.dataset.hint) { delete say.dataset.hint; say.textContent = ''; } };
  const SAID = { start: 'You broke it. One copy of the api is about to die.', killed: 'One of two copies is down. The other keeps answering.', seen: 'Kubernetes notices. I am already looking.', pull: 'A new copy is starting.', probe: 'It has to pass its health check before it gets any traffic.', fixed: 'Two of two. Nobody had to wake up.', dawn: 'That was a drill.', idle: '' };
  function phase(p) { const bad = !/fixed|dawn|idle/.test(p); tell(SAID[p], bad, p === 'dawn' && ['/lab/', 'Break the real one']); night.setAttribute('aria-disabled', String(p !== 'idle')); night.textContent = p === 'idle' ? 'Break something' : bad ? 'Fixing it' : 'Fixed'; if (p === 'idle') outage(); }
  function press() { if (!deck || deck.running) return; close(); hint(); track('night-shift'); deck.night(); }
  night.addEventListener('click', press);
  const live = { down: 0, lab: '' };
  function outage() { if (!deck || deck.running) return; deck.outage(live.down ? 2 : live.lab ? 1 : 0); if (live.down) tell(`${live.down} of my services ${live.down > 1 ? 'are' : 'is'} down right now. This alarm is real.`, true); else if (live.lab) tell(`Someone is breaking the real lab right now: ${live.lab}.`, true, ['/lab/', 'Watch']); else if (say.classList.contains('bad')) tell(''); }

  const supported = () => { try { return !!document.createElement('canvas').getContext('webgl2'); } catch { return false; } };
  async function enter() {
    root.classList.add('deck');
    try {
      const { start } = await import('/deck.js'); await document.fonts.load('640 40px Archivo');
      deck = await start({
        canvas,
        onPick(n) { hint(); if (n === 'switch') return press(); const w = what(n); if (!w) return close(); const id = n === 'hologram' && products[deck.shown] ? products[deck.shown].id : n === 'scratchpad' ? `note-${deck.page}` : w[0]; visit(id); track('desk-click', { thing: n }); },
        onHover(n, at) { const w = n && what(n); tag.classList.toggle('on', !!w); if (w) { if (tag.textContent !== w[1]) tag.textContent = w[1]; const half = tag.offsetWidth / 2; tag.style.transform = `translate(${Math.min(innerWidth - half - 8, Math.max(half + 8, at.x)) - half}px, ${Math.max(8, at.y - 44)}px)`; } },
        onPhase: phase,
        onPage(k) { if (open?.id !== 'notes' || location.hash === `#note-${k}`) return; history.replaceState(null, '', `#note-${k}`); open.show($(`#note-${k}`)); },
      });
    } catch (e) { console.error(e); return leave(); }      // no deck is fine: the page underneath has everything
    window.deck = deck; deck.go(null, bare()); night.hidden = false; paint(); outage();
    const lit = () => { if (root.classList.contains('lit')) return; root.classList.add('lit'); if (!location.hash && !say.textContent) { say.dataset.hint = '1'; tell(matchMedia('(pointer: coarse)').matches ? 'Drag to look around. Tap anything.' : 'Drag to look around, scroll to lean in, click anything.'); calm = setTimeout(hint, 9000); } };
    setTimeout(lit, matchMedia('(prefers-reduced-motion: reduce)').matches ? 0 : 900); canvas.addEventListener('pointerdown', () => { lit(); clearTimeout(calm); setTimeout(hint, 1500); }, { once: true });
    if (location.hash) route();
  }
  function leave() { root.classList.remove('deck', 'lit'); tag.classList.remove('on'); deck?.pause(true); open?.classList.remove('open'); open = null; night.hidden = true; $('#deckOn').hidden = !supported(); $('#plain').hidden = true; say.textContent = ''; }
  $('#plain').addEventListener('click', () => { store.set('plain', '1'); all.hidePopover?.(); leave(); scrollTo(0, 0); main.scrollIntoView(); track('plain-page'); });
  $('#deckOn').addEventListener('click', () => { store.set('plain', ''); location.href = '/'; });

  // ── Copy the address ──
  $$('[data-copy]').forEach((b) => { const was = b.textContent; b.addEventListener('click', async () => { try { await navigator.clipboard.writeText(b.dataset.copy); b.textContent = 'Copied'; } catch { b.textContent = b.dataset.copy; } setTimeout(() => { b.textContent = was; }, 1800); }); });

  // ── Live numbers, from public sources ── the monitors and the sheets show the same ones
  const data = { live: null, lab: null, shipped: $$('#log li').map((li) => ({ when: $('time', li).textContent, name: $('b', li).textContent, what: $('span', li).textContent })) };
  function paint() { if (!deck) return; deck.data(data); if (deck.shown < 0) deck.products(products.map((a) => ({ name: $('h3', a).firstChild.textContent.trim(), line: a.dataset.line, figure: a.dataset.figure }))); }
  const get = (url, ms = 9000) => fetch(url, { signal: AbortSignal.timeout(ms) }).then((r) => (r.ok ? r.json() : null)).catch(() => null);
  const ago = (iso) => { const m = Math.max(0, Math.round((Date.now() - Date.parse(iso)) / 60000)); return m < 1 ? 'just now' : m < 60 ? `${m} min ago` : m < 2880 ? `${Math.round(m / 60)} h ago` : `${Math.round(m / 1440)} days ago`; };
  const ms = (n) => (n < 1 ? 'under 1 ms' : n < 1000 ? `${n} ms` : `${(n / 1000).toFixed(1)} s`);
  const row = (el, text, state) => { el.dataset.state = state || ''; $('dd', el).textContent = text; };
  async function health() {
    const [w, d] = await Promise.all([get('https://dns.hetops.dev/api/watch'), get('https://drill.hetops.dev/api/health')]), ok = Array.isArray(w?.services);
    data.live = ok ? w : { failed: true }; live.down = ok ? w.services.filter((x) => !x.up).length : 0;
    for (const el of $$('[data-svc]')) { const x = ok && w.services.find((y) => y.name === el.dataset.svc); row(el, x ? (x.up ? ms(x.ms) : 'down') : 'no answer', x ? (x.up ? 'ok' : 'bad') : ''); }
    $('#estUp').textContent = ok ? `${w.up} of ${w.total} up` : '';
    for (const el of $$('[data-drill]')) { const x = d?.drills?.find((y) => y.name === el.dataset.drill && !y.pending); row(el, x ? (x.ok ? `restored ${ago(x.at)}` : 'the last restore failed') : 'no answer', x ? (x.ok ? 'ok' : 'bad') : ''); }
    if (ok) $('#estAt').textContent = `Checked ${ago(w.checkedAt)}, from outside.`;
    paint(); outage();
  }
  async function lab() {
    const core = await import('/lab/core.js'), api = core.apiBase(location.search), [st, runs] = await Promise.all([get(`${api}/chaos/status`, 6000), get(`${api}/chaos/incidents`, 6000)]);
    const list = Array.isArray(runs) ? runs.filter((r) => core.ACTIONS[r.action]) : [], now = list.find((r) => r.status === 'running'), last = core.lastRun(runs), b = core.budgetView(st?.slo), frozen = b.state === 'frozen' || b.state === 'spent';
    live.lab = now ? String(now.title || now.action) : '';
    data.lab = st || runs ? { active: !!now, incidents: list.slice(0, 2).map((r) => ({ title: String(r.title || r.action), open: r.status === 'running', note: r.status === 'running' ? 'healing now' : Number.isFinite(r.recoveryMs) ? `recovered in ${core.formatMs(r.recoveryMs)}` : 'did not recover' })) } : { failed: true };
    const box = $('#labLive'), put = (k, text, state) => { const el = $(`[data-k=${k}]`, box); el.hidden = !text; row(el, text, state); }; box.hidden = !st;
    if (st) { put('state', now ? `${live.lab}, healing` : st.enabled !== true ? 'Switched off for now' : frozen ? 'Frozen: the budget is spent' : 'Open: pick a failure', now || frozen ? 'warn' : st.enabled === true ? 'ok' : ''); put('budget', b.state === 'none' ? '' : `${Math.round(b.meter * 100)}%`, b.state === 'ok' ? 'ok' : 'bad'); put('last', last ? (last.healed ? `${last.title}, healed in ${last.time}` : `${last.title}, did not recover`) : '', last?.healed ? 'ok' : 'bad'); }
    paint(); outage();
  }
  const every = (f, sec) => { f(); setInterval(() => { if (!document.hidden) f(); }, sec * 1000); };
  every(health, 120); every(lab, 60);

  const setLive = (key, n) => $$(`[data-live="${key}"]`).forEach((el) => { el.closest('[data-live-hide]')?.removeAttribute('hidden'); el.textContent = Number(n).toLocaleString('en-IN'); });
  const once = {
    work: () => ['threadvault:npm', 'retirement-radar:npmRadar'].forEach(async (x) => { const [pkg, key] = x.split(':'), r = await get(`https://api.npmjs.org/downloads/point/last-month/${pkg}`); if (r?.downloads != null) setLive(key, r.downloads); }),
    // ponytail: contributions come from a third-party public API; move to a server-side job if it disappears.
    shipped: async () => {
      const per = await Promise.all(['Het101', 'Hetu29'].map(async (u) => { const [cal, repos, prs] = await Promise.all([get(`https://github-contributions-api.jogruber.de/v4/${u}?y=last`), get(`https://api.github.com/users/${u}/repos?per_page=100&type=owner`), get(`https://api.github.com/search/issues?q=author:${u}+type:pr`)]); return { cal, repos: repos?.length || 0, prs: prs?.total_count || 0 }; }));
      for (const k of ['repos', 'prs']) { const n = per.reduce((t, p) => t + p[k], 0); if (n) setLive(k, n); }
      const days = new Map(); for (const p of per) for (const d of p.cal?.contributions || []) days.set(d.date, (days.get(d.date) || 0) + d.count);
      if (!days.size) return; setLive('contributions', [...days.values()].reduce((a, b) => a + b, 0));
      const list = [...days].sort(([a], [b]) => (a < b ? -1 : 1)), cell = (n, date) => { const i = document.createElement('i'); if (date) { i.dataset.l = n === 0 ? 0 : n < 3 ? 1 : n < 6 ? 2 : n < 10 ? 3 : 4; i.title = `${n} on ${date}`; } else i.style.visibility = 'hidden'; return i; };
      $('#heatmap').replaceChildren(...Array.from({ length: new Date(list[0][0]).getUTCDay() }, () => cell()), ...list.map(([date, n]) => cell(n, date)));
    },
  };
  function arrive(sec) { const f = once[sec.id]; if (f) { delete once[sec.id]; f(); } }
  const io = new IntersectionObserver((es) => es.forEach((e) => { if (e.isIntersecting && !root.classList.contains('deck')) { io.unobserve(e.target); arrive(e.target); track('section-view', { section: e.target.id }); } })); sections.forEach((x) => io.observe(x));

  // ── Check a domain: the real DNS Intelligence API ──
  (() => {
    const form = $('#checkForm'), input = $('#checkInput'), go = $('#checkGo'), err = $('#checkErr'), out = $('#checkOut');
    const clean = (v) => v.trim().toLowerCase().replace(/^https?:\/\//, '').replace(/[/?#].*$/, '').replace(/\.$/, ''), valid = (d) => /^(?!-)[a-z0-9-]{1,63}(\.(?!-)[a-z0-9-]{1,63})+$/.test(d);
    const post = (path, domain) => fetch(`https://dns.hetops.dev/api/${path}`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ domain }) }).then((r) => r.json().then((d) => (r.ok ? d : Promise.reject(new Error(d.error || `HTTP ${r.status}`)))));
    const line = (k, v, state) => { const d = document.createElement('div'), dt = document.createElement('dt'), dd = document.createElement('dd'); d.dataset.state = state; dt.textContent = k; dd.textContent = v; d.append(dt, dd); return d; };
    const spfLine = (m) => { const x = m?.spf; if (!x || x.error) return ['could not check', '']; if (!x.present) return ['no record published', 'bad']; const n = x.lookups?.count ?? 0, lim = x.lookups?.limit || 10; return [`${n} of ${lim}: ${n > lim ? 'over the limit, SPF fails' : n === lim ? 'one more breaks it' : n >= lim - 2 ? `${lim - n} left` : 'fine'}`, n > lim ? 'bad' : n >= lim - 2 ? 'warn' : 'ok']; };
    const dmarcLine = (m) => { const x = m?.dmarc; if (!x || x.error) return ['could not check', '']; if (!x.present) return ['none: spoofed mail is not blocked', 'bad']; return x.policy === 'reject' ? ['reject: spoofed mail is refused', 'ok'] : x.policy === 'quarantine' ? ['quarantine: spoofed mail goes to spam', 'warn'] : ['none: monitoring only', 'bad']; };
    const tlsLine = (t) => { const n = t?.certificate?.daysRemaining; return n == null ? ['none found', ''] : [`${n} days left`, n <= 7 ? 'bad' : n <= 30 ? 'warn' : 'ok']; };
    async function run(domain) {
      err.hidden = true; if (!valid(domain)) { err.textContent = 'Enter a domain like example.com.'; err.hidden = false; input.focus(); return; }
      go.disabled = true; go.textContent = 'Checking'; const [mail, tls] = await Promise.allSettled([post('email-security', domain), post('ssl', domain)]); go.disabled = false; go.textContent = 'Check';
      if (mail.status === 'rejected' && tls.status === 'rejected') { out.hidden = true; err.textContent = /rate|429/i.test(mail.reason.message) ? 'Too many checks right now. Try again in a minute.' : mail.reason instanceof TypeError ? 'Could not reach DNS Intelligence from here. Try again.' : `That check did not finish (${mail.reason.message}).`; err.hidden = false; track('portfolio-check-error'); return; }
      const m = mail.value, a = Object.assign(document.createElement('a'), { href: `https://dns.hetops.dev/?domain=${encodeURIComponent(domain)}`, target: '_blank', rel: 'noopener', textContent: `Full report for ${domain}` });
      out.replaceChildren(line('SPF lookups', ...spfLine(m)), line('DMARC policy', ...dmarcLine(m)), line('Certificate', ...tlsLine(tls.value))); out.hidden = false; $('#checkMore').replaceChildren(a); track('portfolio-check');
    }
    form.addEventListener('submit', (e) => { e.preventDefault(); input.value = clean(input.value); run(input.value); });
    $$('[data-try]', form).forEach((b) => b.addEventListener('click', () => { input.value = b.dataset.try; run(b.dataset.try); }));
  })();

  if (supported() && !store.get('plain') && !navigator.connection?.saveData) { $('#plain').hidden = false; enter(); } else { leave(); if (location.hash) route(); }
})();
