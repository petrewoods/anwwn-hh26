"""
Quick MPS diffusion test — uses a tiny model (LCM) to confirm the pipeline works
on Apple Silicon before downloading full weights.
Run: conda run -n anwwn python Scripts/test_mps_diffusion.py
"""

import torch
import time
from PIL import Image
from diffusers import AutoPipelineForImage2Image, LCMScheduler

DEVICE = "mps"
print(f"PyTorch {torch.__version__} — MPS: {torch.backends.mps.is_available()}")

print("\nLoading SD-Turbo (small, ~700MB, will download once then cache)...")
t0 = time.time()

pipe = AutoPipelineForImage2Image.from_pretrained(
    "stabilityai/sd-turbo",
    torch_dtype=torch.float16,
    variant="fp16",
)
pipe = pipe.to(DEVICE)

print(f"Loaded in {time.time()-t0:.1f}s")

# Make a test input image (solid colour — just to prove the pipeline runs)
test_input = Image.new("RGB", (512, 512), color=(30, 10, 60))

print("\nRunning img2img inference...")
t1 = time.time()

result = pipe(
    prompt="ethereal celtic otherworld, glowing spirit animals, mist, bioluminescent",
    image=test_input,
    num_inference_steps=4,
    strength=0.8,
    guidance_scale=0.0,
).images[0]

elapsed = time.time() - t1
print(f"Inference done in {elapsed:.2f}s  (~{1/elapsed:.1f} fps)")

out_path = "/tmp/anwwn_test_output.png"
result.save(out_path)
print(f"Saved to {out_path}")
print("\nAll good — MPS pipeline confirmed.")
