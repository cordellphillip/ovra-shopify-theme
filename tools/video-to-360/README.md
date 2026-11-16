# Video to 360° spin frames

How the Court 1 Low demo spin was made from a phone video of a shoe on a hand-turned table (4K HDR, white wall and table). Working scripts, run in this order from a folder holding the extracted frames:

1. **Pick one exact turn.** Find two frames where the shoe and the table stains line up again (4.6 s and 25.1 s in IMG_6181).
2. **Even out the speed.** A hand-spun table speeds up and coasts, so frames are spaced by accumulated frame-to-frame motion instead of time: 72 frames, 5° apart.
3. **Extract** those frames from the HDR video with ffmpeg (`zscale` + `tonemap=hable` to SDR), cropped to the shoe band.
4. **`plate.py` + `synth.py`**: build a smooth synthetic background (wall and table fitted with 2D polynomials around a fitted table horizon).
5. **`seg2.py`**: score each pixel by color distance from that background plus local texture, seed GrabCut with it.
6. **`render.py`**: clean the mask with the gum outsole as a floor line (extended along the sole's slope where the gum is hidden), fill each column, refine edges with a guided filter at full resolution, grade color.
7. **`compose.py`**: normalize scale and position so the shoe stays centered at the same size, write 1440 x 1080 transparent `.webp` frames.

Upload the frames to the product in order with alt text `#spin` and the theme plays them with a crossfade.
