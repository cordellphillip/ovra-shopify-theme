import { findVariant, formatMoney, sizedImageUrl } from './ovra-utils.js';

const theme = window.theme ?? {};
const t = (key, fallback) => theme.strings?.[key] ?? fallback;

/* =========================================================
   Product showcase: variant picking + AJAX add to cart
   ========================================================= */

class ProductShowcase {
  constructor(root) {
    this.root = root;
    const json = root.querySelector('[data-product-json]');
    if (!json) return;
    this.product = JSON.parse(json.textContent);
    this.form = root.querySelector('[data-product-form]');
    this.idInputs = [...root.querySelectorAll('[data-variant-id]')];
    this.button = root.querySelector('[data-add-button]');
    this.buttonLabel = root.querySelector('[data-add-label]');
    this.error = root.querySelector('[data-form-error]');
    this.updateUrl = document.body.classList.contains('template-product') && !root.closest('.hero');

    root.addEventListener('change', (e) => {
      if (e.target.matches('[data-option-position]')) this.onOptionChange();
    });
    this.form?.addEventListener('submit', (e) => this.onSubmit(e));
    root.querySelectorAll('[data-gift-offset]').forEach((el) => { el.value = String(new Date().getTimezoneOffset()); });
  }

  selectedOptions() {
    const values = [];
    this.root.querySelectorAll('[data-option-position]').forEach((input) => {
      const pos = Number(input.dataset.optionPosition) - 1;
      if (input.type === 'radio') {
        if (input.checked) values[pos] = input.value;
      } else {
        values[pos] = input.value;
      }
    });
    return values;
  }

  onOptionChange() {
    const variant = findVariant(this.product.variants, this.selectedOptions());
    this.render(variant);
  }

  render(variant) {
    this.clearError();
    if (!variant) {
      this.setButton(false, t('unavailable', 'Unavailable'));
      return;
    }
    this.variant = variant;
    this.idInputs.forEach((input) => { input.value = variant.id; });
    this.setButton(variant.available, variant.available ? t('addToCart', 'Add to cart') : t('soldOut', 'Sold out'));

    const now = this.root.querySelector('[data-price-now]');
    const was = this.root.querySelector('[data-price-was]');
    const priceBox = this.root.querySelector('[data-price]');
    if (now) now.textContent = formatMoney(variant.price, theme.moneyFormat);
    const onSale = variant.compare_at_price > variant.price;
    if (was) {
      was.hidden = !onSale;
      was.textContent = onSale ? formatMoney(variant.compare_at_price, theme.moneyFormat) : '';
    }
    priceBox?.classList.toggle('price--sale', onSale);
    priceBox?.classList.toggle('price--sold-out', !variant.available);

    const skuRow = this.root.querySelector('[data-spec-sku-row]');
    const sku = this.root.querySelector('[data-spec-sku]');
    if (sku) sku.textContent = variant.sku ?? '';
    if (skuRow) skuRow.hidden = !variant.sku;

    const colorDd = this.root.querySelector('[data-spec-color]');
    const colorRadio = this.root.querySelector('input[type="radio"][data-option-position]:checked');
    if (colorDd && colorRadio) colorDd.textContent = colorRadio.value;

    // Sway mode: swap to the variant's photo. 3D and 360° modes keep spinning.
    const img = this.root.querySelector('[data-variant-image]');
    const src = variant.featured_media?.preview_image?.src;
    if (img && src) {
      img.removeAttribute('srcset');
      img.src = sizedImageUrl(src, 1200);
      img.alt = variant.featured_media.alt || this.product.title;
    }

    // Media gallery: bring the variant's own image to the front
    const mediaId = variant.featured_media?.id;
    const gallery = this.root.closest('.product-page')?.querySelector('[data-product-gallery]');
    const item = mediaId && gallery?.querySelector(`[data-media-id="${mediaId}"]`);
    if (item) gallery.prepend(item);

    // Let the turntable swap to this colorway's 360° set
    this.root.dispatchEvent(new CustomEvent('ovra:variant', { detail: { variant }, bubbles: true }));

    if (this.updateUrl) {
      const url = new URL(location.href);
      url.searchParams.set('variant', variant.id);
      history.replaceState(null, '', url);
    }
  }

  setButton(enabled, label) {
    if (!this.button) return;
    this.button.disabled = !enabled;
    if (this.buttonLabel) this.buttonLabel.textContent = label;
  }

  clearError() {
    if (this.error) this.error.textContent = '';
  }

  async onSubmit(e) {
    if (!theme.settings?.cartAjax) return; // let the form post normally
    e.preventDefault();
    this.clearError();
    this.button?.setAttribute('aria-busy', 'true');
    this.button?.classList.add('is-loading');

    try {
      const res = await fetch(`${theme.routes.cart_add_url}.js`, {
        method: 'POST',
        headers: { Accept: 'application/json', 'X-Requested-With': 'XMLHttpRequest' },
        body: new FormData(this.form),
      });
      const data = await res.json();
      if (!res.ok || data.status) throw new Error(data.description || data.message || t('error', 'Something went wrong.'));
      await refreshCartCount();
      toast(`${t('added', 'Added to cart')}: ${data.product_title}`, theme.routes.cart_url, t('viewCart', 'View cart'));
    } catch (err) {
      if (this.error) this.error.textContent = err.message;
    } finally {
      this.button?.removeAttribute('aria-busy');
      this.button?.classList.remove('is-loading');
    }
  }
}

/* =========================================================
   Cart count + toast
   ========================================================= */

async function refreshCartCount() {
  try {
    const cart = await fetch(`${theme.routes.cart_url}.js`, { headers: { Accept: 'application/json' } }).then((r) => r.json());
    document.querySelectorAll('[data-cart-count]').forEach((el) => {
      el.textContent = cart.item_count;
      el.classList.toggle('is-empty', cart.item_count === 0);
      el.classList.remove('bump');
      void el.offsetWidth;
      el.classList.add('bump');
    });
  } catch { /* count stays as rendered */ }
}

let toastTimer;
function toast(message, href, linkLabel) {
  const el = document.querySelector('[data-toast]');
  if (!el) return;
  el.replaceChildren();
  const text = document.createElement('span');
  text.textContent = message;
  el.append(text);
  if (href) {
    const a = document.createElement('a');
    a.href = href;
    a.textContent = linkLabel;
    el.append(a);
  }
  el.hidden = false;
  el.classList.add('is-visible');
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => {
    el.classList.remove('is-visible');
    setTimeout(() => { el.hidden = true; }, 300);
  }, 5000);
}

/* =========================================================
   Header drawer: close on Escape or outside click
   ========================================================= */

function initDrawer() {
  const drawer = document.querySelector('[data-drawer]');
  if (!drawer) return;
  drawer.addEventListener('keydown', (e) => {
    if (e.key === 'Escape' && drawer.open) {
      drawer.open = false;
      drawer.querySelector('summary')?.focus();
    }
  });
  document.addEventListener('click', (e) => {
    if (drawer.open && !drawer.contains(e.target)) drawer.open = false;
  });
  drawer.addEventListener('toggle', () => document.body.classList.toggle('drawer-open', drawer.open));
}

/* =========================================================
   Filters: submit on change (the Apply button is the no-JS fallback)
   ========================================================= */

function initFacets() {
  document.querySelectorAll('[data-facets]').forEach((form) => {
    form.classList.add('is-enhanced');
    let timer;
    form.addEventListener('input', (e) => {
      clearTimeout(timer);
      timer = setTimeout(() => form.requestSubmit(), e.target.type === 'number' ? 700 : 0);
    });
  });
}

/* =========================================================
   Product recommendations (rendered by Shopify's section API)
   ========================================================= */

class ProductRecommendations extends HTMLElement {
  connectedCallback() {
    const io = new IntersectionObserver(async ([entry]) => {
      if (!entry.isIntersecting) return;
      io.disconnect();
      try {
        const html = await fetch(this.dataset.url).then((r) => r.text());
        const doc = new DOMParser().parseFromString(html, 'text/html');
        const fresh = doc.querySelector('product-recommendations');
        if (fresh?.innerHTML.trim()) this.innerHTML = fresh.innerHTML;
      } catch { /* section stays empty */ }
    }, { rootMargin: '0px 0px 400px 0px' });
    io.observe(this);
  }
}
if (!customElements.get('product-recommendations')) customElements.define('product-recommendations', ProductRecommendations);

/* =========================================================
   Collection browser: the card lined up with the marker is shown.
   Scroll, swipe, click or arrow keys. Never hijacks page scrolling.
   ========================================================= */

class CollectionBrowser extends HTMLElement {
  connectedCallback() {
    this.list = this.querySelector('[data-browser-list]');
    this.tabs = [...this.querySelectorAll('[data-tab]')];
    this.panels = [...this.querySelectorAll('[data-panel]')];
    this.pagerItems = [...this.querySelectorAll('[data-pager-item]')];
    this.fill = this.querySelector('[data-browser-fill]');
    if (!this.list || this.tabs.length < 2) return;
    this.classList.add('is-enhanced');
    this.panels.forEach((p) => { p.hidden = false; });
    this.index = -1;
    const start = this.dataset.start === 'middle' ? Math.floor((this.tabs.length - 1) / 2) : 0;
    this.setActive(start);
    this.jumpTo(start);
    requestAnimationFrame(() => this.jumpTo(start)); // again once fonts and images have laid out
    this.onResize = () => this.bend();
    addEventListener('resize', this.onResize);

    let raf;
    this.list.addEventListener('scroll', () => {
      cancelAnimationFrame(raf);
      raf = requestAnimationFrame(() => { this.setActive(this.nearest()); this.bend(); });
    }, { passive: true });

    this.tabs.forEach((tab, i) => tab.addEventListener('click', () => this.go(i)));
    this.list.addEventListener('keydown', (e) => {
      const keys = { ArrowDown: 1, ArrowRight: 1, ArrowUp: -1, ArrowLeft: -1 };
      let next = null;
      if (e.key in keys) next = (this.index + keys[e.key] + this.tabs.length) % this.tabs.length;
      if (e.key === 'Home') next = 0;
      if (e.key === 'End') next = this.tabs.length - 1;
      if (next === null) return;
      e.preventDefault();
      this.go(next, { focus: true });
    });
    this.querySelector('.browser__pager')?.addEventListener('click', (e) => {
      let i = this.pagerItems.indexOf(e.target.closest('li'));
      if (i < 0) {
        const r = e.currentTarget.getBoundingClientRect();
        i = Math.min(this.tabs.length - 1, Math.max(0, Math.floor(((e.clientX - r.left) / r.width) * this.tabs.length)));
      }
      this.go(i);
    });
    this.querySelectorAll('[data-browser-next]').forEach((btn) =>
      btn.addEventListener('click', () => this.go((this.index + 1) % this.tabs.length)));

    // Optional auto-advance: stops on hover/focus, off-screen, and for reduced motion
    if (this.dataset.autoplay === 'true') {
      const ms = (Number(this.dataset.interval) || 5) * 1000;
      let hover = false, visible = false;
      this.addEventListener('pointerenter', () => { hover = true; });
      this.addEventListener('pointerleave', () => { hover = false; });
      new IntersectionObserver(([en]) => { visible = en.isIntersecting; }).observe(this);
      this.timer = setInterval(() => {
        const calm = !matchMedia('(prefers-reduced-motion: reduce)').matches && theme.settings?.motion !== false;
        if (calm && visible && !hover && !this.contains(document.activeElement)) this.go((this.index + 1) % this.tabs.length);
      }, ms);
    }
  }

  disconnectedCallback() { clearInterval(this.timer); removeEventListener('resize', this.onResize); }

  /**
   * Progress on the curve (desktop), like the hero's bar: the arc fills to
   * (selected / total). Geometry matches the SVG arc: (130,0) to (130,520),
   * radius 421, bowing left.
   */
  paintArc(i) {
    const fill = this.querySelector('[data-arc-fill]');
    const current = this.querySelector('[data-arc-current]');
    if (current) current.textContent = String(i + 1).padStart(2, '0');
    if (!fill) return;
    if (!this.arcLen) {
      const R = 421, cy = 260, cx = 130 + Math.sqrt(R * R - cy * cy);
      const y0 = 92, y1 = 428;
      const xAt = (y) => cx - Math.sqrt(R * R - (y - cy) ** 2);
      fill.setAttribute('d', `M${xAt(y0).toFixed(2)} ${y0} A${R} ${R} 0 0 0 ${xAt(y1).toFixed(2)} ${y1}`);
      this.arcLen = fill.getTotalLength();
      fill.style.strokeDasharray = `${this.arcLen} ${this.arcLen}`;
    }
    const progress = (i + 1) / this.tabs.length;
    fill.style.strokeDashoffset = String(this.arcLen * (1 - progress));
  }

  /** Center a card in the list instantly (no animation), e.g. on load. */
  jumpTo(i) {
    const tab = this.tabs[i];
    if (this.vertical()) this.list.scrollTop = tab.offsetTop - (this.list.clientHeight - tab.offsetHeight) / 2;
    else this.list.scrollLeft = tab.offsetLeft - (this.list.clientWidth - tab.offsetWidth) / 2;
    this.bend();
  }

  /** Desktop: slide each card along the curved rail (same radius as the SVG arc). */
  bend() {
    const R = 421; // matches the SVG arc: it bows toward the cards, so cards drift outward toward the ends
    const v = this.vertical();
    const mid = this.list.scrollTop + this.list.clientHeight / 2;
    this.tabs.forEach((t) => {
      if (!v) { t.style.removeProperty('--cx'); t.style.removeProperty('--cs'); return; }
      const dy = t.offsetTop + t.offsetHeight / 2 - mid;
      const x = R - Math.sqrt(Math.max(R * R - dy * dy, 0));
      const s = 1 - Math.min(Math.abs(dy) / this.list.clientHeight, 0.5) * 0.14;
      t.style.setProperty('--cx', `${x.toFixed(1)}px`);
      t.style.setProperty('--cs', s.toFixed(3));
    });
  }

  vertical() { return this.list.scrollHeight > this.list.clientHeight + 2; }

  /** Index of the card closest to the middle of the list (where the marker sits). */
  nearest() {
    const v = this.vertical();
    const mid = v ? this.list.scrollTop + this.list.clientHeight / 2 : this.list.scrollLeft + this.list.clientWidth / 2;
    let best = 0, dist = Infinity;
    this.tabs.forEach((t, i) => {
      const c = v ? t.offsetTop + t.offsetHeight / 2 : t.offsetLeft + t.offsetWidth / 2;
      const d = Math.abs(c - mid);
      if (d < dist) { dist = d; best = i; }
    });
    return best;
  }

  go(i, { focus = false } = {}) {
    const tab = this.tabs[i];
    const v = this.vertical();
    const smooth = matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth';
    this.list.scrollTo(v
      ? { top: tab.offsetTop - (this.list.clientHeight - tab.offsetHeight) / 2, behavior: smooth }
      : { left: tab.offsetLeft - (this.list.clientWidth - tab.offsetWidth) / 2, behavior: smooth });
    this.setActive(i);
    if (focus) tab.focus({ preventScroll: true });
  }

  setActive(i) {
    if (i === this.index && this.tabs[i].classList.contains('is-active')) return;
    this.index = i;
    this.tabs.forEach((t, k) => {
      const on = k === i;
      t.classList.toggle('is-active', on);
      t.setAttribute('aria-selected', String(on));
      t.tabIndex = on ? 0 : -1;
      t.dataset.dist = String(Math.min(Math.abs(k - i), 3));
    });
    this.panels.forEach((p, k) => {
      p.classList.toggle('is-active', k === i);
      p.toggleAttribute('inert', k !== i);
    });
    this.pagerItems.forEach((li, k) => li.classList.toggle('is-active', k === i));
    this.paintArc(i);
    this.fill?.style.setProperty('--progress', String((i + 1) / this.tabs.length));
  }
}
if (!customElements.get('collection-browser')) customElements.define('collection-browser', CollectionBrowser);

/* =========================================================
   Scroll arrow: draws along its path as it scrolls into view;
   the head rides the tip, turning with the curve.
   ========================================================= */

class ScrollArrow extends HTMLElement {
  connectedCallback() {
    this.path = this.querySelector('[data-arrow-path]');
    this.head = this.querySelector('[data-arrow-head]');
    if (!this.path || !this.head) return;
    this.len = this.path.getTotalLength();
    this.classList.add('is-enhanced');
    this.path.style.strokeDasharray = `${this.len} ${this.len}`;
    this.update = this.update.bind(this);
    this.onScroll = () => { cancelAnimationFrame(this.raf); this.raf = requestAnimationFrame(this.update); };
    addEventListener('scroll', this.onScroll, { passive: true });
    addEventListener('resize', this.onScroll);
    this.update();

    const link = this.querySelector('[data-scroll-next]');
    link?.addEventListener('click', (e) => {
      const next = this.closest('.shopify-section, section')?.nextElementSibling;
      if (!next) return;
      e.preventDefault();
      next.scrollIntoView({ behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' });
    });
  }

  disconnectedCallback() {
    removeEventListener('scroll', this.onScroll);
    removeEventListener('resize', this.onScroll);
    cancelAnimationFrame(this.raf);
  }

  update() {
    const still = matchMedia('(prefers-reduced-motion: reduce)').matches || theme.settings?.motion === false;
    let t = 1;
    if (!still) {
      // 0 when the arrow's top enters the lower part of the screen, 1 by the time it reaches the middle
      const r = this.getBoundingClientRect();
      const vh = innerHeight;
      t = Math.min(1, Math.max(0, (vh * 0.92 - r.top) / (vh * 0.5)));
    }
    const drawn = Math.max(0.001, this.len * t);
    this.path.style.strokeDashoffset = String(this.len - drawn);
    const a = this.path.getPointAtLength(drawn);
    const b = this.path.getPointAtLength(Math.max(0, drawn - 1.5));
    const angle = (Math.atan2(a.y - b.y, a.x - b.x) * 180) / Math.PI;
    this.head.setAttribute('transform', `translate(${a.x.toFixed(2)} ${a.y.toFixed(2)}) rotate(${angle.toFixed(1)})`);
    const hide = t < 0.02 ? '0' : '1';
    this.head.style.opacity = hide;
    this.path.style.opacity = hide;
  }
}
if (!customElements.get('scroll-arrow')) customElements.define('scroll-arrow', ScrollArrow);

/* =========================================================
   Search modal + predictive search (Shopify Predictive Search API)
   ========================================================= */

class PredictiveSearch extends HTMLElement {
  connectedCallback() {
    this.input = this.querySelector('[data-predictive-input]');
    this.results = this.querySelector('[data-predictive-results]');
    if (!this.input || !this.results) return;
    this.cache = new Map();
    let timer;
    this.input.addEventListener('input', () => {
      clearTimeout(timer);
      timer = setTimeout(() => this.search(this.input.value.trim()), 250);
    });
    this.input.addEventListener('keydown', (e) => this.onKey(e));
  }

  async search(q) {
    if (!q) { this.render(''); return; }
    if (this.cache.has(q)) { this.render(this.cache.get(q)); return; }
    this.controller?.abort();
    this.controller = new AbortController();
    const limit = Number(this.dataset.limit) || 4;
    const url = `${theme.routes.predictive_search_url}?q=${encodeURIComponent(q)}`
      + `&resources[type]=query,product,collection,page,article&resources[limit]=${limit}`
      + '&resources[limit_scope]=each&section_id=predictive-search';
    try {
      const html = await fetch(url, { signal: this.controller.signal }).then((r) => r.text());
      const doc = new DOMParser().parseFromString(html, 'text/html');
      const markup = doc.querySelector('[data-predictive-markup]')?.outerHTML ?? '';
      this.cache.set(q, markup);
      this.render(markup);
    } catch (err) {
      if (err.name !== 'AbortError') this.render('');
    }
  }

  render(markup) {
    this.results.innerHTML = markup;
    this.input.setAttribute('aria-expanded', markup ? 'true' : 'false');
    this.active = -1;
  }

  onKey(e) {
    const items = [...this.results.querySelectorAll('[role="option"]')];
    if (!items.length || !['ArrowDown', 'ArrowUp', 'Enter'].includes(e.key)) return;
    if (e.key === 'Enter') {
      const link = items[this.active]?.querySelector('a');
      if (link) { e.preventDefault(); link.click(); }
      return;
    }
    e.preventDefault();
    this.active = (this.active + (e.key === 'ArrowDown' ? 1 : -1) + items.length) % items.length;
    items.forEach((li, i) => li.setAttribute('aria-selected', String(i === this.active)));
    items[this.active].scrollIntoView({ block: 'nearest' });
  }
}
if (!customElements.get('predictive-search')) customElements.define('predictive-search', PredictiveSearch);

function initSearchModal() {
  document.querySelectorAll('[data-search-modal]').forEach((modal) => {
    const summary = modal.querySelector('summary');
    const input = modal.querySelector('[data-predictive-input]');
    const close = () => { modal.open = false; summary.focus(); };
    modal.addEventListener('toggle', () => {
      document.body.classList.toggle('search-open', modal.open);
      if (modal.open) requestAnimationFrame(() => input?.focus());
    });
    modal.querySelector('[data-search-close]')?.addEventListener('click', close);
    modal.addEventListener('keydown', (e) => { if (e.key === 'Escape' && modal.open) { e.stopPropagation(); close(); } });
    document.addEventListener('click', (e) => {
      if (modal.open && !modal.querySelector('.search-modal__panel').contains(e.target) && !summary.contains(e.target)) modal.open = false;
    });
  });
}

/* =========================================================
   Generative topo background (framed layout)
   ========================================================= */

function initTopo() {
  const host = document.querySelector('[data-topo]');
  if (!host) return;
  const paint = async () => {
    const { topoSvg } = await import('./topo.js');
    host.innerHTML = topoSvg({ seed: 11 });
    host.classList.add('is-ready');
  };
  (window.requestIdleCallback ?? ((cb) => setTimeout(cb, 200)))(paint);
}

/* =========================================================
   Mega menu: hover on pointer devices, click/keyboard everywhere
   ========================================================= */

function initMegaMenu() {
  const nav = document.querySelector('[data-mega-nav]');
  if (!nav) return;
  const toggles = [...nav.querySelectorAll('[data-mega-toggle]')];
  const canHover = matchMedia('(hover: hover) and (pointer: fine)').matches;
  let backdrop = null, openTimer, closeTimer;

  const panelOf = (btn) => document.getElementById(btn.getAttribute('aria-controls'));
  const current = () => toggles.find((b) => b.getAttribute('aria-expanded') === 'true');

  function open(btn) {
    const was = current();
    if (was === btn) return;
    if (was) close(was, { keepBackdrop: true });
    btn.setAttribute('aria-expanded', 'true');
    panelOf(btn).hidden = false;
    if (!backdrop) {
      backdrop = document.createElement('div');
      backdrop.className = 'mega-backdrop';
      backdrop.addEventListener('click', () => closeAll());
      document.body.append(backdrop);
    }
  }
  function close(btn, { keepBackdrop = false } = {}) {
    btn.setAttribute('aria-expanded', 'false');
    panelOf(btn).hidden = true;
    if (!keepBackdrop && backdrop) { backdrop.remove(); backdrop = null; }
  }
  function closeAll() { const b = current(); if (b) close(b); }

  toggles.forEach((btn, i) => {
    const item = btn.closest('.header__item');
    btn.addEventListener('click', () => {
      // With a mouse the dropdown opens on hover, so a click follows the menu item's own link.
      if (canHover && btn.dataset.href) { window.location.href = btn.dataset.href; return; }
      btn.getAttribute('aria-expanded') === 'true' ? close(btn) : open(btn);
    });
    btn.addEventListener('keydown', (e) => {
      if (e.key === 'ArrowDown') { e.preventDefault(); open(btn); panelOf(btn).querySelector('a')?.focus(); }
      if (e.key === 'ArrowRight' || e.key === 'ArrowLeft') {
        e.preventDefault();
        const next = toggles[(i + (e.key === 'ArrowRight' ? 1 : -1) + toggles.length) % toggles.length];
        next.focus();
        if (current()) open(next);
      }
    });
    if (canHover) {
      item.addEventListener('mouseenter', () => { clearTimeout(closeTimer); openTimer = setTimeout(() => open(btn), current() ? 0 : 90); });
      item.addEventListener('mouseleave', () => { clearTimeout(openTimer); closeTimer = setTimeout(() => { if (current() === btn) close(btn); }, 160); });
      panelOf(btn).addEventListener('mouseenter', () => clearTimeout(closeTimer));
    }
  });

  document.addEventListener('keydown', (e) => {
    if (e.key !== 'Escape') return;
    const b = current();
    if (b) { close(b); b.focus(); }
  });
  nav.addEventListener('focusout', (e) => {
    if (!nav.contains(e.relatedTarget)) closeAll();
  });
}
initMegaMenu();

/* ========================================================= */

document.querySelectorAll('[data-showcase]').forEach((root) => new ProductShowcase(root));
// Extra 3D models in the product media gallery use Shopify's hosted model-viewer
if (document.querySelector('[data-product-gallery] model-viewer')) {
  window.Shopify?.loadFeatures?.([{ name: 'model-viewer-ui', version: '1.0', onLoad: () => {} }]);
}

/* =========================================================
   Product cards: a video as the second media plays on hover
   ========================================================= */

/**
 * Card color dots: pick a color to see it on the card. Swaps the card's photo,
 * price and links to that color's variant without leaving the page.
 */
document.addEventListener('click', (e) => {
  const dot = e.target.closest('[data-card-swatch]');
  if (!dot) return;
  e.preventDefault();
  const card = dot.closest('.card-product');
  if (!card) return;
  card.querySelectorAll('[data-card-swatch]').forEach((d) => d.setAttribute('aria-pressed', String(d === dot)));
  const { url, image, srcset, price, compare } = dot.dataset;
  if (url) card.querySelectorAll('a[href]').forEach((a) => { a.href = url; });
  if (image) {
    const img = card.querySelector('.card-product__img:not(.card-product__img--hover)');
    if (img) { img.srcset = srcset || ''; img.src = image; }
    // the hover photo belongs to the first color, so hide it once another color is picked
    const hover = card.querySelector('.card-product__img--hover');
    if (hover) hover.hidden = true;
  }
  const box = card.querySelector('[data-price]');
  if (box && price) {
    box.querySelector('[data-price-now]').textContent = price;
    const was = box.querySelector('[data-price-was]');
    if (was) { was.textContent = compare || ''; was.hidden = !compare; }
    box.classList.toggle('price--sale', Boolean(compare));
  }
  const sale = card.querySelector('.badge--accent');
  if (sale) sale.hidden = !compare;
});

function initCardVideos(scope = document) {
  const still = matchMedia('(prefers-reduced-motion: reduce)').matches || theme.settings?.motion === false;
  scope.querySelectorAll('[data-card-video]').forEach((video) => {
    if (video.dataset.ready) return;
    video.dataset.ready = '1';
    const card = video.closest('.card-product');
    if (!card || still) return;
    const play = () => { video.preload = 'auto'; video.play().catch(() => {}); };
    const stop = () => { video.pause(); };
    card.addEventListener('pointerenter', play);
    card.addEventListener('pointerleave', stop);
    card.addEventListener('focusin', play);
    card.addEventListener('focusout', stop);
  });
}

initDrawer();
initCardVideos();
initSearchModal();
initFacets();
initTopo();

// Theme editor: re-initialise showcases when a section reloads
document.addEventListener('shopify:section:load', (e) => {
  e.target.querySelectorAll('[data-showcase]').forEach((root) => new ProductShowcase(root));
  initTopo();
  initCardVideos(e.target);
});

/* =========================================================
   Drop list pop-up (sections/newsletter-popup.liquid)
   Shown once to logged-out visitors after they scroll part-way down.
   ========================================================= */
const DROP_KEY = 'ovra-drop';
const dropState = () => { try { return JSON.parse(localStorage.getItem(DROP_KEY)) || {}; } catch { return {}; } };
const setDropState = (v) => { try { localStorage.setItem(DROP_KEY, JSON.stringify(v)); } catch { /* private mode */ } };

class DropPopup extends HTMLElement {
  connectedCallback() {
    this.querySelector('[data-drop-close]')?.addEventListener('click', () => this.close());
    this.addEventListener('keydown', (e) => { if (e.key === 'Escape') this.close(); });
    document.querySelectorAll('form[action*="/contact"]').forEach((f) => f.addEventListener('submit', () => {
      if (f.querySelector('[name="contact[tags]"][value*="newsletter"]')) setDropState({ joined: true });
    }));

    if (this.hasAttribute('data-design-mode')) {
      const mine = (e) => this.closest('.shopify-section')?.id === `shopify-section-${e.detail.sectionId}`;
      document.addEventListener('shopify:section:select', (e) => { if (mine(e)) this.open(); });
      document.addEventListener('shopify:section:deselect', (e) => { if (mine(e)) this.close(0); });
      return;
    }
    // After a sign-up the page reloads; keep the card up to show the result.
    if (this.querySelector('[data-drop-joined]')) { setDropState({ joined: true }); this.open(); setTimeout(() => this.close(0), 5000); return; }
    if (this.querySelector('[data-drop-error]')) { this.open(); return; }

    const state = dropState();
    if (state.joined || (state.snooze && Date.now() < state.snooze)) return;
    const depth = Number(this.dataset.depth || 50) / 100;
    const delay = Number(this.dataset.delay || 6) * 1000;
    const started = Date.now();
    const check = () => {
      const seen = (scrollY + innerHeight) / document.documentElement.scrollHeight;
      if (seen < depth || Date.now() - started < delay) return;
      removeEventListener('scroll', check);
      this.open();
    };
    addEventListener('scroll', check, { passive: true });
  }

  open() {
    this.hidden = false;
    requestAnimationFrame(() => this.classList.add('is-open'));
  }

  close(days) {
    const n = days ?? Number(this.dataset.snooze || 14);
    if (n > 0) setDropState({ ...dropState(), snooze: Date.now() + n * 864e5 });
    this.classList.remove('is-open');
    setTimeout(() => { this.hidden = true; }, 400);
  }
}
if (!customElements.get('drop-popup')) customElements.define('drop-popup', DropPopup);

/* =========================================================
   Image hero: keep the button on the same spot in the photo
   (e.g. just under the model's hands), whatever the screen crops.
   ========================================================= */
function placeImageHeroButtons() {
  document.querySelectorAll('.image-hero[data-img-w]').forEach((hero) => {
    const img = hero.querySelector('.image-hero__img');
    if (!img) return;
    const iw = +hero.dataset.imgW, ih = +hero.dataset.imgH;
    const W = hero.clientWidth, H = hero.clientHeight;
    const k = Math.max(W / iw, H / ih);
    const pos = getComputedStyle(img).objectPosition.split(' ').map((v) => parseFloat(v) / 100);
    const pct = parseFloat(getComputedStyle(hero).getPropertyValue('--ih-button-y')) / 100;
    if (Number.isNaN(pct)) return;
    const y = (H - ih * k) * (pos[1] ?? 0.5) + pct * ih * k;
    hero.style.setProperty('--ih-button-top', `${Math.round(Math.min(Math.max(y, 120), H - 72))}px`);
  });
}
if (document.querySelector('.image-hero[data-img-w]')) {
  const ro = new ResizeObserver(placeImageHeroButtons);
  document.querySelectorAll('.image-hero[data-img-w]').forEach((h) => ro.observe(h));
  addEventListener('load', placeImageHeroButtons);
}
document.addEventListener('shopify:section:load', placeImageHeroButtons);

/* ---------- Collection filter drawer: a <details> that opens as a side panel ---------- */
function initFilterDrawers() {
  document.querySelectorAll('[data-filter-drawer]:not([data-ready])').forEach((drawer) => {
    drawer.dataset.ready = '';
    const close = () => { drawer.open = false; drawer.querySelector('summary')?.focus(); };
    drawer.querySelector('[data-filter-close]')?.addEventListener('click', close);
    // a click on the dimmed backdrop (the details element itself, outside the panel) closes it
    drawer.addEventListener('click', (e) => { if (drawer.open && e.target === drawer) close(); });
    drawer.addEventListener('keydown', (e) => { if (e.key === 'Escape' && drawer.open) close(); });
    drawer.addEventListener('toggle', () => document.documentElement.classList.toggle('filter-open', drawer.open));
  });
}
initFilterDrawers();
document.addEventListener('shopify:section:load', initFilterDrawers);

/* ---------- Product photo rail: pick a thumbnail to show that photo on the stage ---------- */
function initMediaRails() {
  document.querySelectorAll('[data-media-rail]:not([data-ready])').forEach((rail) => {
    rail.dataset.ready = '';
    const root = rail.closest('[data-showcase]') || rail.parentElement;
    const thumbs = [...rail.querySelectorAll('.hero__thumb')];
    const list = rail.querySelector('.hero__thumbs');
    if (!thumbs.some((t) => t.getAttribute('aria-current') === 'true')) thumbs[0]?.setAttribute('aria-current', 'true');
    const current = () => Math.max(0, thumbs.findIndex((t) => t.getAttribute('aria-current') === 'true'));
    const reveal = (thumb) => {
      if (!list || list.scrollHeight <= list.clientHeight + 1) return;
      const li = thumb.parentElement;
      const top = li.offsetTop - list.offsetTop;
      if (top < list.scrollTop + 20 || top + li.offsetHeight > list.scrollTop + list.clientHeight - 20) {
        list.scrollTo({ top: top - (list.clientHeight - li.offsetHeight) / 2, behavior: 'smooth' });
      }
    };
    const show = (i) => {
      const thumb = thumbs[(i + thumbs.length) % thumbs.length];
      thumbs.forEach((t) => t.removeAttribute('aria-current'));
      thumb.setAttribute('aria-current', 'true');
      reveal(thumb);
      const img = root?.querySelector('.showcase__stage .turntable__image');
      if (!img || img.currentSrc === thumb.dataset.mediaSrc) return;
      const stage = img.closest('.showcase__stage');
      img.classList.add('is-swapping');
      const next = new Image();
      next.srcset = thumb.dataset.mediaSrcset;
      next.sizes = img.sizes;
      next.src = thumb.dataset.mediaSrc;
      // On-model photos (alt text with #photo) fill the whole panel; cut-out product shots float on it
      const swap = () => { img.srcset = next.srcset; img.src = next.src; stage?.classList.toggle('is-photo', 'mediaPhoto' in thumb.dataset); img.classList.remove('is-swapping'); };
      next.decode ? next.decode().then(swap, swap) : (next.onload = swap);
    };
    thumbs.forEach((t, i) => t.addEventListener('click', () => show(i)));
    rail.querySelector('[data-media-prev]')?.addEventListener('click', () => show(current() - 1));
    rail.querySelector('[data-media-next]')?.addEventListener('click', () => show(current() + 1));
    rail.addEventListener('keydown', (e) => {
      if (e.key === 'ArrowDown' || e.key === 'ArrowRight') { e.preventDefault(); show(current() + 1); thumbs[current()].focus(); }
      if (e.key === 'ArrowUp' || e.key === 'ArrowLeft') { e.preventDefault(); show(current() - 1); thumbs[current()].focus(); }
    });
  });
}
initMediaRails();
document.addEventListener('shopify:section:load', initMediaRails);

/* Model cards: arrow buttons step the row one card at a time; hidden when everything fits */
function initCardScrollers(scope = document) {
  scope.querySelectorAll('[data-card-scroller]').forEach((root) => {
    if (root.dataset.ready) return;
    root.dataset.ready = '1';
    const track = root.querySelector('[data-card-track]');
    const prev = root.querySelector('[data-card-prev]');
    const next = root.querySelector('[data-card-next]');
    if (!track || !prev || !next) return;
    const step = () => {
      const card = track.firstElementChild;
      const gap = parseFloat(getComputedStyle(track).columnGap) || 0;
      return card ? card.getBoundingClientRect().width + gap : track.clientWidth;
    };
    const update = () => {
      const overflow = track.scrollWidth - track.clientWidth > 2;
      prev.hidden = next.hidden = !overflow;
      prev.disabled = track.scrollLeft <= 2;
      next.disabled = track.scrollLeft >= track.scrollWidth - track.clientWidth - 2;
    };
    prev.addEventListener('click', () => track.scrollBy({ left: -step() }));
    next.addEventListener('click', () => track.scrollBy({ left: step() }));
    track.addEventListener('scroll', update, { passive: true });
    window.addEventListener('resize', update);
    update();
  });
}
initCardScrollers();
document.addEventListener('shopify:section:load', (e) => initCardScrollers(e.target));
