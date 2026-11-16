/* =========================================================
   Clothing rail
   Garments hang side-on. Each one turns toward the viewer by how close the
   pointer (or keyboard focus) is, so running along the rail fans them open.
   Picking a hanger lifts it and flips it to the back view.
   ========================================================= */

const reduce = matchMedia('(prefers-reduced-motion: reduce)');
const fine = matchMedia('(hover: hover) and (pointer: fine)');
const REACH = 120; // px either side of the pointer that a garment still reacts to

class ClothingRail extends HTMLElement {
  connectedCallback() {
    this.list = this.querySelector('[data-rail-list]');
    this.items = [...this.querySelectorAll('[data-rail-item]')];
    if (!this.list || !this.items.length) return;
    this.hint = this.querySelector('[data-rail-hint]');
    this.panel = this.querySelector('[data-rail-product]');
    this.titleEl = this.querySelector('[data-rail-title]');
    this.descEl = this.querySelector('[data-rail-desc]');
    this.priceEl = this.querySelector('[data-rail-price]');
    this.cta = this.querySelector('[data-rail-cta]');
    this.selected = null;
    this.focusX = null;
    this.target = this.items.map(() => 0);
    this.value = this.items.map(() => 0);
    this.classList.add('is-enhanced');

    if (fine.matches) {
      this.list.addEventListener('pointermove', (e) => this.aim(e.clientX));
      this.list.addEventListener('pointerleave', () => this.aim(null));
    }
    this.all = [...this.items];
    this.all.forEach((item) => {
      const idx = () => this.items.indexOf(item);
      item.addEventListener('click', () => { if (idx() > -1) this.pick(idx()); });
      item.addEventListener('focus', () => { if (idx() > -1) this.aimAt(idx()); });
      item.addEventListener('blur', () => { if (!this.list.contains(document.activeElement)) this.aim(null); });
      item.addEventListener('keydown', (e) => { if (idx() > -1) this.onKey(e, idx()); });
      if (!reduce.matches) item.addEventListener('pointerenter', () => this.swing(item));
    });
    // a filter on the page hid or showed some garments: rebuild the rail from what's visible
    this.addEventListener('rail:refresh', () => this.refresh());
    this.aim(null);
  }

  refresh() {
    if (this.selected != null) this.pick(this.selected);
    this.items = this.all.filter((el) => !el.hidden && !el.hasAttribute('data-ff-hidden'));
    this.all.forEach((el) => { el.tabIndex = -1; el.style.setProperty('--f', 0); });
    if (this.items[0]) this.items[0].tabIndex = 0;
    this.target = this.items.map(() => 0);
    this.value = this.items.map(() => 0);
    this.list.scrollLeft = 0;
    this.aim(null);
  }

  /** Point the rail at a screen x position (null = nobody near). */
  aim(x) {
    this.pointerX = x;
    this.items.forEach((item, i) => {
      let f = 0;
      if (x != null) {
        const r = item.getBoundingClientRect();
        const d = (r.left + r.width / 2 - x) / REACH;
        f = Math.exp(-d * d * 1.6);
      }
      if (this.selected === i) f = 1;
      this.target[i] = f;
    });
    this.animate();
  }

  aimAt(i) {
    const r = this.items[i].getBoundingClientRect();
    this.aim(r.left + r.width / 2);
  }

  /** Closed garments squeeze together so the opened ones always fit the rail. */
  fit() {
    if (!fine.matches) return;
    const cs = getComputedStyle(this);
    const min = parseFloat(cs.getPropertyValue('--rail-min')) || 64;
    const grow = parseFloat(cs.getPropertyValue('--rail-grow')) || 180;
    const pad = parseFloat(getComputedStyle(this.list).paddingLeft) * 2 || 0;
    const room = this.list.clientWidth - pad - 24;
    const open = this.value.reduce((a, v) => a + v, 0) * grow;
    const sq = Math.min(1, Math.max(0.5, (room - open) / (this.items.length * min)));
    this.list.style.setProperty('--sq', sq.toFixed(3));
  }

  animate() {
    if (reduce.matches) {
      this.target.forEach((t, i) => { this.value[i] = t; this.items[i].style.setProperty('--f', t.toFixed(3)); });
      this.fit();
      return;
    }
    if (this.raf) return;
    const step = () => {
      let moving = false;
      this.target.forEach((t, i) => {
        const v = this.value[i] + (t - this.value[i]) * 0.18;
        this.value[i] = Math.abs(t - v) < 0.002 ? t : v;
        if (this.value[i] !== t) moving = true;
        this.items[i].style.setProperty('--f', this.value[i].toFixed(3));
      });
      this.fit();
      this.raf = moving ? requestAnimationFrame(step) : null;
    };
    this.raf = requestAnimationFrame(step);
  }

  /** A small pendulum swing when the pointer brushes a hanger. */
  swing(item) {
    item.classList.remove('is-swinging');
    void item.offsetWidth;
    item.classList.add('is-swinging');
  }

  pick(i) {
    const item = this.items[i];
    const same = this.selected === i;
    this.items.forEach((el) => { el.classList.remove('is-picked'); el.setAttribute('aria-selected', 'false'); });
    this.selected = same ? null : i;
    if (!same) {
      item.classList.add('is-picked');
      item.setAttribute('aria-selected', 'true');
      if (!fine.matches) item.scrollIntoView({ behavior: reduce.matches ? 'auto' : 'smooth', block: 'nearest', inline: 'center' });
    }
    this.showDetails(same ? null : item);
    if (fine.matches && this.pointerX != null) this.aim(this.pointerX); else this.aimAt(i);
  }

  showDetails(item) {
    if (!this.panel) return;
    if (!item) {
      this.panel.hidden = true;
      if (this.hint) this.hint.hidden = false;
      if (this.cta) {
        this.cta.href = this.cta.dataset.defaultHref;
        if (this.cta.dataset.defaultLabel) this.cta.textContent = this.cta.dataset.defaultLabel;
      }
      return;
    }
    this.titleEl.textContent = item.dataset.title;
    this.descEl.textContent = item.dataset.desc;
    this.descEl.hidden = !item.dataset.desc;
    this.priceEl.textContent = item.dataset.price;
    this.panel.hidden = false;
    if (this.hint) this.hint.hidden = true;
    if (this.cta && item.dataset.url) this.cta.href = item.dataset.url;
    if (this.cta?.dataset.pickedLabel) {
      this.cta.dataset.defaultLabel ??= this.cta.textContent;
      this.cta.textContent = this.cta.dataset.pickedLabel;
    }
  }

  onKey(e, i) {
    const keys = { ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1 };
    if (e.key in keys || e.key === 'Home' || e.key === 'End') {
      e.preventDefault();
      const n = this.items.length;
      const j = e.key === 'Home' ? 0 : e.key === 'End' ? n - 1 : Math.min(n - 1, Math.max(0, i + keys[e.key]));
      this.items[i].tabIndex = -1;
      this.items[j].tabIndex = 0;
      this.items[j].focus();
      this.items[j].scrollIntoView({ block: 'nearest', inline: 'nearest' });
    } else if (e.key === 'Enter' || e.key === ' ') {
      e.preventDefault();
      this.pick(i);
    } else if (e.key === 'Escape' && this.selected != null) {
      this.pick(this.selected);
    }
  }
}

if (!customElements.get('clothing-rail')) customElements.define('clothing-rail', ClothingRail);
