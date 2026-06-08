# Anwwn — Hundred Heads Festival 2026
### Interactive projection installation · Abergavenny, Wales · 9–12 July 2026

A projection onto haze fabric that transitions between our world and Anwwn (the Welsh otherworld), driven by audience presence, body movement, and collective sonic and visual interaction.

---

## Concept

People in the space are tracked via camera. Their movements generate live particle visuals tied to one of **six animal spirits** (cores). A shared trigger — `isAnwwn` — flips the entire installation into the otherworld scene when activated, driven by the room's combined sonic and interactive energy.

### The Six Cores
| Core | Animal | Palette | Visual Character |
|------|--------|---------|-----------------|
| 1 | Goose | White / silver-grey | Feather trails, V-formation flight paths |
| 2 | Moth | Deep purple / dusty rose | Powder spirals, wing-pulse oscillation |
| 3 | Rabbit | Warm earth / ochre | Darting scatter, quick nervous energy |
| 4 | Fox | Amber / burnt orange | Fluid tail curves, heat shimmer |
| 5 | Newt | Teal / deep green | Sinuous ripples, slow water movement |
| 6 | Jackdaw | Blue-black / iridescent | Angular shards, scattered glint |

---

## Technical Stack

- **TouchDesigner** — visual engine, body tracking, compositing, output
- **MediaPipe** (via iPhone Continuity Camera) — pose tracking and presence detection
- **Python / SD-Turbo** (MPS, M4 Mac) — async AI spirit-form generation overlay
- **Philips Hue** (10 bulbs) — mirrors active core palette via local REST API
- **WebSocket** — receives `isAnwwn` trigger from audio system

---

## WebSocket Integration

> **For the audio team** — this section describes the WebSocket interface the installation listens on.

### Connection
The TouchDesigner installation runs a WebSocket server on the local network:

```
ws://<mac-ip-address>:7777
```

The IP will be confirmed on the day. Both devices must be on the same local network (no internet required).

### Message Format
Send a JSON object:

```json
{ "isAnwwn": true }
```

```json
{ "isAnwwn": false }
```

### Behaviour
| Value | Effect |
|-------|--------|
| `true` | Whole installation transitions to the Anwwn scene simultaneously. All six core elements converge. Dramatic visual shift. |
| `false` | Returns to the standard interactive scene (current core, body tracking). |

The transition is a crossfade (approximately 3 seconds). Repeated `true` messages while already in Anwwn state are safely ignored.

### Additional Parameters (optional, TBC)
These may be added as the build develops — confirm before the event:

```json
{
  "isAnwwn": false,
  "energy": 0.85,
  "core": 3
}
```

| Key | Type | Range | Description |
|-----|------|-------|-------------|
| `energy` | float | 0.0 – 1.0 | Overall intensity driven by audio level |
| `core` | int | 1 – 6 | Force a specific core (overrides pose detection) |

### Testing
You can test with any WebSocket client. Using `wscat`:

```bash
npx wscat -c ws://localhost:7777
# then type:
{"isAnwwn": true}
```

Or Python:
```python
import asyncio, websockets, json

async def trigger():
    async with websockets.connect("ws://localhost:7777") as ws:
        await ws.send(json.dumps({"isAnwwn": True}))

asyncio.run(trigger())
```

---

## Project Structure

```
HH26/
├── Anwwn.toe              # Main TouchDesigner project (not in git — binary)
├── Scripts/               # Python and GLSL source files
│   ├── sd_bridge.py       # StreamDiffusion async server (TD ↔ AI)
│   ├── hue_bridge.py      # Philips Hue colour sync
│   ├── pose_classifier.py # Body pose → core classification
│   └── *.glsl             # GLSL shaders for each core
├── Docs/                  # PDFs and reference documents
└── README.md              # This file
```

---

## Running the Installation

### Prerequisites
- Mac M4 with conda env `anwwn` (Python 3.11, PyTorch MPS, diffusers)
- TouchDesigner 2025 with MCP webserver tox loaded
- iPhone connected via Continuity Camera
- Philips Hue Bridge on local network
- Audio system device connected and running WebSocket server

### Start sequence
1. Open `Anwwn.toe` in TouchDesigner
2. Confirm camera feed is live in `/input/camera`
3. Run AI bridge: `conda run -n anwwn python Scripts/sd_bridge.py`
4. Run Hue bridge: `conda run -n anwwn python Scripts/hue_bridge.py`
5. Open perform window (fullscreen on projector output)
6. Confirm WebSocket connection with audio team

---

## Contact
Peter Woods — creative technologist
