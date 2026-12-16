// Photo storage for tylerklinemusic.com
// Needs two things in Settings: an R2 binding named PHOTOS and a secret named LIBRARY_PASSWORD.
const CORS = {
  'Access-Control-Allow-Origin': '*',
  'Access-Control-Allow-Methods': 'GET, PUT, DELETE, OPTIONS',
  'Access-Control-Allow-Headers': 'Authorization, Content-Type, X-Version',
  'Access-Control-Expose-Headers': 'X-Version',
  'Access-Control-Max-Age': '86400',
};
const PHOTO = /^\/(?:library\/)?p\/([a-z0-9]{6,40}-[lms]\.(?:webp|jpg))$/;
const LIMIT = 12 * 1024 * 1024; // largest single file accepted

const say = (status, text, more = {}) =>
  new Response(text, { status, headers: { ...CORS, 'Content-Type': 'text/plain; charset=utf-8', 'Cache-Control': 'no-store', ...more } });

async function allowed(request, env) {
  const given = (request.headers.get('Authorization') || '').replace(/^Bearer /, '');
  const hash = (t) => crypto.subtle.digest('SHA-256', new TextEncoder().encode(t));
  const [a, b] = await Promise.all([hash(given), hash(encodeURIComponent(env.LIBRARY_PASSWORD))]);
  return crypto.subtle.timingSafeEqual(a, b);
}

export default {
  async fetch(request, env) {
    const { pathname } = new URL(request.url);
    const method = request.method;
    if (method === 'OPTIONS') return new Response(null, { status: 204, headers: CORS });

    const missing = [];
    if (!env.PHOTOS || !env.PHOTOS.get) missing.push('the R2 binding named PHOTOS');
    if (!env.LIBRARY_PASSWORD) missing.push('the secret named LIBRARY_PASSWORD');
    if (missing.length) return say(500, 'Almost there. Still missing: ' + missing.join(' and ') + '.');
    if (pathname === '/') return say(200, 'Ready. Photo storage is connected.');

    try {
      // What visitors can see: the photos, and the list of what is on the site.
      if (method === 'GET' && !pathname.startsWith('/library')) {
        const photo = pathname.match(PHOTO);
        const key = photo ? 'p/' + photo[1] : pathname === '/photos.json' ? 'public.json' : '';
        if (!key) return say(404, 'Not found');
        const file = await env.PHOTOS.get(key, { onlyIf: request.headers });
        if (!file) return photo ? say(404, 'Not found') : say(200, '{"rolls":[],"groups":[],"photos":[]}', { 'Content-Type': 'application/json' });
        const headers = new Headers(CORS);
        file.writeHttpMetadata(headers);
        headers.set('ETag', file.httpEtag);
        headers.set('X-Content-Type-Options', 'nosniff');
        headers.set('Cache-Control', photo ? 'public, max-age=31536000, immutable' : 'public, max-age=60');
        return new Response(file.body || null, { status: file.body ? 200 : 304, headers });
      }

      // Everything below is the private library.
      if (!pathname.startsWith('/library/')) return say(405, 'Not allowed');
      if (!(await allowed(request, env))) return say(401, 'Wrong password');
      if (Number(request.headers.get('Content-Length') || 0) > LIMIT) return say(413, 'That file is too large');
      const body = method === 'PUT' ? await request.arrayBuffer() : null;
      if (body && (!body.byteLength || body.byteLength > LIMIT)) return say(413, 'That file is empty or too large');

      if (pathname === '/library/data') {
        if (method === 'GET') {
          const file = await env.PHOTOS.get('library.json');
          return file
            ? new Response(file.body, { headers: { ...CORS, 'Content-Type': 'application/json', 'Cache-Control': 'no-store', 'X-Version': file.etag } })
            : say(200, 'null', { 'X-Version': 'new' });
        }
        if (method === 'PUT') {
          // Only save over the version that was opened, so two devices can't erase each other's work.
          const version = request.headers.get('X-Version') || 'new';
          const now = await env.PHOTOS.get('library.json');
          if ((now ? now.etag : 'new') !== version) return say(409, 'Changed somewhere else');
          if (now) {
            const day = 'backups/' + new Date().toISOString().slice(0, 10) + '.json'; // how each day began
            if (!(await env.PHOTOS.head(day))) await env.PHOTOS.put(day, await now.arrayBuffer());
          }
          const onlyIf = now ? { etagMatches: version } : { etagDoesNotMatch: '*' };
          const saved = await env.PHOTOS.put('library.json', body, { onlyIf, httpMetadata: { contentType: 'application/json' } });
          return saved ? say(200, 'Saved', { 'X-Version': saved.etag }) : say(409, 'Changed somewhere else');
        }
      }

      if (pathname === '/library/public' && method === 'PUT') {
        await env.PHOTOS.put('public.json', body, { httpMetadata: { contentType: 'application/json' } });
        return say(200, 'Published');
      }

      const photo = pathname.match(PHOTO);
      if (photo && method === 'PUT') {
        const contentType = photo[1].endsWith('.webp') ? 'image/webp' : 'image/jpeg';
        await env.PHOTOS.put('p/' + photo[1], body, { httpMetadata: { contentType } });
        return say(200, 'Stored');
      }
      if (photo && method === 'DELETE') {
        await env.PHOTOS.delete('p/' + photo[1]);
        return say(200, 'Deleted');
      }
      return say(404, 'Not found');
    } catch (error) {
      return say(500, 'Something went wrong: ' + error.message);
    }
  },
};
