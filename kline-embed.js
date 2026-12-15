/* Tyler Kline: one Wix custom element for every page (tag name: kline-embed).
   It looks at the page's address, loads the matching piece of the site from GitHub, grows to fit it,
   and hands "Add to cart" to the Wix page code. */
(() => {
  const BASE = 'https://tylerkline-mus.github.io/tylerklinemusic/', FROM = 'https://tylerkline-mus.github.io';
  const pick = path => {
    const [, a = '', b = ''] = decodeURIComponent(path).replace(/\/+$/, '').split('/');
    if (a === 'works' && b) return 'piece.html?site=1&parts=below&work=' + encodeURIComponent(b);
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
    }
    disconnectedCallback() {
      if (!this.frame) return;
      removeEventListener('message', this.onmsg); removeEventListener('scroll', this.onview); removeEventListener('resize', this.onview);
      this.frame = null;
    }
    tall() { return Math.max(560, Math.min(940, innerHeight - 40)); }          // the works list scrolls inside its own box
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
      if (d.type === 'resize' && !this.list && d.height > 0) { this.frame.style.height = Math.ceil(d.height) + 'px'; this.view(); }
      if (d.type === 'notes') {                                                // "Program notes" link: go to that heading in the Wix text below
        const h = [...document.querySelectorAll('h1,h2,h3,h4,h5,h6')].find(x => /^program notes$/i.test(x.textContent.trim()) && x.offsetParent);
        if (h) scrollTo({ top: h.getBoundingClientRect().top + scrollY - 32, behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' });
      }
      if (d.type === 'addToCart' && this.getAttribute('cart') && d.productId) {   // with no page code, the embed opens the product page instead
        this.tell({ type: 'cartWorking' });
        this.dispatchEvent(new CustomEvent('add-to-cart', { detail: { productId: d.productId, slug: d.slug } }));
      }
    }
    attributeChangedCallback(name, was, now) {                                  // the page code sets cart to "ready", then "added ..." or "failed ..."
      if (/^added/.test(now)) this.tell({ type: 'cartReceived' });
      if (/^failed/.test(now)) this.tell({ type: 'cartFailed' });
    }
  }
  if (!customElements.get('kline-embed')) customElements.define('kline-embed', KlineEmbed);
})();
