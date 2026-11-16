import { blendAt, dragToDegrees, wrap } from './ovra-utils.js';

const reducedMotion = matchMedia('(prefers-reduced-motion: reduce)');
const motionAllowed = () => !reducedMotion.matches && window.theme?.settings?.motion !== false;

/**
 * <ovra-turntable>
 * Drives the auto-rotation for all three modes rendered by snippets/turntable.liquid:
 *   model  -> Shopify <model-viewer> with auto-rotate
 *   frames -> 360° photo sequence, auto-advancing, drag/arrow keys to scrub
 *   sway   -> CSS animation, toggled with a class
 * Every mode has a visible pause control (WCAG 2.2.2) and starts paused for
 * visitors who prefer reduced motion. Off-screen turntables stop rendering.
 */
class OvraTurntable extends HTMLElement {
  connectedCallback() {
    this.mode = this.dataset.mode;
    this.speed = Number(this.dataset.speed) || 30;
    this.angle = 0;
    this.userPaused = false;
    this.visible = true;
    this.toggle = this.querySelector('[data-turntable-toggle]');
    this.toggleLabel = this.querySelector('[data-toggle-label]');

    if (this.mode === 'model') this.setupModel();
    if (this.mode === 'frames') this.setupFrames();

    this.toggle?.addEventListener('click', () => {
      this.userPaused = !this.isPaused();
      this.sync();
    });

    this.io = new IntersectionObserver(([entry]) => {
      this.visible = entry.isIntersecting;
      this.sync();
    });
    this.io.observe(this);

    this.onMotionChange = () => this.sync();
    reducedMotion.addEventListener?.('change', this.onMotionChange);
    this.sync();
  }

  disconnectedCallback() {
    this.io?.disconnect();
    cancelAnimationFrame(this.raf);
    reducedMotion.removeEventListener?.('change', this.onMotionChange);
  }

  /** Paused by the visitor, or by their reduced-motion preference. */
  isPaused() {
    return this.userPaused || !motionAllowed();
  }

  /** Hidden slides (other hero slides) should also stop. */
  isRunning() {
    return !this.isPaused() && this.visible && !this.closest('[hidden]');
  }

  sync() {
    const running = this.isRunning();
    this.classList.toggle('is-paused', !running);
    if (this.toggle) {
      const paused = this.isPaused();
      this.toggle.setAttribute('aria-pressed', String(paused));
      if (this.toggleLabel) {
        this.toggleLabel.textContent = paused ? window.theme?.strings?.play ?? 'Play rotation' : window.theme?.strings?.pause ?? 'Pause rotation';
      }
    }

    if (this.mode === 'model' && this.viewer) {
      if (running) this.viewer.setAttribute('auto-rotate', '');
      else this.viewer.removeAttribute('auto-rotate');
    }
    if (this.mode === 'frames') {
      cancelAnimationFrame(this.raf);
      if (running) this.loop();
      else this.paint();
    }
  }

  /* ---------- 3D model ---------- */

  setupModel() {
    const ready = () => {
      this.viewer = this.querySelector('model-viewer');
      if (!this.viewer) return;
      this.viewer.setAttribute('rotation-per-second', `${this.speed}deg`);
      this.viewer.addEventListener('load', () => this.classList.add('is-loaded'), { once: true });
      this.sync();
    };

    // Shopify serves model-viewer through its feature loader (hosted on Shopify's CDN).
    // No third-party fallback: if the feature can't load, the poster image stays visible.
    if (customElements.get('model-viewer')) return ready();
    customElements.whenDefined('model-viewer').then(ready);
    window.Shopify?.loadFeatures?.([{ name: 'model-viewer-ui', version: '1.0', onLoad: () => {} }]);
  }

  /* ---------- 360° photo sequence ---------- */

  setupFrames() {
    this.stage = this.querySelector('[data-frames-stage]');
    this.allFrames = [...this.querySelectorAll('[data-frame]')];
    this.groups = groupFrames(this.allFrames);
    this.current = -1;
    // Start on the colorway that's already selected in the form, if it has a set
    const selected = [...(this.closest('[data-showcase]')?.querySelectorAll('input[data-option-position]:checked, select[data-option-position]') ?? [])]
      .map((el) => el.value.toLowerCase());
    this.useGroup(selected.find((v) => this.groups.has(v)) ?? this.groups.keys().next().value);

    // Colorway picked in the product form -> show that colorway's 360° set
    this.closest('[data-showcase]')?.addEventListener('ovra:variant', (e) => {
      const values = (e.detail?.variant?.options ?? []).map((v) => String(v).toLowerCase());
      const match = values.find((v) => this.groups.has(v));
      if (match) this.useGroup(match);
    });


    let startX = null, startAngle = 0;
    this.stage.addEventListener('pointerdown', (e) => {
      startX = e.clientX;
      startAngle = this.angle;
      this.dragging = true;
      this.stage.setPointerCapture(e.pointerId);
      this.classList.add('is-dragging');
    });
    this.stage.addEventListener('pointermove', (e) => {
      if (startX === null) return;
      this.angle = startAngle - dragToDegrees(e.clientX - startX, this.stage.clientWidth);
      this.paint();
    });
    const end = () => {
      startX = null;
      this.dragging = false;
      this.classList.remove('is-dragging');
      this.paint(); // settle on a sharp frame if the spin is paused
    };
    this.stage.addEventListener('pointerup', end);
    this.stage.addEventListener('pointercancel', end);

    // Keyboard: arrows step one frame; this also pauses auto-rotation
    this.stage.addEventListener('keydown', (e) => {
      const step = { ArrowLeft: -1, ArrowRight: 1 }[e.key];
      if (!step) return;
      e.preventDefault();
      e.stopPropagation();
      this.userPaused = true;
      this.angle += step * (360 / this.count);
      this.paint();
      this.sync();
    });
  }

  loop() {
    let last = performance.now();
    const tick = (now) => {
      const dt = Math.min(64, now - last) / 1000;
      last = now;
      if (!this.dragging && this.framesReady !== false) {
        this.angle = wrap(this.angle + this.speed * dt, 360);
        this.paint();
      }
      this.raf = requestAnimationFrame(tick);
    };
    this.raf = requestAnimationFrame(tick);
  }

  useGroup(key) {
    const next = this.groups.get(key) ?? this.allFrames;
    if (next === this.frames) return;
    this.frames?.[this.current]?.classList.remove('is-active');
    this.blendEl?.classList.remove('is-blend');
    this.blendEl?.style.removeProperty('opacity');
    this.blendEl = null;
    this.frames = next;
    this.count = next.length;
    this.current = -1;
    next.forEach((img) => { if (!img.dataset.src) img.setAttribute('loading', 'eager'); });
    this.loadDeferred(next);
    this.paint(); // keep the same viewing angle
  }

  /**
   * Frames after the first ship without a real src (data-src / data-srcset) so they don't
   * compete with the page's first paint. Fetch them once the page has loaded, and only start
   * turning when they're all decoded, so the spin is as smooth as before.
   */
  loadDeferred(list) {
    const pending = list.filter((img) => img.dataset.src);
    if (!pending.length) { this.framesReady = true; return; }
    this.framesReady = false;
    const fetchAll = () => {
      pending.forEach((img) => {
        if (img.dataset.sizes) img.sizes = img.dataset.sizes;
        if (img.dataset.srcset) img.srcset = img.dataset.srcset;
        img.src = img.dataset.src;
        img.loading = 'eager';
        delete img.dataset.src;
      });
      const decoded = Promise.all(pending.map((img) => img.decode().catch(() => {})));
      const timeout = new Promise((resolve) => setTimeout(resolve, 12000));
      Promise.race([decoded, timeout]).then(() => { this.framesReady = true; });
    };
    if (document.readyState === 'complete') setTimeout(fetchAll, 0);
    else window.addEventListener('load', () => setTimeout(fetchAll, 0), { once: true });
  }

  /** Show the frame for the current angle, crossfading into the next one. */
  paint() {
    if (!this.frames?.length) return;
    let { a, b, t } = blendAt(this.angle, this.count);
    // Paused or idle: snap to the nearest sharp frame. Moving: blend neighbours continuously.
    const moving = this.dragging || this.isRunning();
    if (!moving) { if (t >= 0.5) a = b; t = 0; }
    // Short crossfade around the midpoint only: softens the frame step without
    // ghosting two silhouettes (doubled sole/toe edges) for most of the turn.
    const s = Math.min(1, Math.max(0, (t - 0.35) / 0.3));
    const w = s * s * (3 - 2 * s);
    if (this.blendEl && (this.blendEl !== this.frames[b] || w === 0)) {
      this.blendEl.classList.remove('is-blend');
      this.blendEl.style.removeProperty('opacity');
      this.blendEl = null;
    }
    this.show(a);
    const next = this.frames[b];
    if (next && b !== a && w > 0.02) {
      next.classList.add('is-blend');
      next.style.opacity = w.toFixed(3);
      this.blendEl = next;
    }
  }

  show(i) {
    if (i === this.current) return;
    this.frames[this.current]?.classList.remove('is-active');
    // The first frame arrives already visible in the HTML; hand it over on the first paint.
    if (this.current === -1) this.allFrames?.forEach((f) => f.classList.remove('is-active'));
    this.frames[i]?.classList.add('is-active');
    this.frames[i]?.classList.remove('is-blend');
    this.frames[i]?.style.removeProperty('opacity');
    this.current = i;
  }
}

/** Split frames into colour groups by data-group ('' = ungrouped). Ungrouped frames join every group. */
function groupFrames(frames) {
  const groups = new Map();
  const shared = frames.filter((f) => !f.dataset.group);
  for (const f of frames) {
    const g = f.dataset.group;
    if (!g) continue;
    if (!groups.has(g)) groups.set(g, []);
    groups.get(g).push(f);
  }
  if (!groups.size) groups.set('', frames);
  else for (const list of groups.values()) list.push(...shared);
  return groups;
}

/**
 * <ovra-hero>
 * Slide switching for the homepage hero: rail thumbnails, chevrons, arrow keys,
 * swipe, and optional auto-advance that stops on hover/focus/reduced motion.
 */
class OvraHero extends HTMLElement {
  connectedCallback() {
    this.slides = [...this.querySelectorAll('[data-slide]')];
    if (this.slides.length < 2) return;
    this.index = 0;
    this.thumbs = [...this.querySelectorAll('[data-hero-goto]')];
    this.pagerItems = [...this.querySelectorAll('.hero__pager li')];
    this.fill = this.querySelector('[data-hero-fill]');
    this.status = this.querySelector('[data-hero-status]');

    this.querySelector('[data-hero-prev]')?.addEventListener('click', () => this.go(this.index - 1, true));
    this.querySelector('[data-hero-next]')?.addEventListener('click', () => this.go(this.index + 1, true));
    this.thumbs.forEach((t) => t.addEventListener('click', () => this.go(Number(t.dataset.heroGoto), true)));

    this.querySelector('.hero__rail')?.addEventListener('keydown', (e) => {
      const dir = { ArrowDown: 1, ArrowRight: 1, ArrowUp: -1, ArrowLeft: -1 }[e.key];
      if (!dir) return;
      e.preventDefault();
      this.go(this.index + dir, true);
      this.thumbs[this.index]?.focus();
    });

    // Scroll over the rail to move through it, one option per wheel notch or swipe.
    // At either end the page scrolls as normal, so the rail never traps the cursor.
    const rail = this.querySelector('.hero__rail');
    let wheelSum = 0, wheelLock = 0;
    rail?.addEventListener('wheel', (e) => {
      const dy = Math.abs(e.deltaY) >= Math.abs(e.deltaX) ? e.deltaY : e.deltaX;
      if (!dy) return;
      const dir = dy > 0 ? 1 : -1;
      const thumbs = [...rail.querySelectorAll('.hero__thumb')].filter((t) => !t.closest('li')?.hidden);
      const at = thumbs.findIndex((t) => t.getAttribute('aria-current') === 'true');
      if (at < 0 || at + dir < 0 || at + dir >= thumbs.length) { wheelSum = 0; return; }
      e.preventDefault();
      if (Math.sign(wheelSum) !== dir) wheelSum = 0;
      wheelSum += dy * (e.deltaMode === 1 ? 33 : 1);
      const now = performance.now();
      if (Math.abs(wheelSum) < 40 || now < wheelLock) return;
      wheelSum = 0;
      wheelLock = now + 260;
      rail.querySelector(dir > 0 ? '.hero__chev:last-of-type' : '.hero__chev:first-of-type')?.click();
    }, { passive: false });

    // The numbers and the bar under the stage jump straight to a slide.
    this.querySelector('.hero__pager')?.addEventListener('click', (e) => {
      if (e.target.closest('button')) return;
      const shown = this.pagerItems.filter((li) => !li.hidden);
      let li = e.target.closest('li');
      if (!li && shown.length) {
        const r = e.currentTarget.getBoundingClientRect();
        li = shown[Math.min(shown.length - 1, Math.max(0, Math.floor(((e.clientX - r.left) / r.width) * shown.length)))];
      }
      const i = this.pagerItems.indexOf(li);
      if (i >= 0) this.go(i, true);
    });

    let startX = null;
    this.addEventListener('pointerdown', (e) => {
      if (e.pointerType !== 'mouse' && !e.target.closest('model-viewer, [data-frames-stage], form')) startX = e.clientX;
    });
    this.addEventListener('pointerup', (e) => {
      if (startX === null) return;
      const dx = e.clientX - startX;
      startX = null;
      if (Math.abs(dx) > 50) this.go(this.index + (dx < 0 ? 1 : -1), true);
    });

    // Optional auto-advance
    this.autoplay = this.dataset.autoplay === 'true';
    this.interval = Number(this.dataset.interval) || 7000;
    if (this.autoplay) {
      const stop = () => { this.hold = true; };
      const resume = () => { this.hold = false; };
      this.addEventListener('mouseenter', stop);
      this.addEventListener('mouseleave', resume);
      this.addEventListener('focusin', stop);
      this.addEventListener('focusout', resume);
      this.timer = setInterval(() => {
        if (!this.hold && motionAllowed() && document.visibilityState === 'visible') this.go(this.index + 1, false);
      }, this.interval);
    }
  }

  disconnectedCallback() {
    clearInterval(this.timer);
  }

  // A long rail shows four options at a time; keep the chosen one in view.
  revealThumb(i) {
    const list = this.querySelector('.hero__thumbs');
    const li = this.thumbs[i]?.closest('li');
    if (!list || !li || list.scrollHeight <= list.clientHeight + 1 && list.scrollWidth <= list.clientWidth + 1) return;
    const box = list.getBoundingClientRect(), r = li.getBoundingClientRect();
    if (r.top < box.top || r.bottom > box.bottom || r.left < box.left || r.right > box.right) {
      list.scrollTo({
        top: li.offsetTop - list.clientHeight / 2 + li.clientHeight / 2,
        left: li.offsetLeft - list.clientWidth / 2 + li.clientWidth / 2,
        behavior: motionAllowed() ? 'smooth' : 'auto',
      });
    }
  }

  go(i, fromUser) {
    const next = wrap(i, this.slides.length);
    if (next === this.index) return;
    const dir = next > this.index ? 1 : -1;
    this.slides[this.index].hidden = true;
    const slide = this.slides[next];
    slide.hidden = false;
    slide.dataset.dir = String(dir);
    slide.classList.remove('is-entering');
    void slide.offsetWidth;
    slide.classList.add('is-entering');
    this.index = next;

    this.thumbs.forEach((t, n) => (n === next ? t.setAttribute('aria-current', 'true') : t.removeAttribute('aria-current')));
    this.pagerItems.forEach((li, n) => li.classList.toggle('is-active', n === next));
    this.fill?.style.setProperty('--progress', String((next + 1) / this.slides.length));
    this.revealThumb(next);

    // Wake the newly visible turntable, rest the others
    this.querySelectorAll('ovra-turntable').forEach((t) => t.sync?.());

    if (fromUser && this.status) {
      const title = slide.querySelector('.showcase__title')?.textContent.replace(/\s+/g, ' ').trim() ?? '';
      this.status.textContent = `${title} (${next + 1}/${this.slides.length})`;
    }
    this.dispatchEvent(new CustomEvent('hero:change', { detail: { index: next }, bubbles: true }));
  }
}

if (!customElements.get('ovra-turntable')) customElements.define('ovra-turntable', OvraTurntable);
if (!customElements.get('ovra-hero')) customElements.define('ovra-hero', OvraHero);
