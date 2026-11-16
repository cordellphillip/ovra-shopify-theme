# Photo → 360° turntable

Turns **one side-view product photo** into theme-ready spin media. It's for demo stores and
mock-ups. For a real catalog, shoot 24–36 photos on a turntable or use a proper 3D scan.

```sh
# 1. Cut out the shoe and make colorways (only the source-hue panels change)
python3 tools/photo-to-360/cutout.py photo.jpg out/ --rect 455 715 1450 1340 --recolor Red=176

# 2. Render 36 frames of a 2.5D turntable (upload with alt text "#spin:Red")
python3 tools/photo-to-360/turntable25d.py out/photo-red.png out/spin/red 36

# 3. Optional: a vertex-coloured .glb for the theme's 3D mode
python3 tools/photo-to-360/mesh25d.py out/photo-red.png out/red.glb "Court 1 High - Red"
```

How it works: the silhouette is inflated into a rounded solid with a distance transform. The photo
is projected onto both sides; the far side mirrors the near side, as on a real pair. Then the
points are rendered with a z-buffer. Side and three-quarter views look right; straight-on toe and
heel views are approximations, because one photo doesn't show them.
