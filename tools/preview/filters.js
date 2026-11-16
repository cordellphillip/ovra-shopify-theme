/* Preview-only: a Filter button + side panel for every product grid.
   Options are read from the cards on the page (price, colours, sale badge).
   In a real store the theme's facets snippet builds these from Shopify's Search & Discovery filters. */
(() => {
  const grids = [...document.querySelectorAll('.product-grid')];
  if (!grids.length) return;
  const money = (c) => '$' + (c / 100).toFixed(2);
  const priceOf = (li) => Math.round(parseFloat((li.querySelector('.price__now')?.textContent || '0').replace(/[^0-9.]/g, '')) * 100);
  const BANDS = [['under-50', 'Under $50', 0, 5000], ['50-100', '$50 to $100', 5000, 10000], ['100-200', '$100 to $200', 10000, 20000], ['200-plus', '$200 and up', 20000, Infinity]];
  const SORTS = [['featured', 'Featured'], ['price-asc', 'Price: low to high'], ['price-desc', 'Price: high to low'], ['az', 'Name: A to Z'], ['za', 'Name: Z to A']];

  grids.forEach((grid, gi) => {
    const scope = grid.closest('section') || grid.parentElement;
    const head = scope.querySelector('.section-head');
    const countEl = head?.querySelector('.section-count');
    const word = (countEl?.textContent.match(/(piece|pair)/) || [, 'piece'])[1];
    const items = [...grid.children];
    items.forEach((li, i) => {
      li.dataset.ffOrder = i;
      li.dataset.ffPrice = priceOf(li);
      li.dataset.ffColors = [...li.querySelectorAll('.mini-swatch')].map((s) => s.title).join('|');
      li.dataset.ffSale = li.querySelector('.badge') ? '1' : '0';
      li.dataset.ffName = (li.querySelector('.card-product__title')?.textContent || '').trim();
    });
    const colors = new Map();
    items.forEach((li) => li.dataset.ffColors.split('|').filter(Boolean).forEach((c) => {
      const hex = li.querySelector(`.mini-swatch[title="${CSS.escape(c)}"]`)?.style.backgroundColor;
      if (!colors.has(c)) colors.set(c, hex);
    }));
    const bands = BANDS.filter(([, , lo, hi]) => items.some((li) => +li.dataset.ffPrice >= lo && +li.dataset.ffPrice < hi));
    const anySale = items.some((li) => li.dataset.ffSale === '1');
    const id = `Filters-${gi}`;

    // Filter button: on the tabs row when there is one, otherwise in the heading row.
    const bar = document.createElement('div');
    bar.className = 'ff-bar';
    bar.innerHTML = `<button type="button" class="ff-button" aria-controls="${id}" aria-expanded="false">
      <svg width="16" height="16" viewBox="0 0 16 16" aria-hidden="true"><path d="M2 4h12M4.5 8h7M7 12h2" stroke="currentColor" stroke-width="1.6" stroke-linecap="round"/></svg>
      Filter<span class="ff-button__n" hidden></span></button>`;
    const chipsRow = scope.querySelector('.filter-chips');
    if (chipsRow) {
      // Same line as the section tabs, pushed to the right edge.
      const row = document.createElement('div'); row.className = 'ff-row';
      chipsRow.replaceWith(row); row.append(chipsRow, bar);
    } else if (head) {
      const row = document.createElement('div'); row.className = 'ff-row';
      head.after(row); row.append(bar);
    }

    const panel = document.createElement('div');
    panel.className = 'ff-panel'; panel.id = id; panel.hidden = true;
    panel.setAttribute('role', 'dialog'); panel.setAttribute('aria-modal', 'true'); panel.setAttribute('aria-label', 'Filter and sort');
    const opt = (type, name, value, label, extra = '') => `<label class="ff-opt"><input type="${type}" name="${name}" value="${value}"${extra}>${label}</label>`;
    panel.innerHTML = `<div class="ff-panel__inner">
      <div class="ff-panel__head"><h2>Filter and sort</h2><button type="button" class="ff-close" aria-label="Close">&times;</button></div>
      <div class="ff-panel__body">
        <fieldset><legend>Sort by</legend>${SORTS.map(([v, l], i) => opt('radio', 'sort', v, l, i === 0 ? ' checked' : '')).join('')}</fieldset>
        ${bands.length > 1 ? `<fieldset><legend>Price</legend>${bands.map(([v, l]) => opt('checkbox', 'price', v, l)).join('')}</fieldset>` : ''}
        ${colors.size > 1 ? `<fieldset><legend>Color</legend><div class="ff-colors">${[...colors].map(([c, hex]) => opt('checkbox', 'color', c, `<span class="ff-dot" style="background:${hex}"></span>${c}`)).join('')}</div></fieldset>` : ''}
        ${anySale ? `<fieldset><legend>Availability</legend>${opt('checkbox', 'sale', '1', 'On sale')}</fieldset>` : ''}
      </div>
      <div class="ff-panel__foot"><button type="button" class="ff-clear">Clear all</button><button type="button" class="button button--solid ff-apply">Show <span data-ff-n></span></button></div>
    </div>`;
    document.body.append(panel);
    const btn = bar.querySelector('.ff-button');
    const badge = btn.querySelector('.ff-button__n');
    const rail = document.querySelector('clothing-rail');
    const railItems = [...document.querySelectorAll('[data-rail-item]')];

    const state = () => {
      const f = new FormData(); panel.querySelectorAll('input:checked').forEach((i) => f.append(i.name, i.value));
      return { sort: f.get('sort') || 'featured', price: f.getAll('price'), color: f.getAll('color'), sale: f.has('sale') };
    };
    const match = (li, s) => {
      const p = +li.dataset.ffPrice;
      if (s.price.length && !s.price.some((v) => { const b = BANDS.find((x) => x[0] === v); return p >= b[2] && p < b[3]; })) return false;
      if (s.color.length && !li.dataset.ffColors.split('|').some((c) => s.color.includes(c))) return false;
      if (s.sale && li.dataset.ffSale !== '1') return false;
      return true;
    };
    const visible = () => items.filter((li) => !li.hidden && !li.hasAttribute('data-ff-hidden'));
    const updateCount = () => {
      const n = visible().length;
      if (countEl) countEl.textContent = `${n} ${word}${n === 1 ? '' : 's'}`;
      const empty = scope.querySelector('[data-filter-empty]'); if (empty) empty.hidden = n > 0;
      panel.querySelector('[data-ff-n]').textContent = `${n} ${word}${n === 1 ? '' : 's'}`;
    };
    const apply = () => {
      const s = state();
      items.forEach((li) => li.toggleAttribute('data-ff-hidden', !match(li, s)));
      const key = { featured: (a, b) => a.dataset.ffOrder - b.dataset.ffOrder, 'price-asc': (a, b) => a.dataset.ffPrice - b.dataset.ffPrice,
        'price-desc': (a, b) => b.dataset.ffPrice - a.dataset.ffPrice, az: (a, b) => a.dataset.ffName.localeCompare(b.dataset.ffName),
        za: (a, b) => b.dataset.ffName.localeCompare(a.dataset.ffName) }[s.sort];
      [...items].sort(key).forEach((li) => grid.append(li));
      const hiddenNames = new Set(items.filter((li) => li.hasAttribute('data-ff-hidden')).map((li) => li.dataset.ffName));
      railItems.forEach((r) => r.toggleAttribute('data-ff-hidden', hiddenNames.has(r.dataset.title)));
      rail?.dispatchEvent(new CustomEvent('rail:refresh'));
      const active = s.price.length + s.color.length + (s.sale ? 1 : 0) + (s.sort !== 'featured' ? 1 : 0);
      badge.hidden = !active; badge.textContent = active;
      updateCount();
    };
    let last = null;
    const open = () => { last = document.activeElement; panel.hidden = false; btn.setAttribute('aria-expanded', 'true'); document.documentElement.classList.add('ff-open'); requestAnimationFrame(() => panel.classList.add('is-open')); panel.querySelector('.ff-close').focus(); };
    const close = () => { panel.classList.remove('is-open'); btn.setAttribute('aria-expanded', 'false'); document.documentElement.classList.remove('ff-open'); setTimeout(() => { panel.hidden = true; }, 250); (last || btn).focus(); };
    btn.addEventListener('click', open);
    panel.addEventListener('click', (e) => { if (e.target === panel) close(); });
    panel.querySelector('.ff-close').addEventListener('click', close);
    panel.querySelector('.ff-apply').addEventListener('click', close);
    panel.querySelector('.ff-clear').addEventListener('click', () => { panel.querySelectorAll('input').forEach((i) => { i.checked = i.name === 'sort' && i.value === 'featured'; }); apply(); });
    panel.addEventListener('change', apply);
    panel.addEventListener('keydown', (e) => {
      if (e.key === 'Escape') close();
      if (e.key === 'Tab') { const f = [...panel.querySelectorAll('button, input')]; const first = f[0], lastEl = f[f.length - 1];
        if (e.shiftKey && document.activeElement === first) { e.preventDefault(); lastEl.focus(); } else if (!e.shiftKey && document.activeElement === lastEl) { e.preventDefault(); first.focus(); } }
    });
    scope.querySelectorAll('[data-filter]').forEach((c) => c.addEventListener('click', () => setTimeout(updateCount, 0)));
    updateCount();
  });
})();
