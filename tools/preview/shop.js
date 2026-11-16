/* Preview only (not part of the theme): stands in for what Shopify provides on a live store.
   - a cart kept in this browser (localStorage) behind the same /cart/add.js and /cart.js calls the theme makes
   - search, log in / create account, cart, checkout and account pages
   - the "Join the drop list" pop-up on the homepage
   Nothing here is sent anywhere, and passwords are never stored. */
(() => {
  const LS = {
    get(k, d) { try { const v = JSON.parse(localStorage.getItem(k)); return v ?? d; } catch { return d; } },
    set(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch { /* private mode */ } },
    del(k) { try { localStorage.removeItem(k); } catch { /* ignore */ } },
  };
  const money = (c) => '$' + (c / 100).toFixed(2).replace(/\B(?=(\d{3})+(?!\d))/g, ',');
  const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const $ = (sel, root = document) => root.querySelector(sel);

  /* ---------- cart + customer ---------- */
  const cart = {
    items: () => LS.get('ovra-cart', []),
    save(items) { LS.set('ovra-cart', items); paintCount(); },
    count() { return this.items().reduce((n, i) => n + i.qty, 0); },
    subtotal() { return this.items().reduce((n, i) => n + i.qty * i.price, 0); },
  };
  const user = { get: () => LS.get('ovra-user', null), set: (u) => LS.set('ovra-user', u), clear: () => LS.del('ovra-user') };
  window.OVRA_SHOP = { cart, user, money };

  function paintCount() {
    const n = cart.count();
    document.querySelectorAll('[data-cart-count]').forEach((el) => { el.textContent = n; el.classList.toggle('is-empty', n === 0); });
  }

  function imageFor(productId) {
    const script = [...document.querySelectorAll('[data-product-json]')].find((s) => JSON.parse(s.textContent).id === productId);
    const scope = script?.closest('.hero__slide, .showcase, article, section') || document;
    const img = scope.querySelector('.turntable__image, .turntable__frame, img');
    return img ? img.getAttribute('src') : '';
  }

  const realFetch = window.fetch.bind(window);
  window.fetch = async (url, opts) => {
    const u = String(url);
    if (u.startsWith('/cart/add')) {
      const id = opts.body.get('id');
      const qty = Math.max(1, Number(opts.body.get('quantity')) || 1);
      const all = [...document.querySelectorAll('[data-product-json]')].map((s) => JSON.parse(s.textContent));
      const product = all.find((p) => p.variants.some((v) => String(v.id) === String(id)));
      const variant = product?.variants.find((v) => String(v.id) === String(id));
      if (!variant?.available) return new Response(JSON.stringify({ status: 422, description: 'That size is sold out.' }), { status: 422 });
      const items = cart.items();
      const line = items.find((i) => i.id === variant.id);
      if (line) line.qty += qty;
      else items.push({ id: variant.id, title: product.title.replace(/\s+—\s+.*$/, ''), color: variant.options[0], size: variant.options[1],
        price: variant.price, image: imageFor(product.id), url: location.pathname.split('/').pop() + location.search, qty });
      cart.save(items);
      return new Response(JSON.stringify({ product_title: product.title, variant_title: variant.options.join(' / ') }));
    }
    if (/(^|\/)cart(\.html)?\.js/.test(u)) return new Response(JSON.stringify({ item_count: cart.count() }));
    return realFetch(url, opts);
  };

  /* ---------- dialogs ---------- */
  function dialog(id, label, inner) {
    let d = document.getElementById(id);
    if (!d) {
      d = document.createElement('dialog');
      d.id = id; d.className = 'shop-dialog'; d.setAttribute('aria-label', label);
      d.addEventListener('click', (e) => { if (e.target === d) d.close(); });
      document.body.append(d);
    }
    d.innerHTML = `<button type="button" class="shop-dialog__close icon-button" aria-label="Close" data-close>&times;</button>${inner}`;
    d.querySelector('[data-close]').addEventListener('click', () => d.close());
    return d;
  }

  /* ---------- search ---------- */
  let index;
  const loadIndex = () => index || (index = new Promise((res) => {
    if (window.OVRA_SEARCH) return res(window.OVRA_SEARCH);
    const s = document.createElement('script'); s.src = 'assets/search-index.js';
    s.onload = () => res(window.OVRA_SEARCH || []); s.onerror = () => res([]); document.head.append(s);
  }));
  const match = (list, q) => {
    const words = q.toLowerCase().split(/\s+/).filter(Boolean);
    if (!words.length) return [];
    return list.filter((p) => words.every((w) => p.k.includes(w)));
  };
  const resultCard = (p) => `<li class="search-hit"><a href="${p.u}"><img src="${p.i}" alt="" width="64" height="64" loading="lazy">
    <span><span class="search-hit__title">${esc(p.t)}</span><span class="search-hit__meta">${esc(p.c)} · ${money(p.p)}</span></span></a></li>`;

  function openSearch() {
    const d = dialog('SearchDialog', 'Search', `
      <form class="search-dialog__form" action="search.html" role="search">
        <label class="visually-hidden" for="SearchDialogInput">Search</label>
        <input id="SearchDialogInput" name="q" type="search" placeholder="Search hoodies, sneakers, caps…" autocomplete="off">
        <button class="button button--solid" type="submit">Search</button>
      </form>
      <p class="search-dialog__hint" data-hint>Popular: <a href="search.html?q=hoodie">Hoodie</a> · <a href="search.html?q=puffer">Puffer</a> · <a href="search.html?q=white">White sneakers</a> · <a href="search.html?q=cap">Caps</a></p>
      <ul class="search-dialog__results" data-results aria-live="polite"></ul>
      <p data-more></p>`);
    d.classList.add('shop-dialog--search');
    const input = $('input', d), out = $('[data-results]', d), more = $('[data-more]', d), hint = $('[data-hint]', d);
    let t;
    input.addEventListener('input', () => {
      clearTimeout(t);
      t = setTimeout(async () => {
        const q = input.value.trim(), hits = match(await loadIndex(), q);
        hint.hidden = !!q;
        out.innerHTML = hits.slice(0, 6).map(resultCard).join('') || (q ? `<li class="search-dialog__none">No results for “${esc(q)}”.</li>` : '');
        more.innerHTML = hits.length > 6 ? `<a class="link-arrow" href="search.html?q=${encodeURIComponent(q)}">See all ${hits.length} results</a>` : '';
      }, 120);
    });
    loadIndex();
    d.showModal(); input.focus();
  }

  /* ---------- log in / create account ---------- */
  const authForms = (mode) => `
    <div class="auth" data-auth>
      <div class="auth__tabs" role="tablist">
        <button type="button" role="tab" aria-selected="${mode === 'login'}" data-mode="login">Log in</button>
        <button type="button" role="tab" aria-selected="${mode === 'register'}" data-mode="register">Create account</button>
      </div>
      <form class="auth__form" data-form="login"${mode === 'login' ? '' : ' hidden'} novalidate>
        <h2 class="auth__title">Welcome back</h2>
        <label class="field">Email<input name="email" type="email" autocomplete="email" required></label>
        <label class="field">Password<input name="password" type="password" autocomplete="current-password" required minlength="5"></label>
        <button type="button" class="button-link auth__forgot" data-forgot>Forgot your password?</button>
        <p class="form-error" data-error role="alert"></p>
        <button class="button button--solid auth__submit">Log in</button>
      </form>
      <form class="auth__form" data-form="register"${mode === 'register' ? '' : ' hidden'} novalidate>
        <h2 class="auth__title">Create your account</h2>
        <p class="auth__lede">Faster checkout, order tracking and early access to drops.</p>
        <div class="auth__row"><label class="field">First name<input type="text" name="first" autocomplete="given-name" required></label>
          <label class="field">Last name<input type="text" name="last" autocomplete="family-name" required></label></div>
        <label class="field">Email<input name="email" type="email" autocomplete="email" required></label>
        <label class="field">Password<input name="password" type="password" autocomplete="new-password" required minlength="5"></label>
        <label class="field field--check"><input name="news" type="checkbox" checked> Email me about new drops</label>
        <p class="form-error" data-error role="alert"></p>
        <button class="button button--solid auth__submit">Create account</button>
      </form>
      <p class="auth__note">Preview store: any email and password will sign you in. Nothing is sent anywhere and passwords are never saved.</p>
    </div>`;

  function wireAuth(root, done) {
    root.querySelectorAll('[data-mode]').forEach((b) => b.addEventListener('click', () => {
      root.querySelectorAll('[data-mode]').forEach((x) => x.setAttribute('aria-selected', String(x === b)));
      root.querySelectorAll('[data-form]').forEach((f) => { f.hidden = f.dataset.form !== b.dataset.mode; });
      root.querySelector(`[data-form="${b.dataset.mode}"] input`)?.focus();
    }));
    root.querySelector('[data-forgot]')?.addEventListener('click', (e) => {
      const err = e.target.closest('form').querySelector('[data-error]');
      err.textContent = 'On a live store this sends a reset link to your email.';
    });
    root.querySelectorAll('[data-form]').forEach((form) => form.addEventListener('submit', (e) => {
      e.preventDefault();
      const err = form.querySelector('[data-error]'), bad = [...form.elements].find((el) => el.willValidate && !el.checkValidity());
      if (bad) { err.textContent = bad.type === 'email' ? 'Enter a valid email address.' : bad.type === 'password' ? 'Use at least 5 characters for the password.' : 'Fill in every field.'; bad.focus(); return; }
      const f = new FormData(form), email = String(f.get('email')).trim();
      const known = LS.get('ovra-known', {});
      const first = f.get('first') || known[email]?.first || email.split('@')[0].replace(/[._-]+/g, ' ').replace(/\b\w/g, (c) => c.toUpperCase());
      const u = { first, last: f.get('last') || known[email]?.last || '', email };
      known[email] = { first: u.first, last: u.last }; LS.set('ovra-known', known);
      user.set(u); paintAccount(); done?.(u, form.dataset.form);
    }));
  }

  function openAuth(mode = 'login') {
    const d = dialog('AuthDialog', 'Log in or create an account', authForms(mode));
    wireAuth(d, (u, how) => {
      d.close();
      showToast(how === 'register' ? `Welcome to OVRA, ${u.first}.` : `Welcome back, ${u.first}.`);
      document.dispatchEvent(new CustomEvent('ovra:login'));
    });
    d.showModal(); d.querySelector(`[data-form="${mode}"] input`).focus();
  }

  function paintAccount() {
    const u = user.get();
    document.querySelectorAll('.header__account').forEach((a) => {
      a.classList.toggle('is-signed-in', !!u);
      const label = a.querySelector('.visually-hidden'); if (label) label.textContent = u ? `Account (${u.first})` : 'Log in';
    });
  }

  function showToast(msg) {
    const el = document.querySelector('[data-toast]'); if (!el) return;
    el.textContent = msg; el.hidden = false; el.classList.add('is-visible');
    clearTimeout(showToast.t); showToast.t = setTimeout(() => { el.classList.remove('is-visible'); el.hidden = true; }, 3200);
  }

  /* ---------- pages ---------- */
  function renderSearchPage(root) {
    const q = new URLSearchParams(location.search).get('q') || '';
    root.innerHTML = `<section class="block-section shop-page">
      <p class="eyebrow">Search</p><h1 class="page-title">${q ? `Results for “${esc(q)}”` : 'Search'}</h1>
      <form class="search-page__form" action="search.html" role="search"><label class="visually-hidden" for="SearchPageInput">Search</label>
        <input id="SearchPageInput" name="q" type="search" value="${esc(q)}" placeholder="Search the store"><button class="button button--solid">Search</button></form>
      <p class="page-count" data-count></p><ul class="search-page__grid" data-grid></ul></section>`;
    loadIndex().then((list) => {
      const hits = q ? match(list, q) : [];
      $('[data-count]', root).textContent = q ? `${hits.length} ${hits.length === 1 ? 'result' : 'results'}` : 'Type what you’re looking for: a style, a color or a category.';
      $('[data-grid]', root).innerHTML = hits.map((p) => `<li><a class="search-card" href="${p.u}"><span class="search-card__img"><img src="${p.i}" alt="" loading="lazy"></span>
        <span class="search-hit__title">${esc(p.t)}</span><span class="search-hit__meta">${money(p.p)}</span></a></li>`).join('');
    });
  }

  function lineRow(i, k, editable) {
    return `<li class="cart-line" data-line="${k}">
      <a class="cart-line__img" href="${esc(i.url)}"><img src="${esc(i.image)}" alt="" width="96" height="96"></a>
      <div class="cart-line__info"><a class="cart-line__title" href="${esc(i.url)}">${esc(i.title)}</a>
        <span class="cart-line__meta">${esc(i.color)} · ${esc(i.size)}</span>
        ${editable ? `<div class="qty" role="group" aria-label="Quantity for ${esc(i.title)}"><button type="button" data-qty="-1" aria-label="Decrease">−</button><span aria-live="polite">${i.qty}</span><button type="button" data-qty="1" aria-label="Increase">+</button></div>
        <button type="button" class="button-link" data-remove>Remove</button>` : `<span class="cart-line__meta">Qty ${i.qty}</span>`}</div>
      <span class="cart-line__price">${money(i.price * i.qty)}</span></li>`;
  }

  function renderCartPage(root) {
    const items = cart.items();
    if (!items.length) {
      root.innerHTML = `<section class="block-section shop-page shop-empty"><h1 class="page-title">Your cart is empty</h1>
        <p class="page-lede">Find something you like and it’ll wait here for you.</p>
        <p class="shop-empty__links"><a class="button button--solid" href="catalogue.html">Shop the catalogue</a> <a class="button" href="new-arrivals.html">New arrivals</a></p></section>`;
      return;
    }
    const sub = cart.subtotal();
    root.innerHTML = `<section class="block-section shop-page">
      <div class="section-head"><h1 class="page-title">Your cart</h1><a class="link-arrow" href="catalogue.html">Continue shopping</a></div>
      <div class="cart-layout"><ul class="cart-lines">${items.map((i, k) => lineRow(i, k, true)).join('')}</ul>
      <aside class="cart-summary"><h2 class="cart-summary__title">Order summary</h2>
        <dl><div><dt>Subtotal</dt><dd>${money(sub)}</dd></div><div><dt>Shipping</dt><dd>${sub >= 10000 ? 'Free' : 'Calculated at checkout'}</dd></div></dl>
        <p class="cart-summary__free">${sub >= 10000 ? 'You’ve got free standard shipping.' : `Add ${money(10000 - sub)} more for free standard shipping.`}</p>
        <a class="button button--solid cart-summary__go" href="checkout.html">Check out</a>
        <p class="cart-summary__small">Taxes and shipping are worked out at checkout.</p></aside></div></section>`;
    root.querySelectorAll('[data-line]').forEach((row) => {
      const k = +row.dataset.line;
      row.querySelectorAll('[data-qty]').forEach((b) => b.addEventListener('click', () => {
        const list = cart.items(); list[k].qty = Math.max(0, list[k].qty + Number(b.dataset.qty));
        cart.save(list.filter((i) => i.qty > 0)); renderCartPage(root);
      }));
      row.querySelector('[data-remove]').addEventListener('click', () => { const list = cart.items(); list.splice(k, 1); cart.save(list); renderCartPage(root); });
    });
  }

  const SHIPPING = [
    { id: 'standard', label: 'Standard', time: '3–6 business days', price: (s) => (s >= 10000 ? 0 : 600) },
    { id: 'express', label: 'Express', time: '1–3 business days', price: () => 1500 },
    { id: 'next', label: 'Next day', time: 'Order by 1 pm ET', price: () => 2500 },
  ];

  function renderCheckout(root) {
    const items = cart.items();
    if (!items.length) { renderCartPage(root); return; }
    const u = user.get(), sub = cart.subtotal();
    root.innerHTML = `<section class="block-section shop-page checkout">
      <a class="checkout__brand" href="index.html">OVRA</a>
      <ol class="checkout__steps" aria-label="Checkout steps"><li><a href="cart.html">Cart</a></li><li aria-current="step">Information &amp; shipping</li><li>Payment</li></ol>
      <div class="checkout__layout">
      <form class="checkout__form" novalidate>
        <fieldset><legend>Contact</legend>
          ${u ? `<p class="checkout__signed">Signed in as <strong>${esc(u.email)}</strong></p><input type="hidden" name="email" value="${esc(u.email)}">`
              : `<p class="checkout__signed">Have an account? <button type="button" class="button-link" data-login>Log in</button> for faster checkout.</p>
                 <label class="field">Email<input name="email" type="email" autocomplete="email" required></label>
                 <label class="field field--check"><input type="checkbox" name="news" checked> Email me about new drops</label>`}
        </fieldset>
        <fieldset><legend>Delivery</legend>
          <label class="field">Country<select name="country" autocomplete="country-name"><option>United States</option><option>Canada</option><option>United Kingdom</option></select></label>
          <div class="auth__row"><label class="field">First name<input type="text" name="first" autocomplete="given-name" required value="${esc(u?.first || '')}"></label>
            <label class="field">Last name<input type="text" name="last" autocomplete="family-name" required value="${esc(u?.last || '')}"></label></div>
          <label class="field">Address<input type="text" name="address1" autocomplete="address-line1" required></label>
          <label class="field">Apartment, suite, etc. (optional)<input type="text" name="address2" autocomplete="address-line2"></label>
          <div class="auth__row auth__row--3"><label class="field">City<input type="text" name="city" autocomplete="address-level2" required></label>
            <label class="field">State<input type="text" name="state" autocomplete="address-level1" required></label>
            <label class="field">ZIP code<input type="text" name="zip" autocomplete="postal-code" required inputmode="numeric"></label></div>
          <label class="field">Phone (optional, for delivery updates)<input name="phone" type="tel" autocomplete="tel"></label>
        </fieldset>
        <fieldset><legend>Shipping method</legend><div class="ship-options">
          ${SHIPPING.map((s, n) => `<label class="ship-option"><input type="radio" name="ship" value="${s.id}"${n === 0 ? ' checked' : ''}>
            <span><strong>${s.label}</strong><span>${s.time}</span></span><span>${s.price(sub) ? money(s.price(sub)) : 'Free'}</span></label>`).join('')}
        </div></fieldset>
        <fieldset><legend>Payment</legend>
          <div class="checkout__pay"><p><strong>Payment happens on Shopify’s secure checkout.</strong></p>
          <p>On the live store this step shows card, Shop Pay, Apple Pay, Google Pay and PayPal. This preview takes no payment, so placing an order here just shows the confirmation.</p></div>
        </fieldset>
        <p class="form-error" data-error role="alert"></p>
        <button class="button button--solid checkout__place">Place order</button>
      </form>
      <aside class="checkout__summary" aria-label="Order summary"><ul class="cart-lines cart-lines--small">${items.map((i, k) => lineRow(i, k, false)).join('')}</ul>
        <dl data-totals></dl></aside></div></section>`;
    const form = $('form', root), totals = $('[data-totals]', root);
    const paint = () => {
      const ship = SHIPPING.find((s) => s.id === form.ship.value).price(sub);
      const tax = Math.round(sub * 0.06);
      totals.innerHTML = `<div><dt>Subtotal</dt><dd>${money(sub)}</dd></div><div><dt>Shipping</dt><dd>${ship ? money(ship) : 'Free'}</dd></div>
        <div><dt>Estimated tax</dt><dd>${money(tax)}</dd></div><div class="checkout__total"><dt>Total</dt><dd><small>USD</small> ${money(sub + ship + tax)}</dd></div>`;
      return sub + ship + tax;
    };
    paint();
    form.addEventListener('change', paint);
    $('[data-login]', root)?.addEventListener('click', () => openAuth('login'));
    form.addEventListener('submit', (e) => {
      e.preventDefault();
      const bad = [...form.elements].find((el) => el.willValidate && !el.checkValidity());
      if (bad) { $('[data-error]', root).textContent = bad.type === 'email' ? 'Enter a valid email address.' : 'Fill in the delivery details.'; bad.focus(); return; }
      const f = new FormData(form), total = paint();
      const order = { number: 1000 + LS.get('ovra-orders', []).length + 1, date: new Date().toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' }),
        email: f.get('email'), items: cart.items(), total, ship: f.get('ship'), city: f.get('city') };
      LS.set('ovra-orders', [order, ...LS.get('ovra-orders', [])]);
      cart.save([]);
      root.innerHTML = `<section class="block-section shop-page shop-empty"><p class="eyebrow">Order #${order.number}</p>
        <h1 class="page-title">Thanks, ${esc(f.get('first'))}. Your order is in.</h1>
        <p class="page-lede">We’ve sent a confirmation to ${esc(order.email)} and will email tracking as soon as it ships to ${esc(order.city)}. Total paid ${money(total)}.</p>
        <p class="shop-empty__links"><a class="button button--solid" href="catalogue.html">Keep shopping</a>${user.get() ? ' <a class="button" href="account.html">View your orders</a>' : ''}</p></section>`;
      scrollTo(0, 0);
    });
  }

  function renderAccount(root) {
    const u = user.get();
    if (!u) {
      root.innerHTML = `<section class="block-section shop-page account-auth">${authForms('login')}</section>`;
      wireAuth(root, () => renderAccount(root));
      return;
    }
    const orders = LS.get('ovra-orders', []).filter((o) => o.email === u.email);
    root.innerHTML = `<section class="block-section shop-page">
      <div class="section-head"><div><p class="eyebrow">Account</p><h1 class="page-title">Hi, ${esc(u.first)}</h1></div>
        <button type="button" class="button" data-logout>Log out</button></div>
      <div class="account-grid"><div><h2 class="account__h">Orders</h2>
        ${orders.length ? `<table class="table"><thead><tr><th scope="col">Order</th><th scope="col">Date</th><th scope="col">Items</th><th scope="col">Total</th><th scope="col">Status</th></tr></thead><tbody>
          ${orders.map((o) => `<tr><th scope="row">#${o.number}</th><td>${o.date}</td><td>${o.items.reduce((n, i) => n + i.qty, 0)}</td><td>${money(o.total)}</td><td>Processing</td></tr>`).join('')}</tbody></table>`
          : '<p class="page-lede">You haven’t placed any orders yet. <a href="catalogue.html">Start shopping</a>.</p>'}</div>
      <div><h2 class="account__h">Details</h2><p>${esc(u.first)} ${esc(u.last)}<br>${esc(u.email)}</p>
        <h2 class="account__h">Addresses</h2><p class="page-lede">Saved when you check out.</p></div></div></section>`;
    $('[data-logout]', root).addEventListener('click', () => { user.clear(); paintAccount(); renderAccount(root); });
  }

  /* ---------- Join the drop list (homepage, signed-out visitors) ---------- */
  function dropListPopup() {
    if (!document.body.classList.contains('template-index') || user.get()) return;
    const state = LS.get('ovra-drop', {});
    if (state.joined || (state.snooze && Date.now() < state.snooze)) return;
    const started = Date.now();
    const onScroll = () => {
      const depth = (scrollY + innerHeight) / document.documentElement.scrollHeight;
      if (depth < 0.5 || Date.now() - started < 6000) return;
      removeEventListener('scroll', onScroll); show();
    };
    addEventListener('scroll', onScroll, { passive: true });
    function show() {
      if (user.get()) return;
      const el = document.createElement('aside');
      el.className = 'drop-pop'; el.setAttribute('aria-labelledby', 'DropPopTitle');
      el.innerHTML = `<button type="button" class="icon-button drop-pop__close" aria-label="Close" data-close>&times;</button>
        <p class="eyebrow">The drop list</p><h2 class="drop-pop__title" id="DropPopTitle">First in line for every release.</h2>
        <p class="drop-pop__text">New drops, restocks and members-only early access. No spam, unsubscribe anytime.</p>
        <form class="newsletter__field" novalidate><label class="visually-hidden" for="DropPopEmail">Email</label>
          <input id="DropPopEmail" type="email" required placeholder="Your email" autocomplete="email"><button class="button button--solid">Join</button></form>
        <p class="form-error" data-error role="alert"></p>
        <p class="drop-pop__small">Have an account? <button type="button" class="button-link" data-login>Log in</button></p>`;
      document.body.append(el);
      requestAnimationFrame(() => el.classList.add('is-open'));
      const close = (days) => { LS.set('ovra-drop', { ...LS.get('ovra-drop', {}), snooze: Date.now() + days * 864e5 }); el.classList.remove('is-open'); setTimeout(() => el.remove(), 400); };
      $('[data-close]', el).addEventListener('click', () => close(14));
      el.addEventListener('keydown', (e) => { if (e.key === 'Escape') close(14); });
      $('[data-login]', el).addEventListener('click', () => { close(14); openAuth('login'); });
      $('form', el).addEventListener('submit', (e) => {
        e.preventDefault();
        const input = $('input', el);
        if (!input.checkValidity()) { $('[data-error]', el).textContent = 'Enter a valid email address.'; input.focus(); return; }
        LS.set('ovra-drop', { joined: true });
        el.innerHTML = `<p class="eyebrow">You’re on the list</p><h2 class="drop-pop__title">See you at the next drop.</h2>
          <p class="drop-pop__text">We’ll email ${esc(input.value)} before anything goes live.</p>`;
        setTimeout(() => { el.classList.remove('is-open'); setTimeout(() => el.remove(), 400); }, 3500);
      });
      document.addEventListener('ovra:login', () => close(30), { once: true });
    }
  }

  /* ---------- start ---------- */
  const start = () => {
    paintCount(); paintAccount();
    document.querySelector('.header__search')?.addEventListener('click', (e) => { e.preventDefault(); openSearch(); });
    document.querySelector('.header__account')?.addEventListener('click', (e) => { if (user.get()) return; e.preventDefault(); openAuth('login'); });
    const page = document.querySelector('[data-shop-page]');
    if (page) ({ search: renderSearchPage, cart: renderCartPage, checkout: renderCheckout, account: renderAccount })[page.dataset.shopPage]?.(page);
    if (document.querySelector('[data-shop-page="checkout"]')) document.addEventListener('ovra:login', () => renderCheckout(page));
    // Footer sign-up remembers the visitor so the pop-up stays away.
    document.querySelectorAll('.footer form.newsletter').forEach((f) => f.addEventListener('submit', () => LS.set('ovra-drop', { joined: true })));
    dropListPopup();
  };
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start); else start();
})();
