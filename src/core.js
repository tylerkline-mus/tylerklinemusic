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
  PERFS = d.performances || [];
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
let works = [], shots = [], at = 0, PERFS = [];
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


// ---------- "Playing my music?" ----------
// One form, used on the homepage and (in a dialog) on every piece and score page. It sends to Formspree, as before,
// and lays each date out in the same order as the performance sheet, so adding it is a copy and paste.
const FORM_TO = 'https://formspree.io/f/mgolqyey';
function tally() {
  const ok = PERFS.filter(p => p.Composition && !/cancel/i.test(p.Composition) && when(p.Date) && when(p.Date).getFullYear() >= 1950);
  const lands = new Set(ok.map(p => (p.Country || '').trim()).filter(c => /[a-z]/i.test(c)));
  return ok.length ? { shows: ok.length, lands: lands.size } : null;
}
const tellGig = n => `<div class="tell-gig" data-gig="${n}">
  ${n > 1 ? `<p class="tell-sub">Date ${n} <button type="button" class="tell-x" data-drop aria-label="Remove date ${n}">Remove</button></p>` : ''}
  <label class="t-date"><span>Date</span><input type="date" name="date_${n}" required></label>
  <label class="t-venue"><span>Venue or event <i>optional</i></span><input name="venue_${n}" autocomplete="off"></label>
  <label class="t-city"><span>City</span><input name="city_${n}" required autocomplete="address-level2"></label>
  <label class="t-state"><span>State or province <i>optional</i></span><input name="state_${n}" autocomplete="address-level1"></label>
  <label class="t-country"><span>Country</span><input name="country_${n}" required autocomplete="country-name"></label>
</div>`;
const tellPiece = (n, value) => `<label class="t-piece"><span>${n > 1 ? `Piece ${n}` : 'Piece'}</span><input name="piece_${n}" list="tell-works" ${n === 1 ? 'required' : ''} value="${esc(value || '')}" autocomplete="off" placeholder="Start typing a title"></label>`;
function tellForm(piece, onList) {
  const t = tally();
  return `<form class="tell" novalidate>
    ${t ? `<p class="tell-count">Add yours to the ${t.shows.toLocaleString('en-US')} performances in ${t.lands} countries so far.${onList ? '' : ` <a href="${SITE}/performances" target="_top">See them all</a>`}</p>` : ''}
    <fieldset><legend>What you're playing</legend><div class="tell-pieces">${tellPiece(1, piece)}</div>
      <button type="button" class="tell-add" data-add="piece">+ Another piece</button></fieldset>
    <fieldset><legend>When and where</legend><div class="tell-gigs">${tellGig(1)}</div>
      <button type="button" class="tell-add" data-add="gig">+ Another date</button></fieldset>
    <fieldset><legend>Who</legend><div class="tell-who">
      <label class="t-wide"><span>Performers <i>as they should appear in the listing</i></span><input name="performers" autocomplete="off"></label>
      <label><span>Your name</span><input name="name" required autocomplete="name"></label>
      <label><span>Your email</span><input name="email" type="email" required autocomplete="email"></label></div></fieldset>
    <fieldset><legend>Program</legend>
      <p class="tell-why">I report performances for royalties using the printed program, so a copy really helps. A PDF or a photo is fine, and you can add one for each date. No program yet? Send this now and email it to me when you have it.</p>
      <div class="tell-files"><label class="t-file"><span>Program <i>PDF or image</i></span><input type="file" name="upload_1" accept=".pdf,image/*"></label></div>
      <button type="button" class="tell-add" data-add="file">+ Another program</button></fieldset>
    <details class="tell-more"><summary>Add details <i>optional</i></summary><div class="tell-who">
      <label class="t-check t-wide"><input type="checkbox" name="premiere" value="yes"><span>This is a premiere</span></label>
      <label class="t-wide"><span>Recording or livestream link</span><input name="recording" type="url" placeholder="https://"></label>
      <label class="t-wide"><span>Anything else</span><textarea name="note" rows="3"></textarea></label></div></details>
    <div class="tell-send"><button type="submit">Send</button><p class="tell-msg" role="status" aria-live="polite"></p></div>
  </form><datalist id="tell-works">${works.map(w => `<option value="${esc(w.Work)}">`).join('')}</datalist>`;
}
const tellDone = () => `<div class="tell-done" tabindex="-1"><h3>Thank you.</h3>
  <p>I'll add it to the <a href="${SITE}/performances" target="_top">performance list</a> soon, and I'd love to hear how it goes.</p>
  <p>Putting a program together? My <a href="${SITE}/epk" target="_top">press kit</a> has bios and headshots you're welcome to use.</p></div>`;

document.addEventListener('click', e => {
  const b = e.target.closest('.tell button[type=button]'); if (!b) return;
  const f = b.closest('form');
  if (b.dataset.add === 'piece') { const box = f.querySelector('.tell-pieces'); box.insertAdjacentHTML('beforeend', tellPiece(box.children.length + 1)); box.lastElementChild.querySelector('input').focus(); }
  else if (b.dataset.add === 'gig') { const box = f.querySelector('.tell-gigs'), n = box.children.length + 1; box.insertAdjacentHTML('beforeend', tellGig(n));
    const prev = box.children[n - 2], next = box.lastElementChild;   // a tour usually stays in one country
    next.querySelector('[name^=country]').value = prev.querySelector('[name^=country]').value; next.querySelector('input').focus(); }
  else if (b.dataset.add === 'file') { const box = f.querySelector('.tell-files'), n = box.children.length + 1;
    box.insertAdjacentHTML('beforeend', `<label class="t-file"><span>Program ${n} <i>PDF or image</i></span><input type="file" name="upload_${n}" accept=".pdf,image/*"></label>`); }
  else if ('drop' in b.dataset) { b.closest('.tell-gig').remove(); f.querySelectorAll('.tell-gig').forEach((g, i) => { if (i) g.querySelector('.tell-sub').firstChild.textContent = `Date ${i + 1} `; }); }
  size();
});
document.addEventListener('submit', async e => {
  const f = e.target.closest('form.tell'); if (!f) return;
  e.preventDefault();
  const msg = f.querySelector('.tell-msg'), go = f.querySelector('[type=submit]');
  f.querySelectorAll('[aria-invalid]').forEach(x => x.removeAttribute('aria-invalid'));
  const missing = [...f.querySelectorAll('[required]')].filter(x => !x.value.trim() || (x.type === 'email' && !/^\S+@\S+\.\S+$/.test(x.value)));
  if (missing.length) {
    missing.forEach(x => x.setAttribute('aria-invalid', 'true'));
    msg.textContent = 'Please fill in the piece, date, city and country, and your name and email.'; msg.className = 'tell-msg bad';
    missing[0].focus(); size(); return;
  }
  const v = n => (f.elements[n] ? f.elements[n].value.trim() : '');
  const pieces = [...f.querySelectorAll('[name^=piece_]')].map(x => x.value.trim()).filter(Boolean);
  const gigs = [...f.querySelectorAll('.tell-gig')].map(g => { const q = k => g.querySelector(`[name^=${k}_]`).value.trim(); return { date: q('date'), venue: q('venue'), city: q('city'), state: q('state'), country: q('country') }; });
  const us = d => { const [y, m, dd] = d.split('-'); return `${+m}/${+dd}/${y}`; };
  const title = pieces.join(' / ') + (f.elements.premiere.checked ? '*' : '');
  const data = new FormData();
  data.append('_subject', `Performance: ${pieces.join(', ')} (${gigs.map(g => g.city).join(', ')})`);
  data.append('email', v('email')); data.append('name', v('name'));
  data.append('pieces', pieces.join('\n'));
  data.append('performers', v('performers'));
  gigs.forEach((g, i) => data.append(`date ${i + 1}`, `${g.date} · ${[g.venue, g.city, g.state, g.country].filter(Boolean).join(', ')}`));
  if (f.elements.premiere.checked) data.append('premiere', 'yes');
  if (v('recording')) data.append('recording', v('recording'));
  if (v('note')) data.append('note', v('note'));
  [...f.querySelectorAll('[name^=upload_]')].forEach((x, i) => { if (x.files[0]) data.append(i ? `upload_${i + 1}` : 'upload', x.files[0]); });
  if (!f.querySelector('[name^=upload_]').files[0]) data.append('program', 'not attached (will send later)');
  // Same columns as the performance sheet: Date, Composition, Performers, Venue/Event, City, State, Country.
  data.append('for the sheet', gigs.map(g => [us(g.date), title, v('performers'), g.venue, g.city, g.state, g.country].join('\t')).join('\n'));
  data.append('sent from', location.pathname.includes('piece') ? 'piece page' : location.pathname.includes('tell') ? 'performances page' : 'homepage');
  go.disabled = true; go.textContent = 'Sending…'; msg.textContent = ''; msg.className = 'tell-msg';
  try {
    const r = await fetch(FORM_TO, { method: 'POST', headers: { Accept: 'application/json' }, body: data });
    if (!r.ok) throw new Error(r.status);
    const done = Object.assign(document.createElement('div'), { innerHTML: tellDone() }).firstElementChild;
    f.replaceWith(done); done.focus({ preventScroll: true }); size();
  } catch (err) {
    go.disabled = false; go.textContent = 'Send';
    msg.innerHTML = `That didn't go through. Please try again, or email me at <a href="mailto:${EMAIL}">${EMAIL}</a>.`; msg.className = 'tell-msg bad'; size();
  }
});
// On piece and score pages the form opens in a dialog, placed where the visitor is looking.
function tellOpen(w) {
  let d = $('tellBox');
  if (!d) { d = document.createElement('dialog'); d.id = 'tellBox'; d.className = 'tell-box'; d.setAttribute('aria-labelledby', 'tell-h'); document.body.append(d);
    d.addEventListener('click', e => { if (e.target === d || e.target.closest('[data-tell-close]')) d.close(); }); }
  d.innerHTML = `<div class="tell-head"><h2 id="tell-h">Performing <em>${esc(w.Work)}</em>?</h2><button type="button" data-tell-close>Close</button></div>
    <p class="tell-lede">Tell me about it, and I'll add it to the performance list and map.</p>${tellForm(w.Work)}`;
  if (VIEW && !VIEW.fills) d.style.cssText = `margin:0 auto;top:${VIEW.top + 12}px;bottom:auto;max-height:none`;
  d.showModal(); d.querySelector('[name=date_1]').focus();
}
document.addEventListener('click', e => { const b = e.target.closest('[data-tell]'); if (b) tellOpen(works.find(w => w.slug === b.dataset.tell)); });
