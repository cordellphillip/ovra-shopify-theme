# Model to 360 frames

Renders a .glb shoe model to 120 transparent turntable frames.

1. Put the model next to render.html as shoe.glb and serve the folder: `python3 -m http.server 8790`
2. `node drive.mjs frames 2160 1620` (edit cfg.json for colours, camera height and start angle)
3. Scale/centre into 1440x1080 frames (same as docs/sample-media).

Do not ship the .glb itself inside the theme: licensed models usually allow rendered images, not redistribution of the file.
