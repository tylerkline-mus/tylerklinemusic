/* Tyler Kline: one Wix custom element for every page (tag name: kline-embed).
   It looks at the page's address, loads the matching piece of the site from GitHub, grows to fit it,
   and hands "Add to cart" to the Wix page code. */
(() => {
  const BASE = 'https://tylerkline-mus.github.io/tylerklinemusic/', FROM = 'https://tylerkline-mus.github.io';
  const pick = path => {
    const [, a = '', b = ''] = decodeURIComponent(path).replace(/\/+$/, '').split('/');
    if (a === 'works' && b) return 'piece.html?site=1&v=7&parts=below&work=' + encodeURIComponent(b);
    if (a === 'product-page' && b) return 'piece.html?site=1&v=7&score=' + encodeURIComponent(b);
    if (a === 'compositions') return 'compositions.html?site=1&v=8';
    if (a === 'sheet-music-store') return 'store.html?site=1&v=8';
    if (a === 'film-photography' || a === 'photography') return 'photography.html?site=1&v=8';
    if (a === 'performances') return 'performances.html?site=1&v=12';
    if (a === '' || a === 'home') return 'home.html?site=1&v=5';
    return '';
  };
  class KlineEmbed extends HTMLElement {
    static get observedAttributes() { return ['cart']; }
    connectedCallback() {
      if (this.frame) return;
      this.style.display = 'block'; this.style.width = '100%';
      const page = this.getAttribute('page') || (/(^|\.)tylerklinemusic\.com$/.test(location.hostname) ? pick(location.pathname) : '');
      if (!page) {
        this.innerHTML = '<p style="margin:0;padding:24px;background:#F0F5F7;color:#1A1A1A;font:16px/1.5 sans-serif">This space fills in on the published page.</p>';
        return;
      }
      this.list = /^(compositions|store)/.test(page); this.score = /[?&]score=/.test(page); this.photos = page.startsWith('photography');
      if (this.score) { this.hideWix(true); this.late = setTimeout(() => this.hideWix(false), 10000); }   // if the new page never loads, Wix's comes back
      const f = this.frame = document.createElement('iframe');
      f.src = BASE + page + (this.photos && /^#[a-z0-9-]+$/i.test(location.hash) ? location.hash : ''); f.title = this.photos ? 'Photography' : page.startsWith('compositions') ? 'Compositions' : 'Music and scores'; f.allow = 'autoplay; encrypted-media; fullscreen'; f.allowFullscreen = true;
      f.style.cssText = 'display:block;width:100%;border:0;background:#fff;height:' + (this.list ? this.tall() : 900) + 'px';
      this.replaceChildren(f);
      this.onmsg = e => this.hear(e); this.onview = () => this.view();
      addEventListener('message', this.onmsg); addEventListener('scroll', this.onview, { passive: true }); addEventListener('resize', this.onview);
      f.addEventListener('load', this.onview);
      if (this.photos) {
        f.setAttribute('scrolling', 'no');                                     // the page scrolls, never the frame inside it
        this.viewer();
        this.onhash = () => this.tell({ type: 'route', hash: /^#[a-z0-9-]+$/i.test(location.hash) ? location.hash : '' });
        addEventListener('hashchange', this.onhash);
      }
      if (this.list || this.score) {
        this.onfit = () => this.fit(); this.onwheel = e => this.wheel(e);
        addEventListener('resize', this.onfit); addEventListener('wheel', this.onwheel, { passive: true });
        this.watch = new ResizeObserver(this.onfit); this.watch.observe(document.body); this.fit();
      }
    }
    disconnectedCallback() {
      clearTimeout(this.late); this.hideWix(false);
      if (!this.frame) return;
      removeEventListener('message', this.onmsg); removeEventListener('scroll', this.onview); removeEventListener('resize', this.onview); if (this.onhash) removeEventListener('hashchange', this.onhash);
      if (this.watch) { this.watch.disconnect(); this.watch = null; removeEventListener('resize', this.onfit); removeEventListener('wheel', this.onwheel); this.lock(false); }
      this.lift(false); this.frame = null; this.over(false); if (this.big) { this.big.remove(); this.big = null; }
      if (this.pin) { this.pin.remove(); this.pin = null; this.pinKey = ''; }
    }
    tall() { return Math.max(560, Math.min(940, innerHeight - 40)); }          // until the list has reported its height
    // On a computer, the works list and the score pages fill the space under the menu exactly and scroll inside it.
    // That's what lets the price and cart button stay put on a score page while the notes scroll.
    // On phones and very short windows there isn't room for that, so everything is as tall as its content and the page scrolls as usual.
    fit() {
      if (!this.frame || this.empty || (this.score && !this.ready)) return;
      const room = Math.floor(innerHeight - (this.frame.getBoundingClientRect().top + scrollY)), fits = innerWidth > 700 && room >= 420;
      if (fits) this.frame.style.height = room + 'px';
      this.flow = this.list && !fits;
      this.lock(fits); this.view();
    }
    lock(on) {
      if (on === !!this.locked) return;
      this.locked = on;
      // Wix sets its own scrolling on the page, so this has to outrank it. Removing the style puts everything back.
      if (on) {
        scrollTo(0, 0);
        this.still = document.createElement('style');
        this.still.textContent = 'html,body{overflow:hidden!important}';
        document.head.append(this.still);
      } else if (this.still) { this.still.remove(); this.still = null; }
    }
    wheel(e) {                                                                 // scrolling with the pointer over the menu still moves the list
      if (this.locked && !e.ctrlKey && !e.target.closest('dialog,[role=dialog]')) this.tell({ type: 'wheel', by: e.deltaY * (e.deltaMode === 1 ? 18 : 1) });
    }
    tell(m) { this.frame && this.frame.contentWindow && this.frame.contentWindow.postMessage(m, FROM); }
    view() {                                                                   // lets an enlarged score page open where the visitor is looking
      if (!this.frame) return;
      const r = this.frame.getBoundingClientRect(), top = Math.max(0, -r.top);
      this.tell({ type: 'view', fills: !!this.locked, flow: !!this.flow, top, height: Math.max(240, Math.min(innerHeight, r.bottom) - Math.max(0, r.top)) });
      this.stick(r);
      this.lift((!!this.flow || (this.photos && !this.shade)) && -r.top > innerHeight * 1.5 && r.bottom > innerHeight);
    }
    lift(on) {                                                                 // on a phone, a way back up to the filters from far down a list
      if (on === !!this.up) return;
      if (!on) { this.up.remove(); this.up = null; return; }
      const b = this.up = document.createElement('button');
      b.type = 'button'; b.textContent = '\u2191 Top'; b.setAttribute('aria-label', this.photos ? 'Back to the top' : this.frame.src.includes('/store') ? 'Back to the filters' : 'Back to the years and search');
      b.style.cssText = 'position:fixed;right:14px;bottom:18px;z-index:50;min-height:44px;padding:0 16px;border:0;border-radius:3px;background:#1A1A1A;color:#fff;font:500 16px/1 Jost,Futura,futura-lt-w01-book,sans-serif;cursor:pointer';
      b.onclick = () => this.go(0);
      document.body.append(b);
    }
    go(top, now) {
      const y = this.frame.getBoundingClientRect().top + scrollY + top;
      scrollTo({ top: Math.max(0, now ? y : y - 8), behavior: now || matchMedia('(prefers-reduced-motion: reduce)').matches ? 'instant' : 'smooth' });
    }
    // Photography: the full-screen viewer is a second frame laid over the whole page, so nothing in Wix can cut it off.
    viewer() {
      const b = this.big = document.createElement('iframe');
      b.src = BASE + 'photography.html?viewer=1&v=8'; b.title = 'Photo viewer'; b.setAttribute('aria-hidden', 'true');
      b.style.cssText = 'position:fixed;inset:0;width:100%;height:100%;border:0;background:#fff;z-index:2147483647;display:none';
      document.body.append(b);
    }
    // Photography: once the gallery's own header has scrolled away, a slim copy of its tabs stays at the top of the window.
    // It lives here, not in the frame, because only the Wix page scrolls.
    tabs(d) {
      if (!Array.isArray(d.tabs)) return;
      if (!this.pin) {
        const font = document.createElement('link');
        font.rel = 'stylesheet'; font.href = 'https://fonts.googleapis.com/css2?family=Jost:wght@200;500&display=swap';
        document.head.append(font);
        const n = this.pin = document.createElement('nav');
        n.setAttribute('aria-label', 'Photography, always in view'); n.hidden = true; n.className = 'kline-pin';
        n.innerHTML = '<style>.kline-pin{position:fixed;left:0;right:0;top:0;z-index:49;background:#fff;border-bottom:1px solid #dedede;box-sizing:border-box;font:500 17px/1.2 Jost,Futura,futura-lt-w01-book,sans-serif}.kline-pin[hidden]{display:none}'
          + '.kline-pin>div{display:flex;justify-content:space-between;align-items:center;box-sizing:border-box;padding:0 20px;margin:0}'
          + '.kline-pin button{font:inherit;color:#444;background:none;border:0;padding:0;margin:0;height:52px;min-width:44px;cursor:pointer}.kline-pin button:focus-visible{outline:2px solid #4d6b7a;outline-offset:-2px}'
          + '.kline-pin span{display:inline-block;border-bottom:2px solid transparent;padding-bottom:2px}.kline-pin [aria-current]{color:#1a1a1a}.kline-pin [aria-current] span{border-color:#1a1a1a}'
          + '.kline-pin .name{font-weight:200;font-size:24px;letter-spacing:.16em;text-transform:uppercase;color:#1a1a1a}.kline-pin .set{display:flex;gap:clamp(16px,2vw,26px)}'
          + '@media(max-width:700px){.kline-pin .name{display:none}.kline-pin .set{flex:1;justify-content:space-between;max-width:360px;gap:8px}}</style><div><button type="button" class="name">Photography</button><div class="set"></div></div>';
        n.querySelector('.name').onclick = () => this.go(0);
        document.body.append(n);
      }
      this.headEnd = +d.bottom || 0;
      const key = JSON.stringify([d.tabs, d.on, d.hash]);
      if (key !== this.pinKey) {
        this.pinKey = key;
        this.pin.querySelector('.set').replaceChildren(...d.tabs.map(t => {
          const b = document.createElement('button'), s = document.createElement('span');
          b.type = 'button'; s.textContent = t.text; b.append(s);
          if (t.hash === d.on) b.setAttribute('aria-current', 'page');
          b.onclick = () => t.hash === (d.hash || '#collections') ? this.go(0) : this.tell({ type: 'route', hash: t.hash });   // already there: back to the top
          return b;
        }));
      }
      this.view();
    }
    stick(r) {
      if (!this.pin) return;
      const menu = document.querySelector('header'), m = menu && menu.getBoundingClientRect();
      const under = m && scrollY > m.height && m.top >= -1 && m.top < 40 ? Math.max(0, m.bottom) : 0;   // if the Wix menu is ever set to stay put, sit just below it
      const on = !this.shade && r.top + this.headEnd < under + 48 && r.bottom > under + 160;
      this.pin.hidden = !on;
      if (!on) return;
      const wide = Math.min(1320, r.width), box = this.pin.lastElementChild;
      this.pin.style.top = under + 'px'; box.style.width = wide + 'px'; box.style.marginLeft = r.left + (r.width - wide) / 2 + 'px';
    }
    over(on) {
      if (on === !!this.shade) return;
      if (on) {
        this.shade = document.createElement('style');
        this.shade.textContent = 'html,body{overflow:hidden!important}';
        document.head.append(this.shade);
      } else { this.shade.remove(); this.shade = null; }
      if (!this.big) return;
      this.big.style.display = on ? 'block' : 'none';
      if (on) { this.big.removeAttribute('aria-hidden'); this.big.focus(); } else this.big.setAttribute('aria-hidden', 'true');
      this.view();
    }
    hearViewer(d) {
      if (d.type === 'viewerReady') { this.bigReady = true; if (this.wait) { const m = this.wait; this.wait = null; this.openPhoto(m); } }
      if (d.type === 'photoClosed') { this.over(false); if (this.frame) this.frame.focus({ preventScroll: true }); this.tell({ type: 'photoClosed', hash: d.hash || '' }); }
    }
    openPhoto(m) {
      if (!this.bigReady) { this.wait = m; return; }
      this.over(true);
      this.big.contentWindow.postMessage({ type: 'photo', id: m.id, hash: m.hash }, FROM);
    }
    hear(e) {
      if (e.origin !== FROM || !e.data) return;
      if (this.big && e.source === this.big.contentWindow) return this.hearViewer(e.data);
      const live = [...this.querySelectorAll('iframe')].find(f => f.contentWindow === e.source);   // Wix can redraw this element, so look the frame up each time
      if (!live) return;
      this.frame = live;
      const d = e.data;
      if (this.photos && d.type === 'tabs') this.tabs(d);
      if (this.photos && d.type === 'spot' && d.y >= 0) this.go(d.y - 70, true);   // back from a roll: land on it in the list
      if (this.photos && d.type === 'photo') { this.tell({ type: 'photoOpening' }); this.openPhoto(d); }
      if (this.photos && d.type === 'where') {                                 // keeps the page's address in step, so a link to one collection can be shared
        const hash = /^[a-z0-9-]+$/i.test(d.hash || '') ? '#' + d.hash : '';
        try { if (location.hash !== hash) history.replaceState(history.state, '', location.pathname + location.search + hash); } catch {}
        if (d.top && this.frame.getBoundingClientRect().top < 0) this.go(0, true);
      }
      if (d.type === 'goto' && this.flow) this.go(+d.top || 0, d.now);
      if (d.type === 'resize' && (!this.list || this.flow) && !this.locked && !this.empty && d.height > 0) { this.frame.style.height = Math.ceil(d.height) + 'px'; this.view(); }
      if (d.type === 'noScore') { this.empty = true; this.frame.style.height = '0'; clearTimeout(this.late); this.hideWix(false); }   // not in the sheet: Wix's own product details stay
      if (d.type === 'scoreShown') { clearTimeout(this.late); this.hideWix(true); this.ready = true; this.fit(); }
      if (d.type === 'notes') {                                                // "Program notes" link: go to that heading in the Wix text below
        const h = [...document.querySelectorAll('h1,h2,h3,h4,h5,h6')].find(x => /^program notes$/i.test(x.textContent.trim()) && x.offsetParent);
        if (h) scrollTo({ top: h.getBoundingClientRect().top + scrollY - 32, behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' });
      }
      if (d.type === 'addToCart' && this.getAttribute('cart') && d.productId) {   // with no page code, the embed opens the product page instead
        this.tell({ type: 'cartWorking' });
        this.dispatchEvent(new CustomEvent('add-to-cart', { detail: { productId: d.productId, slug: d.slug } }));
      }
    }
    // On a product page, Wix's own product details sit below this element and can't be deleted in the Editor.
    // This hides them, with the strip they're in: the largest box around them that doesn't also hold this element.
    hideWix(on) {
      clearInterval(this.seek);
      if (this.gone) { this.gone.remove(); this.gone = null; }
      document.querySelectorAll('[data-kline-hidden]').forEach(x => x.removeAttribute('data-kline-hidden'));
      if (!on) { const hold = document.getElementById('kline-hold'); if (hold) hold.remove(); return; }   // from wix/head-code.html
      this.gone = document.createElement('style');
      this.gone.textContent = '[data-kline-hidden]{display:none!important}';
      document.head.append(this.gone);
      const mark = () => {                                                     // Wix can redraw its part while the page starts, so keep looking for a while
        let box = document.querySelector('[data-hook="product-page"]') || document.querySelector('main article');
        if (!box || box.contains(this)) return;
        while (box.parentElement && !box.parentElement.contains(this)) box = box.parentElement;
        if (!box.hasAttribute('data-kline-hidden')) box.setAttribute('data-kline-hidden', '');
      };
      mark();
      const until = Date.now() + 30000;
      this.seek = setInterval(() => { mark(); if (Date.now() > until) clearInterval(this.seek); }, 250);
    }
    attributeChangedCallback(name, was, now) {                                  // the page code sets cart to "ready", then "added ..." or "failed ..."
      if (/^added/.test(now)) this.tell({ type: 'cartReceived' });
      if (/^failed/.test(now)) this.tell({ type: 'cartFailed' });
    }
  }
  if (!customElements.get('kline-embed')) customElements.define('kline-embed', KlineEmbed);
})();
