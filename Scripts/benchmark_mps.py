"""
Benchmark MPS inference speed after warmup — tests different resolutions.
Run: conda run -n anwwn python Scripts/benchmark_mps.py
"""

import torch
import time
from PIL import Image
from diffusers import AutoPipelineForImage2Image

DEVICE = "mps"
pipe = AutoPipelineForImage2Image.from_pretrained(
    "stabilityai/sd-turbo",
    torch_dtype=torch.float16,
    variant="fp16",
).to(DEVICE)

PROMPT = "ethereal celtic otherworld, glowing spirit fox, mist, bioluminescent, dark"

def bench(size, steps=4, runs=5):
    img = Image.new("RGB", (size, size), color=(20, 8, 40))
    # warmup
    pipe(prompt=PROMPT, image=img, num_inference_steps=steps,
         strength=0.7, guidance_scale=0.0)
    torch.mps.synchronize()
    # timed runs
    times = []
    for _ in range(runs):
        t = time.time()
        pipe(prompt=PROMPT, image=img, num_inference_steps=steps,
             strength=0.7, guidance_scale=0.0)
        torch.mps.synchronize()
        times.append(time.time() - t)
    avg = sum(times) / len(times)
    print(f"  {size}x{size}  {steps} steps  →  {avg:.2f}s avg  ({1/avg:.2f} fps)")

print("Benchmarking SD-Turbo on MPS (M4)...")
print("After warmup:")
for res in [256, 384, 512]:
    bench(res, steps=4)
