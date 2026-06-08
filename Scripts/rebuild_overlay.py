# rebuild_overlay.py — Reactive Wall 4
# Recreates debug_text, debug_over inside /project1/output
# and wires projector_window to final_out_debug
# Run from TD textport: exec(open('/Users/peterwoods/Documents/HH26/rebuild_overlay.py').read())

out = op('/project1/output')

# ── Destroy any leftover nodes ────────────────────────────────────────────────
for name in ('debug_text', 'debug_over'):
    old = out.op(name)
    if old:
        old.destroy()

# ── Create textTOP: status overlay ───────────────────────────────────────────
txt = out.create(textTOP, 'debug_text')
txt.par.resolutionw = 1920
txt.par.resolutionh = 1080
txt.par.bgalpha = 0
txt.par.fontsizex = 52
txt.par.fontsizey = 52

expr = (
    'str(int(op("/project1/state_machine/out1")["person_present"])) '
    '+ " user  |  Mode: " '
    '+ ("INTERACTIVE" if op("/project1/state_machine/out1")["state"] > 0.5 else "AMBIENT")'
)
txt.par.text.expr = expr

# ── Create overTOP: composite status text over final_out ──────────────────────
fin = out.op('final_out')
ov = out.create(overTOP, 'debug_over')
ov.inputConnectors[0].connect(fin)
ov.inputConnectors[1].connect(txt)

# ── Wire final_out_debug → debug_over (create if missing) ────────────────────
fod = out.op('final_out_debug')
if not fod:
    fod = out.create(nullTOP, 'final_out_debug')

for conn in fod.inputConnectors:
    conn.disconnect()

fod.inputConnectors[0].connect(ov)

# ── Find the perform/projector Window COMP ───────────────────────────────────
root = op('/project1')

wins = [c for c in root.children if c.type == 'window']
print('WindowCOMPs found:', [w.name for w in wins])

# Pick the first one found (should be perform*)
win = wins[0] if wins else None
if not win:
    win = root.create(windowCOMP, 'perform1')
    print('Created perform1')
else:
    print('Using Window COMP:', win.name)

win.par.winop = '/project1/output/final_out_debug'
print('winop set to final_out_debug')
print('Overlay rebuild complete.')
print('Open window: op("' + win.path + '").par.winopen.pulse()')
