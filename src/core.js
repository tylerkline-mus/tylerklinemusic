const STORE_SHEET = '1BKBjoczBkt8uX2Xc___e_ZFErJyj1fyj_X7VioIz3aY';
const PERF_SHEET  = '1lX5NAn76JfdchYjejh6yAIC-jcZgy-tfy84IOs4vjDQ';
const SITE = 'https://www.tylerklinemusic.com';
// Recordings play in the page on the live site; elsewhere they open as links.
const CAN_EMBED = /github\.io$|tylerklinemusic\.com$|^localhost$|^127\./.test(location.hostname);
// Inside the Wix site, titles open each piece's Wix page; outside it, they open the piece preview.
const IN_SITE = window.parent !== window && /github\.io$/.test(location.hostname);
// Inside the site's own Wix element (kline-embed.js), every piece links to its page under /works.
const ON_SITE = IN_SITE && new URLSearchParams(location.search).has('site');
const $ = id => document.getElementById(id);
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => '&#' + c.charCodeAt(0) + ';');
const rich = s => esc(s).replace(/\*(.+?)\*/g, '<em>$1</em>');
const url = s => /^https?:\/\//.test(s || '') ? esc(s) : '';
const split = (s, by) => String(s || '').split(by).map(x => x.trim()).filter(Boolean);
const plain = s => String(s || '').toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '').replace(/[‘’]/g, "'");
const cap = s => s[0].toUpperCase() + s.slice(1);

// ---------- data ----------
async function sheet(id, tab) {
  const r = await fetch(`https://docs.google.com/spreadsheets/d/${id}/gviz/tq?tqx=out:json&headers=1&sheet=${encodeURIComponent(tab)}`);
  const t = await r.text();
  const { table } = JSON.parse(t.match(/setResponse\(([\s\S]*)\)/)[1]);
  const cols = table.cols.map(c => c.label);
  if (!cols.some(Boolean)) throw new Error('No columns in ' + tab);
  return table.rows.map(row => Object.fromEntries(cols.map((c, i) => {
    const cell = row.c[i], v = cell ? cell.v : null;
    return [c, v == null ? '' : typeof v === 'boolean' ? (v ? 'TRUE' : 'FALSE') : String(v).trim()];
  })));
}
async function load() {
  try {
    const [w, e, p] = await Promise.all([sheet(STORE_SHEET, 'Works'), sheet(STORE_SHEET, 'Sheet1'), sheet(PERF_SHEET, 'Sheet1')]);
    if (!w.length || !('Work' in w[0])) throw new Error('Works tab not found');
    return { works: w, editions: e, performances: p };
  } catch (err) {
    return (await fetch('catalog-snapshot.json')).json();   // saved copy, if Google can't be reached
  }
}
function when(s) {
  let m = String(s).match(/Date\((\d+),(\d+),(\d+)/);
  if (m) return new Date(+m[1], +m[2], +m[3]);
  m = String(s).match(/^(\d+)\/(\d+)\/(\d{4})/);
  return m ? new Date(+m[3], m[1] - 1, +m[2]) : null;
}
function slugify(s) { return plain(s).replace(/['"]/g, '').replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, ''); }
function prepare(d) {
  const list = d.works.filter(w => w.Work && w.Show === 'TRUE').map(w => {
    // "string quartet (2026)" or "violin + viola (in progress)"
    const also = split(w.OtherVersions, ';').map(x => {
      const m = x.match(/^(.*?)\s*\((\d{4}|in progress)\)$/i);
      return m ? { name: m[1], note: m[2].toLowerCase() } : { name: x, note: '' };
    });
    const first = w.OriginalYear && w.OriginalYear !== w.Year ? w.OriginalYear : '';
    return { ...w, also, first, slug: slugify(w.Work), inst: split(w.Instruments, ','), shows: [], count: 0,
      year: w.Status === 'In Progress' ? 'In progress' : (w.Year.match(/\d{4}/) || ['Undated'])[0],
      scores: d.editions.filter(e => e.Work === w.Work && e.WixSlug && e.Instruments),
      papers: d.editions.filter(e => e.Work === w.Work && e.PreviewImages),   // sample pages can show before a score is for sale
      hay: plain([w.Work, w.Instrumentation, w.Instruments, w.OtherVersions, w.Year, first, w.EnsembleType, w.ShortText].join(' ')) };
  });
  const keys = list.flatMap(w => split(w.PerformanceMatch, '|').map(k => [plain(k), w])).sort((a, b) => b[0].length - a[0].length);
  const today = new Date(); today.setHours(0, 0, 0, 0);
  for (const p of d.performances) {
    const name = plain(p.Composition), date = when(p.Date);
    if (!name || /cancel/.test(name) || !date) continue;
    const hit = keys.find(([k]) => name.includes(k));
    if (!hit) continue;
    hit[1].shows.push({ ...p, date, upcoming: date >= today });
    if (date < today) hit[1].count++;
  }
  return list;
}

// ---------- drawing ----------
function embed(u) {
  const y = u.match(/(?:youtu\.be\/|[?&]v=)([\w-]{11})/), t = u.match(/[?&]t=(\d+)/);
  if (y) return `<iframe class="yt" src="https://www.youtube.com/embed/${y[1]}?autoplay=1${t ? '&start=' + t[1] : ''}" allow="autoplay; encrypted-media; fullscreen" allowfullscreen title="Recording"></iframe>`;
  return `<iframe height="130" src="https://w.soundcloud.com/player/?url=${encodeURIComponent(u)}&color=%236B8A9A&auto_play=true&show_comments=false&hide_related=true" allow="autoplay" title="Recording"></iframe>`;
}

const EMAIL = ['tylerklinemusic', 'gmail.com'].join('@');
const params = new URLSearchParams(location.search), BELOW = params.get('parts') === 'below';
let works = [], shots = [], at = 0;
const md = s => esc(String(s || '').replace(/​/g, ''))
  .replace(/\*\*\*(.+?)\*\*\*/gs, '<strong><em>$1</em></strong>').replace(/\*\*(.+?)\*\*/gs, '<strong>$1</strong>').replace(/\*(.+?)\*/gs, '<em>$1</em>').replace(/__(.+?)__/gs, '$1')
  .split(/\n\s*\n/).map(p => p.trim()).filter(Boolean).map(p => `<p>${p.replace(/\n/g, '<br>')}</p>`).join('');
// Score images have small web copies; the full PNG is the fallback.
const web = u => { const m = u.match(/assets\/(covers|previews)\/(.+?)\.png/); return m ? `assets/web/${m[1]}/${m[2]}.webp` : u.replace(/^https:\/\/tylerkline-mus\.github\.io\/tylerklinemusic\//, ''); };
const top = h => `href="${h}"${IN_SITE && /^http/.test(h) ? ' target="_top"' : ''}`;
const pageOf = w => ON_SITE ? `${SITE}/works/${w.slug}` : IN_SITE && url(w.PageURL) || 'piece.html#' + w.slug;
const day = d => d.toLocaleDateString('en-US', { year: 'numeric', month: 'short', day: 'numeric' });
const list = a => a.length < 2 ? a.join('') : a.slice(0, -1).join(', ') + ' and ' + a.at(-1);
const money = p => { const n = parseFloat(String(p).replace(/[^\d.]/g, '')); return !n ? '' : '$' + (n % 1 ? n.toFixed(2) : n); };

// Every version: store items first, then anything listed in the Works tab that isn't for sale here.
function versions(w) {
  const bare = s => plain(s).replace(/\(.*?\)/g, '');
  const same = (a, b) => bare(a).split(/[^a-z]+/).filter(Boolean).sort().join() === bare(b).split(/[^a-z]+/).filter(Boolean).sort().join();
  const out = [], rest = [...w.scores];
  const take = name => { const i = rest.findIndex(s => same(s.Instrumentation, name)); return i < 0 ? null : rest.splice(i, 1)[0]; };
  const extra = w.also.map(v => ({ name: v.name, note: v.note, item: take(v.name) }));
  const main = { name: w.Instrumentation, note: w.Status === 'In Progress' ? 'in progress' : '', year: w.first || w.Year, item: take(w.Instrumentation) || rest.shift() || null, outside: url(w.OutsideScoreURL) };
  // A piece sold in many sizes (Orchard) lists every edition by its own title, smallest price first.
  if (rest.length > 3) return w.scores.map(s => ({ name: s.Title, note: '', item: s })).sort((a, b) => a.item.Price - b.item.Price);
  out.push(main, ...extra, ...rest.map(s => ({ name: s.Title, note: '', item: s })));
  return out;
}
function buy(v, w) {
  const s = v.item, year = /^\d{4}$/.test(v.note) ? v.note : v.year || (s && s.Year) || '';
  const bits = [year, s && s.Difficulty, s && s.Pages && s.Pages + ' pages'].filter(Boolean).map(esc).join(' &nbsp;·&nbsp; ');
  let act;
  if (v.note === 'in progress') act = '<p>In progress</p>';
  else if (s) {
    const what = String(s.FileDescription || '').split('·')[0].trim();
    act = (what ? `<p>${esc(what)}</p>` : '') + cartButton(s, 'cart', `Add to cart &nbsp;${money(s.Price)}`);
  } else if (v.outside) act = `<a class="line" href="${v.outside}" target="_blank" rel="noopener">Buy from the publisher</a>`;
  else act = `<a class="line" href="mailto:${EMAIL}?subject=${encodeURIComponent('Score inquiry: ' + w.Work + ' (' + v.name + ')')}">Write to me for this score</a>`;
  return `<section class="ver"><h3>${esc(v.name[0].toUpperCase() + v.name.slice(1))}</h3>${bits ? `<p>${bits}</p>` : ''}${act}</section>`;
}

// One button per score. In the Wix site it adds to the cart without leaving the page; elsewhere it opens the product page.
function cartButton(s, cls, label) {
  return IN_SITE ? `<button class="${cls}" data-id="${esc(s.WixProductID)}" data-slug="${esc(s.WixSlug)}">${label}</button>`
    : `<a class="${cls}" href="${SITE}/product-page/${encodeURIComponent(s.WixSlug)}" target="_blank" rel="noopener">${label}</a>`;
}
// The Wix page answers "cartReceived". If nothing answers, open the product page so the sale isn't lost.
function addToCart(b) {
  const was = b.innerHTML; b.textContent = 'Adding…'; b.disabled = true;
  const done = t => { clearTimeout(timer); removeEventListener('message', heard); b.textContent = t; setTimeout(() => { b.innerHTML = was; b.disabled = false; }, 2200); };
  const open = () => { done('Opening…'); window.open(`${SITE}/product-page/${encodeURIComponent(b.dataset.slug)}`, '_top'); };
  let timer = setTimeout(open, 2500);
  const heard = e => {
    const t = e.source === window.parent && e.data && e.data.type;
    if (t === 'cartReceived') done('Added');
    else if (t === 'cartWorking') { clearTimeout(timer); timer = setTimeout(open, 12000); }
    else if (t === 'cartFailed') open();
  };
  addEventListener('message', heard);
  window.parent.postMessage({ type: 'addToCart', productId: b.dataset.id, slug: b.dataset.slug }, '*');
}

// ---------- recordings ----------
// ScoreVideo (a score-follower video) can be set on a product row, or on the Works tab for pieces with no product.
// It is the perusal score, so it always comes first.
const same = u => (u.match(/(?:youtu\.be\/|[?&]v=)([\w-]{11})/) || [0, u.split('?')[0]])[1];
function recordings(w, item) {
  const out = [], add = (u, score, label) => { if (url(u) && !out.some(r => same(r.u) === same(u))) out.push({ u, score, label }); };
  const films = (item ? [item] : w.scores).filter(s => url(s.ScoreVideo));
  films.forEach(s => add(s.ScoreVideo, true, films.length > 1 ? 'Perusal score: ' + s.Instrumentation : 'Perusal score'));
  if (!item || w.scores.length === 1) add(w.ScoreVideo, true, 'Perusal score');
  const n = out.length;
  // ListenURL can hold several recordings, separated by commas; the first one is the one the lists and homepage play.
  [...split(w.ListenURL, ','), ...w.scores.flatMap(s => split(s.AdditionalMedia, ','))].forEach(u => add(u, false, ''));
  const plays = out.slice(n);
  plays.forEach((r, i) => r.label = plays.length > 1 ? 'Recording ' + (i + 1) : 'Recording');
  return out;
}

// ---------- score pages ----------
const pic = u => (window.PRE || {})[web(u)] || web(u);
const pagesFor = w => pagesOf(w.scores.length ? w.scores : w.papers);
const pagesOf = list => [...new Set((list.length > 4 ? list.slice(0, 1) : list).flatMap(s => split(s.PreviewImages, ',')).filter(url))];
// Any score image that has no small copy falls back to the original.
document.addEventListener('error', e => { const i = e.target; if (i.dataset && i.dataset.full && i.src !== i.dataset.full) i.src = i.dataset.full; }, true);
// In the Wix page this frame is as tall as its content, so the enlarged page has to be placed where the visitor is.
let VIEW = null;
addEventListener('message', e => { if (e.source === window.parent && e.data && e.data.type === 'view') { VIEW = e.data; if ($('box').open) seat(); } });
function seat() {
  if (!VIEW) return;
  $('box').style.cssText = `margin:0 auto;top:${VIEW.top + 6}px;bottom:auto;max-height:none`;
  $('big').style.maxHeight = Math.max(180, VIEW.height - 70) + 'px';
}
function show(i) {
  at = (i + shots.length) % shots.length;
  $('big').dataset.full = shots[at]; $('big').src = pic(shots[at]); $('num').textContent = `${at + 1} of ${shots.length}`;
  seat();
  if (!$('box').open) $('box').showModal();
}
$('box').addEventListener('click', e => {
  const b = e.target.closest('button');
  if (e.target === $('box') || (b && 'close' in b.dataset)) $('box').close();
  else if (b) show(at + +b.dataset.step);
});
addEventListener('keydown', e => { if ($('box').open && /^Arrow(Left|Right)$/.test(e.key)) show(at + (e.key === 'ArrowRight' ? 1 : -1)); });

// On phones, the two lists (works and store) are as tall as their content and the visitor scrolls the site's own page,
// so there's only ever one scroll. The Wix element says so with flow: true. Everywhere else the list scrolls in its own box.
let FLOW = false;
const flowing = [];                                                          // what to do when that changes
const spot = () => FLOW ? VIEW.top : $('list').scrollTop;                     // how far down the list the visitor is
const goTo = (y, now) => {
  if (FLOW) { size(); window.parent.postMessage({ type: 'goto', top: y, now: !!now }, '*'); }
  else $('list').scrollTo(now ? { top: y, behavior: 'instant' } : { top: y });
};
const yOf = el => FLOW ? el.getBoundingClientRect().top : el.offsetTop;
if (document.querySelector('.app')) addEventListener('message', e => {
  if (e.source !== window.parent || !e.data || e.data.type !== 'view') return;
  const on = !!e.data.flow; if (on === FLOW) return;
  FLOW = on; document.documentElement.classList.toggle('flow', on); flowing.forEach(f => f()); size();
});
// The player. On phones it opens under the piece that was pressed; everywhere else it stays in view beside the list.
function seatDock(card) {
  const d = $('dock'); if (FLOW && card) card.after(d); else if (d.parentElement !== document.querySelector('.app')) document.querySelector('.app').append(d);
}

// Tells the Wix page how tall the content is, whenever that changes.
const size = () => { if (window.parent !== window) window.parent.postMessage({ type: 'resize', height: Math.ceil(document.body.getBoundingClientRect().height) }, '*'); };
new ResizeObserver(size).observe(document.body);
// If the frame still isn't the height of its content a moment later, ask again. (The works list scrolls inside its own box, so it is left out.)
if (window.parent !== window && !document.querySelector('.app')) {
  let fills = false;
  setInterval(() => { if (!fills && Math.abs(innerHeight - document.body.getBoundingClientRect().height) > 1) size(); }, 700);
  // Once the Wix element is answering, the frame never needs a scroll bar of its own, except on a score page that fills the window.
  addEventListener('message', e => {
    if (e.source !== window.parent || !e.data) return;
    if (e.data.type === 'view') {
      fills = !!e.data.fills;
      document.documentElement.style.overflow = fills ? 'auto' : 'hidden';
      document.documentElement.classList.toggle('fills', fills);
      hold();
    } else if (e.data.type === 'wheel' && fills && !$('box').open) scrollBy(0, +e.data.by || 0);   // the pointer is over the site's menu
  });
  // On a score page, the price and cart button stay put while the notes scroll. If that column is taller than the window,
  // it slides up just enough to show its end, but never so far that the cart button leaves.
  const hold = () => {
    const side = document.querySelector('.score .buy'), cart = side && side.querySelector('.cart');
    if (!side) return;
    const least = cart ? 12 - (cart.getBoundingClientRect().top - side.getBoundingClientRect().top) : 12;
    side.style.setProperty('--hold', Math.round(Math.min(12, Math.max(least, innerHeight - side.offsetHeight - 16))) + 'px');
  };
  new ResizeObserver(hold).observe(document.body);
}

// ---------- how the lists are grouped ----------
const FAMILIES = [
  ['Woodwinds', ['flute','oboe','clarinet','bassoon','saxophone']],
  ['Brass', ['French horn','trumpet','trombone','euphonium','tuba']],
  ['Strings', ['violin','viola','cello','double bass']],
  ['Keyboard, harp, percussion', ['piano','harp','percussion']],
  ['More', ['voice','electronics','orchestra']]
];
const SIZES = [['solo','Solo'],['duo','Duos'],['small chamber','Small chamber'],['large chamber','Large chamber'],['orchestral','Orchestra']];

// ---------- who can play it ----------
const WORDS = { percussion: /percussion|marimba|vibraphone|xylophone|timpani|drum/, flute: /flute|piccolo/, 'French horn': /horn/, 'double bass': /double bass|contrabass(?!oon)/, electronics: /electronic|media/, voice: /voice|soprano|mezzo|tenor(?! (trom|sax))|baritone|choir/ };
const says = (text, i) => (WORDS[i] || new RegExp(plain(i))).test(text);
const GROUPS = { duo: 2, trio: 3, quartet: 4, quintet: 5, sextet: 6, septet: 7, octet: 8 };
// Everyone picked needs a chair of their own.
function seats(s, want) {
  if (!want.length) return true;
  if (!s.chairs.length) return want.every(i => s.inst.includes(i));
  const go = (k, used) => k === want.length || s.chairs.some((c, j) => !used.includes(j) && c.includes(want[k]) && go(k + 1, [...used, j]));
  return go(0, []);
}
const only = (s, want) => s.chairs.length ? s.chairs.every(c => c.some(i => want.includes(i))) : s.inst.every(i => want.includes(i));
