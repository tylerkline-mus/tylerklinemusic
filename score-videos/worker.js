// Private storage for score videos. Nothing in here is public.
// Needs two things in Settings: an R2 binding named SCORES and a secret named LIBRARY_PASSWORD.
const CORS = {
  'Access-Control-Allow-Origin': '*',
  'Access-Control-Allow-Methods': 'GET, PUT, POST, DELETE, OPTIONS',
  'Access-Control-Allow-Headers': 'Authorization, Content-Type, Range',
  'Access-Control-Expose-Headers': 'Content-Length, Content-Range',
  'Access-Control-Max-Age': '86400',
};
const TYPES = { json: 'application/json', pdf: 'application/pdf', png: 'image/png', mp3: 'audio/mpeg', mp4: 'video/mp4', wav: 'audio/wav', flac: 'audio/flac' };
const ID = /^[a-z0-9][a-z0-9-]{0,59}$/;
const AUDIO = 'wav|flac|aiff|aif|mp3|m4a';
// Who may write what. "Claude" is anyone holding the private link.
const YOURS = new RegExp(`^(piece\\.json|marks\\.json|in/(score\\.pdf|xml-\\d{2}\\.(musicxml|xml|mxl)|recording\\.(${AUDIO})))$`);
const CLAUDES = /^(status\.json|in\/recording\.flac|work\/(project\.json|audio\.mp3|(sys|front)\/\d{1,3}\.png)|out\/(video\.mp4|thumbnail\.png|reel-\d{1,2}\.mp4))$/;
const REEL = /^out\/reel-(\d{1,2})\.mp4$/;
const FILMS = /^out\/(video|reel-\d{1,2})\.mp4$/;
const BIG = new RegExp(`^(in/recording\\.(${AUDIO})|out/video\\.mp4)$`);
const HOURS = 12; // how long a link to a picture, the sound or a video works

const enc = (t) => new TextEncoder().encode(t);
const hex = (b) => [...new Uint8Array(b)].map((x) => x.toString(16).padStart(2, '0')).join('');
const say = (status, text) => new Response(text, { status, headers: { ...CORS, 'Content-Type': 'text/plain; charset=utf-8', 'Cache-Control': 'no-store' } });
const json = (v) => new Response(JSON.stringify(v), { headers: { ...CORS, 'Content-Type': 'application/json', 'Cache-Control': 'no-store' } });
const same = async (a, b) => { const [x, y] = await Promise.all([a, b].map((t) => crypto.subtle.digest('SHA-256', enc(t)))); return crypto.subtle.timingSafeEqual(x, y); };
async function sign(env, text) {
  const key = await crypto.subtle.importKey('raw', enc('files:' + env.LIBRARY_PASSWORD), { name: 'HMAC', hash: 'SHA-256' }, false, ['sign']);
  return hex(await crypto.subtle.sign('HMAC', key, enc(text))).slice(0, 40);
}
async function everything(env, prefix) {
  const all = []; let cursor;
  do { const r = await env.SCORES.list({ prefix, cursor }); all.push(...r.objects); cursor = r.truncated ? r.cursor : null; } while (cursor);
  return all;
}
async function read(env, key) { const f = await env.SCORES.get(key); try { return f ? await f.json() : null; } catch { return null; } }
async function send(env, request, key, name) {
  const ranged = request.headers.has('Range');
  const f = await env.SCORES.get(key, ranged ? { range: request.headers } : undefined);
  if (!f) return say(404, 'Not found');
  const h = new Headers({ ...CORS, 'Content-Type': TYPES[key.split('.').pop()] || 'application/octet-stream', 'X-Content-Type-Options': 'nosniff', 'Cache-Control': 'private, no-store', 'Accept-Ranges': 'bytes' });
  if (name) h.set('Content-Disposition', `attachment; filename="${name.replace(/[^\w .()-]/g, '')}"; filename*=UTF-8''${encodeURIComponent(name)}`);
  let status = 200, length = f.size;
  if (ranged && f.range) {
    const start = f.range.offset ?? (f.range.suffix != null ? f.size - f.range.suffix : 0);
    length = f.range.suffix ?? f.range.length ?? f.size - start; status = 206;
    h.set('Content-Range', `bytes ${start}-${start + length - 1}/${f.size}`);
  }
  h.set('Content-Length', length);
  return new Response(f.body, { status, headers: h });
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url), method = request.method;
    if (method === 'OPTIONS') return new Response(null, { status: 204, headers: CORS });
    const missing = [];
    if (!env.SCORES || !env.SCORES.get) missing.push('the R2 binding named SCORES');
    if (!env.LIBRARY_PASSWORD) missing.push('the secret named LIBRARY_PASSWORD');
    if (missing.length) return say(500, 'Almost there. Still missing: ' + missing.join(' and ') + '.');
    let path = decodeURIComponent(url.pathname);
    if (path === '/') return say(200, 'Ready. Score video storage is connected. Version 3, reels kept apart.');

    try {
      // Short-lived links, so the page can show pictures and play sound: /f/<signature>/<expires>/<file>?name=
      let m = path.match(/^\/f\/([0-9a-f]{40})\/(\d{10})\/(pieces\/.+)$/);
      if (m && method === 'GET') {
        const name = url.searchParams.get('name') || '';
        if (Number(m[2]) < Date.now() / 1000 || !(await same(m[1], await sign(env, m[2] + '|' + m[3] + '|' + name)))) return say(403, 'This link has run out. Reload the page.');
        return send(env, request, m[3], name);
      }

      // Who is asking?
      let you = false;
      const link = path.match(/^\/c\/([0-9a-f]{48})(\/api\/.+)$/);
      if (link) {
        const access = await read(env, 'access.json');
        if (!access || !access.hash || !(await same(access.hash, hex(await crypto.subtle.digest('SHA-256', enc(link[1])))))) return say(401, 'This link is switched off');
        path = link[2];
      } else {
        const given = (request.headers.get('Authorization') || '').replace(/^Bearer /, '');
        if (!given || !(await same(given, encodeURIComponent(env.LIBRARY_PASSWORD)))) return say(401, 'Wrong password');
        you = true;
      }

      if (path === '/api/pieces' && method === 'GET') {
        const files = await everything(env, 'pieces/'), by = new Map();
        for (const f of files) { const [, id, ...r] = f.key.split('/'); if (!by.has(id)) by.set(id, { id, bytes: 0, files: {} }); const p = by.get(id), k = r.join('/'); p.bytes += f.size; if (!k.startsWith('work/sys') && !k.startsWith('work/front')) p.files[k] = f.size; }
        await Promise.all([...by.values()].map(async (p) => { [p.piece, p.status, p.marks] = await Promise.all(['piece', 'status', 'marks'].map((n) => (p.files[n + '.json'] ? read(env, `pieces/${p.id}/${n}.json`) : null))); }));
        return json({ pieces: [...by.values()], bytes: files.reduce((a, f) => a + f.size, 0) });
      }

      // Switching Claude's link on and off. Only with the password.
      if (path === '/api/access') {
        if (!you) return say(403, 'Not allowed');
        if (method === 'GET') { const a = await read(env, 'access.json'); return json({ on: !!(a && a.hash), made: a && a.made }); }
        if (method === 'DELETE') { await env.SCORES.delete('access.json'); return say(200, 'Off'); }
        if (method === 'POST') {
          const token = hex(crypto.getRandomValues(new Uint8Array(24)));
          await env.SCORES.put('access.json', JSON.stringify({ hash: hex(await crypto.subtle.digest('SHA-256', enc(token))), made: Date.now() }));
          return json({ link: `${url.origin}/c/${token}` });
        }
      }

      m = path.match(/^\/api\/(file|big|links|clear)\/([^/]+)(?:\/(.+))?$/);
      if (!m || !ID.test(m[2])) return say(404, 'Not found');
      const [, what, id, file = ''] = m, base = `pieces/${id}/`, key = base + file;
      const writable = (you ? YOURS : CLAUDES).test(file);

      if (what === 'file') {
        if (method === 'GET') return YOURS.test(file) || CLAUDES.test(file) ? send(env, request, key) : say(404, 'Not found');
        if (method === 'PUT') {
          if (!writable) return say(403, 'Not allowed');
          if (!Number(request.headers.get('Content-Length'))) return say(411, 'That file is empty');
          await env.SCORES.put(key, request.body);
          return say(200, 'Saved');
        }
        if (method === 'DELETE') {
          // Claude may only remove a recording once a lossless copy has taken its place.
          const swapped = !you && /^in\/recording\.(wav|aiff?)$/.test(file) && (await env.SCORES.head(base + 'in/recording.flac'));
          const oldReel = REEL.test(file); // Claude replaces reels; Tyler deletes the ones he has posted
          if (!(you && YOURS.test(file)) && !swapped && !oldReel) return say(403, 'Not allowed');
          await env.SCORES.delete(key);
          return say(200, 'Deleted');
        }
      }

      // Large files arrive in pieces: start, each part, finish.
      if (what === 'big') {
        if (!writable) return say(403, 'Not allowed');
        const up = url.searchParams.get('id');
        if (method === 'POST' && !up) return json({ id: (await env.SCORES.createMultipartUpload(key)).uploadId });
        const upload = env.SCORES.resumeMultipartUpload(key, up);
        if (method === 'PUT') { const part = await upload.uploadPart(Number(url.searchParams.get('part')), request.body); return json(part); }
        if (method === 'POST') { await upload.complete(await request.json()); return say(200, 'Saved'); }
        if (method === 'DELETE') { await upload.abort(); return say(200, 'Stopped'); }
      }

      if (what === 'links' && method === 'GET') {
        const until = String(Math.floor(Date.now() / 1000) + HOURS * 3600), title = url.searchParams.get('title') || id, out = {};
        await Promise.all((await everything(env, base)).map(async ({ key: k }) => {
          const short = k.slice(base.length); if (!/^(work|out)\//.test(short)) return;
          const link = async (name) => `${url.origin}/f/${await sign(env, until + '|' + k + '|' + name)}/${until}/${k}${name ? '?name=' + encodeURIComponent(name) : ''}`;
          out[short] = await link('');
          if (short === 'out/video.mp4') out.saveVideo = await link(`${title} - score video.mp4`);
          const reel = short.match(REEL);
          if (reel) out['save-reel-' + reel[1]] = await link(`${title} - reel ${reel[1]}.mp4`);
          if (short === 'out/thumbnail.png') out.saveThumbnail = await link(`${title} - YouTube thumbnail.png`);
        }));
        return json(out);
      }

      // Clearing: "video" removes only the finished video (the reels stay in the reel library), so the piece can be updated later. "big" removes the recording too. "all" removes the piece.
      if (what === 'clear' && method === 'POST') {
        if (!you) return say(403, 'Not allowed');
        const keys = (await everything(env, base)).map((f) => f.key).filter((k) => file === 'all' || (file === 'video' && k.slice(base.length) === 'out/video.mp4') || (file === 'big' && (BIG.test(k.slice(base.length)) || FILMS.test(k.slice(base.length)))));
        for (let i = 0; i < keys.length; i += 1000) await env.SCORES.delete(keys.slice(i, i + 1000));
        return json({ removed: keys.length });
      }
      return say(404, 'Not found');
    } catch (error) {
      return say(500, 'Something went wrong: ' + error.message);
    }
  },
};
