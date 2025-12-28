import os
import math

SVG_TEMPLATE = """
<svg width="1920" height="1080" viewBox="0 0 1920 1080" fill="none" xmlns="http://www.w3.org/2000/svg">
<rect width="1920" height="1080" fill="url(#paint0_radial)"/>
<defs>
<radialGradient id="paint0_radial" cx="0" cy="0" r="1" gradientUnits="userSpaceOnUse" gradientTransform="translate(960 540) rotate(90) scale({ry} {rx})">
<stop stop-color="#DE0000"/>
<stop offset="1"/>
</radialGradient>
</defs>
</svg>
"""

OUT_DIR = "frames"
os.makedirs(OUT_DIR, exist_ok=True)

frames = 60
pulses = 1
base_rx = 960
base_ry = 540
amplitude = 60

for i in range(frames):
    t = i / frames
    pulse = (math.sin(2 * math.pi * pulses * t) + 1) / 2
    rx = base_rx + amplitude * pulse
    ry = base_ry + amplitude * pulse

    svg_code = SVG_TEMPLATE.format(rx=rx, ry=ry)
    out_path = os.path.join(OUT_DIR, f"frame_{i:03d}.svg")
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(svg_code)
    print(f"Saved {out_path}")
