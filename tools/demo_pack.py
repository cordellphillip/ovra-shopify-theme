"""Build the Shopify demo-store upload pack and product manifest.

Writes:
  ../ovra-upload/<n-folder>/ovra-*.webp             files to drag into Content > Files
  tools/demo_manifest.json                           products, collections and media order
Every uploaded file gets an "ovra-" prefix so names never collide in Shopify Files.
"""
import importlib.util, json, os, shutil, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SM = os.path.join(ROOT, "docs", "sample-media")
OUT = os.path.join(os.path.dirname(ROOT), "ovra-upload")
spec = importlib.util.spec_from_file_location("bp", os.path.join(ROOT, "tools", "build_preview.py"))
bp = importlib.util.module_from_spec(spec); spec.loader.exec_module(bp)

shutil.rmtree(OUT, ignore_errors=True)
files = []  # (folder, src, name)

def add(folder, src, name=None):
    name = name or "ovra-" + os.path.basename(src)
    assert os.path.exists(src), src
    d = os.path.join(OUT, folder); os.makedirs(d, exist_ok=True)
    shutil.copy2(src, os.path.join(d, name))
    files.append(name)
    return name

def slug(s): return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")
def money(c): return f"{c / 100:.2f}"

APPAREL_SIZES, ACC_SIZES = ["S", "M", "L", "XL"], ["One size"]
SUB_LABEL = {"t-shirts": "T-Shirts", "shirts": "Shirts", "hoodies": "Hoodies", "sweaters": "Knitwear", "sports-bras": "Sports Bras",
             "pants": "Pants", "shorts": "Shorts", "coats": "Coats", "jackets": "Jackets", "vests": "Vests", "bags": "Bags", "hats": "Hats"}
products = []

# ---------- Clothing: one product per style, one Color value per family member ----------
for fam in bp.families(bp.CATALOG):
    sec, name = bp.family_key(fam[0])
    first = fam[0]
    title = name
    sizes = ACC_SIZES if sec == "Accessories" else APPAREL_SIZES
    tags = {f"sec:{slug(sec)}", "clothing"} | {s for m in fam for s in m["subs"]}
    if any(m["compare"] for m in fam): tags.add("sale")
    colors, media = [], []
    for m in fam:
        c, hexv = m["colors"][0]
        c = m["title"].split(" — ")[1] if " — " in m["title"] else c
        front = add("1-clothing", os.path.join(SM, "apparel", m["front"] + ".webp"))
        imgs = [front]
        if m["back"]: imgs.append(add("1-clothing", os.path.join(SM, "apparel", m["back"] + ".webp")))
        if m["front"] == "puffer-olive-front": imgs.append(add("1-clothing", os.path.join(SM, "apparel", "puffer-olive-model.webp")))
        for i, f in enumerate(imgs):
            media.append(dict(file=f, alt=f"{title} in {c}" + ("" if i == 0 else (" — back" if i == 1 else " — on model"))))
        colors.append(dict(name=c, hex=hexv, price=money(m["price"]), compare=money(m["compare"]) if m["compare"] else None, image=front))
    products.append(dict(handle=slug(title), title=title, type=bp.ptype(first).replace("-", " ").title() if hasattr(bp, "ptype") else sec,
                         desc=first["desc"], vendor="OVRA", tags=sorted(tags), sizes=sizes, colors=colors, media=media,
                         sku=f"OV{3000 + bp.CATALOG.index(first):04d}", subtitle=None, release=None))

# The flame hoodie also gets the 120-frame spin (CC BY credit in footer)
fh = next(p for p in products if p["handle"] == "flame-hoodie")
for i in range(120):
    fh["media"].append(dict(file=add("3-spin-flame-hoodie", os.path.join(SM, "hoodie", "full", f"black-{i:03d}.webp"), f"ovra-flame-spin-{i:03d}.webp"),
                            alt=f"Flame Hoodie 360 view #spin"))
fh["release"], fh["subtitle"] = "2026-12-05", "Black"

# ---------- Shoes ----------
for s in bp.SHOES:
    group = bp.SHOE_GROUP_OF[s["section"]] if hasattr(bp, "SHOE_GROUP_OF") else ""
    media = []
    for k, label in (("side", "side"), ("pair", "pair"), ("top", "top")):
        if s.get(k):
            media.append(dict(file=add("2-shoes", os.path.join(SM, "shoes", os.path.basename(s[k]))), alt=f"{s['title']} {s['subtitle']} — {label}"))
    c, hexv = s["colors"][0]
    products.append(dict(handle=s["handle"], title=f"{s['title']} — {s['subtitle']}", type="Sneakers", desc=s["details"], vendor="OVRA",
                         tags=sorted({"shoes", slug(group), slug(s["section"]), "new-arrivals"}), sizes=s["sizes"],
                         colors=[dict(name=c, hex=hexv, price=money(s["price"]), compare=None, image=media[0]["file"])],
                         media=media, sku=s["sku"], subtitle=s["subtitle"], release=None))

# ---------- Spin showcase sneakers ----------
low = bp.PRODUCTS[0]
lm = [dict(file=add("4-spin-court-1-low", os.path.join(SM, "court-1-low", "full", f"court-1-low-sage-{i:03d}.webp")), alt="Court 1 Low 360 view #spin") for i in range(120)]
products.append(dict(handle="court-1-low", title="Court 1 Low", type="Sneakers", desc=low["details"], vendor="OVRA",
                     tags=["shoes", "training", "court", "featured", "new-arrivals"], sizes=low["sizes"],
                     colors=[dict(name="Sage", hex=bp.SAGE[1], price=money(low["price"]), compare=None, image=lm[0]["file"])],
                     media=lm, sku=low["sku"], subtitle="Sage", release="2026-11-14"))
high = bp.PRODUCTS[1]
hm, hc = [], []
for color, hexv in (bp.GREEN, bp.RED):
    k = color.lower()
    frames = [dict(file=add("5-spin-court-1-high", os.path.join(SM, "court-1-high", "spin", f"{k}-{i:02d}.webp"), f"ovra-court-high-{k}-{i:02d}.webp"),
                   alt=f"Court 1 High {color} 360 view #spin:{color}") for i in range(36)]
    hm += frames
    hc.append(dict(name=color, hex=hexv, price=money(high["price"]), compare=None, image=frames[0]["file"]))
products.append(dict(handle="court-1-high", title="Court 1 High", type="Sneakers", desc=high["details"], vendor="OVRA",
                     tags=["shoes", "training", "court", "featured", "best-sellers"], sizes=high["sizes"], colors=hc, media=hm,
                     sku=high["sku"], subtitle="Forest", release="2025-11-09"))
red = bp.PRODUCTS[3]
rimg = add("5-spin-court-1-high", os.path.join(SM, "court-1-high", "court1-red.png"))
products.append(dict(handle="court-1-high-varsity-red", title="Court 1 High — Varsity Red", type="Sneakers", desc=red["details"], vendor="OVRA",
                     tags=["shoes", "training", "court", "sale"], sizes=red["sizes"],
                     colors=[dict(name="Red", hex=bp.RED[1], price=money(red["price"]), compare=money(red["compare"]), image=rimg)],
                     media=[dict(file=rimg, alt="Court 1 High in Varsity Red")], sku=red["sku"], subtitle="Varsity Red", release="2026-03-14"))
d3 = bp.PRODUCTS[2]
glb = add("5-spin-court-1-high", os.path.join(SM, "court-1-high", "court1-green.glb"))
gpng = add("5-spin-court-1-high", os.path.join(SM, "court-1-high", "court1-green.png"))
products.append(dict(handle="court-1-high-3d", title="Court 1 High — 3D Model", type="Sneakers", desc=d3["details"], vendor="OVRA",
                     tags=["shoes", "training", "court"], sizes=d3["sizes"],
                     colors=[dict(name="Green", hex=bp.GREEN[1], price=money(d3["price"]), compare=None, image=gpng)],
                     media=[dict(file=gpng, alt="Court 1 High in green"), dict(file=glb, alt="Court 1 High 3D model")],
                     sku=d3["sku"], subtitle="3D Model", release="2026-06-20"))

# ---------- Page and home images ----------
for f in ["model-puffer-2400.webp", "model-flame-hoodie-2400.webp", "model-hound-washed.webp"]:
    add("6-pages", os.path.join(SM, "about", f))
for f in ["polaroid-new-drop.webp", "polaroid-restock.webp"]:
    add("6-pages", os.path.join(SM, "apparel", f))

assert len(files) == len(set(files)), "duplicate upload names"

# ---------- Collections (smart, by tag) ----------
coll = [("Clothing", "clothing"), ("New Drops", "new-arrivals"), ("Tops", "sec:tops"), ("Bottoms", "sec:bottoms"),
        ("Outerwear", "sec:outerwear"), ("Accessories", "sec:accessories"), ("Featured", "featured"), ("Best Sellers", "best-sellers"),
        ("Sale", "sale"), ("Shoes", "shoes"), ("Lifestyle", "lifestyle"), ("Running", "running"), ("Training", "training")]
coll += [(lbl, sub) for sub, lbl in SUB_LABEL.items()]
coll += [(s, slug(s)) for g in bp.SHOE_GROUPS.values() for s in g]
collections = [dict(title=t, handle=slug(t), tag=tag, template="clothing" if tag in ("clothing", "new-arrivals") or tag.startswith("sec:") or tag in SUB_LABEL else None)
               for t, tag in coll]

json.dump(dict(products=products, collections=collections, files=files), open(os.path.join(ROOT, "tools", "demo_manifest.json"), "w"), indent=1)
print(len(products), "products,", sum(len(p["colors"]) * len(p["sizes"]) for p in products), "variants,", len(files), "files,", len(collections), "collections")
for d in sorted(os.listdir(OUT)): print(d, len(os.listdir(os.path.join(OUT, d))))
