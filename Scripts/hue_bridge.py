"""
Anwwn — Philips Hue Bridge
Reads active core from TouchDesigner, pushes matching colour to all 10 bulbs.
Run: conda run -n anwwn python Scripts/hue_bridge.py

On first run, press the link button on the Hue bridge when prompted.
Username is saved to /tmp/hue_username.txt for subsequent runs.
"""

import requests, json, time, os, socket, struct, colorsys

BRIDGE_IP  = "192.168.1.68"
CREDS_FILE = os.path.expanduser("~/.anwwn_hue_user")
TD_PORT    = 7779   # TD sends core index here via UDP
UPDATE_HZ  = 2      # bulb update rate (Hue recommends max 10/s per light)

# Core colours (H, S, V) — Hue uses 0-65535, 0-254, 0-254
CORE_HSV = {
    0: (0.58, 0.18, 0.55),   # goose  — cool silver-white
    1: (0.78, 0.75, 0.45),   # moth   — deep purple
    2: (0.09, 0.55, 0.55),   # rabbit — warm ochre
    3: (0.07, 0.85, 0.70),   # fox    — amber-orange
    4: (0.47, 0.78, 0.55),   # newt   — teal-green
    5: (0.65, 0.70, 0.40),   # jackdaw — blue-indigo
}

def hsv_to_hue(h, s, v):
    """Convert 0-1 HSV to Hue API values."""
    return {
        "hue": int(h * 65535),
        "sat": int(s * 254),
        "bri": int(v * 254),
        "on":  True,
    }

def get_or_create_user():
    if os.path.exists(CREDS_FILE):
        with open(CREDS_FILE) as f:
            user = f.read().strip()
            print(f"Using saved user: {user[:8]}...")
            return user

    # Try repeatedly for 30s — press the bridge link button during this window
    print("\nNo saved credentials. Press the link button on the Hue bridge now.")
    print("Trying for 30 seconds...")
    for i in range(30):
        try:
            r = requests.post(f"http://{BRIDGE_IP}/api",
                              json={"devicetype": "anwwn_td#mac"}, timeout=3)
            data = r.json()
            if data and "success" in data[0]:
                user = data[0]["success"]["username"]
                with open(CREDS_FILE, "w") as f:
                    f.write(user)
                print(f"Authenticated! User: {user[:8]}... (saved to {CREDS_FILE})")
                return user
        except:
            pass
        print(f"  Waiting... ({30-i}s remaining)", end="\r")
        time.sleep(1)
    raise RuntimeError("Link button not pressed in time. Try again.")

def get_light_ids(user):
    r = requests.get(f"http://{BRIDGE_IP}/api/{user}/lights", timeout=5)
    lights = r.json()
    ids = list(lights.keys())
    print(f"Found {len(ids)} lights: {ids}")
    return ids

def set_all_lights(user, light_ids, state, transition=4):
    """Set all lights. transition in 100ms units (4 = 400ms)."""
    state["transitiontime"] = transition
    for lid in light_ids:
        try:
            requests.put(
                f"http://{BRIDGE_IP}/api/{user}/lights/{lid}/state",
                json=state, timeout=1
            )
        except:
            pass

def main():
    user = get_or_create_user()
    light_ids = get_light_ids(user)
    if not light_ids:
        print("No lights found!")
        return

    # UDP socket to receive core index from TD
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        sock.bind(("127.0.0.1", TD_PORT))
        sock.settimeout(0.1)
        print(f"Listening for core index on UDP port {TD_PORT}")
    except:
        sock = None
        print("No UDP socket — using default core 0")

    current_core = 0
    last_core    = -1
    last_update  = 0

    print(f"\nHue bridge running. Bridge: {BRIDGE_IP}")
    print("Ctrl+C to stop.\n")

    while True:
        # Check for core updates from TD
        if sock:
            try:
                data, _ = sock.recvfrom(16)
                if len(data) >= 4:
                    current_core = max(0, min(5, struct.unpack("!I", data[:4])[0]))
            except socket.timeout:
                pass

        # Update lights at rate limit
        now = time.time()
        if now - last_update > 1.0 / UPDATE_HZ:
            if current_core != last_core:
                h, s, v = CORE_HSV.get(current_core, (0.0, 0.0, 0.4))
                state = hsv_to_hue(h, s, v)
                set_all_lights(user, light_ids, state, transition=8)
                names = ['goose','moth','rabbit','fox','newt','jackdaw']
                print(f"Core {current_core} ({names[current_core]}) → "
                      f"H:{state['hue']} S:{state['sat']} B:{state['bri']}")
                last_core = current_core
            last_update = now

        time.sleep(0.05)

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nStopped.")
