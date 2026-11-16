#!/usr/bin/env python3
"""
Build a static preview of the OVRA theme homepage + a product grid.

The markup mirrors what snippets/product-showcase.liquid, turntable.liquid and
sections/hero-turntable.liquid render, and it loads the theme's real
assets/base.css, theme.js and turntable.js, so the preview exercises the
actual CSS and JavaScript that ship in the theme.

Output: docs/preview/  (self-contained, can be hosted on GitHub Pages)
Usage:  python3 tools/build_preview.py
"""
import html, json, os, re, shutil

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "docs", "preview")
MEDIA = os.path.join(ROOT, "docs", "sample-media")

SETTINGS = dict(bg="#ffffff", text="#14170f", muted="#6b7163", line="#e4e6df", accent="#d8402b",
                highlight="#b9e32f", canvas="#d8402b", canvas_deep="#9b2b1c", canvas_light="#e9705e", soft="#f2f3f0")

SHOE = "media/court-1-high"
GREEN, RED = ("Green", "#5f8f2b"), ("Red", "#c8232c")
SAGE = ("Sage", "#8fb0a8")
SPIN_VERSION = "3d2"
LOW = "media/court-1-low"
PRODUCTS = [
    dict(id=4, handle="court-1-low", title="Court 1 Low", subtitle="Sage", mode="frames", media=LOW, count=120,
         spins={"sage": "sage"}, thumb=f"{LOW}/spin/sage-00.webp", sku="OV1002-201", price=16500, release="Nov 14, 2026",
         details="Smooth white leather upper with a sage heel counter, a deep teal heel tab and a gum outsole that wraps the toe. 120-frame 360° view.",
         colors=[SAGE], sizes=["7", "8", "9", "10", "11", "12"]),
    dict(id=1, handle="court-1-high", title="Court 1 High", subtitle="Forest", mode="frames",
         spins={"green": "green", "red": "red"}, sku="OV1001-301", price=19000, release="Nov 9, 2025",
         details="Full-grain leather upper, padded collar and a stitched cupsole. Pick a color to spin that pair.",
         colors=[GREEN, RED], sizes=["8", "9", "10", "11", "12"]),
    dict(id=2, handle="court-1-high-3d", title="Court 1 High", subtitle="3D Model", mode="model", glb="court1-green.glb",
         poster="spin/green-04.webp", sku="OV1001-3D", price=19500, release="Jun 20, 2026",
         details="The same pair uploaded as a .glb 3D model. Drag to spin it yourself.",
         colors=[GREEN], sizes=["8", "9", "10", "11", "12"]),
    dict(id=3, handle="court-1-high-red", title="Court 1 High", subtitle="Varsity Red", mode="sway", image="court1-red.png",
         sku="OV1001-601", price=17500, compare=19000, release="Mar 14, 2026",
         details="A single product photo. The theme gives it a slow 3D sway instead of a full spin.",
         colors=[RED, GREEN], sizes=["7", "8", "9", "10", "11"]),
]

A_ = "media/apparel"
CLOTHES = [
    dict(id=9, handle="flame-hoodie", title="Flame Hoodie", subtitle="Black", mode="still", still=f"{A_}/flame-hoodie-front.webp",
         thumb=f"{A_}/flame-hoodie-front.webp", sku="OV3401-001", price=11800, release="Dec 5, 2026",
         details="Heavyweight black fleece with red chain-stitched flames front and back, a lined hood and ribbed cuffs.",
         colors=[("Black", "#18191a")], sizes=["S", "M", "L", "XL"]),
    dict(id=5, handle="down-jacket", title="Down Jacket", subtitle="Olive", mode="still", still=f"{A_}/puffer-olive-front.webp",
         thumb=f"{A_}/puffer-olive-front.webp", sku="OV3101-340", price=24500, release="Nov 11, 2026",
         details="A boxy down puffer in glossy olive nylon, with raglan sleeves, a high stand collar and ribbed cuffs.",
         colors=[("Olive", "#5b6236")], sizes=["S", "M", "L", "XL"]),
    dict(id=6, handle="heavyweight-hoodie", title="Heavyweight Hoodie", subtitle="Charcoal", mode="still", still=f"{A_}/hoodie-charcoal-front.webp",
         thumb=f"{A_}/hoodie-charcoal-front.webp", sku="OV3201-021", price=9800, release="Nov 11, 2026",
         details="Dense brushed fleece in washed charcoal, cut boxy with dropped shoulders and a lined hood.",
         colors=[("Charcoal", "#3d4045"), ("Black", "#18191a")], sizes=["S", "M", "L", "XL"]),
    dict(id=7, handle="puffer-vest-red", title="Puffer Vest", subtitle="Red", mode="still", still=f"{A_}/vest-red-front.webp",
         thumb=f"{A_}/vest-red-front.webp", sku="OV3501-600", price=11500, compare=14500, release="Oct 30, 2026",
         details="Quilted puffer vest in red with a stand collar and zip pockets. Light enough to layer under a coat.",
         colors=[("Red", "#c4352f"), ("Black", "#18191a")], sizes=["S", "M", "L", "XL"]),
]

CLOTHES_PAGE = {"flame-hoodie": "item.html?p=flame-hoodie-black", "down-jacket": "item.html?p=down-jacket-olive",
                "heavyweight-hoodie": "item.html?p=heavyweight-hoodie-charcoal", "puffer-vest-red": "item.html?p=puffer-vest-red"}

def money(c):
    return f"${c / 100:,.2f}"

def product_json(p):
    variants, vid = [], p["id"] * 100
    for ci, (cname, _) in enumerate(p["colors"]):
        for size in p["sizes"]:
            vid += 1
            variants.append(dict(id=vid, options=[cname, size], available=not (size == p["sizes"][-1] and ci == 0),
                                 price=p["price"], compare_at_price=p.get("compare"), sku=f'{p["sku"]}-{size}',
                                 featured_media=None))
    return dict(id=p["id"], title=p["title"], handle=p["handle"], variants=variants)

def turntable(p, eager):
    loading = "eager" if eager else "lazy"
    if p["mode"] == "frames":
        frames = "".join(
            (f'<img src="{p.get("media", SHOE)}/spin/{prefix}-00.webp" data-src="{p.get("media", SHOE)}/spin/{prefix}-{i:02d}.webp" alt="" draggable="false" class="turntable__frame" data-frame="{i}" data-group="{group}" width="960" height="720">'
             if eager and gi == 0 and i > 0 else
             f'<img src="{p.get("media", SHOE)}/spin/{prefix}-{i:02d}.webp" alt="" loading="{loading if gi == 0 else "lazy"}"{' fetchpriority="high"' if eager and gi == 0 and i == 0 else ''} draggable="false" class="turntable__frame" data-frame="{i}" data-group="{group}" width="960" height="720">')
            for gi, (group, prefix) in enumerate(p["spins"].items()) for i in range(p.get("count", 36)))
        stage = f'<div class="turntable__frames" role="img" aria-label="{html.escape(p["title"])}, 360° view" tabindex="0" data-frames-stage>{frames}</div>'
        extra = f'data-frames="{p.get("count", 36)}"'
    elif p["mode"] == "model":
        stage = (f'<div class="turntable__model"><model-viewer data-glb-module="{SHOE}/{p["glb"]}.js" poster="{SHOE}/{p["poster"]}" alt="{html.escape(p["title"])}" '
                 'auto-rotate auto-rotate-delay="0" rotation-per-second="30deg" camera-controls disable-zoom disable-pan '
                 'interaction-prompt="none" touch-action="pan-y" shadow-intensity="1" shadow-softness="0.8" camera-orbit="30deg 75deg auto" '
                 f'loading="{loading}" reveal="auto"></model-viewer></div>')
        extra = ""
    elif p["mode"] == "still":
        stage = (f'<div class="turntable__still"><img class="turntable__image" data-variant-image src="{p["still"]}" '
                 f'alt="{html.escape(p["title"])} {html.escape(p["subtitle"])}" loading="{loading}" width="1200" height="1200"></div>')
        extra = ""
    else:
        stage = (f'<div class="turntable__sway" data-sway><img class="turntable__image" data-variant-image src="{SHOE}/{p["image"]}" '
                 f'alt="{html.escape(p["title"])} {html.escape(p["subtitle"])}" loading="{loading}" width="960" height="720"></div>')
        extra = ""
    toggle = '' if p["mode"] == "still" else ('<button type="button" class="turntable__toggle" data-turntable-toggle aria-pressed="false">'
        f'<span class="turntable__toggle-pause">{ICON["pause"]}</span><span class="turntable__toggle-play">{ICON["play"]}</span>'
        '<span class="visually-hidden" data-toggle-label>Pause rotation</span></button>')
    hint = '' if p["mode"] in ("sway", "still") else '<span class="turntable__hint" aria-hidden="true">' + ICON["rotate"] + 'Drag to spin</span>'
    return f'''<ovra-turntable class="turntable turntable--{p["mode"]}" data-mode="{p["mode"]}" data-speed="30" {extra}>
      {stage}
      <span class="turntable__floor" aria-hidden="true"></span>
      {toggle}
      {hint}
    </ovra-turntable>'''

def icon(name, body):
    return f'<svg class="icon icon-{name}" viewBox="0 0 24 24" aria-hidden="true" focusable="false" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">{body}</svg>'

ICON = {
    "menu": icon("menu", '<path d="M3 6h18M9 12h12M15 18h6"/>'),
    "cart": icon("cart", '<path d="M6 7h12l-1 13H7L6 7z"/><path d="M9 7a3 3 0 0 1 6 0"/>'),
    "search": icon("search", '<circle cx="11" cy="11" r="7"/><path d="M20 20l-3.5-3.5"/>'),
    "account": icon("account", '<circle cx="12" cy="8" r="4"/><path d="M4 21c1.5-4 4.5-6 8-6s6.5 2 8 6"/>'),
    "up": icon("chevron-up", '<path d="M6 15l6-6 6 6"/>'),
    "down": icon("chevron-down", '<path d="M6 9l6 6 6-6"/>'),
    "arrow": icon("arrow-right", '<path d="M5 12h14M13 6l6 6-6 6"/>'),
    "pause": icon("pause", '<path d="M9 6v12M15 6v12"/>'),
    "play": icon("play", '<path d="M8 5l11 7-11 7z" fill="currentColor"/>'),
    "rotate": icon("rotate", '<path d="M3 12a9 9 0 0 1 15.5-6.2L21 8"/><path d="M21 3v5h-5"/><path d="M21 12a9 9 0 0 1-15.5 6.2L3 16"/><path d="M3 21v-5h5"/>'),
    "logo": icon("logo-mark", '<ellipse cx="12" cy="12" rx="10" ry="4.5" transform="rotate(-14 12 12)" stroke-width="2.4" stroke-dasharray="44 9"/>'),
}


# Stand-in for the store's navigation menu (Online Store > Navigation).
# Lean demo: 2 dropdowns + 1 plain link, ~8 collections. Sub-links are filtered
# views of their column's collection, so they don't need collections of their own.
MENU = [
    ("Catalogue", "AUTO"),
    ("Clothing", [
        ("New Drops", ["Featured", "New Arrivals", "Best Sellers"]),
        ("Tops", ["T-Shirts", "Shirts", "Hoodies", "Sweaters", "Sports Bras"]),
        ("Bottoms", ["Pants", "Shorts"]),
        ("Outerwear", ["Coats", "Jackets", "Vests"]),
        ("Accessories", ["Bags", "Hats"]),
    ]),
    ("Shoes", [
        ("New Drops", ["Featured", "New Arrivals", "Best Sellers"]),
        ("Lifestyle", ["Street", "Casual", "Comfort", "Professional"]),
        ("Running", ["Trail", "Road", "Racing"]),
        ("Training", ["Gym", "Court"]),
    ]),
    ("Sale", []),
    ("About", []),
]

HIGHLIGHT = None  # header setting: highlighted dropdown link

_tabs = {t: secs for t, secs in MENU if isinstance(secs, list) and secs}
# "Catalogue": a shared New Drops column first, then each tab's other sections
_new_drops = [l for l in _tabs["Shoes"][0][1]]  # Court 1 High — Forest, Featured, New Arrivals, Best Sellers
_all = [("New Drops", _new_drops)] + [(name, [h for h, _ in _tabs[name] if h != "New Drops"]) for name in ("Clothing", "Shoes")] + [("Sale", ["Flash Sale", "Discounted"])]
MENU = [(t, _all if secs == "AUTO" else secs) for t, secs in MENU]

def slug(t):
    return re.sub(r"[^a-z0-9]+", "-", t.lower()).strip("-")

CLOTHING_SECTIONS = [h for h, _ in dict((t, v) for t, v in MENU if isinstance(v, list))["Clothing"]]
CLOTHING_LINKS = {l: h for h, ls in dict((t, v) for t, v in MENU if isinstance(v, list))["Clothing"] for l in ls}

SHOE_GROUPS_MENU = ("Lifestyle", "Running", "Training")

def menu_href(tab, heading, link=None):
    """Clothing links open their section page; a sub-link opens it on that tab."""
    if heading == "New Drops" and tab in ("Catalogue", "Shoes"):
        if link is None:
            return "new-drops.html" if tab == "Catalogue" else "all-shoes.html"
        if link in ("Featured", "New Arrivals", "Best Sellers"):
            return f"{slug(link)}.html" if tab == "Catalogue" else "all-shoes.html"
    if tab == "Shoes" and heading in SHOE_GROUPS_MENU:
        if link is None:
            return f"{slug(heading)}.html"
        return f"{slug(link)}.html" if link in SHOE_PAGES else "#"  # a section with no shoes yet (Gym) stays unlinked
    if tab == "Catalogue" and heading == "Shoes" and link is None:
        return "all-shoes.html"
    if tab == "Catalogue" and heading == "Shoes" and link in SHOE_GROUPS_MENU:
        return f"{slug(link)}.html"
    if tab == "Clothing" or (tab == "Catalogue" and heading == "Clothing"):
        if link is None:
            return "all-clothing.html" if heading == "Clothing" else f"{slug(heading)}.html"
        if tab == "Catalogue":
            return f"{slug(link)}.html"
        if heading == "New Drops" and link in VIEWS:
            return f"{slug(link)}.html"
        return f"{slug(heading)}.html#{slug(link)}"
    if tab == "Sale" or heading == "Sale":
        return "sale.html"
    return "#"

HEADER_FILLER = None
PLAIN_TABS = {"Sale": "sale.html", "About": "about.html"}

def header_nav():
    items = []
    for i, (title, sections) in enumerate(MENU, 1):
        if not sections:
            items.append(f'<li class="header__item"><a href="{PLAIN_TABS.get(title, "#")}" class="header__link">{title}</a></li>')
            continue
        cols = ""
        for ci, (heading, links) in enumerate(sections):
            lis = "".join(
                f'<li><a class="mega__link{" mega__link--featured" if l == HIGHLIGHT else ""}" href="{menu_href(title, heading, l)}">{html.escape(l)}</a></li>'
                for li, l in enumerate(links))
            cols += f'<div class="mega__col"><a class="mega__heading" href="{menu_href(title, heading)}">{html.escape(heading)}</a><ul class="mega__list">{lis}</ul></div>'
        active = ""
        shop_all = f"Shop {title.lower()}" if title.lower().startswith("all ") else f"Shop {title}"
        items.append(f'''<li class="header__item"><button type="button" class="header__link{active}" aria-expanded="false" aria-controls="MegaMenu-{i}" data-mega-toggle{ {'Catalogue': ' data-href="catalogue.html"', 'Clothing': ' data-href="all-clothing.html"', 'Shoes': ' data-href="all-shoes.html"'}.get(title, '') }>{title}</button>
  <div class="mega" id="MegaMenu-{i}" data-mega hidden><div class="mega__inner" style="--mega-cols: {max(4, len(sections))}">{cols}<a class="mega__all link-arrow" href="{ {'Catalogue': 'catalogue.html', 'Clothing': 'all-clothing.html', 'Shoes': 'all-shoes.html'}.get(title, '#') }">{shop_all}{ICON["arrow"]}</a></div></div></li>''')
    return f'<nav class="header__nav" aria-label="Primary" data-mega-nav><ul>{"".join(items)}</ul></nav>'

def drawer_list():
    out = []
    for title, sections in MENU:
        if not sections:
            out.append(f'<li><a href="{PLAIN_TABS.get(title, "#")}">{title}</a></li>')
            continue
        secs = "".join(
            f'<div class="drawer__section"><a class="drawer__heading" href="{menu_href(title, h)}">{html.escape(h)}</a><ul>{"".join(f"<li><a href=\"{menu_href(title, h, l)}\">{html.escape(l)}</a></li>" for l in links)}</ul></div>'
            for h, links in sections)
        out.append(f'<li><details class="drawer__group"><summary>{title}{ICON["down"]}</summary><a class="drawer__all" href="{ {'Catalogue': 'catalogue.html', 'Clothing': 'all-clothing.html', 'Shoes': 'all-shoes.html'}.get(title, '#') }">{"Shop " + title.lower() if title.lower().startswith("all ") else "Shop " + title}</a>{secs}</details></li>')
    return "".join(out)

def showcase(p, idx, details_href="product.html", swatch_links=None):
    tag = "h1" if idx == 0 else "h2"
    fid = f"HeroForm-{idx + 1}"
    sale = p.get("compare")
    price = (f'<div class="price price--sale" data-price><span class="price__now" data-price-now>{money(p["price"])}</span>'
             f'<s class="price__was" data-price-was>{money(sale)}</s></div>') if sale else \
            (f'<div class="price" data-price><span class="price__now" data-price-now>{money(p["price"])}</span><s class="price__was" data-price-was hidden></s></div>')
    swatches = "".join(
        f'<label class="swatch" title="{c}" style="background-color: {hexv};"><input type="radio" name="{fid}-1" value="{c}" data-option-position="1"{" checked" if i == 0 else ""}><span class="visually-hidden">{c}</span></label>'
        for i, (c, hexv) in enumerate(p["colors"]))
    sizes = "".join(f'<option value="{s}"{" selected" if i == 0 else ""}>Size: {s}</option>' for i, s in enumerate(p["sizes"]))
    return f'''<div class="showcase" data-showcase>
  <div class="showcase__details">
    <{tag} class="showcase__title">{p["title"]} <span class="showcase__subtitle">{p["subtitle"]}</span></{tag}>
    <span class="showcase__rule" aria-hidden="true"></span>
    <dl class="specs">
      <div data-spec-sku-row><dt>Style</dt><dd data-spec-sku>{p["sku"]}-{p["sizes"][0]}</dd></div>
      <div><dt>Color</dt><dd data-spec-color>{p["colors"][0][0]}</dd></div>
      <div><dt>Retail price</dt><dd>{price}</dd></div>
      <div><dt>Release date</dt><dd>{p["release"]}</dd></div>
      <div class="specs__wide"><dt>Product details</dt><dd>{p["details"]}</dd></div>
    </dl>
    <form method="post" action="#" id="{fid}" class="showcase__form" data-product-form novalidate>
      <input type="hidden" name="id" value="{p["id"] * 100 + 1}" data-variant-id>
      <fieldset class="swatches"><legend class="visually-hidden">Color</legend>{swatches}{swatch_links or ""}</fieldset>
      <div class="showcase__buy">
        <label class="select" for="{fid}-2"><span class="visually-hidden">Size</span><select id="{fid}-2" data-option-position="2">{sizes}</select></label>
        <button type="submit" name="add" class="button" data-add-button><span data-add-label>Add to cart</span></button>
      </div>
      <p class="form-error" role="alert" data-form-error></p>
      {f'<a class="link-arrow" href="{details_href}">View details{ICON["arrow"]}</a>' if details_href else ''}
    </form>
    <script type="application/json" data-product-json>{json.dumps(product_json(p))}</script>
  </div>
  <div class="showcase__stage">
    <span class="showcase__disc" aria-hidden="true"></span>
    <span class="showcase__wordmark" aria-hidden="true">OVRA</span>
    <svg class="showcase__ring" viewBox="1.03 5.8 21.94 12.4" aria-hidden="true" focusable="false"><ellipse cx="12" cy="12" rx="10" ry="4.5" transform="rotate(-14 12 12)" stroke-dasharray="45.98 9"/></svg>
    {turntable(p, idx == 0)}
  </div>
</div>'''

def media_src(name):
    return name if "/" in name else SHOE + "/spin/" + name

def card(img, title, price, colors, compare=None, video=None, href="product.html"):
    sw = "".join(f'<li class="mini-swatch" title="{c}" style="background-color:{h}"></li>' for c, h in colors)
    pr = f'<div class="price{" price--sale" if compare else ""}"><span class="price__now">{money(price)}</span>{f"<s class=price__was>{money(compare)}</s>" if compare else ""}</div>'
    badge = '<span class="badge badge--accent">Sale</span>' if compare else ''
    second = ""
    if video:
        second = (f'\n    <video class="card-product__img card-product__img--hover card-product__video" muted loop playsinline preload="none" '
                  f'poster="{video[1]}" data-card-video><source src="{video[0]}" type="video/mp4"></video>')
    elif len(img) > 1 and img[1]:
        photo = img[1].endswith("-model.webp")
        second = f'\n    <img class="card-product__img card-product__img--hover{" card-product__img--photo" if photo else ""}" src="{media_src(img[1])}" alt="" loading="lazy" width="1200" height="1200">'
    return f'''<li><article class="card-product">
  <a class="card-product__media" href="{href}" tabindex="-1" aria-hidden="true">
    <img class="card-product__img" src="{media_src(img[0])}" alt="" loading="lazy" width="1200" height="1200">{second}{badge}
  </a>
  <div class="card-product__info"><h3 class="card-product__title"><a href="{href}">{title}</a></h3>{pr}
    <ul class="card-product__swatches" aria-label="{len(colors)} colors available">{sw}</ul></div>
</article></li>'''

A = "media/apparel"
BLACK, CHAR, HEATHER, WHITE = ("Black", "#18191a"), ("Charcoal", "#3d4045"), ("Heather grey", "#c3c5c9"), ("White", "#f4f4f2")
OLIVE, KHAKI, OCHRE, BROWN = ("Olive", "#5b6236"), ("Khaki", "#5f5a48"), ("Ochre", "#d39a3a"), ("Brown", "#6e4a2a")
VRED, PURPLE, BLAZE, SAGEG = ("Red", "#c4352f"), ("Purple", "#7a3cc0"), ("Blaze", "#ea4a22"), ("Sage", "#7d9468")
APPAREL = [
    ((f"{A}/hoodie-black-front.webp", f"{A}/hoodie-black-back.webp"), "Heavyweight Hoodie — Black", 9800, [BLACK, CHAR, HEATHER]),
    ((f"{A}/puffer-olive-front.webp", f"{A}/puffer-olive-model.webp"), "Down Jacket — Olive", 24500, [OLIVE]),
    ((f"{A}/cargo-olive-front.webp",), "Cargo Pant — Olive", 11000, [OLIVE]),
    ((f"{A}/beanie-charcoal-front.webp", f"{A}/beanie-brown-front.webp"), "Ribbed Beanie", 3200, [CHAR, BROWN]),
    ((f"{A}/hoodie-charcoal-front.webp", f"{A}/hoodie-charcoal-back.webp"), "Heavyweight Hoodie — Charcoal", 9800, [CHAR, BLACK, HEATHER]),
    ((f"{A}/vest-black-front.webp", f"{A}/vest-black-back.webp"), "Puffer Vest — Black", 14500, [BLACK, VRED, PURPLE]),
    ((f"{A}/tee-white-front.webp", f"{A}/tee-black-front.webp"), "Essential Tee", 3800, [WHITE, BLACK]),
    ((f"{A}/knit-charcoal-front.webp",), "Marl Crew Knit — Charcoal", 14000, [CHAR]),
    ((f"{A}/puffer-ochre-front.webp",), "Hooded Puffer — Ochre", 26500, [OCHRE]),
    ((f"{A}/hoodie-grey-front.webp", f"{A}/hoodie-grey-back.webp"), "Pocket Hoodie — Heather Grey", 9200, [HEATHER]),
    ((f"{A}/crew-black-front.webp", f"{A}/crew-black-back.webp"), "Crewneck Sweatshirt — Black", 8500, [BLACK]),
    ((f"{A}/longsleeve-black-front.webp",), "Long Sleeve Tee — Black", 4800, [BLACK]),
    # product page
    ((f"{A}/vest-red-front.webp", f"{A}/vest-red-back.webp"), "Puffer Vest — Red", 11500, [VRED, BLACK, PURPLE], 14500),
    ((f"{A}/puffer-orange-front.webp",), "Puffer Jacket — Blaze", 23500, [BLAZE]),
    ((f"{A}/bomber-sage-front.webp",), "Bomber Jacket — Sage", 18500, [SAGEG]),
    ((f"{A}/vest-purple-front.webp", f"{A}/vest-purple-back.webp"), "Quilted Vest — Purple", 14500, [PURPLE, BLACK, VRED]),
    ((f"{A}/trouser-khaki-front.webp",), "Belted Trouser — Khaki", 12500, [KHAKI]),
    ((f"{A}/trouser-charcoal-front.webp",), "Pleated Trouser — Charcoal", 13500, [CHAR]),
]

def apparel_cards(items):
    return "".join(card(*it) for it in items)

PLACEHOLDER_IMG = ('<svg class="card-product__img placeholder" viewBox="0 0 120 90" aria-hidden="true" focusable="false">'
                   '<rect x="38" y="27" width="44" height="36" rx="4" fill="none" stroke="currentColor" stroke-width="2.5"/>'
                   '<circle cx="51" cy="39" r="4" fill="currentColor"/><path d="M40 60l13-12 9 8 7-6 11 10" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linejoin="round"/></svg>')

def placeholder_card(n):
    return (f'<li><article class="card-product"><a class="card-product__media" href="product.html" tabindex="-1" aria-hidden="true">{PLACEHOLDER_IMG}</a>'
            f'<div class="card-product__info"><h3 class="card-product__title"><a href="product.html">Example product {n}</a></h3>'
            f'<div class="price"><span class="price__now">$120.00</span></div></div></article></li>')

BROWSER = [
    dict(title="Ribbed Beanie", subtitle="Charcoal", sku="OV3001-020", color="Charcoal · Brown", price=3200, release="Nov 11, 2026",
         img="media/apparel/beanie-charcoal-front.webp", desc="A chunky rib knit in charcoal marl with a deep fold-over cuff. Soft, warm and made to sit just above the ears."),
    dict(title="Down Jacket", subtitle="Olive", sku="OV3101-340", color="Olive", price=24500, release="Nov 11, 2026",
         img="media/apparel/puffer-olive-front.webp", desc="A boxy down puffer in glossy olive nylon, with raglan sleeves, a high stand collar and ribbed cuffs that keep the cold out."),
    dict(title="Heavyweight Hoodie", subtitle="Charcoal", sku="OV3201-021", color="Charcoal · Black · Heather grey", price=9800, release="Nov 11, 2026",
         img="media/apparel/hoodie-charcoal-front.webp", desc="Dense brushed fleece in washed charcoal, cut boxy with dropped shoulders, a lined hood and ribbed cuffs and hem."),
    dict(title="Cargo Pant", subtitle="Olive", sku="OV3301-340", color="Olive", price=11000, release="Nov 11, 2026",
         img="media/apparel/cargo-olive-front.webp", desc="Relaxed cotton twill cargos in olive with a straight leg, flapped side pockets and a clean button front. Made for everyday wear."),
    dict(title="Club Low", subtitle="White", sku="OV4001-100", color="White", price=9500, release="Nov 14, 2026", upcoming="Nov 14",
         img="media/shoes/club-white-side.webp", href="item.html?p=club-low-white", desc="A clean everyday low-top in triple white: smooth upper, tonal laces, a padded collar and a stitched rubber cupsole."),
]

HOME_PICKS = ["Heavyweight Hoodie — Black", "Down Jacket — Olive", "Cargo Pant — Olive", "Ribbed Beanie — Charcoal", "Puffer Vest — Black",
              "Essential Tee — White", "Marl Crew Knit — Charcoal", "Hooded Puffer — Ochre", "Pocket Hoodie — Heather Grey", "Crewneck Sweatshirt — Black",
              "Long Sleeve Tee — Black", "Chino Short — Sage"]
DROP_LOOK = ["Puffer Vest — Red", "Puffer Jacket — Blaze", "Bomber Jacket — Sage", "Cargo Pant — Olive", "Ribbed Beanie — Charcoal", "Canvas Tote — Sage"]

def home_cards(titles):
    out, used = [], set()
    for t in titles:
        p = next(q for q in CATALOG if q["title"] == t)
        k = family_key(p)
        if k in used: continue
        used.add(k)
        mem = all_family_members(p)
        out.append(family_card([p] + [m for m in mem if m is not p]))
    return "".join(out)

def browser_section(items=None, label="The catalogue"):
    items = items or [dict(b, href=b.get("href") or (page_of(b["title"] + " — " + b["subtitle"]) if b["title"] != "Ribbed Beanie" else page_of("Ribbed Beanie — Charcoal"))) for b in BROWSER]
    n = len(items)
    panels, tabs = [], []
    for i, b in enumerate(items):
        pid, tid = f"Browser-panel-{i + 1}", f"Browser-tab-{i + 1}"
        price = (f'<div class="price price--sale"><span class="price__now">{money(b["price"])}</span> <s class="price__was">{money(b["compare"])}</s></div>'
                 if b.get("compare") else f'<div class="price"><span class="price__now">{money(b["price"])}</span></div>')
        if b.get("upcoming"):
            cta = (f'<a class="button browser__cta" href="{b.get("href", "product.html")}" aria-describedby="{pid}-tip">Opens {b["upcoming"]}</a>'
                   f'<span class="browser__tip" id="{pid}-tip" role="tooltip"><strong>Not laced up yet.</strong><span>Drop opens {b["upcoming"]}. Check back then.</span></span>')
        else:
            cta = f'<a class="button button--solid browser__cta" href="{b.get("href", "product.html")}">Shop now</a>'
        panels.append(f'''<article class="browser__panel{" is-active" if i == 0 else ""}" id="{pid}" role="tabpanel" aria-labelledby="{tid}" data-panel{"" if i == 0 else " hidden"}>
  <div class="browser__info">
    <span class="browser__badge"><span>New</span></span>
    <h3 class="showcase__title browser__title">{b["title"]}<span class="showcase__subtitle">{b["subtitle"]}</span></h3>
    <span class="showcase__rule" aria-hidden="true"></span>
    <dl class="specs browser__specs">
      <div><dt>Style</dt><dd>{b["sku"]}</dd></div>
      <div><dt>Color</dt><dd>{b["color"]}</dd></div>
      <div><dt>Retail price</dt><dd>{price}</dd></div>
      <div><dt>Release date</dt><dd>{b["release"]}</dd></div>
    </dl>
    <p class="browser__desc">{b["desc"]}</p>
    <div class="browser__actions">{cta}<button type="button" class="browser__next" data-browser-next aria-label="Show next product">{ICON["arrow"]}</button></div>
  </div>
  <div class="browser__stage"><span class="browser__disc" aria-hidden="true"></span><img class="browser__image{" browser__image--upright" if "apparel/" in b["img"] else ""}" src="{b["img"]}" alt="{b["title"]} {b["subtitle"]}" loading="lazy" width="960" height="720"></div>
</article>''')
        tabs.append(f'''<button type="button" class="browser__card{" is-active" if i == 0 else ""}" id="{tid}" role="tab" aria-controls="{pid}" aria-selected="{"true" if i == 0 else "false"}" tabindex="{0 if i == 0 else -1}" data-tab>
  <span class="browser__thumb"><img src="{b["img"]}" alt="" loading="lazy" width="100" height="75"></span>
  <span class="browser__card-text"><span class="browser__card-title">{b["title"]} — {b["subtitle"]}</span><span class="browser__card-price">{money(b["price"])}</span></span>
</button>''')
    pager_items = "".join(f'<li{" class=\"is-active\"" if k == 0 else ""} data-pager-item>{k + 1:02d}</li>' for k in range(n))
    return f'''<collection-browser class="browser" data-start="{"middle" if n > 2 else "first"}" data-autoplay="false" data-interval="5">
  <div class="browser__top"><p class="browser__label">{label}</p></div>
  <div class="browser__body">
    <div class="browser__panels">{"".join(panels)}</div>
    <div class="browser__rail">
      <div class="browser__list" role="tablist" aria-orientation="vertical" aria-label="{label}" data-browser-list>{"".join(tabs)}</div>
      <div class="browser__pager" aria-hidden="true">
        <span class="browser__track"><span class="browser__fill" data-browser-fill style="--progress: {1 / n:.4f}"></span></span>
        <ol>{pager_items}</ol>
      </div>
      <svg class="browser__curve" viewBox="0 0 120 520" preserveAspectRatio="none" aria-hidden="true" focusable="false">
        <defs>
          <linearGradient id="BrowserFade-preview" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0" stop-color="currentColor" stop-opacity="0"/>
            <stop offset=".28" stop-color="currentColor" stop-opacity="1"/>
            <stop offset=".72" stop-color="currentColor" stop-opacity="1"/>
            <stop offset="1" stop-color="currentColor" stop-opacity="0"/>
          </linearGradient>
        </defs>
        <path class="browser__arc" d="M130 0 A421 421 0 0 0 130 520" stroke="url(#BrowserFade-preview)"/>
        <path class="browser__arc-fill" data-arc-fill d=""/>
        <path class="browser__marker" d="M6 260 L21 250.5 L21 269.5 Z"/>
      </svg>
      <p class="browser__arc-count" aria-hidden="true"><span data-arc-current>01</span> / {n:02d}</p>
    </div>
  </div>
</collection-browser>'''

HOODIE = dict(id=9, handle="flame-hoodie", url="clothing.html", title="Flame Hoodie", subtitle="Black", mode="frames", media="media/hoodie", count=120,
              spins={"black": "black"}, sku="OV3401-001", price=11800, release="Dec 5, 2026",
              intro="Heavyweight black fleece with red chain-stitched flames front and back. Drag it to see every angle.",
              colors=[("Black", "#18191a")])
PHOTO = dict(title="Down Jacket", subtitle="Olive", sku="OV3101-340", price=24500, release="Nov 11, 2026",
             intro="A boxy down puffer in glossy olive nylon, shot on the roof at night. Made to be worn, not shelved.",
             img="media/apparel/puffer-olive-model.webp", colors=[("Olive", "#5b6236")])

def home_main(p=None, photo=None):
    p = photo or p or HOODIE
    href = p.get("url", "product.html")
    intro = p.get("intro", "Smooth leather, sage and forest overlays, a suede toe and a gum outsole. Drag it to see every angle.")
    if photo:
        stage_html = f'<div class="editorial__photo"><img src="{photo["img"]}" alt="{photo["title"]} in {photo["subtitle"]}, worn on a city rooftop at night" width="848" height="1264" fetchpriority="high"></div>'
    else:
        stage_html = f'<div class="editorial__stage">{turntable(p, True)}</div>'
    return f'''<main id="MainContent" class="content" role="main" tabindex="-1">
<section class="editorial{" editorial--photo" if photo else ""}" aria-labelledby="Editorial-hero">
  <h2 class="editorial__word editorial__word--top" id="Editorial-hero">OVRA</h2>
  <p class="editorial__vertical" aria-hidden="true">{p["title"]} — {p["subtitle"]}</p>
  <div class="editorial__intro">
    <p>{intro}</p>
    <a class="editorial__link" href="{href}">Shop the drop<span aria-hidden="true"> ↘</span></a>
  </div>
  <div class="editorial__card">
    <span class="editorial__disc" aria-hidden="true"></span>
    <svg class="editorial__ring" viewBox="1.03 5.8 21.94 12.4" aria-hidden="true" focusable="false"><ellipse cx="12" cy="12" rx="10" ry="4.5" transform="rotate(-14 12 12)" stroke-dasharray="45.98 9"/></svg>
    {stage_html}
  </div>
  <div class="editorial__specs">
    <dl>
      <div><dt>{p["title"]}</dt><dd>{p["subtitle"]}</dd></div>
      <div><dt>Style</dt><dd>{p["sku"]}</dd></div>
      <div><dt>Color</dt><dd>{" · ".join(c for c, _ in p["colors"])}</dd></div>
      <div><dt>Retail price</dt><dd>{money(p["price"])}</dd></div>
      <div><dt>Release date</dt><dd>{p["release"]}</dd></div>
    </dl>
    <a class="editorial__link" href="{href}">Explore<span aria-hidden="true"> ↘</span></a>
  </div>
  <a class="editorial__word editorial__word--bottom" href="{href}">Shop</a>
</section>

<section class="block-section rich-text rich-text--center">
  <figure class="rich-text__polaroid rich-text__polaroid--left rich-text__polaroid--large" style="--tilt: -8deg; --lift: -36px;"><img src="media/apparel/polaroid-new-drop.webp" alt="Model wearing the olive Down Jacket, captioned New Drop" width="900" height="1094" loading="lazy"></figure>
  <figure class="rich-text__polaroid rich-text__polaroid--right rich-text__polaroid--small rich-text__polaroid--desktop-only" style="--tilt: 6deg; --lift: 104px;"><img src="media/apparel/polaroid-restock.webp" alt="Model from behind wearing a black hoodie with a dog graphic, captioned Restock" width="900" height="1094" loading="lazy"></figure>
  <p class="eyebrow">Small batch</p>
  <h2 class="rich-text__heading h-lg">Made to be <em>worn</em>, not shelved.</h2>
  <div class="rte rich-text__text"><p>Small runs, considered materials and designs made to be worn every day.</p></div>
  <div class="rich-text__arrow">
    <scroll-arrow class="scroll-arrow">
      <a class="scroll-arrow__link" href="product.html" data-scroll-next><span class="visually-hidden">See the catalogue</span>
        <svg class="scroll-arrow__svg" viewBox="0 0 120 200" fill="none" stroke="currentColor" stroke-width="6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false">
          <path class="scroll-arrow__path" data-arrow-path d="M16 10 C 46 8, 70 34, 60 64 C 54 84, 24 92, 24 76 C 24 60, 58 62, 66 90 C 73 116, 66 150, 46 182"/>
          <path class="scroll-arrow__head" data-arrow-head d="M-15 -11 L0 0 L-15 11" transform="translate(46 182) rotate(122)"/>
        </svg>
      </a>
    </scroll-arrow>
  </div>
</section>

{browser_section()}

<section class="block-section" id="collection">
  <div class="section-head"><h2 class="section-title">New this week</h2><a class="link-arrow" href="all-clothing.html">Browse the rail{ICON["arrow"]}</a></div>
  <ul class="product-grid" style="--cols: 4">{home_cards(HOME_PICKS)}</ul>
</section>
</main>'''

RAIL = [  # (title, front, back, price, description)
    ("Flame Hoodie — Black", "flame-hoodie-front", "flame-hoodie-back", 11800, "Heavyweight black fleece with red chain-stitched flames front and back."),
    ("Essential Tee — White", "tee-white-front", None, 3800, "A heavyweight cotton tee with a clean ribbed collar. The one you reach for first."),
    ("Long Sleeve Tee — Black", "longsleeve-black-front", None, 4800, "Soft jersey long sleeve in washed black, cut a little roomy through the body."),
    ("Crewneck Sweatshirt — Black", "crew-black-front", "crew-black-back", 8500, "Brushed-back fleece crewneck with ribbed cuffs and hem. Built for layering."),
    ("Heavyweight Hoodie — Black", "hoodie-black-front", "hoodie-black-back", 9800, "Dense brushed fleece, cut boxy with dropped shoulders and a lined hood."),
    ("Heavyweight Hoodie — Charcoal", "hoodie-charcoal-front", "hoodie-charcoal-back", 9800, "Dense brushed fleece in washed charcoal, cut boxy with dropped shoulders."),
    ("Pocket Hoodie — Heather Grey", "hoodie-grey-front", "hoodie-grey-back", 9200, "Classic heather grey with a kangaroo pocket and a double-layer hood."),
    ("Marl Crew Knit — Charcoal", "knit-charcoal-front", None, 14000, "Chunky marl knit with raglan sleeves and a ribbed crew neck."),
    ("Bomber Jacket — Sage", "bomber-sage-front", None, 18500, "Sage nylon bomber with a ribbed collar, cuffs and hem and a smooth lining."),
    ("Puffer Vest — Red", "vest-red-front", "vest-red-back", 11500, "Quilted puffer vest in red with a stand collar and zip pockets."),
    ("Puffer Vest — Black", "vest-black-front", "vest-black-back", 14500, "Quilted puffer vest in black with a stand collar and zip pockets."),
    ("Down Jacket — Olive", "puffer-olive-front", None, 24500, "A boxy down puffer in glossy olive nylon with raglan sleeves and a high collar."),
    ("Hooded Puffer — Ochre", "puffer-ochre-front", None, 26500, "High-shine ochre puffer with a snap-off hood and deep hand pockets."),
]
HOOK = ('<svg class="rail__hook" viewBox="0 0 120 64" focusable="false"><path d="M60 40V22c0-6 5-10 10-10s9 4 9 9-4 8-8 8" fill="none" stroke="currentColor" stroke-width="3.5" stroke-linecap="round"/>'
        '<path class="rail__bar" d="M8 58 60 38l52 20" fill="none" stroke-width="7" stroke-linecap="round"/></svg>')

def clothing_main():
    items = []
    for i, (title, front, back, price, desc) in enumerate(RAIL):
        ensure_rail_image(front); ensure_rail_image(back)
        fsrc = f"media/apparel/rail/{front}.webp"; bsrc = f"media/apparel/rail/{(back or front)}.webp"
        layers = "".join(f'<span class="rail__layer" style="--z:{z}"><img src="{fsrc}" alt="" loading="lazy" width="600" height="600"></span>' for z in range(-4, 5))
        items.append(f'''<li class="rail__item" role="option" aria-selected="false" tabindex="{0 if i == 0 else -1}" data-rail-item data-title="{html.escape(title)}" data-price="{money(price)}" data-desc="{html.escape(desc)}" data-url="{page_of(title)}"{f' style="--rs: {rail_scale(front)}"' if rail_scale(front) != 1 else ""}>
  <span class="rail__hanger" aria-hidden="true">{HOOK}</span>
  <span class="rail__tag" aria-hidden="true">${price // 100}</span>
  <span class="rail__garment" aria-hidden="true">{layers}<span class="rail__face rail__face--front"><img src="{fsrc}" alt="" loading="lazy" width="600" height="600"></span><span class="rail__face rail__face--back"><img src="{bsrc}" alt="" loading="lazy" width="600" height="600"></span></span>
  <span class="visually-hidden">{html.escape(title)}, {money(price)}</span>
</li>''')
    return f'''<main id="MainContent" class="content" role="main" tabindex="-1">
<link rel="stylesheet" href="assets/clothing-rail.css">
<script type="module" src="assets/clothing-rail.js"></script>
<clothing-rail class="block-section rail-section">
  <div class="rail-section__head"><p class="eyebrow">New season · On the rail</p><h1 class="rail-section__heading">Pull something off the <em>rail</em>.</h1></div>
  <div class="rail" data-rail>
    <div class="rail__rod" aria-hidden="true"><span></span></div>
    <ul class="rail__list" role="listbox" aria-label="Clothing on the rail" data-rail-list>{"".join(items)}</ul>
  </div>
  <div class="rail-detail" aria-live="polite" data-rail-detail>
    <p class="rail-detail__hint" data-rail-hint>Run along the rail. Pick a hanger, click to view the item.</p>
    <div class="rail-detail__product" data-rail-product hidden><p class="rail-detail__title" data-rail-title></p><p class="rail-detail__desc" data-rail-desc></p><p class="rail-detail__price" data-rail-price></p></div>
    <a class="button button--solid rail-detail__cta" href="#collection" data-rail-cta data-default-href="#collection" data-picked-label="Shop item">Shop the piece</a>
  </div>
</clothing-rail>
<section class="block-section" id="collection">
  <div class="section-head"><h2 class="section-title">All clothing</h2><p class="section-count">{len(families(CATALOG))} pieces</p></div>
  <ul class="product-grid" style="--cols: 4">{"".join(family_card(f) for f in families(CATALOG))}</ul>
</section>
</main>'''

# ---------- Clothing catalog: every piece, filed under its menu section and tab ----------
C = lambda n, h: (n, h)
BLK, CHR, BONE, CRM, GRY, OLV, RED_, SAND, SAGE_, SLATE = C("Black", "#18191a"), C("Charcoal", "#3d4045"), C("Bone", "#e9e7e1"), C("Cream", "#efe6d2"), C("Grey", "#9a9ba0"), C("Olive", "#5b6236"), C("Red", "#c4352f"), C("Sand", "#b9a27f"), C("Sage", "#8a9a7c"), C("Slate", "#5d6066")
def P(title, front, back, price, colors, sec, subs, desc, compare=None, rack=True, family=None):
    """family: put a color in its own style (own card, own rack hanger) instead of grouping it by name."""
    return dict(title=title, front=front, back=back, price=price, colors=colors, sec=sec, subs=subs, desc=desc, compare=compare, rack=rack, family=family)
CATALOG = [
    # Tops
    P("Washed Tee — Bone", "tee-washed-white-front", "tee-washed-white-back", 4200, [BONE, BLK], "Tops", ["t-shirts", "new-arrivals"], "Heavyweight cotton tee with a stone-washed finish, dropped shoulders and a thick ribbed collar."),
    P("Washed Tee — Black", "tee-washed-black-front", "tee-washed-black-back", 4200, [BLK, BONE], "Tops", ["t-shirts", "new-arrivals"], "The same boxy heavyweight tee, washed down to a soft faded black."),
    P("Essential Tee — White", "tee-white-front", None, 3800, [C("White", "#f4f4f2"), BLK], "Tops", ["t-shirts", "best-sellers"], "A clean everyday cotton tee with a ribbed crew neck. The one you reach for first."),
    P("Essential Tee — Black", "tee-black-front", None, 3800, [BLK], "Tops", ["t-shirts"], "Everyday cotton tee in solid black with a ribbed crew neck."),
    P("Long Sleeve Tee — Black", "longsleeve-black-front", None, 4800, [BLK], "Tops", ["t-shirts"], "Soft jersey long sleeve in washed black, cut a little roomy through the body."),
    P("Long Sleeve Tee — Ash", "longsleeve-ash-front", "longsleeve-ash-back", 4800, [C("Ash", "#3f413c"), BLK], "Tops", ["t-shirts", "new-arrivals"], "The roomy jersey long sleeve in washed ash, with dropped shoulders and a clean crew neck.", rack=False),
    P("Long Sleeve Tee — Sage", "longsleeve-sage-front", "longsleeve-sage-back", 4800, [C("Sage", "#8a957a"), BLK], "Tops", ["t-shirts", "new-arrivals"], "The roomy jersey long sleeve in soft sage, with dropped shoulders and a clean crew neck.", rack=False),
    P("Classic Long Sleeve — Olive", "classic-longsleeve-olive-front", "classic-longsleeve-olive-back", 4400, [C("Olive", "#7d8670")], "Tops", ["t-shirts", "new-arrivals"], "A lighter, slimmer-cut long sleeve in garment-dyed olive cotton with a ribbed crew and clean cuffs."),
    P("Camp Shirt — Cream", "camp-shirt-cream-front", "camp-shirt-cream-back", 7800, [CRM, BLK], "Tops", ["shirts", "new-arrivals"], "Fluid short-sleeve shirt with an open camp collar, a back yoke and a relaxed, boxy drape."),
    P("Camp Shirt — Black", "camp-shirt-black-front", "camp-shirt-black-back", 7800, [BLK, CRM], "Tops", ["shirts", "new-arrivals", "featured"], "The open-collar camp shirt in black. Easy over a tee or buttoned on its own."),
    P("Flame Hoodie — Black", "flame-hoodie-front", "flame-hoodie-back", 11800, [BLK], "Tops", ["hoodies", "featured"], "Heavyweight black fleece with red chain-stitched flames front and back."),
    P("Heavyweight Hoodie — Black", "hoodie-black-front", "hoodie-black-back", 9800, [BLK, CHR], "Tops", ["hoodies", "best-sellers"], "Dense brushed fleece, cut boxy with dropped shoulders and a lined hood."),
    P("Heavyweight Hoodie — Charcoal", "hoodie-charcoal-front", "hoodie-charcoal-back", 9800, [CHR, BLK], "Tops", ["hoodies", "best-sellers"], "Dense brushed fleece in washed charcoal, cut boxy with dropped shoulders."),
    P("Heavyweight Hoodie — Washed Olive", "hoodie-olive-front", "hoodie-olive-back", 9800, [C("Washed Olive", "#4f5f45")], "Tops", ["hoodies", "new-arrivals"], "Dense brushed fleece, garment-dyed and washed for a soft, lived-in olive. Kangaroo pocket, lined hood, ribbed cuffs and hem, and a boxy fit with dropped shoulders.", family="Heavyweight Hoodie Washed"),
    P("Pocket Hoodie — Heather Grey", "hoodie-grey-front", "hoodie-grey-back", 9200, [GRY], "Tops", ["hoodies"], "Classic heather grey with a kangaroo pocket and a double-layer hood."),
    P("Zip Hoodie — Charcoal", "zip-hoodie-charcoal-front", "zip-hoodie-charcoal-back", 10500, [CHR], "Tops", ["hoodies", "new-arrivals"], "Cropped full-zip hoodie with balloon sleeves, a deep hood and a ribbed hem."),
    P("Zip Hoodie — Black", "zip-hoodie-black-front", "zip-hoodie-black-back", 10500, [BLK], "Tops", ["hoodies", "new-arrivals"], "The boxy full-zip hoodie in black, with balloon sleeves, a deep hood and a kangaroo pocket.", rack=False),
    P("Zip Hoodie — Oxblood", "zip-hoodie-oxblood-front", "zip-hoodie-oxblood-back", 10500, [C("Oxblood", "#5e1d1d")], "Tops", ["hoodies", "new-arrivals", "featured"], "The boxy full-zip hoodie in deep oxblood, with balloon sleeves, a deep hood and a kangaroo pocket.", rack=False),
    P("Zip Hoodie — Brown", "zip-hoodie-brown-front", "zip-hoodie-brown-back", 10500, [C("Brown", "#4a3a1c")], "Tops", ["hoodies", "new-arrivals"], "The boxy full-zip hoodie in earthy brown, with balloon sleeves, a deep hood and a kangaroo pocket.", rack=False),
    P("Hound Hoodie — Black", "hound-hoodie-back", "hound-hoodie-front", 12800, [BLK], "Tops", ["hoodies", "new-arrivals", "featured"], "Heavyweight black fleece with an oversized back print: a snarling hound with an iced-out grill and the line \u201cAll wounds will heal in due time.\u201d Clean front, kangaroo pocket, boxy fit.", rack=False),
    P("Hound Hoodie — Washed", "hound-washed-back", "hound-washed-front", 13800, [C("Washed Black", "#3a3a3c")], "Tops", ["hoodies", "new-arrivals", "featured"], "Heavyweight fleece, garment-washed to a faded charcoal with a soft, broken-in hand. Oversized \u201cLove Bites\u201d back print of the iced-out hound; clean front, kangaroo pocket, dropped shoulders and a boxy fit.", family="Hound Hoodie Washed"),
    P("Zip Hoodie — Slate", "zip-hoodie-slate-front", "zip-hoodie-slate-back", 10500, [C("Slate", "#6f7c88")], "Tops", ["hoodies", "new-arrivals"], "The boxy full-zip hoodie in washed slate blue, with balloon sleeves, a deep hood and a kangaroo pocket.", rack=False),
    P("Crewneck Sweatshirt — Black", "crew-black-front", "crew-black-back", 8500, [BLK], "Tops", ["sweaters"], "Brushed-back fleece crewneck with ribbed cuffs and hem. Built for layering."),
    P("Crewneck Sweatshirt — Ash", "crew-ash-front", "crew-ash-back", 8500, [C("Ash", "#3f413c")], "Tops", ["sweaters", "new-arrivals"], "The brushed-back fleece crewneck in ash, with ribbed cuffs and hem.", rack=False),
    P("Oversized Crew — Charcoal", "oversized-crew-charcoal-front", "oversized-crew-charcoal-back", 9000, [CHR, C("Light Grey", "#c4c4c6")], "Tops", ["sweaters", "new-arrivals"], "Roomy fleece crewneck with deep dropped shoulders, full balloon sleeves and a ribbed hem."),
    P("Oversized Crew — Light Grey", "oversized-crew-grey-front", "oversized-crew-grey-back", 9000, [C("Light Grey", "#c4c4c6"), CHR], "Tops", ["sweaters", "new-arrivals"], "The roomy balloon-sleeve crewneck in light grey fleece.", rack=False),
    P("Marl Crew Knit — Charcoal", "knit-charcoal-front", None, 14000, [CHR], "Tops", ["sweaters"], "Chunky marl knit with raglan sleeves and a ribbed crew neck."),
    P("Zip Knit — Camel", "zip-knit-camel-front", "zip-knit-camel-back", 15500, [C("Camel", "#b8977a"), BLK], "Tops", ["sweaters", "new-arrivals", "featured"], "Chunky fisherman-rib knit with a full zip and a wide fold-down collar."),
    P("Zip Knit — Black", "zip-knit-black-front", "zip-knit-black-back", 15500, [BLK, C("Camel", "#b8977a")], "Tops", ["sweaters", "new-arrivals"], "The full-zip fisherman-rib knit in black, with a wide fold-down collar."),
    P("Quarter-Zip Polo — Cream", "quarter-zip-cream-front", "quarter-zip-cream-back", 9500, [CRM], "Tops", ["sweaters", "new-arrivals"], "Soft fleece pullover with a polo collar, a metal quarter-zip and ribbed cuffs."),
    P("Racerback Bra — Black", "sports-bra-black-front", "sports-bra-black-back", 4800, [BLK, GRY], "Tops", ["sports-bras", "new-arrivals"], "Smooth stretch racerback with a wide underband. Made to move."),
    P("Racerback Bra — Grey", "sports-bra-grey-front", "sports-bra-grey-back", 4800, [GRY, BLK], "Tops", ["sports-bras", "new-arrivals"], "The stretch racerback in soft grey, with a wide underband."),
    P("Racerback Bra — Sky", "sports-bra-sky-front", "sports-bra-sky-back", 4800, [C("Sky", "#7f9fb4")], "Tops", ["sports-bras", "new-arrivals"], "The stretch racerback in soft sky blue, with a wide underband.", rack=False),
    P("Keyhole Sports Bra — Sand", "keyhole-bra-sand-front", "keyhole-bra-sand-back", 5400, [C("Sand", "#cdbda6")], "Tops", ["sports-bras", "new-arrivals"], "Sculpting racerback bra in sand with a keyhole back and a ribbed underband that stays put."),
    # Bottoms
    P("Cargo Pant — Olive", "cargo-olive-front", None, 11000, [OLV], "Bottoms", ["pants", "best-sellers"], "Relaxed cotton twill cargos in olive with a straight leg and flapped side pockets."),
    P("Belted Trouser — Khaki", "trouser-khaki-front", None, 12500, [C("Khaki", "#5f5a48")], "Bottoms", ["pants"], "Straight trouser in khaki twill with a self belt.", rack=False),
    P("Pleated Trouser — Charcoal", "trouser-charcoal-front", None, 13500, [CHR], "Bottoms", ["pants"], "Wide pleated trouser in charcoal suiting."),
    P("Wide-Leg Jean — Washed Grey", "jeans-grey-front", "jeans-grey-back", 12800, [GRY, BLK], "Bottoms", ["pants", "new-arrivals"], "High-rise wide-leg denim in a faded grey wash with whiskering at the hips."),
    P("Wide-Leg Jean — Washed Black", "jeans-black-front", "jeans-black-back", 12800, [BLK, GRY], "Bottoms", ["pants", "new-arrivals", "featured"], "High-rise wide-leg denim washed to a soft black, with contrast stitching."),
    P("Track Pant — Red", "track-pant-red-front", "track-pant-red-back", 9800, [RED_, BLK], "Bottoms", ["pants", "new-arrivals"], "Straight-leg track pant in red fleece with white side stripes and a drawstring waist."),
    P("Track Pant — Black", "track-pant-black-front", "track-pant-black-back", 9800, [BLK, RED_], "Bottoms", ["pants", "new-arrivals"], "The striped track pant in black fleece with a drawstring waist."),
    P("Fleece Short — Black", "shorts-black-front", "shorts-black-back", 6500, [BLK], "Bottoms", ["shorts", "new-arrivals"], "Washed black fleece shorts with a white drawcord and back welt pockets."),
    P("Chino Short — Charcoal", "chino-short-charcoal-front", "chino-short-charcoal-back", 6800, [CHR, C("Stone Grey", "#7d7f84"), C("Sage", "#8e9c84")], "Bottoms", ["shorts", "new-arrivals", "best-sellers"], "Cotton twill chino short with slant pockets, a button back pocket and a clean 9-inch inseam."),
    P("Chino Short — Stone Grey", "chino-short-grey-front", "chino-short-grey-back", 6800, [C("Stone Grey", "#7d7f84"), CHR, C("Sage", "#8e9c84")], "Bottoms", ["shorts", "new-arrivals"], "The everyday chino short in stone grey twill, with slant pockets and a button back pocket."),
    P("Chino Short — Sage", "chino-short-sage-front", "chino-short-sage-back", 6800, [C("Sage", "#8e9c84"), CHR, C("Stone Grey", "#7d7f84")], "Bottoms", ["shorts", "new-arrivals"], "Soft sage cotton twill in our chino short cut. Easy with a white tee and clean sneakers."),
    P("Plaid Short — Olive Check", "plaid-short-olive-front", None, 7400, [OLV], "Bottoms", ["shorts"], "Brushed cotton short in an olive glen check, with a matched waistband and slant pockets."),
    P("Pleated Short — Ice Blue", "pleated-short-ice-front", None, 8800, [C("Ice Blue", "#b7cbd3")], "Bottoms", ["shorts", "featured"], "Tailored single-pleat short in pale ice blue, with a pressed crease and turned-up cuffs."),
    P("Training Short — Blush", "training-short-blush-front", "training-short-blush-back", 5200, [C("Blush", "#c9a0a6"), C("Butter", "#d9cd8c")], "Bottoms", ["shorts", "new-arrivals"], "Lightweight woven training short with an elastic waist, side pockets and split hems."),
    P("Training Short — Butter", "training-short-butter-front", "training-short-butter-back", 4200, [C("Butter", "#d9cd8c"), C("Blush", "#c9a0a6")], "Bottoms", ["shorts"], "The quick-dry training short in soft butter yellow, with an elastic waist and split hems.", compare=5200),
    P("Herringbone Sweatshort — Charcoal", "sweatshort-herringbone-front", None, 6200, [CHR], "Bottoms", ["shorts"], "Textured herringbone sweatshort with an elastic waist, a cream drawcord and deep hand pockets."),
    # Outerwear
    P("Down Jacket — Olive", "puffer-olive-front", None, 24500, [OLV], "Outerwear", ["coats", "featured"], "A boxy down puffer in glossy olive nylon with raglan sleeves and a high collar."),
    P("Hooded Puffer — Ochre", "puffer-ochre-front", None, 26500, [C("Ochre", "#d39a3a")], "Outerwear", ["coats"], "High-shine ochre puffer with a snap-off hood and deep hand pockets."),
    P("Puffer Jacket — Blaze", "puffer-orange-front", None, 23500, [C("Blaze", "#ea4a22")], "Outerwear", ["coats"], "Bright blaze-orange puffer with a stand collar and elastic cuffs."),
    P("Bomber Jacket — Sage", "bomber-sage-front", None, 18500, [SAGE_], "Outerwear", ["jackets"], "Sage nylon bomber with a ribbed collar, cuffs and hem."),
    P("Work Jacket — Black", "work-jacket-black-front", "work-jacket-black-back", 21500, [BLK], "Outerwear", ["jackets", "new-arrivals", "featured"], "Wool-blend work jacket with a point collar, flap pockets, snap cuffs and a seamed back."),
    P("Puffer Vest — Red", "vest-red-front", "vest-red-back", 11500, [RED_, BLK], "Outerwear", ["vests"], "Quilted puffer vest in red with a stand collar and zip pockets.", compare=14500),
    P("Puffer Vest — Black", "vest-black-front", "vest-black-back", 14500, [BLK, RED_], "Outerwear", ["vests", "best-sellers"], "Quilted puffer vest in black with a stand collar and zip pockets."),
    P("Quilted Vest — Purple", "vest-purple-front", "vest-purple-back", 14500, [C("Purple", "#7a3cc0")], "Outerwear", ["vests"], "Box-quilted vest in violet nylon with a tall stand collar, a two-way zip and snap hand pockets."),
    P("Down Vest — Navy", "down-vest-navy-front", None, 15500, [C("Navy", "#1f2b55")], "Outerwear", ["vests", "new-arrivals"], "Matte navy down vest with a tall funnel collar and bold silver zips at the chest and pockets."),
    P("Hooded Vest — Olive", "hooded-vest-olive-front", None, 16500, [OLV], "Outerwear", ["vests", "new-arrivals"], "Quilted olive vest with a drawcord hood and two snap-flap cargo pockets."),
    P("Field Jacket — Olive", "field-jacket-olive-front", None, 19500, [OLV], "Outerwear", ["jackets", "new-arrivals", "featured"], "Water-resistant field jacket with a drawcord hood, four utility pockets and tab cuffs."),
    P("Trucker Jacket — Mid Wash", "trucker-jacket-denim-front", None, 13800, [C("Mid Wash", "#4f6f9a")], "Outerwear", ["jackets", "best-sellers"], "Classic rigid-denim trucker in a worn-in mid wash, with flap chest pockets and metal shank buttons."),
    P("Moto Jacket — Black Leather", "moto-jacket-black-front", None, 39500, [BLK], "Outerwear", ["jackets", "featured"], "Smooth lambskin biker with an asymmetric zip, snap lapels, a belted hem and zipped cuffs."),
    P("Shell Jacket — Graphite", "shell-jacket-graphite-front", "shell-jacket-graphite-back", 21000, [C("Graphite", "#3e403d"), C("Stone", "#b3aa96")], "Outerwear", ["jackets", "new-arrivals", "featured"], "Waterproof hooded shell in graphite with a storm placket, angled chest zips and elastic cuffs."),
    P("Shell Jacket — Stone", "shell-jacket-stone-front", "shell-jacket-stone-back", 21000, [C("Stone", "#b3aa96"), C("Graphite", "#3e403d")], "Outerwear", ["jackets", "new-arrivals"], "The waterproof hooded shell in stone, with a storm placket, angled chest zips and elastic cuffs.", rack=False),
    P("Harrington Jacket — Olive", "harrington-olive-front", "harrington-olive-back", 16500, [C("Olive", "#4c5636")], "Outerwear", ["jackets", "new-arrivals"], "Washed cotton jacket in olive with a stand collar, snap flap pockets and a gathered elastic hem."),
    P("Cord Jacket — Brown", "cord-jacket-brown-front", "cord-jacket-brown-back", 17500, [C("Brown", "#4b2a26"), BLK], "Outerwear", ["jackets", "new-arrivals", "featured"], "Wide-wale corduroy zip jacket in rich brown, with a point collar, flap chest pockets and a lined body."),
    P("Cord Jacket — Black", "cord-jacket-black-front", "cord-jacket-black-back", 17500, [BLK, C("Brown", "#4b2a26")], "Outerwear", ["jackets", "new-arrivals"], "The corduroy zip jacket in black, with a point collar, a yoked back and buttoned waist tabs.", rack=False),
    P("Track Set — Navy", "track-set-navy-front", None, 12500, [C("Navy", "#1f2b55")], "Outerwear", ["jackets", "new-arrivals"], "Matching stand-collar track jacket and drawcord short in soft navy tricot, with a contrast white zip."),
    P("Cropped Puffer — Lime", "cropped-puffer-lime-front", "cropped-puffer-lime-side", 22500, [C("Lime", "#9cc23a")], "Outerwear", ["coats", "new-arrivals"], "High-shine cropped puffer in lime with a funnel collar, a packaway hood and elastic cuffs."),
    P("Down Puffer — Black", "puffer-black-front", "puffer-black-back", 26000, [BLK, C("White", "#f4f4f2")], "Outerwear", ["coats", "best-sellers"], "Boxy matte black down puffer with a high collar, a snap sleeve pocket and storm cuffs."),
    P("Hooded Parka — Forest", "hooded-parka-forest-front", None, 29500, [C("Forest", "#3f5a3a")], "Outerwear", ["coats", "best-sellers"], "Insulated mid-length parka in forest green with a storm hood, snap placket and cargo pockets."),
    P("Alpine Puffer — White", "alpine-puffer-white-front", "alpine-puffer-white-alt", 28500, [C("White", "#f4f4f2"), BLK], "Outerwear", ["coats", "featured"], "Bright white quilted puffer with a lined hood, black taped zips and a chest pocket."),
    P("Utility Puffer — Grey", "utility-puffer-grey-front", None, 27500, [GRY], "Outerwear", ["coats"], "Hooded grey puffer with a storm placket, bellows pockets and a zip sleeve pocket."),
    # Accessories
    P("Canvas Tote — Slate", "tote-slate-front", None, 3800, [SLATE], "Accessories", ["bags", "new-arrivals"], "Heavy cotton canvas tote with long webbing handles. Fits a laptop and then some."),
    P("Canvas Tote — Sage", "tote-sage-front", None, 3800, [SAGE_], "Accessories", ["bags", "new-arrivals"], "The heavy canvas tote in sage, with long webbing handles."),
    P("Canvas Tote — Sand", "tote-sand-front", None, 3800, [SAND], "Accessories", ["bags", "new-arrivals"], "The heavy canvas tote in sand, with long webbing handles."),
    P("Canvas Tote — Charcoal", "tote-charcoal-front", None, 3800, [CHR], "Accessories", ["bags", "new-arrivals"], "The heavy canvas tote in charcoal, with long webbing handles."),
    P("Ribbed Beanie — Charcoal", "beanie-charcoal-front", None, 3200, [CHR], "Accessories", ["hats", "best-sellers"], "A chunky rib knit with a deep fold-over cuff. Soft, warm and made to sit just above the ears."),
    P("Ribbed Beanie — Brown", "beanie-brown-front", None, 3200, [C("Brown", "#6e4a2a")], "Accessories", ["hats", "best-sellers"], "The chunky rib beanie in warm brown, with a deep fold-over cuff."),
    P("Ribbed Beanie — Navy", "beanie-navy-front", None, 3200, [C("Navy", "#22325a")], "Accessories", ["hats", "new-arrivals"], "The chunky rib beanie in deep navy, with a deep fold-over cuff."),
    P("Ribbed Beanie — Sand", "beanie-sand-front", None, 3200, [C("Sand", "#b9a989")], "Accessories", ["hats", "new-arrivals"], "The chunky rib beanie in soft sand, with a deep fold-over cuff."),
    P("Fine Rib Beanie — Black Marl", "fine-beanie-black-front", None, 3000, [C("Black Marl", "#2f3134")], "Accessories", ["hats", "new-arrivals"], "A slimmer fine-gauge rib in black and grey marl, with a clean turned-up cuff. Sits close without bulk."),
    P("Fine Rib Beanie — Charcoal", "fine-beanie-charcoal-front", None, 3000, [CHR], "Accessories", ["hats", "new-arrivals"], "The fine-gauge rib beanie in heathered charcoal, with a clean turned-up cuff."),
    P("Washed Cap — Navy", "cap-washed-navy-front", None, 3400, [C("Navy", "#22325a")], "Accessories", ["hats", "new-arrivals"], "Six-panel cotton twill cap, garment-washed for a soft broken-in feel, with a curved stitched brim and an adjustable strap."),
    P("Washed Cap — Black", "cap-washed-black-front", None, 3400, [BLK], "Accessories", ["hats", "new-arrivals", "best-sellers"], "The washed six-panel cap in faded black, with a curved stitched brim and an adjustable strap."),
    P("Washed Cap — Khaki", "cap-washed-khaki-front", None, 3400, [C("Khaki", "#a89c84")], "Accessories", ["hats", "new-arrivals"], "The washed six-panel cap in khaki twill, with a curved stitched brim and an adjustable strap."),
    P("Distressed Cap — Black", "cap-distressed-black-front", None, 3800, [BLK], "Accessories", ["hats", "new-arrivals"], "Heavily washed black twill with frayed edges, worn-in eyelets and contrast white stitching across the brim. No two look the same."),
    P("Two-Tone Cap — Charcoal", "cap-two-tone-front", None, 3600, [C("Charcoal / Khaki", "#3a3d45")], "Accessories", ["hats", "new-arrivals"], "Washed six-panel cotton cap with a charcoal crown, a khaki brim and an adjustable strap."),
]

SALE_PICKS = {  # title: sale price in cents (the current price becomes the original)
    "Washed Tee — Black": 3200, "Camp Shirt — Black": 5800, "Long Sleeve Tee — Ash": 3600, "Zip Knit — Black": 11500,
    "Track Pant — Black": 7400, "Bomber Jacket — Sage": 13900, "Hooded Puffer — Ochre": 19900, "Cord Jacket — Black": 13500,
    "Canvas Tote — Charcoal": 2800,
}
for _p in CATALOG:
    if _p["title"] in SALE_PICKS and not _p["compare"]:
        _p["compare"], _p["price"] = _p["price"], SALE_PICKS[_p["title"]]

# Collection-style pages reached from New Drops and Sale. Same layout as the section pages,
# each with its own twist: Featured opens on the catalogue browser, Best Sellers are ranked,
# Sale shows the saving on every card.
VIEWS = {
    "Featured": dict(match=lambda p: "featured" in p["subs"], eyebrow="New Drops · Featured",
                     heading="Picked for the <em>season</em>.", intro="The pieces we'd build a wardrobe around right now.", top="browser"),
    "New Arrivals": dict(match=lambda p: "new-arrivals" in p["subs"], eyebrow="New Drops · New Arrivals",
                         heading="Just off the <em>truck</em>.", intro="Everything that landed this month, one hanger per style.", top="rail"),
    "Best Sellers": dict(match=lambda p: "best-sellers" in p["subs"], eyebrow="New Drops · Best Sellers",
                         heading="What everyone's <em>wearing</em>.", intro="Our most-bought pieces, ranked.", top="rail", rank=True),
    "Sale": dict(match=lambda p: bool(p["compare"]), eyebrow="Sale",
                 heading="Last call, <em>marked down</em>.", intro="Final colors and sizes at a better price. When they're gone, they're gone.", top="rail", sale=True),
}

def view_main(name):
    v = VIEWS[name]
    items = [p for sec in ALL_CLOTHING_SECS for p in CATALOG if p["sec"] == sec and v["match"](p)]
    fams = families(items)
    if v.get("rank"):
        order = ["Heavyweight Hoodie", "Cargo Pant", "Chino Short", "Down Puffer", "Washed Tee", "Puffer Vest", "Essential Tee", "Trucker Jacket", "Hooded Parka", "Ribbed Beanie"]
        fams.sort(key=lambda f: order.index(family_key(f[0])[1]) if family_key(f[0])[1] in order else 99)
    links = [sec for sec in ALL_CLOTHING_SECS if any(p["sec"] == sec for p in items)]
    subs = lambda p: " ".join([slug(p["sec"])] + p["subs"])
    tabs = '<button type="button" class="chip" data-filter="all" aria-pressed="true">All</button>' + "".join(
        f'<button type="button" class="chip" data-filter="{slug(l)}" aria-pressed="false">{html.escape(l)}</button>' for l in links)
    cards = []
    for i, f in enumerate(fams):
        c = family_card(f).replace("<li><article", f'<li data-subs="{" ".join(dict.fromkeys(t for m in f for t in subs(m).split()))}"><article', 1)
        if v.get("rank"):
            c = c.replace('<a class="card-product__media"', f'<span class="rank-badge" aria-label="Number {i + 1}">{i + 1:02d}</span><a class="card-product__media"', 1)
        if v.get("sale") and f[0]["compare"]:
            off = round((1 - f[0]["price"] / f[0]["compare"]) * 100)
            c = c.replace('<span class="badge badge--accent">Sale</span>', f'<span class="badge badge--accent">−{off}%</span>', 1)
        cards.append(c)
    rail = [f[0] for f in fams if f[0]["sec"] != "Accessories" and f[0].get("rack", True)][:16]
    if v["top"] == "browser":
        top = (f'<section class="block-section rail-section"><div class="rail-section__head"><p class="eyebrow">{v["eyebrow"]}</p>'
               f'<h1 class="rail-section__heading">{v["heading"]}</h1><p class="rail-section__intro">{v["intro"]}</p></div></section>'
               + browser_section([browser_item(f[0]) for f in fams][:6], "Featured"))
    else:
        top = f'''<link rel="stylesheet" href="assets/clothing-rail.css">
<script type="module" src="assets/clothing-rail.js"></script>
<clothing-rail class="block-section rail-section">
  <div class="rail-section__head"><p class="eyebrow">{v["eyebrow"]}</p><h1 class="rail-section__heading">{v["heading"]}</h1><p class="rail-section__intro">{v["intro"]}</p></div>
  <div class="rail" data-rail>
    <div class="rail__rod" aria-hidden="true"><span></span></div>
    <ul class="rail__list" role="listbox" aria-label="{name} on the rail" data-rail-list>{"".join(rail_item(i, p, subs(p)) for i, p in enumerate(rail))}</ul>
  </div>
  <div class="rail-detail" aria-live="polite" data-rail-detail>
    <p class="rail-detail__hint" data-rail-hint>Run along the rail. Pick a hanger, click to view the item.</p>
    <div class="rail-detail__product" data-rail-product hidden><p class="rail-detail__title" data-rail-title></p><p class="rail-detail__desc" data-rail-desc></p><p class="rail-detail__price" data-rail-price></p></div>
    <a class="button button--solid rail-detail__cta" href="#collection" data-rail-cta data-default-href="#collection" data-picked-label="Shop item">Shop the piece</a>
  </div>
</clothing-rail>'''
    return f'''<main id="MainContent" class="content" role="main" tabindex="-1">
{top}
<section class="block-section" id="collection" data-filter-scope>
  <div class="section-head"><h2 class="section-title">{name}</h2><p class="section-count" data-filter-count>{len(fams)} pieces</p></div>
  <div class="filter-chips" role="group" aria-label="Filter {name}">{tabs}</div>
  <ul class="product-grid" style="--cols: 4">{"".join(cards)}</ul>
  <p class="filter-empty" data-filter-empty hidden>Nothing here right now. Check back soon.</p>
</section>
<style>
.product-grid > li {{ position: relative; }}
.rank-badge {{ position: absolute; z-index: 2; top: 12px; left: 12px; min-width: 40px; height: 40px; padding: 0 10px; display: grid; place-items: center;
  border-radius: 999px; background: var(--color-text); color: var(--color-bg); font: 800 15px/1 var(--font-heading); letter-spacing: .02em; pointer-events: none; }}
</style>
<script>
(() => {{
  const scope = document.querySelector('[data-filter-scope]');
  const chips = [...scope.querySelectorAll('[data-filter]')];
  const items = [...document.querySelectorAll('[data-subs]')];
  const count = scope.querySelector('[data-filter-count]'), empty = scope.querySelector('[data-filter-empty]');
  const apply = (f) => {{
    if (!chips.some(c => c.dataset.filter === f)) f = 'all';
    chips.forEach(c => c.setAttribute('aria-pressed', String(c.dataset.filter === f)));
    let n = 0;
    items.forEach(el => {{ const on = f === 'all' || el.dataset.subs.split(' ').includes(f); el.hidden = !on; if (on && el.closest('.product-grid')) n++; }});
    count.textContent = n + (n === 1 ? ' piece' : ' pieces'); empty.hidden = n > 0;
    document.querySelector('clothing-rail')?.dispatchEvent(new CustomEvent('rail:refresh'));
    history.replaceState(null, '', f === 'all' ? location.pathname : '#' + f);
  }};
  chips.forEach(c => c.addEventListener('click', () => apply(c.dataset.filter)));
  apply(location.hash.slice(1) || 'all');
}})();
</script>
</main>'''

def catalog_for(section):
    if section == "New Drops":
        tags = {"featured", "new-arrivals", "best-sellers"}
        return [p for p in CATALOG if tags & set(p["subs"])]
    return [p for p in CATALOG if p["sec"] == section]

_RS = {}
def rail_scale(name):
    """Very wide photos fill less height on the rack; scale them up to match (capped)."""
    if name not in _RS:
        from PIL import Image
        try:
            box = Image.open(os.path.join(MEDIA, "apparel", "rail", name + ".webp")).getchannel("A").getbbox()
            h = box[3] - box[1]
            _RS[name] = round(min(1.4, 470 / h), 3) if h < 440 else 1
        except Exception:
            _RS[name] = 1
    return _RS[name]

def ensure_rail_image(name):
    """The rack uses a 600px copy of each photo, top-aligned under the hanger. Make it if it's missing."""
    if not name:
        return
    dst = os.path.join(MEDIA, "apparel", "rail", name + ".webp")
    if os.path.exists(dst):
        return
    from PIL import Image
    im = Image.open(os.path.join(MEDIA, "apparel", name + ".webp")).convert("RGBA")
    im = im.crop(im.getchannel("A").getbbox())
    k = min(584 / im.width, 540 / im.height)
    im = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS)
    out = Image.new("RGBA", (600, 600), (0, 0, 0, 0))
    out.paste(im, ((600 - im.width) // 2, 10), im)
    out.save(dst, "WEBP", quality=86, method=6)
    if os.path.isdir(os.path.join(OUT, "media", "apparel", "rail")):
        shutil.copy(dst, os.path.join(OUT, "media", "apparel", "rail", name + ".webp"))

def rail_item(i, p, subs):
    ensure_rail_image(p["front"]); ensure_rail_image(p["back"])
    fsrc = f"media/apparel/rail/{p['front']}.webp"; bsrc = f"media/apparel/rail/{p['back'] or p['front']}.webp"
    layers = "".join(f'<span class="rail__layer" style="--z:{z}"><img src="{fsrc}" alt="" loading="lazy" width="600" height="600"></span>' for z in range(-4, 5))
    return f'''<li class="rail__item" role="option" aria-selected="false" tabindex="{0 if i == 0 else -1}" data-rail-item data-subs="{subs}" data-title="{html.escape(p['title'])}" data-price="{money(p['price'])}" data-desc="{html.escape(p['desc'])}" data-url="{page_of(p['title'])}"{f' style="--rs: {rail_scale(p["front"])}"' if rail_scale(p["front"]) != 1 else ""}>
  <span class="rail__hanger" aria-hidden="true">{HOOK}</span>
  <span class="rail__tag" aria-hidden="true">${p['price'] // 100}</span>
  <span class="rail__garment" aria-hidden="true">{layers}<span class="rail__face rail__face--front"><img src="{fsrc}" alt="" loading="lazy" width="600" height="600"></span><span class="rail__face rail__face--back"><img src="{bsrc}" alt="" loading="lazy" width="600" height="600"></span></span>
  <span class="visually-hidden">{html.escape(p['title'])}, {money(p['price'])}</span>
</li>'''

SECTION_COPY = {
    "New Drops": ("Fresh off the <em>rail</em>.", "Featured pieces, the newest arrivals and what everyone's buying."),
    "Tops": ("Tops for every <em>layer</em>.", "Tees, shirts, hoodies, knits and sports bras."),
    "Bottoms": ("Bottoms that <em>move</em>.", "Denim, trousers, track pants and shorts."),
    "Outerwear": ("Built for the <em>cold</em>.", "Puffers, jackets and vests."),
    "Accessories": ("The <em>finishing</em> touches.", "Canvas totes and knit hats."),
    "Clothing": ("Every piece on one <em>rail</em>.", "Tops, bottoms and outerwear on the rail, with accessories below."),
}

ALL_CLOTHING_SECS = ["Tops", "Bottoms", "Outerwear", "Accessories"]
# All clothing rack: 3 pairs per section. Edit freely; titles that don't exist are skipped.
ALL_RACK_PAIRS = [
    ("Washed Tee — Bone", "Long Sleeve Tee — Black"), ("Camp Shirt — Cream", "Camp Shirt — Black"), ("Flame Hoodie — Black", "Heavyweight Hoodie — Charcoal"),
    ("Wide-Leg Jean — Washed Grey", "Wide-Leg Jean — Washed Black"), ("Track Pant — Red", "Track Pant — Black"), ("Fleece Short — Black", "Chino Short — Sage"),
    ("Work Jacket — Black", "Trucker Jacket — Mid Wash"), ("Puffer Vest — Red", "Down Vest — Navy"), ("Cropped Puffer — Lime", "Down Puffer — Black"),
]

def section_main(section):
    if section == "Clothing":
        links = ALL_CLOTHING_SECS
        items = [p for sec in ALL_CLOTHING_SECS for p in CATALOG if p["sec"] == sec]
        subs = lambda p: " ".join([slug(p["sec"])] + p["subs"])
    else:
        links = dict(_tabs["Clothing"])[section]
        items = catalog_for(section)
        subs = lambda p: " ".join(p["subs"])
    rail = [p for p in items if p["sec"] != "Accessories" and p.get("rack", True)]
    if section in ("Tops", "Bottoms", "Outerwear"):
        # Every style once, in the color shown first on its card.
        rail = [f[0] for f in families(items) if f[0].get("rack", True)]
    if section == "Clothing":   # keep the all-clothing rack readable: 3 per section, pieces with a back photo first
        def pick3(sec):
            cand = sorted([r for r in rail if r["sec"] == sec], key=lambda r: r["back"] is None)
            out, seen = [], set()
            for r in cand:                      # different styles first, then fill
                if family_key(r) not in seen: seen.add(family_key(r)); out.append(r)
            out += [r for r in cand if r not in out]
            return out[:3]
        # Curated pairs: two of a kind side by side (a style and its partner) so the rack shows variety.
        by_title = {q["title"]: q for q in rail}
        curated = [by_title[t] for pair in ALL_RACK_PAIRS for t in pair if t in by_title]
        rail = curated if len(curated) >= 6 else [q for sec in ("Tops", "Bottoms", "Outerwear") for q in pick3(sec)]
    tabs = '<button type="button" class="chip" data-filter="all" aria-pressed="true">All</button>' + "".join(
        f'<button type="button" class="chip" data-filter="{slug(l)}" aria-pressed="false">{html.escape(l)}</button>' for l in links)
    cards = "".join(family_card(f).replace("<li><article", f'<li data-subs="{" ".join(dict.fromkeys(t for m in f for t in subs(m).split()))}"><article', 1) for f in families(items))
    heading, intro = SECTION_COPY[section]
    rail_html = ""
    if rail:
        rail_html = f'''
  <div class="rail" data-rail>
    <div class="rail__rod" aria-hidden="true"><span></span></div>
    <ul class="rail__list" role="listbox" aria-label="{section} on the rail" data-rail-list>{"".join(rail_item(i, p, subs(p)) for i, p in enumerate(rail))}</ul>
  </div>
  <div class="rail-detail" aria-live="polite" data-rail-detail>
    <p class="rail-detail__hint" data-rail-hint>Run along the rail. Pick a hanger, click to view the item.</p>
    <div class="rail-detail__product" data-rail-product hidden><p class="rail-detail__title" data-rail-title></p><p class="rail-detail__desc" data-rail-desc></p><p class="rail-detail__price" data-rail-price></p></div>
    <a class="button button--solid rail-detail__cta" href="#collection" data-rail-cta data-default-href="#collection" data-picked-label="Shop item">Shop the piece</a>
  </div>'''
    return f'''<main id="MainContent" class="content" role="main" tabindex="-1">
<link rel="stylesheet" href="assets/clothing-rail.css">
<script type="module" src="assets/clothing-rail.js"></script>
<clothing-rail class="block-section rail-section">
  <div class="rail-section__head"><p class="eyebrow">{"Clothing · All" if section == "Clothing" else "Clothing · " + section}</p><h1 class="rail-section__heading">{heading}</h1><p class="rail-section__intro">{intro}</p></div>{rail_html}
</clothing-rail>
<section class="block-section" id="collection" data-filter-scope>
  <div class="section-head"><h2 class="section-title">{"All clothing" if section == "Clothing" else section}</h2><p class="section-count" data-filter-count>{len(families(items))} pieces</p></div>
  <div class="filter-chips" role="group" aria-label="Filter {section}">{tabs}</div>
  <ul class="product-grid" style="--cols: 4">{cards}</ul>
  <p class="filter-empty" data-filter-empty hidden>Nothing here yet. Designs are on the way.</p>
</section>
<script>
(() => {{
  const scope = document.querySelector('[data-filter-scope]');
  const chips = [...scope.querySelectorAll('[data-filter]')];
  const items = [...document.querySelectorAll('[data-subs]')];
  const count = scope.querySelector('[data-filter-count]'), empty = scope.querySelector('[data-filter-empty]');
  const apply = (f, push) => {{
    if (!chips.some(c => c.dataset.filter === f)) f = 'all';
    chips.forEach(c => c.setAttribute('aria-pressed', String(c.dataset.filter === f)));
    let n = 0;
    items.forEach(el => {{ const on = f === 'all' || el.dataset.subs.split(' ').includes(f); el.hidden = !on; if (on && el.closest('.product-grid')) n++; }});
    count.textContent = n + (n === 1 ? ' piece' : ' pieces'); empty.hidden = n > 0;
    document.querySelector('clothing-rail')?.dispatchEvent(new CustomEvent('rail:refresh'));
    if (push) history.replaceState(null, '', f === 'all' ? location.pathname : '#' + f);
  }};
  chips.forEach(c => c.addEventListener('click', () => apply(c.dataset.filter, true)));
  addEventListener('hashchange', () => apply(location.hash.slice(1)));
  apply(location.hash.slice(1) || 'all');
}})();
</script>
</main>'''

# ---------- Shoes: Lifestyle sections (Street, Casual, Comfort, Professional) ----------
SH = "media/shoes"
def S_(id, handle, key, title, subtitle, sku, price, colors, section, details, release="Nov 12, 2026"):
    has_top = os.path.exists(os.path.join(MEDIA, "shoes", f"{key}-top.webp"))  # some shoes only have two photos
    return dict(id=id, handle=handle, title=title, subtitle=subtitle, mode="still", still=f"{SH}/{key}-side.webp",
                thumb=f"{SH}/{key}-side.webp", pair=f"{SH}/{key}-pair.webp", side=f"{SH}/{key}-side.webp", top=f"{SH}/{key}-top.webp" if has_top else None,
                sku=sku, price=price, release=release, details=details, colors=colors, sizes=["8", "9", "10", "11", "12"], section=section)
SHOES = [
    S_(29, "club-low-white", "club-white", "Club Low", "White", "OV4001-100", 9500, [("White", "#f3f3f1")], "Street",
       "A clean everyday low-top in triple white: smooth upper, tonal laces, a padded collar and a stitched rubber cupsole.", release="Nov 14, 2026"),
    S_(21, "terrace-suede-olive", "suede-olive", "Terrace Suede", "Olive", "OV4101-340", 16500, [("Olive", "#5b6236")], "Street",
       "Brushed olive suede on a retro terrace shape, with tonal stitching, a pull loop at the heel and a dark rubber cupsole."),
    S_(22, "platform-low-black", "leather-black", "Platform Low", "Black", "OV4102-001", 17500, [("Black", "#18191a")], "Casual",
       "Pebbled black leather on a chunky platform sole, with knotted laces and a smooth leather toe."),
    S_(23, "two-tone-low-brown", "leather-brown", "Two-Tone Low", "Espresso", "OV4201-210", 18500, [("Espresso", "#3b2a20")], "Casual",
       "Burnished espresso leather with nubuck overlays at the laces and heel, on a soft gum-fade sole."),
    S_(24, "court-classic-navy", "leather-navy", "Court Classic", "Navy", "OV4301-410", 16000, [("Navy", "#1f2a33")], "Comfort",
       "Soft tumbled navy leather with a padded collar, a cushioned leather footbed and a light crepe-gum sole."),
    S_(25, "double-monk-olive", "monk-olive", "Double Monk", "Dark Olive", "OV4401-330", 24500, [("Dark Olive", "#3c3f2c")], "Professional",
       "Hand-burnished dark olive calf with a brogued cap toe, twin buckle straps, a red leather lining and a stacked rubber sole."),
    S_(30, "retro-runner-grey-navy", "retro-greynavy", "Retro Runner", "Grey / Navy", "OV4302-041", 14000, [("Grey / Navy", "#9a9ca3")], "Comfort",
       "A cushioned retro runner for all-day wear: grey suede, black mesh and smooth white leather with navy piping, a padded collar and a soft wedge midsole.", release="Nov 13, 2026"),
    S_(32, "volt-trainer-neon-lime", "gym-volt", "Volt Trainer", "Neon Lime", "OV6201-700", 11000, [("Neon Lime", "#c6f53a")], "Gym",
       "A light, flexible gym trainer in breathable neon mesh, with a molded heel cage for lockdown, reflective trims and a grooved rubber sole that grips the floor through lifts, sprints and class.", release="Nov 13, 2026"),
    S_(31, "baseline-low-white", "court-white", "Baseline Low", "White", "OV6101-100", 12000, [("White", "#f4f4f2")], "Court",
       "Soft white nappa leather on a flat, grippy cupsole, with tonal stitching, a padded collar, a leather heel pull and flat cotton laces.", release="Nov 13, 2026"),
    S_(26, "summit-trail-low-black", "trail-black", "Summit Trail Low", "Black", "OV5101-001", 15500, [("Black", "#1d1e20")], "Trail",
       "Black suede cage over breathable mesh, with a padded collar, a grey heel pull and a deep multi-directional lug outsole that grips rock, dirt and wet ground."),
    S_(27, "metro-runner-sand", "road-sand", "Metro Runner", "Sand", "OV5201-250", 13500, [("Sand", "#e3d6bf")], "Road",
       "Soft sand nylon with suede overlays and a leather heel tab, on a light foam sole with a grippy rubber tread."),
    S_(28, "pace-racer-orange", "racing-orange", "Pace Racer", "Blaze Orange", "OV5301-800", 18000, [("Blaze Orange", "#f06a1d")], "Racing",
       "A featherweight engineered mesh upper fading from blaze orange to black, on a springy dual-density foam midsole built for race day."),
]
SHOE_GROUPS = {"Lifestyle": ["Street", "Casual", "Comfort", "Professional"], "Running": ["Trail", "Road", "Racing"], "Training": ["Gym", "Court"]}
SHOE_GROUP_OF = {sec: g for g, secs in SHOE_GROUPS.items() for sec in secs} | {g: g for g in SHOE_GROUPS}
SHOE_PAGES = set(SHOE_GROUP_OF)
SHOE_COPY = {
    "Lifestyle": "Everyday shoes, from the street to the office.",
    "Street": "Shoes made for the pavement: suede, chunky soles and easy lacing.",
    "Casual": "Shoes that work with denim, chinos and everything in between.",
    "Comfort": "Cushioned, soft-sided shoes for long days on your feet.",
    "Professional": "Polished leather shoes that look right with tailoring.",
    "Running": "Shoes built to move, from dirt trails to race day.",
    "Trail": "Grippy, protective shoes for dirt, rock and wet ground.",
    "Road": "Light, cushioned shoes for everyday miles on pavement.",
    "Racing": "Featherweight shoes with springy foam for your fastest days.",
    "Training": "Shoes for the court and the gym floor.",
    "Gym": "Light, flexible trainers that grip the floor for lifting, HIIT and class days.",
    "Court": "Clean leather low-tops on flat, grippy cupsoles, made for hard courts and everything after.",
}

def shoe_card(p):
    c = card((p["pair"], p["side"]), f'{p["title"]} — {p["subtitle"]}', p["price"], p["colors"], href=shoe_page_of(p))
    return c.replace("</h3>", f'</h3><p class="card-product__desc">{html.escape(p["details"])}</p>', 1)

SHOE_PHOTO_JS = """<script>
/* Shoe pages: the rail lists the selected shoe's photos (side, pair, another angle).
   Click a photo or use the arrows to show it on the stage under the OVRA wordmark.
   The numbers under the stage switch between shoes when a section has more than one. */
document.querySelectorAll('[data-shoe-photos-hero]').forEach((hero) => {
  const list = hero.querySelector('[data-photo-thumbs]');
  const status = hero.querySelector('[data-hero-status]');
  const active = () => hero.querySelector('.hero__slide:not([hidden])');
  const show = (i, announce) => {
    const slide = active(); if (!slide) return;
    const photos = JSON.parse(slide.dataset.photos);
    i = (i + photos.length) % photos.length;
    if (String(i) !== (slide.dataset.photo || '0')) {
      slide.dataset.photo = i;
      const img = slide.querySelector('.turntable__image');
      img.classList.add('is-swapping');
      const pre = new Image(); pre.src = photos[i].src;
      pre.decode().catch(() => {}).then(() => {
        img.src = photos[i].src; img.alt = photos[i].alt;
        requestAnimationFrame(() => img.classList.remove('is-swapping'));
      });
    }
    list.querySelectorAll('.hero__thumb').forEach((t, n) => t.setAttribute('aria-current', String(n === i)));
    if (announce && status) status.textContent = `${photos[i].alt}, photo ${i + 1} of ${photos.length}`;
  };
  const render = () => {
    const slide = active(); if (!slide) return;
    const photos = JSON.parse(slide.dataset.photos);
    const cur = +slide.dataset.photo || 0;
    list.innerHTML = photos.map((p, n) => `<li><button type="button" class="hero__thumb" data-photo-goto="${n}" aria-current="${n === cur}">`
      + `<span class="hero__blob" aria-hidden="true"></span><img src="${p.src}" alt="" width="80" height="80">`
      + `<span class="visually-hidden">${p.alt}</span></button></li>`).join('');
  };
  list.addEventListener('click', (e) => { const t = e.target.closest('[data-photo-goto]'); if (t) show(+t.dataset.photoGoto, true); });
  const step = (dir) => show((+(active()?.dataset.photo) || 0) + dir, true);
  hero.querySelector('[data-photo-prev]').addEventListener('click', () => step(-1));
  hero.querySelector('[data-photo-next]').addEventListener('click', () => step(1));
  hero.addEventListener('keydown', (e) => {
    if (!e.target.closest('.hero__rail')) return;
    const dir = { ArrowDown: 1, ArrowRight: 1, ArrowUp: -1, ArrowLeft: -1 }[e.key];
    if (!dir) return;
    e.preventDefault(); e.stopPropagation(); step(dir);
    list.querySelector('[aria-current="true"]')?.focus();
  }, true);
  hero.querySelectorAll('[data-shoe-goto]').forEach((b) => b.addEventListener('click', () => hero.go?.(+b.dataset.shoeGoto, true)));
  new MutationObserver(() => {
    render();
    const i = [...hero.querySelectorAll('[data-slide]')].indexOf(active());
    hero.querySelectorAll('[data-shoe-goto]').forEach((b, n) => b.setAttribute('aria-current', String(n === i)));
  }).observe(hero.querySelector('.hero__slides'), { subtree: true, attributes: true, attributeFilter: ['hidden'] });
  render();
});
</script>"""

def shoe_hero(items):
    n = len(items)
    def photos(p):
        name = f'{p["title"]} {p["subtitle"]}'
        return html.escape(json.dumps([{"src": p["side"], "alt": f"{name}, side"}, {"src": p["pair"], "alt": f"{name}, pair"}]
                                      + ([{"src": p["top"], "alt": f"{name}, another angle"}] if p.get("top") else [])))
    slides = "".join(
        f'<div class="hero__slide" id="Slide-hero-{i + 1}" data-slide="{i}" data-photos="{photos(p)}" role="group" aria-roledescription="slide" aria-label="{i + 1} of {n}"{"" if i == 0 else " hidden"}>{showcase(p, i, details_href=shoe_page_of(p))}</div>'
        for i, p in enumerate(items))
    pager = "".join(
        f'<li{" class=\"is-active\"" if i == 0 else ""}><button type="button" class="hero__shoe" data-shoe-goto="{i}" aria-current="{str(i == 0).lower()}" '
        f'aria-label="{html.escape(p["title"] + " " + p["subtitle"])}">0{i + 1}</button></li>' for i, p in enumerate(items))
    pager_html = (f'<div class="hero__pager hero__pager--shoes"><span class="hero__track" aria-hidden="true"><span class="hero__fill" data-hero-fill style="--progress: {1 / n:.4f}"></span></span>'
                  f'<ol aria-label="Choose a shoe">{pager}</ol></div>') if n > 1 else ""
    return f'''<section class="hero" aria-roledescription="carousel" aria-label="Shoes">
  <ovra-hero class="hero__inner" data-autoplay="false" data-interval="7000" data-shoe-photos-hero>
    <div class="hero__slides">{slides}</div>
    <nav class="hero__rail" aria-label="Photos of this shoe">
      <button type="button" class="hero__chev" data-photo-prev aria-label="Previous photo">{ICON["up"]}</button>
      <ol class="hero__thumbs" data-photo-thumbs></ol>
      <button type="button" class="hero__chev" data-photo-next aria-label="Next photo">{ICON["down"]}</button>
    </nav>
    {pager_html}
    <div class="visually-hidden" aria-live="polite" data-hero-status></div>
  </ovra-hero>
</section>
<style>
.turntable__image {{ transition: opacity .25s ease; }} .turntable__image.is-swapping {{ opacity: 0; }}
.hero__shoe {{ all: unset; cursor: pointer; padding: 6px 2px; color: inherit; font: inherit; }}
.hero__shoe:hover {{ color: var(--color-text); }}
.hero__shoe:focus-visible {{ outline: 2px solid var(--color-text); outline-offset: 2px; border-radius: 4px; }}
.hero__pager--shoes {{ pointer-events: auto; }}
@media (max-width: 989px) {{
  .hero__pager--shoes {{ display: block; width: 200px; margin: 14px auto 0; order: 3; }}
  .hero__pager--shoes .hero__track {{ display: block; height: 3px; border-radius: 3px; background: var(--color-line); overflow: hidden; }}
  .hero__pager--shoes .hero__fill {{ display: block; height: 100%; background: var(--color-text); transform-origin: left; transform: scaleX(var(--progress)); transition: transform .5s cubic-bezier(.22, 1, .36, 1); }}
  .hero__pager--shoes ol {{ list-style: none; margin: 6px 0 0; padding: 0; display: flex; justify-content: space-between; font-size: 12px; color: var(--color-muted); }}
  .hero__pager--shoes .is-active {{ color: var(--color-text); font-weight: var(--font-body-weight-bold); }}
}}
</style>
{SHOE_PHOTO_JS}'''

def shoe_picker_hero(items):
    """All-shoes page: the rail lists every shoe; arrows and thumbnails switch shoes."""
    n = len(items)
    slides = "".join(
        f'<div class="hero__slide" id="Slide-hero-{i + 1}" data-slide="{i}" role="group" aria-roledescription="slide" aria-label="{i + 1} of {n}"{"" if i == 0 else " hidden"}>{showcase(p, i, details_href=shoe_page_of(p))}</div>'
        for i, p in enumerate(items))
    thumbs = "".join(
        f'<li><button type="button" class="hero__thumb" data-hero-goto="{i}" aria-controls="Slide-hero-{i + 1}"{" aria-current=\"true\"" if i == 0 else ""}>'
        f'<span class="hero__blob" aria-hidden="true"></span><img src="{p["thumb"]}" alt="" width="80" height="80">'
        f'<span class="visually-hidden">{p["title"]} {p["subtitle"]}</span></button></li>' for i, p in enumerate(items))
    pager = "".join(f'<li{" class=\"is-active\"" if i == 0 else ""}>{i + 1:02d}</li>' for i in range(n))
    return f'''<section class="hero hero--picker" aria-roledescription="carousel" aria-label="All shoes">
  <ovra-hero class="hero__inner" data-autoplay="false" data-interval="7000">
    <div class="hero__slides">{slides}</div>
    <nav class="hero__rail" aria-label="Choose a shoe">
      <button type="button" class="hero__chev" data-hero-prev aria-label="Previous shoe">{ICON["up"]}</button>
      <ol class="hero__thumbs" data-picker-thumbs>{thumbs}</ol>
      <button type="button" class="hero__chev" data-hero-next aria-label="Next shoe">{ICON["down"]}</button>
    </nav>
    <div class="hero__pager" aria-hidden="true"><span class="hero__track"><span class="hero__fill" data-hero-fill style="--progress: {1 / n:.4f}"></span></span><ol>{pager}</ol></div>
    <div class="visually-hidden" aria-live="polite" data-hero-status></div>
  </ovra-hero>
</section>
<style>
@media (min-width: 990px) {{
  .hero--picker .hero__thumbs {{ max-height: calc(4 * 72px + 3 * 18px + 40px); overflow-y: auto; scrollbar-width: none; padding: 20px 22px; margin: 0 -22px; scroll-behavior: smooth;
    mask-image: linear-gradient(transparent, #000 14px, #000 calc(100% - 14px), transparent); }}
  .hero--picker .hero__thumbs::-webkit-scrollbar {{ display: none; }}
}}
@media (max-width: 989px) {{
  .hero--picker .hero__thumbs {{ overflow-x: auto; scrollbar-width: none; padding: 14px 10px; margin: -14px 0; }}
  .hero--picker .hero__thumbs::-webkit-scrollbar {{ display: none; }}
  .hero--picker .hero__thumbs li {{ flex: none; }}
}}
</style>
<script>
/* Keep the selected shoe in view when the list scrolls. */
document.querySelectorAll('[data-picker-thumbs]').forEach((list) => {{
  new MutationObserver(() => {{
    const cur = list.querySelector('[aria-current="true"]');
    if (!cur) return;
    const li = cur.parentElement, box = list.getBoundingClientRect(), r = li.getBoundingClientRect();
    if (r.top < box.top || r.bottom > box.bottom || r.left < box.left || r.right > box.right)
      list.scrollTo({{ top: li.offsetTop - list.clientHeight / 2 + li.clientHeight / 2, left: li.offsetLeft - list.clientWidth / 2 + li.clientWidth / 2 }});
  }}).observe(list, {{ subtree: true, attributes: true, attributeFilter: ['aria-current'] }});
}});
</script>'''

SHOE_COPY["Shoes"] = "Every pair we make, from the street and the office to trail runs and race day."

def all_shoes_main():
    items = SHOES
    tags = lambda p: f'{slug(SHOE_GROUP_OF[p["section"]])} {slug(p["section"])}'
    menus = ""
    for g, secs in SHOE_GROUPS.items():
        opts = [(slug(g), f"All {g.lower()}")] + [(slug(sc), sc) for sc in secs]
        lis = "".join(f'<li role="none"><button type="button" role="menuitemradio" aria-checked="false" data-filter="{v}" data-label="{html.escape(l)}">{html.escape(l)}</button></li>' for v, l in opts)
        menus += (f'<div class="chip-menu" data-chip-menu><button type="button" class="chip chip--menu" aria-haspopup="true" aria-expanded="false" aria-pressed="false" data-group="{slug(g)}" data-name="{g}">'
                  f'<span data-chip-text>{g}</span><svg width="10" height="10" viewBox="0 0 10 10" aria-hidden="true"><path d="M2 3.5 5 6.5 8 3.5" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/></svg></button>'
                  f'<ul class="chip-menu__list" role="menu" aria-label="{g}" hidden>{lis}</ul></div>')
    chips = '<button type="button" class="chip" aria-pressed="true" data-filter="all">All</button>' + menus
    cards = "".join(shoe_card(p).replace("<li><article", f'<li data-shoe-tags="{tags(p)}"><article', 1) for p in items)
    hero = shoe_picker_hero(items)
    for i, p in enumerate(items):
        hero = hero.replace(f'<li><button type="button" class="hero__thumb" data-hero-goto="{i}"', f'<li data-shoe-tags="{tags(p)}"><button type="button" class="hero__thumb" data-hero-goto="{i}"', 1)
    return f'''<main id="MainContent" class="content" role="main" tabindex="-1">
{hero}
<section class="block-section" id="collection">
  <div class="section-head"><div><p class="eyebrow">Shoes · All</p><h2 class="section-title">All shoes</h2></div><p class="section-count">{len(items)} pairs</p></div>
  <p class="section-intro">{SHOE_COPY["Shoes"]}</p>
  <nav class="filter-chips" aria-label="Shoe sections">{chips}</nav>
  <ul class="product-grid product-grid--shoes" style="--cols: 3">{cards}</ul>
  <p class="filter-empty" data-filter-empty hidden>Nothing here yet.</p>
</section>
</main>
<style>
.chip--menu {{ display: inline-flex; align-items: center; gap: 6px; }}
.chip--menu svg {{ transition: transform .2s; }}
.chip--menu[aria-expanded="true"] svg {{ transform: rotate(180deg); }}
.chip-menu__list {{ position: fixed; z-index: 150; min-width: 190px; margin: 0; padding: 6px; list-style: none; background: var(--color-bg);
  border: 1px solid var(--color-line); border-radius: 16px; box-shadow: 0 18px 40px -18px rgb(0 0 0 / .35); }}
.chip-menu__list button {{ display: flex; width: 100%; padding: 9px 12px; border: 0; border-radius: 10px; background: none; font: 500 14px/1.2 var(--font-body); color: var(--color-text); text-align: left; cursor: pointer; }}
.chip-menu__list button:hover, .chip-menu__list button:focus-visible {{ background: var(--color-soft); outline: none; }}
.chip-menu__list button[aria-checked="true"] {{ font-weight: 700; }}
.chip-menu__list li:first-child {{ border-bottom: 1px solid var(--color-line); margin-bottom: 4px; padding-bottom: 4px; }}
</style>
<script>
(() => {{
  const scope = document.getElementById('collection');
  const hero = document.querySelector('.hero--picker ovra-hero');
  const cards = [...scope.querySelectorAll('.product-grid > [data-shoe-tags]')];
  const thumbs = [...document.querySelectorAll('[data-picker-thumbs] > [data-shoe-tags]')];
  const pager = [...document.querySelectorAll('.hero--picker .hero__pager li')];
  const all = scope.querySelector('[data-filter="all"]');
  const menus = [...scope.querySelectorAll('[data-chip-menu]')];
  let current = 'all';

  const visibleIdx = () => thumbs.map((t, i) => (t.hidden ? -1 : i)).filter((i) => i >= 0);
  const apply = (f) => {{
    current = f;
    const on = (el) => f === 'all' || el.dataset.shoeTags.split(' ').includes(f);
    cards.forEach((el) => {{ el.hidden = !on(el); }});
    thumbs.forEach((el, i) => {{ el.hidden = !on(el); if (pager[i]) pager[i].hidden = !on(el); }});
    all.setAttribute('aria-pressed', String(f === 'all'));
    menus.forEach((m) => {{
      const btn = m.querySelector('.chip--menu'), item = m._list.querySelector(`[data-filter="${{f}}"]`);
      btn.setAttribute('aria-pressed', String(!!item));
      m.querySelector('[data-chip-text]').textContent = item && f !== btn.dataset.group ? `${{btn.dataset.name}}: ${{item.dataset.label}}` : btn.dataset.name;
      m._list.querySelectorAll('[role=menuitemradio]').forEach((b) => b.setAttribute('aria-checked', String(b === item)));
    }});
    const n = cards.filter((el) => !el.hidden && !el.hasAttribute('data-ff-hidden')).length;
    const count = scope.querySelector('.section-count'); if (count) count.textContent = `${{n}} ${{n === 1 ? 'pair' : 'pairs'}}`;
    const empty = scope.querySelector('[data-filter-empty]'); if (empty) empty.hidden = n > 0;
    const vis = visibleIdx();
    if (hero?.go && vis.length && !vis.includes(hero.index ?? 0)) hero.go(vis[0], true);
  }};
  // Arrows step through the shoes that are showing.
  const step = (dir) => {{
    const vis = visibleIdx(); if (!vis.length || !hero?.go) return;
    const at = vis.indexOf(hero.index ?? 0);
    hero.go(vis[(at + dir + vis.length) % vis.length], true);
  }};
  [['[data-hero-prev]', -1], ['[data-hero-next]', 1]].forEach(([sel, d]) => document.querySelector(`.hero--picker ${{sel}}`)?.addEventListener('click', (e) => {{
    if (current === 'all') return; e.stopImmediatePropagation(); step(d); }}, true));

  const closeAll = () => menus.forEach((m) => {{ m.querySelector('.chip--menu').setAttribute('aria-expanded', 'false'); if (m._list) m._list.hidden = true; }});
  menus.forEach((m) => {{
    const btn = m.querySelector('.chip--menu'), list = m.querySelector('.chip-menu__list');
    m._list = list; list.id = `ShoeMenu-${{btn.dataset.group}}`; btn.setAttribute('aria-controls', list.id);
    document.body.append(list); // outside the scrolling tab row so it is never clipped
    const items = [...list.querySelectorAll('button')];
    const place = () => {{ const r = btn.getBoundingClientRect(); list.style.top = `${{r.bottom + 6}}px`; list.style.left = `${{Math.min(r.left, innerWidth - list.offsetWidth - 12)}}px`; }};
    btn.addEventListener('click', () => {{
      const open = btn.getAttribute('aria-expanded') === 'true'; closeAll();
      if (!open) {{ btn.setAttribute('aria-expanded', 'true'); list.hidden = false; place(); (list.querySelector('[aria-checked="true"]') || items[0]).focus(); }}
    }});
    btn.addEventListener('keydown', (e) => {{ if (e.key === 'ArrowDown') {{ e.preventDefault(); btn.click(); }} }});
    list.addEventListener('keydown', (e) => {{
      const i = items.indexOf(document.activeElement);
      if (e.key === 'ArrowDown') {{ e.preventDefault(); items[(i + 1) % items.length].focus(); }}
      if (e.key === 'ArrowUp') {{ e.preventDefault(); items[(i - 1 + items.length) % items.length].focus(); }}
      if (e.key === 'Escape' || e.key === 'Tab') {{ closeAll(); btn.focus(); }}
    }});
    items.forEach((it) => it.addEventListener('click', () => {{ apply(it.dataset.filter); closeAll(); btn.focus(); }}));
    addEventListener('scroll', () => {{ if (!list.hidden) place(); }}, {{ passive: true }});
    addEventListener('resize', () => {{ if (!list.hidden) place(); }});
  }});
  all.addEventListener('click', () => apply('all'));
  document.addEventListener('click', (e) => {{ if (!e.target.closest('[data-chip-menu], .chip-menu__list')) closeAll(); }});
}})();
</script>'''

def shoe_main(section):
    group = SHOE_GROUP_OF[section]
    pool = [p for p in SHOES if SHOE_GROUP_OF[p["section"]] == group]
    if section == group:
        mine, rest = pool, []
    else:
        mine = [p for p in pool if p["section"] == section]
        rest = [p for p in pool if p["section"] != section]
    tabs = [(group, f"{slug(group)}.html")] + [(t, f"{slug(t)}.html") for t in SHOE_GROUPS[group]]
    chips = "".join(f'<a class="chip" href="{h}" aria-pressed="{str(t == section).lower()}">{"All" if t == group else t}</a>' for t, h in tabs)
    return f'''<main id="MainContent" class="content" role="main" tabindex="-1">
{shoe_hero(mine)}
<section class="block-section" id="collection">
  <div class="section-head"><div><p class="eyebrow">Shoes · {group}</p><h2 class="section-title">{section}</h2></div><p class="section-count">{len(mine)} {"pair" if len(mine) == 1 else "pairs"}</p></div>
  <p class="section-intro">{SHOE_COPY[section]}</p>
  <nav class="filter-chips" aria-label="{group} sections">{chips}</nav>
  <ul class="product-grid product-grid--shoes" style="--cols: 3">{"".join(shoe_card(p) for p in mine)}</ul>
</section>
</main>'''


# ---------- Product pages: one page per product, one card per product family ----------
TYPE_TAGS = {"featured", "new-arrivals", "best-sellers"}

def page_of(title):
    return f"item.html?p={slug(title)}"

def family_key(p):
    return (p["sec"], p.get("family") or p["title"].split(" — ")[0])

def families(items):
    """Group same-style products (e.g. Washed Tee — Bone / — Black) into one entry, in first-seen order."""
    out, seen = [], {}
    for p in items:
        k = family_key(p)
        if k not in seen:
            seen[k] = []; out.append(seen[k])
        seen[k].append(p)
    return out

def all_family_members(p):
    return [q for q in CATALOG if family_key(q) == family_key(p)]

def ptype(p):
    return next((t for t in p["subs"] if t not in TYPE_TAGS), p["sec"].lower())

def front_src(p): return f"media/apparel/{p['front']}.webp"
def back_src(p): return f"media/apparel/{p['back']}.webp" if p["back"] else None

def family_card(members, desc=False):
    """One card per style. Each color dot swaps the photo, name, price and link to that color's product."""
    first = members[0]
    c = card((front_src(first), back_src(first)), first["title"], first["price"], [], first["compare"], href=page_of(first["title"]))
    if desc:
        c = c.replace("</h3>", f'</h3><p class="card-product__desc" data-card-desc>{html.escape(first["desc"])}</p>', 1)
    dots = "".join(
        f'<li><button type="button" class="mini-swatch mini-swatch--pick" title="{html.escape(m["colors"][0][0])}" style="background-color:{m["colors"][0][1]}" '
        f'aria-pressed="{str(i == 0).lower()}" aria-label="{html.escape(m["colors"][0][0])}" '
        f'data-variant="{html.escape(json.dumps(dict(title=m["title"], href=page_of(m["title"]), price=money(m["price"]), was=money(m["compare"]) if m["compare"] else "", front=front_src(m), back=back_src(m) or "", desc=m["desc"])))}"></button></li>'
        for i, m in enumerate(members))
    label = f"{len(members)} color{'s' if len(members) > 1 else ''}"
    return re.sub(r'<ul class="card-product__swatches"[^>]*></ul>', lambda _: f'<ul class="card-product__swatches" aria-label="{label}">{dots}</ul>', c, count=1)

CARD_SWATCH_JS = """<script>
/* Color dots on a card swap that card to the matching product, without leaving the page. */
document.addEventListener('click', (e) => {
  const dot = e.target.closest('.mini-swatch--pick'); if (!dot) return;
  e.preventDefault();
  const card = dot.closest('.card-product'), v = JSON.parse(dot.dataset.variant);
  card.querySelectorAll('.mini-swatch--pick').forEach((d) => d.setAttribute('aria-pressed', String(d === dot)));
  card.querySelectorAll('a[href]').forEach((a) => { a.href = v.href; });
  const title = card.querySelector('.card-product__title a'); if (title) title.textContent = v.title;
  const imgs = card.querySelectorAll('.card-product__media img');
  if (imgs[0]) imgs[0].src = v.front;
  let back = imgs[1];
  if (!back && v.back && imgs[0]) { back = imgs[0].cloneNode(); back.className = 'card-product__img card-product__img--hover'; imgs[0].after(back); }
  if (back) { if (v.back) { back.src = v.back; back.hidden = false; } else back.hidden = true; }
  const now = card.querySelector('.price__now'); if (now) now.textContent = v.price;
  const priceBox = card.querySelector('.price');
  let was = card.querySelector('.price__was');
  if (v.was && !was && priceBox) { was = document.createElement('s'); was.className = 'price__was'; priceBox.append(was); }
  if (was) { was.textContent = v.was; was.hidden = !v.was; }
  priceBox?.classList.toggle('price--sale', Boolean(v.was));
  let badge = card.querySelector('.badge--accent');
  if (v.was && !badge) { badge = document.createElement('span'); badge.className = 'badge badge--accent'; badge.textContent = 'Sale'; card.querySelector('.card-product__media')?.append(badge); }
  if (badge) badge.hidden = !v.was;
  const desc = card.querySelector('[data-card-desc]'); if (desc) desc.textContent = v.desc;
});
</script>
<style>
.card-product__media img[hidden] { display: none; }
</style>"""

def shoe_page_of(p):
    return f"item.html?p={p['handle']}"

def to_showcase(p):
    """A catalog piece in the shape showcase() expects."""
    title, _, sub = p["title"].partition(" — ")
    return dict(id=1000 + CATALOG.index(p), handle=slug(p["title"]), title=title, subtitle=sub or p["colors"][0][0], mode="still",
                still=front_src(p), thumb=front_src(p), sku=f"OV{3000 + CATALOG.index(p):04d}-{sum(map(ord, p['colors'][0][0])) % 900 + 100}",
                price=p["price"], compare=p["compare"], release="Nov 12, 2026", details=p["desc"], colors=[p["colors"][0]],
                sizes=["One size"] if p["sec"] == "Accessories" else ["S", "M", "L", "XL"])

def browser_item(p):
    title, _, sub = p["title"].partition(" — ")
    return dict(title=title, subtitle=sub or p["colors"][0][0], sku=to_showcase(p)["sku"], color=p["colors"][0][0],
                price=p["price"], compare=p["compare"], release="Nov 12, 2026", img=front_src(p), desc=p["desc"], href=page_of(p["title"]))

def shoe_browser_item(p):
    return dict(title=p["title"], subtitle=p["subtitle"], sku=p["sku"], color=p["colors"][0][0], price=p["price"], release=p["release"],
                img=p["side"], desc=p["details"], href=shoe_page_of(p))

def similar_clothing(p, n=5):
    fam = family_key(p)
    pool = [q for q in CATALOG if family_key(q) != fam]
    same_type = [q for q in pool if q["sec"] == p["sec"] and ptype(q) == ptype(p)]
    same_sec = [q for q in pool if q["sec"] == p["sec"] and q not in same_type]
    out, used = [], set()
    for q in same_type + same_sec:            # one color per style so the five feel different
        if family_key(q) in used: continue
        used.add(family_key(q)); out.append(q)
        if len(out) == n: break
    return out

def similar_shoes(p, n=5):
    group = SHOE_GROUP_OF[p["section"]]
    same = [q for q in SHOES if q is not p and q["section"] == p["section"]]
    grp = [q for q in SHOES if q is not p and q not in same and SHOE_GROUP_OF[q["section"]] == group]
    rest = [q for q in SHOES if q is not p and q not in same and q not in grp]
    return (same + grp + rest)[:n]

LOOK_ORDER = ["Tops", "Outerwear", "Bottoms", "Accessories", "Shoes"]

def complete_the_look(own_sec, seed, n=6):
    """Six pieces from the sections the shopper isn't in: a top, a jacket, a hat, a bag, shoes..."""
    pools = {}
    for sec in LOOK_ORDER:
        if sec == own_sec: continue
        if sec == "Shoes":
            pools[sec] = [("shoe", q) for q in SHOES]
        else:
            fams = families([q for q in CATALOG if q["sec"] == sec])
            if sec == "Accessories":   # one hat and one bag before a second of either
                by = {}
                for f in fams: by.setdefault(ptype(f[0]), []).append(f)
                fams = [f for pair in __import__("itertools").zip_longest(*by.values()) for f in pair if f]
            pools[sec] = [("fam", f) for f in fams]
    if "Accessories" in pools and seed % 2:           # alternate whether the hat or the bag comes first
        a = pools["Accessories"]; a.append(a.pop(0)) if len(a) > 1 and ptype(a[0][1][0]) == ptype(a[1][1][0]) else a.insert(0, a.pop(1)) if len(a) > 1 else None
    out, k = [], 0
    while len(out) < n and any(pools.values()):
        order = list(pools)
        if k:                                          # second pass: the other accessory (bag or hat) before repeating a section
            order.sort(key=lambda sec: sec != "Accessories")
        for sec in order:
            if not pools[sec]: continue
            lst = pools[sec]
            out.append(lst.pop(0 if sec == "Accessories" else (seed + k) % len(lst)))
            if len(out) == n: break
        k += 1
    cards = []
    for kind, x in out:
        cards.append(shoe_card(x) if kind == "shoe" else family_card(x))
    return "".join(cards)

def photo_hero(photos, title, label="Photos of this product"):
    """Hero for a single product: the right rail lists its photos (front, back, other angles)."""
    return photos

def product_main(p, shoe=False):
    if shoe:
        sp = dict(p)
        photos = [{"src": p["side"], "alt": f'{p["title"]} {p["subtitle"]}, side'}, {"src": p["pair"], "alt": f'{p["title"]} {p["subtitle"]}, pair'}]
        if p.get("top"):
            photos.append({"src": p["top"], "alt": f'{p["title"]} {p["subtitle"]}, another angle'})
        siblings, sec, eyebrow = [], "Shoes", f'Shoes · {p["section"]}'
        shop_more = [shoe_browser_item(q) for q in similar_shoes(p)]
        seed = SHOES.index(p)
    else:
        sp = to_showcase(p)
        name = p["title"]
        photos = [{"src": front_src(p), "alt": f"{name}, front"}] + ([{"src": back_src(p), "alt": f"{name}, back"}] if p["back"] else [])
        siblings = [m for m in all_family_members(p) if m is not p]
        sec = p["sec"]
        shop_more = [browser_item(q) for q in similar_clothing(p)]
        seed = CATALOG.index(p)
    links = "".join(
        f'<a class="swatch swatch--link" href="{page_of(m["title"])}" title="{html.escape(m["colors"][0][0])}" style="background-color: {m["colors"][0][1]};">'
        f'<span class="visually-hidden">{html.escape(m["title"])}</span></a>' for m in siblings)
    slide = showcase(sp, 0, details_href=None, swatch_links=links)
    data = html.escape(json.dumps(photos))
    hero = f'''<section class="hero hero--product" aria-label="{html.escape(sp["title"] + " " + sp["subtitle"])}">
  <ovra-hero class="hero__inner" data-autoplay="false" data-interval="7000" data-shoe-photos-hero>
    <div class="hero__slides"><div class="hero__slide" id="Slide-hero-1" data-slide="0" data-photos="{data}">{slide}</div></div>
    <nav class="hero__rail" aria-label="Photos of this product">
      <button type="button" class="hero__chev" data-photo-prev aria-label="Previous photo">{ICON["up"]}</button>
      <ol class="hero__thumbs" data-photo-thumbs></ol>
      <button type="button" class="hero__chev" data-photo-next aria-label="Next photo">{ICON["down"]}</button>
    </nav>
    <div class="visually-hidden" aria-live="polite" data-hero-status></div>
  </ovra-hero>
</section>
<style>
.swatch--link {{ display: inline-block; text-decoration: none; }}
.swatch--link:hover {{ transform: scale(1.08); }}
</style>
{SHOE_PHOTO_JS}'''
    more = browser_section(shop_more, "Shop more") if shop_more else ""
    return f'''<main id="MainContent" class="content" role="main" tabindex="-1">
{hero}
{more}
<section class="block-section" id="collection">
  <div class="section-head"><h2 class="section-title">Complete the look</h2><a class="link-arrow" href="{"all-shoes.html" if sec == "Shoes" else "all-clothing.html"}">View all{ICON["arrow"]}</a></div>
  <ul class="product-grid" style="--cols: 3">{complete_the_look(sec, seed)}</ul>
</section>
</main>'''



# ---------- One product page for every product: item.html?p=<handle> ----------
# Each product's pieces are built here once and stored in assets/product-data.js.
# item.html reads ?p= from the address and puts the page together, so adding a
# product adds a few lines of data, not another page.
def _browser_parts(item):
    html_ = browser_section([dict(item, title="x"), item], "x")
    panel = re.search(r'<article class="browser__panel" id="Browser-panel-2".*?</article>', html_, re.S).group(0)
    tab = re.search(r'<button type="button" class="browser__card" id="Browser-tab-2".*?</button>', html_, re.S).group(0)
    panel = panel.replace('<span class="browser__badge"><span>New</span></span>', '')
    return (panel.replace("Browser-panel-2", "Browser-panel-__I__").replace("Browser-tab-2", "Browser-tab-__I__"),
            tab.replace("Browser-panel-2", "Browser-panel-__I__").replace("Browser-tab-2", "Browser-tab-__I__"))

def _browser_shell():
    h = browser_section([BROWSER[0]], "__LABEL__")
    h = re.sub(r'(<div class="browser__panels">).*?(</div>\s*<div class="browser__rail">)', r'\1__PANELS__\2', h, flags=re.S)
    h = re.sub(r'(data-browser-list>).*?(</div>\s*<div class="browser__pager")', r'\1__TABS__\2', h, flags=re.S)
    h = re.sub(r'(<div class="browser__pager".*?<ol>).*?(</ol>)', r'\1__PAGER__\2', h, flags=re.S)
    h = h.replace('style="--progress: 1.0000"', 'style="--progress: __PROGRESS__"').replace(' / 01</p>', ' / __N__</p>').replace('data-start="first"', 'data-start="__START__"')
    return h

def product_record(p, shoe=False):
    """Everything item.html needs for one product."""
    main = product_main(p, shoe)
    hero = main[main.index('<section class="hero hero--product"'):main.index('</section>') + len('</section>')]
    if shoe:
        key, title = p["handle"], f'{p["title"]} {p["subtitle"]}'
        more = [q["handle"] for q in similar_shoes(p)]
        card = shoe_card(p)
        item = shoe_browser_item(p)
    else:
        key, title = slug(p["title"]), p["title"]
        more = [slug(q["title"]) for q in similar_clothing(p)]
        mem = all_family_members(p)
        card = family_card([p] + [m for m in mem if m is not p])
        item = browser_item(p)
    panel, tab = _browser_parts(item)
    look = re.findall(r'<a href="item\.html\?p=([^"]+)">', main[main.index('id="collection"'):])
    return key, dict(title=title, hero=hero, panel=panel, tab=tab, card=card, more=more, look=look,
                     all="all-shoes.html" if shoe else "all-clothing.html")

ITEM_MAIN = """<main id="MainContent" class="content" role="main" tabindex="-1" data-item-main>
<p class="block-section" data-item-missing hidden>We couldn't find that product. <a href="all-clothing.html">Browse all clothing</a>.</p>
</main>
<script src="assets/product-data.js"></script>
<script>
/* Builds the product page for ?p=<handle> from assets/product-data.js. Runs before the theme
   scripts, so the hero, Shop more browser and cards start up exactly as on any other page. */
(() => {
  const D = window.OVRA_PRODUCTS || {}, main = document.querySelector('[data-item-main]');
  const key = new URLSearchParams(location.search).get('p');
  const p = D[key] || D[Object.keys(D)[0]];
  if (!D[key]) main.querySelector('[data-item-missing]').hidden = !key;
  if (!p) return;
  document.title = p.title + ' — OVRA';
  let html = p.hero;
  const more = p.more.map((k) => D[k]).filter(Boolean);
  if (more.length) {
    const n = more.length, start = n > 2 ? Math.floor((n - 1) / 2) : 0;
    const panels = more.map((m, i) => m.panel.replaceAll('__I__', i + 1)).join('');
    const tabs = more.map((m, i) => m.tab.replaceAll('__I__', i + 1)).join('');
    const pager = more.map((_, i) => `<li data-pager-item>${String(i + 1).padStart(2, '0')}</li>`).join('');
    html += window.OVRA_BROWSER_SHELL.replace('__LABEL__', 'Shop more').replace('aria-label="__LABEL__"', 'aria-label="Shop more"')
      .replace('__PANELS__', panels).replace('__TABS__', tabs).replace('__PAGER__', pager)
      .replace('__PROGRESS__', (1 / n).toFixed(4)).replace('__N__', String(n).padStart(2, '0')).replace('__START__', n > 2 ? 'middle' : 'first')
      .replaceAll('__LABEL__', 'Shop more');
  }
  const look = p.look.map((k) => D[k]?.card).filter(Boolean).join('');
  html += `<section class="block-section" id="collection"><div class="section-head"><h2 class="section-title">Complete the look</h2>`
    + `<a class="link-arrow" href="${p.all}">View all${window.OVRA_ARROW}</a></div><ul class="product-grid" style="--cols: 3">${look}</ul></section>`;
  main.insertAdjacentHTML('beforeend', html);
  // first panel / tab / pager item start active; the browser moves to its start position when it loads
  const first = (sel) => main.querySelector(sel);
  first('[data-panel]')?.classList.add('is-active'); first('[data-panel]')?.removeAttribute('hidden');
  const t = first('[data-tab]'); if (t) { t.classList.add('is-active'); t.setAttribute('aria-selected', 'true'); t.tabIndex = 0; }
  first('[data-pager-item]')?.classList.add('is-active');
  // Always open on the product itself. Embedded previews can keep the last page's scroll,
  // so bring the header into view too. Back/forward keeps the browser's own position.
  const nav = performance.getEntriesByType('navigation')[0];
  if (!nav || nav.type !== 'back_forward') {
    const toTop = () => { scrollTo(0, 0); document.querySelector('.header')?.scrollIntoView({ block: 'start' }); };
    toTop(); addEventListener('load', toTop, { once: true }); setTimeout(toTop, 300);
  }
})();
</script>"""


def _table(head, rows):
    th = "".join(f"<th scope=\"col\">{h}</th>" for h in head)
    tr = "".join("<tr>" + "".join((f"<th scope=\"row\">{c}</th>" if i == 0 else f"<td>{c}</td>") for i, c in enumerate(r)) + "</tr>" for r in rows)
    return f'<div class="help-table"><table class="table"><thead><tr>{th}</tr></thead><tbody>{tr}</tbody></table></div>'

HELP_PAGES = {
    "shipping.html": ("Shipping", f'''
<p class="page-lede">Every order ships from our warehouse within 1–2 business days. You'll get a tracking link by email as soon as it leaves.</p>
<h2>Rates and times</h2>
{_table(["Method", "Delivery", "Cost"], [
    ["Standard", "3–6 business days", "$6, free over $100"],
    ["Express", "1–3 business days", "$15"],
    ["Next day", "Next business day, order by 1 pm ET", "$25"],
    ["International", "6–12 business days", "From $18, shown at checkout"],
])}
<h2>Good to know</h2>
<ul>
  <li>Drops and pre-orders ship on the release date shown on the product page.</li>
  <li>Orders with a pre-order item ship together unless you choose to split them at checkout.</li>
  <li>International orders may owe duties and taxes on delivery. These are set by your country, not by us.</li>
  <li>We can't change a shipping address once the order has left. Reply to your confirmation email within an hour if something's wrong.</li>
</ul>
<h2>Lost or late?</h2>
<p>If tracking hasn't moved in 5 business days, <a href="mailto:help@example.com">email us</a> with your order number and we'll chase it or send a replacement.</p>'''),
    "returns.html": ("Returns", f'''
<p class="page-lede">Changed your mind? Send it back within 30 days of delivery for a refund or exchange.</p>
<h2>How it works</h2>
<ol>
  <li>Start a return from the link in your shipping email, or <a href="mailto:help@example.com">email us</a> your order number.</li>
  <li>Print the prepaid label. Returns are free in the US; a $6 label fee comes off refunds (exchanges are free).</li>
  <li>Pack the item unworn, unwashed and with its tags on. Shoes go back in their box, inside a shipping box.</li>
  <li>We refund to your original payment method within 5 business days of receiving it.</li>
</ol>
<h2>What can't be returned</h2>
<ul>
  <li>Final sale items, marked on the product page.</li>
  <li>Socks, underwear and face coverings, for hygiene reasons.</li>
  <li>Gift cards.</li>
</ul>
<h2>Damaged or wrong item?</h2>
<p>Email a photo within 7 days of delivery and we'll send a replacement right away, at no cost. No need to send the item back first.</p>'''),
    "size-guide.html": ("Size guide", f'''
<p class="page-lede">Measurements are body sizes in inches. Between sizes? Our tops are cut relaxed, so size down for a closer fit.</p>
<h2>Tops and outerwear</h2>
{_table(["Size", "Chest", "Waist", "Sleeve"], [
    ["XS", "32–34", "26–28", "32"], ["S", "35–37", "29–31", "33"], ["M", "38–40", "32–34", "34"],
    ["L", "41–44", "35–37", "35"], ["XL", "45–48", "38–41", "36"], ["XXL", "49–52", "42–45", "37"],
])}
<h2>Bottoms</h2>
<p>Pants come in a 30" inseam. Short inseams vary by style and are listed on each product.</p>
{_table(["Size", "Waist", "Hip"], [
    ["XS", "26–28", "34–36"], ["S", "29–31", "37–39"], ["M", "32–34", "40–42"],
    ["L", "35–37", "43–45"], ["XL", "38–41", "46–49"], ["XXL", "42–45", "50–53"],
])}
<h2>Shoes</h2>
<p>Our shoes run true to size. Wide feet should go up half a size in Racing styles.</p>
{_table(["US men's", "US women's", "UK", "EU", "Foot length (cm)"], [
    ["6", "7.5", "5.5", "38.5", "24"], ["7", "8.5", "6", "40", "25"], ["8", "9.5", "7", "41", "26"],
    ["9", "10.5", "8", "42.5", "27"], ["10", "11.5", "9", "44", "28"], ["11", "12.5", "10", "45", "29"],
    ["12", "13.5", "11", "46", "30"], ["13", "14.5", "12", "47.5", "31"],
])}
<h2>How to measure</h2>
<ul>
  <li><strong>Chest:</strong> around the fullest part, under your arms.</li>
  <li><strong>Waist:</strong> around your natural waist, above the hip bones.</li>
  <li><strong>Hip:</strong> around the fullest part of your seat.</li>
  <li><strong>Foot:</strong> heel against a wall, measure to the tip of your longest toe.</li>
</ul>'''),
}

def help_main(fname):
    title, body = HELP_PAGES[fname]
    tabs = "".join(f'<li><a href="{f}"{" aria-current=\"page\"" if f == fname else ""}>{t}</a></li>' for f, (t, _) in HELP_PAGES.items())
    return f'''<main id="MainContent" class="content" role="main" tabindex="-1">
<article class="block-section narrow help-page">
  <p class="eyebrow">Help</p>
  <h1 class="page-title">{title}</h1>
  <nav class="help-tabs" aria-label="Help pages"><ul>{tabs}</ul></nav>
  <div class="rte">{body}</div>
</article>
<style>
.help-tabs ul {{ display: flex; gap: 8px; list-style: none; padding: 0; margin: 0 0 32px; flex-wrap: wrap; }}
.help-tabs a {{ display: inline-block; padding: 8px 16px; border: 1px solid var(--color-line); border-radius: 999px; text-decoration: none; font-size: 14px; color: inherit; }}
.help-tabs a[aria-current] {{ background: var(--color-text); color: var(--color-bg); border-color: var(--color-text); }}
.help-page .rte h2 {{ margin-top: 1.8em; }}
.help-table {{ overflow-x: auto; margin: 0 0 1.2em; }}
.help-page .rte .table th, .help-page .rte .table td {{ border: 0; border-bottom: 1px solid var(--color-line); }}
.help-page .rte ol {{ padding-left: 1.2em; }}
</style>
</main>'''

def search_index():
    out = []
    for p in CATALOG:
        name, color = (p["title"].split(" — ") + [""])[:2]
        out.append(dict(t=p["title"], c=p["sec"], p=p["price"], u=f'item.html?p={slug(p["title"])}', i=f'{A}/{p["front"]}.webp',
                        k=" ".join([p["title"], p["sec"], " ".join(p["subs"]), p["desc"], " ".join(c for c, _ in p["colors"])]).lower().replace("-", " ")))
    for p in SHOES:
        g = SHOE_GROUP_OF[p["section"]]
        out.append(dict(t=f'{p["title"]} — {p["subtitle"]}', c=f'Shoes · {p["section"]}', p=p["price"], u=f'item.html?p={p["handle"]}', i=p["thumb"],
                        k=" ".join([p["title"], p["subtitle"], "shoes sneakers shoe", g, p["section"], p["details"]]).lower()))
    return out

def about_main():
    values = [("Fewer, better pieces", "We release in small drops instead of seasons. Every style earns its place, and we keep making the ones you keep wearing."),
              ("Made to be worn in", "Heavyweight fleece, washed twill, real leather and stitched soles. Built to look better at year three than day one."),
              ("Straight pricing", "No inflated prices waiting for a sale. What you see is what it costs, and the markdowns are real when they happen.")]
    vals = "".join(f'<li><span class="about-values__n">0{i + 1}</span><h3>{h}</h3><p>{t}</p></li>' for i, (h, t) in enumerate(values))
    return f'''<main id="MainContent" class="content" role="main" tabindex="-1">
<section class="about-cover" aria-labelledby="AboutCoverTitle">
  <img class="about-cover__img" src="media/about/model-puffer-1800.webp" srcset="media/about/model-puffer-1200.webp 1200w, media/about/model-puffer-1800.webp 1800w, media/about/model-puffer-2400.webp 2400w" sizes="100vw" alt="Model in a lime puffer jacket and tie-dye pants sitting against a concrete wall" width="2496" height="1664" fetchpriority="high">
  <div class="about-cover__text" data-anchor-y="1050">
    <h2 class="about-cover__title" id="AboutCoverTitle">Off the Rack, Into the Street</h2>
    <p class="about-cover__sub">Heavyweight basics and sneakers, released in small drops and built to outlast every season.</p>
  </div>
</section>
<script>
/* Keep the cover caption at the same height in the photo (just below the top of her raised knee) on every screen. */
(() => {{
  const cover = document.querySelector('.about-cover'), img = cover.querySelector('img'), text = cover.querySelector('.about-cover__text');
  const place = () => {{
    const W = cover.clientWidth, H = cover.clientHeight, iw = 2496, ih = 1664, k = Math.max(W / iw, H / ih);
    const py = parseFloat(getComputedStyle(img).objectPosition.split(' ')[1]) / 100;
    const y = (H - ih * k) * py + +text.dataset.anchorY * k;
    text.style.top = Math.min(y, H - text.offsetHeight - 24) + 'px';
    text.classList.add('is-placed');
  }};
  new ResizeObserver(place).observe(cover); addEventListener('load', place);
}})();
</script>
<section class="block-section about-hero">
  <p class="eyebrow">About OVRA</p>
  <h1 class="page-title about-hero__title">Streetwear and sneakers, <em>made to be worn in.</em></h1>
  <p class="page-lede about-hero__lede">OVRA started with one sneaker sketch and a simple rule: make the things we'd actually wear every day, and make them last. Today that's a tight line of heavyweight basics, outerwear and footwear, released in small drops.</p>
</section>
<section class="editorial-split about-split" style="--split-panel: #f0f0ee;">
  <div class="editorial-split__media"><img class="editorial-split__img" src="media/about/model-hound-washed.webp" alt="Model at night wearing the Hound Hoodie in washed black, back print showing" loading="lazy" style="object-position: 52% 50%;"></div>
  <div class="editorial-split__panel"><div class="editorial-split__content">
    <div class="editorial-split__inset editorial-split__inset--product"><img src="media/apparel/hound-washed-back.webp" alt="" loading="lazy"></div>
    <h2 class="editorial-split__heading">Made to be worn in, not worn out.</h2>
    <div class="editorial-split__text"><p>Heavyweight fleece, garment-washed and printed to last. Every piece is built to stay in your rotation long after the drop sells out.</p></div>
    <a class="editorial-split__link" href="item.html?p=hound-hoodie-washed">Shop the Hound Hoodie</a>
  </div></div>
</section>
<section class="block-section about-story">
  <div><h2 class="section-title">How a drop happens</h2></div>
  <div class="rte"><p>Every piece starts as a sketch, then a sample we wear for weeks before it's approved. We work with a small group of factories we know by name, and we only order what we expect to sell, so there's less waste and fewer markdowns.</p>
  <p>When a drop is ready, the drop list hears about it first. Some styles come back in new colors; some don't come back at all.</p></div>
</section>
<section class="block-section">
  <div class="section-head"><h2 class="section-title">What we stand for</h2></div>
  <ul class="about-values">{vals}</ul>
</section>
<section class="block-section about-cta">
  <h2 class="section-title">Be first for the next drop.</h2>
  <p class="page-lede">Join the drop list or start with what's out now.</p>
  <p class="about-cta__links"><a class="button button--solid" href="catalogue.html">Shop the catalogue</a> <a class="button" href="new-arrivals.html">New arrivals</a></p>
</section>
</main>
<style>
.about-hero {{ max-width: 860px; margin-inline: auto; padding-top: clamp(56px, 8vw, 104px); text-align: center; display: grid; justify-items: center; }}
.about-hero__title {{ font-size: clamp(36px, 6vw, 72px); line-height: 1.02; }}
.about-hero__title em {{ font-style: normal; background: var(--color-highlight, #c8f03c); padding: 0 .12em; border-radius: .12em; }}
.about-hero__lede {{ font-size: 18px; max-width: 62ch; margin: 24px auto 0; text-wrap: pretty; }}
body:has(.about-cover) {{ overflow-x: clip; }}
/* Header sits over the cover photo, in white. */
body:has(.about-cover) .header {{ position: absolute; inset: 0 0 auto; background: transparent; color: #fff; }}
body:has(.about-cover) .header .logo, body:has(.about-cover) .header .icon-button,
body:has(.about-cover) .header__nav > ul > li > .header__link {{ color: #fff; }}
body:has(.about-cover) .header__nav > ul > li > .header__link:hover {{ color: #fff; opacity: .75; }}
body:has(.about-cover) .header__nav > ul > li > .header__link.is-active::after {{ background: #fff; }}
body:has(.about-cover) [data-cart-count] {{ background: #fff; color: #111; }}
body:has(.about-cover) main.content {{ padding-top: 0; }}
/* When a menu opens, the header turns solid so it reads with the white panel. */
body:has(.about-cover) .header:has([aria-expanded="true"]) {{ background: var(--color-bg); transition: background .2s; }}
body:has(.about-cover) .header:has([aria-expanded="true"]) .logo, body:has(.about-cover) .header:has([aria-expanded="true"]) .icon-button {{ color: var(--color-text); }}
body:has(.about-cover) .header:has([aria-expanded="true"]) .header__nav > ul > li > .header__link {{ color: var(--color-muted); opacity: 1; }}
body:has(.about-cover) .header:has([aria-expanded="true"]) .header__nav > ul > li > .header__link[aria-expanded="true"] {{ color: var(--color-text); }}
body:has(.about-cover) .header:has([aria-expanded="true"]) .header__nav > ul > li > .header__link.is-active::after {{ background: var(--color-accent); }}
body:has(.about-cover) .header:has([aria-expanded="true"]) [data-cart-count] {{ background: var(--color-text); color: var(--color-bg); }}
.about-cover {{ position: relative; width: 100vw; margin-left: calc(50% - 50vw); height: 100vh; height: 100svh; min-height: 560px; max-height: 1200px; overflow: hidden; color: #fff; }}
.about-cover::before {{ content: ""; position: absolute; inset: 0 0 auto; height: 160px; background: linear-gradient(rgb(0 0 0 / .45), transparent); z-index: 1; pointer-events: none; }}
.about-cover::after {{ content: ""; position: absolute; inset: auto 0 0; height: 42%; background: linear-gradient(transparent, rgb(0 0 0 / .55)); pointer-events: none; }}
.about-cover__img {{ position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; object-position: 55% 30%; }}
.about-cover__text {{ position: absolute; left: 50%; bottom: clamp(28px, 6vh, 56px); transform: translateX(-50%); z-index: 2; text-shadow: 0 1px 18px rgb(0 0 0 / .55); width: min(560px, calc(100% - 48px)); text-align: center; text-wrap: balance; }}
.about-cover__text.is-placed {{ bottom: auto; transform: translateX(-50%); }}
.about-cover__title {{ margin: 0 0 12px; font: 600 clamp(22px, 2vw, 28px)/1.2 var(--font-body); letter-spacing: -.01em; color: #fff; }}
.about-cover__sub {{ margin: 0; font-size: clamp(13px, 1vw, 14.5px); line-height: 1.55; color: rgb(255 255 255 / .9); }}
.about-values {{ list-style: none; margin: 0; padding: 0; display: grid; grid-template-columns: repeat(3, 1fr); gap: 32px; }}
.about-values li {{ border-top: 2px solid var(--color-text); padding-top: 18px; }}
.about-values__n {{ font-size: 13px; color: var(--color-muted); font-variant-numeric: tabular-nums; }}
.about-values h3 {{ font-size: 22px; margin: 8px 0; }}
.about-values p {{ color: var(--color-muted); margin: 0; }}
.about-split {{ margin: clamp(48px, 7vw, 96px) 0; }}
.editorial-split__inset--product {{ background: #e3e3e0; }}
.editorial-split__inset--product img {{ object-fit: contain; padding: 8%; }}
.about-story {{ display: grid; grid-template-columns: 1fr 1.4fr; gap: 48px; }}
.about-cta {{ text-align: center; }}
.about-cta .page-lede {{ margin-inline: auto; }}
.about-cta__links {{ display: flex; gap: 10px; justify-content: center; flex-wrap: wrap; }}
@media (max-width: 749px) {{ .about-values, .about-story {{ grid-template-columns: 1fr; }} .about-cover {{ height: 88svh; min-height: 520px; }} .about-cover__img {{ object-position: 58% 40%; }} }}
</style>'''

def image_home(head, main, tail):
    """home-image.html: the homepage with the theme's Image hero section instead of the Hero turntable."""
    a = main.index('<section class="editorial'); b = main.index('</section>', a) + len('</section>')
    ed = main[a:b]
    grab = lambda cls, tag: re.search(rf'<{tag} class="{cls}"[^>]*>.*?</{tag}>', ed, re.S).group(0)
    vertical = grab("editorial__vertical", "p"); intro = grab("editorial__intro", "div")
    specs = re.search(r'<div class="editorial__specs"[^>]*>.*?</dl>.*?</a>\s*</div>', ed, re.S).group(0)
    intro = re.sub(r'\s*Drag it to see every angle\.', '', intro)
    conv = lambda h: h.replace("editorial__", "image-hero__")
    hero = f'''<div class="shopify-section section-image-hero">
<section class="image-hero image-hero--light image-hero--full" data-overlay-header data-img-w="2400" data-img-h="1792"
  style="--ih-overlay: 0.1; --ih-button-y: 71.5%; --ih-focal: 50% 22%; --ih-focal-m: 50% 30%;" aria-label="Flame Hoodie">
  <div class="image-hero__media"><picture>
    <img class="image-hero__img" src="media/about/model-flame-hoodie-1800.webp" srcset="media/about/model-flame-hoodie-1200.webp 1200w, media/about/model-flame-hoodie-1800.webp 1800w, media/about/model-flame-hoodie-2400.webp 2400w" sizes="100vw" alt="Model in the black Flame Hoodie sitting on a red hydrant by concrete stairs" width="2400" height="1792" fetchpriority="high">
  </picture></div>
  <div class="image-hero__layout">
    {conv(vertical)}
    {conv(intro)}
    {conv(specs)}
    <a class="image-hero__button" href="item.html?p=flame-hoodie-black">Shop now</a>
  </div>
</section>
</div>'''
    main = main[:a] + hero + main[b:]
    page = head + main + tail
    page = page.replace('<header class="header" data-header>', '<div class="header-group"><header class="header" data-header>', 1)
    page = page.replace('</header>', '</header></div>', 1)
    page = page.replace('<main id="MainContent" class="content" role="main" tabindex="-1">', '<main id="MainContent" class="content" role="main" tabindex="-1">', 1)
    return page.replace('<title>OVRA</title>', '<title>OVRA — Home (Image hero)</title>')

def catalogue_main():
    """Catalogue: a short overview. Featured picks, the clothing rack and the shoe picker, each ending in a link to its full page."""
    sec = section_main("Clothing")
    rack = sec[sec.index('<link rel="stylesheet" href="assets/clothing-rail.css">'):sec.index('</clothing-rail>') + len('</clothing-rail>')]
    rack = rack.replace('<p class="eyebrow">Clothing · All</p>', '<p class="eyebrow">Clothing</p>')
    rack = re.sub(r'<h1 class="rail-section__heading">.*?</h1>', '<h2 class="rail-section__heading">Pull something off the <em>rail</em>.</h2>', rack, flags=re.S)
    rack = re.sub(r'<p class="rail-section__intro">.*?</p>', '<p class="rail-section__intro">Every style, one hanger each.</p>', rack, flags=re.S)
    rack = rack.replace('href="#collection" data-rail-cta data-default-href="#collection"', 'href="all-clothing.html" data-rail-cta data-default-href="all-clothing.html"')
    rack = rack.replace('>Shop the piece</a>', '>Shop all clothing</a>')
    return f'''<main id="MainContent" class="content" role="main" tabindex="-1">
<h1 class="visually-hidden">Catalogue</h1>
{browser_section()}
{rack}
<section class="block-section rich-text rich-text--center catalogue-shoes-head">
  <p class="eyebrow">Shoes</p>
  <h2 class="rich-text__heading h-md">Every pair, <em>up close</em>.</h2>
</section>
{shoe_picker_hero(SHOES)}
<div class="catalogue-cta"><a class="button button--solid" href="all-shoes.html">Shop all shoes</a></div>
<style>
.catalogue-shoes-head {{ padding-bottom: 0; }}
.catalogue-cta {{ display: flex; justify-content: center; padding: 8px 0 72px; }}
</style>
</main>'''

def build():
    if os.path.exists(OUT):
        shutil.rmtree(OUT)
    os.makedirs(os.path.join(OUT, "assets"))
    for f in ("base.css", "theme.js", "turntable.js", "topo.js", "ovra-utils.js", "clothing-rail.css", "clothing-rail.js"):
        shutil.copy(os.path.join(ROOT, "assets", f), os.path.join(OUT, "assets", f))
    shutil.copytree(MEDIA, os.path.join(OUT, "media"), ignore=shutil.ignore_patterns("*.glb", "full"))
    # Some static hosts refuse .glb files, so the sample model ships as a JS
    # module holding base64 and is turned into a blob: URL in the page.
    import base64
    for folder, _, files in os.walk(MEDIA):
        for f in files:
            if f.endswith(".glb"):
                rel = os.path.relpath(folder, MEDIA)
                b64 = base64.b64encode(open(os.path.join(folder, f), "rb").read()).decode()
                open(os.path.join(OUT, "media", rel, f + ".js"), "w").write(f'export default "{b64}";\n')

    slides = "".join(
        f'<div class="hero__slide" id="Slide-hero-{i + 1}" data-slide="{i}" role="group" aria-roledescription="slide" aria-label="{i + 1} of {len(CLOTHES)}"{"" if i == 0 else " hidden"}>{showcase(p, i, details_href=CLOTHES_PAGE.get(p["handle"], "product.html"))}</div>'
        for i, p in enumerate(CLOTHES))
    thumbs = "".join(
        f'<li><button type="button" class="hero__thumb" data-hero-goto="{i}" aria-controls="Slide-hero-{i + 1}"{" aria-current=\"true\"" if i == 0 else ""}>'
        f'<span class="hero__blob" aria-hidden="true"></span><img src="{p.get("thumb") or SHOE + "/" + ("spin/green-00.webp", "spin/green-04.webp", "spin/red-00.webp")[i - 1]}" alt="" width="80" height="80">'
        f'<span class="visually-hidden">{p["title"]} {p["subtitle"]}</span></button></li>' for i, p in enumerate(CLOTHES))
    pager = "".join(f'<li{" class=\"is-active\"" if i == 0 else ""}>0{i + 1}</li>' for i in range(len(CLOTHES)))
    cards = home_cards(DROP_LOOK)
    s = SETTINGS
    page = f'''<!doctype html>
<html class="js" lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>OVRA</title>
<meta name="description" content="OVRA: sneakers and clothing, with a 360° look at every drop.">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wght@12..96,500;12..96,800&family=DM+Sans:wght@400;500;700&family=Caprasimo&display=swap">
<style>
  :root {{
    --color-bg: {s["bg"]}; --color-text: {s["text"]}; --color-muted: {s["muted"]}; --color-line: {s["line"]};
    --color-accent: {s["accent"]}; --color-accent-contrast: #ffffff; --color-highlight: {s["highlight"]};
    --color-canvas: {s["canvas"]}; --color-canvas-deep: {s["canvas_deep"]}; --color-canvas-light: {s["canvas_light"]}; --color-soft: {s["soft"]};
    --font-heading: "Bricolage Grotesque", system-ui, sans-serif; --font-heading-weight: 500; --font-heading-weight-bold: 800;
    --font-heading-style: normal; --font-heading-scale: 1;
    --font-body: "DM Sans", system-ui, sans-serif; --font-body-weight: 400; --font-body-weight-bold: 700;
    --page-width: 1240px; --radius: 28px;
    --font-display: "Caprasimo", "Bricolage Grotesque", system-ui, sans-serif; --font-display-weight: 400; --font-display-tracking: 0em; --font-display-leading: 1; --font-display-top: -.04em; --font-display-scale: .918;
  }}
</style>
<link rel="stylesheet" href="assets/base.css">
<link rel="stylesheet" href="assets/shop.css">
<script type="module" src="https://cdn.jsdelivr.net/npm/@google/model-viewer@3.5.0/dist/model-viewer.min.js"></script>
</head>
<body class="template-index">
<a class="skip-link visually-hidden-focusable" href="#MainContent">Skip to content</a>
<div class="frame">
<header class="header" data-header><div class="header__inner">
  <details class="header__drawer" data-drawer><summary class="icon-button" aria-label="Menu">{ICON["menu"]}</summary>
    <div class="drawer" role="dialog" aria-label="Menu"><nav aria-label="Menu"><ul class="drawer__list">{drawer_list()}</ul></nav></div></details>
  <p class="header__logo"><a href="index.html" class="logo">{ICON["logo"]}<span class="logo__text">OVRA</span></a></p>
  {header_nav()}
  <div class="header__icons">
    <a href="search.html" class="icon-button header__search">{ICON["search"]}<span class="visually-hidden">Search</span></a>
    <a href="account.html" class="icon-button header__account">{ICON["account"]}<span class="visually-hidden">Log in</span></a>
    <a href="cart.html" class="icon-button header__cart" data-cart-link>{ICON["cart"]}<span class="visually-hidden">Cart,</span><span class="cart-count is-empty" data-cart-count>0</span><span class="visually-hidden">items</span></a>
  </div>
</div></header>

<main id="MainContent" class="content" role="main" tabindex="-1">
<section class="hero" aria-roledescription="carousel" aria-label="Featured drop">
  <ovra-hero class="hero__inner" data-autoplay="false" data-interval="7000">
    <div class="hero__slides">{slides}</div>
    <nav class="hero__rail" aria-label="Choose a product">
      <button type="button" class="hero__chev" data-hero-prev aria-label="Previous product">{ICON["up"]}</button>
      <ol class="hero__thumbs">{thumbs}</ol>
      <button type="button" class="hero__chev" data-hero-next aria-label="Next product">{ICON["down"]}</button>
    </nav>
    <div class="hero__pager" aria-hidden="true"><span class="hero__track"><span class="hero__fill" data-hero-fill style="--progress: {1 / len(CLOTHES):.4f}"></span></span><ol>{pager}</ol></div>
    <div class="visually-hidden" aria-live="polite" data-hero-status></div>
  </ovra-hero>
</section>

{browser_section()}

<section class="block-section" id="collection">
  <div class="section-head"><h2 class="section-title">Complete the look</h2><a class="link-arrow" href="index.html#collection">View all{ICON["arrow"]}</a></div>
  <ul class="product-grid" style="--cols: 3">{cards}</ul>
</section>

</main>

<footer class="footer">
  <div class="footer__grid">
    <div class="footer__brand"><p class="footer__heading">Join the drop list</p><div class="rte footer__text"><p>New releases, restocks and nothing else.</p></div>
      <form class="newsletter" onsubmit="event.preventDefault(); this.querySelector('.form-success').hidden=false;"><label class="visually-hidden" for="NewsletterEmail">Email</label>
        <div class="newsletter__field"><input id="NewsletterEmail" type="email" required placeholder="Your email" autocomplete="email"><button class="button button--solid">Subscribe</button></div>
        <p class="form-success" role="status" hidden>Thanks, you're on the list.</p></form></div>
    <nav class="footer__menu" aria-label="Shop"><p class="footer__label">Shop</p><ul><li><a href="catalogue.html">Catalogue</a></li><li><a href="all-clothing.html">Clothing</a></li><li><a href="all-shoes.html">Shoes</a></li></ul></nav>
    <nav class="footer__menu" aria-label="Help"><p class="footer__label">Help</p><ul><li><a href="shipping.html">Shipping</a></li><li><a href="returns.html">Returns</a></li><li><a href="size-guide.html">Size guide</a></li></ul></nav>
  </div>
  <div class="footer__bottom"><ul class="footer__social" aria-label="Follow us"></ul><p class="footer__copy">© 2026 OVRA. 3D hoodie: “Classic Black Flame Hoodie” by klir (Sketchfab), <a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a>, rendered and modified for OVRA.</p></div>
</footer>
</div>
<div class="toast" data-toast role="status" aria-live="polite" hidden></div>

<script>
  // Stand-in for what layout/theme.liquid outputs, plus a fake cart so the preview works without Shopify.
  window.theme = {{
    routes: {{ cart_add_url: '/cart/add', cart_url: 'cart.html', cart_change_url: '/cart/change', root_url: '/' }},
    moneyFormat: '${{{{amount}}}}',
    settings: {{ cartAjax: true, motion: true }},
    strings: {{ added: 'Added to cart', viewCart: 'View cart', error: 'Something went wrong.', soldOut: 'Sold out', unavailable: 'Unavailable', addToCart: 'Add to cart', pause: 'Pause rotation', play: 'Play rotation' }}
  }};
</script>
<script type="module">
  for (const mv of document.querySelectorAll('model-viewer[data-glb-module]')) {{
    import('./' + mv.dataset.glbModule).then(({{ default: b64 }}) => {{
      const bytes = Uint8Array.from(atob(b64), (c) => c.charCodeAt(0));
      mv.src = URL.createObjectURL(new Blob([bytes], {{ type: 'model/gltf-binary' }}));
    }}).catch(() => {{}});
  }}
</script>
<script>
  // Preview only: open every page at the top, even when the preview sits in a frame that kept the last
  // page's scroll. Back/forward and links to a spot on the page (#id) keep their normal position.
  (() => {{
    const nav = performance.getEntriesByType('navigation')[0];
    if (nav && nav.type === 'back_forward') return;
    if (location.hash && document.getElementById(location.hash.slice(1))) return;
    const toTop = () => {{ scrollTo(0, 0); document.querySelector('.header')?.scrollIntoView({{ block: 'start' }}); }};
    toTop(); addEventListener('load', toTop, {{ once: true }});
  }})();
</script>
<script src="assets/shop.js"></script>
<script type="module" src="assets/theme.js"></script>
<script type="module" src="assets/turntable.js"></script>
</body>
</html>'''
    main_start = page.index('<main id="MainContent"'); main_end = page.index('</main>') + len('</main>')
    product_page = (page.replace('<title>OVRA</title>', '<title>Court 1 High — OVRA</title>')
                        .replace('<body class="template-index">', '<body class="template-product">'))
    # cache-bust the spin frames so browsers don't keep showing an older render
    bust = lambda h: re.sub(r'(media/court-1-low/spin/[\w.-]+\.webp)', r'\1?v=' + SPIN_VERSION, h)
    open(os.path.join(OUT, "product.html"), "w").write(bust(product_page))
    home_page = page[:main_start] + home_main() + page[main_end:]
    open(os.path.join(OUT, "index.html"), "w").write(bust(home_page))
    # Alternative homepage: the same page with the Image hero in place of the Hero turntable.
    open(os.path.join(OUT, "home-image.html"), "w").write(
        image_home(page[:main_start], home_main(), page[main_end:]))
    # Preview-only switch so buyers can compare the two home pages.
    def hero_switch(cur):
        opt = lambda href, label, on: f'<a href="{href}"{" aria-current=\"page\"" if on else ""}>{label}</a>'
        return ('<nav class="hero-switch" aria-label="Home page style">' + opt("index.html", "360° hero", cur == "spin")
                + opt("home-image.html", "Image hero", cur == "image") + '</nav>'
                + '<style>.hero-switch{position:fixed;left:16px;bottom:16px;z-index:110;display:flex;gap:2px;padding:4px;border-radius:999px;background:rgb(20 20 20 / .82);backdrop-filter:blur(8px);font:600 12px/1 var(--font-body);letter-spacing:.04em}'
                '.hero-switch a{color:#fff;text-decoration:none;padding:9px 14px;border-radius:999px;opacity:.7}.hero-switch a[aria-current]{background:#fff;color:#111;opacity:1}.hero-switch a:hover{opacity:1}</style>')
    for fn, cur in (("index.html", "spin"), ("home-image.html", "image")):
        fp = os.path.join(OUT, fn); doc = open(fp).read()
        open(fp, "w").write(doc.replace("</body>", hero_switch(cur) + "</body>", 1))
    for name, kw, label in (("hero-photo.html", dict(photo=PHOTO), "Photo hero (backup)"),):
        if name == "hero-hoodie.html" and not os.path.isdir(os.path.join(MEDIA, "hoodie")):
            continue
        v = (page[:main_start] + home_main(**kw) + page[main_end:]).replace('<title>OVRA</title>', f'<title>OVRA — {label} (comparison)</title>')
        if name == "hero-photo.html":
            v = v.replace('</head>', '''<style>
/* comparison only: photo in place of the spin */
.editorial--photo .editorial__photo { position: absolute; inset: -4% 17% -2%; z-index: 0; border-radius: 22px; overflow: hidden; box-shadow: 0 30px 60px -20px rgb(0 0 0 / .45); }
.editorial--photo .editorial__photo img { width: 100%; height: 100%; object-fit: cover; object-position: 50% 30%; animation: photo-drift 18s ease-in-out infinite alternate; }
.editorial--photo .editorial__disc { display: none; }
.editorial--photo .editorial__ring { z-index: 1; top: 58%; width: 104%; left: -2%; }
@keyframes photo-drift { from { transform: scale(1.04); } to { transform: scale(1.12) translateY(-1.5%); } }
@media (prefers-reduced-motion: reduce) { .editorial--photo .editorial__photo img { animation: none; } }
</style></head>''', 1)
        open(os.path.join(OUT, name), "w").write(bust(v))
    clothing_page = (page[:main_start] + clothing_main() + page[main_end:]).replace('<title>OVRA</title>', '<title>Clothing — OVRA</title>').replace('<body class="template-index">', '<body class="template-page">')
    open(os.path.join(OUT, "clothing.html"), "w").write(clothing_page)
    for sec in SHOE_GROUP_OF:
        pg = (page[:main_start] + shoe_main(sec) + page[main_end:]).replace('<title>OVRA</title>', f'<title>{sec} shoes — OVRA</title>').replace('<body class="template-index">', '<body class="template-collection">')
        pg = pg.replace('</head>', '<link rel="stylesheet" href="assets/clothing-rail.css"></head>', 1)
        open(os.path.join(OUT, f"{slug(sec)}.html"), "w").write(pg)
    pg = (page[:main_start] + section_main("Clothing") + page[main_end:]).replace('<title>OVRA</title>', '<title>All clothing — OVRA</title>').replace('<body class="template-index">', '<body class="template-collection">')
    open(os.path.join(OUT, "all-clothing.html"), "w").write(pg)
    pg = (page[:main_start] + catalogue_main() + page[main_end:]).replace('<title>OVRA</title>', '<title>Catalogue — OVRA</title>').replace('<body class="template-index">', '<body class="template-page">')
    pg = pg.replace('</head>', '<link rel="stylesheet" href="assets/clothing-rail.css"></head>', 1)
    open(os.path.join(OUT, "catalogue.html"), "w").write(pg)
    pg = (page[:main_start] + all_shoes_main() + page[main_end:]).replace('<title>OVRA</title>', '<title>All shoes — OVRA</title>').replace('<body class="template-index">', '<body class="template-collection">')
    pg = pg.replace('</head>', '<link rel="stylesheet" href="assets/clothing-rail.css"></head>', 1)
    open(os.path.join(OUT, "all-shoes.html"), "w").write(pg)
    for fname, (title, body) in HELP_PAGES.items():
        pg = (page[:main_start] + help_main(fname) + page[main_end:]).replace('<title>OVRA</title>', f'<title>{title} — OVRA</title>').replace('<body class="template-index">', '<body class="template-page">')
        open(os.path.join(OUT, fname), "w").write(pg)
    # Shop pages (search, cart, checkout, account) are drawn by assets/shop.js; About is static.
    for f in ("shop.js", "shop.css"):
        shutil.copy(os.path.join(ROOT, "tools", "preview", f), os.path.join(OUT, "assets", f))
    with open(os.path.join(OUT, "assets", "search-index.js"), "w") as fh:
        fh.write("/* Demo search index. Generated by tools/build_preview.py. */\nwindow.OVRA_SEARCH = " + json.dumps(search_index(), ensure_ascii=False, separators=(",", ":")) + ";\n")
    for key, title, body in (("search", "Search", "template-search"), ("cart", "Your cart", "template-cart"),
                             ("checkout", "Checkout", "template-checkout"), ("account", "Account", "template-customers-account")):
        main = f'<main id="MainContent" class="content" role="main" tabindex="-1"><div data-shop-page="{key}"><noscript><p class="block-section">Turn on JavaScript to use the {title.lower()} page in this preview.</p></noscript></div></main>'
        pg = (page[:main_start] + main + page[main_end:]).replace('<title>OVRA</title>', f'<title>{title} — OVRA</title>').replace('<body class="template-index">', f'<body class="{body}">')
        open(os.path.join(OUT, f"{key}.html"), "w").write(pg)
    pg = (page[:main_start] + about_main() + page[main_end:]).replace('<title>OVRA</title>', '<title>About — OVRA</title>').replace('<body class="template-index">', '<body class="template-page">')
    open(os.path.join(OUT, "about.html"), "w").write(pg)
    for name in VIEWS:
        pg = (page[:main_start] + view_main(name) + page[main_end:]).replace('<title>OVRA</title>', f'<title>{name} — OVRA</title>').replace('<body class="template-index">', '<body class="template-collection">')
        if VIEWS[name]["top"] == "browser":
            pg = pg.replace('</head>', '<link rel="stylesheet" href="assets/clothing-rail.css"></head>', 1)
        open(os.path.join(OUT, f"{slug(name)}.html"), "w").write(pg)
    for sec in CLOTHING_SECTIONS:
        pg = (page[:main_start] + section_main(sec) + page[main_end:]).replace('<title>OVRA</title>', f'<title>{sec} — OVRA</title>').replace('<body class="template-index">', '<body class="template-collection">')
        open(os.path.join(OUT, f"{slug(sec)}.html"), "w").write(pg)
    # One product page for everything: item.html?p=<handle>
    recs = dict(product_record(q) for q in CATALOG)
    recs.update(dict(product_record(q, shoe=True) for q in SHOES))
    with open(os.path.join(OUT, "assets", "product-data.js"), "w") as fh:
        fh.write("/* Demo product data for item.html. Generated by tools/build_preview.py. */\n")
        fh.write("window.OVRA_PRODUCTS = " + json.dumps(recs, ensure_ascii=False, separators=(",", ":")) + ";\n")
        fh.write("window.OVRA_BROWSER_SHELL = " + json.dumps(_browser_shell(), ensure_ascii=False) + ";\n")
        fh.write("window.OVRA_ARROW = " + json.dumps(ICON["arrow"]) + ";\n")
    item_main = ITEM_MAIN + '\n<style>.swatch--link {{ display: inline-block; text-decoration: none; }} .swatch--link:hover {{ transform: scale(1.08); }}</style>'.replace('{{', '{').replace('}}', '}') + SHOE_PHOTO_JS
    pg = (page[:main_start] + item_main + page[main_end:]).replace('<title>OVRA</title>', '<title>Product — OVRA</title>').replace('<body class="template-index">', '<body class="template-product">')
    open(os.path.join(OUT, "item.html"), "w").write(pg)
    # Card color dots work on every page
    for name in os.listdir(OUT):
        if name.endswith(".html"):
            fp = os.path.join(OUT, name); doc = open(fp).read()
            if "mini-swatch--pick" in doc or name == "item.html":
                open(fp, "w").write(doc.replace("</body>", CARD_SWATCH_JS + "</body>", 1))
    # Filter button + panel on every listing page (not the homepage, product page or hero backup)
    for f in ("filters.js", "filters.css"):
        shutil.copy(os.path.join(ROOT, "tools", "preview", f), os.path.join(OUT, "assets", f))
    for name in os.listdir(OUT):
        if not name.endswith(".html") or name in ("index.html", "product.html", "hero-photo.html", "item.html"):
            continue
        fp = os.path.join(OUT, name); doc = open(fp).read()
        if "product-grid" not in doc:
            continue
        doc = doc.replace("</head>", '<link rel="stylesheet" href="assets/filters.css"></head>', 1)
        doc = doc.replace("</body>", '<script src="assets/filters.js" defer></script></body>', 1)
        open(fp, "w").write(doc)
    print("wrote", os.path.join(OUT, "index.html"), "and product.html")

if __name__ == "__main__":
    build()
