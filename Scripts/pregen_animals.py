"""
Pre-generate AI animal spirit textures for Anwwn.
Run ONCE with internet: conda run -n anwwn python Scripts/pregen_animals.py
Saves 512x512 PNGs to Assets/ai_animals/
"""

import os, torch
from pathlib import Path
from diffusers import AutoPipelineForText2Image

OUT = Path('/Users/peterwoods/Documents/Creative Tech/HH26/Assets/ai_animals')
OUT.mkdir(exist_ok=True)

DEVICE = "mps"
print(f"Loading SDXL-Turbo on {DEVICE}...")
pipe = AutoPipelineForText2Image.from_pretrained(
    "stabilityai/sd-turbo",
    torch_dtype=torch.float16,
    variant="fp16",
).to(DEVICE)

NEG = "colour, bright background, daytime, realistic fur, photo"

ANIMALS = {
    "goose":    ("goose in flight silhouette, single bird, white luminous outline, black background, "
                 "wings spread, long neck stretched, ethereal glow, celtic otherworld, "
                 "minimalist, ink wash, flowing", 3),
    "moth":     ("moth silhouette, wings spread, luminous white outline, black background, "
                 "large rounded wings, detailed wing pattern, bioluminescent, ethereal, "
                 "celtic spirit, dust particles", 3),
    "rabbit":   ("rabbit silhouette, side view, white glowing outline, black background, "
                 "long ears upright, alert pose, ethereal celtic spirit, soft glow, minimalist", 3),
    "fox":      ("fox silhouette, trotting side view, amber glowing outline, black background, "
                 "bushy tail, pointed ears, ethereal celtic spirit, ember glow, minimalist ink", 3),
    "newt":     ("newt salamander silhouette, side view crawling, teal glowing outline, "
                 "black background, sinuous body, four legs, celtic otherworld, bioluminescent, "
                 "minimalist", 3),
    "jackdaw":  ("jackdaw crow silhouette, in flight, iridescent blue-white outline, black background, "
                 "wings spread mid-flap, tail fanned, celtic spirit bird, ethereal glow, minimalist", 3),
    # V-formation for goose ambient
    "geese_v":  ("three geese in V formation silhouette, white luminous outlines, black background, "
                 "aerial view, celtic otherworld, ethereal, flowing", 2),
    # Atmospheric cores
    "atmos_goose":   ("white silver mist, feather textures, subtle, dark background, barely visible", 2),
    "atmos_moth":    ("deep purple dust particles, powder, dark background, subtle shimmer", 2),
    "atmos_rabbit":  ("warm ochre mist, earth tones, dark background, barely visible particles", 2),
    "atmos_fox":     ("amber ember glow, orange mist, dark background, heat shimmer, subtle", 2),
    "atmos_newt":    ("teal mist, water ripple texture, dark background, bioluminescent subtle", 2),
    "atmos_jackdaw": ("blue black shimmer, iridescent particles, dark background, subtle glint", 2),
}

for name, (prompt, count) in ANIMALS.items():
    print(f"\n{name} ({count} variants)...")
    for i in range(count):
        out_path = OUT / f"{name}_{i:02d}.png"
        if out_path.exists():
            print(f"  {out_path.name} exists, skipping")
            continue
        result = pipe(
            prompt=prompt,
            negative_prompt=NEG,
            num_inference_steps=4,
            guidance_scale=0.0,
            width=512, height=512,
        ).images[0]
        result.save(out_path)
        print(f"  Saved {out_path.name}")

print("\nDone. Check Assets/ai_animals/")
