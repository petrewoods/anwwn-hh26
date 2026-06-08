# full_rebuild.py — Reactive Wall 4
# Restores: debug overlay, crowd_params, mode containers, mode switcher, perform window
# Run from textport: exec(open('/Users/peterwoods/Documents/HH26/full_rebuild.py').read())

import td

root = op('/project1')
out  = op('/project1/output')

print('--- Reactive Wall 4 Full Rebuild ---')

# ─────────────────────────────────────────────────────────────────────────────
# 1. DEBUG OVERLAY inside /project1/output
# ─────────────────────────────────────────────────────────────────────────────
for name in ('debug_text', 'debug_over'):
    old = out.op(name)
    if old:
        old.destroy()

txt = out.create(textTOP, 'debug_text')
txt.par.resolutionw = 1920
txt.par.resolutionh = 1080
txt.par.bgalpha     = 0.0
txt.par.fontsizex   = 36
txt.par.fontsizey   = 36
txt.par.alignx      = 'left'
txt.par.aligny      = 'top'
txt.par.positionx   = 20
txt.par.positiony   = -20
txt.par.fontcolorr  = 1
txt.par.fontcolorg  = 1
txt.par.fontcolorb  = 0
txt.par.fontalpha   = 1
txt.par.text.expr   = (
    'str(int(op("/project1/state_machine/out1")["person_present"])) '
    '+ " user  |  Mode: " '
    '+ ("INTERACTIVE" if op("/project1/state_machine/out1")["state"] > 0.5 else "AMBIENT")'
)

fin = out.op('final_out')
ov  = out.create(overTOP, 'debug_over')
ov.inputConnectors[0].connect(txt)
ov.inputConnectors[1].connect(fin)

fod = out.op('final_out_debug')
if not fod:
    fod = out.create(nullTOP, 'final_out_debug')
for conn in fod.inputConnectors:
    conn.disconnect()
fod.inputConnectors[0].connect(ov)

print('1. Debug overlay done')

# ─────────────────────────────────────────────────────────────────────────────
# 2. CROWD_PARAMS container
# ─────────────────────────────────────────────────────────────────────────────
cp = root.op('crowd_params')
if cp:
    cp.destroy()
cp = root.create(baseCOMP, 'crowd_params')

const = cp.create(constantCHOP, 'params')
channels = [('mode',0),('energy',0.5),('palette',0),('hue_shift',0.0),('particle_speed',0.5),('entity_density',0.5)]
for i, (name, val) in enumerate(channels):
    try:
        setattr(const.par, 'const' + str(i) + 'name',  name)
        setattr(const.par, 'const' + str(i) + 'value', val)
    except Exception:
        pass

null_cp = cp.create(nullCHOP, 'out1')
null_cp.inputConnectors[0].connect(const)

print('2. crowd_params done — channels: ' + str([c.name for c in const.chans()]))

# ─────────────────────────────────────────────────────────────────────────────
# 3. MODE CONTAINERS (4 modes — placeholders for 1-3)
# ─────────────────────────────────────────────────────────────────────────────
modes = [
    ('mode_0_particles', 0.05, 0.05, 0.15),   # dark blue
    ('mode_1_geometry',  0.15, 0.05, 0.05),   # dark red
    ('mode_2_waves',     0.05, 0.15, 0.10),   # dark green
    ('mode_3_custom',    0.10, 0.05, 0.15),   # dark purple
]

for mname, r, g, b in modes:
    mc = root.op(mname)
    if mc:
        mc.destroy()
    mc = root.create(baseCOMP, mname)

    bg = mc.create(constantTOP, 'bg_color')
    bg.par.colorr = r
    bg.par.colorg = g
    bg.par.colorb = b
    bg.par.resolutionw = 1920
    bg.par.resolutionh = 1080

    amb = mc.create(nullTOP, 'ambient_out')
    amb.inputConnectors[0].connect(bg)

    inter = mc.create(nullTOP, 'interactive_out')
    inter.inputConnectors[0].connect(bg)

# Wire mode_0 to the real systems
m0   = root.op('mode_0_particles')
amb0 = m0.op('ambient_out')
int0 = m0.op('interactive_out')

real_amb   = op('/project1/ambient/out1')
real_inter = op('/project1/optical_flow_particles_compute/out1')

for conn in amb0.inputConnectors:  conn.disconnect()
for conn in int0.inputConnectors:  conn.disconnect()

bg0 = m0.op('bg_color')
if bg0: bg0.destroy()

amb0.inputConnectors[0].connect(real_amb)
int0.inputConnectors[0].connect(real_inter)

print('3. Mode containers done')

# ─────────────────────────────────────────────────────────────────────────────
# 4. MODE SWITCHER in output container (selectTOP with path expression)
# ─────────────────────────────────────────────────────────────────────────────
sel_mode = out.op('sel_mode')
if not sel_mode:
    sel_mode = out.create(selectCHOP, 'sel_mode')
sel_mode.par.chop      = '/project1/crowd_params/out1'
sel_mode.par.channames = 'mode'

path_expr = '[{paths}][int(op("/project1/crowd_params/out1")["mode"])]'

for sw_name, suffix in [('mode_switch_ambient','ambient_out'), ('mode_switch_interactive','interactive_out')]:
    sw = out.op(sw_name)
    if sw: sw.destroy()
    sw = out.create(selectTOP, sw_name)
    paths = ','.join(['"' + '/project1/' + m[0] + '/' + suffix + '"' for m in modes])
    sw.par.top.expr = path_expr.format(paths=paths)

# Point sel_ambient and sel_interactive at the mode switches
out.op('sel_ambient').par.top    = '/project1/output/mode_switch_ambient'
out.op('sel_interactive').par.top = '/project1/output/mode_switch_interactive'

print('4. Mode switcher done — mode 0 ambient: ' + str(out.op('mode_switch_ambient').par.top.eval()))

# ─────────────────────────────────────────────────────────────────────────────
# 5. PERFORM WINDOW
# ─────────────────────────────────────────────────────────────────────────────
win = root.op('perform1')
if not win:
    win = root.create(windowCOMP, 'perform1')
win.par.winop = '/project1/output/final_out_debug'
win.par.setperform.pulse()
win.par.winopen.pulse()

print('5. perform1 set -> final_out_debug')

# ─────────────────────────────────────────────────────────────────────────────
project.save()
print('--- Rebuild complete. Project saved. ---')
