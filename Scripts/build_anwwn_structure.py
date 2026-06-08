"""
Anwwn — Phase 1 Structure Build
"""

from td import *
root = op('/project2')

# ── Remove the accidental 'None' node if it exists ─────────────────────────
stray = root.op('None')
if stray:
    stray.destroy()
    print('Removed stray None node')

# ── Helper ──────────────────────────────────────────────────────────────────
def ensure(parent, optype, name):
    existing = parent.op(name)
    if existing:
        print(f'  exists: {existing.path}')
        return existing
    node = parent.create(optype, name)
    print(f'  created: {node.path}')
    return node

print('\n=== Building Anwwn structure ===\n')

# ── 1. TRACKING container ───────────────────────────────────────────────────
print('1. tracking/')
tracking = ensure(root, baseCOMP, 'tracking')

# Presence detection: Select CHOP pulling from MediaPipe pose data
presence = ensure(tracking, selectCHOP, 'presence')
presence.par.chop = '/project2/MediaPipe/null1'
presence.par.channames = 'chan1'

# Pose classifier Text DAT (Python script)
classifier_dat = ensure(tracking, textDAT, 'pose_classifier_script')
classifier_dat.text = '''# Pose Classifier — maps body pose to one of 6 cores
# Cores: 0=goose 1=moth 2=rabbit 3=fox 4=newt 5=jackdaw
# Also outputs: person_present, active_core, crossfade

import math

CORE_NAMES = ['goose', 'moth', 'rabbit', 'fox', 'newt', 'jackdaw']
CORE_TIMER_INTERVAL = 30.0  # seconds before auto-rotating core if no pose held

def get_pose_data():
    """Pull landmark positions from MediaPipe pose outDAT."""
    pose_dat = op('/project2/MediaPipe/pose')
    if pose_dat is None or pose_dat.numRows < 2:
        return None
    try:
        landmarks = {}
        for r in range(1, pose_dat.numRows):
            name = pose_dat[r, 0].val
            x = float(pose_dat[r, 1].val)
            y = float(pose_dat[r, 2].val)
            vis = float(pose_dat[r, 4].val) if pose_dat.numCols > 4 else 1.0
            landmarks[name] = (x, y, vis)
        return landmarks
    except:
        return None

def classify_pose(lm):
    """Return core index (0-5) based on body landmark geometry, or -1 for none."""
    try:
        # Key points (MediaPipe pose landmark names)
        ls = lm.get('left_shoulder', (0.5, 0.5, 0))
        rs = lm.get('right_shoulder', (0.5, 0.5, 0))
        lw = lm.get('left_wrist', (0.5, 0.5, 0))
        rw = lm.get('right_wrist', (0.5, 0.5, 0))
        lh = lm.get('left_hip', (0.5, 0.5, 0))
        rh = lm.get('right_hip', (0.5, 0.5, 0))
        nose = lm.get('nose', (0.5, 0.5, 0))

        # Skip if landmarks not visible enough
        if ls[2] < 0.5 or rs[2] < 0.5 or lw[2] < 0.4 or rw[2] < 0.4:
            return -1

        shoulder_width = abs(rs[0] - ls[0])
        shoulder_y = (ls[1] + rs[1]) / 2
        hip_y = (lh[1] + rh[1]) / 2

        # Wrist heights relative to shoulders
        lw_raise = shoulder_y - lw[1]  # positive = wrist above shoulder
        rw_raise = shoulder_y - rw[1]

        # Wrist spread relative to shoulder width
        wrist_spread = abs(rw[0] - lw[0])
        spread_ratio = wrist_spread / max(shoulder_width, 0.01)

        # 0 GOOSE: both arms raised wide and high — bird in flight
        if lw_raise > 0.15 and rw_raise > 0.15 and spread_ratio > 2.0:
            return 0

        # 1 MOTH: arms spread wide at shoulder height, slightly raised
        if spread_ratio > 2.2 and abs(lw_raise) < 0.12 and abs(rw_raise) < 0.12:
            return 1

        # 2 RABBIT: both wrists together near chest, hunched
        wrist_together = abs(lw[0] - rw[0]) < shoulder_width * 0.4
        wrists_low = lw_raise < -0.05 and rw_raise < -0.05
        if wrist_together and wrists_low:
            return 2

        # 3 FOX: one arm raised, one low — asymmetric
        one_up = (lw_raise > 0.2 and rw_raise < 0.0) or (rw_raise > 0.2 and lw_raise < 0.0)
        if one_up:
            return 3

        # 4 NEWT: arms crossed or overlapping in front
        arms_cross = (lw[0] > rs[0] * 0.8) or (rw[0] < ls[0] * 1.2)
        if arms_cross and abs(lw_raise) < 0.1 and abs(rw_raise) < 0.1:
            return 4

        # 5 JACKDAW: hands near head / both wrists above head
        near_head = lw_raise > 0.3 and rw_raise > 0.3 and spread_ratio < 1.4
        if near_head:
            return 5

    except:
        pass
    return -1

def onCook(scriptOp):
    scriptOp.clear()

    lm = get_pose_data()
    person_present = lm is not None and len(lm) > 5

    storage = scriptOp.storage
    if 'active_core' not in storage:
        storage['active_core'] = 0
        storage['pose_timer'] = 0.0
        storage['timer_core'] = 0
        storage['core_timer'] = 0.0
        storage['crossfade'] = 0.0
        storage['target_crossfade'] = 0.0

    dt = 1.0 / max(me.time.rate, 1)

    detected_core = -1
    if person_present and lm:
        detected_core = classify_pose(lm)

    if detected_core >= 0:
        # Pose held — if same core, accumulate timer; different core, switch
        if detected_core == storage['active_core']:
            storage['pose_timer'] = min(storage['pose_timer'] + dt, 2.0)
        else:
            storage['pose_timer'] = max(storage['pose_timer'] - dt * 2, 0.0)
            if storage['pose_timer'] <= 0:
                storage['active_core'] = detected_core
        storage['core_timer'] = 0.0  # reset auto-rotate when pose held
    else:
        storage['pose_timer'] = max(storage['pose_timer'] - dt, 0.0)
        # Auto-rotate core over time
        storage['core_timer'] += dt
        if storage['core_timer'] >= CORE_TIMER_INTERVAL:
            storage['core_timer'] = 0.0
            storage['active_core'] = (storage['active_core'] + 1) % 6

    # Presence crossfade (0=ambient, 1=interactive)
    target = 1.0 if person_present else 0.0
    storage['crossfade'] += (target - storage['crossfade']) * min(dt * 0.4, 1.0)

    # Output channels
    for ch_name in ['person_present', 'active_core', 'crossfade', 'core_timer_norm']:
        scriptOp.appendChan(ch_name)

    scriptOp['person_present'].vals = [1.0 if person_present else 0.0]
    scriptOp['active_core'].vals = [float(storage['active_core'])]
    scriptOp['crossfade'].vals = [storage['crossfade']]
    scriptOp['core_timer_norm'].vals = [storage['core_timer'] / CORE_TIMER_INTERVAL]
'''

# Script CHOP to run the classifier
classifier_chop = ensure(tracking, scriptCHOP, 'pose_classifier')

# Output null
tracking_out = ensure(tracking, nullCHOP, 'out1')

print()

# ── 2. CORES container with 6 animal sub-containers ────────────────────────
print('2. cores/')
cores = ensure(root, baseCOMP, 'cores')

CORES = [
    ('goose',   (0.85, 0.90, 0.95), 'White-silver, feather trails, V-formation'),
    ('moth',    (0.55, 0.25, 0.65), 'Deep purple-rose, powder spirals, wing pulse'),
    ('rabbit',  (0.75, 0.55, 0.30), 'Warm earth-ochre, darting scatter'),
    ('fox',     (0.90, 0.45, 0.10), 'Amber-orange, fluid tail curves'),
    ('newt',    (0.15, 0.70, 0.55), 'Teal-green, sinuous water ripples'),
    ('jackdaw', (0.20, 0.25, 0.65), 'Blue-black iridescent, angular shards'),
]

for i, (name, colour, desc) in enumerate(CORES):
    print(f'  {i}: {name}')
    core = ensure(cores, baseCOMP, name)

    # Palette: constant CHOP with primary colour
    palette = ensure(core, constantCHOP, 'palette')
    palette.par.const0name = 'r'
    palette.par.const0value = colour[0]
    palette.par.const1name = 'g'
    palette.par.const1value = colour[1]
    palette.par.const2name = 'b'
    palette.par.const2value = colour[2]

    # Placeholder: constant colour (will become GLSL per core)
    bg = ensure(core, constantTOP, 'core_colour')
    bg.par.resolutionw = 1920
    bg.par.resolutionh = 1080
    bg.par.colorr = colour[0] * 0.3
    bg.par.colorg = colour[1] * 0.3
    bg.par.colorb = colour[2] * 0.3

    # Level TOP to control brightness
    lvl = ensure(core, levelTOP, 'brightness')
    lvl.inputConnectors[0].connect(core.op('core_colour'))
    lvl.par.brightness1 = 0.6

    # Output null
    core_out = ensure(core, nullTOP, 'out1')
    core_out.inputConnectors[0].connect(lvl)

print()

# ── 3. STATE MACHINE container ──────────────────────────────────────────────
print('3. state_machine/')
sm = ensure(root, baseCOMP, 'state_machine')

# Select crossfade value from tracking
sel_cf = ensure(sm, selectCHOP, 'sel_crossfade')
sel_cf.par.chop = '/project2/tracking/pose_classifier'
sel_cf.par.channames = 'crossfade active_core person_present'

# WebSocket Server DAT for isAnwwn
ws_server = ensure(sm, webserverDAT, 'anwwn_trigger_server')
ws_server.par.port = 7777

# Callbacks DAT for the WebSocket server
ws_callbacks = ensure(sm, textDAT, 'anwwn_trigger_callbacks')
ws_callbacks.text = '''# WebSocket server callbacks for isAnwwn trigger
# Message format: {"isAnwwn": true/false, "energy": 0.0-1.0, "core": 0-5}

import json

def onHTTPRequest(webServerDAT, request, response):
    response['statusCode'] = 200
    response['statusReason'] = 'OK'
    return response

def onWebSocketOpen(webServerDAT, client, uri):
    print(f"Anwwn WS: client connected from {client}")

def onWebSocketClose(webServerDAT, client):
    print(f"Anwwn WS: client disconnected")

def onWebSocketReceiveText(webServerDAT, client, data):
    try:
        msg = json.loads(data)
        storage = op('anwwn_state').storage

        if 'isAnwwn' in msg:
            storage['is_anwwn'] = bool(msg['isAnwwn'])
            print(f"isAnwwn -> {storage['is_anwwn']}")

        if 'energy' in msg:
            storage['ws_energy'] = float(msg['energy'])

        if 'core' in msg:
            storage['ws_core'] = int(msg['core'])

    except Exception as e:
        print(f"Anwwn WS parse error: {e}")

def onWebSocketReceiveBinary(webServerDAT, client, data):
    pass
'''

# State storage constant CHOP
anwwn_state = ensure(sm, constantCHOP, 'anwwn_state')
anwwn_state.storage['is_anwwn'] = False
anwwn_state.storage['ws_energy'] = 0.5
anwwn_state.storage['ws_core'] = -1

# Output null
sm_out = ensure(sm, nullCHOP, 'out1')
sm_out.inputConnectors[0].connect(sel_cf)

print()

# ── 4. Wire output container to tracking crossfade ─────────────────────────
print('4. output/ — wiring crossfade to tracking')
out_cf = op('/project2/output/sel_crossfade')
if out_cf:
    out_cf.par.chop = '/project2/tracking/pose_classifier'
    out_cf.par.channames = 'crossfade'
    print('  sel_crossfade -> tracking/pose_classifier')

print()
print('=== Structure build complete ===')
print('Next: connect pose_classifier scriptCHOP to its DAT, wire cores to output')
project.save()
print('Project saved.')
