"""
Anwwn — StreamDiffusion Bridge
Receives frames + core ID from TouchDesigner via UDP,
generates atmospheric spirit animal overlays, sends back via Syphon or saves to shared file.

Run: conda run -n anwwn python Scripts/sd_bridge.py

TD side: sends a JPEG frame + core index via UDP every N seconds
This side: generates, saves result to /tmp/anwwn_ai_frame.png
TD reads it back via Movie File In TOP polling that path.
"""

import socket
import struct
import threading
import time
import io
import torch
import numpy as np
from PIL import Image
from diffusers import AutoPipelineForImage2Image

DEVICE = "mps"
RECEIVE_PORT = 7778      # TD sends frames here
RESULT_PATH  = "/tmp/anwwn_ai_frame.png"
GEN_SIZE     = 256       # generation resolution
STEPS        = 4
STRENGTH     = 0.75

CORE_PROMPTS = {
    0: "goose spirit, white silver feathers, V formation, ethereal flight, dark void, bioluminescent trails, celtic otherworld",
    1: "moth spirit, deep purple dust, powder spiral, wing patterns, dark, glowing spores, misty celtic otherworld",
    2: "rabbit spirit, warm ochre earth tones, quick scatter, dark background, glowing particles, celtic woodland",
    3: "fox spirit, amber orange embers, fluid tail trails, heat shimmer, dark void, glowing wisps, celtic otherworld",
    4: "newt salamander spirit, teal green, sinuous water ripples, slow movement, dark, bioluminescent glow, celtic",
    5: "jackdaw spirit, blue black iridescent, angular shards, scattered glint, dark, sharp light fragments, celtic otherworld",
}

NEGATIVE = "photorealistic, bright background, white background, detailed face, text, watermark, blurry, noise"

print(f"Loading SD-Turbo on {DEVICE}...")
pipe = AutoPipelineForImage2Image.from_pretrained(
    "stabilityai/sd-turbo",
    torch_dtype=torch.float16,
    variant="fp16",
).to(DEVICE)
print("Model ready.")

current_core  = 0
current_frame = Image.new("RGB", (GEN_SIZE, GEN_SIZE), (0, 0, 0))
lock          = threading.Lock()
running       = True


def generate_loop():
    """Background thread — generates continuously, saves result."""
    last_core = -1
    while running:
        with lock:
            core  = current_core
            frame = current_frame.copy()

        prompt = CORE_PROMPTS.get(core, CORE_PROMPTS[0])

        # Resize input to generation size
        inp = frame.resize((GEN_SIZE, GEN_SIZE), Image.LANCZOS)

        # Boost contrast slightly so TD's dark particle frame guides generation
        inp_arr = np.array(inp).astype(np.float32)
        inp_arr = np.clip(inp_arr * 3.0, 0, 255).astype(np.uint8)
        inp = Image.fromarray(inp_arr)

        t0 = time.time()
        try:
            result = pipe(
                prompt=prompt,
                negative_prompt=NEGATIVE,
                image=inp,
                num_inference_steps=STEPS,
                strength=STRENGTH,
                guidance_scale=0.0,
            ).images[0]

            # Save — TD polls this path with Movie File In TOP
            result.save(RESULT_PATH)
            elapsed = time.time() - t0
            print(f"Core {core} ({list(CORE_PROMPTS.keys())[core] if core < len(CORE_PROMPTS) else '?'}): {elapsed:.1f}s")
        except Exception as e:
            print(f"Generation error: {e}")
            time.sleep(1)


def receive_loop():
    """Receives frames from TouchDesigner via UDP."""
    global current_core, current_frame
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.bind(("127.0.0.1", RECEIVE_PORT))
    sock.settimeout(1.0)
    print(f"Listening for TD frames on UDP port {RECEIVE_PORT}...")

    while running:
        try:
            # Packet format: [4 bytes core_id][4 bytes jpeg_len][jpeg_data]
            data, _ = sock.recvfrom(65535)
            if len(data) < 8:
                continue
            core_id  = struct.unpack("!I", data[:4])[0]
            jpeg_len = struct.unpack("!I", data[4:8])[0]
            jpeg_data = data[8:8 + jpeg_len]

            img = Image.open(io.BytesIO(jpeg_data)).convert("RGB")
            with lock:
                current_core  = core_id
                current_frame = img

        except socket.timeout:
            continue
        except Exception as e:
            print(f"Receive error: {e}")


# Start threads
gen_thread = threading.Thread(target=generate_loop, daemon=True)
rcv_thread = threading.Thread(target=receive_loop, daemon=True)
gen_thread.start()
rcv_thread.start()

print("SD bridge running. Ctrl+C to stop.")
print(f"Result saved to: {RESULT_PATH}")
print(f"TD: use Movie File In TOP polling {RESULT_PATH}")
print(f"TD: send frames to UDP 127.0.0.1:{RECEIVE_PORT}")

try:
    while True:
        time.sleep(1)
except KeyboardInterrupt:
    running = False
    print("Stopped.")
