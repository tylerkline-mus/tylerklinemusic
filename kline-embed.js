/* Tyler Kline: one Wix custom element for every page (tag name: kline-embed).
   It looks at the page's address, loads the matching piece of the site from GitHub, grows to fit it,
   and hands "Add to cart" to the Wix page code. */
(() => {
  const BASE = 'https://tylerkline-mus.github.io/tylerklinemusic/', FROM = 'https://tylerkline-mus.github.io';
  const pick = path => {
    const [, a = '', b = ''] = decodeURIComponent(path).replace(/\/+$/, '').split('/');
    if (a === 'works' && b) return 'piece.html?site=1&parts=below&work=' + encodeURIComponent(b);
    if (a === 'product-page' && b) return 'piece.html?site=1&score=' + encodeURIComponent(b);
    if (a === 'compositions') return 'compositions.html?site=1';
    if (a === '' || a === 'home') return 'home.html?site=1';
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
      this.list = page.startsWith('compositions');
      const f = this.frame = document.createElement('iframe');
      f.src = BASE + page; f.title = this.list ? 'Compositions' : 'Music and scores'; f.allow = 'autoplay; encrypted-media; fullscreen'; f.allowFullscreen = true;
      f.style.cssText = 'display:block;width:100%;border:0;background:#fff;height:' + (this.list ? this.tall() : 900) + 'px';
      this.replaceChildren(f);
      this.onmsg = e => this.hear(e); this.onview = () => this.view();
      addEventListener('message', this.onmsg); addEventListener('scroll', this.onview, { passive: true }); addEventListener('resize', this.onview);
      f.addEventListener('load', this.onview);
      if (this.list) {
        this.onfit = () => this.fit(); this.onwheel = e => this.wheel(e);
        addEventListener('resize', this.onfit); addEventListener('wheel', this.onwheel, { passive: true });
        this.watch = new ResizeObserver(this.onfit); this.watch.observe(document.body); this.fit();
      }
    }
    disconnectedCallback() {
      if (!this.frame) return;
      removeEventListener('message', this.onmsg); removeEventListener('scroll', this.onview); removeEventListener('resize', this.onview);
      if (this.watch) { this.watch.disconnect(); this.watch = null; removeEventListener('resize', this.onfit); removeEventListener('wheel', this.onwheel); this.lock(false); }
      this.frame = null;
    }
    tall() { return Math.max(560, Math.min(940, innerHeight - 40)); }          // the works list scrolls inside its own box
    // On a computer, the works list fills the space under the menu exactly and only the list scrolls.
    // On phones and very short windows there isn't room for that, so the page scrolls as usual.
    fit() {
      if (!this.frame) return;
      const room = Math.floor(innerHeight - (this.frame.getBoundingClientRect().top + scrollY)), fits = innerWidth > 700 && room >= 420;
      this.frame.style.height = (fits ? room : this.tall()) + 'px';
      this.lock(fits);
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
      this.tell({ type: 'view', top, height: Math.max(240, Math.min(innerHeight, r.bottom) - Math.max(0, r.top)) });
    }
    hear(e) {
      if (e.origin !== FROM || !e.data) return;
      const live = [...this.querySelectorAll('iframe')].find(f => f.contentWindow === e.source);   // Wix can redraw this element, so look the frame up each time
      if (!live) return;
      this.frame = live;
      const d = e.data;
      if (d.type === 'resize' && !this.list && !this.empty && d.height > 0) { this.frame.style.height = Math.ceil(d.height) + 'px'; this.view(); }
      if (d.type === 'noScore') { this.empty = true; this.frame.style.height = '0'; }       // not in the sheet: Wix's own product details stay
      if (d.type === 'scoreShown') { this.shown = true; this.announce(); }
      if (d.type === 'notes') {                                                // "Program notes" link: go to that heading in the Wix text below
        const h = [...document.querySelectorAll('h1,h2,h3,h4,h5,h6')].find(x => /^program notes$/i.test(x.textContent.trim()) && x.offsetParent);
        if (h) scrollTo({ top: h.getBoundingClientRect().top + scrollY - 32, behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' });
      }
      if (d.type === 'addToCart' && this.getAttribute('cart') && d.productId) {   // with no page code, the embed opens the product page instead
        this.tell({ type: 'cartWorking' });
        this.dispatchEvent(new CustomEvent('add-to-cart', { detail: { productId: d.productId, slug: d.slug } }));
      }
    }
    announce() { if (this.shown && this.getAttribute('cart')) { this.shown = false; this.dispatchEvent(new CustomEvent('score-shown')); } }   // the page code then removes Wix's own product details
    attributeChangedCallback(name, was, now) {                                  // the page code sets cart to "ready", then "added ..." or "failed ..."
      this.announce();
      if (/^added/.test(now)) this.tell({ type: 'cartReceived' });
      if (/^failed/.test(now)) this.tell({ type: 'cartFailed' });
    }
  }
  if (!customElements.get('kline-embed')) customElements.define('kline-embed', KlineEmbed);
})();
