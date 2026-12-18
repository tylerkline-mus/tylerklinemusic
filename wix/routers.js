import { ok, notFound, redirect, WixRouterSitemapEntry } from 'wix-router';
import { fetch } from 'wix-fetch';

// Builds one page per piece, at /works/<piece>, straight from the Google Sheet.
// Nothing here needs editing when you add or change a piece in the sheet.
const SHEET = '1BKBjoczBkt8uX2Xc___e_ZFErJyj1fyj_X7VioIz3aY';
const BACKUP = 'https://tylerkline-mus.github.io/tylerklinemusic/catalog-snapshot.json';
const PAGE = 'works-page';
const FILES = 'https://tylerkline-mus.github.io/tylerklinemusic/';
const KEEP = 5 * 60 * 1000; // re-read the sheet at most every five minutes
let saved = null, savedAt = 0;

export async function works_Router(request) {
  const slug = (request.path && request.path[0]) || '';
  if (!slug) return redirect('/compositions', '302');
  const piece = (await getPieces()).find(p => p.slug === slug.toLowerCase());
  if (!piece) return notFound();
  const metaTags = [
    { property: 'og:title', content: piece.title },
    { property: 'og:description', content: piece.description }
  ];
  metaTags.push({ property: 'og:image', content: piece.image });
  metaTags.push({ name: 'twitter:card', content: 'summary_large_image' });
  return ok(PAGE, piece, {
    title: `${piece.title} | Tyler Kline`,
    description: piece.description,
    noIndex: false,
    metaTags,
    structuredData: [composition(piece)]
  });
}

export async function works_SiteMap(sitemapRequest) {
  return (await getPieces()).map(p => {
    const entry = new WixRouterSitemapEntry(p.slug);
    entry.pageName = PAGE;
    entry.url = `/works/${p.slug}`;
    entry.title = p.title;
    return entry;
  });
}

async function getPieces() {
  if (saved && Date.now() - savedAt < KEEP) return saved;
  try {
    const [works, editions] = await Promise.all([readTab('Works'), readTab('Sheet1')]);
    if (!works.length || !('Work' in works[0])) throw new Error('Works tab not found');
    saved = makePieces(works, editions);
  } catch (error) {
    console.error('Could not read the sheet', error);
    if (!saved) {
      const copy = await (await fetch(BACKUP, { method: 'get' })).json();
      saved = makePieces(copy.works, copy.editions);
    }
  }
  savedAt = Date.now();
  return saved;
}

async function readTab(tab) {
  const address = `https://docs.google.com/spreadsheets/d/${SHEET}/gviz/tq?tqx=out:json&headers=1&sheet=${encodeURIComponent(tab)}`;
  const text = await (await fetch(address, { method: 'get' })).text();
  const table = JSON.parse(text.slice(text.indexOf('{'), text.lastIndexOf('}') + 1)).table;
  return table.rows.map(row => {
    const item = {};
    table.cols.forEach((col, i) => {
      const value = row.c[i] ? row.c[i].v : null;
      item[col.label] = value === null || value === undefined ? ''
        : typeof value === 'boolean' ? (value ? 'TRUE' : 'FALSE') : String(value).trim();
    });
    return item;
  });
}

function makePieces(works, editions) {
  return works.filter(w => w.Work && w.Show === 'TRUE').map(w => {
    const scores = editions.filter(e => e.Work === w.Work);
    const noted = scores.find(e => e.WixSlug && e.ProgramNotes) || scores.find(e => e.ProgramNotes);
    const year = w.Year + (w.OriginalYear && w.OriginalYear !== w.Year ? `, first written in ${w.OriginalYear}` : '');
    const facts = [w.Instrumentation, (w.Duration || '').replace('~', 'about '), year].filter(Boolean).join(' · ');
    const forSale = scores.some(e => e.WixSlug);
    return {
      slug: slugify(w.Work),
      title: w.Work,
      facts,
      text: (w.ShortText || '').replace(/\*/g, ''),
      notes: noted ? '<h2 class="font_2">Program notes</h2>' + toHtml(noted.ProgramNotes) : '',
      image: picture(w, scores),
      year: w.Year,
      instrumentation: w.Instrumentation,
      description: describe(w, forSale)
    };
  });
}

// The search description: what the piece is, then as much of its short text as fits
// (Google shows about 155 characters). Pieces with no short text keep the old wording.
function describe(work, forSale) {
  const lead = `${work.Work}${work.Instrumentation ? ', for ' + work.Instrumentation : ''}`
    + `${work.Year ? ` (${work.Year})` : ''}, by composer Tyler Kline.`;
  const text = (work.ShortText || '').replace(/\*/g, '').replace(/\s+/g, ' ').trim();
  if (!text) {
    return lead + ' ' + (forSale ? 'Listen, look inside the score, and buy the sheet music.' : 'Recordings, program notes, and performances.');
  }
  return clip(`${lead} ${text}`, 160);
}

function clip(s, max) {
  if (s.length <= max) return s;
  const cut = s.slice(0, max - 1);
  return cut.slice(0, cut.lastIndexOf(' ')).replace(/[\s,;:.\u2014-]+$/, '') + '\u2026';
}

// Tells search engines this page is a piece of music by you (schema.org MusicComposition).
function composition(piece) {
  const data = {
    '@context': 'https://schema.org',
    '@type': 'MusicComposition',
    name: piece.title,
    url: `https://www.tylerklinemusic.com/works/${piece.slug}`,
    composer: { '@type': 'Person', name: 'Tyler Kline', url: 'https://www.tylerklinemusic.com' },
    genre: 'Contemporary classical',
    description: [piece.instrumentation && 'For ' + piece.instrumentation, piece.text].filter(Boolean).join('. ') || piece.description,
    image: piece.image
  };
  if (piece.year) data.dateCreated = String(piece.year).slice(0, 4);
  return data;
}

// The picture that shows when a page is shared: the piece's photo, else a cover,
// else its first sample page, else your portrait.
function picture(work, scores) {
  const cover = scores.map(e => e.CoverImage).find(Boolean);
  const sample = scores.map(e => (e.PreviewImages || '').split(',')[0].trim()).find(Boolean);
  const pick = work.Photo || cover || sample || 'assets/home/tyler-kline.webp';
  return /^https:/.test(pick) ? pick : FILES + pick;
}

// Must match the web addresses used by the pieces on GitHub.
function slugify(s) {
  return String(s).toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '')
    .replace(/['"‘’]/g, '').replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');
}

function toHtml(s) {
  return String(s).replace(/​/g, '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
    .replace(/\*\*\*([\s\S]+?)\*\*\*/g, '<strong><em>$1</em></strong>')
    .replace(/\*\*([\s\S]+?)\*\*/g, '<strong>$1</strong>')
    .replace(/\*([\s\S]+?)\*/g, '<em>$1</em>')
    .replace(/__([\s\S]+?)__/g, '$1')
    .split(/\n\s*\n/).map(p => p.trim()).filter(Boolean)
    .map(p => `<p class="font_8">${p.replace(/\n/g, '<br>')}</p><p class="font_8">&nbsp;</p>`).join('');
}
