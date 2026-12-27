// What the three monitors show. Plain canvas drawing from live data; the same numbers are in the page as text.
const BG = '#0a0f18', DIM = '#7f90ab', LINE = '#1b2536', OK = '#5fe0b0', BAD = '#ff5a48', WARN = '#ffb04a', INK = '#eef2f8';

/** The drill's timetable, in seconds after the red button. */
export const NIGHT = {
  killed: 1, seen: 3, pull: 6, probe: 9, fixed: 12.5, dawn: 14, end: 24,
  at(t) { return t < this.killed ? 'start' : t < this.seen ? 'killed' : t < this.pull ? 'seen' : t < this.probe ? 'pull' : t < this.fixed ? 'probe' : t < this.dawn ? 'fixed' : 'dawn'; },
};
const SAY = { start: 'Everything is healthy', killed: 'api pod killed', seen: 'Kubernetes notices: 1 of 2 ready', pull: 'New pod starting', probe: 'Checking it before sending traffic', fixed: '2 of 2 ready. Nobody had to wake up', dawn: '2 of 2 ready. Nobody had to wake up' };

const text = (c, s, x, y, font, fill, align = 'left') => { c.font = font; c.fillStyle = fill; c.textAlign = align; c.fillText(s, x, y); };
const UI = (w, px) => `${w} ${px}px Archivo, sans-serif`, MONO = (px) => `500 ${px}px "JetBrains Mono", monospace`;
const dot = (c, x, y, r, fill) => { c.beginPath(); c.arc(x, y, r, 0, 7); c.fillStyle = fill; c.fill(); };
function top(c, w, title, state, col) {
  c.globalAlpha = 1; c.fillStyle = BG; c.fillRect(0, 0, w, c.canvas.height); text(c, title, 52, 84, UI(620, 34), '#93a3bd');
  if (state) { c.font = MONO(24); const n = c.measureText(state).width; dot(c, w - 52 - n - 19, 76, 7, col); text(c, state, w - 52, 84, MONO(24), col, 'right'); }
}
const cut = (c, s, w) => { while (s.length > 3 && c.measureText(s).width > w) s = s.replace(/.…?$/, '…'); return s; };

export function paintLive(c, { live, drill }) {
  const red = drill && drill.t < NIGHT.fixed && drill.t > NIGHT.killed;
  if (red) { top(c, 1200, 'Production', 'drill', BAD); text(c, '1/2', 48, 360, UI(700, 270), INK); text(c, 'one copy is down', 60, 430, UI(600, 38), BAD); text(c, 'the other copy is still', 60, 492, MONO(22), DIM); text(c, 'answering every request', 60, 526, MONO(22), DIM); }
  else if (!live) { top(c, 1200, 'Production', 'asking', DIM); text(c, 'Asking the status page', 60, 330, UI(600, 44), DIM); return; }
  else if (live.failed) { top(c, 1200, 'Production', 'no answer', WARN); text(c, 'Status page not reachable', 60, 320, UI(600, 44), INK); text(c, 'see status.hetops.dev', 60, 376, MONO(26), DIM); return; }
  else {
    const all = live.up === live.total; top(c, 1200, 'Production', 'live', all ? OK : BAD); c.letterSpacing = '-14px'; c.font = UI(700, 270); const a = String(live.up), n = c.measureText(a).width; text(c, a, 48, 360, c.font, INK); text(c, '/', 48 + n, 360, c.font, '#33435e'); text(c, String(live.total), 48 + n + c.measureText('/').width, 360, c.font, INK); c.letterSpacing = '0px';
    text(c, all ? 'everything is up' : `${live.total - live.up} down right now`, 60, 430, UI(600, 38), all ? OK : BAD); text(c, 'checked from outside,', 60, 492, MONO(22), '#6d7e99'); text(c, 'every 10 minutes', 60, 526, MONO(22), '#6d7e99');
  }
  const list = red ? [{ name: 'api, copy 1', ms: 41, up: true }, { name: 'api, copy 2', ms: 0, up: false }] : live.services.slice(0, 6), most = Math.max(...list.map((s) => s.ms || 0), 1);
  list.forEach((s, i) => { const y = 146 + i * 82; c.fillStyle = LINE; c.fillRect(556, y, 592, 2); text(c, s.name, 556, y + 51, UI(560, 28), INK); c.fillStyle = s.up ? OK : BAD; c.beginPath(); c.roundRect(806, y + 36, s.up ? Math.max(8, (s.ms || 0) / most * 256) : 256, 10, 5); c.fill(); text(c, s.up ? `${s.ms || '<1'} ms` : 'down', 1148, y + 50, MONO(24), s.up ? DIM : BAD, 'right'); });
}

export function paintLab(c, { lab, drill }, time = 0) {
  const p = drill?.phase, bad = p === 'killed' || p === 'seen' || p === 'pull' || p === 'probe', real = !drill && lab?.active; top(c, 1200, 'Kubernetes lab', drill ? (bad ? 'drill: degraded' : 'drill: healthy') : real ? 'being tested' : lab?.failed ? 'no answer' : lab ? 'healthy' : 'asking', bad ? BAD : real || (lab?.failed && !drill) ? WARN : lab || drill ? OK : DIM);
  const wire = (...q) => { c.beginPath(); c.moveTo(q[0], q[1]); if (q.length > 4) c.bezierCurveTo(...q.slice(2)); else c.lineTo(q[2], q[3]); c.strokeStyle = '#2a3a55'; c.lineWidth = 5; c.stroke(); };
  wire(120, 270, 250, 270); wire(250, 270, 340, 270, 330, 200, 430, 200); wire(250, 270, 340, 270, 330, 340, 430, 340); wire(430, 200, 640, 200); wire(430, 200, 540, 200, 530, 340, 640, 340); wire(430, 340, 640, 340); wire(430, 340, 540, 340, 530, 200, 640, 200); wire(640, 200, 740, 200, 740, 270, 850, 270); wire(640, 340, 740, 340, 740, 270, 850, 270); wire(850, 270, 1010, 270);
  const node = (x, y, r, col, core, dash) => { c.beginPath(); c.arc(x, y, r, 0, 7); c.fillStyle = BG; c.fill(); c.lineWidth = 7; c.strokeStyle = col; c.setLineDash(dash || []); c.stroke(); c.setLineDash([]); if (core) dot(c, x, y, core, col); };
  node(120, 270, 34, '#8fa3c4', 14); node(250, 270, 34, '#8fa3c4', 14); node(430, 200, 42, '#7fb2ff', 20); node(430, 340, 42, '#7fb2ff', 20); node(640, 200, 42, OK, 20);
  if (p === 'killed' || p === 'seen') { node(640, 340, 42, BAD, 0, [10, 12]); c.lineWidth = 8; c.strokeStyle = BAD; c.beginPath(); c.moveTo(626, 326); c.lineTo(654, 354); c.moveTo(654, 326); c.lineTo(626, 354); c.stroke(); } else if (p === 'pull' || p === 'probe') { node(640, 340, 42, WARN, p === 'probe' ? 14 : 0, [22, 14]); c.beginPath(); c.arc(640, 340, 56, time * 5, time * 5 + 1.8); c.lineWidth = 5; c.strokeStyle = WARN; c.stroke(); } else node(640, 340, 42, OK, 20);
  node(850, 270, 48, '#b6a4ff', 24); node(1010, 270, 42, '#b6a4ff', 0, [16, 13]);
  for (const [x, y, s] of [[120, 345, 'edge'], [250, 345, 'ingress'], [430, 425, 'web'], [640, 425, 'api'], [850, 359, 'postgres'], [1010, 351, 'replica']]) text(c, s, x, y, MONO(22), DIM, 'center');
  if (drill) { text(c, SAY[p], 52, 560, UI(620, 40), bad ? INK : OK); text(c, 'A drill on this page. The real one is at hetops.dev/lab', 52, 612, MONO(23), DIM); return; }
  const rows = lab?.incidents?.length ? lab.incidents.slice(0, 2) : lab?.failed ? [{ title: 'The lab is not answering right now', note: '' }] : [];
  rows.forEach((r, i) => { const y = 540 + i * 57; c.fillStyle = LINE; c.fillRect(52, y, 1096, 2); c.font = MONO(25); text(c, cut(c, r.title, 640), 52, y + 38, MONO(25), '#a9b8d0'); text(c, r.note, 1148, y + 38, MONO(25), r.open ? WARN : OK, 'right'); });
}

export function paintShipped(c, { shipped }) {
  top(c, 620, 'Shipped', '', OK); (shipped || []).slice(0, 5).forEach((s, i) => { const y = 142 + i * 176; if (i < 4) { c.fillStyle = '#26344d'; c.fillRect(46, y, 4, 176); } dot(c, 48, y - 2, 11, '#ff8f45'); text(c, s.when, 84, y + 6, MONO(23), DIM); c.letterSpacing = '-.8px'; c.font = UI(660, 42); text(c, cut(c, s.name, 500), 84, y + 54, UI(660, 42), INK); c.letterSpacing = '0px'; c.font = UI(500, 27); text(c, cut(c, s.what, 510), 84, y + 92, UI(500, 27), '#a9b8d0'); });
}
